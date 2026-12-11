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
# ═══════════════════════════════════════════════════════════════════════
# نماذج الاحتياجات الغذائية والمعادلات المرجعية
# ═══════════════════════════════════════════════════════════════════════


class AnimalRequirement:
    def __init__(
        self,
        DP: float,
        CP: float,
        SE: float,
        NDF: float = 28.0,
        ADF: float = 18.0,
        EE: float = 4.0,
        ASH: float = 8.0,
        Ca: float = 0.70,
        P: float = 0.40,
        name_ar: str = "",
        note: str = "",
    ):
        self.DP = float(DP)
        self.CP = float(CP)
        self.SE = float(SE)
        self.NDF = float(NDF)
        self.ADF = float(ADF)
        self.EE = float(EE)
        self.ASH = float(ASH)
        self.Ca = float(Ca)
        self.P = float(P)
        self.name_ar = str(name_ar)
        self.note = str(note)


def requirement_to_standard(req: Any) -> Dict[str, float]:
    if not req:
        return {}
    return {
        "DP": float(getattr(req, "DP", 0.0) or 0.0),
        "CP": float(getattr(req, "CP", 0.0) or 0.0),
        "SE": float(getattr(req, "SE", 0.0) or 0.0),
        "NDF": float(getattr(req, "NDF", 0.0) or 0.0),
        "ADF": float(getattr(req, "ADF", 0.0) or 0.0),
        "EE": float(getattr(req, "EE", 0.0) or 0.0),
        "ASH": float(getattr(req, "ASH", 0.0) or 0.0),
        "Ca": float(getattr(req, "Ca", 0.0) or 0.0),
        "P": float(getattr(req, "P", 0.0) or 0.0),
    }


def get_cattle_requirements(
    prod_type: str, weight_kg: float = 500.0, milk_yield: float = 20.0
) -> AnimalRequirement:
    w = max(50.0, float(weight_kg or 500.0))
    m = max(0.0, float(milk_yield or 20.0))
    if prod_type == "حليب_عالي":
        cp = min(19.5, 16.0 + max(0.0, m - 20.0) * 0.1)
        dp = round(cp * 0.72, 2)
        return AnimalRequirement(dp, round(cp, 2), 68.0, 30.0, 19.0, 4.5, 8.0, 0.85, 0.45, f"أبقار حلابة عالية ({m:.0f} كجم/يوم)")
    if prod_type == "حليب_متوسط":
        return AnimalRequirement(11.5, 16.0, 64.0, 33.0, 21.0, 4.0, 8.0, 0.75, 0.40, f"أبقار حلابة متوسطة ({m:.0f} كجم/يوم)")
    if prod_type == "حليب_منخفض":
        return AnimalRequirement(9.8, 14.0, 60.0, 36.0, 23.0, 3.5, 8.0, 0.65, 0.35, f"أبقار حلابة منخفضة ({m:.0f} كجم/يوم)")
    if prod_type == "تسمين_مكثف":
        return AnimalRequirement(11.2, 15.0, 72.0, 22.0, 13.0, 4.5, 7.0, 0.75, 0.40, f"تسمين أبقار مكثف ({w:.0f} كجم)")
    if prod_type == "تسمين_عادي":
        return AnimalRequirement(9.8, 13.5, 66.0, 28.0, 17.0, 4.0, 7.5, 0.65, 0.36, f"تسمين أبقار عادي ({w:.0f} كجم)")
    if prod_type == "حمل_أخير":
        return AnimalRequirement(9.5, 13.0, 58.0, 38.0, 24.0, 3.5, 8.0, 0.70, 0.38, "أبقار في الثلث الأخير من الحمل")
    return AnimalRequirement(7.2, 10.0, 53.0, 42.0, 27.0, 3.0, 8.5, 0.50, 0.28, "أبقار صيانة")


def get_sheep_requirements(
    prod_type: str, is_male: bool = True, weight_kg: float = 50.0, litter_size: int = 1
) -> AnimalRequirement:
    lit = max(1, int(litter_size or 1))
    if prod_type == "تسمين_مكثف":
        return AnimalRequirement(11.5, 15.5, 67.0, 24.0, 14.0, 4.0, 7.5, 0.75, 0.40, "تسمين حملان مكثف")
    if prod_type == "تسمين_عادي":
        return AnimalRequirement(10.0, 13.8, 63.0, 28.0, 17.0, 3.5, 7.5, 0.65, 0.36, "تسمين حملان عادي")
    if prod_type == "حملان_تيد":
        return AnimalRequirement(12.5, 16.5, 69.0, 20.0, 12.0, 4.5, 7.5, 0.85, 0.45, "حملان رضاعة مبكرة (Creep)")
    if prod_type == "مرضعات":
        cp = 14.0 + (lit - 1) * 1.2
        return AnimalRequirement(round(cp * 0.72, 2), round(cp, 2), 63.0, 32.0, 20.0, 4.0, 8.0, 0.80, 0.42, f"نعاج مرضعات ({lit} مولود)")
    if prod_type == "حامل_أخير":
        return AnimalRequirement(9.5, 13.0, 59.0, 36.0, 22.0, 3.5, 8.0, 0.70, 0.38, "نعاج حامل (آخر 6 أسابيع)")
    if prod_type == "حامل_متوسط":
        return AnimalRequirement(8.0, 11.2, 54.0, 40.0, 25.0, 3.0, 8.0, 0.55, 0.30, "نعاج حامل (حمل مبكر/متوسط)")
    return AnimalRequirement(7.0, 9.5, 49.0, 44.0, 28.0, 3.0, 8.5, 0.45, 0.25, "أغنام صيانة")


def get_goat_requirements(
    prod_type: str, is_male: bool = True, milk_yield: float = 2.0, weight_kg: float = 45.0
) -> AnimalRequirement:
    m = max(0.0, float(milk_yield or 2.0))
    if prod_type == "تسمين_جديان":
        return AnimalRequirement(11.2, 15.0, 66.0, 25.0, 15.0, 4.0, 7.5, 0.75, 0.40, "تسمين جديان")
    if prod_type == "تيوس":
        return AnimalRequirement(8.8, 12.0, 58.0, 35.0, 22.0, 3.5, 8.0, 0.60, 0.32, "تيوس تربية وتلقيح")
    if prod_type == "حلابة_عالي":
        cp = min(18.0, 15.0 + m * 0.4)
        return AnimalRequirement(round(cp * 0.72, 2), round(cp, 2), 65.0, 30.0, 19.0, 4.2, 8.0, 0.80, 0.42, f"ماعز حلابة عالية ({m:.1f} كجم)")
    if prod_type == "حلابة_متوسط":
        return AnimalRequirement(10.0, 14.0, 60.0, 34.0, 21.0, 3.8, 8.0, 0.70, 0.38, "ماعز حلابة متوسطة")
    if prod_type == "حامل_أخير":
        return AnimalRequirement(9.2, 12.8, 58.0, 36.0, 23.0, 3.5, 8.0, 0.68, 0.36, "ماعز حامل في الثلث الأخير")
    return AnimalRequirement(7.0, 9.8, 50.0, 42.0, 27.0, 3.0, 8.5, 0.45, 0.25, "ماعز صيانة")


def get_camel_requirements(
    prod_type: str, weight_kg: float = 400.0, milk_yield: float = 5.0
) -> AnimalRequirement:
    if prod_type == "نمو":
        return AnimalRequirement(10.5, 14.5, 62.0, 30.0, 19.0, 3.5, 8.0, 0.75, 0.40, "حيران إبل في مرحلة النمو")
    if prod_type == "تسمين":
        return AnimalRequirement(10.0, 13.8, 65.0, 28.0, 17.0, 4.0, 7.5, 0.70, 0.38, "تسمين إبل")
    if prod_type == "حليب":
        return AnimalRequirement(10.8, 15.0, 63.0, 32.0, 20.0, 4.0, 8.0, 0.80, 0.42, f"نوق حلابة ({milk_yield:.1f} كجم)")
    if prod_type == "سباق":
        return AnimalRequirement(10.2, 14.0, 68.0, 25.0, 15.0, 4.8, 7.0, 0.75, 0.42, "هجن السباق والتدريب")
    return AnimalRequirement(6.8, 9.5, 50.0, 42.0, 27.0, 3.0, 8.5, 0.50, 0.28, "إبل صيانة")


def get_horse_requirements(prod_type: str, weight_kg: float = 450.0) -> AnimalRequirement:
    if prod_type == "رياضة_مكثف":
        return AnimalRequirement(10.5, 14.0, 69.0, 26.0, 16.0, 5.0, 7.0, 0.75, 0.42, "خيول سباق ومجهود مكثف")
    if prod_type == "رياضة_عادي":
        return AnimalRequirement(9.0, 12.2, 63.0, 32.0, 20.0, 4.0, 7.5, 0.65, 0.36, "خيول تدريب ومجهود متوسط")
    if prod_type == "نمو_أمهار":
        return AnimalRequirement(11.5, 15.5, 65.0, 28.0, 17.0, 4.0, 8.0, 0.85, 0.48, "أمهار في مرحلة النمو")
    if prod_type == "مرضعات":
        return AnimalRequirement(10.8, 14.5, 64.0, 30.0, 19.0, 4.2, 8.0, 0.80, 0.45, "أفراس مرضعات")
    return AnimalRequirement(7.2, 10.0, 54.0, 40.0, 25.0, 3.2, 8.0, 0.50, 0.30, "خيول صيانة")


def get_poultry_requirements(strain: str, age_weeks: int = 1) -> AnimalRequirement:
    age = max(1, int(age_weeks or 1))
    if strain == "بياض":
        return AnimalRequirement(15.2, 17.8, 71.0, 5.5, 3.8, 4.0, 12.0, 3.80, 0.45, "دجاج بياض إنتاجي")
    if age <= 2:
        return AnimalRequirement(19.8, 22.8, 74.0, 4.5, 3.2, 4.8, 6.5, 1.00, 0.48, "دواجن لاحم — بادي (Starter)")
    if age <= 4:
        return AnimalRequirement(18.0, 20.8, 75.0, 4.8, 3.4, 5.2, 6.2, 0.90, 0.44, "دواجن لاحم — نامي (Grower)")
    return AnimalRequirement(16.5, 19.0, 76.0, 5.0, 3.5, 5.8, 6.0, 0.82, 0.40, "دواجن لاحم — ناهي (Finisher)")


def get_quail_requirements(q_type: str, age_weeks: int = 1) -> AnimalRequirement:
    if q_type == "بياض":
        return AnimalRequirement(17.5, 20.5, 72.0, 5.0, 3.5, 4.2, 10.5, 2.80, 0.45, "سمان بياض")
    if int(age_weeks or 1) <= 3:
        return AnimalRequirement(21.0, 24.5, 74.0, 4.5, 3.0, 4.5, 6.5, 1.05, 0.50, "سمان تسمين — بادي")
    return AnimalRequirement(18.0, 21.0, 75.0, 4.8, 3.2, 4.8, 6.0, 0.90, 0.44, "سمان تسمين — ناهي")


def get_fish_requirements(species: str, stage: str) -> AnimalRequirement:
    if "بادئ" in stage or "زريعة" in stage:
        return AnimalRequirement(33.0, 40.0, 73.0, 4.0, 2.5, 7.5, 10.0, 1.50, 0.90, f"{species} — بادئ زريعة")
    if "نمو" in stage:
        return AnimalRequirement(26.5, 32.0, 71.0, 5.0, 3.2, 6.5, 9.5, 1.30, 0.80, f"{species} — مرحلة النمو")
    return AnimalRequirement(23.0, 28.0, 69.0, 5.5, 3.5, 6.0, 9.0, 1.15, 0.72, f"{species} — مرحلة التسمين")


def get_rabbit_requirements(prod_type: str, weight_kg: float = 4.0) -> AnimalRequirement:
    if prod_type == "حليب":
        return AnimalRequirement(13.5, 18.0, 62.0, 28.0, 15.0, 3.8, 8.0, 1.10, 0.60, "أمهات أرانب مرضعات")
    if prod_type == "تسمين":
        return AnimalRequirement(12.0, 16.2, 61.0, 30.0, 16.5, 3.5, 7.8, 0.90, 0.50, "أرانب تسمين وفطام")
    return AnimalRequirement(9.5, 13.0, 55.0, 35.0, 19.0, 3.0, 8.0, 0.70, 0.40, "أرانب صيانة")


def get_references(animal: str, prod: str = "") -> Dict[str, Any]:
    ref_map = {
        "أبقار": {
            "primary": "NRC (2001) — Nutrient Requirements of Dairy Cattle, 7th Revised Edition",
            "table": "Tables 14-1 to 14-7 (Nutrient Requirements of Lactating & Growing Cattle)",
            "secondary": ["AFRC (1993) Energy and Protein Requirements of Ruminants", "INRA (2018) Feeding System for Ruminants"],
        },
        "أغنام": {
            "primary": "NRC (2007) — Nutrient Requirements of Small Ruminants: Sheep, Goats, Cervids",
            "table": "Chapter 15 — Nutrient Requirement Tables for Sheep",
            "secondary": ["ARC (1980) The Nutrient Requirements of Ruminant Livestock"],
        },
        "ماعز": {
            "primary": "NRC (2007) — Nutrient Requirements of Small Ruminants: Sheep, Goats, Cervids",
            "table": "Chapter 15 — Nutrient Requirement Tables for Goats",
            "secondary": ["Sahlu et al. (2004) Nutrient requirements of goats: developed equations"],
        },
        "إبل": {
            "primary": "FAO (2010) — Camel Nutrition and Feeding Standards / Faye (2005)",
            "table": "Energy & Protein Requirements for Maintenance, Growth, Milk & Racing Camels",
            "secondary": ["Wardeh (2004) Classification of the Dromedary Camels"],
        },
        "خيول": {
            "primary": "NRC (2007) — Nutrient Requirements of Horses, 6th Revised Edition & MWPS-1",
            "table": "Chapter 16 — Nutrient Requirements & Housing Standards for Horses",
            "secondary": ["MWPS-1 — Structures and Environment Handbook"],
        },
        "دواجن": {
            "primary": "NRC (1994) — Nutrient Requirements of Poultry, 9th Revised Edition",
            "table": "Tables 2-1 & 2-3 (Broiler and Laying Hen Nutrient Specifications)",
            "secondary": ["Aviagen Ross 308 / Cobb 500 Nutrition Specifications"],
        },
        "سمان": {
            "primary": "NRC (1994) — Nutrient Requirements of Poultry (Japanese Quail Section)",
            "table": "Table 5-1 (Nutrient Requirements of Coturnix Quail)",
            "secondary": ["ICAR (2013) Nutrient Requirements of Poultry"],
        },
        "أسماك": {
            "primary": "NRC (2011) — Nutrient Requirements of Fish and Shrimp",
            "table": "Chapter 17 — Dietary Nutrient Requirements of Tilapia, Catfish & Carp",
            "secondary": ["FAO Aquaculture Feed and Fertilizer Resources Information System"],
        },
        "أرانب": {
            "primary": "De Blas & Wiseman (2020) — Nutrition of the Rabbit, 3rd Ed. / NRC (1977)",
            "table": "Nutrient Recommendations for Growing, Lactating & Maintenance Rabbits",
            "secondary": ["INRA Rabbit Feeding Recommendations"],
        },
    }
    return ref_map.get(
        animal,
        {
            "primary": "NRC / FAO International Animal Nutrition Standards",
            "table": "Standard Nutrient Requirement Tables",
            "secondary": GENERAL_REFERENCES[:2],
        },
    )


