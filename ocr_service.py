"""
ocr_service.py
--------------
يستخدم نموذج Claude (Vision) لقراءة صورة/PDF تقرير إغلاق الكاشير (Z-Report)
واستخراج: الكاش، الشبكة، وتاريخ التقرير، بصيغة JSON منظمة.

هذا الملف "قراءة فقط" أيضاً بمعنى أنه لا يكتب أو يعدّل أي شيء في Drive،
هو فقط يحلّل bytes الصورة التي تم تنزيلها مسبقاً في الذاكرة.
"""

import base64
import json

from anthropic import Anthropic
from pdf2image import convert_from_bytes
import io

EXTRACTION_PROMPT = """
أنت أداة استخراج بيانات مالية من صورة تقرير إغلاق يومي (Z-Report) لمطعم.
اقرأ النص الظاهر في الصورة بعناية واستخرج القيم التالية فقط،
وأعد الإجابة بصيغة JSON صارمة بدون أي نص أو شرح خارج كائن JSON:

{
  "report_date": "YYYY-MM-DD أو null إذا تعذر تحديده بثقة",
  "cash_sales": رقم عشري (إجمالي مبيعات الكاش),
  "card_sales": رقم عشري (إجمالي مبيعات الشبكة / مدى / Card / Network),
  "total_sales": رقم عشري أو null (الإجمالي الكلي إن وُجد كرقم منفصل)
}

قواعد:
- ابحث عن كلمات مثل: Cash, كاش, نقدي -> cash_sales
- ابحث عن كلمات مثل: Card, Network, مدى, شبكة, Visa/MasterCard -> card_sales
- أعد الأرقام صافية بدون رمز عملة أو فواصل آلاف (مثال: 1250.50 وليس "1,250.50 ريال")
- إذا لم تجد قيمة بثقة، استخدم null بدلاً من تخمينها
"""


class ZReportOCR:
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        if not api_key:
            raise ValueError("مفتاح ANTHROPIC_API_KEY غير موجود في الإعدادات")
        self.client = Anthropic(api_key=api_key)
        self.model = model

    def _pdf_first_page_to_png_bytes(self, pdf_bytes: bytes) -> bytes:
        pages = convert_from_bytes(pdf_bytes, dpi=200, first_page=1, last_page=1)
        if not pages:
            raise ValueError("تعذّر تحويل ملف الـ PDF إلى صورة")
        buf = io.BytesIO()
        pages[0].save(buf, format="PNG")
        return buf.getvalue()

    def extract(self, file_bytes: bytes, mime_type: str) -> dict:
        """
        نقطة الدخول الرئيسية: تأخذ bytes الملف (صورة أو PDF) ونوعه،
        وتُرجع dict يحتوي report_date / cash_sales / card_sales / total_sales.
        """
        if mime_type == "application/pdf":
            image_bytes = self._pdf_first_page_to_png_bytes(file_bytes)
            media_type = "image/png"
        else:
            image_bytes = file_bytes
            media_type = mime_type

        b64_data = base64.b64encode(image_bytes).decode("utf-8")

        response = self.client.messages.create(
            model=self.model,
            max_tokens=500,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": b64_data,
                            },
                        },
                        {"type": "text", "text": EXTRACTION_PROMPT},
                    ],
                }
            ],
        )

        raw_text = "".join(
            block.text for block in response.content if block.type == "text"
        ).strip()

        # تنظيف أي أسوار Markdown محتملة حول JSON
        cleaned = (
            raw_text.removeprefix("```json")
            .removeprefix("```")
            .removesuffix("```")
            .strip()
        )

        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            raise ValueError(
                f"تعذّر تفسير استجابة النموذج كـ JSON صالح.\nالنص الخام:\n{raw_text}"
            ) from e

        return data
