"""
sheets_service.py
------------------
طبقة القراءة فقط للتعامل مع Google Sheets عبر مكتبة gspread.
يُستخدم فقط: get_all_records() لقراءة البيانات.
لا يوجد أي استدعاء لـ update_cell / append_row / clear / delete_rows
في هذا الملف بتاتاً - وهذا مقصود لضمان عدم قدرة التطبيق على التعديل.
"""

import gspread
import pandas as pd
from datetime import date


class SheetsReader:
    def __init__(self, credentials, spreadsheet_id, worksheet_name=None):
        self.client = gspread.authorize(credentials)
        self.spreadsheet = self.client.open_by_key(spreadsheet_id)
        self.worksheet = (
            self.spreadsheet.worksheet(worksheet_name)
            if worksheet_name
            else self.spreadsheet.sheet1
        )

    def get_dataframe(self) -> pd.DataFrame:
        """يقرأ كل الصفوف كـ DataFrame - قراءة فقط، لا تعديل."""
        records = self.worksheet.get_all_records()
        return pd.DataFrame(records)

    def get_row_for_date(self, target_date: date, date_column: str):
        """
        يرجع أول صف يطابق تاريخ اليوم المطلوب كـ dict، أو None إن لم يوجد.
        يدعم عدة صيغ تاريخ شائعة عبر pandas.to_datetime.
        """
        df = self.get_dataframe()
        if date_column not in df.columns:
            raise ValueError(
                f"العمود '{date_column}' غير موجود في الشيت. "
                f"الأعمدة المتاحة هي: {list(df.columns)}"
            )

        df["_parsed_date"] = pd.to_datetime(df[date_column], errors="coerce", dayfirst=True).dt.date
        match = df[df["_parsed_date"] == target_date]

        if match.empty:
            return None

        row = match.iloc[-1].to_dict()
        row.pop("_parsed_date", None)
        return row

    def get_expenses_for_date(
        self,
        target_date: date,
        date_column: str,
        reason_column: str,
        amount_column: str,
    ):
        """
        يرجع قائمة المصاريف المسجلة لنفس اليوم (سبب الصرف + المبلغ)
        من كل الصفوف المطابقة للتاريخ (في حال كانت المصاريف مسجلة كصفوف متعددة).
        """
        df = self.get_dataframe()
        if date_column not in df.columns:
            return []

        df["_parsed_date"] = pd.to_datetime(df[date_column], errors="coerce", dayfirst=True).dt.date
        matches = df[df["_parsed_date"] == target_date]

        expenses = []
        for _, row in matches.iterrows():
            reason = row.get(reason_column, "")
            amount = row.get(amount_column, 0)
            if reason or amount:
                expenses.append({"السبب": reason, "المبلغ": amount})
        return expenses
