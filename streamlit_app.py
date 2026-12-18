# ═══════════════════════════════════════════════════════════════════════════
# Tawor Nology 11.7 — الجزء 1 من 4: الثوابت، الأمان، التحسين، والبيانات
# ═══════════════════════════════════════════════════════════════════════════

import base64
import hashlib
import hmac
import html
import io
import json
import os
import random
import re
import secrets
import tempfile
import threading
import time as _time
import traceback
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

import numpy as np
import pandas as pd
import streamlit as st

try:
    import cv2
    import pytesseract
    OCR_AVAILABLE = True
except Exception:
    OCR_AVAILABLE = False

try:
    from scipy.optimize import linprog, minimize
    SCIPY_AVAILABLE = True
except Exception:
    linprog = None
    minimize = None
    SCIPY_AVAILABLE = False

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import animation
    from matplotlib.patches import Circle, Wedge
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    MATPLOTLIB_AVAILABLE = True
except Exception:
    MATPLOTLIB_AVAILABLE = False

try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except Exception:
    PLOTLY_AVAILABLE = False

try:
    from PIL import Image as PILImage
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

try:
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import (
        HRFlowable, Image as RLImage, PageBreak, Paragraph,
        SimpleDocTemplate, Spacer, Table, TableStyle,
    )
    import arabic_reshaper
    from bidi.algorithm import get_display
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False

try:
    import qrcode
    QRCODE_AVAILABLE = True
except Exception:
    QRCODE_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except Exception:
    OPENPYXL_AVAILABLE = False


# ── الثوابت والهوية ────────────────────────────────────────────────────────
APP_NAME = "تاور نولجي — Tawor Nology"
APP_VERSION = "11.7"
APP_TAGLINE = "منصة الإنتاج الحيواني وتغذية الحيوان"
PLATFORM_URL = os.environ.get("TAWOR_PLATFORM_URL", "https://tawornology.app")

SUPERVISOR = "م. عبد القادر إسماعيل تاور"
SUPERVISOR_TITLE = "اختصاصي تغذية الحيوان"
OWNER_EMAIL = os.environ.get("TAWOR_OWNER_EMAIL", "support@tawornology.app")
WHATSAPP_NUMBER = os.environ.get("TAWOR_WHATSAPP", "")

DUA_SHORT = "رحم الله والدي إسماعيل تاور وأختي ابتسام"
DUA_FULL = "اللهم اغفر لوالدي إسماعيل تاور وأختي ابتسام وارحمهما واجعل قبورهما روضة من رياض الجنة."
DUA_QURAN = "﴿ رَّبِّ ارْحَمْهُمَا كَمَا رَبَّيَانِي صَغِيرًا ﴾"
DUA_VERSE = "﴿ وَبَشِّرِ الصَّابِرِينَ الَّذِينَ إِذَا أَصَابَتْهُم مُّصِيبَةٌ قَالُوا إِنَّا لِلَّهِ وَإِنَّا إِلَيْهِ رَاجِعُونَ ﴾"
DUA_VISITOR = "🤲 نسألكم الدعاء لوالدي إسماعيل تاور وأختي ابتسام بالرحمة والمغفرة."

LOGO_OPTIONS = ["assets/logo.png", "logo.png"]
PHOTO_OPTIONS = ["assets/profile.jpg", "profile.jpg"]

CHAT_ROOMS_FILE = "tawor_chat_rooms.json"
STUDIO_FILE = "tawor_studio_content.json"
AUDIT_LOG_FILE = "tawor_audit.log"

_RATE_BUCKETS: Dict[str, List[float]] = {}
_RATE_LOCK = threading.RLock()


# ── طبقة الأمان ────────────────────────────────────────────────────────────
def audit_log(event: str, detail: str = "") -> None:
    try:
        safe_detail = re.sub(r"[\r\n]+", " ", str(detail))[:300]
        line = f"{datetime.now().isoformat()} | {event} | {safe_detail}\n"
        with open(AUDIT_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


def check_rate_limit(bucket: str, max_calls: int = 20, window: int = 60) -> bool:
    now = _time.time()
    with _RATE_LOCK:
        calls = [t for t in _RATE_BUCKETS.get(bucket, []) if now - t < window]
        if len(calls) >= max_calls:
            _RATE_BUCKETS[bucket] = calls
            return False
        calls.append(now)
        _RATE_BUCKETS[bucket] = calls
        return True


def _sanitize_message(text: str, max_len: int = 500) -> str:
    cleaned = re.sub(r"<[^>]*>", "", str(text or ""))
    cleaned = re.sub(r"javascript\s*:", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()[:max_len]


def _is_safe_url(url: str) -> bool:
    try:
        parsed = urlparse((url or "").strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def generate_csrf_token() -> str:
    if "csrf_token" not in st.session_state:
        st.session_state["csrf_token"] = secrets.token_hex(32)
    return st.session_state["csrf_token"]


def _get_owner_code_hash() -> str:
    env_hash = os.environ.get("TAWOR_OWNER_CODE_HASH", "").strip()
    if env_hash:
        return env_hash
    try:
        return str(st.secrets.get("OWNER_CODE_HASH", "")).strip()
    except Exception:
        return ""


def check_owner_code(code: str) -> bool:
    expected = _get_owner_code_hash()
    if not expected or not code:
        return False
    digest = hashlib.sha256(code.encode("utf-8")).hexdigest()
    return hmac.compare_digest(digest, expected)


def _session_valid() -> bool:
    return bool(st.session_state.get("csrf_token")) and st.session_state.get("user_role") in ("owner", "guest")


# ── إدارة الخطوط العربية ───────────────────────────────────────────────────
class FontManager:
    def __init__(self):
        self.font_name = "Helvetica"
        candidates = [
            "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
        if REPORTLAB_AVAILABLE:
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            for path in candidates:
                if os.path.exists(path):
                    try:
                        pdfmetrics.registerFont(TTFont("TaworArabic", path))
                        self.font_name = "TaworArabic"
                        break
                    except Exception:
                        continue


font_mgr = FontManager()


def ar(text) -> str:
    if text is None:
        return ""
    if not REPORTLAB_AVAILABLE:
        return str(text)
    try:
        return get_display(arabic_reshaper.reshape(str(text)), base_dir="R")
    except Exception:
        return str(text)


# ── مكتبة الأعلاف والاحتياجات والزيوت ────────────────────────────────────
BIG_FEEDS_LIBRARY: Dict[str, Dict[str, Dict]] = {
    "الحبوب والطاقة": {
        "ذرة صفراء": {"CP": 8.5, "DP": 6.2, "SE": 78.0, "NDF": 11.0, "ADF": 3.0, "EE": 3.8, "ASH": 1.4, "Ca": 0.03, "P": 0.28, "Lys": 0.26, "Met": 0.20, "ME": 3350, "price": 260.0},
        "شعير مطحون": {"CP": 11.0, "DP": 8.1, "SE": 71.0, "NDF": 20.0, "ADF": 6.5, "EE": 2.0, "ASH": 2.5, "Ca": 0.06, "P": 0.34, "Lys": 0.40, "Met": 0.20, "ME": 2950, "price": 240.0},
        "قمح محلي": {"CP": 12.5, "DP": 9.5, "SE": 77.0, "NDF": 13.0, "ADF": 3.8, "EE": 1.9, "ASH": 1.8, "Ca": 0.05, "P": 0.35, "Lys": 0.38, "Met": 0.22, "ME": 3180, "price": 290.0},
        "نخالة قمح (ردة)": {"CP": 15.5, "DP": 11.2, "SE": 56.0, "NDF": 42.0, "ADF": 12.5, "EE": 3.8, "ASH": 5.5, "Ca": 0.12, "P": 0.95, "Lys": 0.58, "Met": 0.24, "ME": 2150, "price": 190.0},
    },
    "الأكساب والبروتين": {
        "كسب فول صويا 44%": {"CP": 44.0, "DP": 37.5, "SE": 73.0, "NDF": 14.0, "ADF": 9.5, "EE": 1.5, "ASH": 6.2, "Ca": 0.29, "P": 0.65, "Lys": 2.75, "Met": 0.62, "ME": 2550, "price": 480.0},
        "كسب عباد الشمس 36%": {"CP": 36.0, "DP": 29.0, "SE": 61.0, "NDF": 31.0, "ADF": 22.0, "EE": 1.8, "ASH": 6.8, "Ca": 0.38, "P": 0.95, "Lys": 1.25, "Met": 0.78, "ME": 2100, "price": 360.0},
        "كسب بذور القطن": {"CP": 38.0, "DP": 29.5, "SE": 63.0, "NDF": 28.0, "ADF": 19.0, "EE": 2.0, "ASH": 6.5, "Ca": 0.20, "P": 1.05, "Lys": 1.55, "Met": 0.55, "ME": 2220, "price": 370.0},
        "مسحوق أسماك 60%": {"CP": 60.0, "DP": 51.0, "SE": 72.0, "NDF": 0.0, "ADF": 0.0, "EE": 8.0, "ASH": 18.0, "Ca": 4.50, "P": 2.80, "Lys": 4.60, "Met": 1.75, "ME": 3050, "price": 950.0},
    },
    "الأعلاف المالئة": {
        "البرسيم الجاف": {"CP": 17.5, "DP": 12.4, "SE": 48.0, "NDF": 43.0, "ADF": 31.0, "EE": 2.2, "ASH": 9.5, "Ca": 1.35, "P": 0.26, "Lys": 0.75, "Met": 0.22, "ME": 1900, "price": 230.0},
        "تبن قمح": {"CP": 3.8, "DP": 0.9, "SE": 34.0, "NDF": 72.0, "ADF": 46.0, "EE": 1.5, "ASH": 7.5, "Ca": 0.20, "P": 0.08, "Lys": 0.12, "Met": 0.05, "ME": 1400, "price": 110.0},
    },
    "الزيوت النباتية والسمكية": {
        "زيت ذرة": {"CP": 0.0, "DP": 0.0, "SE": 210.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8800, "price": 1450.0, "desc": "غني بأوميغا 6 لرفع الطاقة"},
        "زيت عباد الشمس": {"CP": 0.0, "DP": 0.0, "SE": 208.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8750, "price": 1400.0, "desc": "مصدر طاقة سريع الهضم"},
        "زيت القرطم": {"CP": 0.0, "DP": 0.0, "SE": 205.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8700, "price": 1500.0, "desc": "أوميغا 6 مرتفع"},
        "زيت فول الصويا": {"CP": 0.0, "DP": 0.0, "SE": 209.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8780, "price": 1380.0, "desc": "توازن جيد للأحماض الدهنية"},
        "زيت الكتان": {"CP": 0.0, "DP": 0.0, "SE": 206.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8650, "price": 1650.0, "desc": "غني بأوميغا 3"},
        "زيت الكانولا": {"CP": 0.0, "DP": 0.0, "SE": 207.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8720, "price": 1420.0, "desc": "أوميغا 3 ومتوازن"},
        "زيت السمك (Fish Oil)": {"CP": 0.0, "DP": 0.0, "SE": 212.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8850, "price": 1900.0, "desc": "EPA/DHA للدواجن والأسماك"},
        "زيت النخيل": {"CP": 0.0, "DP": 0.0, "SE": 202.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8500, "price": 1250.0, "desc": "ثبات حراري مرتفع"},
        "زيت جوز الهند": {"CP": 0.0, "DP": 0.0, "SE": 200.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8450, "price": 1750.0, "desc": "أحماض دهنية متوسطة السلسلة"},
        "زيت الزيتون": {"CP": 0.0, "DP": 0.0, "SE": 205.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8650, "price": 2400.0, "desc": "مضادات أكسدة طبيعية"},
        "زيت السمسم": {"CP": 0.0, "DP": 0.0, "SE": 204.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8620, "price": 1850.0, "desc": "طاقة ومناعة"},
        "زيت الفول السوداني": {"CP": 0.0, "DP": 0.0, "SE": 206.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8690, "price": 1600.0, "desc": "استساغة جيدة"},
        "زيت الأفوكادو": {"CP": 0.0, "DP": 0.0, "SE": 205.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 8660, "price": 2300.0, "desc": "طاقة متوازنة"},
    },
    "الأملاح والإضافات": {
        "الحجر الجيري": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 96.0, "Ca": 38.0, "P": 0.02, "Lys": 0.0, "Met": 0.0, "ME": 0, "price": 90.0},
        "فوسفات ثنائي الكالسيوم": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 90.0, "Ca": 23.0, "P": 18.0, "Lys": 0.0, "Met": 0.0, "ME": 0, "price": 620.0},
        "ملح الطعام": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 99.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 0, "price": 120.0},
        "ليسين نقي": {"CP": 94.0, "DP": 90.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 78.8, "Met": 0.0, "ME": 3600, "price": 2100.0},
        "ميثيونين نقي": {"CP": 58.0, "DP": 55.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 99.0, "ME": 3700, "price": 3200.0},
        "يوريا علفية": {"CP": 281.0, "DP": 180.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 0, "price": 540.0},
        "بريمكس تسمين دواجن": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 12.0, "P": 3.0, "Lys": 2.0, "Met": 2.0, "ME": 0, "price": 1800.0},
    },
}