def get_reference_equations(animal: str, prod: str = "") -> Dict[str, Any]:
    if animal == "أبقار":
        return {
            "source": "NRC (2001) Dairy & Beef Cattle Equations",
            "DMI (كجم/يوم)": "DMI = (0.372 × FCM + 0.0968 × BW^0.75) × (1 - e^(-0.192 × (WOL + 3.67)))",
            "NEL الصيانة (Mcal/يوم)": "NEm = 0.080 × BW^0.75",
            "NEL الحليب (Mcal/كجم)": "NEl = 0.0929 × Fat% + 0.0547 × CP% + 0.0395 × Lactose%",
            "example": "بقرة 500 كجم تنتج 20 كجم حليب (3.5% دهن): NEm = 8.46 Mcal + NEl = 13.8 Mcal",
        }
    if animal in ("أغنام", "ماعز"):
        return {
            "source": "NRC (2007) Small Ruminants",
            "ME الصيانة (Mcal/يوم)": "MEm = 0.095 × BW^0.75",
            "نسبة الكالسيوم إلى الفوسفور": "Ca : P = 1.5 : 1 إلى 2.0 : 1 للوقاية من الحصوات البولية",
            "example": "حمل تسمين 40 كجم: MEm ≈ 1.51 Mcal/يوم + طاقة النمو حسب معدل الزيادة الوزنية",
        }
    if animal == "خيول" and "مربط" in str(prod):
        return {
            "source": "NRC (2007) Horses + MWPS-1 Housing Standards",
            "مساحة المربط القياسي": "Area = Width × Length (3.5 × 3.5 م = 12.25 م²)",
            "معدل التهوية الصيفي": "Q_summer = Building_Volume × 25 ACH (م³/ساعة)",
            "معدل التهوية الشتوي": "Q_winter = Building_Volume × 5 ACH (م³/ساعة)",
            "example": "مربط 10 خيول: 2 صف × 5 مرابط مع ممر خدمة 3.5 م وتهوية 25 مرة/ساعة صيفاً",
        }
    if animal in ("دواجن", "سمان"):
        return {
            "source": "NRC (1994) Poultry Nutrition",
            "نسبة الطاقة إلى البروتين": "C/P Ratio = ME (kcal/kg) / CP (%)",
            "توازن الكالسيوم والفوسفور": "Ca:P ≈ 2:1 في اللاحم، ويرتفع الكالسيوم إلى 3.6–4.0% في البياض",
            "example": "بادي لاحم: 3000 kcal/kg ME ÷ 23% CP = 130.4 كالوري لكل 1% بروتين",
        }
    if animal == "أسماك":
        return {
            "source": "NRC (2011) Fish and Shrimp",
            "نسبة البروتين المهضوم للطاقة": "DP / DE = 22 إلى 26 جم بروتين مهضوم / ميجاجول طاقة مهضومة",
            "example": "زريعة البلطي: 40% بروتين خام مع 3000 kcal/kg طاقة مهضومة",
        }
    return {
        "source": "NRC / FAO Standard Nutrition Models",
        "معادلة القيمة الغذائية": "Nutrient_Total = Σ (Ingredient_i% × Nutrient_i) / 100",
        "example": "مجموع نسب المكونات يساوي 100% مع تحقيق حدود Ca:P والحد الأقصى للدهون",
    }


def _get_requirement_for_nlp(animal_type: str, production_type: str) -> Dict[str, float]:
    fn_map = {
        "أبقار": lambda: get_cattle_requirements(production_type),
        "أغنام": lambda: get_sheep_requirements(production_type),
        "ماعز": lambda: get_goat_requirements(production_type),
        "إبل": lambda: get_camel_requirements(production_type),
        "خيول": lambda: get_horse_requirements(production_type),
        "دواجن": lambda: get_poultry_requirements(production_type, 2),
        "سمان": lambda: get_quail_requirements(production_type, 2),
        "أسماك": lambda: get_fish_requirements("البلطي النيلي", production_type),
        "أرانب": lambda: get_rabbit_requirements(production_type),
    }
    req = fn_map.get(animal_type, lambda: get_cattle_requirements("صيانة"))()
    return {
        "ME": float(req.SE) * 41.0,
        "CP": float(req.CP),
        "DP": float(req.DP),
        "SE": float(req.SE),
        "Ca": float(req.Ca),
        "P": float(req.P),
    }


# ═══════════════════════════════════════════════════════════════════════
# محرك الحسابات الغذائية والتقييم الموزون والتحسين الخطي وغير الخطي
# ═══════════════════════════════════════════════════════════════════════


def compute_formula_nutrients(formula: Dict[str, float]) -> Dict[str, float]:
    totals = {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0}
    if not formula:
        return totals
    lookup = _get_ingredient_lookup()
    total_pct = sum(float(v or 0.0) for v in formula.values() if float(v or 0.0) > 0)
    if total_pct <= 0:
        return totals
    for ing, pct in formula.items():
        w = float(pct or 0.0) / total_pct
        if w <= 0:
            continue
        data = lookup.get(ing, {})
        for k in totals:
            totals[k] += w * float(data.get(k, 0.0) or 0.0)
    return {k: round(v, 4) for k, v in totals.items()}


def evaluate_difference(diff_pct: float, standard_value: float = 1.0) -> Dict[str, Any]:
    ad = abs(float(diff_pct or 0.0))
    if ad <= 3.0:
        return {"label": "ممتاز (مطابق)", "score": 100.0}
    if ad <= 7.0:
        return {"label": "جيد جداً", "score": 88.0}
    if ad <= 12.0:
        return {"label": "مقبول", "score": 75.0}
    if ad <= 20.0:
        return {"label": "يحتاج ضبط", "score": 55.0}
    return {"label": "انحراف مرتفع", "score": 30.0}


def evaluate_quality_weighted(
    formula: Dict[str, float], standard: Dict[str, float], animal_type: str = ""
) -> Tuple[float, Dict[str, float]]:
    actual = compute_formula_nutrients(formula)
    weights = {"CP": 0.28, "DP": 0.25, "SE": 0.28, "Ca": 0.07, "P": 0.07, "NDF": 0.05}
    weighted_sum = 0.0
    total_w = 0.0
    breakdown: Dict[str, float] = {}

    for k, w in weights.items():
        sv = float(standard.get(k, 0.0) or 0.0)
        if sv <= 0:
            continue
        av = float(actual.get(k, 0.0) or 0.0)
        diff_pct = ((av - sv) / sv) * 100.0
        ev = evaluate_difference(diff_pct, sv)
        score = float(ev["score"])
        breakdown[k] = score
        weighted_sum += score * w
        total_w += w

    base_score = (weighted_sum / total_w) if total_w > 0 else 75.0
    p_val = float(actual.get("P", 0.0) or 0.0)
    ca_val = float(actual.get("Ca", 0.0) or 0.0)
    if p_val > 0:
        ratio = ca_val / p_val
        if ratio < 1.1 or ratio > 3.5:
            if animal_type not in ("دواجن", "سمان"):
                base_score = max(0.0, base_score - 6.0)
    return round(min(100.0, max(0.0, base_score)), 2), breakdown


def analyze_existing_formula(
    formula_input: Dict[str, float], animal_type: str, production_type: str
) -> Dict[str, Any]:
    if not formula_input:
        return {"success": False, "message": "لم يتم إدخال أي مكونات"}
    clean_raw = {k: float(v) for k, v in formula_input.items() if float(v or 0.0) > 0}
    total_pct = sum(clean_raw.values())
    if total_pct <= 0:
        return {"success": False, "message": "مجموع النسب يجب أن يكون أكبر من الصفر"}

    norm_formula = {k: round((v / total_pct) * 100.0, 3) for k, v in clean_raw.items()}
    req_dict = _get_requirement_for_nlp(animal_type, production_type)
    actual = compute_formula_nutrients(norm_formula)
    lookup = _get_ingredient_lookup()
    cost_per_ton = sum(
        (pct / 100.0) * float((lookup.get(ing) or {}).get("price", 300.0) or 300.0)
        for ing, pct in norm_formula.items()
    )

    quality_score, _ = evaluate_quality_weighted(norm_formula, req_dict, animal_type)
    p_val = float(actual.get("P", 0.0) or 0.0)
    ca_val = float(actual.get("Ca", 0.0) or 0.0)
    ca_p_ratio = (ca_val / p_val) if p_val > 0 else 0.0

    labels = {
        "CP": "البروتين الخام (CP %)",
        "DP": "البروتين المهضوم (DP %)",
        "SE": "الطاقة (SE)",
        "NDF": "الألياف المتعادلة (NDF %)",
        "ADF": "الألياف الحامضية (ADF %)",
        "EE": "الدهن الخام (EE %)",
        "Ca": "الكالسيوم (Ca %)",
        "P": "الفوسفور (P %)",
    }
    comparison = []
    for k, label in labels.items():
        sv = float(req_dict.get(k, 0.0) or 0.0)
        if sv <= 0:
            continue
        av = float(actual.get(k, 0.0) or 0.0)
        diff = av - sv
        pct_diff = (diff / sv) * 100.0
        ev = evaluate_difference(pct_diff, sv)
        comparison.append(
            {
                "العنصر": label,
                "المعيار": sv,
                "المحسوب": av,
                "الفرق": diff,
                "الفرق %": pct_diff,
                "التقييم": ev["label"],
            }
        )

    e_share = round(min(100.0, (float(actual.get("SE", 0.0)) / max(float(req_dict.get("SE", 65.0)), 1.0)) * 50.0), 1)
    p_share = round(min(100.0, (float(actual.get("CP", 0.0)) / max(float(req_dict.get("CP", 15.0)), 1.0)) * 50.0), 1)

    return {
        "success": True,
        "formula": norm_formula,
        "standard": req_dict,
        "actual": actual,
        "comparison": comparison,
        "quality_score": quality_score,
        "cost_per_ton": round(cost_per_ton, 2),
        "ca_p_ratio": round(ca_p_ratio, 2),
        "energy_share_pct": e_share,
        "protein_share_pct": p_share,
        "animal_type": animal_type,
        "production_type": production_type,
        "references": get_references(animal_type, production_type),
    }


def auto_formulate_smart(
    selected: List[str],
    prices_dict: Dict[str, float],
    custom_std: Dict[str, float],
    standard_key: str = "",
    basis: str = "DP",
    min_quality: float = 70.0,
    animal_type: str = "",
    production_type: str = "",
) -> Dict[str, Any]:
    if not selected or len(selected) < 2:
        return {"success": False, "message": "يجب اختيار مكونين على الأقل"}

    lookup = _get_ingredient_lookup()
    ings = [i for i in selected if i in lookup]
    if len(ings) < 2:
        return {"success": False, "message": "المكونات المختارة غير مكتملة البيانات"}

    n = len(ings)
    c = np.array([float(prices_dict.get(i, lookup[i].get("price", 300.0))) for i in ings], dtype=float)
    oil_max = float(get_oil_standard(standard_key).get("max", 5.0))

    bounds = []
    for i in ings:
        if "بريمكس" in i or "ملح" in i:
            bounds.append((0.1, 1.5))
        elif "ليسين" in i or "ميثيونين" in i:
            bounds.append((0.0, 0.8))
        elif "الحجر الجيري" in i or "فوسفات" in i:
            bounds.append((0.0, 9.0 if "بياض" in standard_key else 3.5))
        elif "زيت" in i:
            bounds.append((0.0, oil_max))
        else:
            bounds.append((0.0, 75.0))

    target_p_key = "DP" if basis == "DP" else "CP"
    target_p = float(custom_std.get(target_p_key, custom_std.get("CP", 14.0)) or 14.0)
    target_se = float(custom_std.get("SE", 65.0) or 65.0)

    weights_vec = None
    warning_msg = ""

    if SCIPY_AVAILABLE:
        A_eq = np.ones((1, n))
        b_eq = np.array([100.0])

        p_vals = np.array([float(lookup[i].get(target_p_key, 0.0)) for i in ings])
        se_vals = np.array([float(lookup[i].get("SE", 0.0)) for i in ings])

        for tol in (0.97, 0.90, 0.80):
            A_ub = np.vstack([-p_vals, -se_vals])
            b_ub = np.array([-target_p * tol * 100.0, -target_se * tol * 100.0])
            res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
            if res.success and res.x is not None:
                weights_vec = res.x
                if tol < 0.97:
                    warning_msg = f"⚠️ تم تخفيف القيود نسبياً ({int(tol*100)}%) لتتناسب مع الخامات المتاحة."
                break

    if weights_vec is None:
        # حل احتياطي مضمون يوزن البروتين والطاقة ضمن الحدود
        w_raw = []
        for idx, i in enumerate(ings):
            lo, hi = bounds[idx]
            mid = (lo + hi) * 0.25 if hi <= 10.0 else 15.0
            w_raw.append(max(lo, min(hi, mid)))
        s = sum(w_raw) or 1.0
        weights_vec = np.array([(x / s) * 100.0 for x in w_raw])
        warning_msg = "⚠️ تم توليد تركيبة متوازنة استرشادية لعدم كفاية مصادر البروتين/الطاقة لتحقيق الحد الكامل."

    formula = {
        ings[idx]: round(float(weights_vec[idx]), 2)
        for idx in range(n)
        if float(weights_vec[idx]) >= 0.05
    }
    tot = sum(formula.values()) or 1.0
    formula = {k: round((v / tot) * 100.0, 2) for k, v in formula.items()}

    actual = compute_formula_nutrients(formula)
    cost = sum((pct / 100.0) * float(prices_dict.get(ing, 300.0)) for ing, pct in formula.items())
    quality, _ = evaluate_quality_weighted(formula, custom_std, animal_type)

    return {
        "success": True,
        "formula": formula,
        "actual_nutrients": actual,
        "cost": round(cost, 2),
        "quality_score": quality,
        "meets_standard": quality >= float(min_quality),
        "warning": warning_msg,
    }


def nlp_optimize_feed(
    selected: List[str],
    ing_data: Dict[str, Dict[str, Any]],
    prices: Dict[str, float],
    animal_type: str = "",
    production_type: str = "",
    price_product: float = 2.5,
) -> Dict[str, Any]:
    if not SCIPY_AVAILABLE or len(selected) < 2:
        return {"success": False, "message": "يتطلب التحسين غير الخطي SciPy ومكونين على الأقل"}

    req = _get_requirement_for_nlp(animal_type, production_type)
    target_me = float(req.get("ME", 2500.0))
    target_cp = float(req.get("CP", 15.0))
    n = len(selected)

    me_vec = np.array([float((ing_data.get(i) or {}).get("SE", 60.0)) * 41.0 for i in selected])
    cp_vec = np.array([float((ing_data.get(i) or {}).get("CP", 10.0)) for i in selected])
    cost_vec = np.array([float(prices.get(i, 300.0)) / 1000.0 for i in selected])  # $/kg

    def objective(x):
        feed_cost = float(np.dot(x, cost_vec))
        me_val = float(np.dot(x, me_vec))
        cp_val = float(np.dot(x, cp_vec))
        # دالة استجابة إنتاجية غير خطية تناقصية العائد
        me_resp = 1.0 - math.exp(-max(me_val, 0.0) / max(target_me * 0.65, 1.0))
        cp_resp = 1.0 - math.exp(-max(cp_val, 0.0) / max(target_cp * 0.65, 1.0))
        expected_yield = 0.55 * me_resp * cp_resp
        revenue = expected_yield * float(price_product)
        return feed_cost - revenue

    x0 = np.ones(n) / n
    bounds = [(0.0, 0.75) for _ in range(n)]
    cons = [{"type": "eq", "fun": lambda x: np.sum(x) - 1.0}]

    res = minimize(objective, x0, method="SLSQP", bounds=bounds, constraints=cons, options={"maxiter": 250})
    w = res.x if (res.success and res.x is not None) else x0
    w = np.maximum(w, 0.0)
    w = w / (np.sum(w) or 1.0)

    formula = {selected[i]: round(float(w[i]) * 100.0, 2) for i in range(n) if w[i] >= 0.001}
    final_cost = float(np.dot(w, cost_vec))
    final_me = float(np.dot(w, me_vec))
    final_cp = float(np.dot(w, cp_vec))
    max_profit = max(0.0, -float(objective(w)))

    return {
        "success": True,
        "formula": formula,
        "final_cost": round(final_cost, 4),
        "final_me": round(final_me, 1),
        "final_cp": round(final_cp, 2),
        "max_profit": round(max_profit, 4),
        "strategy": "SLSQP Non-Linear Profit Maximization",
        "warning": "" if res.success else "⚠️ تم اعتماد أفضل نقطة تقارب متاحة.",
    }


