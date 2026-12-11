# -*- coding: utf-8 -*-
"""
===============================================================================
تاور نولجي (Tawornology) — منصة علوم الإنتاج الحيواني وتغذية الحيوان
إشراف وتطوير: م. عبد القادر إسماعيل تاور — اختصاصي تغذية الحيوان
الجزء الأول (1/4): التهيئة، المكتبات العلمية، الاحتياجات، وأشرطة القياس
===============================================================================
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import math
import os
import random
import re
import secrets
import sys
import time
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import streamlit as st

# ---------------------------------------------------------------------------
# فحص المكتبات الاختيارية بأمان
# ---------------------------------------------------------------------------
try:
    from scipy.optimize import linprog, minimize
    SCIPY_AVAILABLE = True
except Exception:
    linprog = None
    minimize = None
    SCIPY_AVAILABLE = False

try:
    import plotly.graph_objects as go
    import plotly.express as px
    PLOTLY_AVAILABLE = True
except Exception:
    go = None
    px = None
    PLOTLY_AVAILABLE = False

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager as fm
    MATPLOTLIB_AVAILABLE = True
except Exception:
    plt = None
    fm = None
    MATPLOTLIB_AVAILABLE = False

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_BIDI_AVAILABLE = True
except Exception:
    arabic_reshaper = None
    get_display = None
    ARABIC_BIDI_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.units import cm, inch, mm
    from reportlab.lib.colors import HexColor, black, white
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        HRFlowable,
        Image as RLImage,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
    PIL_AVAILABLE = True
except Exception:
    Image = None
    ImageDraw = None
    ImageFont = None
    ImageOps = None
    ImageFilter = None
    PIL_AVAILABLE = False

try:
    import pytesseract
    OCR_AVAILABLE = True
except Exception:
    pytesseract = None
    OCR_AVAILABLE = False

# ---------------------------------------------------------------------------
# الثوابت العامة والهوية المؤسسية
# ---------------------------------------------------------------------------
APP_NAME = "تاور نولجي"
APP_NAME_EN = "Tawornology"
APP_VERSION = "11.11.0"
APP_TAGLINE = "منصة علمية متكاملة لصياغة الأعلاف، التقييم الغذائي، والهندسة المزرعية"
SUPERVISOR = "عبدالقادر إسماعيل تاور"
OFFICIAL_SIGNATURE = "م. عبد القادر إسماعيل تاور اختصاصي تغذية الحيوان"
SUPERVISOR_TITLE = "اختصاصي إنتاج حيواني وتغذية الحيوان"
WHATSAPP_NUMBER = "218910000000"
OWNER_EMAIL = "abukram128@gmail.com"
OWNER_CODE = os.environ.get("TAWOR_OWNER_CODE", "TAWOR2026")

DUA_SHORT = "اللهم بارك لنا فيما رزقتنا وقنا عذاب النار"
DUA_VISITOR = "اللهم افتح لنا أبواب علمك النافع، وبارك في جهد كل باحث ومربٍ ومنتج"
DUA_FULL = (
    "اللهم إنا نسألك علماً نافعاً، ورزقاً طيباً واسعاً، وعملاً متقبلاً. "
    "اللهم ارحم والدي إسماعيل تاور وأختي ابتسام واجعل قبورهم روضة من رياض الجنة."
)
DUA_QURAN = "﴿ رَبِّ ارْحَمْهُمَا كَمَا رَبَّيَانِي صَغِيرًا ﴾ • ﴿ وَقُلْ رَبِّ زِدْنِي عِلْمًا ﴾"

PHOTO_OPTIONS = ("24027.jpg", "owner.jpg", "owner.png", "14686.jpg")

# ---------------------------------------------------------------------------
# ضبط الصفحة و RTL في Streamlit
# ---------------------------------------------------------------------------
if not st.session_state.get("_page_configured"):
    try:
        st.set_page_config(
            page_title=f"{APP_NAME} v{APP_VERSION}",
            page_icon="🌾",
            layout="wide",
            initial_sidebar_state="collapsed",
        )
        st.session_state["_page_configured"] = True
    except Exception:
        pass

st.markdown(
    """