def _get_ingredient_lookup() -> Dict[str, Dict]:
    lookup = {}
    for cat in BIG_FEEDS_LIBRARY.values():
        lookup.update(cat)
    return lookup


def get_oil_ingredients() -> Dict[str, Dict]:
    return dict(BIG_FEEDS_LIBRARY.get("الزيوت النباتية والسمكية", {}))


MAX_OIL_PERCENTAGE = {
    "دواجن_بادي": {"max": 4.0, "optimal": 2.0, "source": "Ross 308 / NRC"},
    "دواجن_نامي": {"max": 6.0, "optimal": 3.5, "source": "Ross 308 / NRC"},
    "دواجن_ناهي": {"max": 8.0, "optimal": 5.0, "source": "Ross 308 / NRC"},
    "دواجن_بياض": {"max": 4.0, "optimal": 2.0, "source": "NRC 1994"},
    "أبقار_حليب_عالي": {"max": 5.0, "optimal": 3.0, "source": "NRC 2001"},
    "أغنام_تسمين_مكثف": {"max": 4.0, "optimal": 2.0, "source": "NRC 2007"},
    "أسماك_تسمين": {"max": 12.0, "optimal": 8.0, "source": "NRC 2011"},
}


def get_oil_standard(std_key: str) -> Dict:
    return MAX_OIL_PERCENTAGE.get(
        std_key, {"max": 5.0, "optimal": 2.5, "source": "NRC"}
    )


@dataclass
class RequirementSpec:
    name_ar: str
    CP: float
    DP: float
    SE: float
    NDF: float = 25.0
    ADF: float = 14.0
    EE: float = 3.5
    ASH: float = 6.0
    Ca: float = 0.8
    P: float = 0.45
    Lys: float = 0.9
    Met: float = 0.35
    note: str = ""


def get_cattle_requirements(stage: str, milk_yield: float = 20.0, weight_kg: float = 500.0) -> RequirementSpec:
    cp = 17.5 if "عالي" in stage else (15.5 if "متوسط" in stage else 13.0)
    return RequirementSpec(f"أبقار ({stage})", cp, cp * 0.72, 72.0, NDF=32.0, ADF=20.0, Ca=0.72, P=0.42, note="NRC 2001")


def get_sheep_requirements(stage: str, is_male: bool = False, weight_kg: float = 50.0, litter_size: int = 1) -> RequirementSpec:
    cp = 16.5 if "مكثف" in stage or "مرضعات" in stage else 13.5
    return RequirementSpec(f"أغنام ({stage})", cp, cp * 0.70, 66.0, NDF=36.0, ADF=22.0, Ca=0.65, P=0.38, note="NRC 2007")


def get_goat_requirements(stage: str, is_male: bool = False, milk_yield: float = 0.0) -> RequirementSpec:
    cp = 16.0 if "عالي" in stage or "تسمين" in stage else 13.0
    return RequirementSpec(f"ماعز ({stage})", cp, cp * 0.70, 65.0, NDF=35.0, ADF=21.0, Ca=0.68, P=0.40, note="NRC 2007")


def get_camel_requirements(stage: str, weight_kg: float = 400.0, milk_yield: float = 5.0) -> RequirementSpec:
    return RequirementSpec(f"إبل ({stage})", 14.5, 10.2, 64.0, NDF=38.0, ADF=24.0, Ca=0.60, P=0.35, note="FAO 2010")


def get_horse_requirements(stage: str, weight_kg: float = 450.0) -> RequirementSpec:
    return RequirementSpec(f"خيول ({stage})", 13.5, 9.8, 68.0, NDF=34.0, ADF=19.0, Ca=0.65, P=0.40, note="NRC 2007")


def get_poultry_requirements(strain: str, age_weeks: int = 1) -> RequirementSpec:
    cp = 22.5 if strain == "لاحم" and age_weeks <= 2 else (19.5 if strain == "لاحم" else 17.5)
    ca = 3.6 if strain == "بياض" else 1.0
    return RequirementSpec(f"دواجن {strain} — أسبوع {age_weeks}", cp, cp * 0.85, 78.0, NDF=12.0, ADF=5.0, Ca=ca, P=0.52, Lys=1.25, Met=0.55, note="NRC / Ross 308")


def get_quail_requirements(qtype: str, age_weeks: int = 1) -> RequirementSpec:
    return RequirementSpec(f"سمان {qtype}", 24.0 if qtype == "تسمين" else 20.0, 19.5, 76.0, Ca=2.5 if qtype == "بياض" else 0.9, P=0.50, note="NRC")


def get_fish_requirements(species: str, stage: str) -> RequirementSpec:
    cp = 34.0 if "بادئ" in stage else 28.0
    return RequirementSpec(f"{species} — {stage}", cp, cp * 0.86, 80.0, Ca=1.2, P=0.70, note="NRC Fish")


def get_rabbit_requirements(stage: str, weight_kg: float = 4.0) -> RequirementSpec:
    return RequirementSpec(f"أرانب ({stage})", 17.0, 13.0, 70.0, NDF=30.0, ADF=16.0, Ca=0.90, P=0.50, note="NRC")


def requirement_to_standard(req: RequirementSpec) -> Dict[str, float]:
    return {
        "CP": req.CP, "DP": req.DP, "SE": req.SE, "NDF": req.NDF,
        "ADF": req.ADF, "EE": req.EE, "ASH": req.ASH, "Ca": req.Ca,
        "P": req.P, "Lys": req.Lys, "Met": req.Met,
    }


def compute_formula_nutrients(formula: Dict[str, float]) -> Dict[str, float]:
    lookup = _get_ingredient_lookup()
    totals = {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0, "ME": 0.0}
    total_pct = sum(formula.values()) or 100.0
    for name, pct in formula.items():
        spec = lookup.get(name)
        if not spec:
            continue
        w = pct / total_pct
        for k in totals:
            totals[k] += spec.get(k, 0.0) * w
    return totals


def evaluate_difference(pct_diff: float, standard_value: float = 0.0) -> Dict:
    ad = abs(pct_diff)
    if ad <= 5:
        return {"label": "🎯 مثالية", "bg": "#c8e6c9", "score": 100}
    if ad <= 12:
        return {"label": "✅ جيدة", "bg": "#dcedc8", "score": 85}
    if ad <= 22:
        return {"label": "⚠️ مقبولة", "bg": "#fff3e0", "score": 65}
    return {"label": "❌ انحراف", "bg": "#ffcdd2", "score": 35}


def compute_sensitivity(formula: Dict[str, float], targets: Dict[str, float], animal_type: str) -> Dict[str, Dict]:
    lookup = _get_ingredient_lookup()
    base = compute_formula_nutrients(formula)
    out = {}
    for k in ("CP", "DP", "SE", "Ca", "P"):
        t = targets.get(k, 0.0)
        if t <= 0 or not formula:
            continue
        driver = max(formula.keys(), key=lambda ing: lookup.get(ing, {}).get(k, 0.0) * formula[ing])
        drv_val = lookup.get(driver, {}).get(k, 0.0) * 0.05
        delta_val = drv_val - base.get(k, 0.0) * 0.05
        delta_q = max(-25.0, min(25.0, (delta_val / t) * 100.0))
        out[k] = {"driver_ingredient": driver, "delta_quality": delta_q, "delta_value": delta_val}
    return out


def get_default_selections(animal_choice: str, production_type: str, requirement: RequirementSpec) -> set:
    if animal_choice in ("دواجن", "سمان", "أسماك"):
        return {"ذرة صفراء", "كسب فول صويا 44%", "الحجر الجيري", "فوسفات ثنائي الكالسيوم", "ملح الطعام", "بريمكس تسمين دواجن"}
    return {"ذرة صفراء", "شعير مطحون", "نخالة قمح (ردة)", "كسب فول صويا 44%", "البرسيم الجاف", "الحجر الجيري", "ملح الطعام"}


def auto_formulate_smart(selected: List[str], prices: Dict[str, float], custom_std: Dict[str, float], standard_key: str = "", basis: str = "DP", min_quality: float = 70.0, animal_type: str = "", production_type: str = "") -> Dict:
    lookup = _get_ingredient_lookup()
    valid = [x for x in selected if x in lookup]
    if len(valid) < 2:
        return {"success": False, "message": "يلزم اختيار مكونين صالحين على الأقل"}
    n = len(valid)
    weights = np.ones(n, dtype=float)
    if SCIPY_AVAILABLE and linprog is not None:
        c = np.array([prices.get(x, lookup[x].get("price", 300.0)) for x in valid], dtype=float)
        bounds = [(2.0, 55.0) if "كسب" in x or "ذرة" in x or "شعير" in x else (0.2, 25.0) for x in valid]
        res = linprog(c, A_eq=np.ones((1, n)), b_eq=[100.0], bounds=bounds, method="highs")
        if res.success and res.x is not None:
            weights = res.x
    weights = weights / weights.sum() * 100.0
    formula = {name: round(float(pct), 2) for name, pct in zip(valid, weights) if pct > 0.05}
    actual = compute_formula_nutrients(formula)
    cost = sum(formula.get(k, 0.0) * prices.get(k, lookup[k].get("price", 300.0)) / 100.0 for k in formula)
    scores = []
    for k, sv in custom_std.items():
        if sv > 0:
            pct_diff = ((actual.get(k, 0.0) - sv) / sv) * 100.0
            scores.append(evaluate_difference(pct_diff, sv)["score"])
    quality = float(np.mean(scores)) if scores else 75.0
    oil_std = get_oil_standard(standard_key)
    total_oil = sum(pct for k, pct in formula.items() if k in get_oil_ingredients())
    return {
        "success": True,
        "formula": formula,
        "actual_nutrients": actual,
        "cost": round(cost, 2),
        "total_oil": round(total_oil, 2),
        "oil_std": oil_std,
        "quality_score": round(quality, 1),
        "meets_standard": quality >= min_quality,
    }


def nlp_optimize_feed(ingredients: List[str], ing_data: Dict[str, Dict], prices: Dict[str, float], target_me: float = 3000.0, target_cp: float = 20.0, price_product: float = 2.5) -> Dict:
    if not SCIPY_AVAILABLE or minimize is None:
        return {"success": False, "message": "SciPy غير متاح"}
    n = len(ingredients)
    x0 = np.ones(n) / n
    bounds = [(0.0, 1.0)] * n
    cons = [{"type": "eq", "fun": lambda x: np.sum(x) - 1.0}]
    costs = np.array([prices.get(i, ing_data[i].get("price", 300.0)) / 1000.0 for i in ingredients])
    mes = np.array([ing_data[i].get("ME", 2500.0) for i in ingredients])
    cps = np.array([ing_data[i].get("CP", 15.0) for i in ingredients])

    def obj(x):
        feed_cost = float(np.dot(x, costs))
        rev = price_product * (0.45 * (float(np.dot(x, mes)) / max(target_me, 1.0)))
        pen = 0.0
        if np.dot(x, mes) < target_me:
            pen += ((target_me - np.dot(x, mes)) / target_me) * 10.0
        if np.dot(x, cps) < target_cp:
            pen += ((target_cp - np.dot(x, cps)) / target_cp) * 10.0
        return (feed_cost - rev) + pen

    res = minimize(obj, x0, method="SLSQP", bounds=bounds, constraints=cons)
    if not res.success:
        return {"success": False, "message": res.message}
    x = np.clip(res.x, 0.0, 1.0)
    x = x / (x.sum() or 1.0)
    final_cost = float(np.dot(x, costs))
    final_me = float(np.dot(x, mes))
    final_cp = float(np.dot(x, cps))
    profit = (price_product * (0.45 * (final_me / max(target_me, 1.0)))) - final_cost
    return {
        "success": True,
        "formula": {ing: round(float(p * 100), 2) for ing, p in zip(ingredients, x) if p > 0.005},
        "final_cost": final_cost,
        "final_me": final_me,
        "final_cp": final_cp,
        "max_profit": profit,
    }


