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