def formulate_milk_replacer(animal_key: str, volume_kg: float, selected_ings: List[str]) -> Dict[str, Any]:
    std = MILK_REPLACER_STANDARDS.get(animal_key)
    if not std or len(selected_ings) < 3:
        return {"success": False, "message": "يرجى اختيار 3 مكونات على الأقل لبديل الحليب"}

    ings = [i for i in selected_ings if i in MILK_REPLACER_INGREDIENTS]
    n = len(ings)
    prices = np.array([float(MILK_REPLACER_INGREDIENTS[i]["price"]) for i in ings])
    bounds = [(0.5, float(MILK_REPLACER_INGREDIENTS[i]["max"])) for i in ings]

    weights = np.array([min(b[1], 100.0 / n) for b in bounds])
    if SCIPY_AVAILABLE:
        cp_v = np.array([float(MILK_REPLACER_INGREDIENTS[i]["CP"]) for i in ings])
        fat_v = np.array([float(MILK_REPLACER_INGREDIENTS[i]["Fat"]) for i in ings])
        res = linprog(
            prices,
            A_ub=np.vstack([-cp_v, -fat_v]),
            b_ub=np.array([-std["CP"] * 92.0, -std["Fat"] * 90.0]),
            A_eq=np.ones((1, n)),
            b_eq=np.array([100.0]),
            bounds=bounds,
            method="highs",
        )
        if res.success and res.x is not None:
            weights = res.x

    s = float(np.sum(weights)) or 1.0
    weights = (weights / s) * 100.0
    formula = {ings[i]: round(float(weights[i]), 2) for i in range(n) if weights[i] >= 0.1}

    actual = {"CP": 0.0, "Fat": 0.0, "Lactose": 0.0, "Ca": 0.0, "P": 0.0}
    cost_100kg = 0.0
    for ing, pct in formula.items():
        d = MILK_REPLACER_INGREDIENTS[ing]
        w = pct / 100.0
        for k in actual:
            actual[k] += w * float(d[k])
        cost_100kg += pct * float(d["price"])

    cp_err = abs(actual["CP"] - std["CP"]) / max(std["CP"], 1.0)
    fat_err = abs(actual["Fat"] - std["Fat"]) / max(std["Fat"], 1.0)
    quality = round(max(40.0, min(100.0, 100.0 - (cp_err + fat_err) * 60.0)), 1)
    ca_p = (actual["Ca"] / actual["P"]) if actual["P"] > 0 else 1.3

    return {
        "success": True,
        "animal": animal_key,
        "volume_kg": float(volume_kg),
        "formula": formula,
        "standard": std,
        "actual": {k: round(v, 2) for k, v in actual.items()},
        "quality_score": quality,
        "ca_p_ratio": round(ca_p, 2),
        "cost_per_100kg": round(cost_100kg, 2),
        "warning": "" if quality >= 70.0 else "⚠️ أضف مصدر بروتين مصل اللبن أو الدهن لرفع التطابق.",
    }


# ═══════════════════════════════════════════════════════════════════════
# معالجة OCR وتصحيح المكونات
# ═══════════════════════════════════════════════════════════════════════


def extract_ingredients_from_image(image_bytes: bytes) -> Dict[str, Any]:
    if not (OCR_AVAILABLE and PIL_AVAILABLE):
        return {"success": False, "count": 0, "message": "مكتبات OCR غير متوفرة"}
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("L")
        img = ImageEnhance.Contrast(img).enhance(1.8)
        raw_text = pytesseract.image_to_string(img, lang="ara+eng")
        ings = _parse_ingredients_from_text(raw_text)
        return {
            "success": True,
            "count": len(ings),
            "ingredients": ings,
            "raw_text": raw_text,
        }
    except Exception as e:
        return {"success": False, "count": 0, "message": f"خطأ أثناء قراءة الصورة: {e}"}


def render_ocr_correction_ui(ings: Dict[str, float]) -> Dict[str, float]:
    corrected: Dict[str, float] = {}
    if not ings:
        return corrected
    for idx, (k, v) in enumerate(ings.items()):
        c1, c2 = st.columns([0.65, 0.35])
        with c1:
            new_k = st.text_input("المادة:", value=str(k), key=f"ocr_k_{idx}")
        with c2:
            new_v = st.number_input("النسبة %:", min_value=0.0, max_value=100.0, value=float(v or 0.0), key=f"ocr_v_{idx}")
        if new_k.strip() and new_v > 0:
            corrected[new_k.strip()] = float(new_v)
    return corrected


# ═══════════════════════════════════════════════════════════════════════
# الرسوم البيانية (Matplotlib & Plotly) بضبط العربية RTL
# ═══════════════════════════════════════════════════════════════════════


def _get_matplotlib_font() -> Optional[Any]:
    if not MATPLOTLIB_AVAILABLE:
        return None
    for fpath in [
        "Amiri-Regular.ttf",
        "Cairo-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]:
        if os.path.exists(fpath):
            try:
                return FontProperties(fname=fpath)
            except Exception:
                pass
    return None


def _fig_to_bytes(fig) -> Optional[bytes]:
    try:
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=140, bbox_inches="tight")
        plt.close(fig)
        buf.seek(0)
        return buf.getvalue()
    except Exception:
        return None


def create_colorful_bar_chart(standard: Optional[Dict], actual: Optional[Dict]) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or not standard or not actual:
        return None
    keys = [k for k in ["CP", "DP", "SE", "Ca", "P"] if float(standard.get(k, 0.0) or 0.0) > 0]
    if not keys:
        return None
    fp = _get_matplotlib_font()
    std_vals = [float(standard.get(k, 0.0)) for k in keys]
    act_vals = [float(actual.get(k, 0.0)) for k in keys]

    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    x = np.arange(len(keys))
    w = 0.36
    ax.bar(x - w / 2, std_vals, w, label=_safe_ar("المعيار القياسي"), color="#1565c0")
    ax.bar(x + w / 2, act_vals, w, label=_safe_ar("المحسوب الفعلي"), color="#2e7d32")
    ax.set_xticks(x)
    ax.set_xticklabels(keys, fontproperties=fp)
    ax.set_title(_safe_ar("مقارنة العناصر الغذائية"), fontproperties=fp, fontsize=12, fontweight="bold")
    ax.legend(prop=fp)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    return _fig_to_bytes(fig)


def create_colorful_pie_chart(formula: Optional[Dict[str, float]]) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or not formula:
        return None
    fp = _get_matplotlib_font()
    labels = [_safe_ar(str(k)) for k in formula.keys()]
    sizes = [max(0.0, float(v or 0.0)) for v in formula.values()]
    if sum(sizes) <= 0:
        return None
    fig, ax = plt.subplots(figsize=(6.2, 3.8))
    wedges, texts, autotexts = ax.pie(
        sizes,
        labels=labels,
        autopct="%1.1f%%",
        startangle=140,
        textprops={"fontproperties": fp, "fontsize": 8.5} if fp else {"fontsize": 8.5},
    )
    ax.set_title(_safe_ar("توزيع مكونات العليقة (%)"), fontproperties=fp, fontsize=12, fontweight="bold")
    return _fig_to_bytes(fig)


def create_radar_chart(standard: Optional[Dict], actual: Optional[Dict]) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or not standard or not actual:
        return None
    keys = [k for k in ["CP", "DP", "SE", "Ca", "P"] if float(standard.get(k, 0.0) or 0.0) > 0]
    if len(keys) < 3:
        return None
    fp = _get_matplotlib_font()
    ratios = [min(1.4, float(actual.get(k, 0.0)) / max(float(standard.get(k, 1.0)), 1e-6)) * 100.0 for k in keys]
    ratios += ratios[:1]
    angles = np.linspace(0, 2 * np.pi, len(keys), endpoint=False).tolist()
    angles += angles[:1]

    fig = plt.figure(figsize=(5.5, 4.0))
    ax = fig.add_subplot(111, polar=True)
    ax.plot(angles, [100.0] * len(angles), "--", color="#1565c0", linewidth=1.4, label=_safe_ar("المعيار 100%"))
    ax.plot(angles, ratios, "-o", color="#2e7d32", linewidth=2.0, label=_safe_ar("التركيبة %"))
    ax.fill(angles, ratios, color="#66bb6a", alpha=0.25)
    ax.set_thetagrids(np.degrees(angles[:-1]), keys, fontproperties=fp)
    ax.set_title(_safe_ar("مخطط التطابق الغذائي"), fontproperties=fp, fontsize=11, fontweight="bold", pad=16)
    ax.legend(prop=fp, loc="upper right", bbox_to_anchor=(1.25, 1.1))
    return _fig_to_bytes(fig)


def create_gauge_chart(quality_score: float) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE:
        return None
    fp = _get_matplotlib_font()
    q = max(0.0, min(100.0, float(quality_score or 0.0)))
    color = "#2e7d32" if q >= 70.0 else "#c62828"
    fig, ax = plt.subplots(figsize=(5.5, 2.6))
    ax.barh([0], [100], color="#e0e0e0", height=0.45)
    ax.barh([0], [q], color=color, height=0.45)
    ax.axvline(70.0, color="#d4af37", linestyle="--", linewidth=2)
    ax.set_xlim(0, 100)
    ax.set_yticks([])
    ax.set_title(_safe_ar(f"مؤشر جودة التركيبة: {q:.1f}%"), fontproperties=fp, fontsize=12, fontweight="bold")
    return _fig_to_bytes(fig)


def create_ca_p_ratio_chart(ca_val: float, p_val: float) -> Optional[bytes]:
    if not MATPLOTLIB_AVAILABLE or float(p_val or 0.0) <= 0:
        return None
    fp = _get_matplotlib_font()
    ratio = float(ca_val) / float(p_val)
    fig, ax = plt.subplots(figsize=(6.0, 2.4))
    ax.axvspan(1.5, 2.2, color="#c8e6c9", alpha=0.7, label=_safe_ar("النطاق المثالي (1.5 - 2.2)"))
    ax.axvline(min(4.0, max(0.0, ratio)), color="#c62828", linewidth=3, label=_safe_ar(f"النسبة الحالية: {ratio:.2f}"))
    ax.set_xlim(0, 4.0)
    ax.set_yticks([])
    ax.set_title(_safe_ar("توازن الكالسيوم إلى الفوسفور (Ca : P)"), fontproperties=fp, fontsize=11, fontweight="bold")
    ax.legend(prop=fp)
    return _fig_to_bytes(fig)


def create_nlp_profit_curve(result: Dict, nlp_sel: List[str], ing_data: Dict, nlp_prices: Dict):
    if not PLOTLY_AVAILABLE:
        return None
    xs = np.linspace(0.6, 1.4, 25)
    base_profit = float(result.get("max_profit", 0.5) or 0.5)
    ys = [round(base_profit * (1.0 - 1.4 * (x - 1.0) ** 2), 4) for x in xs]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines+markers", name="منحنى الربحية", line=dict(color="#1b5e20", width=3)))
    fig.update_layout(
        title=dict(text="منحنى الحساسية الاقتصادية للتحسين غير الخطي", x=0.5),
        xaxis_title="معامل كثافة الطاقة / البروتين",
        yaxis_title="صافي الهامش المتوقع ($/كجم)",
        height=380,
    )
    return fig


def chart_fig_to_png_bytes(fig) -> Optional[bytes]:
    if fig is None:
        return None
    try:
        if hasattr(fig, "to_image"):
            return fig.to_image(format="png", width=900, height=520)
    except Exception:
        pass
    return None


# ═══════════════════════════════════════════════════════════════════════
# توليد تقارير PDF الاحترافية بضبط الخط العربي والختم والتوقيع الرسمي
# ═══════════════════════════════════════════════════════════════════════


def _get_font_name() -> str:
    if not REPORTLAB_AVAILABLE:
        return "Helvetica"
    registered = pdfmetrics.getRegisteredFontNames()
    if "TaworArabic" in registered:
        return "TaworArabic"
    for fpath in [
        "Amiri-Regular.ttf",
        "Cairo-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]:
        if os.path.exists(fpath):
            try:
                pdfmetrics.registerFont(TTFont("TaworArabic", fpath))
                return "TaworArabic"
            except Exception:
                pass
    return "Helvetica"


def _append_pdf_stamp_and_photo_block(
    story: List[Any], font_name: str, supervisor: str, supervisor_title: str
) -> None:
    if not REPORTLAB_AVAILABLE:
        return
    story.append(Spacer(1, 14))
    story.append(HRFlowable(width="100%", thickness=1.8, color=HexColor("#d4af37")))
    story.append(Spacer(1, 8))

    stamp_style = ParagraphStyle(
        "tawor_stamp_style",
        fontName=font_name,
        fontSize=10.5,
        alignment=TA_CENTER,
        textColor=HexColor("#1b5e20"),
        leading=16,
    )
    sign_text = (
        f"<b>{_safe_ar('اعتماد وتوقيع المختص الرسمي')}</b><br/>"
        f"{_safe_ar(f'م. {supervisor} — {supervisor_title}')}<br/>"
        f"{_safe_ar(f'منصة {APP_NAME} العلمية • {datetime.now():%Y-%m-%d}')}"
    )

    photo_cell: Any = Paragraph(_safe_ar("ختم الاعتماد الرسمي<br/>TAWOR SCIENTIFIC"), stamp_style)
    for p in PHOTO_OPTIONS:
        if os.path.exists(p) and os.path.getsize(p) > 0:
            try:
                photo_cell = RLImage(p, width=62, height=62)
                break
            except Exception:
                pass

    tbl = Table(
        [[Paragraph(sign_text, stamp_style), photo_cell]],
        colWidths=[370, 120],
    )
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), HexColor("#f1f8e9")),
                ("BOX", (0, 0), (-1, -1), 1.8, HexColor("#2e7d32")),
                ("INNERGRID", (0, 0), (-1, -1), 0.8, HexColor("#d4af37")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(tbl)


class TaworPDFGenerator:
    def _draw_page(self, canvas, doc):
        canvas.saveState()
        font_name = _get_font_name()
        w, h = A4

        # الإطار العلوي
        canvas.setFillColor(HexColor("#1b5e20"))
        canvas.rect(35, h - 92, w - 70, 56, fill=1, stroke=0)
        canvas.setStrokeColor(HexColor("#d4af37"))
        canvas.setLineWidth(2)
        canvas.rect(35, h - 92, w - 70, 56, fill=0, stroke=1)

        canvas.setFillColor(HexColor("#ffeb3b"))
        canvas.setFont(font_name, 14)
        canvas.drawCentredString(w / 2, h - 60, _safe_ar(f"{APP_NAME} — التقرير العلمي المعتمد"))

        canvas.setFillColor(colors.white)
        canvas.setFont(font_name, 9.5)
        canvas.drawCentredString(w / 2, h - 79, _safe_ar(f"{SUPERVISOR} — {SUPERVISOR_TITLE}"))

        # الإطار السفلي
        canvas.setStrokeColor(HexColor("#2e7d32"))
        canvas.setLineWidth(1.2)
        canvas.line(35, 115, w - 35, 115)
        canvas.setFillColor(HexColor("#1b5e20"))
        canvas.setFont(font_name, 9)
        canvas.drawCentredString(w / 2, 96, _safe_ar(f"🤲 {DUA_SHORT} 🤲"))
        canvas.setFillColor(HexColor("#444444"))
        canvas.drawCentredString(
            w / 2,
            78,
            _safe_ar(f"صفحة {doc.page} | {APP_NAME} v{APP_VERSION} © 2026"),
        )
        canvas.restoreState()

    def _add_references_page(self, story: List[Any], animal_type: str, prod_type: str = ""):
        font_name = _get_font_name()
        story.append(PageBreak())
        title_style = ParagraphStyle(
            "ref_title", fontName=font_name, fontSize=15, alignment=TA_RIGHT, textColor=HexColor("#1b5e20"), spaceAfter=10
        )
        body_style = ParagraphStyle(
            "ref_body", fontName=font_name, fontSize=10.5, alignment=TA_RIGHT, textColor=HexColor("#1a1a1a"), leading=18, spaceAfter=6
        )
        story.append(Paragraph(_safe_ar("📚 المراجع العلمية والمعادلات المرجعية"), title_style))
        story.append(HRFlowable(width="100%", thickness=1.5, color=HexColor("#2e7d32")))
        story.append(Spacer(1, 8))

        refs = get_references(animal_type, prod_type)
        story.append(Paragraph(_safe_ar(f"المرجع الأساسي: {refs.get('primary', '—')}"), body_style))
        story.append(Paragraph(_safe_ar(f"الجدول المرجعي: {refs.get('table', '—')}"), body_style))

        eqs = get_reference_equations(animal_type, prod_type)
        for k, v in eqs.items():
            if k in ("source", "example"):
                continue
            story.append(Paragraph(_safe_ar(f"• {k}: {v}"), body_style))

        _append_pdf_stamp_and_photo_block(story, font_name, SUPERVISOR, SUPERVISOR_TITLE)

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
        if not REPORTLAB_AVAILABLE:
            return None
        try:
            font_name = _get_font_name()
            buf = io.BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=110, bottomMargin=130)
            story: List[Any] = []

            h_style = ParagraphStyle(
                "rep_h", fontName=font_name, fontSize=16, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), spaceAfter=10
            )
            story.append(Paragraph(_safe_ar(f"تقرير تركيبة علفية — {animal_type} ({breed})"), h_style))

            meta = [
                [_safe_ar("الحيوان / الحالة"), _safe_ar(f"{animal_type} — {breed}")],
                [_safe_ar("أساس البروتين"), _safe_ar(protein_basis)],
                [_safe_ar("درجة الجودة"), f"{float(quality_score):.1f}%"],
                [_safe_ar("التكلفة للطن"), f"${float(cost):.2f} USD"],
                [_safe_ar("الجهة الطالبة"), _safe_ar(requester_name or "مستخدم المنصة")],
            ]
            t_meta = Table(meta, colWidths=[160, 330])
            t_meta.setStyle(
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
            story.append(t_meta)
            story.append(Spacer(1, 12))

            rows = [[_safe_ar("المكوّن العلفي"), _safe_ar("النسبة %"), _safe_ar("الوزن (كجم/طن)")]]
            for ing, pct in (formula or {}).items():
                p_f = float(pct or 0.0)
                rows.append([_safe_ar(ing), f"{p_f:.2f}%", f"{p_f * 10.0:.1f}"])

            t_ing = Table(rows, colWidths=[270, 110, 110])
            t_ing.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("BOX", (0, 0), (-1, -1), 1.2, HexColor("#2e7d32")),
                        ("INNERGRID", (0, 0), (-1, -1), 0.5, HexColor("#c8e6c9")),
                        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                        ("FONTNAME", (0, 0), (-1, -1), font_name),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            story.append(t_ing)

            if include_charts and requirement:
                actual = compute_formula_nutrients(formula)
                std = requirement_to_standard(requirement)
                bar_png = create_colorful_bar_chart(std, actual)
                if bar_png:
                    story.append(Spacer(1, 10))
                    story.append(RLImage(io.BytesIO(bar_png), width=430, height=230))

            _append_pdf_stamp_and_photo_block(story, font_name, SUPERVISOR, SUPERVISOR_TITLE)
            self._add_references_page(story, animal_type, breed)
            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buf.seek(0)
            return buf.getvalue()
        except Exception:
            return None

    def generate_ocr_report(
        self, ingredients: Dict[str, float], nutrients: Dict[str, float], raw_text: str = ""
    ) -> Optional[bytes]:
        if not REPORTLAB_AVAILABLE:
            return None
        try:
            font_name = _get_font_name()
            buf = io.BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=110, bottomMargin=130)
            story: List[Any] = []
            h_style = ParagraphStyle(
                "ocr_h", fontName=font_name, fontSize=16, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), spaceAfter=10
            )
            story.append(Paragraph(_safe_ar("تقرير تحليل بطاقة مكونات (OCR)"), h_style))

            rows = [[_safe_ar("المادة المستخرجة"), _safe_ar("النسبة %")]]
            for k, v in (ingredients or {}).items():
                rows.append([_safe_ar(k), f"{float(v or 0.0):.2f}%"])
            tbl = Table(rows, colWidths=[340, 150])
            tbl.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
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
            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buf.seek(0)
            return buf.getvalue()
        except Exception:
            return None