def create_nlp_profit_curve(result: Dict, ingredients: List[str], ing_data: Dict[str, Dict], prices: Dict[str, float]):
    if not PLOTLY_AVAILABLE:
        return None
    factors = np.linspace(0.7, 1.3, 25)
    base_cost = result["final_cost"]
    base_rev = result["max_profit"] + base_cost
    profits = [(base_rev * f) - base_cost for f in factors]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=factors * 100, y=profits, mode="lines+markers", name="منحنى الربحية"))
    fig.update_layout(title="حساسية الربح لتغير سعر المنتج (%)", xaxis_title="نسبة السعر %", yaxis_title="الربح ($)", height=360)
    return fig


def generate_nlp_pdf(result: Dict, ingredients: List[str]) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=60, bottomMargin=60)
    story = [
        Paragraph(ar("تقرير التحسين غير الخطي NLP"), ParagraphStyle("h", fontName=font_mgr.font_name, fontSize=18, alignment=TA_CENTER)),
        Spacer(1, 14),
        Paragraph(ar(f"الربح المتوقع: ${result['max_profit']:.4f} | التكلفة: ${result['final_cost']:.4f}/كجم"), ParagraphStyle("b", fontName=font_mgr.font_name, fontSize=12, alignment=TA_RIGHT)),
    ]
    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


# ── بدائل الحليب ──────────────────────────────────────────────────────────
MILK_REPLACER_STANDARDS = {
    "عجول أبقار": {"CP": 22.0, "Fat": 18.0, "Lactose": 42.0, "Ca": 0.90, "P": 0.70, "Lys": 2.0, "Met": 0.70, "Ca_P_optimal": (1.2, 1.5), "source": "NRC 2001", "notes": "بديل حليب عجول رضاعة"},
    "حملان أغنام": {"CP": 24.0, "Fat": 22.0, "Lactose": 38.0, "Ca": 1.00, "P": 0.75, "Lys": 2.2, "Met": 0.75, "Ca_P_optimal": (1.2, 1.6), "source": "NRC 2007", "notes": "بديل حليب حملان"},
}

MILK_REPLACER_INGREDIENTS = {
    "حليب مجفف منزوع الدسم": {"price": 4.2, "type": "بروتين", "max": 50.0, "CP": 35.0, "Fat": 1.0, "Lactose": 52.0, "Ca": 1.25, "P": 1.0, "Lys": 2.6, "Met": 0.9},
    "مصل اللبن الحلو": {"price": 1.8, "type": "لاكتوز", "max": 45.0, "CP": 12.0, "Fat": 1.0, "Lactose": 72.0, "Ca": 0.8, "P": 0.7, "Lys": 0.9, "Met": 0.25},
    "دهن جوز الهند المجفف": {"price": 5.5, "type": "دهن", "max": 30.0, "CP": 0.0, "Fat": 80.0, "Lactose": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0},
    "كربونات الكالسيوم": {"price": 0.6, "type": "معدن", "max": 3.0, "CP": 0.0, "Fat": 0.0, "Lactose": 0.0, "Ca": 38.0, "P": 0.0, "Lys": 0.0, "Met": 0.0},
}


def formulate_milk_replacer(animal: str, volume: float, selected: List[str]) -> Dict:
    std = MILK_REPLACER_STANDARDS[animal]
    valid = [x for x in selected if x in MILK_REPLACER_INGREDIENTS]
    if len(valid) < 3:
        return {"success": False, "message": "اختر 3 مكونات على الأقل"}
    n = len(valid)
    formula = {name: round(100.0 / n, 2) for name in valid}
    actual = {"CP": 0.0, "Fat": 0.0, "Lactose": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0}
    cost_per_100kg = 0.0
    for name, pct in formula.items():
        d = MILK_REPLACER_INGREDIENTS[name]
        w = pct / 100.0
        for k in actual:
            actual[k] += d.get(k, 0.0) * w
        cost_per_100kg += d["price"] * 100.0 * w
    ca_p = actual["Ca"] / actual["P"] if actual["P"] > 0 else 0.0
    diffs = [abs(actual[k] - std[k]) / max(std[k], 0.1) * 100.0 for k in actual if std.get(k, 0) > 0]
    quality = max(0.0, min(100.0, 100.0 - (np.mean(diffs) * 0.6 if diffs else 20.0)))
    return {
        "success": True,
        "animal": animal,
        "volume": volume,
        "standard": std,
        "targets": std,
        "actual": actual,
        "formula": formula,
        "strategy": "توازن قياسي (4 مكونات مثالية)" if len(valid) >= 4 else "توازن مبدئي",
        "used_count": len(valid),
        "used_pct": 100.0,
        "ca_p_ratio": round(ca_p, 2),
        "quality_score": round(quality, 1),
        "cost_per_kg": round(cost_per_100kg / 100.0, 2),
        "cost_per_100kg": round(cost_per_100kg, 2),
        "warning": None if len(valid) >= 4 else "إضافة مكون رابع تحسن توازن الدهن واللاكتوز.",
    }
# ═══════════════════════════════════════════════════════════════════════════
# Tawor Nology 11.7 — الجزء 2 من 4: OCR، الحظائر 3D، الجدوى الفنية، و PDF
# ═══════════════════════════════════════════════════════════════════════════


# ── معايير تصميم الحظائر (MWPS-1 / FAO 2012) ──────────────────────────────
BARN_DESIGN_STANDARDS: Dict[str, Dict] = {
    "broiler": {
        "name_ar": "دواجن تسمين (Broilers)",
        "area_per_head_m2": 0.08,
        "height_m": 3.5,
        "feed_kg_day": 0.11,
        "water_l_day": 0.25,
        "birds_per_worker": 5000,
        "annual_prod_per_head": 6.0 * 2.3,  # كجم وزن حي/سنة (6 دورات)
        "prod_unit": "كجم",
        "width_ratio": 0.30,
        "color": "#e8f5e9",
    },
    "layer": {
        "name_ar": "دواجن بياضة (Layers)",
        "area_per_head_m2": 0.14,
        "height_m": 3.8,
        "feed_kg_day": 0.12,
        "water_l_day": 0.28,
        "birds_per_worker": 4000,
        "annual_prod_per_head": 290.0,  # بيضة/سنة
        "prod_unit": "بيضة",
        "width_ratio": 0.32,
        "color": "#fff8e1",
    },
    "dairy": {
        "name_ar": "أبقار حلابة (Dairy Cattle)",
        "area_per_head_m2": 8.5,
        "height_m": 5.0,
        "feed_kg_day": 22.0,
        "water_l_day": 90.0,
        "birds_per_worker": 25,
        "annual_prod_per_head": 6500.0,  # لتر حليب/سنة
        "prod_unit": "لتر",
        "width_ratio": 0.45,
        "color": "#e3f2fd",
    },
    "sheep": {
        "name_ar": "أغنام (Sheep)",
        "area_per_head_m2": 1.6,
        "height_m": 3.6,
        "feed_kg_day": 1.8,
        "water_l_day": 6.0,
        "birds_per_worker": 150,
        "annual_prod_per_head": 35.0,  # كجم لحم/سنة
        "prod_unit": "كجم",
        "width_ratio": 0.40,
        "color": "#f3e5f5",
    },
    "goat": {
        "name_ar": "ماعز (Goats)",
        "area_per_head_m2": 1.5,
        "height_m": 3.5,
        "feed_kg_day": 1.6,
        "water_l_day": 5.5,
        "birds_per_worker": 150,
        "annual_prod_per_head": 320.0,  # لتر حليب/سنة
        "prod_unit": "لتر",
        "width_ratio": 0.40,
        "color": "#fce4ec",
    },
    "camel": {
        "name_ar": "إبل (Camels)",
        "area_per_head_m2": 12.0,
        "height_m": 5.5,
        "feed_kg_day": 10.0,
        "water_l_day": 35.0,
        "birds_per_worker": 20,
        "annual_prod_per_head": 2200.0,  # لتر حليب/سنة
        "prod_unit": "لتر",
        "width_ratio": 0.50,
        "color": "#fff3e0",
    },
    "rabbit": {
        "name_ar": "أرانب (Rabbits)",
        "area_per_head_m2": 0.45,
        "height_m": 3.2,
        "feed_kg_day": 0.16,
        "water_l_day": 0.35,
        "birds_per_worker": 400,
        "annual_prod_per_head": 14.0,  # كجم لحم/سنة
        "prod_unit": "كجم",
        "width_ratio": 0.35,
        "color": "#e0f2f1",
    },
}


def calculate_technical_feasibility(animal_key: str, count: int) -> Optional[Dict]:
    std = BARN_DESIGN_STANDARDS.get(animal_key)
    if not std or count <= 0:
        return None
    total_area = round(count * std["area_per_head_m2"], 1)
    width_m = round(max(6.0, float(np.sqrt(total_area * std["width_ratio"]))), 1)
    length_m = round(total_area / width_m, 1)
    height_m = float(std["height_m"])
    volume_m3 = round(total_area * height_m, 1)

    feed_day_kg = count * std["feed_kg_day"]
    feed_year_ton = (feed_day_kg * 365.0) / 1000.0
    water_day_L = count * std["water_l_day"]
    water_year_m3 = (water_day_L * 365.0) / 1000.0
    workers = max(1, int(np.ceil(count / max(std["birds_per_worker"], 1))))
    annual_prod = count * std["annual_prod_per_head"]

    return {
        "animal_key": animal_key,
        "name_ar": std["name_ar"],
        "count": count,
        "dims": {
            "total_area_m2": total_area,
            "length_m": length_m,
            "width_m": width_m,
            "height_m": height_m,
            "volume_m3": volume_m3,
        },
        "feed": {
            "total_day_kg": round(feed_day_kg, 2),
            "total_year_ton": round(feed_year_ton, 2),
        },
        "water": {
            "total_day_L": round(water_day_L, 1),
            "total_year_m3": round(water_year_m3, 1),
        },
        "labor": {"workers": workers},
        "production": {"annual": round(annual_prod, 1), "unit": std["prod_unit"]},
    }


def render_barn_3d(animal_key: str, count: int) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE:
        return None
    feas = calculate_technical_feasibility(animal_key, count)
    if not feas:
        return None
    d = feas["dims"]
    L, W, H = d["length_m"], d["width_m"], d["height_m"]
    roof_h = H + 1.8

    fig = plt.figure(figsize=(8, 5))
    ax = fig.add_subplot(111, projection="3d")
    verts = [
        [(0, 0, 0), (L, 0, 0), (L, 0, H), (0, 0, H)],
        [(0, W, 0), (L, W, 0), (L, W, H), (0, W, H)],
        [(0, 0, 0), (0, W, 0), (0, W, H), (0, 0, H)],
        [(L, 0, 0), (L, W, 0), (L, W, H), (L, 0, H)],
        [(0, 0, H), (L, 0, H), (L, W / 2, roof_h), (0, W / 2, roof_h)],
        [(0, W, H), (L, W, H), (L, W / 2, roof_h), (0, W / 2, roof_h)],
    ]
    colors = ["#e8f5e9", "#e8f5e9", "#c8e6c9", "#c8e6c9", "#2e7d32", "#1b5e20"]
    for v, c in zip(verts, colors):
        ax.add_collection3d(Poly3DCollection([v], facecolors=c, linewidths=1, edgecolors="#1b5e20", alpha=0.82))

    ax.set_xlim(0, max(L, 1))
    ax.set_ylim(0, max(W, 1))
    ax.set_zlim(0, max(roof_h + 1, 1))
    ax.set_xlabel("الطول (م)")
    ax.set_ylabel("العرض (م)")
    ax.set_zlabel("الارتفاع (م)")
    ax.set_title(f"{feas['name_ar']} — {L}×{W}×{H} م", fontsize=11, fontweight="bold")
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


# ── محرك OCR المحدّث (8 معالجات × 3 لغات × 4 PSM = 96 محاولة) ──────────────
_AR_DIGITS_MAP = str.maketrans("٠١٢٣٤٥٦٧٨٩٫", "0123456789.")

