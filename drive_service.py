"""
drive_service.py
-----------------
طبقة القراءة فقط للتعامل مع Google Drive.
كل الدوال هنا تستخدم files().list() و files().get_media() فقط،
وهما استدعاءان للقراءة حصراً - لا يوجد files().update() أو files().delete()
في أي مكان بالكود.
"""

import io
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

ALLOWED_MIME_TYPES = [
    "application/pdf",
    "image/jpeg",
    "image/png",
]


class DriveReader:
    def __init__(self, credentials):
        # cache_discovery=False لتفادي كتابة أي ملفات مؤقتة على القرص
        self.service = build("drive", "v3", credentials=credentials, cache_discovery=False)

    def list_report_files(self, folder_id):
        """يرجع كل ملفات الصور/PDF داخل المجلد، الأحدث أولاً."""
        mime_query = " or ".join(f"mimeType='{m}'" for m in ALLOWED_MIME_TYPES)
        query = f"'{folder_id}' in parents and trashed = false and ({mime_query})"

        results = self.service.files().list(
            q=query,
            fields="files(id, name, mimeType, createdTime, modifiedTime)",
            orderBy="createdTime desc",
            pageSize=100,
        ).execute()

        return results.get("files", [])

    def get_latest_file(self, folder_id):
        """يرجع أحدث ملف تقرير مرفوع بالمجلد، أو None إن لم يوجد شيء."""
        files = self.list_report_files(folder_id)
        return files[0] if files else None

    def find_file_for_date(self, folder_id, target_date_str):
        """
        يحاول إيجاد ملف يحمل تاريخ اليوم المطلوب في اسمه
        (مفيد إذا كانت أسماء الملفات تحتوي على التاريخ مثل: Z-Report-2026-08-27.pdf)
        وإلا يرجع أحدث ملف موجود كخيار احتياطي.
        """
        files = self.list_report_files(folder_id)
        for f in files:
            if target_date_str in f["name"]:
                return f
        return files[0] if files else None

    def download_file_bytes(self, file_id):
        """تنزيل محتوى الملف كـ bytes في الذاكرة فقط (قراءة، بدون أي كتابة على Drive)."""
        request = self.service.files().get_media(fileId=file_id)
        buffer = io.BytesIO()
        downloader = MediaIoBaseDownload(buffer, request)
        done = False
        while not done:
            _, done = downloader.next_chunk()
        buffer.seek(0)
        return buffer.read()