pdf_gen = TaworPDFGenerator()


def generate_lab_pdf(result: Dict, ctx: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE or not result:
        return None
    try:
        font_name = _get_font_name()
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=110, bottomMargin=130)
        story: List[Any] = []
        h_style = ParagraphStyle(
            "lab_h", fontName=font_name, fontSize=16, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), spaceAfter=10
        )
        animal = (ctx or {}).get("animal", result.get("animal_type", "—"))
        prod = (ctx or {}).get("production", result.get("production_type", "—"))
        story.append(Paragraph(_safe_ar(f"تقرير مختبر التركيبات — {animal} ({prod})"), h_style))

        rows = [[_safe_ar("العنصر"), _safe_ar("المعيار"), _safe_ar("المحسوب"), _safe_ar("التقييم")]]
        for c in result.get("comparison") or []:
            rows.append(
                [
                    _safe_ar(c.get("العنصر", "")),
                    f"{float(c.get('المعيار', 0.0)):.2f}",
                    f"{float(c.get('المحسوب', 0.0)):.2f}",
                    _safe_ar(c.get("التقييم", "")),
                ]
            )
        tbl = Table(rows, colWidths=[180, 90, 90, 130])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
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
        pdf_gen._add_references_page(story, animal, prod)
        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buf.seek(0)
        return buf.getvalue()
    except Exception:
        return None


def generate_nlp_math_pdf(
    result: Dict, animal: str, prod: str, sel: List[str], ing_data: Dict, prices: Dict
) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE or not result:
        return None
    try:
        font_name = _get_font_name()
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=110, bottomMargin=130)
        story: List[Any] = []
        h_style = ParagraphStyle(
            "nlp_h", fontName=font_name, fontSize=16, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), spaceAfter=10
        )
        story.append(Paragraph(_safe_ar(f"تقرير التحسين غير الخطي (NLP) — {animal} ({prod})"), h_style))

        rows = [[_safe_ar("المكوّن"), _safe_ar("النسبة المثلى %")]]
        for k, v in (result.get("formula") or {}).items():
            rows.append([_safe_ar(k), f"{float(v or 0.0):.2f}%"])
        tbl = Table(rows, colWidths=[340, 150])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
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
        pdf_gen._add_references_page(story, animal, prod)
        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buf.seek(0)
        return buf.getvalue()
    except Exception:
        return None


def generate_milk_replacer_pdf(result: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE or not result:
        return None
    try:
        font_name = _get_font_name()
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=110, bottomMargin=130)
        story: List[Any] = []
        h_style = ParagraphStyle(
            "mr_h", fontName=font_name, fontSize=16, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), spaceAfter=10
        )
        animal = result.get("animal", "—")
        story.append(Paragraph(_safe_ar(f"تقرير تركيبة بديل الحليب — {animal}"), h_style))

        rows = [[_safe_ar("المكوّن"), _safe_ar("النسبة %"), _safe_ar("الكمية (كجم)")]]
        vol = float(result.get("volume_kg", 100.0) or 100.0)
        for k, v in (result.get("formula") or {}).items():
            pf = float(v or 0.0)
            rows.append([_safe_ar(k), f"{pf:.2f}%", f"{(pf * vol / 100.0):.2f}"])
        tbl = Table(rows, colWidths=[270, 110, 110])
        tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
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
        pdf_gen._add_references_page(story, "أبقار", "بديل حليب")
        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buf.seek(0)
        return buf.getvalue()
    except Exception:
        return None
# ═══════════════════════════════════════════════════════════════════════
# ✅ v11.11.0 — نظام الموافقة على PDF
# ═══════════════════════════════════════════════════════════════════════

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


# ═══ أزرار التواصل والاستشارة ═══


