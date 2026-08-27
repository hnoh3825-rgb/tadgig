"""
auth_google.py
--------------
مسؤول حصرياً عن إنشاء بيانات اعتماد (Credentials) لحساب خدمة Google
بصلاحية القراءة فقط (Read-Only). لا يوجد في هذا الملف أي كود قادر
على الكتابة أو التعديل أو الحذف - وهذا مقصود ومتعمد كطبقة حماية إضافية.
"""

import json
import streamlit as st
from google.oauth2 import service_account

from config import GOOGLE_SCOPES, SERVICE_ACCOUNT_FILE


@st.cache_resource(show_spinner=False)
def get_credentials():
    """
    يبني كائن Credentials بصلاحية القراءة فقط، مع دعم مصدرين لمفتاح الخدمة:
    1) st.secrets["gcp_service_account"]  -> عند النشر على Streamlit Cloud
    2) ملف JSON محلي (service_account.json) -> عند التشغيل محلياً
    """
    if "gcp_service_account" in st.secrets:
        info = dict(st.secrets["gcp_service_account"])
    else:
        with open(SERVICE_ACCOUNT_FILE, "r", encoding="utf-8") as f:
            info = json.load(f)

    credentials = service_account.Credentials.from_service_account_info(
        info, scopes=GOOGLE_SCOPES
    )
    return credentials
