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
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

try:
    from scipy.optimize import linprog, minimize

    SCIPY_AVAILABLE = True
except Exception:
    SCIPY_AVAILABLE = False

try:
    import plotly.graph_objects as go

    PLOTLY_AVAILABLE = True
except Exception:
    PLOTLY_AVAILABLE = False

try:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties

    MATPLOTLIB_AVAILABLE = True
except Exception:
    MATPLOTLIB_AVAILABLE = False

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.lib.utils import ImageReader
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
    from reportlab.lib.colors import HexColor

    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False

try:
    from PIL import Image, ImageEnhance, ImageFilter

    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

try:
    import pytesseract

    OCR_AVAILABLE = True
except Exception:
    OCR_AVAILABLE = False

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    ARABIC_BIDI_AVAILABLE = True
except Exception:
    ARABIC_BIDI_AVAILABLE = False

import streamlit as st

# ═══════════════════════════════════════════════════════════════════════
# الثوابت العامة والهوية العلمية
# ═══════════════════════════════════════════════════════════════════════

APP_NAME = "تاور نولجي"
APP_VERSION = "11.11.0"
APP_TAGLINE = "منصة علمية متكاملة لتركيب الأعلاف وتصميم الحظائر ودراسات الإنتاج الحيواني"
SUPERVISOR = "عبدالقادر إسماعيل تاور"
SUPERVISOR_TITLE = "اختصاصي إنتاج حيواني وتغذية الحيوان"
WHATSAPP_NUMBER = "218910000000"
OWNER_EMAIL = "abukram128@gmail.com"
OWNER_CODE = os.environ.get("TAWOR_OWNER_CODE", "TAWOR2026")
ADMIN_CODE = OWNER_CODE

DUA_SHORT = "اللهم بارك لنا فيما رزقتنا ووفقنا لما تحب وترضى"
DUA_QURAN = "﴿ رَبَّنَا آتِنَا فِي الدُّنْيَا حَسَنَةً وَفِي الْآخِرَةِ حَسَنَةً وَقِنَا عَذَابَ النَّارِ ﴾"
DUA_VISITOR = "مرحباً بك في منصة تاور نولجي — اللهم اجعل هذا العلم نافعاً مباركاً"
DUA_FULL = (
    "اللهم ارزقنا علماً نافعاً، وعملاً متقبلاً، ورزقاً حلالاً واسعاً، "
    "واغفر لوالديّ وللمسلمين أجمعين."
)

PHOTO_OPTIONS = ("24027.jpg", "owner.jpg", "owner.png", "14686.jpg", "assets/owner.jpg")

ANIMAL_PHOTOS = {
    "أبقار": "assets/cow.jpg",
    "أغنام": "assets/sheep.jpg",
    "ماعز": "assets/goat.jpg",
    "إبل": "assets/camel.jpg",
    "خيول": "assets/horse.jpg",
    "دواجن": "assets/poultry.jpg",
    "سمان": "assets/quail.jpg",
    "أسماك": "assets/fish.jpg",
    "أرانب": "assets/rabbit.jpg",
}

GENERAL_REFERENCES = [
    "NRC (2001) — Nutrient Requirements of Dairy Cattle (7th Rev. Ed.)",
    "NRC (2007) — Nutrient Requirements of Small Ruminants: Sheep, Goats, Cervids, and New World Camelids",
    "NRC (2007) — Nutrient Requirements of Horses (6th Rev. Ed.)",
    "NRC (1994 / 2012) — Nutrient Requirements of Poultry & Swine/Monogastrics",
    "NRC (2011) — Nutrient Requirements of Fish and Shrimp",
    "FAO (2010) — Camel Nutrition and Feeding Standards",
    "MWPS-1 — Structures and Environment Handbook",
]

# ═══════════════════════════════════════════════════════════════════════
# دوال مساعدة للنصوص والأمان والاتجاه العربي (RTL)
# ═══════════════════════════════════════════════════════════════════════


def _get_global(name: str, default: Any = None) -> Any:
    val = globals().get(name, default)
    return default if val is None else val


def _safe_sanitize(text: Any, max_len: int = 300) -> str:
    if text is None:
        return ""
    s = str(text)
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", s)
    s = s.strip()
    if max_len and len(s) > max_len:
        s = s[:max_len]
    return s


def _sanitize_message(text: Any, max_len: int = 1000) -> str:
    return _safe_sanitize(text, max_len=max_len)


