"""
app.py
------
واجهة Streamlit الرئيسية لتطبيق "المراجع المالي الآلي للمطعم".

⚠️ تذكير مهم: هذا التطبيق بالكامل يعمل بصلاحية قراءة فقط (Read-Only)
على Google Drive و Google Sheets. لا يحتوي أي سطر كود هنا على استدعاء
كتابة/تعديل/حذف. راجع ملف auth_google.py لمعرفة كيف تُفرض هذه القاعدة
فنياً عبر الـ Scopes.
"""

import streamlit as st
from datetime import date, timedelta

from config import (
    DRIVE_FOLDER_ID,
    SHEET_SPREADSHEET_ID,
    SHEET_WORKSHEET_NAME,
    COL_DATE,
    COL_REMAINING_CASH,
    COL_EXPENSES_TOTAL,
    COL_CARD_SALES,
    COL_EXPENSE_REASON,
    COL_EXPENSE_AMOUNT,
    CASH_TOLERANCE,
    CARD_TOLERANCE,
    ANTHROPIC_API_KEY,
    ANTHROPIC_MODEL,
    CURRENCY_LABEL,
)
from auth_google import get_credentials
from drive_service import DriveReader
from sheets_service import SheetsReader
from ocr_service import ZReportOCR
from audit_engine import run_audit


st.set_page_config(
    page_title="المراجع المالي الآلي للمطعم",
    page_icon="🧾",
    layout="centered",
)

st.markdown(
    """
    <style>
    .rtl { direction: rtl; text-align: right; font-family: "Tahoma", sans-serif; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="rtl">', unsafe_allow_html=True)

st.title("🧾 المراجع المالي الآلي للمطعم")
st.caption("🔒 التطبيق يعمل بصلاحية قراءة فقط على Google Drive و Google Sheets — لا تعديل ولا حذف نهائياً.")

selected_date = st.date_input("اختر تاريخ التقرير المراد مراجعته", value=date.today())

run_button = st.button("▶️ تشغيل المطابقة الآن", type="primary", use_container_width=True)

if run_button:
    if not DRIVE_FOLDER_ID or not SHEET_SPREADSHEET_ID:
        st.error(
            "الرجاء تعبئة DRIVE_FOLDER_ID و SHEET_SPREADSHEET_ID في ملف .env "
            "أو في إعدادات st.secrets قبل التشغيل."
        )
        st.stop()

    try:
        with st.spinner("جاري الاتصال بحساب Google (قراءة فقط)..."):
            credentials = get_credentials()
            drive = DriveReader(credentials)
            sheets = SheetsReader(credentials, SHEET_SPREADSHEET_ID, SHEET_WORKSHEET_NAME or None)

        with st.spinner("جاري البحث عن أحدث تقرير كاشير في Drive..."):
            date_str_variants = [
                selected_date.strftime("%Y-%m-%d"),
                selected_date.strftime("%d-%m-%Y"),
                selected_date.strftime("%d_%m_%Y"),
            ]
            report_file = None
            for variant in date_str_variants:
                report_file = drive.find_file_for_date(DRIVE_FOLDER_ID, variant)
                if report_file:
                    break
            if not report_file:
                report_file = drive.get_latest_file(DRIVE_FOLDER_ID)

            if not report_file:
                st.error("لا توجد أي ملفات تقارير (صور/PDF) داخل مجلد Drive المحدد.")
                st.stop()

            st.info(f"📄 تم العثور على الملف: **{report_file['name']}**")
            file_bytes = drive.download_file_bytes(report_file["id"])

        with st.spinner("جاري قراءة بيانات تقرير الكاشير عبر الذكاء الاصطناعي (OCR)..."):
            ocr = ZReportOCR(api_key=ANTHROPIC_API_KEY, model=ANTHROPIC_MODEL)
            cashier_data = ocr.extract(file_bytes, report_file["mimeType"])

        with st.spinner("جاري قراءة صف اليوم من Google Sheet..."):
            sheet_row = sheets.get_row_for_date(selected_date, COL_DATE)
            if sheet_row is None:
                st.error(
                    f"لم يتم العثور على صف بتاريخ {selected_date} في الشيت "
                    f"(عمود التاريخ المستخدم: '{COL_DATE}')."
                )
                st.stop()

            expenses = sheets.get_expenses_for_date(
                selected_date, COL_DATE, COL_EXPENSE_REASON, COL_EXPENSE_AMOUNT
            )

        result = run_audit(
            cashier_data=cashier_data,
            sheet_row=sheet_row,
            expenses_list=expenses,
            col_remaining_cash=COL_REMAINING_CASH,
            col_expenses_total=COL_EXPENSES_TOTAL,
            col_card_sales=COL_CARD_SALES,
            cash_tolerance=CASH_TOLERANCE,
            card_tolerance=CARD_TOLERANCE,
        )

        st.divider()

        if result.is_matched:
            st.success("🟢 مطابق — لا يوجد أي فرق بين الكاشير والشيت.")
        else:
            st.error("🔴 غير مطابق — يوجد فرق يحتاج مراجعة.")

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("💵 الكاش")
            st.metric(
                "كاش تقرير الكاشير",
                f"{result.cashier_cash:,.2f} {CURRENCY_LABEL}",
            )
            st.metric(
                "الكاش المتوقع (متبقي + مصاريف)",
                f"{result.sheet_expected_cash:,.2f} {CURRENCY_LABEL}",
            )
            diff_label = "زيادة" if result.cash_difference > 0 else "نقص"
            st.metric(
                f"الفرق ({diff_label})" if result.cash_difference != 0 else "الفرق",
                f"{result.cash_difference:,.2f} {CURRENCY_LABEL}",
                delta=f"{result.cash_difference:,.2f}",
                delta_color="inverse",
            )
            st.caption("🟢 مطابق" if result.cash_matched else "🔴 غير مطابق")

        with col2:
            st.subheader("💳 الشبكة / مدى")
            st.metric(
                "شبكة تقرير الكاشير",
                f"{result.cashier_card:,.2f} {CURRENCY_LABEL}",
            )
            if result.card_difference is not None:
                st.metric(
                    "الفرق",
                    f"{result.card_difference:,.2f} {CURRENCY_LABEL}",
                    delta=f"{result.card_difference:,.2f}",
                    delta_color="inverse",
                )
                st.caption("🟢 مطابق" if result.card_matched else "🔴 غير مطابق")
            else:
                st.caption("لا يوجد عمود مبيعات شبكة في الشيت للمقارنة.")

        st.divider()
        st.subheader("📋 تفاصيل المصاريف المسجلة في الشيت لهذا اليوم")
        if expenses:
            st.dataframe(expenses, use_container_width=True, hide_index=True)
        else:
            st.caption("لا توجد مصاريف مسجلة لهذا التاريخ.")

        with st.expander("🔍 عرض البيانات الخام (تصحيح الأخطاء)"):
            st.write("بيانات مستخرجة من تقرير الكاشير:", cashier_data)
            st.write("صف الشيت المطابق للتاريخ:", sheet_row)

    except FileNotFoundError:
        st.error(
            "لم يتم العثور على ملف مفتاح حساب الخدمة (service_account.json). "
            "راجع قسم الإعداد في README.md."
        )
    except Exception as e:
        st.error(f"حدث خطأ أثناء المطابقة: {e}")

st.markdown("</div>", unsafe_allow_html=True)