_NUTRIENT_PATTERNS = {
    "CP": r"(?:cp|crude\s*protein|protein|بروتين(?:\s*خام)?)\s*[:=\-]?\s*(\d{1,3}(?:[.,]\d{1,2})?)",
    "ME": r"(?:me|metabolizable\s*energy|طاقة(?:\s*ممثلة)?)\s*[:=\-]?\s*(\d{3,4}(?:[.,]\d{1,2})?)",
    "EE": r"(?:ee|fat|ether\s*extract|دهن|مستخلص\s*أثير)\s*[:=\-]?\s*(\d{1,2}(?:[.,]\d{1,2})?)",
    "NDF": r"(?:ndf|fiber|ألياف(?:\s*خام)?)\s*[:=\-]?\s*(\d{1,2}(?:[.,]\d{1,2})?)",
    "ASH": r"(?:ash|رماد)\s*[:=\-]?\s*(\d{1,2}(?:[.,]\d{1,2})?)",
    "Ca": r"(?:ca|calcium|كالسيوم)\s*[:=\-]?\s*(\d{1,2}(?:[.,]\d{1,2})?)",
    "P": r"(?:(?<![a-z])p(?![a-z])|phosphorus|فوسفور|فسفور)\s*[:=\-]?\s*(\d{1,2}(?:[.,]\d{1,2})?)",
}


def _preprocess_variants_for_ocr(img_bytes: bytes) -> List[Tuple[str, "np.ndarray"]]:
    if not OCR_AVAILABLE:
        return []
    arr = np.frombuffer(img_bytes, dtype=np.uint8)
    bgr = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if bgr is None:
        return []
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    up = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
    blur = cv2.GaussianBlur(up, (5, 5), 0)
    _, otsu = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    adapt = cv2.adaptiveThreshold(up, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(up)
    denoise = cv2.fastNlMeansDenoising(up, h=10)
    kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
    sharp = cv2.filter2D(up, -1, kernel)
    inv = cv2.bitwise_not(otsu)
    return [
        ("gray", gray), ("upscaled", up), ("otsu", otsu), ("adaptive", adapt),
        ("clahe", clahe), ("denoise", denoise), ("sharpen", sharp), ("inverted", inv),
    ]


def extract_nutrients_from_text(text: str) -> Dict[str, float]:
    norm = (text or "").translate(_AR_DIGITS_MAP)
    found: Dict[str, float] = {}
    for key, pat in _NUTRIENT_PATTERNS.items():
        m = re.search(pat, norm, flags=re.IGNORECASE)
        if m:
            try:
                val = float(m.group(1).replace(",", "."))
                found[key] = val
            except ValueError:
                continue
    return found


def run_ocr_96(img_bytes: bytes) -> Dict:
    if not OCR_AVAILABLE:
        return {"success": False, "message": "مكتبتا OpenCV/Tesseract غير متاحتين"}
    variants = _preprocess_variants_for_ocr(img_bytes)
    if not variants:
        return {"success": False, "message": "تعذّر قراءة الصورة"}
    langs = ["ara+eng", "eng", "ara"]
    psms = [6, 4, 3, 11]
    best_text, best_nutrients, best_meta = "", {}, ""
    attempts = 0
    for v_name, mat in variants:
        for lang in langs:
            for psm in psms:
                attempts += 1
                try:
                    txt = pytesseract.image_to_string(mat, lang=lang, config=f"--psm {psm}")
                except Exception:
                    continue
                nut = extract_nutrients_from_text(txt)
                if len(nut) > len(best_nutrients) or (len(nut) == len(best_nutrients) and len(txt) > len(best_text)):
                    best_nutrients = nut
                    best_text = txt
                    best_meta = f"{v_name} | {lang} | psm={psm}"
    return {
        "success": True,
        "attempts": attempts,
        "best_config": best_meta,
        "raw_text": best_text,
        "nutrients": best_nutrients,
    }


# ── الرسوم البيانية الموحّدة للخلطات ──────────────────────────────────────
def create_formula_pie_png(formula: Dict[str, float], title: str = "توزيع التركيبة %") -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or not formula:
        return None
    fig, ax = plt.subplots(figsize=(6, 4.5))
    labels = [ar(k) for k in formula.keys()]
    vals = list(formula.values())
    ax.pie(vals, labels=labels, autopct="%1.1f%%", startangle=90)
    ax.set_title(ar(title), fontsize=12, fontweight="bold")
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    buf.seek(0)
    return buf.getvalue()


def _make_qr_bytes(data: str) -> Optional[bytes]:
    if not QRCODE_AVAILABLE:
        return None
    try:
        qr = qrcode.make(data)
        buf = io.BytesIO()
        qr.save(buf, format="PNG")
        buf.seek(0)
        return buf.getvalue()
    except Exception:
        return None


# ── مولّدات تقارير PDF الرسمية ─────────────────────────────────────────────
class PDFGenerator:
    def __init__(self, title: str = APP_NAME, subtitle: str = APP_TAGLINE):
        self.title = title
        self.subtitle = subtitle

    def _styles(self):
        fn = font_mgr.font_name
        return {
            "title": ParagraphStyle("t", fontName=fn, fontSize=18, textColor=HexColor("#1b5e20"), alignment=TA_CENTER, spaceAfter=8),
            "sub": ParagraphStyle("s", fontName=fn, fontSize=12, textColor=HexColor("#1565c0"), alignment=TA_CENTER, spaceAfter=12),
            "h2": ParagraphStyle("h2", fontName=fn, fontSize=13, textColor=HexColor("#1b5e20"), alignment=TA_RIGHT, spaceBefore=10, spaceAfter=6),
            "body": ParagraphStyle("b", fontName=fn, fontSize=10.5, alignment=TA_RIGHT, spaceAfter=4),
            "sig": ParagraphStyle("sg", fontName=fn, fontSize=11, textColor=HexColor("#c62828"), alignment=TA_CENTER, spaceBefore=14),
        }

    def build_formula_report(self, formula: Dict[str, float], actual: Dict[str, float], cost: float, animal_label: str, include_qr: bool = True) -> Optional[bytes]:
        if not REPORTLAB_AVAILABLE:
            return None
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=40, bottomMargin=40)
        st_map = self._styles()
        story = [
            Paragraph(ar(self.title), st_map["title"]),
            Paragraph(ar(self.subtitle), st_map["sub"]),
            HRFlowable(width="100%", thickness=1.5, color=HexColor("#2e7d32")),
            Spacer(1, 10),
            Paragraph(ar(f"تقرير تركيبة علف — {animal_label} | التاريخ: {datetime.now():%Y-%m-%d}"), st_map["h2"]),
            Paragraph(ar(f"التكلفة التقديرية: ${cost:,.2f} / طن"), st_map["body"]),
            Spacer(1, 8),
        ]
        rows = [[ar("النسبة %"), ar("المادة العلفية")]]
        for k, v in formula.items():
            rows.append([f"{v:.2f}%", ar(k)])
        tbl = Table(rows, colWidths=[110, 340])
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#c8e6c9")),
            ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 12))
        pie = create_formula_pie_png(formula)
        if pie:
            story.append(RLImage(io.BytesIO(pie), width=260, height=195))
        if include_qr:
            qrb = _make_qr_bytes(f"{PLATFORM_URL} | {animal_label} | {cost:.2f}")
            if qrb:
                story.append(Spacer(1, 8))
                story.append(RLImage(io.BytesIO(qrb), width=75, height=75))
        story.append(Paragraph(ar(f"{SUPERVISOR} — {SUPERVISOR_TITLE}"), st_map["sig"]))
        story.append(Paragraph(ar(DUA_SHORT), st_map["body"]))
        doc.build(story)
        buf.seek(0)
        return buf.getvalue()


def generate_feasibility_booklet(animal_key: str, count: int, project_name: str = "", requester_name: str = "") -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    feas = calculate_technical_feasibility(animal_key, count)
    if not feas:
        return None
    d = feas["dims"]
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=40, bottomMargin=40)
    st_map = PDFGenerator()._styles()
    story = [
        Paragraph(ar(f"كتيّب دراسة الجدوى الفنية — {feas['name_ar']}"), st_map["title"]),
        Paragraph(ar(f"المشروع: {project_name or '—'} | مقدم الطلب: {requester_name or '—'}"), st_map["sub"]),
        HRFlowable(width="100%", thickness=1.5, color=HexColor("#1b5e20")),
        Spacer(1, 10),
        Paragraph(ar(f"العدد: {count:,} | المساحة: {d['total_area_m2']} م² | الأبعاد: {d['length_m']}×{d['width_m']}×{d['height_m']} م"), st_map["body"]),
        Paragraph(ar(f"العلف/سنة: {feas['feed']['total_year_ton']:.2f} طن | الماء/سنة: {feas['water']['total_year_m3']:.1f} م³ | العمالة: {feas['labor']['workers']}"), st_map["body"]),
        Spacer(1, 10),
    ]
    img_3d = render_barn_3d(animal_key, count)
    if img_3d:
        story.append(RLImage(io.BytesIO(img_3d), width=380, height=240))
    story.append(Paragraph(ar(f"{SUPERVISOR} — {SUPERVISOR_TITLE}"), st_map["sig"]))
    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


def generate_invoice_pdf(invoice: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE or not invoice:
        return None
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=40, bottomMargin=40)
    st_map = PDFGenerator()._styles()
    story = [
        Paragraph(ar(f"فاتورة رقم: {invoice['number']}"), st_map["title"]),
        Paragraph(ar(f"العميل: {invoice['client']} | التاريخ: {invoice['date']}"), st_map["sub"]),
        HRFlowable(width="100%", thickness=1.2, color=HexColor("#1565c0")),
        Spacer(1, 10),
    ]
    rows = [[ar("الإجمالي ($)"), ar("سعر الطن ($)"), ar("الكمية (طن)"), ar("البند")]]
    for item in invoice.get("items", []):
        qty = float(item.get("الكمية (طن)", 0))
        prc = float(item.get("سعر الطن", 0))
        rows.append([f"${qty * prc:,.2f}", f"${prc:,.2f}", f"{qty:.2f}", ar(item.get("البند", ""))])
    tbl = Table(rows, colWidths=[100, 100, 90, 190])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1565c0")),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#bbdefb")),
        ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 12))
    story.append(Paragraph(ar(f"المجموع: ${invoice['subtotal']:,.2f} | الضريبة: ${invoice['tax_amt']:,.2f} | الإجمالي النهائي: ${invoice['total']:,.2f}"), st_map["h2"]))
    story.append(Paragraph(ar(f"{SUPERVISOR} — {SUPERVISOR_TITLE}"), st_map["sig"]))
    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


def generate_letterhead_pdf(title_line: str, sub_line: str, include_stamp: bool = True, include_qr: bool = True) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=50, bottomMargin=50)
    st_map = PDFGenerator(title_line, sub_line)._styles()
    story = [
        Paragraph(ar(title_line), st_map["title"]),
        Paragraph(ar(sub_line), st_map["sub"]),
        HRFlowable(width="100%", thickness=2, color=HexColor("#d4af37")),
        Spacer(1, 200),
        Paragraph(ar(f"التاريخ: {datetime.now():%Y-%m-%d}"), st_map["body"]),
    ]
    if include_qr:
        qrb = _make_qr_bytes(f"{PLATFORM_URL} | {title_line}")
        if qrb:
            story.append(RLImage(io.BytesIO(qrb), width=80, height=80))
    if include_stamp:
        story.append(Paragraph(ar(f"✓ معتمد ومختوم — {SUPERVISOR}"), st_map["sig"]))
    story.append(Paragraph(ar(DUA_SHORT), st_map["body"]))
    doc.build(story)
    buf.seek(0)
    return buf.getvalue()
# ═══════════════════════════════════════════════════════════════════════════
# Tawor Nology 11.7 — الجزء 3 من 4: التخزين المشترك، الدخول، وتبويبات النمذجة
# ═══════════════════════════════════════════════════════════════════════════