def _safe_username() -> str:
    u = st.session_state.get("chat_username")
    if not u:
        role_map = {"owner": "المالك", "specialist": "مختص", "guest": "زائر"}
        u = role_map.get(st.session_state.get("user_role", "guest"), "مستخدم")
    return _safe_sanitize(u, 50) or "مستخدم"


def generate_csrf_token() -> str:
    token = st.session_state.get("_csrf_token")
    if not token:
        token = secrets.token_hex(16)
        st.session_state["_csrf_token"] = token
    return token


def check_owner_code(entered_code: str) -> bool:
    if not entered_code:
        return False
    expected = str(
        _get_global("OWNER_CODE", "")
        or _get_global("ADMIN_CODE", "")
        or os.environ.get("TAWOR_OWNER_CODE", "")
        or "TAWOR2026"
    ).strip()
    return hmac.compare_digest(str(entered_code).strip().encode("utf-8"), expected.encode("utf-8"))


def check_rate_limit(bucket: str = "default", max_calls: int = 30, window: int = 60) -> bool:
    now = time.time()
    store = st.session_state.setdefault("_rate_limits", {})
    calls = [t for t in store.get(bucket, []) if (now - t) < window]
    if len(calls) >= max_calls:
        store[bucket] = calls
        return False
    calls.append(now)
    store[bucket] = calls
    return True


def _contains_arabic(s: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]", s or ""))


def _shape_rtl_token(token: str) -> str:
    if not token or not _contains_arabic(token):
        return token
    if ARABIC_BIDI_AVAILABLE:
        try:
            reshaped = arabic_reshaper.reshape(token)
            return get_display(reshaped, base_dir="R")
        except Exception:
            pass
    return token


def _safe_ar(text: Any) -> str:
    """تنسيق النصوص العربية والمختلطة للأرقام والرموز دون عكس ترتيب العناصر."""
    if text is None:
        return ""
    s = str(text)
    if not s.strip():
        return s
    if not _contains_arabic(s):
        return s
    if not ARABIC_BIDI_AVAILABLE:
        return s
    try:
        # تقسيم السطر إلى مقاطع تفصل بين الأرقام/الرموز المتصلة والنص العربي لضمان ثبات الأرقام
        parts = re.split(r"(\s+|[|•/\\()\[\]{}:;+\-=<>%$]+)", s)
        shaped_parts = []
        for p in parts:
            if not p:
                continue
            if _contains_arabic(p):
                reshaped = arabic_reshaper.reshape(p)
                shaped_parts.append(get_display(reshaped, base_dir="R"))
            else:
                shaped_parts.append(p)
        joined = "".join(shaped_parts)
        return get_display(joined, base_dir="R")
    except Exception:
        return s


# ═══════════════════════════════════════════════════════════════════════
# تخزين الغرف والاستديو (آمن على القرص والذاكرة)
# ═══════════════════════════════════════════════════════════════════════

CHAT_ROOMS_FILE = "tawor_chat_rooms.json"
STUDIO_DATA_FILE = "tawor_studio_data.json"


def _load_json_safe(filepath: str, default_obj: Any) -> Any:
    try:
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                if type(data) is type(default_obj):
                    return data
    except Exception:
        pass
    return json.loads(json.dumps(default_obj))


def _save_json_safe(filepath: str, data: Any) -> bool:
    try:
        tmp = filepath + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, filepath)
        return True
    except Exception:
        return False


def _load_chat_rooms() -> Dict[str, List[Dict]]:
    rooms = st.session_state.get("_chat_rooms_cache")
    if isinstance(rooms, dict):
        return rooms
    loaded = _load_json_safe(CHAT_ROOMS_FILE, {})
    if not isinstance(loaded, dict):
        loaded = {}
    for dr in ["🌾 النقاش العام", "🧬 نقاش علمي", "💰 نقاش اقتصادي"]:
        loaded.setdefault(dr, [])
    st.session_state["_chat_rooms_cache"] = loaded
    return loaded


def _save_chat_rooms(rooms: Dict[str, List[Dict]]) -> bool:
    if not isinstance(rooms, dict):
        return False
    st.session_state["_chat_rooms_cache"] = rooms
    return _save_json_safe(CHAT_ROOMS_FILE, rooms)