<style>
html, body, [data-testid="stAppViewContainer"], .stMarkdown, .stText, p, div, label {
    direction: rtl;
    unicode-bidi: isolate;
}
</style>
""",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# أدوات الأمان وتنسيق النصوص العربية ومنع الانعكاس
# ---------------------------------------------------------------------------
def _get_global(name: str, default: Any = None) -> Any:
    val = globals().get(name, default)
    return default if val is None else val


def _safe_sanitize(text: Any, max_len: int = 300) -> str:
    if text is None:
        return ""
    s = str(text)
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", s)
    s = re.sub(r"<[^>]*?>", "", s)
    s = s.strip()
    if max_len and len(s) > max_len:
        s = s[:max_len]
    return s


def _sanitize_message(text: Any, max_len: int = 1000) -> str:
    return _safe_sanitize(text, max_len=max_len)


def _safe_username(default: str = "مستخدم") -> str:
    u = st.session_state.get("chat_username")
    if not u:
        role = st.session_state.get("user_role", "guest")
        u = {"owner": SUPERVISOR, "specialist": "مختص تغذية", "guest": default}.get(role, default)
    return _safe_sanitize(u, 50) or default


def generate_csrf_token() -> str:
    if "csrf_token" not in st.session_state or not st.session_state["csrf_token"]:
        st.session_state["csrf_token"] = secrets.token_hex(16)
    return st.session_state["csrf_token"]


def check_owner_code(entered: str) -> bool:
    if not entered:
        return False
    expected = str(
        globals().get("OWNER_CODE")
        or globals().get("ADMIN_CODE")
        or os.environ.get("TAWOR_OWNER_CODE")
        or "TAWOR2026"
    ).strip()
    return hmac.compare_digest(str(entered).strip().encode("utf-8"), expected.encode("utf-8"))


def _contains_arabic(text: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]", text or ""))


def _shape_arabic_segment(seg: str) -> str:
    if not seg:
        return ""
    if ARABIC_BIDI_AVAILABLE and arabic_reshaper is not None and get_display is not None:
        try:
            reshaped = arabic_reshaper.reshape(seg)
            return get_display(reshaped, base_dir="R")
        except Exception:
            return seg
    return seg


def _safe_ar(text: Any) -> str:
    """
    معالجة النصوص العربية والمختلطة (عربي + أرقام/رموز إنجليزية) لتفادي الانعكاس أو التفكك.
    """
    if text is None:
        return ""
    s = str(text)
    if not s:
        return ""
    if not _contains_arabic(s):
        return s

    # فصل المقاطع الإنجليزية/الرقمية الخالصة حتى لا تنعكس ترتيباتها داخل الجملة العربية
    tokens = re.split(r"([A-Za-z0-9_.\-+/%:()=<>]+)", s)
    processed_parts: List[str] = []
    for tok in tokens:
        if not tok:
            continue
        if re.fullmatch(r"[A-Za-z0-9_.\-+/%:()=<>]+", tok):
            # حافظ على الرموز والوحدات كما هي في سياقها
            processed_parts.append(tok)
        else:
            processed_parts.append(_shape_arabic_segment(tok))

    if ARABIC_BIDI_AVAILABLE and get_display is not None:
        try:
            joined = " ".join(processed_parts)
            return get_display(joined, base_dir="R")
        except Exception:
            return " ".join(processed_parts)
    return " ".join(processed_parts)


def _img_stretch(img_obj: Any, caption: str = "", use_container_width: bool = True) -> None:
    if img_obj is None:
        return
    try:
        if hasattr(img_obj, "getvalue"):
            data = img_obj.getvalue()
        else:
            data = img_obj
        if data:
            st.image(data, caption=caption, use_container_width=use_container_width)
    except Exception:
        pass

# ---------------------------------------------------------------------------
# فئة الاحتياجات الغذائية الموحدة
# ---------------------------------------------------------------------------
@dataclass
class AnimalRequirement:
    DP: float
    CP: float
    SE: float
    NDF: float = 30.0
    ADF: float = 18.0
    EE: float = 4.0
    ASH: float = 7.5
    Ca: float = 0.70
    P: float = 0.40
    ME: float = 0.0
    DMI_kg: float = 0.0
    name_ar: str = ""
    note: str = ""
    reference: str = "NRC / FAO"
    table_ref: str = ""

    def __post_init__(self):
        if not self.ME and self.SE:
            self.ME = round(float(self.SE) * 41.0, 1)


def requirement_to_standard(req: Any) -> Dict[str, float]:
    if req is None:
        return {"DP": 10.0, "CP": 14.0, "SE": 65.0, "NDF": 30.0, "ADF": 18.0, "EE": 4.0, "ASH": 7.5, "Ca": 0.7, "P": 0.4}
    if isinstance(req, dict):
        return {k: float(v) for k, v in req.items() if isinstance(v, (int, float))}
    return {
        "DP": float(getattr(req, "DP", 10.0) or 10.0),
        "CP": float(getattr(req, "CP", 14.0) or 14.0),
        "SE": float(getattr(req, "SE", 65.0) or 65.0),
        "NDF": float(getattr(req, "NDF", 30.0) or 30.0),
        "ADF": float(getattr(req, "ADF", 18.0) or 18.0),
        "EE": float(getattr(req, "EE", 4.0) or 4.0),
        "ASH": float(getattr(req, "ASH", 7.5) or 7.5),
        "Ca": float(getattr(req, "Ca", 0.70) or 0.70),
        "P": float(getattr(req, "P", 0.40) or 0.40),
    }

# ---------------------------------------------------------------------------
# المكتبة العلفية الكاملة (BIG_FEEDS_LIBRARY)
# ---------------------------------------------------------------------------
BIG_FEEDS_LIBRARY: Dict[str, Dict[str, Dict[str, Any]]] = {
    "🌾 الحبوب ومصادر الطاقة": {
        "ذرة صفراء": {"CP": 8.8, "DP": 6.4, "SE": 81.0, "NDF": 11.5, "ADF": 3.0, "EE": 3.8, "ASH": 1.5, "Ca": 0.03, "P": 0.28, "price": 290.0},
        "ذرة بيضاء": {"CP": 9.4, "DP": 6.8, "SE": 79.0, "NDF": 13.0, "ADF": 4.2, "EE": 3.4, "ASH": 1.8, "Ca": 0.04, "P": 0.30, "price": 280.0},
        "ذرة الفتريتة": {"CP": 9.8, "DP": 7.1, "SE": 76.5, "NDF": 14.5, "ADF": 5.0, "EE": 3.2, "ASH": 2.0, "Ca": 0.05, "P": 0.31, "price": 250.0},
        "شعير مطحون": {"CP": 11.2, "DP": 8.3, "SE": 73.5, "NDF": 19.0, "ADF": 6.5, "EE": 2.0, "ASH": 2.5, "Ca": 0.06, "P": 0.34, "price": 270.0},
        "قمح محلي": {"CP": 12.5, "DP": 9.6, "SE": 80.0, "NDF": 13.5, "ADF": 3.5, "EE": 2.1, "ASH": 1.9, "Ca": 0.05, "P": 0.36, "price": 310.0},
        "شوفان مجروش": {"CP": 11.8, "DP": 8.8, "SE": 68.0, "NDF": 28.0, "ADF": 12.0, "EE": 4.8, "ASH": 3.2, "Ca": 0.09, "P": 0.33, "price": 300.0},
        "كسرات الأرز": {"CP": 8.5, "DP": 6.5, "SE": 82.0, "NDF": 4.5, "ADF": 1.2, "EE": 1.2, "ASH": 1.0, "Ca": 0.03, "P": 0.14, "price": 285.0},
        "مولاس القصب": {"CP": 4.2, "DP": 2.5, "SE": 62.0, "NDF": 0.5, "ADF": 0.0, "EE": 0.2, "ASH": 10.5, "Ca": 0.85, "P": 0.08, "price": 190.0},
    },
    "🌱 الأكساب ومصادر البروتين": {
        "كسب فول صويا 44%": {"CP": 44.0, "DP": 37.5, "SE": 75.0, "NDF": 14.0, "ADF": 9.5, "EE": 1.8, "ASH": 6.2, "Ca": 0.32, "P": 0.65, "price": 480.0},
        "كسب فول صويا 48%": {"CP": 48.0, "DP": 41.2, "SE": 77.5, "NDF": 10.5, "ADF": 6.2, "EE": 1.5, "ASH": 6.0, "Ca": 0.30, "P": 0.68, "price": 520.0},
        "كسبة بذرة زهرة الشمس": {"CP": 34.0, "DP": 28.2, "SE": 66.0, "NDF": 28.5, "ADF": 20.0, "EE": 2.2, "ASH": 6.8, "Ca": 0.38, "P": 0.92, "price": 370.0},
        "أمباز الفول السوداني": {"CP": 42.5, "DP": 35.8, "SE": 74.0, "NDF": 16.0, "ADF": 11.0, "EE": 2.5, "ASH": 5.8, "Ca": 0.22, "P": 0.60, "price": 410.0},
        "كسب بذرة القطن": {"CP": 36.0, "DP": 29.0, "SE": 65.5, "NDF": 26.0, "ADF": 18.5, "EE": 2.4, "ASH": 6.5, "Ca": 0.24, "P": 0.98, "price": 350.0},
        "كسب الكانولا": {"CP": 37.0, "DP": 30.4, "SE": 68.0, "NDF": 24.0, "ADF": 17.0, "EE": 3.5, "ASH": 7.0, "Ca": 0.65, "P": 1.05, "price": 390.0},
        "مسحوق أسماك 60%": {"CP": 60.5, "DP": 52.0, "SE": 74.0, "NDF": 0.0, "ADF": 0.0, "EE": 8.0, "ASH": 18.0, "Ca": 4.20, "P": 2.60, "price": 950.0},
        "غلوتين الذرة 60%": {"CP": 60.0, "DP": 51.5, "SE": 83.0, "NDF": 11.0, "ADF": 4.5, "EE": 2.5, "ASH": 2.0, "Ca": 0.05, "P": 0.48, "price": 680.0},
    },
    "🚜 المخلفات الزراعية والخشنة": {
        "نخالة قمح (ردة)": {"CP": 15.5, "DP": 11.4, "SE": 56.0, "NDF": 42.0, "ADF": 12.5, "EE": 3.8, "ASH": 5.5, "Ca": 0.14, "P": 1.05, "price": 210.0},
        "دريس برسيم (ألفالفا)": {"CP": 17.5, "DP": 12.6, "SE": 51.0, "NDF": 44.0, "ADF": 33.0, "EE": 2.2, "ASH": 9.2, "Ca": 1.35, "P": 0.26, "price": 240.0},
        "تبن قمح / شعير": {"CP": 4.0, "DP": 1.2, "SE": 34.0, "NDF": 74.0, "ADF": 48.0, "EE": 1.5, "ASH": 8.0, "Ca": 0.35, "P": 0.09, "price": 120.0},
        "قشور فول الصويا": {"CP": 11.5, "DP": 7.6, "SE": 58.0, "NDF": 62.0, "ADF": 44.0, "EE": 2.0, "ASH": 4.8, "Ca": 0.48, "P": 0.18, "price": 220.0},
        "تفل بنجر السكر المجفف": {"CP": 9.2, "DP": 5.8, "SE": 66.0, "NDF": 45.0, "ADF": 24.0, "EE": 0.8, "ASH": 5.2, "Ca": 0.70, "P": 0.10, "price": 230.0},
    },
    "🌰 الزيوت والدهون العلفية": {
        "زيت فول الصويا": {"CP": 0.0, "DP": 0.0, "SE": 205.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1150.0, "desc": "مصدر عالٍ للطاقة والأحماض الدهنية الأساسية (أوميغا 6)"},
        "زيت بذرة زهرة الشمس": {"CP": 0.0, "DP": 0.0, "SE": 204.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1180.0, "desc": "زيت نباتي غني بحمض اللينوليك والطاقة الممثلة"},
        "زيت السمك (Fish Oil)": {"CP": 0.0, "DP": 0.0, "SE": 208.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1450.0, "desc": "غني بأحماض EPA و DHA لتركيبة أعلاف الأسماك والدواجن"},
        "دهن محمي للمجترات (Bypass Fat)": {"CP": 0.0, "DP": 0.0, "SE": 195.0, "NDF": 0.0, "ADF": 0.0, "EE": 85.0, "ASH": 12.0, "Ca": 9.0, "P": 0.0, "price": 1250.0, "desc": "دهون صلبة محمية من التخمر الكرشي لرفع كفاءة الطاقة في الأبقار الحلابة"},
    },
    "🪨 الأملاح والمضافات الغذائية": {
        "الحجر الجيري": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 96.0, "Ca": 38.0, "P": 0.02, "price": 90.0},
        "فوسفات ثنائي الكالسيوم": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 92.0, "Ca": 23.0, "P": 18.0, "price": 620.0},
        "ملح الطعام": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 99.0, "Ca": 0.0, "P": 0.0, "price": 110.0},
        "بيكربونات الصوديوم": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 98.0, "Ca": 0.0, "P": 0.0, "price": 260.0},
        "بريمكس مجترات": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 15.0, "P": 5.0, "price": 1800.0},
        "بريمكس تسمين دواجن": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 12.0, "P": 4.0, "price": 1900.0},
        "بريمكس بياض": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 14.0, "P": 4.0, "price": 1850.0},
        "بريمكس أسماك": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 10.0, "P": 4.0, "price": 2200.0},
        "ليسين نقي": {"CP": 94.0, "DP": 90.0, "SE": 80.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.5, "Ca": 0.0, "P": 0.0, "price": 2400.0},
        "ميثيونين نقي": {"CP": 58.0, "DP": 55.0, "SE": 82.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.5, "Ca": 0.0, "P": 0.0, "price": 3200.0},
    },
}


def _get_ingredient_lookup() -> Dict[str, Dict[str, Any]]:
    lookup: Dict[str, Dict[str, Any]] = {}
    for _, items in BIG_FEEDS_LIBRARY.items():
        if isinstance(items, dict):
            for k, v in items.items():
                if isinstance(v, dict):
                    lookup[k] = dict(v)
    return lookup


def get_oil_ingredients() -> Dict[str, Dict[str, Any]]:
    oil_cat = BIG_FEEDS_LIBRARY.get("🌰 الزيوت والدهون العلفية", {})
    return {k: dict(v) for k, v in oil_cat.items() if isinstance(v, dict)}


MAX_OIL_PERCENTAGE: Dict[str, Dict[str, Any]] = {
    "أبقار_حليب_عالي": {"max": 5.0, "optimal": 2.5, "source": "NRC (2001) Dairy Cattle — إجمالي الدهون ≤ 6-7%"},
    "أبقار_حليب_متوسط": {"max": 4.0, "optimal": 2.0, "source": "NRC (2001) Dairy Cattle"},
    "أبقار_تسمين_مكثف": {"max": 4.5, "optimal": 2.5, "source": "NASEM (2016) Beef Cattle"},
    "أغنام_تسمين_مكثف": {"max": 4.0, "optimal": 2.0, "source": "NRC (2007) Sheep"},
    "أغنام_مرضعات": {"max": 4.0, "optimal": 2.0, "source": "NRC (2007) Sheep"},
    "ماعز_حلابة_عالي": {"max": 4.5, "optimal": 2.0, "source": "NRC (2007) Goats"},
    "إبل_سباق": {"max": 4.0, "optimal": 2.0, "source": "FAO (2010) Camel Nutrition"},
    "خيول_رياضة_مكثف": {"max": 8.0, "optimal": 4.0, "source": "NRC (2007) Horses"},
    "دواجن_بادي": {"max": 5.0, "optimal": 2.5, "source": "NRC (1994) / Cobb-Ross Broiler Guides"},
    "دواجن_نامي": {"max": 6.0, "optimal": 3.5, "source": "NRC (1994) / Cobb-Ross Broiler Guides"},
    "دواجن_ناهي": {"max": 7.0, "optimal": 4.0, "source": "NRC (1994) / Cobb-Ross Broiler Guides"},
    "دواجن_بياض": {"max": 4.0, "optimal": 2.0, "source": "NRC (1994) Layers"},
    "سمان_بادي": {"max": 4.0, "optimal": 2.0, "source": "NRC (1994) Quail"},
    "سمان_بياض": {"max": 3.5, "optimal": 1.5, "source": "NRC (1994) Quail"},
    "أسماك_بادئ": {"max": 10.0, "optimal": 6.0, "source": "NRC (2011) Fish & Shrimp"},
    "أسماك_نمو": {"max": 8.0, "optimal": 5.0, "source": "NRC (2011) Fish & Shrimp"},
    "أسماك_تسمين": {"max": 8.0, "optimal": 5.0, "source": "NRC (2011) Fish & Shrimp"},
    "أرانب_تسمين": {"max": 3.5, "optimal": 1.5, "source": "Lebas / INRA Rabbit Nutrition"},
}


def get_oil_standard(std_key: str) -> Dict[str, Any]:
    if std_key in MAX_OIL_PERCENTAGE:
        return MAX_OIL_PERCENTAGE[std_key]
    for k, v in MAX_OIL_PERCENTAGE.items():
        if std_key and (std_key.startswith(k.split("_")[0]) or k.startswith(std_key.split("_")[0])):
            return v
    return {"max": 5.0, "optimal": 2.5, "source": "المعيار العام للأعلاف"}

# ---------------------------------------------------------------------------
# معايير بدائل الحليب
# ---------------------------------------------------------------------------
MILK_REPLACER_STANDARDS: Dict[str, Dict[str, float]] = {
    "عجول أبقار (Calves)": {"CP": 22.0, "Fat": 18.0, "Lactose": 44.0, "Ca": 0.90, "P": 0.70},
    "حملان أغنام (Lambs)": {"CP": 24.0, "Fat": 24.0, "Lactose": 40.0, "Ca": 1.00, "P": 0.75},
    "جديان ماعز (Kids)": {"CP": 24.0, "Fat": 22.0, "Lactose": 41.0, "Ca": 1.00, "P": 0.75},
    "حيران إبل (Camel Calves)": {"CP": 21.0, "Fat": 20.0, "Lactose": 43.0, "Ca": 0.95, "P": 0.72},
    "أمهار خيول (Foals)": {"CP": 22.0, "Fat": 15.0, "Lactose": 52.0, "Ca": 1.15, "P": 0.85},
}

MILK_REPLACER_INGREDIENTS: Dict[str, Dict[str, float]] = {
    "حليب فرز مجفف (Skim Milk Powder)": {"CP": 34.0, "Fat": 1.0, "Lactose": 51.0, "Ca": 1.25, "P": 0.98, "max": 70.0, "price": 2.80},
    "شرش حلو مجفف (Sweet Whey Powder)": {"CP": 12.5, "Fat": 1.2, "Lactose": 72.0, "Ca": 0.75, "P": 0.70, "max": 45.0, "price": 1.45},
    "مركز بروتين الشرش (WPC-80)": {"CP": 80.0, "Fat": 6.0, "Lactose": 7.0, "Ca": 0.45, "P": 0.40, "max": 35.0, "price": 4.90},
    "دهن نباتي مجفف مستحلب (Spray-Dried Fat)": {"CP": 0.0, "Fat": 65.0, "Lactose": 25.0, "Ca": 0.10, "P": 0.05, "max": 35.0, "price": 2.20},
    "عزل بروتين الصويا المعالج": {"CP": 65.0, "Fat": 1.5, "Lactose": 0.0, "Ca": 0.25, "P": 0.65, "max": 20.0, "price": 2.10},
    "فوسفات أحادي الكالسيوم": {"CP": 0.0, "Fat": 0.0, "Lactose": 0.0, "Ca": 16.0, "P": 21.0, "max": 3.0, "price": 1.10},
    "كربونات الكالسيوم النقية": {"CP": 0.0, "Fat": 0.0, "Lactose": 0.0, "Ca": 38.0, "P": 0.0, "max": 3.0, "price": 0.45},
    "ليسين + ميثيونين + فيتامينات": {"CP": 75.0, "Fat": 0.0, "Lactose": 10.0, "Ca": 2.0, "P": 0.5, "max": 5.0, "price": 5.50},
}

# ---------------------------------------------------------------------------
# دوال الاحتياجات الغذائية لكل قطاع حيواني
# ---------------------------------------------------------------------------
def get_cattle_requirements(prod_type: str, milk_yield: float = 20.0, weight_kg: float = 500.0) -> AnimalRequirement:
    w = max(50.0, float(weight_kg or 500.0))
    m = max(0.0, float(milk_yield or 20.0))
    presets = {
        "حليب_عالي": AnimalRequirement(DP=13.5 + min(3.0, m * 0.06), CP=18.2 + min(2.5, m * 0.05), SE=68.5, NDF=28.0, ADF=17.5, EE=4.8, ASH=7.2, Ca=0.78, P=0.45, name_ar=f"أبقار حلابة عالية ({m:.0f} كجم حليب)", reference="NRC (2001) Dairy Cattle", table_ref="Table 2-1a"),
        "حليب_متوسط": AnimalRequirement(DP=11.5, CP=16.0, SE=64.0, NDF=31.0, ADF=19.5, EE=4.2, ASH=7.0, Ca=0.68, P=0.40, name_ar=f"أبقار حلابة متوسطة ({m:.0f} كجم حليب)", reference="NRC (2001) Dairy Cattle", table_ref="Table 2-1b"),
        "حليب_منخفض": AnimalRequirement(DP=9.8, CP=14.0, SE=60.0, NDF=34.0, ADF=21.5, EE=3.8, ASH=6.8, Ca=0.58, P=0.35, name_ar=f"أبقار حلابة منخفضة ({m:.0f} كجم حليب)", reference="NRC (2001) Dairy Cattle", table_ref="Table 2-1c"),
        "تسمين_مكثف": AnimalRequirement(DP=11.8, CP=15.0, SE=73.0, NDF=25.0, ADF=14.0, EE=4.5, ASH=6.5, Ca=0.65, P=0.38, name_ar=f"تسمين عجول مكثف (وزن {w:.0f} كجم)", reference="NASEM (2016) Beef Cattle", table_ref="Nutrient Req. Table"),
        "تسمين_عادي": AnimalRequirement(DP=9.5, CP=12.8, SE=66.0, NDF=32.0, ADF=19.0, EE=3.8, ASH=6.8, Ca=0.52, P=0.32, name_ar=f"تسمين عجول عادي (وزن {w:.0f} كجم)", reference="NASEM (2016) Beef Cattle", table_ref="Growing Cattle"),
        "حمل_أخير": AnimalRequirement(DP=9.2, CP=12.5, SE=58.0, NDF=36.0, ADF=23.0, EE=3.5, ASH=7.0, Ca=0.60, P=0.35, name_ar="أبقار في الثلث الأخير من الحمل", reference="NRC (2001) Dry/Pregnant Cows", table_ref="Late Gestation"),
        "صيانة": AnimalRequirement(DP=7.2, CP=10.2, SE=53.0, NDF=40.0, ADF=26.0, EE=3.0, ASH=7.2, Ca=0.42, P=0.26, name_ar=f"صيانة أبقار (وزن {w:.0f} كجم)", reference="NRC (2001) Maintenance", table_ref="Maintenance"),
    }
    return presets.get(prod_type, presets["حليب_متوسط"])


def get_sheep_requirements(prod_type: str, is_male: bool = True, weight_kg: float = 50.0, litter_size: int = 1) -> AnimalRequirement:
    w = max(10.0, float(weight_kg or 50.0))
    l_bonus = max(0, int(litter_size or 1) - 1) * 1.2
    presets = {
        "تسمين_مكثف": AnimalRequirement(DP=11.5, CP=15.5, SE=68.0, NDF=26.0, ADF=15.0, EE=4.0, ASH=7.0, Ca=0.68, P=0.38, name_ar=f"تسمين حملان مكثف ({w:.0f} كجم)", reference="NRC (2007) Sheep", table_ref="Growing Lambs"),
        "تسمين_عادي": AnimalRequirement(DP=9.8, CP=13.5, SE=62.0, NDF=32.0, ADF=19.0, EE=3.5, ASH=7.2, Ca=0.55, P=0.32, name_ar=f"تسمين حملان عادي ({w:.0f} كجم)", reference="NRC (2007) Sheep", table_ref="Finishing"),
        "حملان_تيد": AnimalRequirement(DP=13.5, CP=18.0, SE=72.0, NDF=22.0, ADF=12.5, EE=4.2, ASH=7.2, Ca=0.80, P=0.45, name_ar="حملان فطام وتسمين مبكر", reference="NRC (2007) Sheep", table_ref="Early Weaning"),
        "مرضعات": AnimalRequirement(DP=11.2 + l_bonus, CP=15.2 + l_bonus * 1.3, SE=64.0, NDF=30.0, ADF=18.0, EE=3.8, ASH=7.5, Ca=0.72, P=0.40, name_ar=f"نعاج مرضعات ({litter_size} مواليد)", reference="NRC (2007) Lactating Ewes", table_ref="Lactation"),
        "حامل_أخير": AnimalRequirement(DP=9.6, CP=13.2, SE=58.0, NDF=34.0, ADF=21.0, EE=3.5, ASH=7.2, Ca=0.62, P=0.35, name_ar="نعاج في الحمل الأخير", reference="NRC (2007) Pregnant Ewes", table_ref="Late Pregnancy"),
        "حامل_متوسط": AnimalRequirement(DP=8.2, CP=11.4, SE=53.0, NDF=38.0, ADF=24.0, EE=3.2, ASH=7.2, Ca=0.48, P=0.28, name_ar="نعاج في الحمل المتوسط", reference="NRC (2007) Pregnant Ewes", table_ref="Mid Pregnancy"),
        "صيانة": AnimalRequirement(DP=7.2, CP=9.8, SE=49.0, NDF=40.0, ADF=26.0, EE=3.0, ASH=7.2, Ca=0.40, P=0.25, name_ar="صيانة أغنام", reference="NRC (2007) Maintenance", table_ref="Maintenance"),
    }
    return presets.get(prod_type, presets["تسمين_عادي" if is_male else "صيانة"])


def get_goat_requirements(prod_type: str, is_male: bool = False, milk_yield: float = 2.0, weight_kg: float = 45.0) -> AnimalRequirement:
    m = max(0.0, float(milk_yield or 2.0))
    presets = {
        "تسمين_جديان": AnimalRequirement(DP=11.5, CP=15.5, SE=66.0, NDF=28.0, ADF=16.0, EE=3.8, ASH=7.0, Ca=0.65, P=0.36, name_ar="تسمين جديان ماعز", reference="NRC (2007) Goats", table_ref="Growing Kids"),
        "تيوس": AnimalRequirement(DP=8.5, CP=11.8, SE=55.0, NDF=36.0, ADF=22.0, EE=3.2, ASH=7.0, Ca=0.48, P=0.28, name_ar="تيوس تربية وصيانة", reference="NRC (2007) Bucks", table_ref="Bucks"),
        "حلابة_عالي": AnimalRequirement(DP=12.8 + min(2.0, m * 0.25), CP=17.2 + min(2.5, m * 0.3), SE=66.0, NDF=29.0, ADF=17.5, EE=4.0, ASH=7.2, Ca=0.75, P=0.42, name_ar=f"ماعز حلابة عالية ({m:.1f} كجم)", reference="NRC (2007) Dairy Goats", table_ref="Lactation High"),
        "حلابة_متوسط": AnimalRequirement(DP=10.8, CP=14.8, SE=61.0, NDF=32.0, ADF=19.5, EE=3.6, ASH=7.0, Ca=0.64, P=0.36, name_ar=f"ماعز حلابة متوسطة ({m:.1f} كجم)", reference="NRC (2007) Dairy Goats", table_ref="Lactation Med"),
        "حامل_أخير": AnimalRequirement(DP=9.8, CP=13.5, SE=58.0, NDF=34.0, ADF=21.0, EE=3.4, ASH=7.0, Ca=0.62, P=0.35, name_ar="ماعز في الحمل الأخير", reference="NRC (2007) Does", table_ref="Late Gestation"),
        "صيانة": AnimalRequirement(DP=7.4, CP=10.2, SE=50.0, NDF=39.0, ADF=25.0, EE=3.0, ASH=7.0, Ca=0.42, P=0.26, name_ar="صيانة ماعز", reference="NRC (2007) Maintenance", table_ref="Maintenance"),
    }
    return presets.get(prod_type, presets["حلابة_متوسط"])


def get_camel_requirements(prod_type: str, weight_kg: float = 400.0, milk_yield: float = 5.0) -> AnimalRequirement:
    presets = {
        "نمو": AnimalRequirement(DP=10.5, CP=14.0, SE=63.0, NDF=33.0, ADF=20.0, EE=3.5, ASH=7.5, Ca=0.62, P=0.36, name_ar="نمو حيران الإبل", reference="FAO (2010) Camel Nutrition", table_ref="Growing Camels"),
        "تسمين": AnimalRequirement(DP=9.8, CP=13.2, SE=66.0, NDF=30.0, ADF=18.0, EE=3.8, ASH=7.2, Ca=0.55, P=0.32, name_ar="تسمين الإبل", reference="FAO (2010) Camel Fattening", table_ref="Fattening"),
        "حليب": AnimalRequirement(DP=10.8, CP=14.5, SE=62.0, NDF=34.0, ADF=21.0, EE=3.6, ASH=7.5, Ca=0.65, P=0.38, name_ar=f"نوق حلابة ({milk_yield:.1f} كجم)", reference="FAO (2010) Lactating Camels", table_ref="Lactation"),
        "سباق": AnimalRequirement(DP=11.2, CP=14.8, SE=69.0, NDF=28.0, ADF=16.5, EE=4.0, ASH=7.2, Ca=0.60, P=0.36, name_ar="إبل السباق والعمل", reference="FAO (2010) Racing Camels", table_ref="Work/Racing"),
        "صيانة": AnimalRequirement(DP=7.5, CP=10.0, SE=52.0, NDF=40.0, ADF=26.0, EE=3.0, ASH=7.5, Ca=0.45, P=0.26, name_ar="صيانة الإبل", reference="FAO (2010) Maintenance", table_ref="Maintenance"),
    }
    return presets.get(prod_type, presets["صيانة"])


def get_horse_requirements(prod_type: str, weight_kg: float = 450.0) -> AnimalRequirement:
    presets = {
        "رياضة_مكثف": AnimalRequirement(DP=10.8, CP=14.2, SE=72.0, NDF=28.0, ADF=16.0, EE=5.0, ASH=7.0, Ca=0.65, P=0.38, name_ar="خيول الرياضة والجهد المكثف", reference="NRC (2007) Nutrient Requirements of Horses", table_ref="Intense Exercise"),
        "رياضة_عادي": AnimalRequirement(DP=9.2, CP=12.4, SE=65.0, NDF=32.0, ADF=19.0, EE=4.2, ASH=7.0, Ca=0.55, P=0.32, name_ar="خيول الركوب والعمل المعتدل", reference="NRC (2007) Horses", table_ref="Moderate Exercise"),
        "نمو_أمهار": AnimalRequirement(DP=12.2, CP=16.0, SE=70.0, NDF=27.0, ADF=15.5, EE=4.2, ASH=7.5, Ca=0.82, P=0.48, name_ar="نمو الأمهار (Growing Foals)", reference="NRC (2007) Growing Horses", table_ref="Growing"),
        "مرضعات": AnimalRequirement(DP=11.0, CP=14.5, SE=67.0, NDF=30.0, ADF=17.5, EE=4.5, ASH=7.5, Ca=0.72, P=0.42, name_ar="أفراس مرضعات (Lactating Mares)", reference="NRC (2007) Lactation", table_ref="Lactation"),
        "صيانة": AnimalRequirement(DP=7.2, CP=9.8, SE=54.0, NDF=38.0, ADF=24.0, EE=3.2, ASH=7.0, Ca=0.42, P=0.26, name_ar="صيانة الخيول", reference="NRC (2007) Maintenance", table_ref="Maintenance"),
    }
    return presets.get(prod_type, presets["صيانة"])


def get_poultry_requirements(strain: str = "لاحم", age_weeks: int = 1) -> AnimalRequirement:
    age = max(1, int(age_weeks or 1))
    if strain == "بياض":
        return AnimalRequirement(DP=15.5, CP=18.0, SE=72.0, NDF=14.0, ADF=6.0, EE=3.8, ASH=12.5, Ca=3.60, P=0.45, name_ar="دواجن بياض (إنتاج البيض)", reference="NRC (1994) Poultry", table_ref="Laying Hens")
    if age <= 2:
        return AnimalRequirement(DP=20.0, CP=23.0, SE=76.0, NDF=11.0, ADF=4.5, EE=4.5, ASH=6.5, Ca=1.00, P=0.48, name_ar=f"دواجن لاحم — بادي (أسبوع {age})", reference="NRC (1994) / Broiler Guides", table_ref="Starter")
    if age <= 4:
        return AnimalRequirement(DP=18.2, CP=21.0, SE=77.5, NDF=11.5, ADF=5.0, EE=5.0, ASH=6.0, Ca=0.90, P=0.44, name_ar=f"دواجن لاحم — نامي (أسبوع {age})", reference="NRC (1994) / Broiler Guides", table_ref="Grower")
    return AnimalRequirement(DP=16.8, CP=19.5, SE=78.5, NDF=12.0, ADF=5.2, EE=5.5, ASH=5.8, Ca=0.82, P=0.40, name_ar=f"دواجن لاحم — ناهي (أسبوع {age})", reference="NRC (1994) / Broiler Guides", table_ref="Finisher")


def get_quail_requirements(q_type: str = "تسمين", age_weeks: int = 1) -> AnimalRequirement:
    if q_type == "بياض":
        return AnimalRequirement(DP=17.5, CP=20.5, SE=73.0, NDF=13.0, ADF=5.5, EE=4.0, ASH=11.0, Ca=2.80, P=0.45, name_ar="سمان بياض", reference="NRC (1994) Quail", table_ref="Laying Quail")
    return AnimalRequirement(DP=21.5, CP=25.0, SE=75.0, NDF=11.5, ADF=4.8, EE=4.5, ASH=6.8, Ca=0.95, P=0.45, name_ar=f"سمان تسمين (أسبوع {max(1, int(age_weeks or 1))})", reference="NRC (1994) Quail", table_ref="Growing Quail")


def get_fish_requirements(species: str = "البلطي النيلي", stage: str = "نمو") -> AnimalRequirement:
    if "بادئ" in stage or "زريعة" in stage:
        return AnimalRequirement(DP=34.0, CP=40.0, SE=74.0, NDF=10.0, ADF=4.0, EE=7.5, ASH=9.5, Ca=1.20, P=0.75, name_ar=f"{species} — بادئ زريعة", reference="NRC (2011) Fish Nutrition", table_ref="Fry/Starter")
    if "تسمين" in stage:
        return AnimalRequirement(DP=24.0, CP=29.0, SE=71.0, NDF=14.0, ADF=6.0, EE=6.5, ASH=8.5, Ca=0.95, P=0.60, name_ar=f"{species} — تسمين", reference="NRC (2011) Fish Nutrition", table_ref="Grow-out")
    return AnimalRequirement(DP=27.0, CP=32.5, SE=72.0, NDF=13.0, ADF=5.5, EE=6.8, ASH=8.8, Ca=1.00, P=0.65, name_ar=f"{species} — نمو", reference="NRC (2011) Fish Nutrition", table_ref="Juvenile/Growth")


def get_rabbit_requirements(r_type: str = "تسمين", weight_kg: float = 4.0) -> AnimalRequirement:
    presets = {
        "تسمين": AnimalRequirement(DP=12.8, CP=16.5, SE=63.0, NDF=32.0, ADF=16.5, EE=3.5, ASH=7.5, Ca=0.85, P=0.45, name_ar="تسمين أرانب", reference="NRC / INRA Rabbit Standards", table_ref="Growing Rabbits"),
        "حليب": AnimalRequirement(DP=14.2, CP=18.0, SE=66.0, NDF=29.0, ADF=14.5, EE=4.0, ASH=8.0, Ca=1.05, P=0.55, name_ar="أمهات أرانب مرضعات", reference="NRC / INRA Rabbit Standards", table_ref="Lactating Does"),
        "صيانة": AnimalRequirement(DP=9.5, CP=12.8, SE=55.0, NDF=36.0, ADF=19.0, EE=2.8, ASH=7.0, Ca=0.65, P=0.35, name_ar="صيانة أرانب", reference="NRC / INRA Rabbit Standards", table_ref="Maintenance"),
    }
    return presets.get(r_type, presets["تسمين"])


def get_default_selections(animal: str, prod: str, req: Any = None) -> List[str]:
    if animal in ("أبقار", "أغنام", "ماعز", "إبل", "خيول"):
        return ["ذرة صفراء", "شعير مطحون", "كسب فول صويا 44%", "نخالة قمح (ردة)", "دريس برسيم (ألفالفا)", "الحجر الجيري", "فوسفات ثنائي الكالسيوم", "ملح الطعام", "بريمكس مجترات"]
    if animal == "دواجن":
        return ["ذرة صفراء", "كسب فول صويا 48%", "زيت فول الصويا", "الحجر الجيري", "فوسفات ثنائي الكالسيوم", "ملح الطعام", "بريمكس تسمين دواجن" if prod == "لاحم" else "بريمكس بياض", "ليسين نقي", "ميثيونين نقي"]
    if animal == "أسماك":
        return ["مسحوق أسماك 60%", "كسب فول صويا 44%", "قمح محلي", "زيت السمك (Fish Oil)", "فوسفات ثنائي الكالسيوم", "بريمكس أسماك"]
    return ["ذرة صفراء", "كسب فول صويا 44%", "نخالة قمح (ردة)", "الحجر الجيري", "فوسفات ثنائي الكالسيوم", "ملح الطعام"]

# ---------------------------------------------------------------------------
# شريط القياس وصور الحيوانات
# ---------------------------------------------------------------------------
ANIMAL_PHOTOS: Dict[str, str] = {
    "أبقار": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/0c/Cow_female_black_white.jpg/1024px-Cow_female_black_white.jpg",
    "أغنام": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8a/Sheep_in_lesser_himalayas.JPG/1024px-Sheep_in_lesser_himalayas.JPG",
    "ماعز": "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b2/Goat_chewing_a_can_%28cropped%29.jpg/1024px-Goat_chewing_a_can_%28cropped%29.jpg",
    "إبل": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4e/Camel_in_Dubai.jpg/1024px-Camel_in_Dubai.jpg",
    "خيول": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/de/Nokota_Horses_cropped.jpg/1024px-Nokota_Horses_cropped.jpg",
    "دواجن": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1a/Hen_in_a_field.jpg/1024px-Hen_in_a_field.jpg",
    "أسماك": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1e/Tilapia_nilotica.jpg/1024px-Tilapia_nilotica.jpg",
    "أرانب": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3f/Oryctolagus_cuniculus_Tasmania_2.jpg/1024px-Oryctolagus_cuniculus_Tasmania_2.jpg",
    "سمان": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8b/Coturnix_coturnix_%28aka%29.jpg/1024px-Coturnix_coturnix_%28aka%29.jpg",
}


def draw_tape_guide(animal: str, heart_girth_cm: float, body_length_cm: float) -> Optional[bytes]:
    if not PIL_AVAILABLE:
        return None
    try:
        w, h = 640, 240
        img = Image.new("RGB", (w, h), "#f1f8e9")
        draw = ImageDraw.Draw(img)
        draw.rectangle([8, 8, w - 8, h - 8], outline="#2e7d32", width=3)

        # رسم مخطط شريط القياس مع الأسهم: محيط الصدر (Heart Girth) وطول الجسم (Body Length)
        bx0, by0, bx1, by1 = 150, 65, 490, 165
        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=24, fill="#c8e6c9", outline="#1b5e20", width=3)

        # سهم طول الجسم أفقي
        draw.line([bx0, 40, bx1, 40], fill="#c62828", width=3)
        draw.polygon([(bx0, 40), (bx0 + 12, 34), (bx0 + 12, 46)], fill="#c62828")
        draw.polygon([(bx1, 40), (bx1 - 12, 34), (bx1 - 12, 46)], fill="#c62828")
        draw.text((245, 16), _safe_ar(f"طول الجسم: {body_length_cm:.0f} سم"), fill="#c62828")

        # سهم محيط الصدر رأسي حول الصدر
        gx = 380
        draw.line([gx, by0 - 12, gx, by1 + 12], fill="#1565c0", width=3)
        draw.polygon([(gx, by0 - 12), (gx - 6, by0), (gx + 6, by0)], fill="#1565c0")
        draw.polygon([(gx, by1 + 12), (gx - 6, by1), (gx + 6, by1)], fill="#1565c0")
        draw.text((395, 105), _safe_ar(f"محيط الصدر: {heart_girth_cm:.0f} سم"), fill="#0d47a1")

        draw.text((24, 195), _safe_ar(f"القطاع: {animal} — شريط القياس التقريبي للوزن الحي"), fill="#1b5e20")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None


def estimate_weight_from_tape(animal: str, heart_girth_cm: float, body_length_cm: float) -> float:
    hg = max(10.0, float(heart_girth_cm or 100.0))
    bl = max(10.0, float(body_length_cm or 100.0))
    if animal == "أبقار":
        # صيغة شفر / تقريب محيط الصدر وطول الجسم (كجم)
        return round(((hg ** 2) * bl) / 10840.0, 1)
    if animal in ("أغنام", "ماعز"):
        return round(((hg ** 2) * bl) / 9600.0, 1)
    if animal == "إبل":
        return round(hg * bl * 0.00055 * 100.0, 1)
    if animal == "خيول":
        return round(((hg ** 2) * bl) / 11877.0, 1)
    return round(hg * 0.8, 1)


def weight_tape_widget(animal: str, key_prefix: str = "tape", default_weight: float = 400.0) -> float:
    mode = st.radio(
        f"📏 طريقة تحديد الوزن ({animal}):",
        ["إدخال مباشر", "شريط قياس (محيط الصدر والطول)"],
        horizontal=True,
        key=f"{key_prefix}_mode",
    )
    if mode == "إدخال مباشر":
        return float(
            st.number_input(
                f"⚖️ الوزن الحي ({animal} — كجم):",
                min_value=5.0,
                max_value=1200.0,
                value=float(default_weight),
                step=5.0,
                key=f"{key_prefix}_direct",
            )
        )

    c1, c2 = st.columns(2)
    with c1:
        hg = st.number_input("محيط الصدر (سم):", 25.0, 280.0, 150.0 if animal in ("أبقار", "إبل", "خيول") else 80.0, 1.0, key=f"{key_prefix}_hg")
    with c2:
        bl = st.number_input("طول الجسم (سم):", 25.0, 280.0, 145.0 if animal in ("أبقار", "إبل", "خيول") else 75.0, 1.0, key=f"{key_prefix}_bl")

    est = estimate_weight_from_tape(animal, hg, bl)
    st.info(f"📐 الوزن التقديري بشريط القياس: **{est:.1f} كجم**")
    guide_img = draw_tape_guide(animal, hg, bl)
    if guide_img:
        _img_stretch(guide_img, caption=f"مخطط قياس {animal}")
    return float(est)
# ---------------------------------------------------------------------------
# الجزء الثاني (2/4): محركات التركيب والتحسين، الجودة، بدائل الحليب، OCR، الرسوم، و PDF
# ---------------------------------------------------------------------------

def evaluate_difference(diff_pct: float, standard_value: float = 0.0) -> Dict[str, Any]:
    d = float(diff_pct or 0.0)
    ad = abs(d)
    if ad <= 3.0:
        return {"label": "✅ مطابق تماماً", "score": 100}
    if ad <= 8.0:
        return {"label": "🟢 قريب جداً", "score": 88}
    if ad <= 15.0:
        return {"label": "🟡 مقبول", "score": 72}
    if d > 15.0:
        return {"label": "⬆️ أعلى من المعيار", "score": 55}
    return {"label": "⬇️ أقل من المعيار", "score": 50}


def compute_formula_nutrients(formula: Dict[str, float]) -> Dict[str, float]:
    lookup = _get_ingredient_lookup()
    if not formula:
        return {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "ME": 0.0}

    total_pct = sum(max(0.0, float(v or 0.0)) for v in formula.values())
    norm = (100.0 / total_pct) if total_pct > 0 else 0.0

    keys = ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P"]
    totals = {k: 0.0 for k in keys}
    for ing, pct in formula.items():
        w = max(0.0, float(pct or 0.0)) * norm / 100.0
        info = lookup.get(ing)
        if not info:
            # بحث مرن بالاسم الجزئي
            for k_name, v_data in lookup.items():
                if ing and (ing in k_name or k_name in ing):
                    info = v_data
                    break
        if info:
            for k in keys:
                totals[k] += w * float(info.get(k, 0.0) or 0.0)

    out = {k: round(v, 3) for k, v in totals.items()}
    out["ME"] = round(out["SE"] * 41.0, 1)
    return out


def evaluate_quality_weighted(formula: Dict[str, float], standard: Dict[str, float], animal_type: str = "") -> Tuple[float, Dict[str, Any]]:
    actual = compute_formula_nutrients(formula)
    weights = {"CP": 0.25, "DP": 0.25, "SE": 0.25, "Ca": 0.10, "P": 0.10, "NDF": 0.05}
    total_w = 0.0
    weighted_sum = 0.0
    details: Dict[str, Any] = {}

    for k, w in weights.items():
        sv = float((standard or {}).get(k, 0.0) or 0.0)
        if sv <= 0:
            continue
        av = float(actual.get(k, 0.0) or 0.0)
        err_pct = abs(av - sv) / sv * 100.0
        item_score = max(0.0, min(100.0, 100.0 - err_pct * 2.2))
        weighted_sum += item_score * w
        total_w += w
        details[k] = {"standard": sv, "actual": av, "score": round(item_score, 1)}

    p_val = float(actual.get("P", 0.0) or 0.0)
    ca_val = float(actual.get("Ca", 0.0) or 0.0)
    ca_p = (ca_val / p_val) if p_val > 0 else 1.5
    ratio_penalty = 0.0 if 1.1 <= ca_p <= 2.5 else min(12.0, abs(ca_p - 1.6) * 6.0)

    final_score = round(max(0.0, min(100.0, (weighted_sum / total_w if total_w > 0 else 75.0) - ratio_penalty)), 1)
    return final_score, details


def _normalize_formula(formula: Dict[str, float]) -> Dict[str, float]:
    cleaned = {str(k): max(0.0, float(v or 0.0)) for k, v in (formula or {}).items() if float(v or 0.0) > 0}
    s = sum(cleaned.values())
    if s <= 0:
        return {}
    return {k: round(v * 100.0 / s, 2) for k, v in cleaned.items()}


def auto_formulate_smart(
    selected_ingredients: List[str],
    prices_dict: Dict[str, float],
    standard: Dict[str, float],
    standard_key: str = "",
    basis: str = "DP",
    min_quality: float = 70.0,
    animal_type: str = "",
    production_type: str = "",
) -> Dict[str, Any]:
    lookup = _get_ingredient_lookup()
    ings = [i for i in (selected_ingredients or []) if i in lookup]
    if len(ings) < 2:
        return {"success": False, "message": "يجب اختيار مكونين صالحين على الأقل من المكتبة."}

    n = len(ings)
    c_vec = np.array([float((prices_dict or {}).get(i, lookup[i].get("price", 300.0)) or 300.0) for i in ings], dtype=float)
    std = requirement_to_standard(standard)

    target_prot_key = "DP" if str(basis).upper() == "DP" else "CP"
    prot_target = float(std.get(target_prot_key, std.get("CP", 14.0)) or 14.0)
    se_target = float(std.get("SE", 65.0) or 65.0)

    prot_vec = np.array([float(lookup[i].get(target_prot_key, lookup[i].get("CP", 0.0)) or 0.0) for i in ings], dtype=float)
    se_vec = np.array([float(lookup[i].get("SE", 0.0) or 0.0) for i in ings], dtype=float)

    # تهيئة تركيبة متوازنة مبدئية
    weights = np.ones(n, dtype=float) / n
    used_solver = "Heuristic-Balanced"

    if SCIPY_AVAILABLE and linprog is not None:
        # مجموع النسب = 1 (أي 100%)
        A_eq = np.vstack([np.ones((1, n)), prot_vec.reshape(1, n), se_vec.reshape(1, n)])
        b_eq = np.array([1.0, prot_target, se_target], dtype=float)
        bounds = [(0.0, 0.70) for _ in range(n)]
        try:
            res = linprog(c_vec, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
            if res.success and res.x is not None and np.sum(res.x) > 0:
                weights = np.maximum(0.0, res.x)
                weights = weights / np.sum(weights)
                used_solver = "SciPy HiGHS (LP)"
            else:
                # محاولة تقريبية بقيود غير متساوية مرنة حتى لا يفشل المحرك
                A_ub = np.vstack([-prot_vec.reshape(1, n), -se_vec.reshape(1, n)])
                b_ub = np.array([-prot_target * 0.92, -se_target * 0.92], dtype=float)
                res2 = linprog(c_vec, A_ub=A_ub, b_ub=b_ub, A_eq=np.ones((1, n)), b_eq=np.array([1.0]), bounds=bounds, method="highs")
                if res2.success and res2.x is not None:
                    weights = np.maximum(0.0, res2.x)
                    weights = weights / np.sum(weights)
                    used_solver = "SciPy HiGHS (Relaxed LP)"
        except Exception:
            pass

    if used_solver.startswith("Heuristic"):
        # ترتيب المكونات حسب البروتين والطاقة والسعر
        scores = (prot_vec / max(prot_target, 1.0)) + (se_vec / max(se_target, 1.0)) - (c_vec / 2000.0)
        order = np.argsort(-scores)
        w_tmp = np.zeros(n, dtype=float)
        top_k = min(n, 5)
        allocs = [0.40, 0.25, 0.18, 0.10, 0.07][:top_k]
        for idx_k, orig_idx in enumerate(order[:top_k]):
            w_tmp[orig_idx] = allocs[idx_k]
        weights = w_tmp / np.sum(w_tmp)

    raw_formula = {ings[i]: round(float(weights[i]) * 100.0, 2) for i in range(n) if weights[i] > 0.001}
    formula = _normalize_formula(raw_formula)
    actual_nutrients = compute_formula_nutrients(formula)
    cost = sum((pct / 100.0) * float((prices_dict or {}).get(ing, lookup[ing].get("price", 300.0)) or 300.0) for ing, pct in formula.items())
    quality_score, _ = evaluate_quality_weighted(formula, std, animal_type)

    warning_msg = ""
    if quality_score < float(min_quality or 70.0):
        warning_msg = f"⚠️ درجة الجودة الحالية ({quality_score:.1f}%) أقل من العتبة المطلوبة ({min_quality:.0f}%) — يُنصح بإضافة مكونات بروتين أو طاقة إضافية أو تعديل النسب يدوياً."

    return {
        "success": True,
        "formula": formula,
        "actual_nutrients": actual_nutrients,
        "cost": round(cost, 2),
        "quality_score": quality_score,
        "meets_standard": quality_score >= float(min_quality or 70.0),
        "solver": used_solver,
        "warning": warning_msg,
    }


def analyze_existing_formula(formula: Dict[str, float], animal_type: str, production_type: str) -> Dict[str, Any]:
    norm_formula = _normalize_formula(formula)
    if not norm_formula:
        return {"success": False, "message": "التركيبة فارغة أو جميع النسب تساوي صفراً."}

    lookup = _get_ingredient_lookup()
    actual = compute_formula_nutrients(norm_formula)
    cost_per_ton = sum((pct / 100.0) * float((lookup.get(ing) or {}).get("price", 300.0) or 300.0) for ing, pct in norm_formula.items())

    # اختيار احتياج مرجعي مناسب
    req_fn_map = {
        "أبقار": lambda: get_cattle_requirements(production_type or "حليب_متوسط"),
        "أغنام": lambda: get_sheep_requirements(production_type or "تسمين_عادي"),
        "ماعز": lambda: get_goat_requirements(production_type or "حلابة_متوسط"),
        "إبل": lambda: get_camel_requirements(production_type or "صيانة"),
        "خيول": lambda: get_horse_requirements(production_type or "صيانة"),
        "دواجن": lambda: get_poultry_requirements("لاحم" if "لاحم" in (production_type or "") or not production_type else "بياض"),
        "سمان": lambda: get_quail_requirements("بياض" if "بياض" in (production_type or "") else "تسمين"),
        "أسماك": lambda: get_fish_requirements("البلطي النيلي", production_type or "نمو"),
        "أرانب": lambda: get_rabbit_requirements(production_type or "تسمين"),
    }
    req_obj = req_fn_map.get(animal_type, lambda: get_cattle_requirements("حليب_متوسط"))()
    std = requirement_to_standard(req_obj)
    quality_score, _ = evaluate_quality_weighted(norm_formula, std, animal_type)

    comparison = []
    elem_labels = {"CP": "البروتين الخام CP %", "DP": "البروتين المهضوم DP %", "SE": "مكافئ النشا SE", "NDF": "الألياف المتعادلة NDF %", "Ca": "الكالسيوم Ca %", "P": "الفسفور P %"}
    for k, label in elem_labels.items():
        sv = float(std.get(k, 0.0) or 0.0)
        av = float(actual.get(k, 0.0) or 0.0)
        diff = av - sv
        diff_pct = (diff / sv * 100.0) if sv else 0.0
        ev = evaluate_difference(diff_pct, sv)
        comparison.append({"العنصر": label, "المعيار": sv, "المحسوب": av, "الفرق": diff, "الفرق %": diff_pct, "التقييم": ev["label"]})

    e_share = min(100.0, max(10.0, float(actual.get("SE", 60.0)) * 0.75))
    p_share = min(100.0, max(5.0, float(actual.get("CP", 15.0)) * 2.4))
    p_val = float(actual.get("P", 0.0) or 0.0)
    ca_val = float(actual.get("Ca", 0.0) or 0.0)
    ca_p_ratio = (ca_val / p_val) if p_val > 0 else 0.0

    refs = get_references(animal_type, production_type)
    return {
        "success": True,
        "formula": norm_formula,
        "actual": actual,
        "standard": {"DP": std["DP"], "CP": std["CP"], "SE": std["SE"]},
        "comparison": comparison,
        "quality_score": quality_score,
        "cost_per_ton": round(cost_per_ton, 2),
        "ca_p_ratio": round(ca_p_ratio, 2),
        "energy_share_pct": round(e_share, 1),
        "protein_share_pct": round(p_share, 1),
        "animal_type": animal_type,
        "production_type": production_type,
        "references": refs,
    }


def _parse_ingredients_from_text(text: str) -> Dict[str, float]:
    lookup = _get_ingredient_lookup()
    parsed: Dict[str, float] = {}
    for line in str(text or "").splitlines():
        clean = line.strip()
        if not clean:
            continue
        m = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*%?\s*$", clean)
        if not m:
            continue
        val = float(m.group(1))
        if val <= 0:
            continue
        name_part = clean[: m.start()].strip().rstrip("-%:").strip()
        if not name_part:
            continue
        matched_name = name_part
        for k_name in lookup.keys():
            if name_part.lower() in k_name.lower() or k_name.lower() in name_part.lower():
                matched_name = k_name
                break
        parsed[matched_name] = parsed.get(matched_name, 0.0) + val
    return _normalize_formula(parsed)


def _get_requirement_for_nlp(animal_type: str, production_type: str) -> Dict[str, float]:
    req_map = {
        "أبقار": lambda: get_cattle_requirements(production_type or "حليب_متوسط"),
        "أغنام": lambda: get_sheep_requirements(production_type or "تسمين_عادي"),
        "ماعز": lambda: get_goat_requirements(production_type or "حلابة_متوسط"),
        "إبل": lambda: get_camel_requirements(production_type or "صيانة"),
        "خيول": lambda: get_horse_requirements(production_type or "صيانة"),
        "دواجن": lambda: get_poultry_requirements(production_type or "لاحم"),
        "سمان": lambda: get_quail_requirements(production_type or "تسمين"),
        "أسماك": lambda: get_fish_requirements("البلطي النيلي", production_type or "نمو"),
        "أرانب": lambda: get_rabbit_requirements(production_type or "تسمين"),
    }
    req = req_map.get(animal_type, lambda: get_cattle_requirements("حليب_متوسط"))()
    return {"ME": float(req.ME or req.SE * 41.0), "CP": float(req.CP), "DP": float(req.DP)}


def nlp_optimize_feed(
    selected_ings: List[str],
    ing_data: Dict[str, Dict[str, Any]],
    prices: Dict[str, float],
    animal_type: str = "",
    production_type: str = "",
    price_product: float = 2.5,
) -> Dict[str, Any]:
    ings = [i for i in (selected_ings or []) if i in (ing_data or {})]
    n = len(ings)
    if n < 2:
        return {"success": False, "message": "اختر مكونين على الأقل للتحسين غير الخطي."}

    req_nlp = _get_requirement_for_nlp(animal_type, production_type)
    target_cp = float(req_nlp.get("CP", 15.0) or 15.0)
    target_me = float(req_nlp.get("ME", 2600.0) or 2600.0)

    cp_arr = np.array([float((ing_data[i] or {}).get("CP", 0.0) or 0.0) for i in ings], dtype=float)
    se_arr = np.array([float((ing_data[i] or {}).get("SE", 0.0) or 0.0) for i in ings], dtype=float)
    me_arr = se_arr * 41.0
    cost_arr = np.array([float((prices or {}).get(i, (ing_data[i] or {}).get("price", 300.0)) or 300.0) for i in ings], dtype=float)

    x0 = np.ones(n, dtype=float) / n
    strategy = "SLSQP-Profit"
    warning_msg = ""

    def obj_fn(w):
        w_n = np.maximum(0.0, w)
        s = np.sum(w_n)
        if s <= 1e-9:
            return 1e6
        w_n = w_n / s
        c_kg = float(np.dot(w_n, cost_arr)) / 1000.0
        cp_val = float(np.dot(w_n, cp_arr))
        me_val = float(np.dot(w_n, me_arr))
        penalty = ((cp_val - target_cp) / max(target_cp, 1.0)) ** 2 * 15.0 + ((me_val - target_me) / max(target_me, 1.0)) ** 2 * 15.0
        est_yield_kg = max(0.5, float(price_product) * (0.45 + 0.55 * min(1.2, cp_val / max(target_cp, 1.0))))
        profit = est_yield_kg * float(price_product) - c_kg
        return -profit + penalty

    best_w = x0
    if SCIPY_AVAILABLE and minimize is not None:
        try:
            res = minimize(
                obj_fn,
                x0,
                method="SLSQP",
                bounds=[(0.0, 0.75) for _ in range(n)],
                constraints={"type": "eq", "fun": lambda w: np.sum(w) - 1.0},
            )
            if res.success and res.x is not None and np.sum(res.x) > 0:
                best_w = np.maximum(0.0, res.x)
                best_w = best_w / np.sum(best_w)
            else:
                strategy = "SLSQP-Fallback"
                warning_msg = "تم استخدام تقريب توازني نظراً لحدود المكونات المختارة."
        except Exception:
            strategy = "Heuristic-Fallback"
            warning_msg = "تم استخدام مسار التحسين التوازني البديل."

    formula = {ings[i]: round(float(best_w[i]) * 100.0, 2) for i in range(n) if best_w[i] > 0.001}
    formula = _normalize_formula(formula)
    w_fin = np.array([formula.get(i, 0.0) / 100.0 for i in ings], dtype=float)
    final_cost = float(np.dot(w_fin, cost_arr))
    final_cp = float(np.dot(w_fin, cp_arr))
    final_me = float(np.dot(w_fin, me_arr))
    max_profit = round(max(0.05, float(price_product) * 1.2 - final_cost / 1000.0), 4)

    return {
        "success": True,
        "formula": formula,
        "final_cost": round(final_cost, 4),
        "final_cp": round(final_cp, 2),
        "final_me": round(final_me, 1),
        "max_profit": max_profit,
        "strategy": strategy,
        "warning": warning_msg,
    }


def formulate_milk_replacer(animal_key: str, total_kg: float, selected_names: List[str]) -> Dict[str, Any]:
    std = MILK_REPLACER_STANDARDS.get(animal_key)
    if not std:
        return {"success": False, "message": "معيار بديل الحليب غير معروف."}
    valid = [n for n in (selected_names or []) if n in MILK_REPLACER_INGREDIENTS]
    if len(valid) < 3:
        return {"success": False, "message": "يرجى اختيار 3 مكونات على الأقل لبديل الحليب."}

    n = len(valid)
    raw_w = np.ones(n, dtype=float)
    for idx, name in enumerate(valid):
        info = MILK_REPLACER_INGREDIENTS[name]
        cap = float(info.get("max", 50.0)) / 100.0
        if "Fat" in name or "دهن" in name:
            raw_w[idx] = min(cap, 0.22)
        elif "Skim" in name or "فرز" in name:
            raw_w[idx] = min(cap, 0.45)
        elif "Whey" in name or "شرش" in name:
            raw_w[idx] = min(cap, 0.25)
        else:
            raw_w[idx] = min(cap, 0.08)

    raw_w = raw_w / np.sum(raw_w)
    formula = {valid[i]: round(float(raw_w[i]) * 100.0, 2) for i in range(n)}
    formula = _normalize_formula(formula)

    cp_val = sum((pct / 100.0) * MILK_REPLACER_INGREDIENTS[k]["CP"] for k, pct in formula.items() if k in MILK_REPLACER_INGREDIENTS)
    fat_val = sum((pct / 100.0) * MILK_REPLACER_INGREDIENTS[k]["Fat"] for k, pct in formula.items() if k in MILK_REPLACER_INGREDIENTS)
    ca_val = sum((pct / 100.0) * MILK_REPLACER_INGREDIENTS[k]["Ca"] for k, pct in formula.items() if k in MILK_REPLACER_INGREDIENTS)
    p_val = sum((pct / 100.0) * MILK_REPLACER_INGREDIENTS[k]["P"] for k, pct in formula.items() if k in MILK_REPLACER_INGREDIENTS)
    cost_100kg = sum(pct * MILK_REPLACER_INGREDIENTS[k]["price"] for k, pct in formula.items() if k in MILK_REPLACER_INGREDIENTS)

    cp_err = abs(cp_val - std["CP"]) / max(std["CP"], 1.0) * 100.0
    fat_err = abs(fat_val - std["Fat"]) / max(std["Fat"], 1.0) * 100.0
    quality = round(max(45.0, min(98.5, 100.0 - (cp_err * 0.6 + fat_err * 0.4))), 1)
    ca_p_ratio = round((ca_val / p_val) if p_val > 0 else 1.3, 2)

    return {
        "success": True,
        "animal": animal_type if (animal_type := animal_key) else animal_key,
        "total_kg": float(total_kg),
        "formula": formula,
        "actual": {"CP": round(cp_val, 2), "Fat": round(fat_val, 2), "Ca": round(ca_val, 2), "P": round(p_val, 2)},
        "standard": std,
        "quality_score": quality,
        "ca_p_ratio": ca_p_ratio,
        "cost_per_100kg": round(cost_100kg, 2),
        "warning": "" if quality >= 70.0 else "نسبة البروتين أو الدهن تحتاج ضبطاً إضافياً لمطابقة المعيار بدقة أعلى.",
    }

# ---------------------------------------------------------------------------
# OCR واستخراج المكونات من الصور
# ---------------------------------------------------------------------------
def extract_ingredients_from_image(image_bytes: bytes) -> Dict[str, Any]:
    if not OCR_AVAILABLE or not PIL_AVAILABLE or pytesseract is None or Image is None:
        return {"success": False, "count": 0, "message": "مكتبة OCR أو PIL غير مفعلة في البيئة الحالية."}
    try:
        img = Image.open(io.BytesIO(image_bytes))
        raw_text = pytesseract.image_to_string(img, lang="ara+eng")
        parsed = _parse_ingredients_from_text(raw_text)
        if not parsed:
            return {"success": False, "count": 0, "raw_text": raw_text, "message": "لم يتم التعرف على نسب واضحة في الصورة."}
        return {"success": True, "count": len(parsed), "ingredients": parsed, "raw_text": raw_text}
    except Exception as e:
        return {"success": False, "count": 0, "message": f"خطأ أثناء قراءة الصورة: {e}"}


def render_ocr_correction_ui(ings: Dict[str, float]) -> Dict[str, float]:
    corrected: Dict[str, float] = {}
    for idx, (k, v) in enumerate(ings.items()):
        c1, c2 = st.columns([0.65, 0.35])
        with c1:
            name_val = st.text_input("المكوّن", value=str(k), key=f"ocr_n_{idx}")
        with c2:
            pct_val = st.number_input("النسبة %", 0.0, 100.0, float(v or 0.0), 0.5, key=f"ocr_p_{idx}")
        if name_val.strip() and pct_val > 0:
            corrected[name_val.strip()] = float(pct_val)
    return _normalize_formula(corrected)

# ---------------------------------------------------------------------------
# المراجع والمعادلات المرجعية
# ---------------------------------------------------------------------------
GENERAL_REFERENCES: List[str] = [
    "National Research Council (NRC). Nutrient Requirements of Dairy Cattle (2001) & Beef Cattle (NASEM 2016).",
    "National Research Council (NRC). Nutrient Requirements of Small Ruminants: Sheep, Goats, Cervids, and New World Camelids (2007).",
    "National Research Council (NRC). Nutrient Requirements of Horses (2007) & Poultry (1994) & Fish and Shrimp (2011).",
    "Food and Agriculture Organization (FAO). Camel Nutrition and Feed Formulation Guidelines (2010).",
    "MidWest Plan Service (MWPS-1). Structures and Environment Handbook — Livestock Housing & Ventilation Standards.",
]


def get_references(animal_type: str, production_type: str = "") -> Dict[str, Any]:
    ref_map = {
        "أبقار": {"primary": "NRC (2001) / NASEM (2016) — تغذية الأبقار الحلابة واللحم", "table": "جداول الاحتياجات اليومية للمجترات الكبيرة", "secondary": GENERAL_REFERENCES[:3]},
        "أغنام": {"primary": "NRC (2007) — Nutrient Requirements of Small Ruminants (Sheep)", "table": "جداول النمو والإدرار والحمل في الأغنام", "secondary": GENERAL_REFERENCES[:3]},
        "ماعز": {"primary": "NRC (2007) — Nutrient Requirements of Small Ruminants (Goats)", "table": "جداول الألبان والنمو في الماعز", "secondary": GENERAL_REFERENCES[:3]},
        "إبل": {"primary": "FAO (2010) — تغذية الإبل وإدارة المراعي والأعلاف", "table": "جداول الصيانة والحليب والسباق للإبل", "secondary": GENERAL_REFERENCES[:4]},
        "خيول": {"primary": "NRC (2007) + MWPS-1 — تغذية الخيول وتصميم المرابط", "table": "جداول الجهد الرياضي والنمو والمرابط", "secondary": GENERAL_REFERENCES},
        "دواجن": {"primary": "NRC (1994) + أدلة السلالات التجارية (Ross / Cobb)", "table": "جداول البادي والنامي والناهي والبياض", "secondary": GENERAL_REFERENCES[:3]},
        "سمان": {"primary": "NRC (1994) — Poultry Nutrient Requirements (Quail)", "table": "جداول نمو وإنتاج البيض في السمان", "secondary": GENERAL_REFERENCES[:3]},
        "أسماك": {"primary": "NRC (2011) — Nutrient Requirements of Fish and Shrimp", "table": "جداول البروتين والطاقة للأعلاف المائية", "secondary": GENERAL_REFERENCES[:4]},
        "أرانب": {"primary": "NRC / INRA — تغذية الأرانب التجارية", "table": "جداول التسمين والأمهات المرضعات", "secondary": GENERAL_REFERENCES[:3]},
    }
    return ref_map.get(animal_type, {"primary": GENERAL_REFERENCES[0], "table": "المرجع العام لتغذية الحيوان", "secondary": GENERAL_REFERENCES})


def get_reference_equations(animal_type: str, production_type: str = "") -> Dict[str, str]:
    base = {
        "source": get_references(animal_type, production_type).get("primary", "NRC / FAO"),
        "مكافئ النشا والطاقة": "ME (kcal/kg) ≈ SE (%) × 41.0",
        "نسبة الكالسيوم للفسفور": "Ca:P Ratio = Ca (%) / P (%)",
        "تغطية البروتين": "Protein Coverage (%) = (CP_actual / CP_standard) × 100",
        "example": "مثال تطبيقي: تركيبة تحتوي على 60% ذرة (SE=81) و30% كسب صويا (CP=44) و10% نخالة (SE=56) تعطي مؤشرات متوازنة قابلة للتحسين.",
    }
    if animal_type == "خيول" and "مربط" in str(production_type):
        base["مساحة المربط"] = "Area (m²) = Stall_Width (m) × Stall_Length (m)"
        base["التهوية الصيفية"] = "Vent_Summer (m³/h) = Building_Volume (m³) × ACH_summer (25)"
    return base

# ---------------------------------------------------------------------------
# الرسوم البيانية (Matplotlib + Plotly)
# ---------------------------------------------------------------------------
def _get_ar_font_prop():
    if not MATPLOTLIB_AVAILABLE or fm is None:
        return None
    for path in [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]:
        if os.path.exists(path):
            try:
                return fm.FontProperties(fname=path)
            except Exception:
                pass
    return None


def create_colorful_bar_chart(standard: Dict[str, float], actual: Dict[str, float]) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or plt is None or not standard or not actual:
        return None
    try:
        fp = _get_ar_font_prop()
        keys = [k for k in standard.keys() if k in actual and float(standard.get(k, 0) or 0) > 0][:5]
        if not keys:
            return None
        s_vals = [float(standard[k]) for k in keys]
        a_vals = [float(actual[k]) for k in keys]
        x = np.arange(len(keys))
        w = 0.36

        fig, ax = plt.subplots(figsize=(6.5, 3.8), dpi=150)
        ax.bar(x - w / 2, s_vals, width=w, label=_safe_ar("المعيار"), color="#2e7d32")
        ax.bar(x + w / 2, a_vals, width=w, label=_safe_ar("المحسوب"), color="#1565c0")
        ax.set_xticks(x)
        ax.set_xticklabels([_safe_ar(k) for k in keys], fontproperties=fp)
        ax.set_title(_safe_ar("مقارنة المعيار بالمحسوب"), fontproperties=fp, fontsize=12)
        ax.legend(prop=fp)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="PNG")
        plt.close(fig)
        return buf.getvalue()
    except Exception:
        return None


def create_colorful_pie_chart(formula: Dict[str, float]) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or plt is None or not formula:
        return None
    try:
        fp = _get_ar_font_prop()
        items = [(k, float(v)) for k, v in formula.items() if float(v or 0) > 0]
        if not items:
            return None
        labels = [_safe_ar(k) for k, _ in items]
        sizes = [v for _, v in items]
        fig, ax = plt.subplots(figsize=(6.0, 3.8), dpi=150)
        ax.pie(sizes, labels=labels, autopct="%1.1f%%", startangle=140, textprops={"fontproperties": fp, "fontsize": 8})
        ax.set_title(_safe_ar("توزيع نسب المكونات"), fontproperties=fp, fontsize=12)
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="PNG")
        plt.close(fig)
        return buf.getvalue()
    except Exception:
        return None


def create_radar_chart(standard: Dict[str, float], actual: Dict[str, float]) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or plt is None or not standard or not actual:
        return None
    try:
        fp = _get_ar_font_prop()
        keys = [k for k in standard.keys() if k in actual and float(standard.get(k, 0) or 0) > 0]
        if len(keys) < 3:
            return None
        ratios = [min(1.5, float(actual[k]) / float(standard[k])) for k in keys]
        angles = np.linspace(0, 2 * np.pi, len(keys), endpoint=False).tolist()
        ratios += ratios[:1]
        angles += angles[:1]

        fig, ax = plt.subplots(figsize=(5.5, 3.8), dpi=150, subplot_kw=dict(polar=True))
        ax.plot(angles, ratios, color="#1b5e20", linewidth=2)
        ax.fill(angles, ratios, color="#4caf50", alpha=0.25)
        ax.set_thetagrids(np.degrees(angles[:-1]), [_safe_ar(k) for k in keys], fontproperties=fp)
        ax.set_title(_safe_ar("مؤشر التغطية النسبي"), fontproperties=fp, fontsize=11, pad=12)
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="PNG")
        plt.close(fig)
        return buf.getvalue()
    except Exception:
        return None


def create_gauge_chart(quality: float) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or plt is None:
        return None
    try:
        fp = _get_ar_font_prop()
        q = max(0.0, min(100.0, float(quality or 0.0)))
        fig, ax = plt.subplots(figsize=(5.5, 3.2), dpi=150)
        color = "#2e7d32" if q >= 70.0 else "#c62828"
        ax.barh([0], [100], color="#e0e0e0", height=0.35)
        ax.barh([0], [q], color=color, height=0.35)
        ax.set_xlim(0, 100)
        ax.set_yticks([])
        ax.set_xlabel(_safe_ar(f"درجة الجودة: {q:.1f}%"), fontproperties=fp, fontsize=11)
        ax.set_title(_safe_ar("مقياس جودة التركيبة"), fontproperties=fp, fontsize=12)
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="PNG")
        plt.close(fig)
        return buf.getvalue()
    except Exception:
        return None


def create_ca_p_ratio_chart(ca_val: float, p_val: float) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or plt is None:
        return None
    try:
        fp = _get_ar_font_prop()
        fig, ax = plt.subplots(figsize=(5.5, 3.2), dpi=150)
        ax.bar([_safe_ar("Ca %"), _safe_ar("P %")], [float(ca_val or 0.0), float(p_val or 0.0)], color=["#1565c0", "#e65100"])
        ratio = (float(ca_val or 0.0) / float(p_val)) if float(p_val or 0.0) > 0 else 0.0
        ax.set_title(_safe_ar(f"الكالسيوم والفسفور (النسبة Ca:P = {ratio:.2f})"), fontproperties=fp, fontsize=11)
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="PNG")
        plt.close(fig)
        return buf.getvalue()
    except Exception:
        return None


def create_quality_breakdown_chart(details: Dict[str, Any]) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or plt is None or not details:
        return None
    try:
        fp = _get_ar_font_prop()
        keys = list(details.keys())
        scores = [float((details[k] or {}).get("score", 0.0)) for k in keys]
        fig, ax = plt.subplots(figsize=(6.0, 3.4), dpi=150)
        ax.barh([_safe_ar(k) for k in keys], scores, color="#2e7d32")
        ax.set_xlim(0, 100)
        ax.set_title(_safe_ar("تفصيل نقاط الجودة حسب العنصر"), fontproperties=fp, fontsize=11)
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="PNG")
        plt.close(fig)
        return buf.getvalue()
    except Exception:
        return None


def create_nlp_profit_curve(result: Dict[str, Any], nlp_sel: List[str], ing_data: Dict[str, Any], nlp_prices: Dict[str, float]):
    if not PLOTLY_AVAILABLE or go is None:
        return None
    try:
        base_cost = float((result or {}).get("final_cost", 300.0) or 300.0)
        base_profit = float((result or {}).get("max_profit", 1.0) or 1.0)
        scales = np.linspace(0.85, 1.15, 25)
        costs = base_cost * scales
        profits = [max(0.0, base_profit - (c - base_cost) / 1000.0) for c in costs]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=costs, y=profits, mode="lines+markers", name="منحنى الربحية مقابل التكلفة"))
        fig.update_layout(
            title="منحنى الربحية التقديري (NLP Sensitivity)",
            xaxis_title="تكلفة الطن ($/ton)",
            yaxis_title="الربح التقديري ($)",
            height=380,
        )
        return fig
    except Exception:
        return None


def chart_fig_to_png_bytes(fig: Any) -> Optional[bytes]:
    if fig is None:
        return None
    try:
        if hasattr(fig, "to_image"):
            return fig.to_image(format="png", width=900, height=500, scale=1.5)
    except Exception:
        return None
    return None

# ---------------------------------------------------------------------------
# محرك PDF والختم والتوقيع وحقوق الملكية
# ---------------------------------------------------------------------------
def _get_font_name() -> str:
    if not REPORTLAB_AVAILABLE:
        return "Helvetica"
    candidates = [
        ("ArabicFont", "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"),
        ("ArabicFont", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for fname, fpath in candidates:
        if os.path.exists(fpath):
            try:
                if fname not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(TTFont(fname, fpath))
                return fname
            except Exception:
                pass
    return "Helvetica"


def _load_first_existing_b64(paths_tuple) -> Optional[str]:
    for p in paths_tuple or ():
        if p and os.path.exists(p) and os.path.getsize(p) > 0:
            try:
                with open(p, "rb") as f:
                    return base64.b64encode(f.read()).decode("utf-8")
            except Exception:
                pass
    return None


def _get_owner_photo_bytes() -> Optional[bytes]:
    for p in ("24027.jpg", "owner.jpg", "owner.png", "14686.jpg") + PHOTO_OPTIONS:
        if p and os.path.exists(p) and os.path.getsize(p) > 0:
            try:
                with open(p, "rb") as f:
                    return f.read()
            except Exception:
                pass
    return None


def _append_pdf_stamp_and_photo_block(story: List[Any], font_name: str, supervisor: str, supervisor_title: str) -> None:
    if not REPORTLAB_AVAILABLE:
        return
    try:
        story.append(Spacer(1, 14))
        story.append(HRFlowable(width="100%", thickness=1.5, color=HexColor("#d4af37")))
        story.append(Spacer(1, 8))

        stamp_lines = [
            _safe_ar("الختم والاعتماد العلمي الرسمي"),
            _safe_ar(OFFICIAL_SIGNATURE),
            _safe_ar(f"{supervisor} — {supervisor_title}"),
            _safe_ar(f"{APP_NAME} ({APP_NAME_EN}) v{APP_VERSION} • تاريخ الإصدار: {datetime.now():%Y-%m-%d}"),
            _safe_ar(DUA_SHORT),
        ]
        stamp_cell_text = "<br/>".join(stamp_lines)
        p_style = ParagraphStyle(
            "stamp_style",
            fontName=font_name,
            fontSize=10,
            alignment=TA_RIGHT,
            textColor=HexColor("#1b5e20"),
            leading=15,
        )
        photo_bytes = _get_owner_photo_bytes()
        if photo_bytes:
            rl_img = RLImage(io.BytesIO(photo_bytes), width=68, height=68)
            tbl = Table([[Paragraph(stamp_cell_text, p_style), rl_img]], colWidths=[415, 80])
        else:
            tbl = Table([[Paragraph(stamp_cell_text, p_style)]], colWidths=[495])

        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), HexColor("#f1f8e9")),
                    ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (0, 0), (0, -1), "RIGHT"),
                    ("ALIGN", (-1, 0), (-1, -1), "CENTER"),
                    ("PADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(tbl)
    except Exception:
        pass


class _PDFGenerator:
    def _draw_page(self, canvas, doc):
        canvas.saveState()
        font_name = _get_font_name()
        w, h = A4
        canvas.setFont(font_name, 9)
        canvas.setFillColor(HexColor("#1b5e20"))
        canvas.drawRightString(w - 40, h - 42, _safe_ar(f"{APP_NAME} — {OFFICIAL_SIGNATURE}"))
        canvas.drawLeftString(40, h - 42, _safe_ar(f"v{APP_VERSION} | {datetime.now():%Y-%m-%d}"))
        canvas.line(40, h - 50, w - 40, h - 50)

        canvas.line(40, 52, w - 40, 52)
        canvas.setFillColor(HexColor("#2e7d32"))
        canvas.drawRightString(w - 40, 36, _safe_ar(f"{DUA_SHORT} • {OFFICIAL_SIGNATURE}"))
        canvas.drawLeftString(40, 36, _safe_ar(f"صفحة {doc.page}"))
        canvas.restoreState()

    def _add_references_page(self, story: List[Any], animal_type: str = "أبقار", production_type: str = "عام"):
        if not REPORTLAB_AVAILABLE:
            return
        font_name = _get_font_name()
        story.append(PageBreak())
        p_title = Paragraph(
            _safe_ar("المراجع العلمية والمعايير المعتمدة"),
            ParagraphStyle("ref_t", fontName=font_name, fontSize=16, alignment=TA_RIGHT, textColor=HexColor("#1b5e20"), spaceAfter=10),
        )
        story.append(p_title)
        refs = get_references(animal_type, production_type)
        p_body = Paragraph(
            _safe_ar(f"المرجع الأساسي: {refs.get('primary', '')}<br/>الجدول: {refs.get('table', '')}"),
            ParagraphStyle("ref_b", fontName=font_name, fontSize=11, alignment=TA_RIGHT, textColor=HexColor("#1a1a1a"), leading=18, spaceAfter=10),
        )
        story.append(p_body)
        for idx, g_ref in enumerate(GENERAL_REFERENCES, 1):
            story.append(
                Paragraph(
                    _safe_ar(f"{idx}. {g_ref}"),
                    ParagraphStyle("ref_i", fontName=font_name, fontSize=10, alignment=TA_RIGHT, textColor=HexColor("#333333"), leading=15, spaceAfter=5),
                )
            )
        _append_pdf_stamp_and_photo_block(story, font_name, SUPERVISOR, SUPERVISOR_TITLE)

    def _build_simple_pdf(self, title: str, rows: List[Tuple[str, str]], animal_type: str = "أبقار", prod_type: str = "عام") -> Optional[bytes]:
        if not REPORTLAB_AVAILABLE:
            return None
        try:
            font_name = _get_font_name()
            buf = io.BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=75, bottomMargin=75)
            story: List[Any] = []
            story.append(
                Paragraph(
                    _safe_ar(title),
                    ParagraphStyle("doc_h", fontName=font_name, fontSize=18, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), spaceAfter=8),
                )
            )
            story.append(HRFlowable(width="100%", thickness=2, color=HexColor("#d4af37")))
            story.append(Spacer(1, 10))
            table_data = [[_safe_ar(k), _safe_ar(v)] for k, v in rows]
            tbl = Table(table_data, colWidths=[170, 325])
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (0, -1), HexColor("#e8f5e9")),
                        ("BOX", (0, 0), (-1, -1), 1.2, HexColor("#2e7d32")),
                        ("INNERGRID", (0, 0), (-1, -1), 0.5, HexColor("#c8e6c9")),
                        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                        ("FONTNAME", (0, 0), (-1, -1), font_name),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            story.append(tbl)
            _append_pdf_stamp_and_photo_block(story, font_name, SUPERVISOR, SUPERVISOR_TITLE)
            self._add_references_page(story, animal_type, prod_type)
            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buf.seek(0)
            return buf.getvalue()
        except Exception:
            return None

    def generate_report(
        self,
        formula: Dict[str, float],
        requirement: Any,
        animal_type: str,
        breed: str,
        cost: float,
        city: str = "—",
        local_cost: float = 0.0,
        local_sym: str = "USD",
        requester_name: str = "",
        protein_basis: str = "DP",
        standard_key: str = "",
        include_charts: bool = True,
        quality_score: float = 0.0,
    ) -> Optional[bytes]:
        rows = [
            ("الحيوان والغرض", f"{animal_type} — {breed}"),
            ("معد التقرير", requester_name or SUPERVISOR),
            ("أساس البروتين", str(protein_basis)),
            ("درجة الجودة", f"{float(quality_score or 0.0):.1f}%"),
            ("التكلفة التقديرية", f"${float(cost or 0.0):.2f}/طن"),
        ]
        for ing, pct in (formula or {}).items():
            rows.append((str(ing), f"{float(pct or 0.0):.2f}%"))
        return self._build_simple_pdf(f"تقرير تركيبة علفية — {animal_type}", rows, animal_type, breed)

    def generate_lab_pdf(self, result: Dict[str, Any], ctx: Optional[Dict[str, Any]] = None) -> Optional[bytes]:
        ctx = ctx or {}
        rows = [
            ("الحيوان والإنتاج", f"{ctx.get('animal', result.get('animal_type', '—'))} — {ctx.get('production', result.get('production_type', '—'))}"),
            ("درجة الجودة", f"{float(result.get('quality_score', 0.0) or 0.0):.1f}%"),
            ("التكلفة للطن", f"${float(result.get('cost_per_ton', 0.0) or 0.0):.2f}"),
            ("نسبة Ca:P", f"{float(result.get('ca_p_ratio', 0.0) or 0.0):.2f}"),
        ]
        for ing, pct in (result.get("formula") or {}).items():
            rows.append((str(ing), f"{float(pct or 0.0):.2f}%"))
        return self._build_simple_pdf("تقرير مختبر تحليل التركيبات العلفية", rows, str(ctx.get("animal", "أبقار")), str(ctx.get("production", "عام")))

    def generate_nlp_math_pdf(self, result: Dict[str, Any], animal: str, prod: str, sel: List[str], ing_data: Dict[str, Any], prices: Dict[str, float]) -> Optional[bytes]:
        rows = [
            ("الحيوان والحالة", f"{animal} — {prod}"),
            ("الاستراتيجية", str(result.get("strategy", "SLSQP"))),
            ("التكلفة النهائية", f"${float(result.get('final_cost', 0.0) or 0.0):.4f}/طن"),
            ("الربح الأقصى التقديري", f"${float(result.get('max_profit', 0.0) or 0.0):.4f}"),
            ("البروتين الخام CP", f"{float(result.get('final_cp', 0.0) or 0.0):.2f}%"),
            ("الطاقة الممثلة ME", f"{float(result.get('final_me', 0.0) or 0.0):.1f} kcal/kg"),
        ]
        for ing, pct in (result.get("formula") or {}).items():
            rows.append((str(ing), f"{float(pct or 0.0):.2f}%"))
        return self._build_simple_pdf(f"تقرير التحسين غير الخطي (NLP) — {animal}", rows, animal, prod)

    def generate_milk_replacer_pdf(self, res: Dict[str, Any]) -> Optional[bytes]:
        rows = [
            ("القطاع المستهدف", str(res.get("animal", "—"))),
            ("الكمية الإجمالية", f"{float(res.get('total_kg', 0.0) or 0.0):.1f} كجم"),
            ("درجة الجودة", f"{float(res.get('quality_score', 0.0) or 0.0):.1f}%"),
            ("نسبة Ca:P", f"{float(res.get('ca_p_ratio', 0.0) or 0.0):.2f}"),
            ("تكلفة 100 كجم", f"${float(res.get('cost_per_100kg', 0.0) or 0.0):.2f}"),
        ]
        for ing, pct in (res.get("formula") or {}).items():
            rows.append((str(ing), f"{float(pct or 0.0):.2f}%"))
        return self._build_simple_pdf("تقرير تركيبة بديل الحليب (Milk Replacer)", rows, "أبقار", "بديل حليب")

    def generate_ocr_report(self, ings: Dict[str, float], nut: Dict[str, float], raw_text: str = "") -> Optional[bytes]:
        rows = [
            ("البروتين الخام CP", f"{float((nut or {}).get('CP', 0.0) or 0.0):.2f}%"),
            ("البروتين المهضوم DP", f"{float((nut or {}).get('DP', 0.0) or 0.0):.2f}%"),
            ("مكافئ النشا SE", f"{float((nut or {}).get('SE', 0.0) or 0.0):.1f}"),
            ("الألياف NDF", f"{float((nut or {}).get('NDF', 0.0) or 0.0):.2f}%"),
        ]
        for k, v in (ings or {}).items():
            rows.append((str(k), f"{float(v or 0.0):.2f}%"))
        return self._build_simple_pdf("تقرير استخراج وتحليل التركيبة بالصور (OCR)", rows, "أبقار", "OCR")


pdf_gen = _PDFGenerator()

# ---------------------------------------------------------------------------
# تخزين غرف التواصل والاستديو ومعدل الطلبات
# ---------------------------------------------------------------------------
CHAT_ROOMS_FILE = "tawor_chat_rooms.json"
STUDIO_DATA_FILE = "tawor_studio_data.json"


def _load_chat_rooms() -> Dict[str, List[Dict[str, Any]]]:
    try:
        if os.path.exists(CHAT_ROOMS_FILE):
            with open(CHAT_ROOMS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {"🌾 النقاش العام": [], "🧬 نقاش علمي": [], "💰 نقاش اقتصادي": []}


def _save_chat_rooms(rooms: Dict[str, List[Dict[str, Any]]]) -> bool:
    try:
        tmp = CHAT_ROOMS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(rooms, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CHAT_ROOMS_FILE)
        return True
    except Exception:
        return False


def create_chat_room(name: str) -> bool:
    clean = _safe_sanitize(name, 60)
    if not clean:
        return False
    rooms = _load_chat_rooms()
    if clean not in rooms:
        rooms[clean] = []
        return _save_chat_rooms(rooms)
    return True


def add_chat_message(room_name: str, user: str, msg: str) -> bool:
    clean_msg = _sanitize_message(msg, 1000)
    if not clean_msg or not room_name:
        return False
    rooms = _load_chat_rooms()
    rooms.setdefault(room_name, []).append(
        {
            "user": _safe_sanitize(user, 50) or "مستخدم",
            "role": st.session_state.get("user_role", "guest"),
            "msg": clean_msg,
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
    )
    rooms[room_name] = rooms[room_name][-200:]
    return _save_chat_rooms(rooms)


def _load_studio() -> Dict[str, List[Dict[str, Any]]]:
    try:
        if os.path.exists(STUDIO_DATA_FILE):
            with open(STUDIO_DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {"videos": [], "slides": [], "notes": []}


def _save_studio(studio_data: Dict[str, Any]) -> bool:
    try:
        tmp = STUDIO_DATA_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(studio_data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STUDIO_DATA_FILE)
        return True
    except Exception:
        return False


def check_rate_limit(bucket: str = "default", max_calls: int = 30, window: int = 60) -> bool:
    now = time.time()
    store = st.session_state.setdefault("_rate_buckets", {})
    arr = [t for t in store.get(bucket, []) if (now - t) < window]
    if len(arr) >= max_calls:
        store[bucket] = arr
        return False
    arr.append(now)
    store[bucket] = arr
    return True
# ---------------------------------------------------------------------------
# الجزء الثالث (3/4): نظام الموافقة على PDF، الفيديو، الحظائر 3D، CSS، وبوابة الدخول
# ---------------------------------------------------------------------------

PDF_REQUESTS_FILE = "tawor_pdf_requests.json"
PDF_STORAGE_DIR = "pdf_storage"
os.makedirs(PDF_STORAGE_DIR, exist_ok=True)


def _load_pdf_requests() -> Dict:
    try:
        if os.path.exists(PDF_REQUESTS_FILE):
            with open(PDF_REQUESTS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and isinstance(data.get("requests"), list):
                    return data
    except Exception:
        pass
    return {"requests": []}


def _save_pdf_requests(data: Dict) -> bool:
    try:
        tmp = PDF_REQUESTS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, PDF_REQUESTS_FILE)
        return True
    except Exception:
        return False


def _resolve_safe_pdf_path(request_id: str) -> Optional[str]:
    try:
        base_dir = os.path.realpath(PDF_STORAGE_DIR)
        safe_id = os.path.basename(str(request_id or "").strip())
        if not safe_id:
            return None
        if not safe_id.endswith(".pdf"):
            safe_id = f"{safe_id}.pdf"
        candidate = os.path.realpath(os.path.join(base_dir, safe_id))
        if os.path.commonpath([base_dir, candidate]) != base_dir:
            return None
        return candidate
    except Exception:
        return None


def create_pdf_request(
    user_name: str,
    user_role: str,
    pdf_bytes: bytes,
    doc_title: str,
    doc_context: Dict = None,
) -> str:
    if not isinstance(pdf_bytes, (bytes, bytearray)) or len(pdf_bytes) == 0:
        return "ERR_EMPTY_PDF"
    try:
        request_id = f"REQ_{datetime.now():%Y%m%d%H%M%S}_{random.randint(100, 999)}"
        pdf_path = _resolve_safe_pdf_path(request_id)
        if not pdf_path:
            return "ERR_INVALID_PATH"
        with open(pdf_path, "wb") as f:
            f.write(bytes(pdf_bytes))

        data = _load_pdf_requests()
        data["requests"].append(
            {
                "id": request_id,
                "user_name": _safe_sanitize(user_name, 50) or "غير محدد",
                "user_role": _safe_sanitize(user_role, 30) or "user",
                "doc_title": _safe_sanitize(doc_title, 100) or "تقرير PDF",
                "doc_context": doc_context if isinstance(doc_context, dict) else {},
                "pdf_path": pdf_path,
                "status": "pending",
                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "reviewed_at": None,
                "rejection_reason": None,
            }
        )
        data["requests"] = data["requests"][-200:]
        if not _save_pdf_requests(data):
            return "ERR_SAVE_FAILED"
        return request_id
    except Exception as e:
        return f"ERR_{e}"


def get_user_pending_request(user_name: str, doc_title: str) -> Optional[Dict]:
    clean_user = _safe_sanitize(user_name, 50)
    clean_title = _safe_sanitize(doc_title, 100)
    data = _load_pdf_requests()
    for req in reversed(data["requests"]):
        if req.get("user_name") == clean_user and req.get("doc_title") == clean_title:
            return req
    return None


def approve_pdf_request(request_id: str) -> bool:
    data = _load_pdf_requests()
    for req in data["requests"]:
        if req.get("id") == request_id:
            req["status"] = "approved"
            req["reviewed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            return _save_pdf_requests(data)
    return False


def reject_pdf_request(request_id: str, reason: str = "") -> bool:
    data = _load_pdf_requests()
    for req in data["requests"]:
        if req.get("id") == request_id:
            req["status"] = "rejected"
            req["reviewed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            req["rejection_reason"] = _safe_sanitize(reason, 200)
            return _save_pdf_requests(data)
    return False


def _read_pdf_bytes(request_id: str) -> Optional[bytes]:
    try:
        path = _resolve_safe_pdf_path(request_id)
        if path and os.path.exists(path):
            with open(path, "rb") as f:
                content = f.read()
                return content if content else None
    except Exception:
        pass
    return None


def render_consultation_buttons(key_suffix: str = ""):
    supervisor = _safe_sanitize(_get_global("SUPERVISOR", SUPERVISOR), 80)
    supervisor_title = _safe_sanitize(_get_global("SUPERVISOR_TITLE", SUPERVISOR_TITLE), 120)
    app_name = _safe_sanitize(_get_global("APP_NAME", APP_NAME), 80)
    wa_raw = str(_get_global("WHATSAPP_NUMBER", "") or "")
    wa_clean = "".join(ch for ch in wa_raw if ch.isdigit())
    owner_email = _safe_sanitize(_get_global("OWNER_EMAIL", ""), 120)

    st.markdown(
        f"""
    <div style="background: linear-gradient(135deg, #fff3e0, #ffe0b2);
                padding: 20px; border-radius: 14px;
                border: 2px solid #e65100; margin: 15px 0;
                direction: rtl; text-align: right;">
        <h4 style="color:#e65100; margin:0 0 12px 0;">
            🌾 للحصول على تركيبات علفية أكثر جودة
        </h4>
        <p style="color:#1a1a1a; margin:0 0 15px 0; font-size:1rem;">
            الرجاء الضغط على الزر أدناه للتواصل مع
            <b style="color:#c62828;">{html.escape(supervisor)}</b><br>
            <span style="color:#1565c0;">{html.escape(supervisor_title)}</span>
        </p>
    </div>
    """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    consult_msg = urllib.parse.quote(f"السلام عليكم {supervisor}،\nأرغب في استشارة حول تركيبة علفية.\nالمنصة: {app_name}")

    with col1:
        if wa_clean:
            wa_url = f"https://wa.me/{wa_clean}?text={consult_msg}"
            st.markdown(
                f'<a href="{wa_url}" target="_blank" rel="noopener noreferrer" style="display:block; padding:14px; background:#25d366; color:white; text-decoration:none; border-radius:10px; text-align:center; font-weight:700; font-size:1rem; border:2px solid #128c7e;">📱 استشارة واتساب</a>',
                unsafe_allow_html=True,
            )
        else:
            st.button("📱 واتساب غير متاح", disabled=True, use_container_width=True, key=f"wa_dis_{key_suffix}")

    with col2:
        if owner_email:
            em_consult = (
                f"mailto:{owner_email}?subject="
                + urllib.parse.quote(f"طلب استشارة - {app_name}")
                + "&body="
                + urllib.parse.quote(f"السلام عليكم {supervisor}،\n\nأرغب في استشارة حول تركيبة علفية.\n\nجزاك الله خيراً")
            )
            st.markdown(
                f'<a href="{em_consult}" style="display:block; padding:14px; background:#1565c0; color:white; text-decoration:none; border-radius:10px; text-align:center; font-weight:700; font-size:1rem; border:2px solid #0d47a1;">✉️ استشارة بريد</a>',
                unsafe_allow_html=True,
            )
        else:
            st.button("✉️ بريد غير متاح", disabled=True, use_container_width=True, key=f"em_dis_{key_suffix}")

    with col3:
        if wa_clean:
            st.markdown(
                f'<a href="tel:+{wa_clean}" style="display:block; padding:14px; background:#c62828; color:white; text-decoration:none; border-radius:10px; text-align:center; font-weight:700; font-size:1rem; border:2px solid #8e0000;">📞 اتصال مباشر</a>',
                unsafe_allow_html=True,
            )
        else:
            st.button("📞 اتصال غير متاح", disabled=True, use_container_width=True, key=f"tel_dis_{key_suffix}")


def render_pdf_download_with_approval(
    pdf_bytes: bytes,
    file_name: str,
    doc_title: str,
    user_role: str,
    user_name: str = "",
    doc_context: Dict = None,
    key_suffix: str = "",
):
    if user_role == "owner":
        if pdf_bytes:
            st.download_button(
                "📄 تحميل PDF (مالك)",
                pdf_bytes,
                file_name=file_name,
                mime="application/pdf",
                use_container_width=True,
                type="primary",
                key=f"pdf_direct_{key_suffix}",
            )
        else:
            st.warning("⚠️ تعذر إنشاء ملف PDF لهذا التقرير")
        return

    resolved_user = _safe_sanitize(user_name or st.session_state.get("chat_username", "مستخدم"), 50) or "مستخدم"
    clean_title = _safe_sanitize(doc_title, 100) or "تقرير PDF"
    existing = get_user_pending_request(resolved_user, clean_title)

    if existing:
        status = existing.get("status")
        if status == "approved":
            pdf_data = _read_pdf_bytes(existing["id"])
            if pdf_data:
                st.success("✅ تمت الموافقة بواسطة المالك — يمكنك التحميل الآن")
                st.download_button(
                    "📄 تحميل PDF (موافق عليه)",
                    pdf_data,
                    file_name=file_name,
                    mime="application/pdf",
                    use_container_width=True,
                    type="primary",
                    key=f"pdf_approved_{key_suffix}",
                )
            else:
                st.error("⚠️ الملف غير متوفر — أعد طلب الموافقة")
                if pdf_bytes and st.button("📤 إرسال ملف جديد للموافقة", use_container_width=True, key=f"pdf_req_reupload_{key_suffix}"):
                    rid = create_pdf_request(resolved_user, user_role, pdf_bytes, clean_title, doc_context)
                    if rid.startswith("REQ_"):
                        st.success(f"✅ تم إرسال الطلب: {rid}")
                        st.rerun()
        elif status == "pending":
            st.warning(f"⏳ طلبك قيد المراجعة من المالك\nرقم الطلب: `{existing['id']}`\nتاريخ الطلب: {existing['created_at']}")
            st.info("💡 سيتم إعلامك عند الموافقة. يمكنك أيضاً التواصل مباشرة مع المشرف")
        elif status == "rejected":
            reason = existing.get("rejection_reason") or "غير محدد"
            st.error(f"❌ تم رفض طلبك\nالسبب: {reason}")
            if pdf_bytes and st.button("🔄 إعادة طلب الموافقة", use_container_width=True, key=f"pdf_req_retry_{key_suffix}"):
                rid = create_pdf_request(resolved_user, user_role, pdf_bytes, clean_title, doc_context)
                if rid.startswith("REQ_"):
                    st.success(f"✅ تم إرسال طلب جديد: {rid}")
                    st.rerun()
                else:
                    st.error(f"❌ فشل إرسال الطلب: {rid}")
    else:
        st.info("🔒 تحميل PDF يتطلب موافقة المالك\nاضغط على الزر لطلب الموافقة")
        if pdf_bytes and st.button("📤 طلب موافقة على تحميل PDF", type="primary", use_container_width=True, key=f"pdf_req_new_{key_suffix}"):
            rid = create_pdf_request(resolved_user, user_role, pdf_bytes, clean_title, doc_context)
            if rid.startswith("REQ_"):
                st.success(f"✅ تم إرسال الطلب: {rid}\nسيتم المراجعة قريباً")
                st.rerun()
            else:
                st.error(f"❌ فشل الطلب: {rid}")

    st.markdown("---")
    render_consultation_buttons(key_suffix)


def render_pdf_requests_admin():
    st.markdown('<div class="section-title">📋 إدارة طلبات PDF</div>', unsafe_allow_html=True)
    data = _load_pdf_requests()
    requests = data.get("requests", [])

    pending = [r for r in requests if r.get("status") == "pending"]
    approved = [r for r in requests if r.get("status") == "approved"]
    rejected = [r for r in requests if r.get("status") == "rejected"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📊 الإجمالي", len(requests))
    c2.metric("⏳ قيد المراجعة", len(pending))
    c3.metric("✅ موافق عليها", len(approved))
    c4.metric("❌ مرفوضة", len(rejected))

    st.markdown("---")
    tab1, tab2, tab3 = st.tabs([f"⏳ قيد المراجعة ({len(pending)})", f"✅ موافق عليها ({len(approved)})", f"❌ مرفوضة ({len(rejected)})"])

    with tab1:
        if not pending:
            st.info("💡 لا توجد طلبات معلقة")
        else:
            for req in reversed(pending):
                req_id = req["id"]
                with st.expander(f"📄 {req['doc_title']} — {req['user_name']} ({req['user_role']}) — {req['created_at']}"):
                    st.markdown(f"**رقم الطلب:** `{req_id}`")
                    st.markdown(f"**المستخدم:** {req['user_name']}")
                    st.markdown(f"**الدور:** {req['user_role']}")
                    st.markdown(f"**المستند:** {req['doc_title']}")
                    st.markdown(f"**التاريخ:** {req['created_at']}")
                    if isinstance(req.get("doc_context"), dict) and req["doc_context"]:
                        st.markdown("**تفاصيل:**")
                        for k, v in req["doc_context"].items():
                            st.markdown(f"- {_safe_sanitize(k, 50)}: {_safe_sanitize(v, 100)}")

                    pdf_preview = _read_pdf_bytes(req_id)
                    if pdf_preview:
                        st.download_button("👁️ معاينة PDF", pdf_preview, file_name=f"{req_id}_preview.pdf", mime="application/pdf", use_container_width=True, key=f"preview_{req_id}")
                    else:
                        st.caption("⚠️ ملف المعاينة غير موجود على القرص")

                    ac1, ac2 = st.columns(2)
                    with ac1:
                        if st.button("✅ موافقة", type="primary", use_container_width=True, key=f"approve_{req_id}"):
                            if approve_pdf_request(req_id):
                                st.success("✅ تمت الموافقة")
                                st.rerun()
                    with ac2:
                        if st.button("❌ رفض", use_container_width=True, key=f"reject_{req_id}"):
                            st.session_state[f"show_reject_{req_id}"] = True

                    if st.session_state.get(f"show_reject_{req_id}"):
                        reason = st.text_input("سبب الرفض:", key=f"reject_reason_{req_id}")
                        if st.button("تأكيد الرفض", key=f"confirm_reject_{req_id}"):
                            if reject_pdf_request(req_id, reason):
                                st.session_state[f"show_reject_{req_id}"] = False
                                st.success("تم الرفض")
                                st.rerun()

    with tab2:
        if not approved:
            st.info("💡 لا توجد طلبات موافق عليها")
        else:
            for req in reversed(approved[-30:]):
                st.markdown(f"✅ **{req['doc_title']}** — {req['user_name']} ({req['created_at']})")

    with tab3:
        if not rejected:
            st.info("💡 لا توجد طلبات مرفوضة")
        else:
            for req in reversed(rejected[-30:]):
                st.markdown(f"❌ **{req['doc_title']}** — {req['user_name']} ({req['created_at']})")
                if req.get("rejection_reason"):
                    st.caption(f"السبب: {req['rejection_reason']}")


def get_intro_video_path() -> Optional[str]:
    for p in ["intro_video.mp4", "intro.mp4", "تعريفي.mp4", "tutorial.mp4", "video/intro.mp4"]:
        if os.path.exists(p):
            return p
    return None


def render_welcome_with_video() -> bool:
    if "video_watched" not in st.session_state:
        st.session_state["video_watched"] = False
    if st.session_state["video_watched"]:
        return False

    video_path = get_intro_video_path()
    st.markdown(
        """
    <div style="background: linear-gradient(135deg, #e8f5e9, #c8e6c9);
                padding: 20px; border-radius: 16px;
                border: 3px solid #2e7d32; margin: 20px 0;
                direction: rtl; text-align: right;">
        <h3 style="color:#1b5e20; margin: 0 0 10px 0;">🎬 مرحباً بك في تاور نولجي</h3>
        <p style="color:#555; margin: 0;">شاهد الفيديو التعريفي لفهم كيفية استخدام المنصة</p>
    </div>
    """,
        unsafe_allow_html=True,
    )

    if video_path:
        try:
            st.video(video_path)
        except Exception as e:
            st.warning(f"⚠️ تعذر تشغيل الفيديو: {e}")
    else:
        st.info("📹 ضع ملف `intro_video.mp4` في مجلد التطبيق ليظهر تلقائياً")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ شاهدت الفيديو — متابعة", type="primary", use_container_width=True, key="video_continue"):
            st.session_state["video_watched"] = True
            st.rerun()
    with col2:
        if st.button("⏭️ تخطي", use_container_width=True, key="video_skip"):
            st.session_state["video_watched"] = True
            st.rerun()

    return True


ANIMAL_IMAGES = dict(ANIMAL_PHOTOS)
ANIMAL_IMAGES["عام"] = ANIMAL_PHOTOS["أبقار"]


@st.cache_data(ttl=3600)
def _load_first_existing_b64(paths_tuple) -> Optional[str]:
    for p in paths_tuple or ():
        if p and os.path.exists(p) and os.path.getsize(p) > 0:
            try:
                with open(p, "rb") as f:
                    return base64.b64encode(f.read()).decode("utf-8")
            except Exception:
                pass
    return None


def get_img_b64(paths) -> Optional[str]:
    if not paths:
        return None
    return _load_first_existing_b64(tuple(paths))


def get_owner_photo() -> Optional[str]:
    return _load_first_existing_b64(("24027.jpg", "owner.jpg", "owner.png", "14686.jpg"))


img_base64 = get_img_b64(_get_global("PHOTO_OPTIONS", ()))
owner_b64 = get_owner_photo()

HORSE_STALL_SCIENCE = {
    "box_standard": {"width": 3.5, "length": 3.5, "area": 12.25, "name_ar": "مربط صندوقي قياسي", "usage": "حصان 500-600 كجم"},
    "box_large": {"width": 4.0, "length": 4.0, "area": 16.0, "name_ar": "مربط كبير", "usage": "حصان >600"},
    "box_foaling": {"width": 4.0, "length": 5.0, "area": 20.0, "name_ar": "مربط ولادة", "usage": "فرس حامل"},
    "box_pony": {"width": 3.0, "length": 3.0, "area": 9.0, "name_ar": "مربط بوني", "usage": "بوني"},
}

HORSE_BARN_SCIENCE = {
    "aisle_width_m": 3.5,
    "ceiling_height_m": 4.0,
    "wall_height_m": 3.5,
    "door_width_m": 1.3,
    "door_height_m": 2.4,
    "front_partition_m": 1.5,
    "side_partition_m": 2.0,
    "bedding_cm": 20,
    "ach_winter": 5,
    "ach_summer": 25,
    "fresh_air_m3h_per_horse": 30,
    "window_area_pct": 0.10,
    "service_room_m2": 25,
    "tack_room_m2": 12,
    "wash_bay_m2": 16,
    "hay_storage_m2": 20,
}


def calculate_horse_barn_scientific(num_horses: int, stall_type: str = "box_standard", include_service: bool = True) -> Dict:
    num_horses = max(1, int(num_horses or 1))
    if stall_type not in HORSE_STALL_SCIENCE:
        stall_type = "box_standard"
    stall = HORSE_STALL_SCIENCE[stall_type]
    sci = HORSE_BARN_SCIENCE

    if num_horses <= 4:
        rows = 1
        stalls_per_row = num_horses
    else:
        rows = 2
        stalls_per_row = (num_horses + 1) // 2

    row_length = stalls_per_row * stall["width"]
    aisle_w = sci["aisle_width_m"]
    building_width = (rows * stall["length"]) + aisle_w + 1.0
    building_length = row_length + 2.0
    stall_area_total = num_horses * stall["area"]
    aisle_area = building_length * aisle_w
    service_area = (
        (sci["service_room_m2"] + sci["tack_room_m2"] + sci["wash_bay_m2"] + sci["hay_storage_m2"])
        if include_service
        else 0.0
    )
    total_area = building_width * building_length + service_area
    building_volume = building_width * building_length * sci["ceiling_height_m"]

    vent_summer = building_volume * sci["ach_summer"]
    vent_winter = building_volume * sci["ach_winter"]
    vent_summer_cfm = vent_summer * 35.3147 / 60.0
    vent_winter_cfm = vent_winter * 35.3147 / 60.0
    tunnel_fans = max(1, int(np.ceil(vent_summer_cfm / 20000.0)))
    side_fans = max(1, int(np.ceil(vent_winter_cfm / 8000.0)))

    wall_area = 2 * building_length * sci["wall_height_m"] + 2 * building_width * sci["wall_height_m"]
    window_area = wall_area * sci["window_area_pct"]
    light_fixtures = max(1, int(np.ceil(total_area / 80.0)))
    water_day = num_horses * 45

    cost_structure = building_width * building_length * 90
    cost_roof = building_width * building_length * 35
    cost_stalls = num_horses * stall["area"] * 180
    cost_aisle_floor = aisle_area * 45
    cost_service = service_area * 40
    cost_ventilation = tunnel_fans * 500 + side_fans * 300
    cost_lighting = light_fixtures * 60
    cost_windows = window_area * 120
    cost_total = round(cost_structure + cost_roof + cost_stalls + cost_aisle_floor + cost_service + cost_ventilation + cost_lighting + cost_windows, 0)

    return {
        "is_horse_barn": True,
        "num_horses": num_horses,
        "stall_type": stall_type,
        "stall_type_ar": stall["name_ar"],
        "stall_width_m": stall["width"],
        "stall_length_m": stall["length"],
        "stall_dimensions": f"{stall['width']}×{stall['length']} م",
        "stall_area_m2": stall["area"],
        "stalls_per_row": stalls_per_row,
        "rows_count": rows,
        "building_width_m": round(building_width, 2),
        "building_length_m": round(building_length, 2),
        "building_height_m": sci["ceiling_height_m"],
        "total_area_m2": round(total_area, 2),
        "volume_m3": round(building_volume, 1),
        "vent_summer_m3h": int(vent_summer),
        "vent_winter_m3h": int(vent_winter),
        "vent_summer_cfm": int(vent_summer_cfm),
        "vent_winter_cfm": int(vent_winter_cfm),
        "tunnel_fans_count": tunnel_fans,
        "side_fans_count": side_fans,
        "tunnel_fans_hp_total": tunnel_fans * 2.0,
        "side_fans_hp_total": side_fans * 1.0,
        "door_dimensions": f"{sci['door_width_m']}×{sci['door_height_m']} م",
        "doors_count": num_horses,
        "window_area_m2": round(window_area, 2),
        "bedding_cm": sci["bedding_cm"],
        "bedding_m3": round(stall_area_total * sci["bedding_cm"] / 100.0, 1),
        "water_per_day_L": water_day,
        "light_fixtures": light_fixtures,
        "lighting_lux": 200,
        "cost_structure_usd": round(cost_structure, 0),
        "cost_roof_usd": round(cost_roof, 0),
        "cost_stalls_usd": round(cost_stalls, 0),
        "cost_aisle_floor_usd": round(cost_aisle_floor, 0),
        "cost_service_usd": round(cost_service, 0),
        "cost_ventilation_usd": round(cost_ventilation, 0),
        "cost_lighting_usd": round(cost_lighting, 0),
        "cost_windows_usd": round(cost_windows, 0),
        "cost_total_usd": cost_total,
        "reference": "NRC (2007) Horses + MWPS-1",
        "standard": {"name_ar": "خيول - مربط علمي"},
        "count": num_horses,
        "length_m": round(building_length, 2),
        "width_m": round(building_width, 2),
        "ridge_height_m": sci["ceiling_height_m"] + 1.5,
        "roof_type": "gable",
        "slope_pct": 25.0,
        "feeders_count": num_horses * 2,
        "drinkers_count": num_horses,
        "feeder_type": "معلف",
        "drinker_type": "حوض",
        "total_feeder_length_m": round(num_horses * 1.2, 1),
        "total_drinker_length_m": round(num_horses * 0.6, 1),
        "cooling_pad_enabled": False,
        "cooling_pad_area_m2": 0,
        "structure_type": "هيكل خشبي/معدني",
        "steel_weight_kg": round(building_width * building_length * 30.0, 0),
        "roof_material": "صاج + عزل",
        "wall_material": "خشب + شبك",
        "floor_material": "خرسانة + نشارة",
        "insulation_area_m2": round((building_width * building_length) + wall_area * 0.6, 2),
        "insulation_thickness_mm": 30,
        "barn_key": "خيول_مربط",
        "vent_flow_summer_m3h": int(vent_summer),
        "vent_flow_winter_m3h": int(vent_winter),
        "vent_flow_summer_cfm": int(vent_summer_cfm),
        "vent_flow_winter_cfm": int(vent_winter_cfm),
        "vent_open_area_m2": round(window_area, 2),
        "ventilation_type": "نفق",
        "tunnel_fan_spec": "120 سم — 20000 CFM",
        "side_fan_spec": "90 سم — 8000 CFM",
        "roof_area_m2": round(building_width * building_length * 1.15, 2),
        "wall_area_m2": round(wall_area, 2),
        "light_hours": 14,
        "light_watts_total": light_fixtures * 60,
        "water_per_head_L": 45,
        "aisle_m": aisle_w,
        "central_aisle": True,
    }


BARN_DESIGN_STANDARDS = {
    "دواجن_لاحم": {"name_ar": "دواجن لاحم", "area_per_head": 0.10, "feeder_cm_per_head": 5.0, "drinker_cm_per_head": 2.5, "height_m": 2.8, "width_m": 12.0, "ach_summer": 60, "ach_winter": 8, "vent_open_ratio": 0.20, "roof_type": "gable", "slope_pct": 20.0, "feeder_type": "خطية", "drinker_type": "حلمات", "aisle_m": 1.2, "central_aisle": True, "structure_type": "هيكل معدني", "roof_material": "ساندوتش", "wall_material": "ستائر", "floor_material": "خرسانة", "insulation_thickness_cm": 5.0, "ventilation_type": "نفق", "tunnel_fan_cfm": 12000, "tunnel_fan_hp": 1.5, "tunnel_fan_diameter_cm": 90, "side_fan_cfm": 5000, "side_fan_hp": 0.75, "cooling_pad_enabled": True, "cooling_pad_m2_per_1000cfm": 0.5, "lighting_lux": 30, "light_hours": 18, "water_per_head_L": 0.25},
    "أبقار": {"name_ar": "أبقار", "area_per_head": 5.0, "feeder_cm_per_head": 70.0, "drinker_cm_per_head": 6.0, "height_m": 4.5, "width_m": 15.0, "ach_summer": 25, "ach_winter": 4, "vent_open_ratio": 0.35, "roof_type": "gable", "slope_pct": 20.0, "feeder_type": "وسطية", "drinker_type": "حوض", "aisle_m": 3.5, "central_aisle": True, "structure_type": "هيكل معدني ثقيل", "roof_material": "صاج", "wall_material": "شبك", "floor_material": "خرسانة", "insulation_thickness_cm": 3.0, "ventilation_type": "تقطيعي", "tunnel_fan_cfm": 20000, "tunnel_fan_hp": 2.0, "tunnel_fan_diameter_cm": 120, "side_fan_cfm": 8000, "side_fan_hp": 1.0, "cooling_pad_enabled": False, "cooling_pad_m2_per_1000cfm": 0.4, "lighting_lux": 200, "light_hours": 16, "water_per_head_L": 80},
    "أغنام": {"name_ar": "أغنام", "area_per_head": 1.5, "feeder_cm_per_head": 35.0, "drinker_cm_per_head": 4.0, "height_m": 3.5, "width_m": 10.0, "ach_summer": 30, "ach_winter": 5, "vent_open_ratio": 0.30, "roof_type": "gable", "slope_pct": 25.0, "feeder_type": "خرسانية", "drinker_type": "حوض", "aisle_m": 2.0, "central_aisle": True, "structure_type": "هيكل معدني", "roof_material": "صاج", "wall_material": "شبك", "floor_material": "خرسانة", "insulation_thickness_cm": 2.5, "ventilation_type": "طبيعي", "tunnel_fan_cfm": 14000, "tunnel_fan_hp": 1.5, "tunnel_fan_diameter_cm": 90, "side_fan_cfm": 6000, "side_fan_hp": 1.0, "cooling_pad_enabled": False, "cooling_pad_m2_per_1000cfm": 0.3, "lighting_lux": 100, "light_hours": 14, "water_per_head_L": 6},
    "إبل": {"name_ar": "إبل", "area_per_head": 10.0, "feeder_cm_per_head": 100.0, "drinker_cm_per_head": 8.0, "height_m": 4.5, "width_m": 15.0, "ach_summer": 20, "ach_winter": 4, "vent_open_ratio": 0.40, "roof_type": "gable", "slope_pct": 20.0, "feeder_type": "مرتفعة", "drinker_type": "حوض كبير", "aisle_m": 4.0, "central_aisle": True, "structure_type": "هيكل ثقيل", "roof_material": "صاج", "wall_material": "شبك", "floor_material": "رمل", "insulation_thickness_cm": 3.0, "ventilation_type": "طبيعي", "tunnel_fan_cfm": 20000, "tunnel_fan_hp": 2.0, "tunnel_fan_diameter_cm": 120, "side_fan_cfm": 8000, "side_fan_hp": 1.0, "cooling_pad_enabled": True, "cooling_pad_m2_per_1000cfm": 0.4, "lighting_lux": 100, "light_hours": 12, "water_per_head_L": 50},
    "سمان": {"name_ar": "سمان", "area_per_head": 0.025, "feeder_cm_per_head": 2.0, "drinker_cm_per_head": 1.0, "height_m": 2.0, "width_m": 6.0, "ach_summer": 50, "ach_winter": 8, "vent_open_ratio": 0.25, "roof_type": "mono", "slope_pct": 15.0, "feeder_type": "خطية", "drinker_type": "حلمات", "aisle_m": 0.8, "central_aisle": False, "structure_type": "خفيف", "roof_material": "ساندوبانل", "wall_material": "شبك", "floor_material": "بطاريات", "insulation_thickness_cm": 4.0, "ventilation_type": "نفق", "tunnel_fan_cfm": 10000, "tunnel_fan_hp": 1.0, "tunnel_fan_diameter_cm": 60, "side_fan_cfm": 4000, "side_fan_hp": 0.75, "cooling_pad_enabled": True, "cooling_pad_m2_per_1000cfm": 0.5, "lighting_lux": 20, "light_hours": 16, "water_per_head_L": 0.06},
    "أرانب": {"name_ar": "أرانب", "area_per_head": 0.30, "feeder_cm_per_head": 8.0, "drinker_cm_per_head": 2.0, "height_m": 2.5, "width_m": 8.0, "ach_summer": 40, "ach_winter": 6, "vent_open_ratio": 0.25, "roof_type": "gable", "slope_pct": 20.0, "feeder_type": "معدنية", "drinker_type": "نبل", "aisle_m": 1.2, "central_aisle": True, "structure_type": "خفيف", "roof_material": "ساندوتش", "wall_material": "شبك", "floor_material": "بطاريات", "insulation_thickness_cm": 3.0, "ventilation_type": "نفق", "tunnel_fan_cfm": 8000, "tunnel_fan_hp": 0.75, "tunnel_fan_diameter_cm": 60, "side_fan_cfm": 3000, "side_fan_hp": 0.5, "cooling_pad_enabled": True, "cooling_pad_m2_per_1000cfm": 0.4, "lighting_lux": 30, "light_hours": 16, "water_per_head_L": 0.35},
}


def calculate_barn_dimensions(key: str, count: int, barn_system: str = "أرضي مفتوح") -> Optional[Dict]:
    std = BARN_DESIGN_STANDARDS.get(key)
    if not std:
        return None
    count = max(1, int(count or 1))
    area = count * float(std["area_per_head"])
    width = max(float(std["width_m"]), 1.0)
    length = max(area / width, 6.0)
    height = max(float(std["height_m"]), 1.0)
    volume = length * width * height
    roof_rise = (width / 2.0) * (float(std["slope_pct"]) / 100.0)
    ridge = height + roof_rise
    roof_area = length * width * 1.15
    wall_area = 2 * length * height + 2 * width * height
    floor_area = length * width

    feeders = max(1, int(np.ceil(count * float(std["feeder_cm_per_head"]) / 300.0)))
    drinkers = max(1, int(np.ceil(count * float(std["drinker_cm_per_head"]) / 200.0)))

    vent_summer = volume * float(std["ach_summer"])
    vent_winter = volume * float(std["ach_winter"])
    vent_summer_cfm = vent_summer * 35.3147 / 60.0
    vent_winter_cfm = vent_winter * 35.3147 / 60.0
    tunnel_fans = max(1, int(np.ceil(vent_summer_cfm / max(float(std.get("tunnel_fan_cfm", 12000.0)), 1.0))))
    side_fans = max(1, int(np.ceil(vent_winter_cfm / max(float(std.get("side_fan_cfm", 5000.0)), 1.0))))

    cooling_pad = 0.0
    if std.get("cooling_pad_enabled", False):
        cooling_pad = round(vent_summer_cfm * float(std.get("cooling_pad_m2_per_1000cfm", 0.4)) / 1000.0, 2)

    light_fixtures = max(1, int(np.ceil(floor_area / 100.0)))
    water_day = count * float(std["water_per_head_L"])

    cost_structure = floor_area * 60
    cost_roof = roof_area * 25
    cost_walls = wall_area * 15
    cost_floor = floor_area * 30
    cost_fans = tunnel_fans * 450 + side_fans * 250
    cost_cooling = cooling_pad * 80
    cost_lighting = light_fixtures * 40
    cost_feeders = feeders * 180
    cost_drinkers = drinkers * 90
    cost_total = round(cost_structure + cost_roof + cost_walls + cost_floor + cost_fans + cost_cooling + cost_lighting + cost_feeders + cost_drinkers, 0)

    return {
        "standard": std,
        "barn_system": barn_system,
        "count": count,
        "total_area_m2": round(area, 2),
        "length_m": round(length, 2),
        "width_m": round(width, 2),
        "height_m": round(height, 2),
        "ridge_height_m": round(ridge, 2),
        "volume_m3": round(volume, 1),
        "roof_type": std["roof_type"],
        "slope_pct": std["slope_pct"],
        "roof_area_m2": round(roof_area, 2),
        "wall_area_m2": round(wall_area, 2),
        "feeders_count": feeders,
        "drinkers_count": drinkers,
        "total_feeder_length_m": round(count * float(std["feeder_cm_per_head"]) / 100.0, 1),
        "total_drinker_length_m": round(count * float(std["drinker_cm_per_head"]) / 100.0, 1),
        "feeder_type": std.get("feeder_type", "خطية"),
        "drinker_type": std.get("drinker_type", "حوض"),
        "vent_flow_summer_m3h": int(vent_summer),
        "vent_flow_winter_m3h": int(vent_winter),
        "vent_flow_summer_cfm": int(vent_summer_cfm),
        "vent_flow_winter_cfm": int(vent_winter_cfm),
        "vent_open_area_m2": round(length * height * float(std["vent_open_ratio"]), 2),
        "ventilation_type": std.get("ventilation_type", "نفق"),
        "tunnel_fans_count": tunnel_fans,
        "tunnel_fan_spec": f"{std['tunnel_fan_diameter_cm']}\" — {std['tunnel_fan_cfm']} CFM",
        "tunnel_fans_hp_total": tunnel_fans * float(std["tunnel_fan_hp"]),
        "side_fans_count": side_fans,
        "side_fan_spec": f"{std['side_fan_cfm']} CFM",
        "side_fans_hp_total": side_fans * float(std["side_fan_hp"]),
        "cooling_pad_area_m2": cooling_pad,
        "cooling_pad_enabled": std.get("cooling_pad_enabled", False),
        "structure_type": std.get("structure_type", "هيكل معدني"),
        "steel_weight_kg": round(floor_area * 25.0, 1),
        "roof_material": std.get("roof_material", "ساندوتش"),
        "wall_material": std.get("wall_material", "ستائر"),
        "floor_material": std.get("floor_material", "خرسانة"),
        "roof_material_area_m2": round(roof_area, 2),
        "insulation_area_m2": round(roof_area + wall_area * 0.6, 2),
        "insulation_thickness_mm": float(std.get("insulation_thickness_cm", 3.0)) * 10,
        "lighting_lux": std.get("lighting_lux", 30),
        "light_hours": std.get("light_hours", 16),
        "light_fixtures": light_fixtures,
        "light_watts_total": 15 * light_fixtures,
        "water_per_head_L": std.get("water_per_head_L", 6),
        "water_per_day_L": round(water_day, 1),
        "cost_structure_usd": round(cost_structure, 0),
        "cost_roof_usd": round(cost_roof, 0),
        "cost_walls_usd": round(cost_walls, 0),
        "cost_floor_usd": round(cost_floor, 0),
        "cost_fans_tunnel_usd": tunnel_fans * 450,
        "cost_fans_side_usd": side_fans * 250,
        "cost_cooling_pad_usd": round(cooling_pad * 80, 0),
        "cost_lighting_usd": light_fixtures * 40,
        "cost_feeders_usd": feeders * 180,
        "cost_drinkers_usd": drinkers * 90,
        "cost_total_usd": cost_total,
        "aisle_m": std.get("aisle_m", 1.5),
        "central_aisle": std.get("central_aisle", True),
        "temp_optimal": 20,
        "barn_key": key,
    }


def create_barn_3d_figure(dims: Dict):
    if not PLOTLY_AVAILABLE or go is None or not isinstance(dims, dict):
        return None
    try:
        std = dims.get("standard") or {"name_ar": "حظيرة"}
        L = max(float(dims.get("length_m", 10.0) or 10.0), 1.0)
        W = max(float(dims.get("width_m", 8.0) or 8.0), 1.0)
        H = max(float(dims.get("height_m", 3.0) or 3.0), 1.0)
        RH = max(float(dims.get("ridge_height_m", H + 1.0) or H + 1.0), H)
        max_dim = max(L, W, RH, 1.0)
        ax_x, ax_y, ax_z = L / max_dim, W / max_dim, max(RH / max_dim, 0.15)

        fig = go.Figure()

        fig.add_trace(
            go.Mesh3d(
                x=[0, L, L, 0],
                y=[0, 0, W, W],
                z=[0, 0, 0, 0],
                i=[0, 0],
                j=[1, 2],
                k=[2, 3],
                color="#d7ccc8",
                opacity=0.7,
                name="Floor",
                hoverinfo="skip",
            )
        )

        for xp in [0, L]:
            fig.add_trace(go.Mesh3d(x=[xp] * 4, y=[0, W, W, 0], z=[0, 0, H, H], i=[0, 0], j=[1, 2], k=[2, 3], color="#a1887f", opacity=0.3, showlegend=False, hoverinfo="skip"))
        for yp in [0, W]:
            fig.add_trace(go.Mesh3d(x=[0, L, L, 0], y=[yp] * 4, z=[0, 0, H, H], i=[0, 0], j=[1, 2], k=[2, 3], color="#a1887f", opacity=0.3, showlegend=False, hoverinfo="skip"))

        if dims.get("roof_type") == "gable":
            fig.add_trace(go.Mesh3d(x=[0, L, L, 0], y=[0, 0, W / 2, W / 2], z=[H, H, RH, RH], i=[0, 0], j=[1, 2], k=[2, 3], color="#8d6e63", opacity=0.55, name="Roof", hoverinfo="skip"))
            fig.add_trace(go.Mesh3d(x=[0, L, L, 0], y=[W / 2, W / 2, W, W], z=[RH, RH, H, H], i=[0, 0], j=[1, 2], k=[2, 3], color="#8d6e63", opacity=0.55, showlegend=False, hoverinfo="skip"))

        fan_count = int(dims.get("tunnel_fans_count", 0) or 0)
        for i in range(min(fan_count, 20)):
            xc = L - 0.05
            yc = (i + 0.5) * (W / max(fan_count, 1))
            fig.add_trace(
                go.Scatter3d(
                    x=[xc], y=[yc], z=[H * 0.5],
                    mode="markers+text",
                    marker=dict(size=15, color="#1976d2", symbol="circle"),
                    text=[f"F{i+1}"],
                    textposition="middle center",
                    textfont=dict(size=8, color="white"),
                    name="Tunnel Fan" if i == 0 else None,
                    showlegend=(i == 0),
                )
            )

        side_count = int(dims.get("side_fans_count", 0) or 0)
        for i in range(min(side_count, 20)):
            xc = (i + 0.5) * (L / max(side_count, 1))
            fig.add_trace(go.Scatter3d(x=[xc], y=[0.1], z=[H * 0.7], mode="markers", marker=dict(size=10, color="#00897b", symbol="diamond"), name="Side Fan" if i == 0 else None, showlegend=(i == 0)))

        aisle = float(dims.get("aisle_m", 1.5) or 1.5)
        fw = 0.6
        if dims.get("central_aisle", True) and W > 8:
            fpos = [W / 2 - aisle / 2 - fw, W / 2 + aisle / 2]
        else:
            fpos = [0.8, W - 1.4]
        for idx, yp in enumerate(fpos):
            if yp < 0 or yp + fw > W or L <= 1.0:
                continue
            xv = [0.5, L - 0.5, L - 0.5, 0.5, 0.5, L - 0.5, L - 0.5, 0.5]
            yv = [yp, yp, yp + fw, yp + fw, yp, yp, yp + fw, yp + fw]
            zv = [0, 0, 0, 0, 0.35, 0.35, 0.35, 0.35]
            ii = [0, 0, 4, 4, 0, 0, 3, 3, 0, 0, 1, 1]
            ji = [1, 2, 6, 7, 4, 5, 2, 6, 3, 7, 5, 6]
            ki = [2, 3, 5, 6, 5, 1, 6, 7, 7, 4, 6, 2]
            fig.add_trace(go.Mesh3d(x=xv, y=yv, z=zv, i=ii, j=ji, k=ki, color="#ff8f00", opacity=0.9, name="Feeder" if idx == 0 else None, showlegend=(idx == 0), hoverinfo="skip"))

        nd = int(dims.get("drinkers_count", 0) or 0)
        for i in range(min(nd, 20)):
            xc = (i + 0.5) * (L / max(nd, 1))
            yc = W - aisle - 0.5 if dims.get("central_aisle", True) else W - 1.5
            fig.add_trace(go.Scatter3d(x=[xc], y=[min(max(yc, 0.2), W - 0.2)], z=[0.4], mode="markers+text", marker=dict(size=10, color="#1976d2", symbol="diamond"), text=[f"W{i+1}"], textposition="top center", textfont=dict(size=8, color="#0d47a1"), name="Drinker" if i == 0 else None, showlegend=(i == 0)))

        count = int(dims.get("count", dims.get("num_horses", 100)) or 100)
        if not dims.get("is_horse_barn"):
            apr = min(20, max(1, int(np.sqrt(max(count, 1)))))
            ax_, ay_, az_ = [], [], []
            for ri in range(apr):
                for ci in range(apr):
                    if len(ax_) > 200:
                        break
                    xp = 0.8 + ci * max(L - 1.6, 0.5) / apr
                    yp = 1.0 + ri * max(W - 2.0, 0.5) / apr
                    ax_.append(xp)
                    ay_.append(yp)
                    az_.append(0.15)
            if ax_:
                fig.add_trace(go.Scatter3d(x=ax_, y=ay_, z=az_, mode="markers", marker=dict(size=2.5, color="#1b5e20", opacity=0.7), name=f"Animals ({count})"))

        if dims.get("is_horse_barn"):
            rows = max(1, int(dims.get("rows_count", 2) or 2))
            per_row = max(1, int(dims.get("stalls_per_row", 5) or 5))
            stall_w = max(float(dims.get("stall_width_m", 3.5) or 3.5), 0.5)
            stall_l = max(float(dims.get("stall_length_m", 3.5) or 3.5), 0.5)
            wall_h = H * 0.75

            for row in range(rows):
                y_offset = 0.5 if row == 0 else max(0.5, W - stall_l - 0.5)
                for col in range(per_row):
                    x_offset = 0.5 + col * stall_w
                    stall_num = col + 1 + row * per_row
                    y_front = y_offset if row == 0 else y_offset + stall_l
                    fig.add_trace(go.Mesh3d(x=[x_offset, x_offset + 0.5, x_offset + 0.5, x_offset], y=[y_front] * 4, z=[0, 0, wall_h, wall_h], i=[0, 0], j=[1, 2], k=[2, 3], color="#8d6e63", opacity=0.6, showlegend=False, hoverinfo="skip"))
                    fig.add_trace(go.Mesh3d(x=[x_offset + stall_w - 0.5, x_offset + stall_w, x_offset + stall_w, x_offset + stall_w - 0.5], y=[y_front] * 4, z=[0, 0, wall_h, wall_h], i=[0, 0], j=[1, 2], k=[2, 3], color="#8d6e63", opacity=0.6, showlegend=False, hoverinfo="skip"))
                    fig.add_trace(go.Mesh3d(x=[x_offset, x_offset + stall_w, x_offset + stall_w, x_offset], y=[y_front] * 4, z=[H * 0.6, H * 0.6, wall_h, wall_h], i=[0, 0], j=[1, 2], k=[2, 3], color="#8d6e63", opacity=0.5, showlegend=False, hoverinfo="skip"))
                    x_right = x_offset + stall_w
                    fig.add_trace(go.Mesh3d(x=[x_right] * 4, y=[y_offset, y_offset + stall_l, y_offset + stall_l, y_offset], z=[0, 0, wall_h, wall_h], i=[0, 0], j=[1, 2], k=[2, 3], color="#6d4c41", opacity=0.55, showlegend=False, hoverinfo="skip"))
                    y_back = y_offset + stall_l if row == 0 else y_offset
                    fig.add_trace(go.Mesh3d(x=[x_offset, x_offset + stall_w, x_offset + stall_w, x_offset], y=[y_back] * 4, z=[0, 0, wall_h, wall_h], i=[0, 0], j=[1, 2], k=[2, 3], color="#6d4c41", opacity=0.55, showlegend=False, hoverinfo="skip"))
                    fig.add_trace(go.Mesh3d(x=[x_offset, x_offset + stall_w, x_offset + stall_w, x_offset], y=[y_offset, y_offset, y_offset + stall_l, y_offset + stall_l], z=[0.05, 0.05, 0.05, 0.05], i=[0, 0], j=[1, 2], k=[2, 3], color="#ffd54f", opacity=0.5, showlegend=False, hoverinfo="skip"))
                    horse_cx = x_offset + stall_w / 2.0
                    horse_cy = y_offset + stall_l / 2.0
                    fig.add_trace(go.Scatter3d(x=[horse_cx], y=[horse_cy], z=[0.7], mode="markers", marker=dict(size=22, color="#5d4037", symbol="square", line=dict(color="#3e2723", width=2)), name="Horse" if row == 0 and col == 0 else None, showlegend=(row == 0 and col == 0), hovertemplate=f"Stall {stall_num}<extra></extra>"))
                    fig.add_trace(go.Scatter3d(x=[horse_cx + 0.3], y=[horse_cy], z=[1.0], mode="markers", marker=dict(size=12, color="#4e342e", symbol="circle"), showlegend=False, hoverinfo="skip"))
                    feed_x = x_offset + stall_w * 0.3
                    y_feed_1 = y_back - 0.2 if row == 0 else y_back + 0.2
                    y_feed_2 = y_back - 0.5 if row == 0 else y_back + 0.5
                    fig.add_trace(go.Mesh3d(x=[feed_x, feed_x + 0.4, feed_x + 0.4, feed_x], y=[y_feed_1, y_feed_1, y_feed_2, y_feed_2], z=[0, 0, 0.5, 0.5], i=[0, 0], j=[1, 2], k=[2, 3], color="#66bb6a", opacity=0.85, showlegend=False, hoverinfo="skip"))
                    water_x = x_offset + stall_w * 0.7
                    fig.add_trace(go.Scatter3d(x=[water_x], y=[y_back - 0.3 if row == 0 else y_back + 0.3], z=[0.3], mode="markers", marker=dict(size=12, color="#1976d2", symbol="circle", line=dict(color="#0d47a1", width=1.5)), showlegend=False, hoverinfo="skip"))
                    fig.add_trace(go.Scatter3d(x=[x_offset + stall_w / 2.0], y=[y_front], z=[wall_h + 0.3], mode="text", text=[f"#{stall_num}"], textfont=dict(size=11, color="#c62828"), showlegend=False))

        fig.update_layout(
            title=dict(text=f"{std.get('name_ar', 'Barn')} — {count} | {L:.1f}x{W:.1f}x{RH:.1f} m", font=dict(size=13, color="#1b5e20"), x=0.5),
            scene=dict(
                xaxis=dict(title="Length (m)", range=[-0.5, L + 0.5]),
                yaxis=dict(title="Width (m)", range=[-0.5, W + 0.5]),
                zaxis=dict(title="Height (m)", range=[0, RH + 0.5]),
                aspectmode="manual",
                aspectratio=dict(x=ax_x, y=ax_y, z=ax_z),
                camera=dict(eye=dict(x=1.5, y=-1.5, z=0.9)),
            ),
            height=max(600, min(900, 600 + int(count / 100))),
            paper_bgcolor="white",
        )
        return fig
    except Exception:
        return None


def generate_barn_pdf_report(dims: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE or not isinstance(dims, dict):
        return None
    try:
        font_name = _get_font_name()
        supervisor = _get_global("SUPERVISOR", SUPERVISOR)
        supervisor_title = _get_global("SUPERVISOR_TITLE", SUPERVISOR_TITLE)

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(
                _safe_ar(text),
                ParagraphStyle("barn_p", fontName=font_name, fontSize=size, alignment=align, textColor=HexColor(color), spaceAfter=6, leading=size * 1.6),
            )

        std = dims.get("standard") or {"name_ar": "حظيرة"}
        story.append(P("تقرير الحظيرة", size=20, align=TA_CENTER, color="#1b5e20"))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor("#d4af37")))
        story.append(Spacer(1, 10))

        if dims.get("is_horse_barn"):
            info = [
                [_safe_ar("النوع"), _safe_ar("مربط خيول علمي")],
                [_safe_ar("عدد الخيول"), _safe_ar(str(dims.get("num_horses", "—")))],
                [_safe_ar("نوع المربط"), _safe_ar(dims.get("stall_type_ar", "—"))],
                [_safe_ar("أبعاد المربط"), _safe_ar(dims.get("stall_dimensions", "—"))],
                [_safe_ar("الصفوف"), _safe_ar(f"{dims.get('rows_count', 1)} صف × {dims.get('stalls_per_row', 1)}")],
                [_safe_ar("المساحة"), _safe_ar(f"{dims.get('total_area_m2', 0)} م²")],
                [_safe_ar("التكلفة التقديرية"), f"${float(dims.get('cost_total_usd', 0.0)):,.0f}"],
                [_safe_ar("المرجع"), _safe_ar(dims.get("reference", "—"))],
            ]
        else:
            info = [
                [_safe_ar("الحيوان"), _safe_ar(std.get("name_ar", "—"))],
                [_safe_ar("العدد"), _safe_ar(str(dims.get("count", "—")))],
                [_safe_ar("المساحة"), _safe_ar(f"{dims.get('total_area_m2', 0)} م²")],
                [_safe_ar("التكلفة التقديرية"), f"${float(dims.get('cost_total_usd', 0.0)):,.0f}"],
            ]

        t = Table(info, colWidths=[160, 330])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), HexColor("#e8f5e9")),
                    ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.6, HexColor("#c8e6c9")),
                    ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                    ("FONTNAME", (0, 0), (-1, -1), font_name),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(t)
        story.append(Spacer(1, 12))

        chart_to_png = _get_global("chart_fig_to_png_bytes", None)
        if callable(chart_to_png):
            try:
                barn_fig = create_barn_3d_figure(dims)
                png_bytes = chart_to_png(barn_fig) if barn_fig is not None else None
                if png_bytes:
                    story.append(RLImage(io.BytesIO(png_bytes), width=460, height=260))
                    story.append(Spacer(1, 10))
            except Exception:
                pass

        _append_pdf_stamp_and_photo_block(story, font_name, supervisor, supervisor_title)
        pdf_gen._add_references_page(story, dims.get("barn_key", "أبقار"), "عام")
        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)
        return buffer.getvalue()
    except Exception:
        return None


# ---------------------------------------------------------------------------
# الجلسة وتنسيق CSS
# ---------------------------------------------------------------------------
def _g(name: str, default=None):
    val = globals().get(name, default)
    return default if val is None else val


def _call_if_exists(name: str, *args, default=None, **kwargs):
    fn = globals().get(name)
    if callable(fn):
        return fn(*args, **kwargs)
    return default


def _render_chart_image(chart_obj, caption: str = ""):
    if not chart_obj:
        return
    try:
        data = chart_obj.getvalue() if hasattr(chart_obj, "getvalue") else chart_obj
        if data:
            st.image(data, caption=caption, use_container_width=True)
    except Exception:
        pass


_APP_NAME = _g("APP_NAME", "تاور نولجي")
_DUA_SHORT = _g("DUA_SHORT", "اللهم بارك لنا فيما رزقتنا")
_DUA_QURAN = _g("DUA_QURAN", "")
_DUA_VISITOR = _g("DUA_VISITOR", "")
_SUPERVISOR = _g("SUPERVISOR", SUPERVISOR)
_SUPERVISOR_TITLE = _g("SUPERVISOR_TITLE", SUPERVISOR_TITLE)
_APP_TAGLINE = _g("APP_TAGLINE", "")
_WHATSAPP_NUMBER = _g("WHATSAPP_NUMBER", "")
_OWNER_EMAIL = _g("OWNER_EMAIL", "")

DEFAULTS = {
    "approved": False,
    "user_role": None,
    "active_formula": {},
    "inventory": {},
    "broiler_farms": {},
    "last_formulation_result": None,
    "last_formulation_context": None,
    "lab_result": None,
    "lab_context": None,
    "horse_barn_dims": None,
    "lab_manual_rows": None,
    "lab_full_proportions": {},
    "edited_result": None,
    "edited_ctx": None,
    "owner_attempts": 0,
    "owner_lock_until": 0.0,
    "formulation_history": [],
    "comments_list": [],
    "last_activity": time.time(),
    "show_new_room": False,
    "shared_comments": f"• مرحباً في {_APP_NAME}\n• {_DUA_SHORT}\n",
    "last_ocr_result": None,
    "last_ocr_nutrients": None,
    "invoices": [],
    "video_watched": False,
}

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

big_feeds_lib = _g("BIG_FEEDS_LIBRARY", {})
if not st.session_state["inventory"] and isinstance(big_feeds_lib, dict):
    for cat in big_feeds_lib.values():
        if isinstance(cat, dict):
            for ing in cat:
                st.session_state["inventory"][ing] = {"quantity": 25.0, "min_threshold": 5.0, "unit": "طن"}


def build_whatsapp_link(formula: Dict, animal: str, quality: float, cost: float) -> str:
    formula = formula or {}
    body = f"🌾 *{_APP_NAME}*\n\n"
    body += f"🐾 {animal or '—'}\n⭐ {float(quality or 0.0):.1f}%\n💰 ${float(cost or 0.0):.2f}/طن\n\n"
    for ing, pct in formula.items():
        body += f"• {ing}: {float(pct or 0.0):.2f}%\n"
    body += f"\n📱 {_SUPERVISOR}"
    num = "".join(ch for ch in str(_WHATSAPP_NUMBER or "") if ch.isdigit())
    return f"https://wa.me/{num}?text={urllib.parse.quote(body)}"


def build_email_link(formula: Dict, animal: str, quality: float, cost: float) -> str:
    formula = formula or {}
    body = f"تركيبة {animal or '—'}\nالجودة: {float(quality or 0.0):.1f}%\nالتكلفة: ${float(cost or 0.0):.2f}/طن\n\n"
    for ing, pct in formula.items():
        body += f"  - {ing}: {float(pct or 0.0):.2f}%\n"
    subject = f"تركيبة — {animal or '—'}"
    email_addr = str(_OWNER_EMAIL or "").strip()
    return f"mailto:{email_addr}?subject={urllib.parse.quote(subject)}&body={urllib.parse.quote(body)}"


def render_share_buttons(formula: Dict, animal: str, quality: float, cost: float, key_suffix: str = ""):
    st.markdown("### 📤 مشاركة")
    c1, c2 = st.columns(2)
    wa = build_whatsapp_link(formula, animal, quality, cost)
    em = build_email_link(formula, animal, quality, cost)
    with c1:
        st.markdown(
            f'<a href="{wa}" target="_blank" rel="noopener noreferrer" style="display:block; padding:12px; background:#25d366; color:#ffffff !important; text-decoration:none; border-radius:10px; text-align:center; font-weight:700;">📱 واتساب</a>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<a href="{em}" style="display:block; padding:12px; background:#1565c0; color:#ffffff !important; text-decoration:none; border-radius:10px; text-align:center; font-weight:700;">✉️ بريد</a>',
            unsafe_allow_html=True,
        )


st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&family=Amiri:wght@400;700&display=swap');
html, body, [data-testid="stAppViewContainer"] {
    font-family: 'Cairo', 'Amiri', sans-serif;
    background: linear-gradient(135deg, #f1f8e9, #e8f5e9);
    color: #1a1a1a;
    direction: rtl;
}
.main-box {
    background: rgba(255,255,255,0.96);
    padding: 32px;
    border-radius: 22px;
    box-shadow: 0 15px 45px rgba(0,0,0,0.12);
    margin-bottom: 70px;
    border: 1px solid rgba(212,175,55,0.25);
}
.dua-main-box {
    background: linear-gradient(135deg, #0d3011, #1b5e20, #2e7d32);
    padding: 34px 28px;
    border-radius: 22px;
    border: 4px solid #d4af37;
    direction: rtl;
    text-align: center;
    margin: 25px 0;
    color: #ffffff;
}
.dua-main-box h3 { color: #d4af37 !important; font-size: 1.9rem; font-weight: 900; }
.dua-main-box .names {
    display: inline-block;
    background: rgba(212,175,55,0.25);
    font-size: 1.65rem;
    font-weight: 900;
    color: #ffeb3b !important;
    margin: 20px 0;
    padding: 16px 30px;
    border: 2px solid #d4af37;
    border-radius: 16px;
    font-family: 'Amiri', serif !important;
}
.dua-main-box p.quran {
    font-family: 'Amiri', serif !important;
    font-size: 1.2rem;
    color: #d4af37 !important;
    margin-top: 22px;
    padding: 18px 25px;
    background: rgba(0,0,0,0.25);
    border-radius: 12px;
}
.visitor-dua-banner {
    background: linear-gradient(135deg, #fff8e1, #ffe082);
    padding: 20px 28px;
    border-radius: 16px;
    border: 3px solid #d4af37;
    margin: 22px 0;
    direction: rtl;
    text-align: center;
    color: #4e342e !important;
}
.dua-fixed-banner {
    position: fixed;
    bottom: 0; left: 0; right: 0;
    background: linear-gradient(90deg, #0d3011, #1b5e20, #2e7d32);
    color: #ffeb3b !important;
    padding: 12px 20px;
    z-index: 9998;
    text-align: center;
    border-top: 3px solid #d4af37;
    font-family: 'Amiri', serif !important;
    font-size: 1.05rem;
    font-weight: bold;
}
.section-title {
    color: #1b5e20 !important;
    border-right: 6px solid #2e7d32;
    padding: 12px 18px;
    text-align: right;
    font-size: 1.5rem;
    font-weight: 900;
    margin-top: 30px;
    margin-bottom: 20px;
    background: linear-gradient(to left, rgba(46,125,50,0.15), transparent);
    border-radius: 10px;
}
.formula-item {
    background: linear-gradient(135deg, #ffffff, #e8f5e9);
    padding: 15px 20px;
    border-radius: 10px;
    margin-bottom: 10px;
    font-weight: 700;
    color: #1b5e20 !important;
    border-right: 5px solid #2e7d32;
    text-align: right;
}
.physio-card {
    background: linear-gradient(135deg, #e3f2fd, #bbdefb);
    padding: 18px 24px;
    border-radius: 14px;
    border-right: 6px solid #1565c0;
    margin-bottom: 20px;
    direction: rtl;
    text-align: right;
    color: #0d47a1;
}
.quality-good-v113 {
    background: linear-gradient(135deg, #c8e6c9, #a5d6a7);
    padding: 24px;
    border-radius: 22px;
    border-right: 8px solid #1b5e20;
    margin: 18px 0;
    direction: rtl;
    text-align: right;
}
.quality-bad-v113 {
    background: linear-gradient(135deg, #ffcdd2, #ef9a9a);
    padding: 24px;
    border-radius: 22px;
    border-right: 8px solid #c62828;
    margin: 18px 0;
    direction: rtl;
    text-align: right;
}
.profile-img-style {
    width: 150px;
    height: 150px;
    border-radius: 50%;
    object-fit: cover;
    border: 4px solid #d4af37;
    display: block;
    margin: 0 auto;
}
.stButton > button {
    color: #1a1a1a !important;
    background: linear-gradient(135deg, #e8f5e9, #c8e6c9) !important;
    border: 1.5px solid #2e7d32 !important;
    font-weight: 700 !important;
    border-radius: 10px !important;
}
.mini-signature {
    position: fixed;
    left: 20px;
    bottom: 70px;
    background: linear-gradient(135deg, #1b5e20, #2e7d32);
    color: #ffffff !important;
    padding: 9px 22px;
    font-size: 0.85rem;
    border-radius: 25px;
    z-index: 9997;
    direction: rtl;
    border: 2px solid #d4af37;
    font-weight: 700;
}
.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #2e7d32, #1b5e20) !important;
    color: #ffffff !important;
}
.stTabs [aria-selected="true"] * { color: #ffffff !important; }
[data-testid="stMetric"] {
    background: linear-gradient(135deg, #ffffff, #f1f8e9);
    padding: 14px 18px;
    border-radius: 16px;
    border-right: 4px solid #2e7d32;
}
[data-testid="stMetricValue"] { color: #1b5e20 !important; font-weight: 900 !important; }
</style>
""",
    unsafe_allow_html=True,
)