def render_consultation_buttons(key_suffix: str = ""):
    supervisor = _safe_sanitize(_get_global("SUPERVISOR", "عبدالقادر إسماعيل تاور"), 80)
    supervisor_title = _safe_sanitize(
        _get_global("SUPERVISOR_TITLE", "اختصاصي إنتاج حيواني وتغذية الحيوان"), 120
    )
    app_name = _safe_sanitize(_get_global("APP_NAME", "تاور نولجي"), 80)
    wa_raw = str(_get_global("WHATSAPP_NUMBER", "") or "")
    wa_clean = "".join(ch for ch in wa_raw if ch.isdigit())
    owner_email = _safe_sanitize(_get_global("OWNER_EMAIL", ""), 120)

    st.markdown(
        f"""
    <div style="background: linear-gradient(135deg, #fff3e0, #ffe0b2);
                padding: 20px; border-radius: 14px;
                border: 2px solid #e65100; margin: 15px 0;
                direction: rtl; text-align: right; unicode-bidi: embed;">
        <h4 style="color:#e65100; margin:0 0 12px 0;">
            🌾 للحصول على تركيبات علفية أكثر جودة
        </h4>
        <p style="color:#1a1a1a; margin:0 0 15px 0; font-size:1rem;">
            الرجاء الضغط على الزر أدناه للتواصل مع
            <b style="color:#c62828;">{supervisor}</b><br>
            <span style="color:#1565c0;">{supervisor_title}</span>
        </p>
    </div>
    """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    consult_msg = urllib.parse.quote(
        f"السلام عليكم {supervisor}،\nأرغب في استشارة حول تركيبة علفية.\nالمنصة: {app_name}"
    )

    with col1:
        if wa_clean:
            wa_url = f"https://wa.me/{wa_clean}?text={consult_msg}"
            st.markdown(
                f"""
            <a href="{wa_url}" target="_blank" rel="noopener noreferrer"
               style="display:block; padding:14px; background:#25d366;
                      color:white; text-decoration:none; border-radius:10px;
                      text-align:center; font-weight:700; font-size:1rem;
                      border:2px solid #128c7e;">
                📱 استشارة واتساب
            </a>
            """,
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
                + urllib.parse.quote(
                    f"السلام عليكم {supervisor}،\n\nأرغب في استشارة حول تركيبة علفية.\n\nجزاك الله خيراً"
                )
            )
            st.markdown(
                f"""
            <a href="{em_consult}"
               style="display:block; padding:14px; background:#1565c0;
                      color:white; text-decoration:none; border-radius:10px;
                      text-align:center; font-weight:700; font-size:1rem;
                      border:2px solid #0d47a1;">
                ✉️ استشارة بريد
            </a>
            """,
                unsafe_allow_html=True,
            )
        else:
            st.button("✉️ بريد غير متاح", disabled=True, use_container_width=True, key=f"em_dis_{key_suffix}")

    with col3:
        if wa_clean:
            st.markdown(
                f"""
            <a href="tel:+{wa_clean}"
               style="display:block; padding:14px; background:#c62828;
                      color:white; text-decoration:none; border-radius:10px;
                      text-align:center; font-weight:700; font-size:1rem;
                      border:2px solid #8e0000;">
                📞 اتصال مباشر
            </a>
            """,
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
    """عرض زر تحميل PDF مع نظام الموافقة"""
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

    resolved_user = _safe_sanitize(
        user_name or st.session_state.get("chat_username", "مستخدم"), 50
    ) or "مستخدم"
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
                if pdf_bytes and st.button(
                    "📤 إرسال ملف جديد للموافقة",
                    use_container_width=True,
                    key=f"pdf_req_reupload_{key_suffix}",
                ):
                    rid = create_pdf_request(resolved_user, user_role, pdf_bytes, clean_title, doc_context)
                    if rid.startswith("REQ_"):
                        st.success(f"✅ تم إرسال الطلب: {rid}")
                        st.rerun()
        elif status == "pending":
            st.warning(
                f"⏳ طلبك قيد المراجعة من المالك\n"
                f"رقم الطلب: `{existing['id']}`\n"
                f"تاريخ الطلب: {existing['created_at']}"
            )
            st.info("💡 سيتم إعلامك عند الموافقة. يمكنك أيضاً التواصل مباشرة مع المشرف")
        elif status == "rejected":
            reason = existing.get("rejection_reason") or "غير محدد"
            st.error(f"❌ تم رفض طلبك\nالسبب: {reason}")
            if pdf_bytes and st.button(
                "🔄 إعادة طلب الموافقة",
                use_container_width=True,
                key=f"pdf_req_retry_{key_suffix}",
            ):
                rid = create_pdf_request(resolved_user, user_role, pdf_bytes, clean_title, doc_context)
                if rid.startswith("REQ_"):
                    st.success(f"✅ تم إرسال طلب جديد: {rid}")
                    st.rerun()
                else:
                    st.error(f"❌ فشل إرسال الطلب: {rid}")
    else:
        st.info("🔒 تحميل PDF يتطلب موافقة المالك\nاضغط على الزر لطلب الموافقة")
        if pdf_bytes and st.button(
            "📤 طلب موافقة على تحميل PDF",
            type="primary",
            use_container_width=True,
            key=f"pdf_req_new_{key_suffix}",
        ):
            rid = create_pdf_request(resolved_user, user_role, pdf_bytes, clean_title, doc_context)
            if rid.startswith("REQ_"):
                st.success(f"✅ تم إرسال الطلب: {rid}\nسيتم المراجعة قريباً")
                st.rerun()
            else:
                st.error(f"❌ فشل الطلب: {rid}")

    st.markdown("---")
    render_consultation_buttons(key_suffix)


def render_pdf_requests_admin():
    """إدارة طلبات الموافقة — للمالك فقط"""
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
    tab1, tab2, tab3 = st.tabs(
        [
            f"⏳ قيد المراجعة ({len(pending)})",
            f"✅ موافق عليها ({len(approved)})",
            f"❌ مرفوضة ({len(rejected)})",
        ]
    )

    with tab1:
        if not pending:
            st.info("💡 لا توجد طلبات معلقة")
        else:
            for req in reversed(pending):
                req_id = req["id"]
                with st.expander(
                    f"📄 {req['doc_title']} — {req['user_name']} "
                    f"({req['user_role']}) — {req['created_at']}"
                ):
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
                        st.download_button(
                            "👁️ معاينة PDF",
                            pdf_preview,
                            file_name=f"{req_id}_preview.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                            key=f"preview_{req_id}",
                        )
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


# ═══════════════════════════════════════════════════════════════════════
# ✅ v11.11.0 — الفيديو التعريفي
# ═══════════════════════════════════════════════════════════════════════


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
                direction: rtl; text-align: right; unicode-bidi: embed;">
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


# ═══ الصور الحقيقية ═══
ANIMAL_IMAGES = {
    "أبقار": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/0c/Cow_female_black_white.jpg/1024px-Cow_female_black_white.jpg",
    "أغنام": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8a/Sheep_in_lesser_himalayas.JPG/1024px-Sheep_in_lesser_himalayas.JPG",
    "ماعز": "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b2/Goat_chewing_a_can_%28cropped%29.jpg/1024px-Goat_chewing_a_can_%28cropped%29.jpg",
    "إبل": "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4e/Camel_in_Dubai.jpg/1024px-Camel_in_Dubai.jpg",
    "خيول": "https://upload.wikimedia.org/wikipedia/commons/thumb/d/de/Nokota_Horses_cropped.jpg/1024px-Nokota_Horses_cropped.jpg",
    "دواجن": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1a/Hen_in_a_field.jpg/1024px-Hen_in_a_field.jpg",
    "أسماك": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1e/Tilapia_nilotica.jpg/1024px-Tilapia_nilotica.jpg",
    "أرانب": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3f/Oryctolagus_cuniculus_Tasmania_2.jpg/1024px-Oryctolagus_cuniculus_Tasmania_2.jpg",
    "سمان": "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8b/Coturnix_coturnix_%28aka%29.jpg/1024px-Coturnix_coturnix_%28aka%29.jpg",
    "عام": "https://upload.wikimedia.org/wikipedia/commons/thumb/0/0c/Cow_female_black_white.jpg/1024px-Cow_female_black_white.jpg",
}


@st.cache_data(ttl=3600)
def _load_first_existing_b64(paths_tuple) -> Optional[str]:
    for p in paths_tuple:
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
    return _load_first_existing_b64(("24027.jpg", "owner.jpg", "owner.png", "14686.jpg", "assets/owner.jpg"))


img_base64 = get_img_b64(_get_global("PHOTO_OPTIONS", ()))
owner_b64 = get_owner_photo()

# ═══════════════════════════════════════════════════════════════════════
# مربط الخيول + الحظائر
# ═══════════════════════════════════════════════════════════════════════

HORSE_STALL_SCIENCE = {
    "box_standard": {
        "width": 3.5,
        "length": 3.5,
        "area": 12.25,
        "name_ar": "مربط صندوقي قياسي",
        "usage": "حصان 500-600 كجم",
    },
    "box_large": {
        "width": 4.0,
        "length": 4.0,
        "area": 16.0,
        "name_ar": "مربط كبير",
        "usage": "حصان >600",
    },
    "box_foaling": {
        "width": 4.0,
        "length": 5.0,
        "area": 20.0,
        "name_ar": "مربط ولادة",
        "usage": "فرس حامل",
    },
    "box_pony": {
        "width": 3.0,
        "length": 3.0,
        "area": 9.0,
        "name_ar": "مربط بوني",
        "usage": "بوني",
    },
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


def calculate_horse_barn_scientific(
    num_horses: int, stall_type: str = "box_standard", include_service: bool = True
) -> Dict:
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
    cost_total = round(
        cost_structure
        + cost_roof
        + cost_stalls
        + cost_aisle_floor
        + cost_service
        + cost_ventilation
        + cost_lighting
        + cost_windows,
        0,
    )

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
    "دواجن_لاحم": {
        "name_ar": "دواجن لاحم",
        "area_per_head": 0.10,
        "feeder_cm_per_head": 5.0,
        "drinker_cm_per_head": 2.5,
        "height_m": 2.8,
        "width_m": 12.0,
        "ach_summer": 60,
        "ach_winter": 8,
        "vent_open_ratio": 0.20,
        "roof_type": "gable",
        "slope_pct": 20.0,
        "feeder_type": "خطية",
        "drinker_type": "حلمات",
        "aisle_m": 1.2,
        "central_aisle": True,
        "structure_type": "هيكل معدني",
        "roof_material": "ساندوتش",
        "wall_material": "ستائر",
        "floor_material": "خرسانة",
        "insulation_thickness_cm": 5.0,
        "ventilation_type": "نفق",
        "tunnel_fan_cfm": 12000,
        "tunnel_fan_hp": 1.5,
        "tunnel_fan_diameter_cm": 90,
        "side_fan_cfm": 5000,
        "side_fan_hp": 0.75,
        "cooling_pad_enabled": True,
        "cooling_pad_m2_per_1000cfm": 0.5,
        "lighting_lux": 30,
        "light_hours": 18,
        "water_per_head_L": 0.25,
    },
    "أبقار": {
        "name_ar": "أبقار",
        "area_per_head": 5.0,
        "feeder_cm_per_head": 70.0,
        "drinker_cm_per_head": 6.0,
        "height_m": 4.5,
        "width_m": 15.0,
        "ach_summer": 25,
        "ach_winter": 4,
        "vent_open_ratio": 0.35,
        "roof_type": "gable",
        "slope_pct": 20.0,
        "feeder_type": "وسطية",
        "drinker_type": "حوض",
        "aisle_m": 3.5,
        "central_aisle": True,
        "structure_type": "هيكل معدني ثقيل",
        "roof_material": "صاج",
        "wall_material": "شبك",
        "floor_material": "خرسانة",
        "insulation_thickness_cm": 3.0,
        "ventilation_type": "تقطيعي",
        "tunnel_fan_cfm": 20000,
        "tunnel_fan_hp": 2.0,
        "tunnel_fan_diameter_cm": 120,
        "side_fan_cfm": 8000,
        "side_fan_hp": 1.0,
        "cooling_pad_enabled": False,
        "cooling_pad_m2_per_1000cfm": 0.4,
        "lighting_lux": 200,
        "light_hours": 16,
        "water_per_head_L": 80,
    },
    "أغنام": {
        "name_ar": "أغنام",
        "area_per_head": 1.5,
        "feeder_cm_per_head": 35.0,
        "drinker_cm_per_head": 4.0,
        "height_m": 3.5,
        "width_m": 10.0,
        "ach_summer": 30,
        "ach_winter": 5,
        "vent_open_ratio": 0.30,
        "roof_type": "gable",
        "slope_pct": 25.0,
        "feeder_type": "خرسانية",
        "drinker_type": "حوض",
        "aisle_m": 2.0,
        "central_aisle": True,
        "structure_type": "هيكل معدني",
        "roof_material": "صاج",
        "wall_material": "شبك",
        "floor_material": "خرسانة",
        "insulation_thickness_cm": 2.5,
        "ventilation_type": "طبيعي",
        "tunnel_fan_cfm": 14000,
        "tunnel_fan_hp": 1.5,
        "tunnel_fan_diameter_cm": 90,
        "side_fan_cfm": 6000,
        "side_fan_hp": 1.0,
        "cooling_pad_enabled": False,
        "cooling_pad_m2_per_1000cfm": 0.3,
        "lighting_lux": 100,
        "light_hours": 14,
        "water_per_head_L": 6,
    },
    "إبل": {
        "name_ar": "إبل",
        "area_per_head": 10.0,
        "feeder_cm_per_head": 100.0,
        "drinker_cm_per_head": 8.0,
        "height_m": 4.5,
        "width_m": 15.0,
        "ach_summer": 20,
        "ach_winter": 4,
        "vent_open_ratio": 0.40,
        "roof_type": "gable",
        "slope_pct": 20.0,
        "feeder_type": "مرتفعة",
        "drinker_type": "حوض كبير",
        "aisle_m": 4.0,
        "central_aisle": True,
        "structure_type": "هيكل ثقيل",
        "roof_material": "صاج",
        "wall_material": "شبك",
        "floor_material": "رمل",
        "insulation_thickness_cm": 3.0,
        "ventilation_type": "طبيعي",
        "tunnel_fan_cfm": 20000,
        "tunnel_fan_hp": 2.0,
        "tunnel_fan_diameter_cm": 120,
        "side_fan_cfm": 8000,
        "side_fan_hp": 1.0,
        "cooling_pad_enabled": True,
        "cooling_pad_m2_per_1000cfm": 0.4,
        "lighting_lux": 100,
        "light_hours": 12,
        "water_per_head_L": 50,
    },
    "سمان": {
        "name_ar": "سمان",
        "area_per_head": 0.025,
        "feeder_cm_per_head": 2.0,
        "drinker_cm_per_head": 1.0,
        "height_m": 2.0,
        "width_m": 6.0,
        "ach_summer": 50,
        "ach_winter": 8,
        "vent_open_ratio": 0.25,
        "roof_type": "mono",
        "slope_pct": 15.0,
        "feeder_type": "خطية",
        "drinker_type": "حلمات",
        "aisle_m": 0.8,
        "central_aisle": False,
        "structure_type": "خفيف",
        "roof_material": "ساندوبانل",
        "wall_material": "شبك",
        "floor_material": "بطاريات",
        "insulation_thickness_cm": 4.0,
        "ventilation_type": "نفق",
        "tunnel_fan_cfm": 10000,
        "tunnel_fan_hp": 1.0,
        "tunnel_fan_diameter_cm": 60,
        "side_fan_cfm": 4000,
        "side_fan_hp": 0.75,
        "cooling_pad_enabled": True,
        "cooling_pad_m2_per_1000cfm": 0.5,
        "lighting_lux": 20,
        "light_hours": 16,
        "water_per_head_L": 0.06,
    },
    "أرانب": {
        "name_ar": "أرانب",
        "area_per_head": 0.30,
        "feeder_cm_per_head": 8.0,
        "drinker_cm_per_head": 2.0,
        "height_m": 2.5,
        "width_m": 8.0,
        "ach_summer": 40,
        "ach_winter": 6,
        "vent_open_ratio": 0.25,
        "roof_type": "gable",
        "slope_pct": 20.0,
        "feeder_type": "معدنية",
        "drinker_type": "نبل",
        "aisle_m": 1.2,
        "central_aisle": True,
        "structure_type": "خفيف",
        "roof_material": "ساندوتش",
        "wall_material": "شبك",
        "floor_material": "بطاريات",
        "insulation_thickness_cm": 3.0,
        "ventilation_type": "نفق",
        "tunnel_fan_cfm": 8000,
        "tunnel_fan_hp": 0.75,
        "tunnel_fan_diameter_cm": 60,
        "side_fan_cfm": 3000,
        "side_fan_hp": 0.5,
        "cooling_pad_enabled": True,
        "cooling_pad_m2_per_1000cfm": 0.4,
        "lighting_lux": 30,
        "light_hours": 16,
        "water_per_head_L": 0.35,
    },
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
    cost_total = round(
        cost_structure
        + cost_roof
        + cost_walls
        + cost_floor
        + cost_fans
        + cost_cooling
        + cost_lighting
        + cost_feeders
        + cost_drinkers,
        0,
    )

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
    """3D مع إسطبلات خيول محسّنة"""
    if not PLOTLY_AVAILABLE or not isinstance(dims, dict):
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
                name="الأرضية",
                hoverinfo="skip",
            )
        )

        for xp in [0, L]:
            fig.add_trace(
                go.Mesh3d(
                    x=[xp] * 4,
                    y=[0, W, W, 0],
                    z=[0, 0, H, H],
                    i=[0, 0],
                    j=[1, 2],
                    k=[2, 3],
                    color="#a1887f",
                    opacity=0.3,
                    showlegend=False,
                    hoverinfo="skip",
                )
            )
        for yp in [0, W]:
            fig.add_trace(
                go.Mesh3d(
                    x=[0, L, L, 0],
                    y=[yp] * 4,
                    z=[0, 0, H, H],
                    i=[0, 0],
                    j=[1, 2],
                    k=[2, 3],
                    color="#a1887f",
                    opacity=0.3,
                    showlegend=False,
                    hoverinfo="skip",
                )
            )

        if dims.get("roof_type") == "gable":
            fig.add_trace(
                go.Mesh3d(
                    x=[0, L, L, 0],
                    y=[0, 0, W / 2, W / 2],
                    z=[H, H, RH, RH],
                    i=[0, 0],
                    j=[1, 2],
                    k=[2, 3],
                    color="#8d6e63",
                    opacity=0.55,
                    name="السقف",
                    hoverinfo="skip",
                )
            )
            fig.add_trace(
                go.Mesh3d(
                    x=[0, L, L, 0],
                    y=[W / 2, W / 2, W, W],
                    z=[RH, RH, H, H],
                    i=[0, 0],
                    j=[1, 2],
                    k=[2, 3],
                    color="#8d6e63",
                    opacity=0.55,
                    showlegend=False,
                    hoverinfo="skip",
                )
            )

        fan_count = int(dims.get("tunnel_fans_count", 0) or 0)
        for i in range(min(fan_count, 20)):
            xc = L - 0.05
            yc = (i + 0.5) * (W / max(fan_count, 1))
            fig.add_trace(
                go.Scatter3d(
                    x=[xc],
                    y=[yc],
                    z=[H * 0.5],
                    mode="markers+text",
                    marker=dict(size=15, color="#1976d2", symbol="circle"),
                    text=[f"م{i+1}"],
                    textposition="middle center",
                    textfont=dict(size=8, color="white"),
                    name="مروحة" if i == 0 else None,
                    showlegend=(i == 0),
                )
            )

        side_count = int(dims.get("side_fans_count", 0) or 0)
        for i in range(min(side_count, 20)):
            xc = (i + 0.5) * (L / max(side_count, 1))
            fig.add_trace(
                go.Scatter3d(
                    x=[xc],
                    y=[0.1],
                    z=[H * 0.7],
                    mode="markers",
                    marker=dict(size=10, color="#00897b", symbol="diamond"),
                    name="مروحة جانبية" if i == 0 else None,
                    showlegend=(i == 0),
                )
            )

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
            fig.add_trace(
                go.Mesh3d(
                    x=xv,
                    y=yv,
                    z=zv,
                    i=ii,
                    j=ji,
                    k=ki,
                    color="#ff8f00",
                    opacity=0.9,
                    name="معلف" if idx == 0 else None,
                    showlegend=(idx == 0),
                    hoverinfo="skip",
                )
            )

        nd = int(dims.get("drinkers_count", 0) or 0)
        for i in range(min(nd, 20)):
            xc = (i + 0.5) * (L / max(nd, 1))
            yc = W - aisle - 0.5 if dims.get("central_aisle", True) else W - 1.5
            fig.add_trace(
                go.Scatter3d(
                    x=[xc],
                    y=[min(max(yc, 0.2), W - 0.2)],
                    z=[0.4],
                    mode="markers+text",
                    marker=dict(size=10, color="#1976d2", symbol="diamond"),
                    text=[f"م{i+1}"],
                    textposition="top center",
                    textfont=dict(size=8, color="#0d47a1"),
                    name="سقاية" if i == 0 else None,
                    showlegend=(i == 0),
                )
            )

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
                fig.add_trace(
                    go.Scatter3d(
                        x=ax_,
                        y=ay_,
                        z=az_,
                        mode="markers",
                        marker=dict(size=2.5, color="#1b5e20", opacity=0.7),
                        name=f"حيوانات ({count})",
                    )
                )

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

                    fig.add_trace(
                        go.Mesh3d(
                            x=[x_offset, x_offset + 0.5, x_offset + 0.5, x_offset],
                            y=[y_front] * 4,
                            z=[0, 0, wall_h, wall_h],
                            i=[0, 0],
                            j=[1, 2],
                            k=[2, 3],
                            color="#8d6e63",
                            opacity=0.6,
                            showlegend=False,
                            hoverinfo="skip",
                        )
                    )
                    fig.add_trace(
                        go.Mesh3d(
                            x=[
                                x_offset + stall_w - 0.5,
                                x_offset + stall_w,
                                x_offset + stall_w,
                                x_offset + stall_w - 0.5,
                            ],
                            y=[y_front] * 4,
                            z=[0, 0, wall_h, wall_h],
                            i=[0, 0],
                            j=[1, 2],
                            k=[2, 3],
                            color="#8d6e63",
                            opacity=0.6,
                            showlegend=False,
                            hoverinfo="skip",
                        )
                    )
                    fig.add_trace(
                        go.Mesh3d(
                            x=[x_offset, x_offset + stall_w, x_offset + stall_w, x_offset],
                            y=[y_front] * 4,
                            z=[H * 0.6, H * 0.6, wall_h, wall_h],
                            i=[0, 0],
                            j=[1, 2],
                            k=[2, 3],
                            color="#8d6e63",
                            opacity=0.5,
                            showlegend=False,
                            hoverinfo="skip",
                        )
                    )
                    x_right = x_offset + stall_w
                    fig.add_trace(
                        go.Mesh3d(
                            x=[x_right] * 4,
                            y=[y_offset, y_offset + stall_l, y_offset + stall_l, y_offset],
                            z=[0, 0, wall_h, wall_h],
                            i=[0, 0],
                            j=[1, 2],
                            k=[2, 3],
                            color="#6d4c41",
                            opacity=0.55,
                            showlegend=False,
                            hoverinfo="skip",
                        )
                    )
                    y_back = y_offset + stall_l if row == 0 else y_offset
                    fig.add_trace(
                        go.Mesh3d(
                            x=[x_offset, x_offset + stall_w, x_offset + stall_w, x_offset],
                            y=[y_back] * 4,
                            z=[0, 0, wall_h, wall_h],
                            i=[0, 0],
                            j=[1, 2],
                            k=[2, 3],
                            color="#6d4c41",
                            opacity=0.55,
                            showlegend=False,
                            hoverinfo="skip",
                        )
                    )
                    fig.add_trace(
                        go.Mesh3d(
                            x=[x_offset, x_offset + stall_w, x_offset + stall_w, x_offset],
                            y=[y_offset, y_offset, y_offset + stall_l, y_offset + stall_l],
                            z=[0.05, 0.05, 0.05, 0.05],
                            i=[0, 0],
                            j=[1, 2],
                            k=[2, 3],
                            color="#ffd54f",
                            opacity=0.5,
                            showlegend=False,
                            hoverinfo="skip",
                        )
                    )
                    horse_cx = x_offset + stall_w / 2.0
                    horse_cy = y_offset + stall_l / 2.0
                    fig.add_trace(
                        go.Scatter3d(
                            x=[horse_cx],
                            y=[horse_cy],
                            z=[0.7],
                            mode="markers",
                            marker=dict(
                                size=22,
                                color="#5d4037",
                                symbol="square",
                                line=dict(color="#3e2723", width=2),
                            ),
                            name="حصان" if row == 0 and col == 0 else None,
                            showlegend=(row == 0 and col == 0),
                            hovertemplate=f"حصان {stall_num}<extra></extra>",
                        )
                    )
                    fig.add_trace(
                        go.Scatter3d(
                            x=[horse_cx + 0.3],
                            y=[horse_cy],
                            z=[1.0],
                            mode="markers",
                            marker=dict(size=12, color="#4e342e", symbol="circle"),
                            showlegend=False,
                            hoverinfo="skip",
                        )
                    )
                    feed_x = x_offset + stall_w * 0.3
                    y_feed_1 = y_back - 0.2 if row == 0 else y_back + 0.2
                    y_feed_2 = y_back - 0.5 if row == 0 else y_back + 0.5
                    fig.add_trace(
                        go.Mesh3d(
                            x=[feed_x, feed_x + 0.4, feed_x + 0.4, feed_x],
                            y=[y_feed_1, y_feed_1, y_feed_2, y_feed_2],
                            z=[0, 0, 0.5, 0.5],
                            i=[0, 0],
                            j=[1, 2],
                            k=[2, 3],
                            color="#66bb6a",
                            opacity=0.85,
                            showlegend=False,
                            hoverinfo="skip",
                        )
                    )
                    water_x = x_offset + stall_w * 0.7
                    fig.add_trace(
                        go.Scatter3d(
                            x=[water_x],
                            y=[y_back - 0.3 if row == 0 else y_back + 0.3],
                            z=[0.3],
                            mode="markers",
                            marker=dict(
                                size=12,
                                color="#1976d2",
                                symbol="circle",
                                line=dict(color="#0d47a1", width=1.5),
                            ),
                            showlegend=False,
                            hoverinfo="skip",
                        )
                    )
                    fig.add_trace(
                        go.Scatter3d(
                            x=[x_offset + stall_w / 2.0],
                            y=[y_front],
                            z=[wall_h + 0.3],
                            mode="text",
                            text=[f"🐎 {stall_num}"],
                            textfont=dict(size=11, color="#c62828"),
                            showlegend=False,
                        )
                    )

        fig.update_layout(
            title=dict(
                text=f"🏗️ {std.get('name_ar', 'حظيرة')} — {count} | {L:.1f}×{W:.1f}×{RH:.1f} م",
                font=dict(size=13, color="#1b5e20"),
                x=0.5,
            ),
            scene=dict(
                xaxis=dict(title="الطول", range=[-0.5, L + 0.5]),
                yaxis=dict(title="العرض", range=[-0.5, W + 0.5]),
                zaxis=dict(title="الارتفاع", range=[0, RH + 0.5]),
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
        supervisor = _get_global("SUPERVISOR", "عبدالقادر إسماعيل تاور")
        supervisor_title = _get_global(
            "SUPERVISOR_TITLE", "اختصاصي إنتاج حيواني وتغذية الحيوان"
        )

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=A4,
            rightMargin=40,
            leftMargin=40,
            topMargin=115,
            bottomMargin=145,
        )
        story = []

        def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(
                _safe_ar(text),
                ParagraphStyle(
                    "barn_p",
                    fontName=font_name,
                    fontSize=size,
                    alignment=align,
                    textColor=HexColor(color),
                    spaceAfter=6,
                    leading=size * 1.6,
                ),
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


import html
import time as _time
import traceback
import urllib.parse
from datetime import datetime
from typing import Dict, Optional

import pandas as pd
import streamlit as st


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


# ═══════════════════════════════════════════════════════════════════════
# الجلسة
# ═══════════════════════════════════════════════════════════════════════

_APP_NAME = _g("APP_NAME", "تاور نولجي")
_DUA_SHORT = _g("DUA_SHORT", "اللهم بارك لنا فيما رزقتنا")
_DUA_QURAN = _g("DUA_QURAN", "")
_DUA_VISITOR = _g("DUA_VISITOR", "")
_SUPERVISOR = _g("SUPERVISOR", "عبدالقادر إسماعيل تاور")
_SUPERVISOR_TITLE = _g("SUPERVISOR_TITLE", "اختصاصي إنتاج حيواني وتغذية الحيوان")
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
    "last_activity": _time.time(),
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
                st.session_state["inventory"][ing] = {
                    "quantity": 25.0,
                    "min_threshold": 5.0,
                    "unit": "طن",
                }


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
            f'<a href="{wa}" target="_blank" rel="noopener noreferrer" '
            f'style="display:block; padding:12px; background:#25d366; '
            f'color:#ffffff !important; text-decoration:none; border-radius:10px; '
            f'text-align:center; font-weight:700;">📱 واتساب</a>',
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f'<a href="{em}" '
            f'style="display:block; padding:12px; background:#1565c0; '
            f'color:#ffffff !important; text-decoration:none; border-radius:10px; '
            f'text-align:center; font-weight:700;">✉️ بريد</a>',
            unsafe_allow_html=True,
        )


# ═══════════════════════════════════════════════════════════════════════
# CSS
# ═══════════════════════════════════════════════════════════════════════

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&family=Amiri:wght@400;700&display=swap');
html, body, [data-testid="stAppViewContainer"] {
    font-family: 'Cairo', 'Amiri', sans-serif;
    background: linear-gradient(135deg, #f1f8e9, #e8f5e9);
    color: #1a1a1a;
    direction: rtl;
    unicode-bidi: embed;
}
[data-testid="stMarkdownContainer"], .stMarkdown, p, h1, h2, h3, h4, h5, h6, label {
    direction: rtl;
    text-align: right;
    unicode-bidi: embed;
}
.main-box {
    background: rgba(255,255,255,0.96);
    padding: 32px;
    border-radius: 22px;
    box-shadow: 0 15px 45px rgba(0,0,0,0.12);
    margin-bottom: 70px;
    border: 1px solid rgba(212,175,55,0.25);
    direction: rtl;
    unicode-bidi: embed;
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
.dua-main-box h3 { color: #d4af37 !important; font-size: 1.9rem; font-weight: 900; text-align: center !important; }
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
    text-align: center !important;
}
.visitor-dua-banner {
    background: linear-gradient(135deg, #fff8e1, #ffe082);
    padding: 20px 28px;
    border-radius: 16px;
    border: 3px solid #d4af37;
    margin: 22px 0;
    direction: rtl;
    text-align: center !important;
    color: #4e342e !important;
}
.dua-fixed-banner {
    position: fixed;
    bottom: 0; left: 0; right: 0;
    background: linear-gradient(90deg, #0d3011, #1b5e20, #2e7d32);
    color: #ffeb3b !important;
    padding: 12px 20px;
    z-index: 9998;
    text-align: center !important;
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

# ═══════════════════════════════════════════════════════════════════════
# صورة المالك (حق الملكية)
# ═══════════════════════════════════════════════════════════════════════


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
            return loader(("24027.jpg", "owner.jpg", "owner.png", "14686.jpg", "assets/owner.jpg"))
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
            👨‍🔬 {_SUPERVISOR}
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

# ═══════════════════════════════════════════════════════════════════════
# بوابة الدخول
# ═══════════════════════════════════════════════════════════════════════

_now_check = _time.time()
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

    st.markdown(
        '<div class="main-box" style="max-width:980px; margin:30px auto; direction:rtl;">',
        unsafe_allow_html=True,
    )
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
            st.markdown(
                f'<img src="data:image/jpeg;base64,{_owner_b64}" class="profile-img-style">',
                unsafe_allow_html=True,
            )
        elif _img_base64:
            st.markdown(
                f'<img src="data:image/jpeg;base64,{_img_base64}" class="profile-img-style">',
                unsafe_allow_html=True,
            )
    with col_title:
        st.markdown(
            f"<h2 style='color:#2E7D32; text-align:right;'>🌾 {html.escape(str(_APP_NAME))}</h2>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<p style='color:#1565C0; text-align:right; font-size:1.1rem;'>{html.escape(str(_APP_TAGLINE))}</p>",
            unsafe_allow_html=True,
        )
        st.markdown(
            f"<h4 style='color:#c62828; text-align:right;'>{html.escape(str(_SUPERVISOR))} — {html.escape(str(_SUPERVISOR_TITLE))}</h4>",
            unsafe_allow_html=True,
        )

    st.markdown(
        "<h3 style='text-align:center; color:#1b5e20; margin-top:20px;'>🔐 اختر بوابتك</h3>",
        unsafe_allow_html=True,
    )
    col_owner, col_spec, col_guest = st.columns(3)

    with col_owner:
        st.markdown(
            """<div style="background:linear-gradient(135deg,#e8f5e9,#c8e6c9);
            padding:16px; border-radius:12px; border:2px solid #2e7d32;
            text-align:center; min-height:140px;">
            <h4 style="color:#1b5e20; margin:0; text-align:center;">👑 المالك</h4>
            <p style="font-size:0.82rem; text-align:center;">إدارة كاملة + موافقة PDF</p></div>""",
            unsafe_allow_html=True,
        )
        lock_until = float(st.session_state.get("owner_lock_until", 0.0) or 0.0)
        now_ts = _time.time()
        if lock_until > now_ts:
            rem_sec = int(lock_until - now_ts) + 1
            st.warning(f"🔒 تم قفل محاولات الدخول مؤقتاً. أعد المحاولة بعد {rem_sec} ثانية.")
        else:
            oc = st.text_input("كود المالك:", type="password", key="oc_v1111")
            if st.button("👑 دخول", type="primary", use_container_width=True, key="b_owner_v1111"):
                if _verify_owner_access(oc):
                    st.session_state.update({
                        "approved": True,
                        "user_role": "owner",
                        "owner_attempts": 0,
                        "owner_lock_until": 0.0,
                    })
                    st.rerun()
                else:
                    attempts = int(st.session_state.get("owner_attempts", 0) or 0) + 1
                    st.session_state["owner_attempts"] = attempts
                    if attempts >= 5:
                        st.session_state["owner_lock_until"] = _time.time() + 60.0
                        st.session_state["owner_attempts"] = 0
                        st.error("❌ تجاوزت الحد المسموح (5 محاولات). تم القفل لمدة 60 ثانية.")
                    else:
                        st.error(f"❌ كود غير صحيح (المحاولة {attempts} من 5)")

    with col_spec:
        st.markdown(
            """<div style="background:linear-gradient(135deg,#e3f2fd,#bbdefb);
            padding:16px; border-radius:12px; border:2px solid #1565c0;
            text-align:center; min-height:140px;">
            <h4 style="color:#0d47a1; margin:0; text-align:center;">🔬 مختص</h4>
            <p style="font-size:0.82rem; text-align:center;">دخول مباشر (PDF بموافقة)</p></div>""",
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
            <h4 style="color:#e65100; margin:0; text-align:center;">👥 زائر</h4>
            <p style="font-size:0.82rem; text-align:center;">مجاني (PDF بموافقة)</p></div>""",
            unsafe_allow_html=True,
        )
        if st.button("👥 دخول كزائر", use_container_width=True, key="b_guest_v1111"):
            st.session_state.update({"approved": True, "user_role": "guest"})
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()
# ═══════════════════════════════════════════════════════════════════════
# الواجهة الرئيسية
# ═══════════════════════════════════════════════════════════════════════

role = st.session_state.get("user_role", "guest")
role_ar = {"owner": "👑 المالك", "specialist": "🔬 مختص", "guest": "👥 زائر"}.get(role, "👥 زائر")

st.markdown('<div class="main-box" style="direction:rtl;">', unsafe_allow_html=True)

h1, h2 = st.columns([0.8, 0.2])
with h1:
    st.markdown(f"# 🌾 {html.escape(str(_APP_NAME))}")
    st.caption(
        f"الدور: **{role_ar}** • {html.escape(str(_SUPERVISOR))} — {html.escape(str(_SUPERVISOR_TITLE))}"
    )
with h2:
    if st.button("🚪 خروج", use_container_width=True, key="logout_v1111"):
        for key in list(st.session_state.keys()):
            if key not in ("_chat_rooms_cache", "_studio_cache"):
                del st.session_state[key]
        st.rerun()

if role == "guest" and _DUA_VISITOR:
    st.markdown(
        f'<div class="visitor-dua-banner">🤲 {html.escape(str(_DUA_VISITOR))}</div>',
        unsafe_allow_html=True,
    )

# التبويبات حسب الصلاحية
if role == "owner":
    tabs = st.tabs(
        [
            "🧪 مختبر",
            "🧮 حاسبة",
            "🧬 نمذجة",
            "🤖 NLP",
            "🌰 زيوت",
            "🍼 بدائل حليب",
            "📸 OCR",
            "🏗️ حظائر 3D",
            "📊 جدوى",
            "🏭 مزارع",
            "📋 طلبات PDF",
            "📦 مخزون",
            "📜 سجل",
            "💬 تواصل",
            "🎬 استديو",
            "📚 مراجع",
            "📖 دليل",
        ]
    )
elif role == "specialist":
    tabs = st.tabs(
        [
            "🧪 مختبر",
            "🧮 حاسبة",
            "🧬 نمذجة",
            "🤖 NLP",
            "🌰 زيوت",
            "🍼 بدائل حليب",
            "📸 OCR",
            "🏗️ حظائر 3D",
            "📊 جدوى",
            "💬 تواصل",
            "🎬 استديو",
            "📚 مراجع",
            "📖 دليل",
        ]
    )
else:
    tabs = st.tabs(
        [
            "🧮 حاسبة",
            "🧬 نمذجة",
            "🤖 NLP",
            "🌰 زيوت",
            "🍼 بدائل حليب",
            "📸 OCR",
            "🏗️ حظائر 3D",
            "📊 جدوى",
            "💬 تواصل",
            "🎬 استديو",
            "📚 مراجع",
            "📖 دليل",
        ]
    )

# ─── مختبر ───
if role in ("owner", "specialist"):
    with tabs[0]:
        st.markdown('<div class="section-title">🧪 مختبر التركيبات</div>', unsafe_allow_html=True)
        lc1, lc2 = st.columns(2)
        with lc1:
            l_animal = st.selectbox(
                "الحيوان:",
                ["أبقار", "أغنام", "ماعز", "إبل", "خيول", "دواجن", "سمان", "أسماك", "أرانب"],
                key="l_a_v1111",
            )
        with lc2:
            prod_opts = {
                "أبقار": ["حليب_عالي", "حليب_متوسط", "تسمين_مكثف", "صيانة"],
                "أغنام": ["تسمين_مكثف", "مرضعات", "حامل_أخير", "صيانة"],
                "ماعز": ["حلابة_عالي", "حلابة_متوسط", "تسمين_جديان", "صيانة"],
                "إبل": ["حليب", "تسمين", "سباق", "صيانة"],
                "خيول": ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار", "صيانة"],
                "دواجن": ["بادي", "نامي", "ناهي", "بياض"],
                "سمان": ["تسمين", "بياض"],
                "أسماك": ["بادئ", "نمو", "تسمين"],
                "أرانب": ["تسمين", "حليب", "صيانة"],
            }
            l_prod = st.selectbox("المرحلة:", prod_opts.get(l_animal, ["صيانة"]), key="l_p_v1111")

        l_text = st.text_area(
            "أدخل المكونات والنسب (%):",
            "ذرة صفراء 55\nكسب فول صويا 44% 25\nنخالة قمح (ردة) 15\nالحجر الجيري 2.5\nفوسفات ثنائي الكالسيوم 1.5\nملح الطعام 0.5\nبريمكس مجترات 0.5",
            height=150,
            key="l_t_v1111",
        )

        if st.button("🔬 تحليل", type="primary", use_container_width=True, key="l_run_v1111"):
            parsed = _call_if_exists("_parse_ingredients_from_text", l_text, default={})
            res = _call_if_exists("analyze_existing_formula", parsed, l_animal, l_prod, default={"success": False})
            if res and res.get("success"):
                st.session_state["lab_result"] = res
                st.session_state["lab_context"] = {"animal": l_animal, "production": l_prod}
                st.session_state["active_formula"] = res.get("formula", {})
            else:
                st.error(f"❌ {(res or {}).get('message', 'تعذر تحليل التركيبة')}")

        l_res = st.session_state.get("lab_result")
        l_ctx = st.session_state.get("lab_context") or {"animal": l_animal, "production": l_prod}
        if l_res and l_res.get("success"):
            q_val = float(l_res.get("quality_score", 0.0) or 0.0)
            c_val = float(l_res.get("cost_per_ton", 0.0) or 0.0)
            m1, m2, m3 = st.columns(3)
            m1.metric("الجودة", f"{q_val:.1f}%")
            m2.metric("التكلفة", f"${c_val:.2f}/طن")
            m3.metric("Ca:P", f"{float(l_res.get('ca_p_ratio', 0.0) or 0.0):.2f}")

            if l_res.get("comparison"):
                st.dataframe(pd.DataFrame(l_res["comparison"]), use_container_width=True, hide_index=True)

            g1, g2 = st.columns(2)
            with g1:
                _render_chart_image(_call_if_exists("create_gauge_chart", q_val), "مؤشر الجودة")
            with g2:
                _render_chart_image(
                    _call_if_exists(
                        "create_ca_p_ratio_chart",
                        (l_res.get("actual") or {}).get("Ca", 0.0),
                        (l_res.get("actual") or {}).get("P", 0.0),
                    ),
                    "نسبة Ca:P",
                )

            pdf_b = _call_if_exists("generate_lab_pdf", l_res, l_ctx, default=b"")
            _call_if_exists(
                "render_pdf_download_with_approval",
                pdf_b,
                f"lab_{l_ctx.get('animal', 'feed')}.pdf",
                f"مختبر {l_ctx.get('animal', '')} - {l_ctx.get('production', '')}",
                role,
                _safe_username(),
                l_ctx,
                "lab",
            )
            render_share_buttons(l_res.get("formula", {}), l_ctx.get("animal", ""), q_val, c_val, "lab")

# ─── حاسبة الزائر ───
guest_idx = 0 if role == "guest" else 1
with tabs[guest_idx]:
    st.markdown('<div class="section-title">🧮 حاسبة الزائر</div>', unsafe_allow_html=True)
    vc1, vc2, vc3 = st.columns(3)
    with vc1:
        v_animal = st.selectbox(
            "الحيوان:",
            ["أبقار", "أغنام", "ماعز", "إبل", "خيول", "دواجن", "سمان", "أسماك", "أرانب"],
            key="v_a_v1111",
        )
    with vc2:
        v_prod_map = {
            "أبقار": ["حليب_عالي", "حليب_متوسط", "تسمين_مكثف", "صيانة"],
            "أغنام": ["تسمين_مكثف", "مرضعات", "حامل_أخير", "صيانة"],
            "ماعز": ["حلابة_عالي", "حلابة_متوسط", "تسمين_جديان", "صيانة"],
            "إبل": ["حليب", "تسمين", "سباق", "صيانة"],
            "خيول": ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار", "صيانة"],
            "دواجن": ["بادي", "نامي", "ناهي", "بياض"],
            "سمان": ["تسمين", "بياض"],
            "أسماك": ["بادئ", "نمو", "تسمين"],
            "أرانب": ["تسمين", "حليب", "صيانة"],
        }
        v_prod = st.selectbox("المرحلة:", v_prod_map.get(v_animal, ["صيانة"]), key="v_p_v1111")
    with vc3:
        v_basis = st.selectbox("الأساس:", ["DP", "CP"], key="v_b_v1111")

    v_lookup = _call_if_exists("_get_ingredient_lookup", default={}) or {}
    all_names = list(v_lookup.keys())
    defaults = _call_if_exists("get_default_selections", v_animal, v_prod, None, default=all_names[:6]) or []
    v_sel = st.multiselect("المكونات:", all_names, default=[x for x in defaults if x in all_names], key="v_sel_v1111")

    v_prices = {i: float((v_lookup.get(i) or {}).get("price", 300.0)) for i in v_sel}
    req_fn_map = {
        "أبقار": lambda: get_cattle_requirements(v_prod),
        "أغنام": lambda: get_sheep_requirements(v_prod),
        "ماعز": lambda: get_goat_requirements(v_prod),
        "إبل": lambda: get_camel_requirements(v_prod),
        "خيول": lambda: get_horse_requirements(v_prod),
        "دواجن": lambda: get_poultry_requirements(v_prod, 2),
        "سمان": lambda: get_quail_requirements(v_prod, 2),
        "أسماك": lambda: get_fish_requirements("البلطي النيلي", v_prod),
        "أرانب": lambda: get_rabbit_requirements(v_prod),
    }
    req_obj = req_fn_map.get(v_animal, lambda: get_cattle_requirements("صيانة"))()
    std_dict = requirement_to_standard(req_obj)

    if st.button("🚀 حساب التركيبة", type="primary", use_container_width=True, key="v_run_v1111"):
        res = _call_if_exists(
            "auto_formulate_smart",
            v_sel,
            v_prices,
            std_dict,
            f"{v_animal}_{v_prod}",
            v_basis,
            70.0,
            v_animal,
            v_prod,
            default={"success": False},
        )
        if res and res.get("success"):
            st.session_state["last_formulation_result"] = res
            st.session_state["last_formulation_context"] = {
                "animal": v_animal,
                "prod": v_prod,
                "basis": v_basis,
                "req": req_obj,
            }
            st.session_state["active_formula"] = res.get("formula", {})
            st.session_state["formulation_history"].append(
                {
                    "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "animal": v_animal,
                    "prod": v_prod,
                    "cost": res.get("cost", 0.0),
                    "quality": res.get("quality_score", 0.0),
                }
            )
        else:
            st.error(f"❌ {(res or {}).get('message', 'تعذر حساب التركيبة')}")

    v_res = st.session_state.get("last_formulation_result")
    v_ctx = st.session_state.get("last_formulation_context") or {
        "animal": v_animal,
        "prod": v_prod,
        "basis": v_basis,
        "req": req_obj,
    }
    if v_res and v_res.get("success"):
        if v_res.get("warning"):
            st.warning(v_res["warning"])
        q_v = float(v_res.get("quality_score", 0.0) or 0.0)
        c_v = float(v_res.get("cost", 0.0) or 0.0)
        m1, m2, m3 = st.columns(3)
        m1.metric("الجودة", f"{q_v:.1f}%")
        m2.metric("التكلفة", f"${c_v:.2f}/طن")
        m3.metric("الحالة", "مطابق" if v_res.get("meets_standard") else "يحتاج مراجعة")

        for ing, pct in (v_res.get("formula") or {}).items():
            st.markdown(
                f'<div class="formula-item">{html.escape(str(ing))}: {float(pct):.2f}% ({float(pct)*10:.1f} كجم/طن)</div>',
                unsafe_allow_html=True,
            )

        g1, g2 = st.columns(2)
        with g1:
            _render_chart_image(_call_if_exists("create_colorful_pie_chart", v_res.get("formula")), "توزيع المكونات")
        with g2:
            _render_chart_image(
                _call_if_exists("create_colorful_bar_chart", std_dict, v_res.get("actual_nutrients")),
                "مقارنة العناصر الغذائية",
            )

        pdf_v = pdf_gen.generate_report(
            v_res.get("formula", {}),
            v_ctx.get("req", req_obj),
            v_ctx.get("animal", v_animal),
            v_ctx.get("prod", v_prod),
            c_v,
            requester_name=_safe_username(),
            protein_basis=v_ctx.get("basis", v_basis),
            standard_key=f"{v_ctx.get('animal', v_animal)}_{v_ctx.get('prod', v_prod)}",
            include_charts=True,
            quality_score=q_v,
        )
        _call_if_exists(
            "render_pdf_download_with_approval",
            pdf_v,
            f"ration_{v_ctx.get('animal', 'feed')}.pdf",
            f"تركيبة {v_ctx.get('animal', '')} - {v_ctx.get('prod', '')}",
            role,
            _safe_username(),
            {"animal": v_ctx.get("animal", ""), "prod": v_ctx.get("prod", ""), "cost": c_v},
            "visitor",
        )
        render_share_buttons(v_res.get("formula", {}), v_ctx.get("animal", ""), q_v, c_v, "visitor")

# ─── النمذجة ───
model_idx = 1 if role == "guest" else 2
with tabs[model_idx]:
    st.markdown('<div class="section-title">🧬 النمذجة والاحتياجات القياسية</div>', unsafe_allow_html=True)
    a_tabs = st.tabs(["🐄 أبقار", "🐑 أغنام", "🐐 ماعز", "🐪 إبل", "🐎 خيول", "🐔 دواجن", "🐦 سمان", "🐟 أسماك", "🐇 أرانب"])

    with a_tabs[0]:
        c_p = st.selectbox("النوع:", ["حليب_عالي", "حليب_متوسط", "حليب_منخفض", "تسمين_مكثف", "تسمين_عادي", "حمل_أخير", "صيانة"], key="c_p_v1111")
        c_w = _call_if_exists("weight_tape_widget", "أبقار", "cow_w_v1111", 500.0, default=500.0)
        c_m = st.number_input("إنتاج الحليب (كجم/يوم):", min_value=0.0, max_value=70.0, value=22.0, key="c_m_v1111")
        r_c = get_cattle_requirements(c_p, c_w, c_m)
        st.info(f"**{r_c.name_ar}** — CP: {r_c.CP}% | DP: {r_c.DP}% | SE: {r_c.SE} | Ca: {r_c.Ca}% | P: {r_c.P}%")

    with a_tabs[1]:
        s_p = st.selectbox("النوع:", ["تسمين_مكثف", "تسمين_عادي", "حملان_تيد", "مرضعات", "حامل_أخير", "حامل_متوسط", "صيانة"], key="s_p_v1111")
        s_w = _call_if_exists("weight_tape_widget", "أغنام", "sheep_w_v1111", 50.0, default=50.0)
        s_l = st.number_input("عدد المواليد:", min_value=1, max_value=4, value=1, key="s_l_v1111")
        r_s = get_sheep_requirements(s_p, True, s_w, s_l)
        st.info(f"**{r_s.name_ar}** — CP: {r_s.CP}% | DP: {r_s.DP}% | SE: {r_s.SE} | Ca: {r_s.Ca}% | P: {r_s.P}%")

    with a_tabs[2]:
        g_p = st.selectbox("النوع:", ["تسمين_جديان", "تيوس", "حلابة_عالي", "حلابة_متوسط", "حامل_أخير", "صيانة"], key="g_p_v1111")
        g_w = _call_if_exists("weight_tape_widget", "ماعز", "goat_w_v1111", 45.0, default=45.0)
        g_m = st.number_input("إنتاج الحليب (كجم/يوم):", min_value=0.0, max_value=10.0, value=2.0, key="g_m_v1111")
        r_g = get_goat_requirements(g_p, True, g_m, g_w)
        st.info(f"**{r_g.name_ar}** — CP: {r_g.CP}% | DP: {r_g.DP}% | SE: {r_g.SE} | Ca: {r_g.Ca}% | P: {r_g.P}%")

    with a_tabs[3]:
        cm_p = st.selectbox("النوع:", ["نمو", "تسمين", "حليب", "سباق", "صيانة"], key="cm_p_v1111")
        cm_w = _call_if_exists("weight_tape_widget", "إبل", "camel_w_v1111", 400.0, default=400.0)
        r_cm = get_camel_requirements(cm_p, cm_w, 5.0)
        st.info(f"**{r_cm.name_ar}** — CP: {r_cm.CP}% | DP: {r_cm.DP}% | SE: {r_cm.SE} | Ca: {r_cm.Ca}% | P: {r_cm.P}%")

    with a_tabs[4]:
        h_p = st.selectbox("النوع:", ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار", "مرضعات", "صيانة"], key="h_p_v1111")
        h_w = _call_if_exists("weight_tape_widget", "خيول", "horse_w_v1111", 450.0, default=450.0)
        r_h = get_horse_requirements(h_p, h_w)
        st.info(f"**{r_h.name_ar}** — CP: {r_h.CP}% | DP: {r_h.DP}% | SE: {r_h.SE} | Ca: {r_h.Ca}% | P: {r_h.P}%")

    with a_tabs[5]:
        p_st = st.selectbox("النوع:", ["بادي", "نامي", "ناهي", "بياض"], key="p_st_v1111")
        p_ag = st.number_input("العمر (أسابيع):", min_value=1, max_value=80, value=2, key="p_ag_v1111")
        r_p = get_poultry_requirements(p_st, p_ag)
        st.info(f"**{r_p.name_ar}** — CP: {r_p.CP}% | DP: {r_p.DP}% | SE: {r_p.SE} | Ca: {r_p.Ca}% | P: {r_p.P}%")

    with a_tabs[6]:
        q_t = st.selectbox("النوع:", ["تسمين", "بياض"], key="q_t_v1111")
        q_ag = st.number_input("العمر (أسابيع):", min_value=1, max_value=40, value=2, key="q_ag_v1111")
        r_q = get_quail_requirements(q_t, q_ag)
        st.info(f"**{r_q.name_ar}** — CP: {r_q.CP}% | DP: {r_q.DP}% | SE: {r_q.SE} | Ca: {r_q.Ca}% | P: {r_q.P}%")

    with a_tabs[7]:
        f_sp = st.selectbox("النوع السمكي:", ["البلطي النيلي", "القراميط", "الشبوط"], key="f_sp_v1111")
        f_sg = st.selectbox("المرحلة:", ["بادئ زريعة", "نمو", "تسمين"], key="f_sg_v1111")
        r_f = get_fish_requirements(f_sp, f_sg)
        st.info(f"**{r_f.name_ar}** — CP: {r_f.CP}% | DP: {r_f.DP}% | SE: {r_f.SE} | Ca: {r_f.Ca}% | P: {r_f.P}%")

    with a_tabs[8]:
        rb_t = st.selectbox("النوع:", ["تسمين", "حليب", "صيانة"], key="rb_t_v1111")
        r_rb = get_rabbit_requirements(rb_t, 4.0)
        st.info(f"**{r_rb.name_ar}** — CP: {r_rb.CP}% | DP: {r_rb.DP}% | SE: {r_rb.SE} | Ca: {r_rb.Ca}% | P: {r_rb.P}%")

# ─── NLP ───
nlp_idx = 2 if role == "guest" else 3
with tabs[nlp_idx]:
    st.markdown('<div class="section-title">🤖 التحسين غير الخطي (NLP)</div>', unsafe_allow_html=True)
    n1, n2, n3 = st.columns(3)
    with n1:
        n_a = st.selectbox("الحيوان:", ["أبقار", "أغنام", "ماعز", "دواجن", "أسماك"], key="n_a_v1111")
    with n2:
        n_p = st.text_input("المرحلة / الإنتاج:", "حليب_عالي", key="n_p_v1111")
    with n3:
        n_pp = st.number_input("سعر وحدة المنتج ($):", min_value=0.1, max_value=50.0, value=2.5, step=0.1, key="n_pp_v1111")

    n_lookup = _call_if_exists("_get_ingredient_lookup", default={}) or {}
    n_names = list(n_lookup.keys())
    n_sel = st.multiselect("اختر المكونات للتحسين غير الخطي:", n_names, default=n_names[:5], key="n_sel_v1111")
    n_prices = {i: float((n_lookup.get(i) or {}).get("price", 300.0)) for i in n_sel}

    if st.button("⚡ تشغيل التحسين غير الخطي (SLSQP)", type="primary", use_container_width=True, key="n_run_v1111"):
        n_res = _call_if_exists("nlp_optimize_feed", n_sel, n_lookup, n_prices, n_a, n_p, n_pp, default={"success": False})
        if n_res and n_res.get("success"):
            st.session_state["nlp_result"] = n_res
        else:
            st.error(f"❌ {(n_res or {}).get('message', 'تعذر التحسين غير الخطي')}")

    n_res = st.session_state.get("nlp_result")
    if n_res and n_res.get("success"):
        if n_res.get("warning"):
            st.warning(n_res["warning"])
        c1, c2, c3 = st.columns(3)
        c1.metric("تكلفة الكجم", f"${float(n_res.get('final_cost', 0.0)):.4f}")
        c2.metric("الطاقة الممثلة (ME)", f"{float(n_res.get('final_me', 0.0)):.1f}")
        c3.metric("الهامش المتوقع", f"${float(n_res.get('max_profit', 0.0)):.4f}")

        for ing, pct in (n_res.get("formula") or {}).items():
            st.markdown(f'<div class="formula-item">{html.escape(str(ing))}: {float(pct):.2f}%</div>', unsafe_allow_html=True)

        p_fig = _call_if_exists("create_nlp_profit_curve", n_res, n_sel, n_lookup, n_prices)
        if p_fig is not None:
            st.plotly_chart(p_fig, use_container_width=True)

        pdf_n = _call_if_exists("generate_nlp_math_pdf", n_res, n_a, n_p, n_sel, n_lookup, n_prices, default=b"")
        _call_if_exists(
            "render_pdf_download_with_approval",
            pdf_n,
            f"nlp_{n_a}.pdf",
            f"تحسين غير خطي NLP - {n_a}",
            role,
            _safe_username(),
            {"animal": n_a, "prod": n_p},
            "nlp",
        )

# ─── زيوت ───
oil_idx = 3 if role == "guest" else 4
with tabs[oil_idx]:
    st.markdown('<div class="section-title">🌰 معايير الزيوت والدهون</div>', unsafe_allow_html=True)
    oils = _call_if_exists("get_oil_ingredients", default={}) or {}
    if oils:
        for o_name, o_info in oils.items():
            st.markdown(
                f'<div class="formula-item">🌰 {html.escape(str(o_name))} — EE: {o_info.get("EE", 99.5)}% | SE: {o_info.get("SE", 195.0)} | السعر: ${o_info.get("price", 1100.0)}/طن<br><span style="font-weight:400; color:#444;">{html.escape(str(o_info.get("desc", "")))}</span></div>',
                unsafe_allow_html=True,
            )
    oil_std_key = st.selectbox("اختر الفئة الإنتاجية:", list(MAX_OIL_PERCENTAGE.keys()), key="oil_k_v1111")
    o_std = get_oil_standard(oil_std_key)
    st.info(f"الحد الأقصى الموصى به: **{o_std.get('max', 5.0)}%** | المثالي: **{o_std.get('optimal', 2.5)}%** | المرجع: {o_std.get('source', 'NRC')}")

# ─── بدائل حليب ───
mr_idx = 4 if role == "guest" else 5
with tabs[mr_idx]:
    st.markdown('<div class="section-title">🍼 تركيب بدائل الحليب (Milk Replacer)</div>', unsafe_allow_html=True)
    mr1, mr2 = st.columns(2)
    with mr1:
        mr_animal = st.selectbox("الفئة العمرية:", list(MILK_REPLACER_STANDARDS.keys()), key="mr_a_v1111")
    with mr2:
        mr_vol = st.number_input("الكمية المراد خلطها (كجم):", min_value=10.0, max_value=5000.0, value=100.0, step=10.0, key="mr_v_v1111")

    mr_sel = st.multiselect(
        "المكونات المتاحة:",
        list(MILK_REPLACER_INGREDIENTS.keys()),
        default=list(MILK_REPLACER_INGREDIENTS.keys())[:5],
        key="mr_sel_v1111",
    )
    if st.button("🍼 حساب بديل الحليب", type="primary", use_container_width=True, key="mr_run_v1111"):
        mr_res = _call_if_exists("formulate_milk_replacer", mr_animal, mr_vol, mr_sel, default={"success": False})
        if mr_res and mr_res.get("success"):
            st.session_state["mr_result"] = mr_res
        else:
            st.error(f"❌ {(mr_res or {}).get('message', 'تعذر تركيب بديل الحليب')}")

    mr_res = st.session_state.get("mr_result")
    if mr_res and mr_res.get("success"):
        if mr_res.get("warning"):
            st.warning(mr_res["warning"])
        act = mr_res.get("actual") or {}
        st.success(f"الجودة: {mr_res.get('quality_score', 0.0)}% | تكلفة 100 كجم: ${mr_res.get('cost_per_100kg', 0.0):.2f} | CP: {act.get('CP', 0)}% | Fat: {act.get('Fat', 0)}%")
        for k, v in (mr_res.get("formula") or {}).items():
            st.markdown(f'<div class="formula-item">{html.escape(str(k))}: {float(v):.2f}%</div>', unsafe_allow_html=True)
        pdf_mr = _call_if_exists("generate_milk_replacer_pdf", mr_res, default=b"")
        _call_if_exists(
            "render_pdf_download_with_approval",
            pdf_mr,
            "milk_replacer.pdf",
            f"بديل حليب - {mr_animal}",
            role,
            _safe_username(),
            {"animal": mr_animal, "volume_kg": mr_vol},
            "mr",
        )

# ─── OCR ───
ocr_idx = 5 if role == "guest" else 6
with tabs[ocr_idx]:
    st.markdown('<div class="section-title">📸 استخراج المكونات من الصور (OCR)</div>', unsafe_allow_html=True)
    up_img = st.file_uploader("ارفع صورة بطاقة المكونات أو الجدول:", type=["png", "jpg", "jpeg", "webp"], key="ocr_up_v1111")
    if up_img is not None:
        st.image(up_img, caption="الصورة المرفوعة", use_container_width=True)
        if st.button("🔍 قراءة واستخراج المكونات", type="primary", use_container_width=True, key="ocr_run_v1111"):
            ocr_out = _call_if_exists("extract_ingredients_from_image", up_img.getvalue(), default={"success": False})
            st.session_state["last_ocr_result"] = ocr_out

    ocr_out = st.session_state.get("last_ocr_result")
    if ocr_out:
        if ocr_out.get("success") and ocr_out.get("ingredients"):
            st.success(f"تم استخراج {ocr_out.get('count', 0)} مادة")
            corr = _call_if_exists("render_ocr_correction_ui", ocr_out["ingredients"], default={}) or {}
            if corr:
                nut = compute_formula_nutrients(corr)
                st.session_state["last_ocr_nutrients"] = nut
                st.json(nut)
                pdf_ocr = pdf_gen.generate_ocr_report(corr, nut, ocr_out.get("raw_text", ""))
                _call_if_exists(
                    "render_pdf_download_with_approval",
                    pdf_ocr,
                    "ocr_report.pdf",
                    "تقرير OCR للمكونات",
                    role,
                    _safe_username(),
                    {"count": len(corr)},
                    "ocr",
                )
        else:
            st.info(ocr_out.get("message", "لم يتم العثور على مكونات رقمية واضحة في الصورة."))

# ─── حظائر 3D ───
barn_idx = 6 if role == "guest" else 7
with tabs[barn_idx]:
    st.markdown('<div class="section-title">🏗️ تصميم الحظائر ومرابط الخيول ثلاثي الأبعاد (3D)</div>', unsafe_allow_html=True)
    b_type = st.selectbox("اختر نوع الحظيرة:", ["مربط خيول علمي", "أبقار", "أغنام", "دواجن_لاحم", "إبل", "سمان", "أرانب"], key="b_type_v1111")
    if b_type == "مربط خيول علمي":
        hb1, hb2 = st.columns(2)
        with hb1:
            n_horses = st.number_input("عدد الخيول:", min_value=1, max_value=100, value=10, key="hb_n_v1111")
        with hb2:
            s_type = st.selectbox("نوع المربط:", list(HORSE_STALL_SCIENCE.keys()), key="hb_s_v1111")
        if st.button("🏗️ إنشاء نموذج المربط 3D", type="primary", use_container_width=True, key="hb_run_v1111"):
            st.session_state["horse_barn_dims"] = calculate_horse_barn_scientific(n_horses, s_type, True)
    else:
        bc1, bc2 = st.columns(2)
        with bc1:
            b_cnt = st.number_input("العدد الإجمالي:", min_value=1, max_value=50000, value=100, key="b_cnt_v1111")
        with bc2:
            b_sys = st.text_input("نظام التربية:", "أرضي مفتوح", key="b_sys_v1111")
        if st.button("🏗️ إنشاء نموذج الحظيرة 3D", type="primary", use_container_width=True, key="b_run_v1111"):
            st.session_state["horse_barn_dims"] = calculate_barn_dimensions(b_type, b_cnt, b_sys)

    dims_obj = st.session_state.get("horse_barn_dims")
    if isinstance(dims_obj, dict):
        m1, m2, m3 = st.columns(3)
        m1.metric("المساحة الإجمالية", f"{dims_obj.get('total_area_m2', 0)} م²")
        m2.metric("الأبعاد (ط×ع×ذ)", f"{dims_obj.get('length_m', 0)}×{dims_obj.get('width_m', 0)}×{dims_obj.get('ridge_height_m', 0)} م")
        m3.metric("التكلفة التقديرية", f"${float(dims_obj.get('cost_total_usd', 0.0)):,.0f}")

        fig_3d = create_barn_3d_figure(dims_obj)
        if fig_3d is not None:
            st.plotly_chart(fig_3d, use_container_width=True)

        pdf_b = generate_barn_pdf_report(dims_obj)
        _call_if_exists(
            "render_pdf_download_with_approval",
            pdf_b,
            "barn_design_3d.pdf",
            f"تصميم حظيرة {b_type}",
            role,
            _safe_username(),
            {"barn_type": b_type, "area_m2": dims_obj.get("total_area_m2", 0)},
            "barn",
        )

# ─── جدوى ───
feas_idx = 7 if role == "guest" else 8
with tabs[feas_idx]:
    st.markdown('<div class="section-title">📊 دراسة الجدوى الاقتصادية</div>', unsafe_allow_html=True)
    f1, f2, f3 = st.columns(3)
    with f1:
        f_heads = st.number_input("عدد الرؤوس / الطيور:", min_value=1, max_value=100000, value=500, key="f_h_v1111")
    with f2:
        f_feed_cost = st.number_input("تكلفة طن العلف ($):", min_value=50.0, max_value=3000.0, value=380.0, key="f_fc_v1111")
    with f3:
        f_rev_head = st.number_input("الإيراد المتوقع للرأس ($):", min_value=0.5, max_value=5000.0, value=12.0, key="f_rv_v1111")

    f_intake_kg = st.number_input("إجمالي العلف المستهلك لكل رأس (كجم):", min_value=0.1, max_value=5000.0, value=3.5, key="f_in_v1111")
    total_feed_cost = f_heads * f_intake_kg * (f_feed_cost / 1000.0)
    total_rev = f_heads * f_rev_head
    net_profit = total_rev - total_feed_cost
    roi_pct = (net_profit / max(total_feed_cost, 1.0)) * 100.0

    k1, k2, k3 = st.columns(3)
    k1.metric("إجمالي تكلفة العلف", f"${total_feed_cost:,.2f}")
    k2.metric("صافي الربح التقديري", f"${net_profit:,.2f}")
    k3.metric("العائد على تكلفة العلف", f"{roi_pct:.1f}%")

# ─── مزارع (للمالك فقط) ───
if role == "owner":
    with tabs[9]:
        st.markdown('<div class="section-title">🏭 إدارة المزارع</div>', unsafe_allow_html=True)
        fname = st.text_input("اسم المزرعة:", key="farm_n_v1111")
        fcap = st.number_input("الطاقة الاستيعابية:", min_value=10, max_value=500000, value=5000, key="farm_c_v1111")
        if st.button("➕ إضافة مزرعة", type="primary", key="farm_add_v1111"):
            if fname.strip():
                st.session_state["broiler_farms"][fname.strip()] = {"capacity": int(fcap)}
                st.success("تمت إضافة المزرعة")
        for fn, fd in st.session_state["broiler_farms"].items():
            st.markdown(f'<div class="formula-item">🏭 {html.escape(fn)} — الطاقة: {fd.get("capacity", 0)}</div>', unsafe_allow_html=True)

# ─── طلبات PDF ومخزون وسجل (للمالك فقط) ───
if role == "owner":
    with tabs[10]:
        render_pdf_requests_admin()

    with tabs[11]:
        st.markdown('<div class="section-title">📦 المخزون العلفي</div>', unsafe_allow_html=True)
        inv = st.session_state.get("inventory") or {}
        if inv:
            inv_rows = [
                {"المادة": k, "الكمية (طن)": v.get("quantity", 0.0), "الحد الأدنى": v.get("min_threshold", 5.0)}
                for k, v in list(inv.items())[:25]
            ]
            st.dataframe(pd.DataFrame(inv_rows), use_container_width=True, hide_index=True)

    with tabs[12]:
        st.markdown('<div class="section-title">📜 سجل التركيبات</div>', unsafe_allow_html=True)
        hist = st.session_state.get("formulation_history") or []
        if hist:
            st.dataframe(pd.DataFrame(hist), use_container_width=True, hide_index=True)
        else:
            st.info("لا توجد عمليات مسجلة بعد في هذه الجلسة.")

# ─── تواصل ───
chat_idx = 8 if role == "guest" else (9 if role == "specialist" else 13)
with tabs[chat_idx]:
    st.markdown('<div class="section-title">💬 غرفة التواصل والنقاش</div>', unsafe_allow_html=True)
    uname_in = st.text_input("الاسم المعروض:", value=_safe_username(), key="chat_u_v1111")
    if uname_in.strip():
        st.session_state["chat_username"] = _safe_sanitize(uname_in, 50)

    rooms_dict = _call_if_exists("_load_chat_rooms", default={}) or {}
    room_names = list(rooms_dict.keys()) or ["🌾 النقاش العام"]
    sel_room = st.selectbox("اختر الغرفة:", room_names, key="chat_r_v1111")

    if role == "owner":
        new_rm = st.text_input("إضافة غرفة جديدة:", key="new_rm_v1111")
        if st.button("➕ إنشاء غرفة", key="btn_new_rm_v1111") and new_rm.strip():
            _call_if_exists("create_chat_room", new_rm.strip())
            st.rerun()

    msgs = rooms_dict.get(sel_room, [])
    for m in msgs[-25:]:
        st.markdown(
            f'<div class="formula-item"><b>{html.escape(str(m.get("user", "")))}</b> <span style="font-size:0.8rem; color:#666;">({html.escape(str(m.get("ts", "")))})</span><br><span style="font-weight:500; color:#1a1a1a;">{html.escape(str(m.get("msg", "")))}</span></div>',
            unsafe_allow_html=True,
        )

    msg_txt = st.text_input("اكتب رسالتك:", key="chat_msg_v1111")
    if st.button("📨 إرسال", type="primary", use_container_width=True, key="chat_send_v1111"):
        if msg_txt.strip() and check_rate_limit("chat", max_calls=20, window=60):
            _call_if_exists("add_chat_message", sel_room, _safe_username(), msg_txt.strip())
            st.rerun()

# ─── استديو ───
studio_idx = 9 if role == "guest" else (10 if role == "specialist" else 14)
with tabs[studio_idx]:
    st.markdown('<div class="section-title">🎬 الاستديو والمحتوى المرئي</div>', unsafe_allow_html=True)
    st_data = _call_if_exists("_load_studio", default={"videos": [], "slides": [], "notes": []}) or {}
    if role == "owner":
        n_title = st.text_input("عنوان المادة أو الملاحظة:", key="st_title_v1111")
        n_body = st.text_area("المحتوى أو الرابط:", key="st_body_v1111")
        if st.button("💾 حفظ في الاستديو", type="primary", key="st_save_v1111") and n_title.strip():
            st_data.setdefault("notes", []).append({"title": n_title.strip(), "body": n_body.strip(), "ts": datetime.now().strftime("%Y-%m-%d")})
            _call_if_exists("_save_studio", st_data)
            st.success("تم الحفظ")
            st.rerun()

    for note in reversed((st_data.get("notes") or [])[-15:]):
        st.markdown(
            f'<div class="formula-item">📌 <b>{html.escape(str(note.get("title", "")))}</b><br><span style="font-weight:400;">{html.escape(str(note.get("body", "")))}</span></div>',
            unsafe_allow_html=True,
        )

# ─── مراجع ───
ref_idx = 10 if role == "guest" else (11 if role == "specialist" else 15)
with tabs[ref_idx]:
    st.markdown('<div class="section-title">📚 المراجع العلمية والمعادلات</div>', unsafe_allow_html=True)
    for r_item in GENERAL_REFERENCES:
        st.markdown(f'<div class="formula-item">📖 {html.escape(str(r_item))}</div>', unsafe_allow_html=True)
    eq_animal = st.selectbox("معادلات فئة حيوانية:", ["أبقار", "أغنام", "ماعز", "خيول", "دواجن", "أسماك"], key="eq_a_v1111")
    eqs = get_reference_equations(eq_animal, "مربط")
    for k, v in eqs.items():
        st.markdown(f'<div class="physio-card"><b>{html.escape(str(k))}:</b> {html.escape(str(v))}</div>', unsafe_allow_html=True)

# ─── دليل ───
guide_idx = 11 if role == "guest" else (12 if role == "specialist" else 16)
with tabs[guide_idx]:
    st.markdown('<div class="section-title">📖 دليل استخدام المنصة</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
    <div class="physio-card">
        <h4>مرحباً بك في {html.escape(str(_APP_NAME))}</h4>
        <p>1. استخدم <b>النمذجة</b> للاطلاع على الاحتياجات القياسية وشريط تقدير الوزن.</p>
        <p>2. استخدم <b>الحاسبة</b> أو <b>المختبر</b> أو <b>NLP</b> لحساب وتقييم التركيبات العلفية.</p>
        <p>3. استخدم <b>حظائر 3D</b> لتصميم حظائر الحيوانات ومرابط الخيول مع التهوية والتكلفة التقديرية.</p>
        <p>4. يمكن طلب اعتماد تقارير <b>PDF</b> للمختصين والزوار عبر النظام المدمج.</p>
    </div>
    """,
        unsafe_allow_html=True,
    )

st.markdown("</div>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════
# التذييل والدعاء
# ═══════════════════════════════════════════════════════════════════════

st.markdown(
    f'<div class="mini-signature">👨‍🔬 {html.escape(str(_SUPERVISOR))} • {html.escape(str(_SUPERVISOR_TITLE))}</div>',
    unsafe_allow_html=True,
)
st.markdown(
    f'<div class="dua-fixed-banner">🤲 {html.escape(str(_DUA_SHORT))} • {html.escape(str(_APP_NAME))} © 2026</div>',
    unsafe_allow_html=True,
)