def create_chat_room(room_name: str) -> bool:
    clean = _safe_sanitize(room_name, 60)
    if not clean:
        return False
    rooms = dict(_load_chat_rooms())
    if clean not in rooms:
        rooms[clean] = []
        return _save_chat_rooms(rooms)
    return True


def add_chat_message(room_name: str, username: str, message: str) -> bool:
    clean_msg = _sanitize_message(message, 1000)
    if not clean_msg:
        return False
    rooms = dict(_load_chat_rooms())
    rooms.setdefault(room_name, [])
    rooms[room_name].append(
        {
            "user": _safe_sanitize(username, 50) or "مستخدم",
            "role": st.session_state.get("user_role", "guest"),
            "msg": clean_msg,
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
    )
    rooms[room_name] = rooms[room_name][-200:]
    return _save_chat_rooms(rooms)


def _load_studio() -> Dict:
    st_data = st.session_state.get("_studio_cache")
    if isinstance(st_data, dict):
        return st_data
    loaded = _load_json_safe(STUDIO_DATA_FILE, {"videos": [], "slides": [], "notes": []})
    if not isinstance(loaded, dict):
        loaded = {"videos": [], "slides": [], "notes": []}
    loaded.setdefault("videos", [])
    loaded.setdefault("slides", [])
    loaded.setdefault("notes", [])
    st.session_state["_studio_cache"] = loaded
    return loaded


def _save_studio(data: Dict) -> bool:
    if not isinstance(data, dict):
        return False
    st.session_state["_studio_cache"] = data
    return _save_json_safe(STUDIO_DATA_FILE, data)


# ═══════════════════════════════════════════════════════════════════════
# المكتبة العلفية الشاملة ومعايير الزيوت وبدائل الحليب
# ═══════════════════════════════════════════════════════════════════════

BIG_FEEDS_LIBRARY: Dict[str, Dict[str, Dict[str, Any]]] = {
    "🌾 الحبوب ومصادر الطاقة": {
        "ذرة صفراء": {"CP": 8.5, "DP": 6.2, "SE": 78.0, "NDF": 11.0, "ADF": 3.0, "EE": 3.8, "ASH": 1.4, "Ca": 0.03, "P": 0.28, "price": 280.0},
        "شعير مطحون": {"CP": 11.0, "DP": 8.3, "SE": 71.0, "NDF": 20.0, "ADF": 6.5, "EE": 2.0, "ASH": 2.5, "Ca": 0.06, "P": 0.34, "price": 260.0},
        "قمح محلي": {"CP": 12.5, "DP": 9.8, "SE": 76.0, "NDF": 13.5, "ADF": 3.5, "EE": 1.9, "ASH": 1.8, "Ca": 0.05, "P": 0.35, "price": 295.0},
        "ذرة الفتريتة": {"CP": 10.2, "DP": 7.4, "SE": 73.0, "NDF": 16.0, "ADF": 6.0, "EE": 3.2, "ASH": 2.0, "Ca": 0.04, "P": 0.30, "price": 240.0},
        "نخالة قمح (ردة)": {"CP": 15.5, "DP": 11.5, "SE": 56.0, "NDF": 42.0, "ADF": 12.5, "EE": 3.8, "ASH": 5.5, "Ca": 0.12, "P": 0.95, "price": 210.0},
    },
    "🌱 الأكساب ومصادر البروتين": {
        "كسب فول صويا 44%": {"CP": 44.0, "DP": 37.5, "SE": 75.0, "NDF": 14.0, "ADF": 9.5, "EE": 1.8, "ASH": 6.2, "Ca": 0.30, "P": 0.65, "price": 460.0},
        "كسب فول صويا 48%": {"CP": 48.0, "DP": 41.5, "SE": 77.0, "NDF": 10.5, "ADF": 6.5, "EE": 1.5, "ASH": 6.0, "Ca": 0.28, "P": 0.68, "price": 495.0},
        "كسبة بذرة زهرة الشمس": {"CP": 32.0, "DP": 25.0, "SE": 64.0, "NDF": 31.0, "ADF": 21.0, "EE": 2.2, "ASH": 6.8, "Ca": 0.38, "P": 0.88, "price": 340.0},
        "أمباز الفول السوداني": {"CP": 42.0, "DP": 34.0, "SE": 72.0, "NDF": 18.0, "ADF": 13.0, "EE": 4.5, "ASH": 5.5, "Ca": 0.20, "P": 0.60, "price": 370.0},
        "مسحوق أسماك 60%": {"CP": 60.0, "DP": 51.0, "SE": 76.0, "NDF": 0.0, "ADF": 0.0, "EE": 8.0, "ASH": 18.0, "Ca": 4.50, "P": 2.60, "price": 980.0},
    },
    "🌰 الزيوت والدهون": {
        "زيت فول الصويا": {"CP": 0.0, "DP": 0.0, "SE": 195.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1150.0, "desc": "زيت نباتي عالي الطاقة غني بالأحماض الدهنية غير المشبعة"},
        "زيت السمك (Fish Oil)": {"CP": 0.0, "DP": 0.0, "SE": 198.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1350.0, "desc": "مصدر ممتاز لأحماض أوميغا-3 (EPA/DHA) لتغذية الأسماك والدواجن"},
        "زيت عباد الشمس": {"CP": 0.0, "DP": 0.0, "SE": 194.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1100.0, "desc": "زيت نباتي غني بحمض اللينوليك لتحسين كثافة الطاقة"},
    },
    "🚜 الأعلاف المالئة والخشنة": {
        "دريس برسيم حجازي": {"CP": 17.5, "DP": 12.2, "SE": 52.0, "NDF": 43.0, "ADF": 31.0, "EE": 2.2, "ASH": 9.5, "Ca": 1.35, "P": 0.25, "price": 230.0},
        "تبن قمح / شعير": {"CP": 3.8, "DP": 1.2, "SE": 34.0, "NDF": 74.0, "ADF": 46.0, "EE": 1.4, "ASH": 8.0, "Ca": 0.25, "P": 0.08, "price": 120.0},
    },
    "🪨 الأملاح والمكملات والأحماض": {
        "الحجر الجيري": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 96.0, "Ca": 38.0, "P": 0.02, "price": 85.0},
        "فوسفات ثنائي الكالسيوم": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 92.0, "Ca": 23.0, "P": 18.0, "price": 620.0},
        "ملح الطعام": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 99.0, "Ca": 0.0, "P": 0.0, "price": 90.0},
        "بريمكس مجترات": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 15.0, "P": 4.0, "price": 1400.0},
        "بريمكس تسمين دواجن": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 14.0, "P": 3.0, "price": 1500.0},
        "بريمكس بياض": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 18.0, "P": 3.0, "price": 1500.0},
        "بريمكس أسماك": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 12.0, "P": 4.0, "price": 1650.0},
        "ليسين نقي": {"CP": 94.0, "DP": 90.0, "SE": 75.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1850.0},
        "ميثيونين نقي": {"CP": 58.0, "DP": 55.0, "SE": 75.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 2400.0},
    },
}