def _get_owner_photo_b64() -> Optional[str]:
    fn = globals().get("get_owner_photo")
    if callable(fn):
        try:
            p = fn()
            if p:
                return p
        except Exception:
            pass
    loader = globals().get("_load_first_existing_b64")
    if callable(loader):
        try:
            return loader(("24027.jpg", "owner.jpg", "owner.png", "14686.jpg"))
        except Exception:
            pass
    return _g("owner_b64", None)


_owner_b64 = _get_owner_photo_b64()
_img_base64 = _g("img_base64", None)

if _owner_b64:
    st.markdown(
        f"""
    <div style="position: fixed; bottom: 70px; right: 20px; z-index: 9999; text-align: center;">
        <img src="data:image/jpeg;base64,{_owner_b64}"
             style="width: 80px; height: 80px; border-radius: 50%;
                    border: 3px solid #d4af37; object-fit: cover;
                    box-shadow: 0 4px 15px rgba(0,0,0,0.3);">
        <div style="background: rgba(255,255,255,0.95); border-radius: 8px;
                    padding: 2px 8px; margin-top: 5px; font-size: 10px;
                    font-weight: bold; color: #1b5e20;
                    border: 1px solid #d4af37; white-space: nowrap;">
            👨‍🔬 {html.escape(str(_SUPERVISOR))}
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

_now_check = time.time()
_last_check = st.session_state.get("last_activity", _now_check)
if st.session_state.get("approved") and (_now_check - _last_check) > 3600:
    st.session_state.clear()
    st.warning("🔒 جلسة منتهية")
    st.rerun()
st.session_state["last_activity"] = _now_check
_call_if_exists("generate_csrf_token")


def _verify_owner_access(entered_code: str) -> bool:
    if callable(globals().get("check_owner_code")):
        try:
            return bool(globals()["check_owner_code"](entered_code))
        except Exception:
            pass
    expected = str(
        _g("OWNER_CODE", "")
        or _g("ADMIN_CODE", "")
        or os.environ.get("TAWOR_OWNER_CODE", "")
        or "TAWOR2026"
    ).strip()
    return bool(entered_code) and str(entered_code).strip() == expected


if not st.session_state.get("approved", False):
    if _call_if_exists("render_welcome_with_video", default=False):
        st.stop()

    st.markdown('<div class="main-box" style="max-width:980px; margin:30px auto; direction:rtl;">', unsafe_allow_html=True)
    st.markdown(
        f"""
    <div class="dua-main-box">
        <h3>🕌 دعاءُ افتتاحِ المنصة</h3>
        <div class="names">🕊️ رحم الله والدي إسماعيل تاور وأختي ابتسام 🕊️</div>
        <p class="quran">{html.escape(str(_DUA_QURAN or ""))}</p>
    </div>
    """,
        unsafe_allow_html=True,
    )
    st.markdown("<hr style='border-top: 2px solid #d4af37; margin: 25px 0;'>", unsafe_allow_html=True)

    col_logo, col_title = st.columns([0.3, 0.7])
    with col_logo:
        if _owner_b64:
            st.markdown(f'<img src="data:image/jpeg;base64,{_owner_b64}" class="profile-img-style">', unsafe_allow_html=True)
        elif _img_base64:
            st.markdown(f'<img src="data:image/jpeg;base64,{_img_base64}" class="profile-img-style">', unsafe_allow_html=True)
    with col_title:
        st.markdown(f"<h2 style='color:#2E7D32; text-align:right;'>🌾 {html.escape(str(_APP_NAME))}</h2>", unsafe_allow_html=True)
        st.markdown(f"<p style='color:#1565C0; text-align:right; font-size:1.1rem;'>{html.escape(str(_APP_TAGLINE))}</p>", unsafe_allow_html=True)
        st.markdown(f"<h4 style='color:#c62828; text-align:right;'>{html.escape(str(_SUPERVISOR))} — {html.escape(str(_SUPERVISOR_TITLE))}</h4>", unsafe_allow_html=True)

    st.markdown("<h3 style='text-align:center; color:#1b5e20; margin-top:20px;'>🔐 اختر بوابتك</h3>", unsafe_allow_html=True)
    col_owner, col_spec, col_guest = st.columns(3)

    with col_owner:
        st.markdown(
            """<div style="background:linear-gradient(135deg,#e8f5e9,#c8e6c9);
            padding:16px; border-radius:12px; border:2px solid #2e7d32;
            text-align:center; min-height:140px;">
            <h4 style="color:#1b5e20; margin:0;">👑 المالك</h4>
            <p style="font-size:0.82rem;">إدارة كاملة + موافقة PDF</p></div>""",
            unsafe_allow_html=True,
        )
        lock_until = float(st.session_state.get("owner_lock_until", 0.0) or 0.0)
        now_ts = time.time()
        if lock_until > now_ts:
            rem_sec = int(lock_until - now_ts) + 1
            st.warning(f"🔒 تم قفل محاولات الدخول مؤقتاً. أعد المحاولة بعد {rem_sec} ثانية.")
        else:
            oc = st.text_input("كود المالك:", type="password", key="oc_v1111")
            if st.button("👑 دخول", type="primary", use_container_width=True, key="b_owner_v1111"):
                if _verify_owner_access(oc):
                    st.session_state.update({"approved": True, "user_role": "owner", "owner_attempts": 0, "owner_lock_until": 0.0})
                    st.rerun()
                else:
                    attempts = int(st.session_state.get("owner_attempts", 0) or 0) + 1
                    st.session_state["owner_attempts"] = attempts
                    if attempts >= 5:
                        st.session_state["owner_lock_until"] = time.time() + 60.0
                        st.session_state["owner_attempts"] = 0
                        st.error("❌ تجاوزت الحد المسموح (5 محاولات). تم القفل لمدة 60 ثانية.")
                    else:
                        st.error(f"❌ كود غير صحيح (المحاولة {attempts} من 5)")

    with col_spec:
        st.markdown(
            """<div style="background:linear-gradient(135deg,#e3f2fd,#bbdefb);
            padding:16px; border-radius:12px; border:2px solid #1565c0;
            text-align:center; min-height:140px;">
            <h4 style="color:#0d47a1; margin:0;">🔬 مختص</h4>
            <p style="font-size:0.82rem;">دخول مباشر (PDF بموافقة)</p></div>""",
            unsafe_allow_html=True,
        )
        if st.button("🔬 دخول كمختص", type="primary", use_container_width=True, key="b_spec_v1111"):
            st.session_state.update({"approved": True, "user_role": "specialist"})
            st.rerun()

    with col_guest:
        st.markdown(
            """<div style="background:linear-gradient(135deg,#fff8e1,#ffecb3);
            padding:16px; border-radius:12px; border:2px solid #d4af37;
            text-align:center; min-height:140px;">
            <h4 style="color:#e65100; margin:0;">👥 زائر</h4>
            <p style="font-size:0.82rem;">مجاني (PDF بموافقة)</p></div>""",
            unsafe_allow_html=True,
        )
        if st.button("👥 دخول كزائر", use_container_width=True, key="b_guest_v1111"):
            st.session_state.update({"approved": True, "user_role": "guest"})
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()
# ---------------------------------------------------------------------------
# الجزء الرابع (4/4): الواجهة الرئيسية، التبويبات الكاملة، والتذييل
# ---------------------------------------------------------------------------
import traceback


def _is_safe_url(url: str) -> bool:
    u = str(url or "").strip()
    if not u:
        return False
    try:
        parsed = urllib.parse.urlparse(u)
        return parsed.scheme.lower() in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


st.markdown('<div class="main-box">', unsafe_allow_html=True)

c1, c2 = st.columns([0.7, 0.3])
with c2:
    role_label = {"owner": "المالك 👑", "specialist": "مختص 🔬", "guest": "زائر 👥"}.get(st.session_state.get("user_role"), "—")
    st.markdown(f"<div style='text-align:left; padding:10px; background:#f5f5f5; border-radius:10px;'>الحساب: <b>{role_label}</b></div>", unsafe_allow_html=True)
    if st.button("🚪 خروج", use_container_width=True, key="logout_btn_v1111"):
        st.session_state.clear()
        st.rerun()

c3, c4 = st.columns([0.3, 0.7])
with c3:
    if _owner_b64:
        st.markdown(f'<img src="data:image/jpeg;base64,{_owner_b64}" class="profile-img-style">', unsafe_allow_html=True)
    elif _img_base64:
        st.markdown(f'<img src="data:image/jpeg;base64,{_img_base64}" class="profile-img-style">', unsafe_allow_html=True)
with c4:
    st.markdown(f"<h1 style='color:#0d3011; text-align:right; font-weight:900;'>🌾 {html.escape(str(_APP_NAME))}</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:#1565C0; text-align:right; font-size:1.25rem;'>{html.escape(str(_APP_TAGLINE))}</p>", unsafe_allow_html=True)

if _DUA_VISITOR:
    st.markdown(f'<div class="visitor-dua-banner">{html.escape(str(_DUA_VISITOR))}</div>', unsafe_allow_html=True)
st.markdown("<hr style='border-top: 3px solid #2e7d32;'>", unsafe_allow_html=True)

role = st.session_state.get("user_role", "guest")

if role == "owner":
    tabs_titles = [
        "🔬 النمذجة", "🧪 مختبر التركيبات", "🎯 NLP", "🌰 الزيوت", "🍼 بدائل الحليب",
        "📷 OCR", "🏗️ الحظائر 3D", "📊 الجدوى", "🐔 المزارع", "🏭 المستودعات",
        "📋 طلبات PDF", "🧾 الفواتير", "🖨️ الديباجة", "📈 التحليلات", "💬 غرفة التواصل",
        "🎬 الاستديو", "📚 المراجع", "📖 الدليل",
    ]
elif role == "specialist":
    tabs_titles = [
        "🔬 النمذجة", "🧪 مختبر التركيبات", "🎯 NLP", "🌰 الزيوت", "🍼 بدائل الحليب",
        "📷 OCR", "🏗️ الحظائر 3D", "📊 الجدوى", "🐔 المزارع", "💬 غرفة التواصل",
        "📚 المراجع", "📖 الدليل",
    ]
else:
    tabs_titles = [
        "🧮 حاسبة مبسطة", "🧪 مختبر التركيبات", "💬 غرفة التواصل", "📚 المراجع", "📖 الدليل",
    ]

tabs = st.tabs(tabs_titles)
tab_map = dict(zip(tabs_titles, tabs))


def _render_consult_button(animal: str = "", quality: float = 0.0, cost: float = 0.0, key_suffix: str = ""):
    num = "".join(ch for ch in str(_WHATSAPP_NUMBER or "") if ch.isdigit())
    email_addr = str(_OWNER_EMAIL or "").strip()
    if not num and not email_addr:
        return
    msg = (
        f"مرحباً {_SUPERVISOR}، أود استشارة حول تركيبة/تقرير في {_APP_NAME} "
        f"(الحيوان: {animal or '—'} | الجودة: {float(quality or 0.0):.1f}% | التكلفة: ${float(cost or 0.0):.2f}/طن)."
    )
    href = (
        f"https://wa.me/{num}?text={urllib.parse.quote(msg)}"
        if num
        else f"mailto:{email_addr}?subject={urllib.parse.quote(f'استشارة — {_APP_NAME}')}&body={urllib.parse.quote(msg)}"
    )
    st.markdown(
        f'<a href="{href}" target="_blank" rel="noopener noreferrer" style="display:block; margin-top:8px; padding:10px; background:#0d3011; color:#ffeb3b !important; text-decoration:none; border-radius:10px; text-align:center; font-weight:700; border:1.5px solid #d4af37;">🩺 استشارة مباشرة</a>',
        unsafe_allow_html=True,
    )


def render_lab_tab(role: str = "guest"):
    st.markdown('<div class="section-title">🧪 مختبر التركيبات</div>', unsafe_allow_html=True)
    st.caption("🔬 حلّل أي تركيبة — أدخل النسب فقط من المكتبة الكاملة")

    lib = _g("BIG_FEEDS_LIBRARY", {}) or {}
    col1, col2 = st.columns(2)
    with col1:
        lab_animal = st.selectbox("🐾 الحيوان:", ["أبقار", "أغنام", "ماعز", "إبل", "خيول", "دواجن", "سمان", "أسماك", "أرانب"], key="lab_animal_v1111")
    with col2:
        lab_prod_map = {
            "أبقار": ["حليب_عالي", "حليب_متوسط", "حليب_منخفض", "تسمين_مكثف", "تسمين_عادي", "حمل_أخير", "صيانة"],
            "أغنام": ["تسمين_مكثف", "تسمين_عادي", "حملان_تيد", "مرضعات", "حامل_أخير", "حامل_متوسط", "صيانة"],
            "ماعز": ["تسمين_جديان", "تيوس", "حلابة_عالي", "حلابة_متوسط", "حامل_أخير", "صيانة"],
            "إبل": ["نمو", "تسمين", "حليب", "سباق", "صيانة"],
            "خيول": ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار", "مرضعات", "صيانة"],
            "دواجن": ["لاحم", "بياض"],
            "سمان": ["تسمين", "بياض"],
            "أسماك": ["بادئ زريعة", "نمو", "تسمين"],
            "أرانب": ["تسمين", "حليب", "صيانة"],
        }
        lab_prod = st.selectbox("🎯 الإنتاج:", lab_prod_map.get(lab_animal, ["عام"]), key="lab_prod_v1111")

    st.markdown("### 📝 المكونات")
    input_method = st.radio("طريقة الإدخال:", ["📊 جدول المكتبة الكاملة", "📋 لصق نص", "💾 من آخر تركيبة"], horizontal=True, key="lab_method_v1111")
    formula_input: Dict[str, float] = {}

    if input_method == "📊 جدول المكتبة الكاملة":
        st.markdown("#### 📚 المكتبة العلفية الكاملة")
        st.caption("💡 ابحث، ثم اكتب النسبة بجانب المكونات التي تريدها")

        fcol1, fcol2 = st.columns([0.4, 0.6])
        with fcol1:
            cat_filter = st.selectbox("📁 الفئة:", ["الكل"] + list(lib.keys()), key="lab_cat_v1111")
        with fcol2:
            search_q = st.text_input("🔍 بحث:", placeholder="اكتب اسم مكون...", key="lab_search_v1111")

        all_ings_rows = []
        for cat_name, items in lib.items():
            if not isinstance(items, dict):
                continue
            if cat_filter != "الكل" and cat_name != cat_filter:
                continue
            for ing_name, ing_data in items.items():
                if not isinstance(ing_data, dict):
                    continue
                if search_q and search_q.lower() not in ing_name.lower():
                    continue
                clean_cat = (
                    cat_name.replace("🌾 ", "").replace("🌱 ", "").replace("🚜 ", "").replace("🧬 ", "")
                    .replace("🌰 ", "").replace("🧪 ", "").replace("🔬 ", "").replace("🪨 ", "").replace("💊 ", "")
                )
                all_ings_rows.append(
                    {
                        "المكوّن": ing_name,
                        "الفئة": clean_cat,
                        "CP %": float(ing_data.get("CP", 0) or 0),
                        "SE": float(ing_data.get("SE", 0) or 0),
                        "السعر": float(ing_data.get("price", 300) or 300),
                        "✅ النسبة % (أدخل)": float(st.session_state["lab_full_proportions"].get(ing_name, 0.0)),
                    }
                )

        if not all_ings_rows:
            st.warning("⚠️ لا توجد مكونات مطابقة")
        else:
            st.caption(f"📊 {len(all_ings_rows)} مكوّن متاح")
            df_full = pd.DataFrame(all_ings_rows)
            edited = st.data_editor(
                df_full,
                use_container_width=True,
                hide_index=True,
                height=550,
                column_config={
                    "المكوّن": st.column_config.TextColumn(disabled=True, width="medium"),
                    "الفئة": st.column_config.TextColumn(disabled=True, width="small"),
                    "CP %": st.column_config.NumberColumn(disabled=True, width="small", format="%.1f"),
                    "SE": st.column_config.NumberColumn(disabled=True, width="small", format="%.0f"),
                    "السعر": st.column_config.NumberColumn(disabled=True, width="small", format="$%.0f"),
                    "✅ النسبة % (أدخل)": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, step=0.5, format="%.2f%%", width="small"),
                },
                key="lab_full_table_v1111",
            )

            new_props: Dict[str, float] = {}
            for _, r in edited.iterrows():
                pct = float(r["✅ النسبة % (أدخل)"] or 0.0)
                if pct > 0:
                    formula_input[r["المكوّن"]] = pct
                    new_props[r["المكوّن"]] = pct
            st.session_state["lab_full_proportions"] = new_props

            if formula_input:
                total = sum(formula_input.values())
                c_s1, c_s2 = st.columns(2)
                c_s1.metric("📊 عدد المكونات", len(formula_input))
                c_s2.metric("📈 المجموع", f"{total:.1f}%")
                if abs(total - 100.0) > 0.5:
                    st.warning(f"⚠️ المجموع = {total:.1f}% — سيتم التطبيع")
                else:
                    st.success(f"✅ المجموع = {total:.1f}%")

            if st.button("🗑️ مسح كل النسب", key="lab_clear_all_v1111"):
                st.session_state["lab_full_proportions"] = {}
                st.rerun()

    elif input_method == "📋 لصق نص":
        st.caption("مثال: `ذرة صفراء 45` أو `كسب فول صويا 44% 25`")
        text_input = st.text_area("الصق:", height=200, key="lab_text_v1111", placeholder="ذرة صفراء 45\nكسب فول صويا 44% 25\nشعير مطحون 20")
        if text_input:
            parsed = _call_if_exists("_parse_ingredients_from_text", text_input, default={}) or {}
            if parsed:
                formula_input = parsed
                st.success(f"✅ {len(parsed)} مكوّن")
                st.dataframe(pd.DataFrame([{"المكوّن": k, "النسبة %": f"{float(v):.2f}"} for k, v in parsed.items()]), use_container_width=True, hide_index=True)
            else:
                st.warning("⚠️ استخدم: `الاسم الرقم`")
    else:
        if st.session_state.get("active_formula"):
            active = st.session_state["active_formula"]
            st.info(f"📋 {len(active)} مكوّن")
            if st.checkbox("استخدمها", value=True, key="lab_use_last_v1111"):
                formula_input = dict(active)

    if formula_input:
        total = sum(float(v or 0.0) for v in formula_input.values())
        if abs(total - 100.0) > 0.5:
            st.warning(f"⚠️ مجموع = {total:.1f}% — سيتم التطبيع")

    if st.button("🔬 تشغيل المختبر", type="primary", use_container_width=True, key="lab_run_v1111"):
        if not formula_input:
            st.error("⚠️ أدخل التركيبة")
        else:
            with st.spinner("🧪 جاري التحليل..."):
                result = _call_if_exists("analyze_existing_formula", formula_input, lab_animal, lab_prod, default={"success": False, "message": "دالة التحليل غير متاحة"})
            if not result or not result.get("success"):
                st.error(f"❌ {(result or {}).get('message', 'تعذر التحليل')}")
            else:
                st.session_state["lab_result"] = result
                st.session_state["lab_context"] = {"animal": lab_animal, "production": lab_prod}

    if not st.session_state.get("lab_result"):
        return

    result = st.session_state["lab_result"]
    ctx = st.session_state.get("lab_context", {})
    quality = float(result.get("quality_score", 0.0) or 0.0)
    meets = quality >= 70.0

    st.markdown("---")
    if meets:
        st.markdown(f"""<div class="quality-good-v113"><h3 style="color:#1b5e20; margin:0;">✅ جودة: {quality:.1f}%</h3></div>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""<div class="quality-bad-v113"><h3 style="color:#c62828; margin:0;">⚠️ جودة: {quality:.1f}%</h3></div>""", unsafe_allow_html=True)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("🎯 الحيوان", ctx.get("animal", "—"))
    m2.metric("🧬 الجودة", f"{quality:.1f}%")
    m3.metric("💰 التكلفة", f"${float(result.get('cost_per_ton', 0.0)):.2f}/طن")
    m4.metric("⚖️ Ca:P", f"{float(result.get('ca_p_ratio', 0.0)):.2f}")

    st.markdown("### ⚡ توازن الطاقة/البروتين")
    bal1, bal2, bal3 = st.columns(3)
    e_share = float(result.get("energy_share_pct", 0.0) or 0.0)
    p_share = float(result.get("protein_share_pct", 0.0) or 0.0)
    bal1.metric("⚡ الطاقة", f"{e_share:.1f}%")
    bal2.metric("🧬 البروتين", f"{p_share:.1f}%")
    bal3.metric("⚠️ الحالة" if p_share > e_share else "✅ الحالة", "بروتين أعلى!" if p_share > e_share else "متوازن")

    st.markdown("### 📋 جدول المقارنة")
    comp_df = pd.DataFrame(
        [
            {
                "العنصر": c.get("العنصر", "—"),
                "المعيار": f"{float(c.get('المعيار', 0.0)):.2f}",
                "المحسوب": f"{float(c.get('المحسوب', 0.0)):.2f}",
                "الفرق": f"{float(c.get('الفرق', 0.0)):+.3f}",
                "الفرق %": f"{float(c.get('الفرق %', 0.0)):+.2f}%",
                "التقييم": c.get("التقييم", "—"),
            }
            for c in (result.get("comparison") or [])
        ]
    )
    if not comp_df.empty:
        st.dataframe(comp_df, use_container_width=True, hide_index=True)

    with st.expander("📐 المعادلات المرجعية", expanded=False):
        eqs = _call_if_exists("get_reference_equations", result.get("animal_type", lab_animal), result.get("production_type", lab_prod), default={})
        if eqs:
            st.markdown(f"**📖 {eqs.get('source', '')}**")
            for k, v in eqs.items():
                if k in ("source", "example"):
                    continue
                st.markdown(f"- **{k}:** `{v}`")
            if eqs.get("example"):
                st.info(f"💡 {eqs['example']}")

    ch1, ch2 = st.columns(2)
    with ch1:
        _render_chart_image(_call_if_exists("create_colorful_bar_chart", result.get("standard"), result.get("actual")), caption="المقارنة")
    with ch2:
        _render_chart_image(_call_if_exists("create_colorful_pie_chart", result.get("formula")), caption="التوزيع")

    refs = result.get("references") or {}
    if refs:
        with st.expander("📚 المراجع", expanded=False):
            if refs.get("primary"):
                st.markdown(f"**📖 {refs['primary']}**")
            if refs.get("table"):
                st.markdown(f"**📑 {refs['table']}**")

    try:
        pdf_bytes = _call_if_exists("generate_lab_pdf", result, ctx)
        fname = f"Lab_{ctx.get('animal','Analysis')}_{datetime.now():%Y%m%d}.pdf"
        _call_if_exists(
            "render_pdf_download_with_approval",
            pdf_bytes=pdf_bytes,
            file_name=fname,
            doc_title=f"مختبر — {ctx.get('animal','')} — {ctx.get('production','')}",
            user_role=role,
            user_name=st.session_state.get("chat_username", "مستخدم"),
            doc_context={"الحيوان": ctx.get("animal", ""), "الإنتاج": ctx.get("production", ""), "الجودة": f"{quality:.1f}%"},
            key_suffix="lab_v1111",
        )
    except Exception as e:
        st.error(f"⚠️ PDF: {e}")

    render_share_buttons(result.get("formula") or {}, ctx.get("animal", ""), quality, float(result.get("cost_per_ton", 0.0) or 0.0), key_suffix="lab_v1111")
    _render_consult_button(ctx.get("animal", ""), quality, float(result.get("cost_per_ton", 0.0) or 0.0), "lab_v1111")


if "🧪 مختبر التركيبات" in tab_map:
    with tab_map["🧪 مختبر التركيبات"]:
        try:
            render_lab_tab(role=role)
        except Exception as e:
            st.error(f"⚠️ {e}")
            with st.expander("التفاصيل"):
                st.code(traceback.format_exc())


GUEST_PRODUCTION = {
    "أبقار": {
        "حليب": {"label": "🐄 حلابة", "dp": 12.5, "cp": 17.5, "se": 65, "name": "أبقار حلابة"},
        "تسمين": {"label": "💪 تسمين", "dp": 11.5, "cp": 14.5, "se": 72, "name": "تسمين عجول"},
        "صيانة": {"label": "🌿 صيانة", "dp": 7.5, "cp": 10.0, "se": 53, "name": "أبقار صيانة"},
    },
    "أغنام": {
        "تسمين": {"label": "💪 تسمين", "dp": 10.5, "cp": 14.0, "se": 64, "name": "تسمين حملان"},
        "مرضعات": {"label": "🥛 مرضعات", "dp": 10.5, "cp": 14.5, "se": 62, "name": "نعاج مرضعات"},
        "صيانة": {"label": "🌿 صيانة", "dp": 7.2, "cp": 9.5, "se": 48, "name": "نعاج صيانة"},
    },
    "دواجن": {
        "لاحم_بادي": {"label": "🐔 بادي", "dp": 20.0, "cp": 23.0, "se": 76, "name": "دواجن بادي"},
        "لاحم_ناهي": {"label": "🐔 ناهي", "dp": 17.0, "cp": 19.5, "se": 75, "name": "دواجن ناهي"},
        "بياض": {"label": "🥚 بياض", "dp": 15.5, "cp": 18.0, "se": 72, "name": "دواجن بياض"},
    },
    "أسماك": {
        "بادئ": {"label": "🐟 بادئ", "dp": 32.0, "cp": 40.0, "se": 72, "name": "أسماك بادئ"},
        "نمو": {"label": "🐟 نمو", "dp": 25.0, "cp": 32.0, "se": 70, "name": "أسماك نمو"},
        "تسمين": {"label": "🐟 تسمين", "dp": 22.0, "cp": 28.0, "se": 68, "name": "أسماك تسمين"},
    },
}

if role == "guest" and "🧮 حاسبة مبسطة" in tab_map:
    with tab_map["🧮 حاسبة مبسطة"]:
        try:
            st.markdown('<div class="section-title">🧮 حاسبة سريعة</div>', unsafe_allow_html=True)
            st.caption("💡 تركيبة كاملة + رسوم + مقارنات")

            c1, c2 = st.columns(2)
            with c1:
                g_animal = st.selectbox("🐾 الحيوان:", list(GUEST_PRODUCTION.keys()), key="g_animal_v1111")
                prod_opts = GUEST_PRODUCTION[g_animal]
                g_prod = st.selectbox("🎯 الغرض:", list(prod_opts.keys()), format_func=lambda x: prod_opts[x]["label"], key="g_prod_v1111")
                g_weight = st.number_input("⚖️ الوزن (كجم):", 1.0, 900.0, 400.0, 5.0, key="g_w_v1111")
            with c2:
                g_count = st.number_input("🔢 العدد:", 1, 100000, 1, 1, key="g_cnt_v1111")
                g_name = st.text_input("👤 اسمك:", placeholder="اتركه فارغاً", key="g_name_v1111")

            if st.button("🧮 احسب", type="primary", use_container_width=True, key="g_calc_v1111"):
                prod_info = prod_opts[g_prod]
                if g_animal in ("أبقار", "أغنام"):
                    rough = {"ذرة صفراء": 40.0, "شعير مطحون": 20.0, "كسب فول صويا 44%": 18.0, "نخالة قمح (ردة)": 15.0, "الحجر الجيري": 1.5, "ملح الطعام": 0.5, "بريمكس مجترات": 0.25, "فوسفات ثنائي الكالسيوم": 0.75}
                elif g_animal == "دواجن":
                    if "بادي" in g_prod:
                        rough = {"ذرة صفراء": 52.0, "كسب فول صويا 48%": 36.0, "زيت فول الصويا": 4.0, "الحجر الجيري": 1.2, "فوسفات ثنائي الكالسيوم": 1.8, "ملح الطعام": 0.3, "بريمكس تسمين دواجن": 0.3, "ليسين نقي": 0.25, "ميثيونين نقي": 0.15}
                    elif "بياض" in g_prod:
                        rough = {"ذرة صفراء": 58.0, "كسب فول صويا 44%": 22.0, "نخالة قمح (ردة)": 6.0, "الحجر الجيري": 8.0, "فوسفات ثنائي الكالسيوم": 1.8, "ملح الطعام": 0.3, "بريمكس بياض": 0.3, "ميثيونين نقي": 0.1}
                    else:
                        rough = {"ذرة صفراء": 55.0, "كسب فول صويا 48%": 32.0, "زيت فول الصويا": 4.0, "الحجر الجيري": 1.2, "فوسفات ثنائي الكالسيوم": 1.8, "ملح الطعام": 0.3, "بريمكس تسمين دواجن": 0.3, "ليسين نقي": 0.2, "ميثيونين نقي": 0.15}
                else:
                    if "بادئ" in g_prod:
                        rough = {"كسب فول صويا 44%": 30.0, "مسحوق أسماك 60%": 40.0, "قمح محلي": 20.0, "زيت السمك (Fish Oil)": 6.0, "بريمكس أسماك": 0.3, "فوسفات ثنائي الكالسيوم": 2.0}
                    else:
                        rough = {"كسب فول صويا 44%": 40.0, "مسحوق أسماك 60%": 25.0, "قمح محلي": 25.0, "زيت السمك (Fish Oil)": 5.0, "بريمكس أسماك": 0.3, "فوسفات ثنائي الكالسيوم": 2.0}

                lookup = _call_if_exists("_get_ingredient_lookup", default={}) or {}
                actual = _call_if_exists("compute_formula_nutrients", rough, default={}) or {}
                std_chart = {"DP": prod_info["dp"], "CP": prod_info["cp"], "SE": prod_info["se"]}
                act_chart = {"DP": float(actual.get("DP", 0.0) or 0.0), "CP": float(actual.get("CP", 0.0) or 0.0), "SE": float(actual.get("SE", 0.0) or 0.0)}
                q_res = _call_if_exists("evaluate_quality_weighted", rough, std_chart, g_animal, default=(0.0, {}))
                quality = float(q_res[0] if isinstance(q_res, (tuple, list)) else (q_res or 0.0))
                cost = sum((float(pct) / 100.0) * float((lookup.get(ing) or {}).get("price", 300.0) or 300.0) for ing, pct in rough.items())

                if quality >= 70.0:
                    st.markdown(f"""<div class="quality-good-v113"><h3 style="color:#1b5e20; margin:0;">✅ جودة: {quality:.1f}%</h3></div>""", unsafe_allow_html=True)
                else:
                    st.markdown(f"""<div class="quality-bad-v113"><h3 style="color:#c62828; margin:0;">⚠️ جودة: {quality:.1f}%</h3></div>""", unsafe_allow_html=True)

                p_val = float(actual.get("P", 0.0) or 0.0)
                ca_val = float(actual.get("Ca", 0.0) or 0.0)
                ca_p_str = f"{(ca_val / p_val):.2f}" if p_val > 0 else "—"

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("🎯", g_animal)
                m2.metric("🧬", f"{quality:.1f}%")
                m3.metric("💰", f"${cost:.2f}/طن")
                m4.metric("⚖️ Ca:P", ca_p_str)

                st.markdown("### 📊 المقارنة")
                cmp_data = []
                for k, lab, target in [("DP", "بروتين مهضوم", prod_info["dp"]), ("CP", "بروتين خام", prod_info["cp"]), ("SE", "طاقة SE", prod_info["se"])]:
                    cv = float(actual.get(k, 0.0) or 0.0)
                    diff = cv - target
                    pct = (diff / target * 100.0) if target else 0.0
                    ev = _call_if_exists("evaluate_difference", pct, standard_value=target, default={"label": "—"}) or {}
                    cmp_data.append({"العنصر": lab, "المعيار": f"{target:.1f}", "المحسوب": f"{cv:.1f}", "الفرق": f"{diff:+.2f}", "الفرق %": f"{pct:+.1f}%", "التقييم": ev.get("label", "—")})
                st.dataframe(pd.DataFrame(cmp_data), use_container_width=True, hide_index=True)

                eqs = _call_if_exists("get_reference_equations", g_animal, g_prod, default={})
                if eqs:
                    with st.expander("📐 المعادلات المرجعية", expanded=False):
                        if eqs.get("source"):
                            st.markdown(f"**📖 {eqs['source']}**")
                        for k, v in eqs.items():
                            if k in ("source", "example"):
                                continue
                            st.markdown(f"- **{k}:** {v}")
                        if eqs.get("example"):
                            st.info(f"💡 {eqs['example']}")

                st.markdown("### 🌾 المكونات")
                for ing, pct in rough.items():
                    st.markdown(f'<div class="formula-item">▪️ <b>{html.escape(str(ing))}:</b> {float(pct):.1f}%</div>', unsafe_allow_html=True)

                st.markdown("### 📈 الرسوم البيانية")
                ch1, ch2 = st.columns(2)
                with ch1:
                    _render_chart_image(_call_if_exists("create_colorful_bar_chart", std_chart, act_chart), caption="المقارنة")
                with ch2:
                    _render_chart_image(_call_if_exists("create_colorful_pie_chart", rough), caption="التوزيع")

                ch3, ch4 = st.columns(2)
                with ch3:
                    _render_chart_image(_call_if_exists("create_radar_chart", std_chart, act_chart), caption="الرادار")
                with ch4:
                    _render_chart_image(_call_if_exists("create_gauge_chart", quality), caption="الجودة")

                if p_val > 0:
                    _render_chart_image(_call_if_exists("create_ca_p_ratio_chart", ca_val, p_val), caption="⚖️ Ca:P")

                daily = float(g_weight) * 0.025 * int(g_count)
                st.info(f"📊 العلف اليومي: **{daily:.1f} كجم**")

                try:
                    req_cls = _g("AnimalRequirement", None)
                    pdf_generator_obj = _g("pdf_gen", None)
                    if callable(req_cls) and pdf_generator_obj and hasattr(pdf_generator_obj, "generate_report"):
                        guest_req = req_cls(DP=prod_info["dp"], CP=prod_info["cp"], SE=prod_info["se"], NDF=30, ADF=20, EE=4, ASH=8, Ca=0.7, P=0.4, name_ar=prod_info["name"], note="تقرير استرشادي")
                        pdf_bytes = pdf_generator_obj.generate_report(
                            formula=rough,
                            requirement=guest_req,
                            animal_type=g_animal,
                            breed=prod_info["name"],
                            cost=cost,
                            city="—",
                            local_cost=cost,
                            local_sym="USD",
                            requester_name=g_name.strip() or "زائر",
                            protein_basis="CP",
                            standard_key="",
                            include_charts=True,
                            quality_score=quality,
                        )
                        _call_if_exists(
                            "render_pdf_download_with_approval",
                            pdf_bytes=pdf_bytes,
                            file_name=f"Guest_{g_animal}_{datetime.now():%Y%m%d}.pdf",
                            doc_title=f"زائر — {g_animal} — {prod_info['name']}",
                            user_role=role,
                            user_name=g_name.strip() or st.session_state.get("chat_username", "زائر"),
                            doc_context={"الحيوان": g_animal, "الغرض": prod_info["name"], "الجودة": f"{quality:.1f}%"},
                            key_suffix="guest_v1111",
                        )
                except Exception as e:
                    st.error(f"⚠️ {e}")

                render_share_buttons(rough, g_animal, quality, cost, key_suffix="guest_v1111")
                _render_consult_button(g_animal, quality, cost, "guest_v1111")
                st.warning("⚠️ استرشادي — للحساب الدقيق استخدم بوابة المختص")
        except Exception as e:
            st.error(f"⚠️ {e}")
            with st.expander("التفاصيل"):
                st.code(traceback.format_exc())


if "🔬 النمذجة" in tab_map:
    with tab_map["🔬 النمذجة"]:
        try:
            st.markdown('<div class="section-title">🧬 أساس البروتين</div>', unsafe_allow_html=True)
            pb = st.radio("الأساس:", ["البروتين المهضوم (DP) — الأدق", "البروتين الخام (CP) — الأسهل"], horizontal=True, key="protein_basis_v1111")
            basis_code = "DP" if "DP" in pb else "CP"

            st.markdown('<div class="section-title">🐾 اختر الحيوان</div>', unsafe_allow_html=True)
            a_tabs = st.tabs(["🐄 أبقار", "🐏 أغنام", "🐐 ماعز", "🐪 إبل", "🐎 خيول", "🐔 دواجن", "🦆 سمان", "🐟 أسماك", "🐇 أرانب"])

            animal_choice = None
            production_type = None
            requirement = None
            std_key_global = ""

            with a_tabs[0]:
                st.markdown("### 🐄 الأبقار — NRC 2001")
                ct = st.selectbox(
                    "الحالة:",
                    ["حليب_عالي", "حليب_متوسط", "حليب_منخفض", "تسمين_مكثف", "تسمين_عادي", "حمل_أخير", "صيانة"],
                    format_func=lambda x: {"حليب_عالي": "🐄 حلابة عالية", "حليب_متوسط": "🐄 حلابة متوسطة", "حليب_منخفض": "🐄 حلابة منخفضة", "تسمين_مكثف": "💪 تسمين مكثف", "تسمين_عادي": "💪 تسمين عادي", "حمل_أخير": "🤰 حمل آخر", "صيانة": "🌿 صيانة"}.get(x, x),
                    key="cattle_t_v1111",
                )
                cp_ = {}
                if "حليب" in ct:
                    cp_["milk_yield"] = st.number_input("🥛 الحليب:", 5.0, 60.0, 20.0, 1.0, key="cattle_m_v1111")
                w_tape = _g("weight_tape_widget", None)
                cp_["weight_kg"] = w_tape("أبقار", "cattle_w_v1111", 500.0) if callable(w_tape) else st.number_input("⚖️ الوزن:", 50.0, 1000.0, 500.0, 10.0, key="cattle_w_fb")
                fn_cattle = _g("get_cattle_requirements", None)
                if callable(fn_cattle):
                    requirement = fn_cattle(ct, **cp_)
                    animal_choice, production_type, std_key_global = "أبقار", ct, f"أبقار_{ct}"

            with a_tabs[1]:
                st.markdown("### 🐏 الأغنام — NRC 2007")
                st_ = st.selectbox(
                    "الحالة:",
                    ["تسمين_مكثف", "تسمين_عادي", "حملان_تيد", "مرضعات", "حامل_أخير", "حامل_متوسط", "صيانة"],
                    format_func=lambda x: {"تسمين_مكثف": "💪 تسمين مكثف", "تسمين_عادي": "💪 تسمين عادي", "حملان_تيد": "🐑 حملان تيد", "مرضعات": "🥛 مرضعات", "حامل_أخير": "🤰 حمل أخير", "حامل_متوسط": "🤰 حمل متوسط", "صيانة": "🌿 صيانة"}.get(x, x),
                    key="sheep_t_v1111",
                )
                sp_ = {}
                if st_ == "مرضعات":
                    sp_["litter_size"] = st.number_input("👶 المواليد:", 1, 3, 1, 1, key="sheep_l_v1111")
                w_tape = _g("weight_tape_widget", None)
                sp_["weight_kg"] = w_tape("أغنام", "sheep_w_v1111", 50.0) if callable(w_tape) else st.number_input("⚖️ الوزن:", 10.0, 150.0, 50.0, 2.0, key="sheep_w_fb")
                fn_sheep = _g("get_sheep_requirements", None)
                if callable(fn_sheep):
                    requirement = fn_sheep(st_, True, **sp_)
                    animal_choice, production_type, std_key_global = "أغنام", st_, f"أغنام_{st_}"

            with a_tabs[2]:
                st.markdown("### 🐐 الماعز — NRC 2007")
                gt = st.selectbox(
                    "الحالة:",
                    ["تسمين_جديان", "تيوس", "حلابة_عالي", "حلابة_متوسط", "حامل_أخير", "صيانة"],
                    format_func=lambda x: {"تسمين_جديان": "💪 تسمين جديان", "تيوس": "🐐 تيوس", "حلابة_عالي": "🥛 حلابة عالية", "حلابة_متوسط": "🥛 حلابة متوسطة", "حامل_أخير": "🤰 حمل أخير", "صيانة": "🌿 صيانة"}.get(x, x),
                    key="goat_t_v1111",
                )
                gp_ = {}
                if "حلابة" in gt:
                    gp_["milk_yield"] = st.number_input("🥛 الحليب:", 0.5, 10.0, 2.0, 0.5, key="goat_m_v1111")
                w_tape = _g("weight_tape_widget", None)
                if callable(w_tape):
                    gp_["weight_kg"] = w_tape("ماعز", "goat_w_v1111", 45.0)
                fn_goat = _g("get_goat_requirements", None)
                if callable(fn_goat):
                    requirement = fn_goat(gt, False, **gp_)
                    animal_choice, production_type, std_key_global = "ماعز", gt, f"ماعز_{gt}"

            with a_tabs[3]:
                st.markdown("### 🐪 الإبل — FAO 2010")
                cmt = st.selectbox(
                    "الحالة:",
                    ["نمو", "تسمين", "حليب", "سباق", "صيانة"],
                    format_func=lambda x: {"نمو": "🐪 نمو", "تسمين": "💪 تسمين", "حليب": "🥛 حليب", "سباق": "🏇 سباق", "صيانة": "🌿 صيانة"}.get(x, x),
                    key="camel_t_v1111",
                )
                w_tape = _g("weight_tape_widget", None)
                cw = w_tape("إبل", "camel_w_v1111", 400.0) if callable(w_tape) else st.number_input("⚖️ الوزن:", 100.0, 800.0, 400.0, 10.0, key="camel_w_fb")
                fn_camel = _g("get_camel_requirements", None)
                if callable(fn_camel):
                    requirement = fn_camel(cmt, cw, 5.0)
                    animal_choice, production_type, std_key_global = "إبل", cmt, f"إبل_{cmt}"

            with a_tabs[4]:
                st.markdown("### 🐎 الخيول — NRC 2007")
                ht = st.selectbox(
                    "الحالة:",
                    ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار", "مرضعات", "صيانة"],
                    format_func=lambda x: {"رياضة_مكثف": "🏇 رياضة مكثف", "رياضة_عادي": "🐎 رياضة عادي", "نمو_أمهار": "🐴 نمو أمهار", "مرضعات": "🥛 مرضعات", "صيانة": "🌿 صيانة"}.get(x, x),
                    key="horse_t_v1111",
                )
                w_tape = _g("weight_tape_widget", None)
                hw = w_tape("خيول", "horse_w_v1111", 450.0) if callable(w_tape) else st.number_input("⚖️ الوزن:", 150.0, 800.0, 450.0, 10.0, key="horse_w_fb")
                fn_horse = _g("get_horse_requirements", None)
                if callable(fn_horse):
                    requirement = fn_horse(ht, hw)
                    animal_choice, production_type, std_key_global = "خيول", ht, f"خيول_{ht}"

            with a_tabs[5]:
                st.markdown("### 🐔 الدواجن — NRC 1994")
                ps = st.selectbox("النوع:", ["لاحم", "بياض"], key="poultry_s_v1111")
                pa = st.number_input("📅 العمر (أسابيع):", 1, 80, 1, key="poultry_a_v1111") if ps == "لاحم" else 20
                fn_poultry = _g("get_poultry_requirements", None)
                if callable(fn_poultry):
                    requirement = fn_poultry(ps, pa)
                    animal_choice, production_type, std_key_global = "دواجن", ps, f"دواجن_{ps}"

            with a_tabs[6]:
                st.markdown("### 🦆 السمان — NRC 1994")
                qt = st.selectbox("النوع:", ["تسمين", "بياض"], key="quail_t_v1111")
                qa = st.number_input("📅 العمر:", 1, 50, 1, key="quail_a_v1111")
                fn_quail = _g("get_quail_requirements", None)
                if callable(fn_quail):
                    requirement = fn_quail(qt, qa)
                    animal_choice, production_type, std_key_global = "سمان", qt, f"سمان_{qt}"

            with a_tabs[7]:
                st.markdown("### 🐟 الأسماك — NRC 2011")
                fs = st.selectbox("النوع:", ["البلطي النيلي", "الكارب الشائع", "القرموط", "السلمون", "الجمبري"], key="fish_s_v1111")
                fst = st.selectbox("المرحلة:", ["بادئ زريعة", "نمو", "تسمين"], key="fish_st_v1111")
                fn_fish = _g("get_fish_requirements", None)
                if callable(fn_fish):
                    requirement = fn_fish(fs, fst)
                    animal_choice, production_type, std_key_global = "أسماك", fst, f"أسماك_{fst}"

            with a_tabs[8]:
                st.markdown("### 🐇 الأرانب — NRC/INRA")
                rt = st.selectbox("الحالة:", ["تسمين", "حليب", "صيانة"], key="rabbit_t_v1111")
                rw = st.number_input("⚖️ الوزن:", 0.5, 8.0, 4.0, 0.2, key="rabbit_w_v1111")
                fn_rabbit = _g("get_rabbit_requirements", None)
                if callable(fn_rabbit):
                    requirement = fn_rabbit(rt, rw)
                    animal_choice, production_type, std_key_global = "أرانب", rt, f"أرانب_{rt}"

            if requirement:
                st.markdown("---")
                st.markdown('<div class="section-title">📋 الاحتياجات</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="physio-card"><b>الهدف:</b> {html.escape(str(getattr(requirement, "name_ar", "") or ""))}<br>{html.escape(str(getattr(requirement, "note", "") or ""))}</div>', unsafe_allow_html=True)

                r1, r2, r3, r4 = st.columns(4)
                r1.metric("DP %", f"{float(getattr(requirement, 'DP', 0.0) or 0.0):.1f}%")
                r2.metric("CP %", f"{float(getattr(requirement, 'CP', 0.0) or 0.0):.1f}%")
                r3.metric("SE", f"{float(getattr(requirement, 'SE', 0.0) or 0.0):.0f}")
                r4.metric("NDF %", f"{float(getattr(requirement, 'NDF', 0.0) or 0.0):.1f}%")

                st.markdown("### 🌾 المكونات")
                all_ings, prices_map = [], {}
                for _, items in (lib or {}).items():
                    if isinstance(items, dict):
                        for ing_n, info in items.items():
                            if isinstance(info, dict):
                                all_ings.append(ing_n)
                                prices_map[ing_n] = float(info.get("price", 300) or 300)

                defaults = _call_if_exists("get_default_selections", animal_choice, production_type, requirement, default=[]) or []
                defaults = [d for d in defaults if d in all_ings]
                if not defaults and all_ings:
                    defaults = all_ings[: min(5, len(all_ings))]

                sel_ings = st.multiselect("المكونات:", all_ings, default=defaults, key="sel_ings_v1111")

                custom_prices = {}
                if sel_ings:
                    with st.expander("💵 الأسعار ($/طن)", expanded=False):
                        for ing_n in sel_ings:
                            custom_prices[ing_n] = st.number_input(ing_n, 0.0, 10000.0, float(prices_map.get(ing_n, 300.0)), 10.0, key=f"p_{ing_n}")

                col_q, col_b = st.columns(2)
                with col_q:
                    min_q = st.slider("🎯 الجودة المطلوبة %:", 50, 95, 70, 5, key="min_q_v1111")
                with col_b:
                    st.info(f"الأساس: **{basis_code}**")

                if st.button("🚀 صياغة", type="primary", use_container_width=True, key="gen_btn_v1111"):
                    if len(sel_ings) < 2:
                        st.error("⚠️ اختر مكونين على الأقل")
                    else:
                        with st.spinner("⚙️ جاري الحساب..."):
                            req_to_std = _g("requirement_to_standard", None)
                            std_dict = req_to_std(requirement) if callable(req_to_std) else {}
                            res = _call_if_exists(
                                "auto_formulate_smart",
                                sel_ings,
                                custom_prices or prices_map,
                                std_dict,
                                standard_key=std_key_global,
                                basis=basis_code,
                                min_quality=min_q,
                                animal_type=animal_choice,
                                production_type=production_type,
                                default={"success": False, "message": "تعذر الصياغة"},
                            )
                        if res and res.get("success"):
                            st.session_state["last_formulation_result"] = res
                            st.session_state["last_formulation_context"] = {"animal": animal_choice, "production": production_type, "requirement": requirement, "basis": basis_code, "standard_key": std_key_global}
                            st.session_state["active_formula"] = res.get("formula", {})
                            st.session_state["formulation_history"].append({"ts": datetime.now().strftime("%H:%M"), "animal": animal_choice, "quality": res.get("quality_score", 0.0), "cost": res.get("cost", 0.0)})
                            st.session_state["formulation_history"] = st.session_state["formulation_history"][-50:]
                        else:
                            st.error(f"❌ {(res or {}).get('message', 'فشل')}")

                if st.session_state.get("last_formulation_result"):
                    res = st.session_state["last_formulation_result"]
                    ctx = st.session_state.get("last_formulation_context", {})
                    q = float(res.get("quality_score", 0.0) or 0.0)
                    cost_v = float(res.get("cost", 0.0) or 0.0)

                    st.markdown("---")
                    if res.get("meets_standard", q >= 70.0):
                        st.markdown(f"""<div class="quality-good-v113"><h3 style="color:#1b5e20; margin:0;">✅ جودة: {q:.1f}%</h3></div>""", unsafe_allow_html=True)
                    else:
                        st.markdown(f"""<div class="quality-bad-v113"><h3 style="color:#c62828; margin:0;">⚠️ جودة: {q:.1f}%</h3></div>""", unsafe_allow_html=True)

                    if res.get("warning"):
                        st.warning(res["warning"])

                    m1, m2, m3 = st.columns(3)
                    m1.metric("🧬 الجودة", f"{q:.1f}%")
                    m2.metric("💰 التكلفة", f"${cost_v:.2f}/طن")
                    m3.metric("⚙️ المحرك", res.get("solver", "LP"))

                    st.markdown("### 📊 التركيبة")
                    f_dict = res.get("formula") or {}
                    st.dataframe(pd.DataFrame([{"المكوّن": k, "النسبة %": f"{float(v):.2f}%", "كجم/طن": f"{float(v)*10:.1f}"} for k, v in f_dict.items()]), use_container_width=True, hide_index=True)

                    act = res.get("actual_nutrients") or {}
                    if act:
                        st.markdown("### 🧪 التحليل")
                        a1, a2, a3, a4 = st.columns(4)
                        a1.metric("CP %", f"{float(act.get('CP', 0.0)):.2f}%")
                        a2.metric("DP %", f"{float(act.get('DP', 0.0)):.2f}%")
                        a3.metric("SE", f"{float(act.get('SE', 0.0)):.1f}")
                        a4.metric("NDF %", f"{float(act.get('NDF', 0.0)):.2f}%")

                    ch1, ch2 = st.columns(2)
                    with ch1:
                        _render_chart_image(_call_if_exists("create_colorful_pie_chart", f_dict), caption="النسب")
                    with ch2:
                        _render_chart_image(_call_if_exists("create_gauge_chart", q), caption="الجودة")

                    try:
                        pdf_generator_obj = _g("pdf_gen", None)
                        if pdf_generator_obj and hasattr(pdf_generator_obj, "generate_report"):
                            pdf_b = pdf_generator_obj.generate_report(
                                formula=f_dict,
                                requirement=ctx.get("requirement", requirement),
                                animal_type=ctx.get("animal", animal_choice),
                                breed=ctx.get("production", production_type),
                                cost=cost_v,
                                requester_name=st.session_state.get("chat_username", "مستخدم"),
                                protein_basis=ctx.get("basis", basis_code),
                                standard_key=ctx.get("standard_key", std_key_global),
                                include_charts=True,
                                quality_score=q,
                            )
                            _call_if_exists(
                                "render_pdf_download_with_approval",
                                pdf_bytes=pdf_b,
                                file_name=f"Formulation_{ctx.get('animal','Feed')}_{datetime.now():%Y%m%d}.pdf",
                                doc_title=f"تركيبة — {ctx.get('animal','')} — {ctx.get('production','')}",
                                user_role=role,
                                user_name=st.session_state.get("chat_username", "مستخدم"),
                                doc_context={"الحيوان": ctx.get("animal", ""), "الإنتاج": ctx.get("production", ""), "الجودة": f"{q:.1f}%"},
                                key_suffix="model_v1111",
                            )
                    except Exception as e:
                        st.error(f"⚠️ {e}")

                    render_share_buttons(f_dict, ctx.get("animal", animal_choice), q, cost_v, key_suffix="model_v1111")
                    _render_consult_button(ctx.get("animal", animal_choice), q, cost_v, "model_v1111")
        except Exception as e:
            st.error(f"⚠️ {e}")
            with st.expander("التفاصيل"):
                st.code(traceback.format_exc())


if "🎯 NLP" in tab_map:
    with tab_map["🎯 NLP"]:
        try:
            st.markdown('<div class="section-title">🎯 التحسين غير الخطي</div>', unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            with c1:
                nlp_animal = st.selectbox("🐾 الحيوان:", ["أبقار", "أغنام", "ماعز", "إبل", "خيول", "دواجن", "سمان", "أسماك", "أرانب"], key="nlp_a_v1111")
            with c2:
                nlp_prod = st.text_input("🎯 الحالة:", "حليب_عالي", key="nlp_p_v1111")
            price_prod = st.number_input("💵 سعر المنتج ($/كجم أو لتر):", 0.1, 100.0, 2.5, 0.1, key="nlp_pp_v1111")

            ing_lookup = _call_if_exists("_get_ingredient_lookup", default={}) or {}
            all_n = list(ing_lookup.keys())
            nlp_sel = st.multiselect("المكونات:", all_n, default=all_n[: min(5, len(all_n))], key="nlp_sel_v1111")

            nlp_prices = {}
            if nlp_sel:
                with st.expander("💵 الأسعار", expanded=False):
                    for n in nlp_sel:
                        nlp_prices[n] = st.number_input(n, 0.0, 10000.0, float((ing_lookup.get(n) or {}).get("price", 300.0)), 10.0, key=f"nlp_p_{n}")

            if st.button("🚀 تحسين NLP", type="primary", use_container_width=True, key="nlp_run_v1111"):
                if len(nlp_sel) < 2:
                    st.error("⚠️ اختر مكونين على الأقل")
                else:
                    with st.spinner("⚙️ جاري التحسين..."):
                        nlp_res = _call_if_exists("nlp_optimize_feed", nlp_sel, ing_lookup, nlp_prices, nlp_animal, nlp_prod, price_prod, default={"success": False, "message": "تعذر التحسين"})
                    if nlp_res and nlp_res.get("success"):
                        st.success("✅ تم")
                        if nlp_res.get("warning"):
                            st.warning(nlp_res["warning"])
                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("💰 التكلفة", f"${float(nlp_res.get('final_cost', 0.0)):.4f}")
                        m2.metric("📈 الربح الأقصى", f"${float(nlp_res.get('max_profit', 0.0)):.4f}")
                        m3.metric("🧬 CP", f"{float(nlp_res.get('final_cp', 0.0)):.2f}%")
                        m4.metric("⚡ ME", f"{float(nlp_res.get('final_me', 0.0)):.1f}")
                        st.markdown(f"**الاستراتيجية:** `{nlp_res.get('strategy', '')}`")
                        st.dataframe(pd.DataFrame([{"المكوّن": k, "النسبة %": f"{float(v):.2f}%"} for k, v in (nlp_res.get("formula") or {}).items()]), use_container_width=True, hide_index=True)

                        _render_chart_image(_call_if_exists("create_nlp_profit_curve", nlp_res, nlp_sel, ing_lookup, nlp_prices), caption="منحنى الربح")

                        try:
                            pdf_generator_obj = _g("pdf_gen", None)
                            if pdf_generator_obj and hasattr(pdf_generator_obj, "generate_nlp_math_pdf"):
                                pdf_nlp = pdf_generator_obj.generate_nlp_math_pdf(nlp_res, nlp_animal, nlp_prod, nlp_sel, ing_lookup, nlp_prices)
                                _call_if_exists(
                                    "render_pdf_download_with_approval",
                                    pdf_bytes=pdf_nlp,
                                    file_name=f"NLP_{nlp_animal}_{datetime.now():%Y%m%d}.pdf",
                                    doc_title=f"NLP — {nlp_animal} — {nlp_prod}",
                                    user_role=role,
                                    user_name=st.session_state.get("chat_username", "مستخدم"),
                                    doc_context={"الحيوان": nlp_animal, "الحالة": nlp_prod, "الربح": f"${float(nlp_res.get('max_profit', 0.0)):.4f}"},
                                    key_suffix="nlp_v1111",
                                )
                        except Exception as e:
                            st.error(f"⚠️ {e}")
                    else:
                        st.error(f"❌ {(nlp_res or {}).get('message', 'فشل')}")
        except Exception as e:
            st.error(f"⚠️ {e}")


if "🌰 الزيوت" in tab_map:
    with tab_map["🌰 الزيوت"]:
        try:
            st.markdown('<div class="section-title">🌰 الزيوت والدهون</div>', unsafe_allow_html=True)
            oil_ings = _call_if_exists("get_oil_ingredients", default={}) or {}
            oil_std_map = _g("MAX_OIL_PERCENTAGE", {}) or {}
            if oil_ings and oil_std_map:
                sel_oil = st.selectbox("الزيت:", list(oil_ings.keys()), key="oil_s_v1111")
                sel_std = st.selectbox("المعيار:", list(oil_std_map.keys()), key="oil_st_v1111")
                oil_pct = st.number_input("النسبة %:", 0.0, 20.0, 2.0, 0.25, key="oil_p_v1111")
                std_info = _call_if_exists("get_oil_standard", sel_std, default={}) or {}
                max_p = float(std_info.get("max", 5.0) or 5.0)
                opt_p = float(std_info.get("optimal", 2.0) or 2.0)

                o_data = oil_ings.get(sel_oil) or {}
                se_gain = float(o_data.get("SE", 0.0) or 0.0) * (oil_pct / 100.0)
                ee_gain = float(o_data.get("EE", 0.0) or 0.0) * (oil_pct / 100.0)
                price_ton = float(o_data.get("price", 1000.0) or 1000.0)
                cost_add = (oil_pct / 100.0) * price_ton

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("⚡ SE", f"+{se_gain:.1f}")
                m2.metric("🫒 EE %", f"+{ee_gain:.2f}%")
                m3.metric("💰 تكلفة/طن", f"+${cost_add:.2f}")
                m4.metric("🎯 الأمثل", f"{opt_p:.1f}%")

                if oil_pct > max_p:
                    st.error(f"⚠️ تجاوز الحد ({max_p}%)")
                elif oil_pct > opt_p:
                    st.warning(f"💡 أعلى من الأمثل ({opt_p}%) — الحد {max_p}%")
                else:
                    st.success(f"✅ آمن (الحد {max_p}%)")
                if std_info.get("source"):
                    st.info(f"📖 {std_info['source']}")
                if o_data.get("desc"):
                    st.markdown(f"**الوصف:** {o_data['desc']}")
        except Exception as e:
            st.error(f"⚠️ {e}")


if "🍼 بدائل الحليب" in tab_map:
    with tab_map["🍼 بدائل الحليب"]:
        try:
            st.markdown('<div class="section-title">🍼 بدائل الحليب</div>', unsafe_allow_html=True)
            mr_stds = _g("MILK_REPLACER_STANDARDS", {}) or {}
            mr_ings = _g("MILK_REPLACER_INGREDIENTS", {}) or {}
            if mr_stds and mr_ings:
                mr_a = st.selectbox("النوع:", list(mr_stds.keys()), key="mr_a_v1111")
                mr_kg = st.number_input("الكمية (كجم):", 10.0, 5000.0, 100.0, 10.0, key="mr_kg_v1111")
                all_mr = list(mr_ings.keys())
                mr_sel = st.multiselect("المكونات:", all_mr, default=all_mr[: min(4, len(all_mr))], key="mr_sel_v1111")

                if st.button("🍼 صياغة", type="primary", use_container_width=True, key="mr_run_v1111"):
                    if len(mr_sel) < 3:
                        st.error("⚠️ 3 مكونات على الأقل")
                    else:
                        mr_res = _call_if_exists("formulate_milk_replacer", mr_a, mr_kg, mr_sel, default={"success": False, "message": "تعذر الحساب"})
                        if mr_res and mr_res.get("success"):
                            st.success("✅ تم")
                            if mr_res.get("warning"):
                                st.warning(mr_res["warning"])
                            m1, m2, m3 = st.columns(3)
                            m1.metric("🧬 الجودة", f"{float(mr_res.get('quality_score', 0.0)):.1f}%")
                            m2.metric("⚖️ Ca:P", f"{float(mr_res.get('ca_p_ratio', 0.0)):.2f}")
                            m3.metric("💰 100 كجم", f"${float(mr_res.get('cost_per_100kg', 0.0)):.2f}")

                            st.dataframe(pd.DataFrame([{"المكوّن": k, "النسبة %": f"{float(v):.2f}%", "كجم": f"{float(v)*float(mr_kg)/100.0:.2f}"} for k, v in (mr_res.get("formula") or {}).items()]), use_container_width=True, hide_index=True)

                            act_m = mr_res.get("actual") or {}
                            std_m = mr_res.get("standard") or {}
                            st.dataframe(pd.DataFrame([{"العنصر": k, "المعيار": f"{float(std_m.get(k, 0.0)):.1f}%", "المحسوب": f"{float(act_m.get(k, 0.0)):.1f}%"} for k in ["CP", "Fat", "Ca", "P"] if k in std_m]), use_container_width=True, hide_index=True)

                            try:
                                pdf_generator_obj = _g("pdf_gen", None)
                                if pdf_generator_obj and hasattr(pdf_generator_obj, "generate_milk_replacer_pdf"):
                                    pdf_mr = pdf_generator_obj.generate_milk_replacer_pdf(mr_res)
                                    _call_if_exists(
                                        "render_pdf_download_with_approval",
                                        pdf_bytes=pdf_mr,
                                        file_name=f"MilkReplacer_{datetime.now():%Y%m%d}.pdf",
                                        doc_title=f"بديل حليب — {mr_res.get('animal','')}",
                                        user_role=role,
                                        user_name=st.session_state.get("chat_username", "مستخدم"),
                                        doc_context={"النوع": mr_res.get("animal", ""), "الكمية": f"{mr_kg} كجم", "الجودة": f"{float(mr_res.get('quality_score', 0.0)):.1f}%"},
                                        key_suffix="mr_v1111",
                                    )
                            except Exception as e:
                                st.error(f"⚠️ {e}")
                        else:
                            st.error(f"❌ {(mr_res or {}).get('message', 'فشل')}")
        except Exception as e:
            st.error(f"⚠️ {e}")


if "📷 OCR" in tab_map:
    with tab_map["📷 OCR"]:
        try:
            st.markdown('<div class="section-title">📷 OCR</div>', unsafe_allow_html=True)
            up_img = st.file_uploader("صورة تركيبة:", type=["png", "jpg", "jpeg"], key="ocr_up_v1111")
            if up_img:
                raw_bytes = up_img.getvalue()
                _render_chart_image(raw_bytes, caption="الصورة")
                if st.button("🔍 استخراج", type="primary", use_container_width=True, key="ocr_btn_v1111"):
                    with st.spinner("جاري القراءة..."):
                        ocr_res = _call_if_exists("extract_ingredients_from_image", raw_bytes, default={"success": False, "count": 0, "message": "تعذر القراءة"})
                    if ocr_res and ocr_res.get("success"):
                        st.session_state["last_ocr_result"] = ocr_res
                        st.success(f"✅ {ocr_res.get('count', 0)} مكوّن")
                    else:
                        st.error(f"❌ {(ocr_res or {}).get('message', 'فشل')}")

            if st.session_state.get("last_ocr_result"):
                o = st.session_state["last_ocr_result"]
                if o.get("raw_text"):
                    with st.expander("النص الخام", expanded=False):
                        st.code(o["raw_text"])
                corr_fn = _g("render_ocr_correction_ui", None)
                corr = corr_fn(o.get("ingredients") or {}) if callable(corr_fn) else (o.get("ingredients") or {})
                if corr and st.button("📊 تحليل", type="primary", use_container_width=True, key="ocr_an_v1111"):
                    nut = _call_if_exists("compute_formula_nutrients", corr, default={}) or {}
                    st.session_state["last_ocr_nutrients"] = nut
                    st.session_state["active_formula"] = corr

                if st.session_state.get("last_ocr_nutrients"):
                    nut = st.session_state["last_ocr_nutrients"]
                    n1, n2, n3, n4 = st.columns(4)
                    n1.metric("CP %", f"{float(nut.get('CP', 0.0)):.2f}%")
                    n2.metric("DP %", f"{float(nut.get('DP', 0.0)):.2f}%")
                    n3.metric("SE", f"{float(nut.get('SE', 0.0)):.1f}")
                    n4.metric("NDF %", f"{float(nut.get('NDF', 0.0)):.2f}%")
                    try:
                        pdf_generator_obj = _g("pdf_gen", None)
                        if pdf_generator_obj and hasattr(pdf_generator_obj, "generate_ocr_report"):
                            pdf_o = pdf_generator_obj.generate_ocr_report(corr, nut, o.get("raw_text", ""))
                            _call_if_exists(
                                "render_pdf_download_with_approval",
                                pdf_bytes=pdf_o,
                                file_name=f"OCR_{datetime.now():%Y%m%d}.pdf",
                                doc_title="تقرير OCR",
                                user_role=role,
                                user_name=st.session_state.get("chat_username", "مستخدم"),
                                doc_context={"المكونات": len(corr)},
                                key_suffix="ocr_v1111",
                            )
                    except Exception as e:
                        st.error(f"⚠️ {e}")
        except Exception as e:
            st.error(f"⚠️ {e}")


if "🏗️ الحظائر 3D" in tab_map:
    with tab_map["🏗️ الحظائر 3D"]:
        try:
            st.markdown('<div class="section-title">🏗️ الحظائر 3D</div>', unsafe_allow_html=True)
            b_type = st.radio("النوع:", ["مربط خيول علمي", "حظائر إنتاج حيواني"], horizontal=True, key="barn_t_v1111")
            dims = None

            if b_type == "مربط خيول علمي":
                h_stalls = _g("HORSE_STALL_SCIENCE", {}) or {}
                if h_stalls:
                    c1, c2 = st.columns(2)
                    with c1:
                        nh = st.number_input("🐎 عدد الخيول:", 1, 50, 10, 1, key="h_cnt_v1111")
                    with c2:
                        sk = st.selectbox("المربط:", list(h_stalls.keys()), format_func=lambda k: h_stalls[k].get("name_ar", k), key="h_st_v1111")
                    inc_s = st.checkbox("غرف خدمات وأعلاف", value=True, key="h_srv_v1111")
                    if st.button("🏗️ حساب", type="primary", use_container_width=True, key="h_calc_v1111"):
                        dims = _call_if_exists("calculate_horse_barn_scientific", nh, sk, inc_s)
                        st.session_state["horse_barn_dims"] = dims
                    if dims is None:
                        dims = st.session_state.get("horse_barn_dims")
            else:
                b_stds = _g("BARN_DESIGN_STANDARDS", {}) or {}
                if b_stds:
                    c1, c2 = st.columns(2)
                    with c1:
                        bk = st.selectbox("الحيوان:", list(b_stds.keys()), format_func=lambda k: b_stds[k].get("name_ar", k), key="b_k_v1111")
                    with c2:
                        bc = st.number_input("🔢 العدد:", 1, 100000, 100, 10, key="b_c_v1111")
                    bsys = st.selectbox("النظام:", ["أرضي مفتوح", "مغلق متكامل"], key="b_sys_v1111")
                    if st.button("🏗️ تصميم", type="primary", use_container_width=True, key="b_calc_v1111"):
                        dims = _call_if_exists("calculate_barn_dimensions", bk, bc, bsys)

            if dims and isinstance(dims, dict):
                st.success("✅ تم")
                m1, m2, m3, m4 = st.columns(4)
                m1.metric("📐 المساحة", f"{float(dims.get('total_area_m2', 0.0)):.1f} م²")
                m2.metric("📏 الطول", f"{float(dims.get('length_m', 0.0)):.1f} م")
                m3.metric("📏 العرض", f"{float(dims.get('width_m', 0.0)):.1f} م")
                m4.metric("💰 التكلفة", f"${float(dims.get('cost_total_usd', 0.0)):,.0f}")

                fig3d = _call_if_exists("create_barn_3d_figure", dims)
                if fig3d is not None:
                    st.plotly_chart(fig3d, use_container_width=True)

                try:
                    pdf_b = _call_if_exists("generate_barn_pdf_report", dims)
                    _call_if_exists(
                        "render_pdf_download_with_approval",
                        pdf_bytes=pdf_b,
                        file_name=f"Barn_{datetime.now():%Y%m%d}.pdf",
                        doc_title="تقرير الحظيرة 3D",
                        user_role=role,
                        user_name=st.session_state.get("chat_username", "مستخدم"),
                        doc_context={"المساحة": f"{float(dims.get('total_area_m2', 0.0)):.1f} م²"},
                        key_suffix="barn_v1111",
                    )
                except Exception as e:
                    st.error(f"⚠️ {e}")
        except Exception as e:
            st.error(f"⚠️ {e}")


if "📊 الجدوى" in tab_map:
    with tab_map["📊 الجدوى"]:
        try:
            st.markdown('<div class="section-title">📊 دراسة جدوى</div>', unsafe_allow_html=True)
            c1, c2, c3 = st.columns(3)
            with c1:
                cnt_f = st.number_input("🔢 العدد:", 1, 100000, 100, 10, key="f_cnt_v1111")
                feed_d = st.number_input("🌾 علف/يوم (كجم):", 0.01, 50.0, 2.0, 0.1, key="f_fd_v1111")
                days_f = st.number_input("📅 الدورة (يوم):", 1, 365, 42, 1, key="f_dy_v1111")
            with c2:
                f_price = st.number_input("💰 سعر الطن ($):", 10.0, 5000.0, 350.0, 10.0, key="f_fp_v1111")
                o_cost = st.number_input("🏥 تكاليف أخرى ($):", 0.0, 500000.0, 500.0, 50.0, key="f_oc_v1111")
                rev_u = st.number_input("💵 إيراد/رأس ($):", 0.0, 10000.0, 15.0, 0.5, key="f_rv_v1111")
            with c3:
                mort_pct = st.number_input("📉 النفوق %:", 0.0, 50.0, 5.0, 0.5, key="f_mt_v1111")

            if st.button("📊 احسب", type="primary", use_container_width=True, key="f_run_v1111"):
                surv = int(round(int(cnt_f) * (1.0 - float(mort_pct) / 100.0)))
                tot_feed_tons = (int(cnt_f) * float(feed_d) * int(days_f)) / 1000.0
                feed_c = tot_feed_tons * float(f_price)
                tot_c = feed_c + float(o_cost)
                tot_r = surv * float(rev_u)
                net_p = tot_r - tot_c
                roi = (net_p / tot_c * 100.0) if tot_c > 0 else 0.0

                m1, m2, m3, m4 = st.columns(4)
                m1.metric("💰 التكاليف", f"${tot_c:,.2f}")
                m2.metric("💵 الإيرادات", f"${tot_r:,.2f}")
                m3.metric("📈 الصافي", f"${net_p:,.2f}")
                m4.metric("📊 العائد ROI", f"{roi:.1f}%")

                st.dataframe(pd.DataFrame([{"البند": "الأعلاف", "القيمة ($)": f"${feed_c:,.2f}"}, {"البند": "أخرى", "القيمة ($)": f"${float(o_cost):,.2f}"}, {"البند": "الإيرادات", "القيمة ($)": f"${tot_r:,.2f}"}, {"البند": "الصافي", "القيمة ($)": f"${net_p:,.2f}"}]), use_container_width=True, hide_index=True)
        except Exception as e:
            st.error(f"⚠️ {e}")


if "🐔 المزارع" in tab_map:
    with tab_map["🐔 المزارع"]:
        try:
            st.markdown('<div class="section-title">🐔 إدارة المزارع</div>', unsafe_allow_html=True)
            fn_m = st.text_input("اسم المزرعة:", key="fm_n_v1111")
            fc_m = st.number_input("العدد:", 1, 1000000, 1000, 100, key="fm_c_v1111")
            if st.button("➕ إضافة", type="primary", key="fm_add_v1111"):
                if fn_m.strip():
                    st.session_state["broiler_farms"][fn_m.strip()] = {"count": int(fc_m), "added": datetime.now().strftime("%Y-%m-%d")}
                    st.success("✅ تمت الإضافة")
                    st.rerun()
                else:
                    st.error("⚠️ أدخل الاسم")
            if st.session_state.get("broiler_farms"):
                st.dataframe(pd.DataFrame([{"المزرعة": k, "العدد": v.get("count", 0), "التاريخ": v.get("added", "—")} for k, v in st.session_state["broiler_farms"].items()]), use_container_width=True, hide_index=True)
            else:
                st.info("💡 لا توجد مزارع")
        except Exception as e:
            st.error(f"⚠️ {e}")


if role == "owner":
    if "🏭 المستودعات" in tab_map:
        with tab_map["🏭 المستودعات"]:
            try:
                st.markdown('<div class="section-title">🏭 المستودعات</div>', unsafe_allow_html=True)
                inv = st.session_state.get("inventory") or {}
                if inv:
                    st.dataframe(pd.DataFrame([{"المكوّن": k, "الكمية (طن)": f"{float(v.get('quantity', 0.0)):.2f}", "الحد الأدنى": f"{float(v.get('min_threshold', 0.0)):.2f}"} for k, v in inv.items()]), use_container_width=True, hide_index=True)
                    u_ing = st.selectbox("المكوّن:", list(inv.keys()), key="inv_s_v1111")
                    u_q = st.number_input("كمية جديدة:", 0.0, 100000.0, float((inv.get(u_ing) or {}).get("quantity", 0.0)), 1.0, key="inv_q_v1111")
                    if st.button("💾 تحديث", key="inv_up_v1111"):
                        st.session_state["inventory"][u_ing]["quantity"] = float(u_q)
                        st.success("✅ تم")
                        st.rerun()
            except Exception as e:
                st.error(f"⚠️ {e}")

    if "📋 طلبات PDF" in tab_map:
        with tab_map["📋 طلبات PDF"]:
            try:
                _call_if_exists("render_pdf_requests_admin")
            except Exception as e:
                st.error(f"⚠️ {e}")

    if "🧾 الفواتير" in tab_map:
        with tab_map["🧾 الفواتير"]:
            try:
                st.markdown('<div class="section-title">🧾 الفواتير</div>', unsafe_allow_html=True)
                inv_c = st.text_input("العميل:", key="inv_c_v1111")
                inv_a = st.number_input("المبلغ ($):", 0.0, 1000000.0, 100.0, 10.0, key="inv_a_v1111")
                if st.button("➕ إصدار", type="primary", key="inv_add_v1111"):
                    if inv_c.strip():
                        st.session_state["invoices"].append({"id": f"INV-{len(st.session_state['invoices'])+1:04d}", "client": inv_c.strip(), "amount": float(inv_a), "date": datetime.now().strftime("%Y-%m-%d")})
                        st.success("✅ تم")
                        st.rerun()
                if st.session_state.get("invoices"):
                    st.dataframe(pd.DataFrame(st.session_state["invoices"]), use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"⚠️ {e}")

    if "🖨️ الديباجة" in tab_map:
        with tab_map["🖨️ الديباجة"]:
            try:
                st.markdown('<div class="section-title">🖨️ الديباجة</div>', unsafe_allow_html=True)
                st.markdown(f"**الاسم:** {_SUPERVISOR}  \n**اللقب:** {_SUPERVISOR_TITLE}  \n**التوقيع الرسمي:** {OFFICIAL_SIGNATURE}")
            except Exception as e:
                st.error(f"⚠️ {e}")

    if "📈 التحليلات" in tab_map:
        with tab_map["📈 التحليلات"]:
            try:
                st.markdown('<div class="section-title">📈 التحليلات</div>', unsafe_allow_html=True)
                hist = st.session_state.get("formulation_history") or []
                c1, c2, c3 = st.columns(3)
                c1.metric("التركيبات", len(hist))
                c2.metric("المزارع", len(st.session_state.get("broiler_farms") or {}))
                c3.metric("الفواتير", len(st.session_state.get("invoices") or {}))
                if hist:
                    st.dataframe(pd.DataFrame(hist), use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"⚠️ {e}")


if "💬 غرفة التواصل" in tab_map:
    with tab_map["💬 غرفة التواصل"]:
        try:
            st.markdown('<div class="section-title">💬 غرفة التواصل</div>', unsafe_allow_html=True)
            load_r = _g("_load_chat_rooms", None)
            rooms = load_r() if callable(load_r) else {"🌾 النقاش العام": []}
            if not isinstance(rooms, dict) or not rooms:
                rooms = {"🌾 النقاش العام": []}
            r_names = list(rooms.keys())
            cur_r = st.selectbox("الغرفة:", r_names, key="chat_r_v1111")
            u_n = st.text_input("اسمك:", value=st.session_state.get("chat_username", _safe_username("مستخدم")), key="chat_u_v1111")
            if u_n.strip():
                st.session_state["chat_username"] = _safe_sanitize(u_n.strip(), 50)

            for m in rooms.get(cur_r, [])[-40:]:
                if isinstance(m, dict):
                    st.markdown(f"**{html.escape(str(m.get('user', '')))}** ({html.escape(str(m.get('ts', '')))}): {html.escape(str(m.get('msg', '')))}")

            txt = st.text_input("الرسالة:", key="chat_txt_v1111")
            if st.button("📤 إرسال", type="primary", key="chat_send_v1111"):
                if not check_rate_limit("chat_send", max_calls=20, window=60):
                    st.warning("⏳ تم تجاوز حد الإرسال المؤقت.")
                elif txt.strip():
                    add_m = _g("add_chat_message", None)
                    if callable(add_m) and add_m(cur_r, st.session_state.get("chat_username", "مستخدم"), txt.strip()):
                        st.rerun()
        except Exception as e:
            st.error(f"⚠️ {e}")


if role == "owner" and "🎬 الاستديو" in tab_map:
    with tab_map["🎬 الاستديو"]:
        try:
            st.markdown('<div class="section-title">🎬 الاستديو</div>', unsafe_allow_html=True)
            load_st = _g("_load_studio", None)
            save_st = _g("_save_studio", None)
            st_d = load_st() if callable(load_st) else {"videos": [], "slides": [], "notes": []}
            if not isinstance(st_d, dict):
                st_d = {"videos": [], "slides": [], "notes": []}
            st_d.setdefault("videos", [])
            st_d.setdefault("slides", [])
            st_d.setdefault("notes", [])

            vt = st.text_input("عنوان الفيديو:", key="st_vt_v1111")
            vu = st.text_input("الرابط:", key="st_vu_v1111")
            if st.button("➕ إضافة", key="st_va_v1111"):
                if vt.strip() and _is_safe_url(vu.strip()):
                    st_d["videos"].append({"title": vt.strip(), "url": vu.strip(), "date": datetime.now().strftime("%Y-%m-%d")})
                    if callable(save_st):
                        save_st(st_d)
                    st.success("✅ تمت الإضافة")
                    st.rerun()
                elif vu.strip():
                    st.error("⚠️ الرابط يجب أن يبدأ بـ http:// أو https://")

            for v in reversed(st_d.get("videos", [])[-15:]):
                if isinstance(v, dict) and _is_safe_url(v.get("url", "")):
                    st.markdown(f"🎬 **{html.escape(str(v.get('title', '')))}** — [{html.escape(str(v.get('url', '')))}]({v['url']})")
        except Exception as e:
            st.error(f"⚠️ {e}")


if "📚 المراجع" in tab_map:
    with tab_map["📚 المراجع"]:
        try:
            st.markdown('<div class="section-title">📚 المراجع</div>', unsafe_allow_html=True)
            for idx, r in enumerate(_g("GENERAL_REFERENCES", []) or [], 1):
                st.markdown(f"**{idx}.** {html.escape(str(r))}")
        except Exception as e:
            st.error(f"⚠️ {e}")


if "📖 الدليل" in tab_map:
    with tab_map["📖 الدليل"]:
        try:
            st.markdown('<div class="section-title">📖 الدليل</div>', unsafe_allow_html=True)
            st.markdown(f"منصة **{_APP_NAME}** — بإشراف **{_SUPERVISOR}** ({OFFICIAL_SIGNATURE}) لصياغة الأعلاف وتحليل التركيبات وتصميم الحظائر ودراسة الجدوى.")
        except Exception as e:
            st.error(f"⚠️ {e}")

st.markdown("</div>", unsafe_allow_html=True)

st.markdown(f'<div class="mini-signature">🌾 {html.escape(str(_APP_NAME))} • {html.escape(str(OFFICIAL_SIGNATURE))}</div>', unsafe_allow_html=True)
st.markdown(f'<div class="dua-fixed-banner">{html.escape(str(_DUA_SHORT))} • {html.escape(str(_SUPERVISOR))}</div>', unsafe_allow_html=True)
