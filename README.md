# 🧾 المراجع المالي الآلي للمطعم (Financial Audit Bot)

تطبيق Streamlit يراجع مطابقة الكاش/الشبكة بين تقرير إغلاق الكاشير (Z-Report)
المرفوع كصورة أو PDF في Google Drive، وبين السجل اليدوي في Google Sheets،
**بصلاحية قراءة فقط بالكامل** على حسابي Google.

---

## 🔒 كيف تُفرض قاعدة "القراءة فقط" فنياً؟

هذا ليس مجرد وعد في الكود، بل قيد فعلي على مستوى Google نفسها، عبر ثلاث طبقات:

1. **نطاقات الصلاحيات (OAuth Scopes)** في `config.py`:
   ```
   https://www.googleapis.com/auth/drive.readonly
   https://www.googleapis.com/auth/spreadsheets.readonly
   ```
   أي توكن (Access Token) يصدر بهذين النطاقين **لا يستطيع تقنياً** استدعاء
   أي دالة كتابة/تعديل/حذف — Google تعيد خطأ صلاحيات (`403 Forbidden`) فوراً
   لو حاول الكود ذلك.

2. **مشاركة الموارد كـ "Viewer" فقط**: عند مشاركة مجلد Drive والشيت مع
   بريد حساب الخدمة (Service Account)، يجب اختيار صلاحية **"عارض/Viewer"**
   وليس "محرر/Editor". هذه طبقة حماية مستقلة تماماً عن الكود.

3. **الكود نفسه**: لا يحتوي المشروع على أي استدعاء لأي من:
   `files().update()` / `files().delete()` / `worksheet.update()` /
   `worksheet.append_row()` / `worksheet.clear()` — تم تصميم الكود عمداً
   ليستخدم فقط `files().list()`, `files().get_media()`, و
   `worksheet.get_all_records()`.

حتى لو تم اختراق الكود أو تعديله بالخطأ لإضافة سطر كتابة، فإن الطبقتين
1 و 2 ستمنعان التنفيذ فعلياً على مستوى حساب Google.

---

## 🏗️ هيكل المشروع

```
restaurant_audit_bot/
├── app.py                 # واجهة Streamlit الرئيسية
├── config.py               # كل الإعدادات القابلة للتعديل
├── auth_google.py           # بناء Credentials بصلاحية قراءة فقط
├── drive_service.py         # قراءة ملفات Drive فقط (list + download)
├── sheets_service.py        # قراءة صفوف Sheets فقط (get_all_records)
├── ocr_service.py            # استخراج بيانات تقرير الكاشير عبر Claude Vision
├── audit_engine.py           # منطق المطابقة الحسابي (بدون أي API)
├── requirements.txt
├── .env.example
└── .streamlit/
    └── secrets.toml.example
```

---

## ⚙️ خطوات إعداد مفاتيح Google API بصلاحيات القراءة فقط

### 1) إنشاء مشروع في Google Cloud Console
1. اذهب إلى https://console.cloud.google.com
2. أنشئ مشروعاً جديداً (أو استخدم مشروعاً موجوداً).

### 2) تفعيل الواجهات البرمجية (APIs) المطلوبة
من قائمة **APIs & Services > Library** فعّل:
- **Google Drive API**
- **Google Sheets API**

### 3) إنشاء حساب خدمة (Service Account)
1. من **APIs & Services > Credentials** اضغط **Create Credentials > Service Account**.
2. أعطه اسماً مثل `restaurant-audit-readonly`.
3. **لا تمنحه أي دور (Role) على مستوى المشروع** (اتركه بدون IAM Role عام) —
   الصلاحيات ستُمنح لاحقاً على مستوى الملف/المجلد نفسه فقط عبر "مشاركة" Google Drive،
   وهذا أكثر أماناً من منح دور واسع في IAM.
4. بعد الإنشاء، افتح الحساب واذهب إلى تبويب **Keys > Add Key > Create new key > JSON**.
5. سيتم تنزيل ملف JSON — هذا هو مفتاحك. **لا تشاركه مع أحد ولا ترفعه إلى Git العام.**
6. لاحظ البريد الإلكتروني للحساب، شكله يشبه:
   `restaurant-audit-readonly@your-project-id.iam.gserviceaccount.com`

### 4) مشاركة مجلد Drive والشيت كـ "عارض/Viewer" فقط
هذه هي الخطوة الأهم لضمان القراءة فقط عملياً:

1. افتح مجلد Google Drive الذي يحتوي صور/PDF تقارير الكاشير.
2. اضغط **مشاركة (Share)**.
3. الصق بريد حساب الخدمة (من الخطوة 3-6).
4. اختر الصلاحية **"عارض" (Viewer)** — تأكد أنها ليست "محرر (Editor)".
5. كرر نفس الخطوات مع ملف Google Sheet المحاسبي.

⚠️ **تحذير:** إذا منحت صلاحية "Editor" بالخطأ، فإن التطبيق يبقى غير قادر على
الكتابة لأن الكود لا يستدعي أي دالة تعديل، لكن يُفضّل عدم الاعتماد على الكود
فقط - امنح "Viewer" دائماً كطبقة حماية مستقلة.

### 5) الحصول على المعرّفات (IDs)
- **معرف مجلد Drive**: من رابط المجلد، الجزء بعد `folders/`
  مثال: `https://drive.google.com/drive/folders/1AbCdEfGhIJKLmnop` → المعرف هو `1AbCdEfGhIJKLmnop`
- **معرف Google Sheet**: من رابط الشيت، الجزء بين `/d/` و `/edit`
  مثال: `https://docs.google.com/spreadsheets/d/1XyZ.../edit` → المعرف هو `1XyZ...`

### 6) تعبئة الإعدادات
انسخ `.env.example` إلى `.env` واملأ:
```
DRIVE_FOLDER_ID=...
SHEET_SPREADSHEET_ID=...
GOOGLE_SERVICE_ACCOUNT_JSON=service_account.json   # مسار ملف JSON الذي نزّلته
ANTHROPIC_API_KEY=...                              # مفتاح Anthropic لقراءة الصور
```
وضع ملف `service_account.json` الذي نزّلته في نفس مجلد المشروع
(أو أي مسار وتذكر تحديثه في `.env`).

> **عند النشر على Streamlit Community Cloud:** بدلاً من `.env` وملف JSON محلي،
> انسخ `.streamlit/secrets.toml.example` إلى `.streamlit/secrets.toml`
> وعبّئ حقول `[gcp_service_account]` من محتوى ملف JSON نفسه.

### 7) تعديل أسماء الأعمدة لتطابق شيتك
في `.env` (أو `config.py`) عدّل القيم التالية لتطابق **أسماء الأعمدة الفعلية
بالحرف** كما هي مكتوبة في صف العناوين بشيتك:
```
COL_DATE=التاريخ
COL_REMAINING_CASH=الكاش المتبقي
COL_EXPENSES_TOTAL=مجموع المصاريف
COL_CARD_SALES=مبيعات الشبكة
COL_EXPENSE_REASON=سبب الصرف
COL_EXPENSE_AMOUNT=قيمة المصروف
```

---

## ▶️ التشغيل

```bash
pip install -r requirements.txt
streamlit run app.py
```

> ملاحظة: `pdf2image` يحتاج إلى تثبيت أداة `poppler` على النظام:
> - macOS: `brew install poppler`
> - Ubuntu/Debian: `sudo apt-get install poppler-utils`
> - Windows: تنزيل poppler وإضافته إلى PATH (راجع توثيق pdf2image)

---

## 🧠 آلية المطابقة (Audit Logic) باختصار

```
الكاش المتوقع = الكاش المتبقي في الشيت + مجموع المصاريف المسجلة في الشيت
الفرق          = كاش تقرير الكاشير (Z-Report) - الكاش المتوقع

🟢 مطابق  إذا: |الفرق| <= هامش التسامح (افتراضياً 0.01 ريال)
🔴 غير مطابق إذا: |الفرق| > هامش التسامح، مع عرض قيمة النقص/الزيادة بدقة
```
نفس المنطق يُطبّق على مبيعات الشبكة إن وُجد عمود مخصص لها في الشيت.

---

## 🛡️ إخلاء مسؤولية بسيط
استخراج البيانات من الصور (OCR) عبر الذكاء الاصطناعي قد لا يكون دقيقاً
100% في حال جودة الصورة الرديئة أو خط طابعة الكاشير غير الواضح. يُنصح
دائماً بمراجعة قسم "عرض البيانات الخام" أسفل النتيجة قبل اعتماد أي قرار
مالي نهائي.