MAX_OIL_PERCENTAGE: Dict[str, Dict[str, Any]] = {
    "أبقار_حليب_عالي": {"max": 5.0, "optimal": 2.5, "source": "NRC (2001)"},
    "أبقار_تسمين_مكثف": {"max": 6.0, "optimal": 3.0, "source": "NRC (2001)"},
    "أغنام_تسمين_مكثف": {"max": 5.0, "optimal": 2.0, "source": "NRC (2007)"},
    "دواجن_بادي": {"max": 5.0, "optimal": 2.5, "source": "NRC (1994)"},
    "دواجن_نامي": {"max": 6.0, "optimal": 3.5, "source": "NRC (1994)"},
    "دواجن_ناهي": {"max": 7.0, "optimal": 4.0, "source": "NRC (1994)"},
    "دواجن_بياض": {"max": 4.0, "optimal": 2.0, "source": "NRC (1994)"},
    "أسماك_بادئ": {"max": 8.0, "optimal": 5.0, "source": "NRC (2011)"},
    "أسماك_نمو": {"max": 7.0, "optimal": 4.0, "source": "NRC (2011)"},
    "أسماك_تسمين": {"max": 6.0, "optimal": 3.5, "source": "NRC (2011)"},
    "خيول_رياضة_مكثف": {"max": 8.0, "optimal": 4.0, "source": "NRC (2007)"},
}