class SharedStorage:
    """تخزين مشترك آمن للخيوط باستخدام RLock لتفادي Deadlock."""
    _lock = threading.RLock()
    _file = "tawor_shared_state.json"

    @classmethod
    def _load_all(cls) -> Dict:
        with cls._lock:
            if not os.path.exists(cls._file):
                return {}
            try:
                with open(cls._file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return data if isinstance(data, dict) else {}
            except Exception:
                return {}

    @classmethod
    def _save_all(cls, data: Dict) -> None:
        with cls._lock:
            tmp_path = f"{cls._file}.tmp"
            with open(tmp_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_path, cls._file)

    @classmethod
    def get(cls, key: str, default=None):
        with cls._lock:
            return cls._load_all().get(key, default)

    @classmethod
    def set(cls, key: str, value) -> None:
        with cls._lock:
            data = cls._load_all()
            data[key] = value
            cls._save_all(data)

    @classmethod
    def get_comments(cls) -> List[Dict]:
        raw = cls.get("shared_comments_v2", [])
        if isinstance(raw, list):
            return [item for item in raw if isinstance(item, dict) and "text" in item]
        return []

    @classmethod
    def set_comments(cls, comments: List[Dict]) -> None:
        cls.set("shared_comments_v2", comments)


def _safe_username() -> str:
    role = st.session_state.get("user_role", "guest")
    raw = st.session_state.get("display_name") or (SUPERVISOR if role == "owner" else "زائر")
    cleaned = _sanitize_message(raw, 40)
    return html.escape(cleaned or "زائر")


def _load_chat_rooms() -> Dict[str, List[Dict]]:
    default_rooms = {"العامة": [], "تغذية الدواجن": [], "المجترات": []}
    if not os.path.exists(CHAT_ROOMS_FILE):
        return default_rooms
    try:
        with open(CHAT_ROOMS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and data:
            return data
    except Exception:
        pass
    return default_rooms


def _save_chat_rooms(rooms: Dict[str, List[Dict]]) -> None:
    tmp = f"{CHAT_ROOMS_FILE}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rooms, f, ensure_ascii=False, indent=2)
    os.replace(tmp, CHAT_ROOMS_FILE)


def create_chat_room(name: str) -> bool:
    clean = _sanitize_message(name, 40)
    if not clean:
        return False
    rooms = _load_chat_rooms()
    if clean in rooms:
        return False
    rooms[clean] = []
    _save_chat_rooms(rooms)
    audit_log("CHAT_ROOM_CREATE", clean)
    return True


def add_chat_message(room: str, user: str, msg: str) -> bool:
    clean_msg = _sanitize_message(msg, 600)
    if not clean_msg:
        return False
    rooms = _load_chat_rooms()
    rooms.setdefault(room, []).append({
        "user": _sanitize_message(user, 50) or "زائر",
        "msg": clean_msg,
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
    })
    rooms[room] = rooms[room][-200:]
    _save_chat_rooms(rooms)
    return True


def _load_studio() -> Dict[str, List[Dict]]:
    default_studio = {"videos": [], "slides": [], "notes": []}
    if not os.path.exists(STUDIO_FILE):
        return default_studio
    try:
        with open(STUDIO_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            for k in default_studio:
                data.setdefault(k, [])
            return data
    except Exception:
        pass
    return default_studio


def _save_studio(data: Dict[str, List[Dict]]) -> None:
    tmp = f"{STUDIO_FILE}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STUDIO_FILE)


def is_owner() -> bool:
    return _session_valid() and st.session_state.get("user_role") == "owner"


def init_session_state() -> None:
    generate_csrf_token()
    defaults = {
        "user_role": None,
        "display_name": "",
        "login_attempts": 0,
        "last_activity": _time.time(),
        "active_formula": {},
        "formulation_history": [],
        "last_ocr_result": None,
        "broiler_farms": {},
        "invoices": [],
        "inventory": {
            name: {"quantity": 25.0, "min_threshold": 5.0, "unit": "طن"}
            for name in _get_ingredient_lookup().keys()
        },
        "comments_list": SharedStorage.get_comments(),
        "last_invoice_pdf": None,
        "last_letterhead_pdf": None,
        "last_feasibility_pdf": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

    # قفل تلقائي بعد 60 دقيقة من الخمول
    if st.session_state.get("user_role") is not None:
        idle = _time.time() - float(st.session_state.get("last_activity", _time.time()))
        if idle > 3600:
            st.session_state["user_role"] = None
            audit_log("AUTO_LOCK", "Idle timeout exceeded 60m")
        else:
            st.session_state["last_activity"] = _time.time()


def apply_theme_css() -> None:
    st.markdown("""
    <style>
      .section-title {
        background: linear-gradient(135deg, #1b5e20, #2e7d32);
        color: #ffffff;
        padding: 12px 18px;
        border-radius: 12px;
        font-size: 1.25rem;
        font-weight: 700;
        margin-bottom: 14px;
        direction: rtl;
      }
      .formula-item {
        background: #f1f8e9;
        border-right: 4px solid #2e7d32;
        padding: 10px 14px;
        border-radius: 8px;
        margin-bottom: 8px;
        direction: rtl;
      }
      .mini-signature {
        text-align: center;
        color: #455a64;
        font-size: 0.9rem;
        margin-top: 24px;
      }
      .dua-fixed-banner {
        text-align: center;
        color: #1b5e20;
        font-weight: 700;
        padding: 8px 12px;
        background: #e8f5e9;
        border-radius: 8px;
        margin-top: 8px;
      }
    </style>
    """, unsafe_allow_html=True)


def render_login_gate() -> None:
    st.markdown('<div class="section-title">🔐 بوابة الدخول — تاور نولجي 11.7</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("👥 دخول الزائر")
        guest_name = st.text_input("الاسم الظاهر (اختياري):", key="guest_name_inp")
        if st.button("دخول كزائر", use_container_width=True):
            st.session_state["user_role"] = "guest"
            st.session_state["display_name"] = _sanitize_message(guest_name, 40) or "زائر"
            st.session_state["last_activity"] = _time.time()
            audit_log("LOGIN_GUEST", st.session_state["display_name"])
            st.rerun()
    with col2:
        st.subheader("👑 دخول المالك")
        if st.session_state.get("login_attempts", 0) >= 3:
            st.error("⛔ تم تجاوز الحد الأقصى لمحاولات الدخول (3 محاولات).")
        else:
            owner_code = st.text_input("رمز الدخول الآمن:", type="password", key="owner_code_inp")
            if st.button("دخول كمالك", type="primary", use_container_width=True):
                if check_owner_code(owner_code):
                    st.session_state["user_role"] = "owner"
                    st.session_state["display_name"] = SUPERVISOR
                    st.session_state["login_attempts"] = 0
                    st.session_state["last_activity"] = _time.time()
                    audit_log("LOGIN_OWNER_SUCCESS", SUPERVISOR)
                    st.rerun()
                else:
                    st.session_state["login_attempts"] = st.session_state.get("login_attempts", 0) + 1
                    audit_log("LOGIN_OWNER_FAIL", f"attempt={st.session_state['login_attempts']}")
                    st.error("❌ رمز الدخول غير صحيح.")


def main() -> None:
    st.set_page_config(page_title=f"{APP_NAME} v{APP_VERSION}", page_icon="🌾", layout="wide")
    init_session_state()
    apply_theme_css()

    if not _session_valid():
        render_login_gate()
        return

    base_tabs = [
        "🧬 التركيب الذكي",
        "🎯 NLP (SLSQP)",
        "🌰 الزيوت",
        "🍼 بدائل الحليب",
        "📷 OCR",
        "🏗️ الحظائر 3D",
        "📊 الجدوى",
        "🐔 المزارع",
        "💬 الدردشة",
        "🎬 الاستديو",
        "📚 المراجع",
        "💡 المساعدة",
        "📖 الدليل",
    ]
    owner_tabs = ["🏭 المستودعات", "🧾 الفواتير", "🖨️ الديباجة", "📈 التحليلات", "💬 التعليقات"]
    tab_names = base_tabs + (owner_tabs if is_owner() else [])
    tabs = st.tabs(tab_names)
    tab_map = dict(zip(tab_names, tabs))

    lookup = _get_ingredient_lookup()
    all_names = list(lookup.keys())
    default_prices = {k: float(v.get("price", 300.0)) for k, v in lookup.items()}

    # ── تبويب التركيب الذكي (LP) ─────────────────────────────────────────
    with tab_map["🧬 التركيب الذكي"]:
        try:
            st.markdown('<div class="section-title">🧬 التركيب الذكي (LP)</div>', unsafe_allow_html=True)
            animal_choice = st.selectbox("القطاع:", ["دواجن", "أبقار", "أغنام", "ماعز", "إبل", "خيول", "سمان", "أسماك", "أرانب"], key="lp_animal")
            req = get_poultry_requirements("لاحم", 2) if animal_choice == "دواجن" else get_cattle_requirements("عالي")
            std = requirement_to_standard(req)
            defaults = get_default_selections(animal_choice, "تسمين", req)
            selected = st.multiselect("المكونات:", all_names, default=[x for x in defaults if x in lookup], key="lp_ing")
            min_q = st.slider("حد الجودة %", 50.0, 95.0, 70.0, 5.0, key="lp_q")
            if st.button("🚀 تركيب أمثل", type="primary", use_container_width=True, key="lp_run"):
                res = auto_formulate_smart(selected, default_prices, std, min_quality=min_q, animal_type=animal_choice)
                if res.get("success"):
                    st.session_state["active_formula"] = res["formula"]
                    st.session_state["formulation_history"].append({
                        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        "animal": animal_choice,
                        "cost": res["cost"],
                        "quality": res["quality_score"],
                    })
                    st.success(f"✅ التكلفة: ${res['cost']}/طن | الجودة: {res['quality_score']}%")
                    st.dataframe(pd.DataFrame([{"المادة": k, "النسبة %": v} for k, v in res["formula"].items()]), use_container_width=True, hide_index=True)
                    pdf_b = PDFGenerator().build_formula_report(res["formula"], res["actual_nutrients"], res["cost"], animal_choice)
                    if pdf_b:
                        st.download_button("📄 تحميل PDF", pdf_b, file_name=f"formula_{datetime.now():%Y%m%d}.pdf", mime="application/pdf", use_container_width=True)
                else:
                    st.warning(res.get("message", "تعذّر التركيب"))
        except Exception as e:
            st.error(f"⚠️ {e}")

    # ── تبويب NLP ──────────────────────────────────────────────────────────
    with tab_map["🎯 NLP (SLSQP)"]:
        try:
            st.markdown('<div class="section-title">🎯 التحسين غير الخطي (NLP)</div>', unsafe_allow_html=True)
            if not check_rate_limit("nlp", max_calls=15, window=60):
                st.warning("⏳ تم بلوغ حد طلبات NLP (15/دقيقة).")
            else:
                nlp_ings = st.multiselect("المكونات:", all_names, default=all_names[:6], key="nlp_ing")
                c1, c2, c3 = st.columns(3)
                t_me = c1.number_input("الطاقة المستهدفة ME", 1800.0, 4000.0, 3050.0, key="nlp_me")
                t_cp = c2.number_input("البروتين المستهدف CP %", 10.0, 40.0, 21.0, key="nlp_cp")
                p_prod = c3.number_input("سعر المنتج ($)", 0.2, 20.0, 2.6, key="nlp_pp")
                if st.button("🎯 تعظيم الربح", type="primary", use_container_width=True, key="nlp_run"):
                    r = nlp_optimize_feed(nlp_ings, lookup, default_prices, t_me, t_cp, p_prod)
                    if r.get("success"):
                        st.session_state["active_formula"] = r["formula"]
                        st.metric("الربح المتوقع", f"${r['max_profit']:.4f}")
                        fig = create_nlp_profit_curve(r, nlp_ings, lookup, default_prices)
                        if fig is not None:
                            st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.error(r.get("message", "فشل التحسين"))
        except Exception as e:
            st.error(f"⚠️ {e}")

    # ── تبويب الزيوت ────────────────────────────────────────────────────────
    with tab_map["🌰 الزيوت"]:
        try:
            st.markdown('<div class="section-title">🌰 مكتبة الزيوت</div>', unsafe_allow_html=True)
            oils = get_oil_ingredients()
            std_key = st.selectbox("المعيار:", list(MAX_OIL_PERCENTAGE.keys()), key="oil_std")
            info = get_oil_standard(std_key)
            st.info(f"الحد الأقصى: {info['max']}% | المثالي: {info['optimal']}% | المرجع: {info['source']}")
            st.dataframe(pd.DataFrame([{"الزيت": k, "ME": v["ME"], "السعر ($/طن)": v["price"], "الوصف": v.get("desc", "")} for k, v in oils.items()]), use_container_width=True, hide_index=True)
        except Exception as e:
            st.error(f"⚠️ {e}")

    # ── تبويب بدائل الحليب ─────────────────────────────────────────────────
    with tab_map["🍼 بدائل الحليب"]:
        try:
            st.markdown('<div class="section-title">🍼 بدائل الحليب</div>', unsafe_allow_html=True)
            mr_animal = st.selectbox("النوع:", list(MILK_REPLACER_STANDARDS.keys()), key="mr_a")
            mr_vol = st.number_input("الكمية (كجم):", 10.0, 5000.0, 100.0, key="mr_v")
            mr_sel = st.multiselect("المكونات (3-4):", list(MILK_REPLACER_INGREDIENTS.keys()), default=list(MILK_REPLACER_INGREDIENTS.keys()), key="mr_s")
            if st.button("🍼 تركيب بديل الحليب", type="primary", use_container_width=True, key="mr_run"):
                mr = formulate_milk_replacer(mr_animal, mr_vol, mr_sel)
                if mr.get("success"):
                    st.success(f"✅ الجودة: {mr['quality_score']}% | Ca:P = {mr['ca_p_ratio']} | التكلفة: ${mr['cost_per_kg']}/كجم")
                    st.dataframe(pd.DataFrame([{"المكون": k, "النسبة %": v} for k, v in mr["formula"].items()]), use_container_width=True, hide_index=True)
                else:
                    st.warning(mr.get("message"))
        except Exception as e:
            st.error(f"⚠️ {e}")

    # ── تبويب OCR ──────────────────────────────────────────────────────────
    with tab_map["📷 OCR"]:
        try:
            st.markdown('<div class="section-title">📷 تحليل الملصقات (OCR — 96 محاولة)</div>', unsafe_allow_html=True)
            up_img = st.file_uploader("ارفع صورة الملصق:", type=["png", "jpg", "jpeg"], key="ocr_up")
            if up_img is not None and st.button("🔍 تحليل", type="primary", use_container_width=True, key="ocr_run"):
                res = run_ocr_96(up_img.getvalue())
                st.session_state["last_ocr_result"] = res
                if res.get("success"):
                    st.success(f"✅ تم الفحص ({res['attempts']} محاولة) — الأفضل: {res['best_config']}")
                    st.json(res.get("nutrients", {}))
                    with st.expander("النص المستخرج"):
                        st.text(res.get("raw_text", ""))
                else:
                    st.error(res.get("message"))
        except Exception as e:
            st.error(f"⚠️ {e}")

    # ── تبويب الحظائر 3D ───────────────────────────────────────────────────
    with tab_map["🏗️ الحظائر 3D"]:
        try:
            st.markdown('<div class="section-title">🏗️ تصميم الحظائر 3D</div>', unsafe_allow_html=True)
            bk = st.selectbox("النوع:", list(BARN_DESIGN_STANDARDS.keys()), format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"], key="b3d_k")
            bc = st.number_input("العدد:", 50, 100000, 2000, 50, key="b3d_c")
            img3 = render_barn_3d(bk, bc)
            if img3:
                st.image(img3, use_container_width=True)
            else:
                st.info("يتطلب تفعيل matplotlib لعرض المجسم ثلاثي الأبعاد.")
        except Exception as e:
            st.error(f"⚠️ {e}")

# ═══════════════════════════════════════════════════════════════════════════
# Tawor Nology 11.7 — الجزء 4 من 4: الجدوى، المزارع، الإدارة، والتواصل
# ═══════════════════════════════════════════════════════════════════════════

BROILER_STANDARDS = {
    7: (0.18, 1.05, 0.15, 0.5),
    14: (0.47, 1.20, 0.55, 1.0),
    21: (0.94, 1.35, 1.20, 1.7),
    28: (1.50, 1.50, 2.10, 2.5),
    35: (2.10, 1.62, 3.30, 3.3),
    42: (2.70, 1.72, 4.70, 4.2),
}


# ═══════════════════════════════════════════════════════════════════════════
# الجدوى + Monte Carlo
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["📊 الجدوى"]:
    try:
        st.markdown('<div class="section-title">📊 دراسة الجدوى</div>', unsafe_allow_html=True)

        mode = st.radio(
            "🎯 النوع:",
            ["🔬 فنية", "💰 اقتصادية", "📈 شاملة (+ Monte Carlo)"],
            horizontal=True, key="feas_mode",
        )

        f1, f2 = st.columns(2)
        with f1:
            feas_k = st.selectbox(
                "نوع الحيوان:",
                list(BARN_DESIGN_STANDARDS.keys()),
                format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"],
                key="feas_animal",
            )
            feas_c = st.number_input("العدد:", 1, 100000, 1000, 50, key="feas_count")
            proj_name = st.text_input("اسم المشروع:", key="feas_proj")
        with f2:
            feas_r = st.text_input("مقدم الطلب:", key="feas_req")
            if "اقتصادية" in mode or "شاملة" in mode:
                fp = st.number_input("💵 سعر العلف ($/طن):", 50.0, 5000.0, 350.0, 10.0, key="feas_fp")
                pp = st.number_input("💵 سعر المنتج ($/وحدة):", 0.1, 10000.0, 2.5, 0.1, key="feas_pp")
                lc = st.number_input("👷 تكلفة العامل ($/شهر):", 0.0, 10000.0, 200.0, 10.0, key="feas_lc")
                oc = st.number_input("📊 أخرى ($/شهر):", 0.0, 100000.0, 300.0, 50.0, key="feas_oc")

        feas = calculate_technical_feasibility(feas_k, feas_c)
        if feas:
            d = feas["dims"]

            st.markdown("### 🔬 الجدوى الفنية")
            fc1, fc2, fc3, fc4 = st.columns(4)
            fc1.metric("📏 المساحة", f"{d['total_area_m2']} م²")
            fc2.metric("📐 الأبعاد", f"{d['length_m']}×{d['width_m']} م")
            fc3.metric("📦 الحجم", f"{d['volume_m3']} م³")
            fc4.metric("👷 عمال", feas["labor"]["workers"])

            f1_, f2_, f3_, f4_ = st.columns(4)
            f1_.metric("علف/يوم", f"{feas['feed']['total_day_kg']:.1f} كجم")
            f2_.metric("علف/سنة", f"{feas['feed']['total_year_ton']:.2f} طن")
            f3_.metric("ماء/يوم", f"{feas['water']['total_day_L']:.0f} لتر")
            f4_.metric("ماء/سنة", f"{feas['water']['total_year_m3']:.1f} م³")

            annual_rev = 0.0
            total_cost = 0.0

            if "اقتصادية" in mode or "شاملة" in mode:
                st.markdown("### 💰 الجدوى الاقتصادية")
                feed_yr_ton = feas["feed"]["total_year_ton"]
                feed_cost = feed_yr_ton * fp
                labor_yr = feas["labor"]["workers"] * lc * 12
                other_yr = oc * 12
                total_cost = feed_cost + labor_yr + other_yr

                prod = feas["production"]
                ann_units = prod.get("annual", 0.0)
                annual_rev = ann_units * pp
                profit = annual_rev - total_cost
                roi = (profit / total_cost * 100) if total_cost > 0 else 0.0
                be = (total_cost / pp) if pp > 0 else 0.0
                margin = (profit / annual_rev * 100) if annual_rev > 0 else 0.0

                e1, e2, e3, e4 = st.columns(4)
                e1.metric("💵 تكلفة سنوية", f"${total_cost:,.0f}")
                e2.metric("💰 إيراد سنوي", f"${annual_rev:,.0f}")
                e3.metric("📈 ربح سنوي", f"${profit:,.0f}", delta=f"{roi:+.1f}% ROI")
                e4.metric("🎯 التعادل", f"{be:,.0f} وحدة")

                st.markdown("#### 📋 تفصيل التكاليف")
                cb = pd.DataFrame([
                    {"البند": "العلف", "التكلفة ($)": f"{feed_cost:,.0f}", "النسبة": f"{feed_cost/total_cost*100:.1f}%" if total_cost > 0 else "—"},
                    {"البند": "العمالة", "التكلفة ($)": f"{labor_yr:,.0f}", "النسبة": f"{labor_yr/total_cost*100:.1f}%" if total_cost > 0 else "—"},
                    {"البند": "أخرى", "التكلفة ($)": f"{other_yr:,.0f}", "النسبة": f"{other_yr/total_cost*100:.1f}%" if total_cost > 0 else "—"},
                    {"البند": "الإجمالي", "التكلفة ($)": f"{total_cost:,.0f}", "النسبة": "100%"},
                ])
                st.dataframe(cb, use_container_width=True, hide_index=True)

                if profit > 0:
                    st.success(f"✅ مجدٍ — ربح ${profit:,.0f}/سنة (هامش {margin:.1f}% | ROI {roi:.1f}%)")
                else:
                    st.error(f"❌ غير مجدٍ — يحتاج ${abs(profit):,.0f} تغطية")

            if "شاملة" in mode and annual_rev > 0:
                st.markdown("### 🎲 محاكاة Monte Carlo (1000 سيناريو)")
                st.caption("نموذج احتمالي — تقلبات الأسعار والإنتاج")

                mc_seed = st.checkbox("🎲 نتائج ثابتة (Reproducible)", False, key="mc_seed_fix", help="لأغراض الاختبار فقط")
                rng = np.random.default_rng(42 if mc_seed else None)

                n_sims = 1000
                rf = rng.normal(1.0, 0.15, n_sims)
                cf = rng.normal(1.0, 0.10, n_sims)
                pf = rng.normal(1.0, 0.12, n_sims)
                sr = annual_rev * rf * pf
                sc = total_cost * cf
                profits = sr - sc

                p5 = float(np.percentile(profits, 5))
                p50 = float(np.percentile(profits, 50))
                p95 = float(np.percentile(profits, 95))
                prob = float((profits > 0).mean() * 100)

                mc1, mc2, mc3, mc4 = st.columns(4)
                mc1.metric("احتمال الربح", f"{prob:.1f}%")
                mc2.metric("P5 (سيئ)", f"${p5:,.0f}")
                mc3.metric("متوسط", f"${p50:,.0f}")
                mc4.metric("P95 (ممتاز)", f"${p95:,.0f}")

                if MATPLOTLIB_AVAILABLE:
                    fig, ax = plt.subplots(figsize=(10, 4))
                    ax.hist(profits, bins=50, color="#43a047", edgecolor="#1b5e20", alpha=0.7)
                    ax.axvline(0, color="#c62828", linestyle="--", linewidth=2, label="التعادل")
                    ax.axvline(p50, color="#1976d2", linestyle="-", linewidth=2, label=f"الوسيط ${p50:,.0f}")
                    ax.set_xlabel("الربح ($)", fontsize=11, fontweight="bold")
                    ax.set_ylabel("التكرار", fontsize=11, fontweight="bold")
                    ax.set_title("توزيع الأرباح — 1000 سيناريو", fontsize=13, fontweight="bold", color="#1b5e20")
                    ax.legend(loc="upper right")
                    ax.grid(axis="y", alpha=0.3)
                    ax.set_facecolor("#fafafa")
                    buf = io.BytesIO()
                    plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
                    plt.close(fig)
                    buf.seek(0)
                    st.image(buf.getvalue(), use_container_width=True)

                if prob >= 75:
                    st.success(f"✅ احتمال الربح {prob:.0f}% — آمن")
                elif prob >= 50:
                    st.warning(f"⚠️ احتمال الربح {prob:.0f}% — متوسط")
                else:
                    st.error(f"❌ احتمال الربح {prob:.0f}% — عالي المخاطر")

                csv_df = pd.DataFrame({
                    "السيناريو": np.arange(1, n_sims + 1),
                    "الإيراد ($)": sr,
                    "التكلفة ($)": sc,
                    "الربح ($)": profits,
                })
                csv = csv_df.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    "📊 تحميل CSV (1000 سيناريو)", csv,
                    file_name=f"MonteCarlo_{feas_k}_{datetime.now():%Y%m%d}.csv",
                    mime="text/csv", use_container_width=True,
                )

            if st.button("📄 إعداد كتيّب الجدوى (PDF)", type="primary", use_container_width=True, key="gen_feas_pdf"):
                booklet = generate_feasibility_booklet(feas_k, feas_c, project_name=proj_name, requester_name=feas_r)
                if booklet:
                    st.session_state["last_feasibility_pdf"] = booklet
            if st.session_state.get("last_feasibility_pdf"):
                st.download_button(
                    "📥 تحميل كتيّب الجدوى (PDF)",
                    st.session_state["last_feasibility_pdf"],
                    file_name=f"Feasibility_{feas_k}_{datetime.now():%Y%m%d}.pdf",
                    mime="application/pdf", use_container_width=True,
                )
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# المزارع
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["🐔 المزارع"]:
    try:
        st.markdown('<div class="section-title">🐔 إدارة مزارع التسمين</div>', unsafe_allow_html=True)

        farms = st.session_state["broiler_farms"]
        sub_f1, sub_f2 = st.tabs(["➕ مزرعة جديدة", "📊 لوحة المتابعة"])

        with sub_f1:
            with st.form("new_farm_form", clear_on_submit=True):
                c1, c2 = st.columns(2)
                with c1:
                    nf_name = st.text_input("اسم المزرعة *", key="nf_n")
                    nf_strain = st.selectbox("السلالة", ["Ross 308", "Cobb 500", "Hubbard", "Avian"], key="nf_s")
                    nf_birds = st.number_input("عدد الطيور", 100, 100000, 1000, 50, key="nf_b")
                with c2:
                    nf_date = st.date_input("تاريخ الإدخال", key="nf_d")
                    nf_house = st.text_input("رقم العنبر", key="nf_h")
                    nf_notes = st.text_area("ملاحظات", key="nf_nt")
                submitted = st.form_submit_button("💾 حفظ", type="primary", use_container_width=True)
                if submitted and nf_name:
                    clean_name = _sanitize_message(nf_name, 80)
                    if clean_name in farms:
                        st.warning("⚠️ الاسم مستخدم")
                    else:
                        farms[clean_name] = {
                            "strain": nf_strain,
                            "start_birds": nf_birds,
                            "start_date": str(nf_date),
                            "house": _sanitize_message(nf_house, 30),
                            "notes": _sanitize_message(nf_notes, 300),
                            "records": [],
                        }
                        st.success(f"✅ {clean_name} محفوظة")
                        st.rerun()

        with sub_f2:
            if not farms:
                st.info("💡 لا مزارع — أضف واحدة أولاً")
            else:
                sel = st.selectbox("اختر مزرعة:", list(farms.keys()), key="farm_sel")
                if st.button("🗑️ حذف المزرعة", key="del_farm"):
                    del farms[sel]
                    st.rerun()
                farm = farms[sel]

                with st.form(f"rec_{sel}"):
                    st.markdown(f"### 📝 قراءة يومية — {html.escape(farm['strain'])}")
                    rc = st.columns(5)
                    with rc[0]:
                        age = st.number_input("العمر (يوم)", 1, 60, 1, key="r_age")
                    with rc[1]:
                        alive = st.number_input("الطيور الحية", 1, farm["start_birds"], value=farm["start_birds"], key="r_alive")
                    with rc[2]:
                        wt = st.number_input("متوسط الوزن (كجم)", 0.01, 5.0, 0.045, 0.005, key="r_wt")
                    with rc[3]:
                        feed = st.number_input("علف تراكمي/طير (كجم)", 0.0, 20.0, 0.0, 0.05, key="r_feed")
                    with rc[4]:
                        temp = st.number_input("الحرارة °C", 15.0, 45.0, 30.0, 0.5, key="r_t")
                    if st.form_submit_button("➕ تسجيل", type="primary", use_container_width=True):
                        farm["records"].append({
                            "date": str(datetime.now().date()),
                            "age": age, "alive": alive, "wt": wt, "feed": feed, "temp": temp,
                        })
                        st.success("✅ تم التسجيل")
                        st.rerun()

                if farm["records"]:
                    recs = farm["records"]
                    latest = recs[-1]
                    deaths = farm["start_birds"] - latest["alive"]
                    liv = (latest["alive"] / farm["start_birds"] * 100)
                    fcr = (latest["feed"] / (latest["wt"] - 0.045)) if latest["wt"] > 0.045 else 0.0
                    adg = ((latest["wt"] - 0.045) * 1000 / latest["age"]) if latest["age"] > 0 else 0.0
                    epef = ((liv * latest["wt"]) / (latest["age"] * fcr) * 100) if fcr > 0 and latest["age"] > 0 else 0.0
                    std_wt, std_fcr, _, _ = BROILER_STANDARDS.get(latest["age"], (0.0, 0.0, 0.0, 0.0))

                    st.markdown("### 📊 الأداء الحالي")
                    m = st.columns(5)
                    m[0].metric("🐦 حيوية", f"{liv:.1f}%", delta=f"-{deaths}")
                    m[1].metric("📈 ADG", f"{adg:.1f} g/d")
                    m[2].metric("⚖️ الوزن", f"{latest['wt']:.3f} كجم", delta=(f"{(latest['wt'] - std_wt):+.3f} كجم" if std_wt > 0 else None))
                    m[3].metric("🍽️ FCR", f"{fcr:.2f}", delta=(f"{(fcr - std_fcr):+.2f}" if std_fcr > 0 else None))
                    m[4].metric("🏆 EPEF", f"{epef:.0f}")

                    if MATPLOTLIB_AVAILABLE and len(recs) > 1:
                        ages = [r["age"] for r in recs]
                        wts = [r["wt"] for r in recs]
                        std_ages = sorted(BROILER_STANDARDS.keys())
                        std_ws = [BROILER_STANDARDS[a][0] for a in std_ages]
                        fig, ax = plt.subplots(figsize=(9, 3.5))
                        ax.plot(ages, wts, "o-", color="#1b5e20", linewidth=2.5, label="الفعلي")
                        ax.plot(std_ages, std_ws, "s--", color="#1976d2", linewidth=2, label="Ross 308")
                        ax.set_xlabel("العمر (يوم)")
                        ax.set_ylabel("الوزن (كجم)")
                        ax.set_title("الوزن الفعلي vs معيار Ross 308", color="#1b5e20", fontweight="bold")
                        ax.legend()
                        ax.grid(alpha=0.3)
                        buf = io.BytesIO()
                        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight")
                        plt.close(fig)
                        st.image(buf.getvalue(), use_container_width=True)

                    with st.expander("📋 جميع السجلات"):
                        st.dataframe(pd.DataFrame(recs), use_container_width=True, hide_index=True)

                    csv = pd.DataFrame(recs).to_csv(index=False).encode("utf-8-sig")
                    st.download_button("📥 CSV", csv, file_name=f"farm_{sel}.csv", mime="text/csv", use_container_width=True)
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# تبويبات المالك
# ═══════════════════════════════════════════════════════════════════════════

if is_owner():
    with tab_map["🏭 المستودعات"]:
        try:
            st.markdown('<div class="section-title">🏭 المستودعات</div>', unsafe_allow_html=True)
            inv = st.session_state["inventory"]
            for k, v in list(inv.items()):
                if not isinstance(v, dict):
                    inv[k] = {"quantity": float(v), "min_threshold": 5.0, "unit": "طن"}

            q = [v["quantity"] for v in inv.values()]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("📦 المواد", len(inv))
            c2.metric("🟢 آمنة", sum(1 for x in q if x >= 5))
            c3.metric("🟡 منخفضة", sum(1 for x in q if 0 < x < 5))
            c4.metric("🔴 نافذة", sum(1 for x in q if x <= 0))

            f1, f2 = st.columns([0.6, 0.4])
            s_inv = f1.text_input("🔍 بحث:", key="inv_s")
            cat_inv = f2.selectbox("التصنيف:", ["الكل"] + list(BIG_FEEDS_LIBRARY.keys()), key="inv_c")

            pool = list(inv.keys()) if cat_inv == "الكل" else list(BIG_FEEDS_LIBRARY[cat_inv].keys())
            if s_inv:
                pool = [x for x in pool if s_inv.lower() in x.lower()]

            inv_df = pd.DataFrame([{
                "المادة": name,
                "الكمية (طن)": inv[name]["quantity"],
                "الحد الأدنى": inv[name]["min_threshold"],
                "الحالة": "🔴 نافذ" if inv[name]["quantity"] <= 0 else ("🟡 منخفض" if inv[name]["quantity"] < inv[name]["min_threshold"] else "🟢 آمن"),
            } for name in pool])

            edited = st.data_editor(
                inv_df, use_container_width=True, hide_index=True,
                column_config={
                    "المادة": st.column_config.TextColumn(disabled=True),
                    "الكمية (طن)": st.column_config.NumberColumn(min_value=0.0, step=1.0),
                    "الحد الأدنى": st.column_config.NumberColumn(min_value=0.0, step=1.0),
                    "الحالة": st.column_config.TextColumn(disabled=True),
                },
                key="inv_editor",
            )
            if st.button("💾 حفظ التغييرات", type="primary", use_container_width=True):
                for _, r in edited.iterrows():
                    name = r["المادة"]
                    if name in inv:
                        inv[name]["quantity"] = float(r["الكمية (طن)"])
                        inv[name]["min_threshold"] = float(r["الحد الأدنى"])
                st.success("✅ تم الحفظ")
                st.rerun()
        except Exception as e:
            st.error(f"⚠️ {e}")

    with tab_map["🧾 الفواتير"]:
        try:
            st.markdown('<div class="section-title">🧾 نظام الفواتير</div>', unsafe_allow_html=True)
            sub_i1, sub_i2 = st.tabs(["➕ فاتورة جديدة", "📚 الأرشيف"])

            with sub_i1:
                with st.form("invoice_form"):
                    c1, c2 = st.columns(2)
                    client = c1.text_input("اسم العميل *", key="inv_cl")
                    phone = c1.text_input("الهاتف", key="inv_ph")
                    inv_date = c2.date_input("التاريخ", key="inv_dt")
                    tax = c2.number_input("الضريبة %", 0.0, 30.0, 0.0, 0.5, key="inv_tax")

                    active = st.session_state.get("active_formula", {})
                    rows = [{"البند": k, "الكمية (طن)": 1.0, "سعر الطن": float(v * 10)} for k, v in active.items()] or [{"البند": "", "الكمية (طن)": 0.0, "سعر الطن": 0.0}]
                    items_df = st.data_editor(pd.DataFrame(rows), num_rows="dynamic", use_container_width=True, hide_index=True, key="inv_items")

                    subtotal = sum(float(r.get("الكمية (طن)", 0)) * float(r.get("سعر الطن", 0)) for _, r in items_df.iterrows())
                    tax_amt = subtotal * tax / 100.0
                    total = subtotal + tax_amt

                    if st.form_submit_button("✅ إصدار الفاتورة", type="primary", use_container_width=True):
                        if not client or subtotal <= 0:
                            st.error("⚠️ املأ العميل والبنود")
                        else:
                            inv_num = len(st.session_state["invoices"]) + 1
                            invoice = {
                                "number": f"INV-{datetime.now():%Y%m}-{inv_num:04d}",
                                "date": str(inv_date),
                                "client": _sanitize_message(client, 80),
                                "phone": _sanitize_message(phone, 30),
                                "items": items_df.to_dict("records"),
                                "subtotal": subtotal, "tax": tax, "tax_amt": tax_amt, "total": total,
                            }
                            st.session_state["invoices"].append(invoice)
                            st.success(f"✅ {invoice['number']}")
                            st.rerun()

            with sub_i2:
                invoices = st.session_state["invoices"]
                if not invoices:
                    st.info("💡 لا فواتير بعد")
                else:
                    st.dataframe(pd.DataFrame([{"رقم": i["number"], "التاريخ": i["date"], "العميل": i["client"], "الإجمالي": f"${i['total']:,.2f}"} for i in invoices]), use_container_width=True, hide_index=True)
                    sel_num = st.selectbox("اختر فاتورة للطباعة:", [i["number"] for i in invoices], key="inv_sel")
                    selected_inv = next(i for i in invoices if i["number"] == sel_num)
                    if st.button("📄 توليد PDF", type="primary", use_container_width=True, key="gen_inv_pdf"):
                        st.session_state["last_invoice_pdf"] = generate_invoice_pdf(selected_inv)
                    if st.session_state.get("last_invoice_pdf"):
                        st.download_button("⬇️ تحميل PDF", st.session_state["last_invoice_pdf"], file_name=f"{selected_inv['number']}.pdf", mime="application/pdf", use_container_width=True)
        except Exception as e:
            st.error(f"⚠️ {e}")

    with tab_map["🖨️ الديباجة"]:
        try:
            st.markdown('<div class="section-title">🖨️ الديباجة الرسمية</div>', unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            title_line = c1.text_input("العنوان الرئيسي:", value=APP_NAME, key="lh_title")
            sub_line = c1.text_input("العنوان الفرعي:", value=APP_TAGLINE, key="lh_sub")
            include_stamp = c2.checkbox("إظهار الختم", True, key="lh_stamp")
            include_qr = c2.checkbox("إظهار QR", True, key="lh_qr")

            stamp_html = f'<p style="color:#1b5e20; font-weight:bold;">✓ معتمد ومختوم — {html.escape(SUPERVISOR)}</p>' if include_stamp else ""
            qr_html = ""
            if include_qr:
                qrb = _make_qr_bytes(f"{PLATFORM_URL} | {title_line}")
                if qrb:
                    b64 = base64.b64encode(qrb).decode("ascii")
                    qr_html = f'<img src="data:image/png;base64,{b64}" width="85" style="margin-top:10px;"/>'

            st.markdown(f"""
            <div style="position:relative; border:3px solid #1b5e20; padding:40px 25px; border-radius:15px;
            background:linear-gradient(135deg, #f1f8e9, #e8f5e9); direction:rtl; text-align:center;">
                <h1 style="color:#1b5e20; margin:0; font-size:2.2rem;">{html.escape(title_line)}</h1>
                <h3 style="color:#1565C0; margin-top:8px;">{html.escape(sub_line)}</h3>
                <hr style="border-top:2px solid #d4af37; margin:18px auto; width:60%;">
                <h2 style="color:#c62828;">{html.escape(SUPERVISOR)}</h2>
                <p style="color:#0d47a1; font-size:1.1rem;">{html.escape(SUPERVISOR_TITLE)}</p>
                {stamp_html}
                {qr_html}
                <p style="margin-top:20px; color:#555;">📅 {datetime.now():%Y-%m-%d}</p>
                <p style="color:#c62828; font-weight:bold;">🤲 {html.escape(DUA_SHORT)} 🤲</p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("📄 تنزيل الديباجة PDF", type="primary", use_container_width=True, key="gen_lh_pdf"):
                st.session_state["last_letterhead_pdf"] = generate_letterhead_pdf(title_line, sub_line, include_stamp=include_stamp, include_qr=include_qr)
            if st.session_state.get("last_letterhead_pdf"):
                st.download_button("⬇️ تحميل", st.session_state["last_letterhead_pdf"], file_name=f"Letterhead_{datetime.now():%Y%m%d}.pdf", mime="application/pdf", use_container_width=True)
        except Exception as e:
            st.error(f"⚠️ {e}")

    with tab_map["📈 التحليلات"]:
        try:
            st.markdown('<div class="section-title">📈 التحليلات</div>', unsafe_allow_html=True)
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("🧬 خلطات محلولة", len(st.session_state.get("formulation_history", [])))
            m2.metric("📷 تحليلات OCR", 1 if st.session_state.get("last_ocr_result") else 0)
            m3.metric("🐔 مزارع", len(st.session_state.get("broiler_farms", {})))
            m4.metric("🧾 فواتير", len(st.session_state.get("invoices", [])))

            active = st.session_state.get("active_formula", {})
            if active and PLOTLY_AVAILABLE:
                df = pd.DataFrame({"المادة": list(active.keys()), "النسبة %": list(active.values())})
                fig = px.bar(df, x="المادة", y="النسبة %", color="النسبة %", color_continuous_scale="Greens", title="توزيع المواد في آخر تركيبة")
                fig.update_layout(height=400, paper_bgcolor="white")
                st.plotly_chart(fig, use_container_width=True)
        except Exception as e:
            st.error(f"⚠️ {e}")

    with tab_map["💬 التعليقات"]:
        try:
            st.markdown('<div class="section-title">💬 التعليقات المشتركة</div>', unsafe_allow_html=True)
            comments = st.session_state.get("comments_list", [])
            search_c = st.text_input("🔍 بحث في التعليقات:", key="cm_search")
            filtered = [c for c in comments if not search_c or search_c.lower() in c.get("text", "").lower()]

            for c in filtered:
                cid = c.get("id")
                col1, col2 = st.columns([0.92, 0.08])
                with col1:
                    st.markdown(f"""
                    <div style="background:linear-gradient(135deg,#f1f8e9,#e8f5e9); padding:12px 16px;
                    border-radius:10px; margin-bottom:8px; border-right:4px solid #2e7d32; direction:rtl;">
                    <b>{html.escape(c.get("ts", ""))}</b> — {html.escape(c.get("text", ""))}</div>
                    """, unsafe_allow_html=True)
                with col2:
                    if st.button("🗑️", key=f"del_c_{cid}"):
                        comments = [item for item in comments if item.get("id") != cid]
                        SharedStorage.set_comments(comments)
                        st.session_state["comments_list"] = comments
                        st.rerun()

            new_comment = st.text_area("اكتب:", key="cm_new", placeholder="اكتب تعليقك هنا...")
            c1, c2 = st.columns(2)
            if c1.button("➕ نشر للجميع", type="primary", use_container_width=True):
                clean = _sanitize_message(new_comment, 500)
                if clean:
                    comments.append({"id": secrets.token_hex(6), "ts": datetime.now().strftime("%Y-%m-%d %H:%M"), "text": clean})
                    SharedStorage.set_comments(comments)
                    st.session_state["comments_list"] = comments
                    st.success("✅ تم النشر")
                    st.rerun()
                else:
                    st.warning("⚠️ فارغ")
            if c2.button("🔄 تحديث من الخادم", use_container_width=True):
                comments = SharedStorage.get_comments()
                st.session_state["comments_list"] = comments
                st.rerun()
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ v11.7: تبويب الدردشة ═══
with tab_map["💬 الدردشة"]:
    try:
        st.markdown('<div class="section-title">💬 غرفة الدردشة</div>', unsafe_allow_html=True)
        rooms = _load_chat_rooms()
        c1, c2 = st.columns([0.7, 0.3])
        current_room = c1.selectbox("🏠 الغرفة:", list(rooms.keys()), key="chat_room_sel")
        with c2.popover("➕ غرفة جديدة"):
            new_room = st.text_input("الاسم:", key="chat_new_name")
            if st.button("إنشاء", key="chat_create"):
                if create_chat_room(new_room):
                    st.success("✅ تم!")
                    st.rerun()
                else:
                    st.warning("⚠️ موجودة أو فارغة")

        username = _safe_username()
        st.caption(f"👤 أنت: **{username}** | 🏠 {html.escape(current_room)}")
        msgs = rooms.get(current_room, [])[-50:]

        parts = ['<div style="background:#fafafa; padding:15px; border-radius:14px; height:400px; overflow-y:auto; border:1px solid #e0e0e0; direction:rtl;">']
        if not msgs:
            parts.append('<p style="text-align:center; color:#999;">لا رسائل — كن أول من يكتب 👋</p>')
        for m in msgs:
            is_mine = (html.escape(str(m.get("user", ""))) == username)
            bg = "#dcedc8" if is_mine else "#e3f2fd"
            nc = "#1b5e20" if is_mine else "#1565c0"
            parts.append(
                f'<div style="background:{bg}; padding:8px 14px; border-radius:10px; margin-bottom:6px; border-right:3px solid {nc};">'
                f'<b style="color:{nc};">{html.escape(str(m.get("user", "")))}</b> '
                f'<small style="color:#888;">{html.escape(str(m.get("ts", "")))}</small><br>'
                f'<span>{html.escape(str(m.get("msg", "")))}</span></div>'
            )
        parts.append("</div>")
        st.markdown("".join(parts), unsafe_allow_html=True)

        with st.form(f"chat_form_{current_room}", clear_on_submit=True):
            cc1, cc2 = st.columns([0.85, 0.15])
            msg_text = cc1.text_input("اكتب رسالة:", placeholder="اكتب هنا...", key=f"chat_input_{current_room}")
            cc2.markdown("<br>", unsafe_allow_html=True)
            send = cc2.form_submit_button("📤 إرسال", type="primary", use_container_width=True)
            if send:
                if not check_rate_limit("chat", max_calls=20, window=60):
                    st.warning("⏳ تهدئة — انتظر قليلاً")
                elif add_chat_message(current_room, username, msg_text):
                    st.rerun()
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══ v11.7: تبويب الاستديو ═══
with tab_map["🎬 الاستديو"]:
    try:
        st.markdown('<div class="section-title">🎬 الاستديو التعليمي</div>', unsafe_allow_html=True)
        studio = _load_studio()
        sub_s1, sub_s2, sub_s3, sub_s4 = st.tabs(["📹 فيديوهات", "📊 شرائح", "📝 ملاحظات", "ℹ️ الدليل"])

        with sub_s1:
            with st.form("studio_video_form"):
                v_title = st.text_input("العنوان:", key="vid_t")
                v_url = st.text_input("رابط (YouTube/Drive):", key="vid_u")
                v_desc = st.text_area("الوصف:", key="vid_d")
                if st.form_submit_button("➕ إضافة", type="primary"):
                    if v_title and _is_safe_url(v_url):
                        studio["videos"].append({
                            "title": _sanitize_message(v_title, 100),
                            "url": v_url.strip()[:500],
                            "desc": _sanitize_message(v_desc, 500),
                            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        })
                        _save_studio(studio)
                        st.success("✅ تم")
                        st.rerun()
                    else:
                        st.warning("⚠️ أدخل عنواناً ورابطاً يبدأ بـ http:// أو https://")

            for i, v in enumerate(studio["videos"]):
                safe_u = v.get("url", "") if _is_safe_url(v.get("url", "")) else ""
                with st.expander(f"🎬 {v['title']} — {v['ts']}"):
                    if safe_u:
                        st.markdown(f"🔗 [فتح الرابط]({safe_u})")
                    if v.get("desc"):
                        st.caption(v["desc"])
                    if st.button("🗑️ حذف", key=f"del_vid_{i}"):
                        studio["videos"].pop(i)
                        _save_studio(studio)
                        st.rerun()

        with sub_s2:
            with st.form("studio_slide_form"):
                s_title = st.text_input("العنوان:", key="sl_t")
                s_url = st.text_input("رابط الصورة:", key="sl_u")
                if st.form_submit_button("➕ إضافة", type="primary"):
                    if s_title and _is_safe_url(s_url):
                        studio["slides"].append({
                            "title": _sanitize_message(s_title, 100),
                            "url": s_url.strip()[:500],
                            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        })
                        _save_studio(studio)
                        st.rerun()
                    else:
                        st.warning("⚠️ أدخل عنواناً ورابط صورة صالحاً")

            for i, s in enumerate(studio["slides"]):
                st.markdown(f"**{s['title']}**")
                if _is_safe_url(s.get("url", "")):
                    try:
                        st.image(s["url"], use_container_width=True)
                    except Exception:
                        st.caption(f"🔗 {s['url']}")
                if st.button("🗑️ حذف", key=f"del_sl_{i}"):
                    studio["slides"].pop(i)
                    _save_studio(studio)
                    st.rerun()

        with sub_s3:
            with st.form("studio_note_form"):
                n_text = st.text_area("ملاحظة:", key="note_t")
                if st.form_submit_button("➕ حفظ", type="primary"):
                    if n_text.strip():
                        studio["notes"].append({
                            "text": _sanitize_message(n_text, 1000),
                            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "author": _safe_username(),
                        })
                        _save_studio(studio)
                        st.rerun()

            for i, n in enumerate(reversed(studio["notes"])):
                real_i = len(studio["notes"]) - 1 - i
                st.markdown(
                    f'<div class="formula-item"><b>{html.escape(str(n.get("author", "")))}</b> — '
                    f'<small>{html.escape(str(n.get("ts", "")))}</small><br>{html.escape(str(n.get("text", "")))}</div>',
                    unsafe_allow_html=True,
                )
                if st.button("🗑️", key=f"del_note_{real_i}"):
                    studio["notes"].pop(real_i)
                    _save_studio(studio)
                    st.rerun()

        with sub_s4:
            st.markdown(f"### 🎬 الدليل\n- روابط آمنة (`http/https`)\n- ملف: `{STUDIO_FILE}`\n\n{DUA_FULL}")
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# المراجع، المساعدة، الدليل، والتذييل
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["📚 المراجع"]:
    st.markdown('<div class="section-title">📚 المراجع العلمية</div>', unsafe_allow_html=True)
    st.markdown("- NRC (1994, 2001, 2007, 2012)\n- INRA (2018)\n- FAO (2010, 2012)\n- Ross 308 (2020)\n- Nocedal & Wright (2006) / SLSQP")

with tab_map["💡 المساعدة"]:
    st.markdown('<div class="section-title">💡 المساعدة</div>', unsafe_allow_html=True)
    st.markdown(f"📧 {OWNER_EMAIL}\n\n{DUA_FULL}")

with tab_map["📖 الدليل"]:
    st.markdown('<div class="section-title">📖 دليل المستخدم</div>', unsafe_allow_html=True)
    st.markdown(f"**{APP_NAME} v{APP_VERSION}** — {APP_TAGLINE}\n\n{DUA_FULL}")

st.markdown(f'<div class="mini-signature">🌾 {APP_NAME} v{APP_VERSION} | {SUPERVISOR} © 2026</div>', unsafe_allow_html=True)
st.markdown(f'<div class="dua-fixed-banner">🤲 {DUA_SHORT} 🤲</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()
