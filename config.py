"""
config.py
---------
جميع الإعدادات القابلة للتعديل في مكان واحد.
⚠️ لاحظ متغيّر SCOPES: هو محصور بصلاحيات "readonly" فقط عمداً،
حتى لو كتب المطور بالخطأ أي سطر يحاول الكتابة أو الحذف لاحقاً،
فإن Google نفسها سترفض الطلب لأن التوكن (Token) الصادر لا يحمل صلاحية الكتابة.
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ------------------------------------------------------------------
# نطاقات الصلاحيات (Scopes) - للقراءة فقط حصراً، لا تُغيّرها إلى:
# drive  /  spreadsheets  (بدون .readonly) لأنها تمنح صلاحية الكتابة
# ------------------------------------------------------------------
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/drive.readonly",
    "https://www.googleapis.com/auth/spreadsheets.readonly",
]

# معرف مجلد Google Drive الذي يحتوي على صور/PDF تقارير الكاشير (Z-Report)
DRIVE_FOLDER_ID = os.getenv("DRIVE_FOLDER_ID", "")

# معرف ملف Google Sheet (يظهر في رابط الشيت بين d/ و /edit)
SHEET_SPREADSHEET_ID = os.getenv("SHEET_SPREADSHEET_ID", "")

# اسم الورقة (Tab) داخل الملف - اتركه فارغاً لاستخدام أول ورقة
SHEET_WORKSHEET_NAME = os.getenv("SHEET_WORKSHEET_NAME", "")

# أسماء الأعمدة المتوقعة في شيت المحاسبة اليدوي - عدّلها لتطابق أعمدتك الفعلية
COL_DATE = os.getenv("COL_DATE", "التاريخ")
COL_REMAINING_CASH = os.getenv("COL_REMAINING_CASH", "الكاش المتبقي")
COL_EXPENSES_TOTAL = os.getenv("COL_EXPENSES_TOTAL", "مجموع المصاريف")
COL_CARD_SALES = os.getenv("COL_CARD_SALES", "مبيعات الشبكة")
COL_EXPENSE_REASON = os.getenv("COL_EXPENSE_REASON", "سبب الصرف")
COL_EXPENSE_AMOUNT = os.getenv("COL_EXPENSE_AMOUNT", "قيمة المصروف")

# هامش تسامح صغير جداً لتفادي مشاكل التقريب العشري (مثلاً 0.01 ريال)
CASH_TOLERANCE = float(os.getenv("CASH_TOLERANCE", "0.01"))
CARD_TOLERANCE = float(os.getenv("CARD_TOLERANCE", "0.01"))

# مفتاح Anthropic API المستخدم لقراءة نص تقرير الكاشير (OCR بالذكاء الاصطناعي)
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")

# مسار ملف مفتاح حساب الخدمة (Service Account JSON) - يُستخدم فقط إذا لم تتوفر
# بيانات الاعتماد داخل st.secrets عند النشر على Streamlit Cloud
SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", "service_account.json")

CURRENCY_LABEL = os.getenv("CURRENCY_LABEL", "ريال")