MILK_REPLACER_STANDARDS: Dict[str, Dict[str, Any]] = {
    "عجول أبقار (Calves)": {"CP": 22.0, "Fat": 18.0, "Lactose": 42.0, "Ca": 0.90, "P": 0.70, "source": "NRC (2001)"},
    "حملان أغنام (Lambs)": {"CP": 24.0, "Fat": 24.0, "Lactose": 38.0, "Ca": 1.00, "P": 0.75, "source": "NRC (2007)"},
    "جديان ماعز (Kids)": {"CP": 24.0, "Fat": 22.0, "Lactose": 40.0, "Ca": 1.00, "P": 0.75, "source": "NRC (2007)"},
    "مهور خيول (Foals)": {"CP": 21.0, "Fat": 14.0, "Lactose": 48.0, "Ca": 0.95, "P": 0.70, "source": "NRC (2007)"},
}

MILK_REPLACER_INGREDIENTS: Dict[str, Dict[str, Any]] = {
    "حليب فرز مجفف (Skim Milk)": {"CP": 35.0, "Fat": 1.0, "Lactose": 51.0, "Ca": 1.25, "P": 1.00, "max": 60.0, "price": 2.80},
    "شرش لبن حلو مجفف (Sweet Whey)": {"CP": 12.5, "Fat": 1.2, "Lactose": 72.0, "Ca": 0.75, "P": 0.70, "max": 45.0, "price": 1.45},
    "مركز بروتين مصل اللبن (WPC 80)": {"CP": 80.0, "Fat": 6.0, "Lactose": 6.0, "Ca": 0.45, "P": 0.40, "max": 35.0, "price": 4.90},
    "دهن حليب / زيت جوز الهند": {"CP": 0.0, "Fat": 99.0, "Lactose": 0.0, "Ca": 0.0, "P": 0.0, "max": 28.0, "price": 2.40},
    "دكستروز / لاكتوز نقي": {"CP": 0.0, "Fat": 0.0, "Lactose": 92.0, "Ca": 0.0, "P": 0.0, "max": 20.0, "price": 1.30},
    "فوسفات ثنائي الكالسيوم نقي": {"CP": 0.0, "Fat": 0.0, "Lactose": 0.0, "Ca": 23.0, "P": 18.0, "max": 3.0, "price": 1.20},
}


def _get_ingredient_lookup() -> Dict[str, Dict[str, Any]]:
    lookup: Dict[str, Dict[str, Any]] = {}
    lib = _get_global("BIG_FEEDS_LIBRARY", {}) or {}
    if isinstance(lib, dict):
        for items in lib.values():
            if isinstance(items, dict):
                for k, v in items.items():
                    if isinstance(v, dict):
                        lookup[k] = dict(v)
    return lookup


def get_oil_ingredients() -> Dict[str, Dict[str, Any]]:
    oils: Dict[str, Dict[str, Any]] = {}
    lookup = _get_ingredient_lookup()
    for name, data in lookup.items():
        if "زيت" in name or float(data.get("EE", 0.0) or 0.0) >= 80.0:
            oils[name] = data
    return oils


def get_oil_standard(std_key: str) -> Dict[str, Any]:
    oil_map = _get_global("MAX_OIL_PERCENTAGE", {}) or {}
    if std_key in oil_map:
        return oil_map[std_key]
    for k, v in oil_map.items():
        if std_key and (std_key.startswith(k) or k.startswith(std_key.split("_")[0])):
            return v
    return {"max": 5.0, "optimal": 2.5, "source": "NRC"}


def get_default_selections(animal_choice: str, production_type: str, requirement: Any = None) -> List[str]:
    lookup = _get_ingredient_lookup()
    if animal_choice in ("أبقار", "أغنام", "ماعز", "إبل", "خيول"):
        candidates = [
            "ذرة صفراء",
            "شعير مطحون",
            "كسب فول صويا 44%",
            "نخالة قمح (ردة)",
            "دريس برسيم حجازي",
            "الحجر الجيري",
            "فوسفات ثنائي الكالسيوم",
            "ملح الطعام",
            "بريمكس مجترات",
        ]
    elif animal_choice in ("دواجن", "سمان"):
        candidates = [
            "ذرة صفراء",
            "كسب فول صويا 48%",
            "كسب فول صويا 44%",
            "زيت فول الصويا",
            "الحجر الجيري",
            "فوسفات ثنائي الكالسيوم",
            "ملح الطعام",
            "بريمكس تسمين دواجن" if production_type != "بياض" else "بريمكس بياض",
            "ليسين نقي",
            "ميثيونين نقي",
        ]
    elif animal_choice == "أسماك":
        candidates = [
            "قمح محلي",
            "كسب فول صويا 44%",
            "مسحوق أسماك 60%",
            "زيت السمك (Fish Oil)",
            "فوسفات ثنائي الكالسيوم",
            "بريمكس أسماك",
        ]
    else:
        candidates = [
            "شعير مطحون",
            "كسب فول صويا 44%",
            "نخالة قمح (ردة)",
            "دريس برسيم حجازي",
            "الحجر الجيري",
            "ملح الطعام",
            "بريمكس مجترات",
        ]
    return [c for c in candidates if c in lookup][:8]


def _parse_ingredients_from_text(raw_text: str) -> Dict[str, float]:
    parsed: Dict[str, float] = {}
    if not raw_text:
        return parsed
    lookup = _get_ingredient_lookup()
    for line in str(raw_text).splitlines():
        s = line.strip()
        if not s:
            continue
        nums = re.findall(r"(\d+(?:\.\d+)?)\s*%?\s*$", s)
        if not nums:
            nums = re.findall(r"(\d+(?:\.\d+)?)", s)
        if not nums:
            continue
        pct = float(nums[-1])
        if pct <= 0 or pct > 100:
            continue
        name_part = re.sub(r"(\d+(?:\.\d+)?)\s*%?\s*$", "", s).strip()
        name_part = re.sub(r"\b(44%|48%|60%)\b", "", name_part).strip()
        matched = None
        if name_part in lookup:
            matched = name_part
        else:
            for k in lookup:
                if name_part and (name_part in k or k in name_part):
                    matched = k
                    break
        key = matched or (name_part if name_part else f"مكون_{len(parsed)+1}")
        parsed[key] = parsed.get(key, 0.0) + pct
    return parsed


# ═══════════════════════════════════════════════════════════════════════
# شريط القياس وصور الحيوانات
# ═══════════════════════════════════════════════════════════════════════


def _img_stretch(width: int = 320, height: int = 180) -> Dict[str, Any]:
    return {"width": width, "height": height}


def draw_tape_guide(animal_choice: str, weight_kg: float) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE:
        return None
    try:
        fig, ax = plt.subplots(figsize=(7.5, 2.2), dpi=130)
        fig.patch.set_facecolor("#f1f8e9")
        ax.set_facecolor("#ffffff")
        ax.set_xlim(0, 100)
        ax.set_ylim(0, 20)
        ax.axis("off")

        ax.plot([8, 92], [9, 9], color="#1b5e20", linewidth=5, solid_capstyle="round")
        for x in range(10, 91, 10):
            ax.plot([x, x], [7.2, 10.8], color="#2e7d32", linewidth=2)
            ax.text(x, 4.5, _safe_ar(str(x)), ha="center", va="center", fontsize=8, color="#333333")

        marker_x = max(10.0, min(90.0, 10.0 + (float(weight_kg or 0.0) % 80.0)))
        ax.scatter([marker_x], [9], color="#c62828", s=110, zorder=5)
        ax.annotate(
            _safe_ar(f"{animal_choice}: {float(weight_kg):.1f} كجم"),
            xy=(marker_x, 10.8),
            xytext=(50, 16.5),
            ha="center",
            fontsize=10,
            fontweight="bold",
            color="#0d3011",
            arrowprops=dict(arrowstyle="->", color="#c62828", lw=1.8),
        )
        plt.tight_layout()
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=130)
        plt.close(fig)
        buf.seek(0)
        return buf.getvalue()
    except Exception:
        return None


def weight_tape_widget(animal_choice: str, key_prefix: str, default_weight: float) -> float:
    ranges = {
        "أبقار": (50.0, 1000.0, 10.0),
        "أغنام": (10.0, 150.0, 2.0),
        "ماعز": (10.0, 130.0, 2.0),
        "إبل": (50.0, 900.0, 10.0),
        "خيول": (50.0, 900.0, 10.0),
    }
    min_w, max_w, step_w = ranges.get(animal_choice, (1.0, 1000.0, 5.0))
    safe_default = max(min_w, min(max_w, float(default_weight)))
    w_val = st.number_input(
        f"⚖️ الوزن التقديري ({animal_choice} - كجم):",
        min_value=min_w,
        max_value=max_w,
        value=safe_default,
        step=step_w,
        key=f"{key_prefix}_num",
    )
    tape_png = draw_tape_guide(animal_choice, w_val)
    if tape_png:
        st.image(tape_png, use_container_width=True)
    return float(w_val)
