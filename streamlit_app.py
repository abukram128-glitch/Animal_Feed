import base64
import io
import json
import os
import random
import re
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import numpy as np

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    ARABIC_BIDI_AVAILABLE = True
except Exception:
    arabic_reshaper = None
    get_display = None
    ARABIC_BIDI_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.colors import HexColor
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.platypus import (
        HRFlowable,
        Image as RLImage,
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
    from PIL import Image, ImageDraw, ImageFont

    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

try:
    import plotly.graph_objects as go

    PLOTLY_AVAILABLE = True
except Exception:
    go = None
    PLOTLY_AVAILABLE = False

try:
    from scipy.optimize import minimize

    SCIPY_AVAILABLE = True
except Exception:
    minimize = None
    SCIPY_AVAILABLE = False

try:
    import pytesseract

    OCR_AVAILABLE = True
except Exception:
    pytesseract = None
    OCR_AVAILABLE = False

APP_NAME = "تاور نولجي"
APP_VERSION = "11.11.0"
APP_TAGLINE = "منصة تغذية الحيوان والتركيبات العلفية والنمذجة العلمية"
SUPERVISOR = "عبدالقادر إسماعيل تاور"
SUPERVISOR_TITLE = "اختصاصي إنتاج حيواني وتغذية الحيوان"
DUA_SHORT = "اللهم بارك لنا فيما رزقتنا"
DUA_QURAN = "رَبَّنَا آتِنَا فِي الدُّنْيَا حَسَنَةً وَفِي الْآخِرَةِ حَسَنَةً وَقِنَا عَذَابَ النَّارِ"
DUA_VISITOR = "اللهم ارزق كل زائر علماً نافعاً وبركة في ماله وحلاله"
DUA_FULL = "اللهم إنا نسألك علماً نافعاً، ورزقاً واسعاً، وعملاً متقبلاً، وبارك اللهم في الجهد والعمل."
WHATSAPP_NUMBER = ""
OWNER_EMAIL = ""
PHOTO_OPTIONS = ("24027.jpg", "owner.jpg", "owner.png", "14686.jpg")

CHAT_ROOMS_FILE = "tawor_chat_rooms.json"
STUDIO_DATA_FILE = "tawor_studio_data.json"


def _get_global(name: str, default=None):
    val = globals().get(name, default)
    return default if val is None else val


def _safe_sanitize(value, max_len: int = 200) -> str:
    if value is None:
        return ""
    text = str(value).replace("\x00", "")
    text = re.sub(r"[\r\n\t]+", " ", text).strip()
    return text[:max_len]


def _sanitize_message(value, max_len: int = 1000) -> str:
    if value is None:
        return ""
    text = str(value).replace("\x00", "").strip()
    return text[:max_len]


def _safe_username(default: str = "مستخدم") -> str:
    try:
        import streamlit as st

        val = st.session_state.get("chat_username") or default
    except Exception:
        val = default
    return _safe_sanitize(val, 50) or default


def _is_arabic_text(text: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]", text or ""))


def reshape_ar(text: str) -> str:
    """تشكيل وربط الحروف العربية وتصحيح اتجاه العرض لمنع الكتابة المعكوسة أو المقطعة."""
    s = str(text or "")
    if not s:
        return ""
    if not _is_arabic_text(s):
        return s
    if not ARABIC_BIDI_AVAILABLE:
        return s
    try:
        reshaped = arabic_reshaper.reshape(s)
        return get_display(reshaped)
    except Exception:
        return s


def _safe_ar(text: str) -> str:
    """تنقية النص ثم تهيئته للعرض العربي الصحيح في PDF والختم."""
    clean = str(text or "").replace("\x00", "")
    return reshape_ar(clean)


def ar(text: str) -> str:
    return _safe_ar(text)


def _get_font_name() -> str:
    if not REPORTLAB_AVAILABLE:
        return "Helvetica"
    candidates = [
        ("Cairo", "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf"),
        ("Amiri", "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf"),
        ("ArabicTTF", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    registered = set(pdfmetrics.getRegisteredFontNames())
    for fname, fpath in candidates:
        if fname in registered:
            return fname
        if fpath and os.path.exists(fpath):
            try:
                pdfmetrics.registerFont(TTFont(fname, fpath))
                return fname
            except Exception:
                continue
    return "Helvetica"


def _load_pil_arabic_font(size: int):
    if not PIL_AVAILABLE:
        return None
    font_paths = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in font_paths:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    try:
        return ImageFont.load_default()
    except Exception:
        return None


def _draw_centered_ar_text(draw, xy, text: str, font, fill):
    """رسم نص عربي متمركز بدقة مع منع عكس الحروف."""
    prepared = _safe_ar(text)
    try:
        bbox = draw.textbbox((0, 0), prepared, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
    except Exception:
        tw, th = draw.textsize(prepared, font=font)
    cx, cy = xy
    draw.text((cx - tw / 2.0, cy - th / 2.0), prepared, font=font, fill=fill)


def generate_official_pdf_stamp_png(
    supervisor: str = SUPERVISOR,
    supervisor_title: str = SUPERVISOR_TITLE,
    app_name: str = APP_NAME,
) -> Optional[bytes]:
    """توليد صورة الختم الرسمي باتجاه وحروف عربية صحيحة دون انعكاس."""
    if not PIL_AVAILABLE:
        return None
    try:
        w, h = 420, 210
        img = Image.new("RGBA", (w, h), (255, 255, 255, 0))
        draw = ImageDraw.Draw(img)

        outer_box = [10, 10, w - 10, h - 10]
        inner_box = [20, 20, w - 20, h - 20]
        draw.rounded_rectangle(outer_box, radius=24, outline=(27, 94, 32, 240), width=4)
        draw.rounded_rectangle(inner_box, radius=18, outline=(212, 175, 55, 240), width=2)

        f_title = _load_pil_arabic_font(26)
        f_name = _load_pil_arabic_font(22)
        f_sub = _load_pil_arabic_font(16)
        f_date = _load_pil_arabic_font(14)

        _draw_centered_ar_text(draw, (w / 2.0, 52), app_name, f_title, (27, 94, 32, 255))
        _draw_centered_ar_text(draw, (w / 2.0, 96), supervisor, f_name, (198, 40, 40, 255))
        _draw_centered_ar_text(draw, (w / 2.0, 136), supervisor_title, f_sub, (21, 101, 192, 255))
        _draw_centered_ar_text(
            draw,
            (w / 2.0, 172),
            f"معتمد رسمياً — {datetime.now():%Y-%m-%d}",
            f_date,
            (85, 85, 85, 255),
        )

        out = io.BytesIO()
        img.save(out, format="PNG")
        return out.getvalue()
    except Exception:
        return None


def _append_pdf_stamp_and_photo_block(
    story: list,
    font_name: str,
    supervisor: str = SUPERVISOR,
    supervisor_title: str = SUPERVISOR_TITLE,
):
    if not REPORTLAB_AVAILABLE or not isinstance(story, list):
        return
    try:
        story.append(Spacer(1, 14))
        story.append(HRFlowable(width="100%", thickness=1.5, color=HexColor("#d4af37")))
        story.append(Spacer(1, 10))

        stamp_png = generate_official_pdf_stamp_png(supervisor, supervisor_title, APP_NAME)
        cells = []
        if stamp_png:
            cells.append(RLImage(io.BytesIO(stamp_png), width=190, height=95))

        sig_text = _safe_ar(f"الاعتماد العلمي: {supervisor}\n{supervisor_title}")
        cells.append(
            Paragraph(
                sig_text.replace("\n", "<br/>"),
                ParagraphStyle(
                    "stamp_sig",
                    fontName=font_name,
                    fontSize=11,
                    alignment=TA_RIGHT,
                    textColor=HexColor("#1b5e20"),
                    leading=18,
                ),
            )
        )

        col_w = [210, 280] if len(cells) == 2 else [490]
        tbl = Table([cells], colWidths=col_w)
        tbl.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("BOX", (0, 0), (-1, -1), 1, HexColor("#c8e6c9")),
                    ("BACKGROUND", (0, 0), (-1, -1), HexColor("#f9fbe7")),
                    ("PADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        story.append(tbl)
    except Exception:
        pass


def check_owner_code(entered_code: str) -> bool:
    expected = str(
        _get_global("OWNER_CODE", "")
        or _get_global("ADMIN_CODE", "")
        or os.environ.get("TAWOR_OWNER_CODE", "")
        or "TAWOR2026"
    ).strip()
    return bool(entered_code) and str(entered_code).strip() == expected


def generate_csrf_token() -> str:
    try:
        import streamlit as st

        if "csrf_token" not in st.session_state:
            st.session_state["csrf_token"] = f"csrf_{random.randint(100000, 999999)}"
        return st.session_state["csrf_token"]
    except Exception:
        return "csrf_default"


def check_rate_limit(bucket: str = "default", max_calls: int = 30, window: int = 60) -> bool:
    try:
        import streamlit as st
        import time

        now = time.time()
        rl = st.session_state.setdefault("_rate_limits", {})
        arr = [t for t in rl.get(bucket, []) if (now - t) < window]
        if len(arr) >= max_calls:
            rl[bucket] = arr
            return False
        arr.append(now)
        rl[bucket] = arr
        return True
    except Exception:
        return True


def _load_chat_rooms() -> Dict:
    try:
        if os.path.exists(CHAT_ROOMS_FILE):
            with open(CHAT_ROOMS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {"🌾 النقاش العام": [], "🧬 نقاش علمي": [], "💰 نقاش اقتصادي": []}


def _save_chat_rooms(rooms: Dict) -> bool:
    try:
        if not isinstance(rooms, dict):
            return False
        tmp = CHAT_ROOMS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(rooms, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CHAT_ROOMS_FILE)
        return True
    except Exception:
        return False


def create_chat_room(room_name: str) -> bool:
    clean = _safe_sanitize(room_name, 60)
    if not clean:
        return False
    rooms = _load_chat_rooms()
    if clean not in rooms:
        rooms[clean] = []
        return _save_chat_rooms(rooms)
    return True


def add_chat_message(room_name: str, username: str, message: str) -> bool:
    clean_room = _safe_sanitize(room_name, 60)
    clean_msg = _sanitize_message(message, 1500)
    if not clean_room or not clean_msg:
        return False
    role = "guest"
    try:
        import streamlit as st

        role = st.session_state.get("user_role") or "guest"
    except Exception:
        pass
    rooms = _load_chat_rooms()
    rooms.setdefault(clean_room, []).append(
        {
            "user": _safe_sanitize(username, 50) or "مستخدم",
            "role": role,
            "msg": clean_msg,
            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
        }
    )
    rooms[clean_room] = rooms[clean_room][-300:]
    return _save_chat_rooms(rooms)


def _load_studio() -> Dict:
    try:
        if os.path.exists(STUDIO_DATA_FILE):
            with open(STUDIO_DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    data.setdefault("videos", [])
                    data.setdefault("slides", [])
                    data.setdefault("notes", [])
                    return data
    except Exception:
        pass
    return {"videos": [], "slides": [], "notes": []}


def _save_studio(data: Dict) -> bool:
    try:
        if not isinstance(data, dict):
            return False
        tmp = STUDIO_DATA_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STUDIO_DATA_FILE)
        return True
    except Exception:
        return False

from dataclasses import dataclass


@dataclass
class AnimalRequirement:
    DP: float
    CP: float
    SE: float
    NDF: float
    ADF: float
    EE: float
    ASH: float
    Ca: float
    P: float
    name_ar: str
    note: str = ""


BIG_FEEDS_LIBRARY: Dict[str, Dict[str, Dict]] = {
    "🌾 الحبوب ومشتقاتها": {
        "ذرة صفراء": {"CP": 8.5, "DP": 6.2, "SE": 81.0, "NDF": 11.0, "ADF": 3.0, "EE": 3.8, "ASH": 1.4, "Ca": 0.02, "P": 0.28, "price": 260.0},
        "شعير مطحون": {"CP": 11.2, "DP": 8.4, "SE": 72.0, "NDF": 20.0, "ADF": 7.0, "EE": 2.0, "ASH": 2.5, "Ca": 0.06, "P": 0.34, "price": 240.0},
        "قمح محلي": {"CP": 12.5, "DP": 9.8, "SE": 78.0, "NDF": 14.0, "ADF": 4.0, "EE": 1.9, "ASH": 1.8, "Ca": 0.05, "P": 0.35, "price": 270.0},
        "نخالة قمح (ردة)": {"CP": 15.5, "DP": 11.5, "SE": 56.0, "NDF": 42.0, "ADF": 13.0, "EE": 3.8, "ASH": 5.5, "Ca": 0.12, "P": 0.95, "price": 190.0},
        "رجيع الكون": {"CP": 13.0, "DP": 9.2, "SE": 66.0, "NDF": 25.0, "ADF": 10.0, "EE": 12.0, "ASH": 9.5, "Ca": 0.08, "P": 1.40, "price": 180.0},
    },
    "🌱 الأكساب والبروتينات": {
        "كسب فول صويا 44%": {"CP": 44.0, "DP": 37.5, "SE": 74.0, "NDF": 14.0, "ADF": 9.0, "EE": 1.5, "ASH": 6.2, "Ca": 0.30, "P": 0.65, "price": 460.0},
        "كسب فول صويا 48%": {"CP": 48.0, "DP": 41.0, "SE": 76.0, "NDF": 11.0, "ADF": 7.0, "EE": 1.3, "ASH": 6.0, "Ca": 0.28, "P": 0.68, "price": 495.0},
        "كسبة بذرة زهرة الشمس": {"CP": 32.0, "DP": 26.5, "SE": 64.0, "NDF": 31.0, "ADF": 21.0, "EE": 2.0, "ASH": 6.5, "Ca": 0.38, "P": 0.90, "price": 340.0},
        "كسب القطن": {"CP": 38.0, "DP": 30.0, "SE": 63.0, "NDF": 28.0, "ADF": 18.0, "EE": 2.2, "ASH": 6.0, "Ca": 0.20, "P": 1.05, "price": 330.0},
        "مسحوق أسماك 60%": {"CP": 60.0, "DP": 52.0, "SE": 75.0, "NDF": 0.0, "ADF": 0.0, "EE": 8.0, "ASH": 18.0, "Ca": 4.50, "P": 2.70, "price": 1150.0},
    },
    "🚜 الأعلاف المالئة والخشنة": {
        "دريس برسيم حجازي": {"CP": 17.0, "DP": 12.0, "SE": 48.0, "NDF": 45.0, "ADF": 33.0, "EE": 2.2, "ASH": 9.0, "Ca": 1.35, "P": 0.25, "price": 220.0},
        "تبن قمح / شعير": {"CP": 3.8, "DP": 0.8, "SE": 34.0, "NDF": 72.0, "ADF": 46.0, "EE": 1.5, "ASH": 7.5, "Ca": 0.25, "P": 0.08, "price": 110.0},
        "سيلاج ذرة": {"CP": 8.0, "DP": 5.2, "SE": 58.0, "NDF": 46.0, "ADF": 27.0, "EE": 3.0, "ASH": 4.8, "Ca": 0.28, "P": 0.22, "price": 130.0},
    },
    "🌰 الزيوت والدهون": {
        "زيت فول الصويا": {"CP": 0.0, "DP": 0.0, "SE": 210.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1100.0, "desc": "مصدر عالي الطاقة والدهون"},
        "زيت السمك (Fish Oil)": {"CP": 0.0, "DP": 0.0, "SE": 205.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1400.0, "desc": "غني بالأحماض الدهنية للأسماك"},
        "زيت عباد الشمس": {"CP": 0.0, "DP": 0.0, "SE": 208.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1050.0, "desc": "زيت نباتي عالي الطاقة"},
    },
    "🪨 الأملاح والإضافات": {
        "الحجر الجيري": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 96.0, "Ca": 38.0, "P": 0.02, "price": 75.0},
        "فوسفات ثنائي الكالسيوم": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 92.0, "Ca": 23.0, "P": 18.0, "price": 680.0},
        "ملح الطعام": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 99.0, "Ca": 0.0, "P": 0.0, "price": 60.0},
        "بريمكس مجترات": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 15.0, "P": 5.0, "price": 1500.0},
        "بريمكس تسمين دواجن": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 12.0, "P": 4.0, "price": 1600.0},
        "بريمكس بياض": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 14.0, "P": 4.5, "price": 1600.0},
        "بريمكس أسماك": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 10.0, "P": 4.0, "price": 1800.0},
        "ليسين نقي": {"CP": 94.0, "DP": 88.0, "SE": 80.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 2200.0},
        "ميثيونين نقي": {"CP": 58.0, "DP": 55.0, "SE": 75.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 3100.0},
    },
}

MAX_OIL_PERCENTAGE: Dict[str, Dict] = {
    "أبقار_حليب_عالي": {"max": 5.0, "optimal": 2.5, "source": "NRC (2001)"},
    "أبقار_تسمين_مكثف": {"max": 6.0, "optimal": 3.0, "source": "NRC (2001)"},
    "أغنام_تسمين_مكثف": {"max": 5.0, "optimal": 2.0, "source": "NRC (2007)"},
    "دواجن_بادي": {"max": 6.0, "optimal": 3.5, "source": "NRC (1994)"},
    "دواجن_ناهي": {"max": 7.0, "optimal": 4.0, "source": "NRC (1994)"},
    "دواجن_بياض": {"max": 5.0, "optimal": 2.5, "source": "NRC (1994)"},
    "أسماك_بادئ": {"max": 10.0, "optimal": 6.0, "source": "NRC (2011)"},
    "أسماك_نمو": {"max": 9.0, "optimal": 5.0, "source": "NRC (2011)"},
    "أسماك_تسمين": {"max": 8.0, "optimal": 4.5, "source": "NRC (2011)"},
}

INGREDIENT_LIMITS_BY_ANIMAL: Dict[str, Dict[str, Tuple[float, float]]] = {
    "أبقار": {
        "ذرة صفراء": (0.0, 55.0),
        "شعير مطحون": (0.0, 45.0),
        "كسب فول صويا 44%": (0.0, 30.0),
        "نخالة قمح (ردة)": (0.0, 30.0),
        "دريس برسيم حجازي": (5.0, 60.0),
        "تبن قمح / شعير": (0.0, 35.0),
        "الحجر الجيري": (0.0, 2.5),
        "فوسفات ثنائي الكالسيوم": (0.0, 2.0),
        "ملح الطعام": (0.0, 1.0),
    },
    "أغنام": {
        "ذرة صفراء": (0.0, 50.0),
        "شعير مطحون": (0.0, 45.0),
        "كسب فول صويا 44%": (0.0, 25.0),
        "نخالة قمح (ردة)": (0.0, 25.0),
        "دريس برسيم حجازي": (5.0, 55.0),
        "تبن قمح / شعير": (0.0, 30.0),
        "الحجر الجيري": (0.0, 2.0),
        "فوسفات ثنائي الكالسيوم": (0.0, 1.5),
        "ملح الطعام": (0.0, 1.0),
    },
    "دواجن": {
        "ذرة صفراء": (15.0, 70.0),
        "كسب فول صويا 48%": (5.0, 45.0),
        "كسب فول صويا 44%": (5.0, 45.0),
        "زيت فول الصويا": (0.0, 6.0),
        "الحجر الجيري": (0.0, 9.5),
        "فوسفات ثنائي الكالسيوم": (0.0, 2.5),
        "ملح الطعام": (0.0, 0.5),
        "ليسين نقي": (0.0, 0.5),
        "ميثيونين نقي": (0.0, 0.4),
    },
}

GENERAL_REFERENCES: List[str] = [
    "NRC (2001) Nutrient Requirements of Dairy Cattle, 7th Rev. Ed.",
    "NRC (2007) Nutrient Requirements of Small Ruminants: Sheep, Goats, Cervids, and New World Camelids.",
    "NRC (1994) Nutrient Requirements of Poultry, 9th Rev. Ed.",
    "NRC (2011) Nutrient Requirements of Fish and Shrimp.",
    "FAO (2010) Camel Nutrition & Feeding Guidelines.",
]


def _get_ingredient_lookup() -> Dict[str, Dict]:
    out: Dict[str, Dict] = {}
    for cat_items in BIG_FEEDS_LIBRARY.values():
        if isinstance(cat_items, dict):
            for name, data in cat_items.items():
                if isinstance(data, dict):
                    out[name] = dict(data)
    return out


def get_oil_standard(std_key: str) -> Dict:
    if std_key in MAX_OIL_PERCENTAGE:
        return MAX_OIL_PERCENTAGE[std_key]
    for k, v in MAX_OIL_PERCENTAGE.items():
        if std_key and (std_key in k or k in std_key):
            return v
    return {"max": 5.0, "optimal": 2.5, "source": "NRC"}


def get_oil_ingredients() -> Dict[str, Dict]:
    oils = BIG_FEEDS_LIBRARY.get("🌰 الزيوت والدهون", {})
    return {k: dict(v) for k, v in oils.items() if isinstance(v, dict)}


def get_cattle_requirements(state_type: str, weight_kg: float = 500.0, milk_yield: float = 20.0) -> AnimalRequirement:
    table = {
        "حليب_عالي": (13.5, 18.0 + max(0.0, (milk_yield - 20.0) * 0.12), 68.0, 30.0, 19.0, 4.5, 7.5, 0.75, 0.45, "أبقار حلابة عالية الإنتاج"),
        "حليب_متوسط": (11.5, 16.0, 64.0, 33.0, 21.0, 4.0, 7.5, 0.65, 0.40, "أبقار حلابة متوسطة الإنتاج"),
        "حليب_منخفض": (9.5, 14.0, 60.0, 36.0, 23.0, 3.5, 8.0, 0.55, 0.35, "أبقار حلابة منخفضة الإنتاج"),
        "تسمين_مكثف": (11.5, 15.0, 72.0, 28.0, 16.0, 4.2, 6.5, 0.60, 0.38, "تسمين عجول مكثف"),
        "تسمين_عادي": (9.5, 13.0, 64.0, 35.0, 22.0, 3.5, 7.5, 0.50, 0.32, "تسمين عجول عادي"),
        "حمل_أخير": (9.0, 12.5, 58.0, 38.0, 24.0, 3.2, 8.0, 0.58, 0.35, "أبقار في الثلث الأخير من الحمل"),
        "صيانة": (6.8, 9.8, 52.0, 42.0, 27.0, 2.8, 8.5, 0.40, 0.25, "صيانة أبقار بالغة"),
    }
    row = table.get(state_type, table["حليب_متوسط"])
    return AnimalRequirement(*row, note=f"الوزن: {weight_kg:.0f} كجم — NRC (2001)")


def get_sheep_requirements(state_type: str, is_male: bool = False, weight_kg: float = 50.0, litter_size: int = 1) -> AnimalRequirement:
    table = {
        "تسمين_مكثف": (11.5, 15.5, 68.0, 28.0, 17.0, 3.8, 7.0, 0.65, 0.36, "تسمين حملان مكثف"),
        "تسمين_عادي": (9.5, 13.0, 60.0, 34.0, 22.0, 3.2, 8.0, 0.50, 0.30, "تسمين حملان عادي"),
        "حملان_تيد": (12.0, 16.0, 70.0, 26.0, 16.0, 4.0, 6.8, 0.70, 0.38, "حملان فطام وتسمين مبكر"),
        "مرضعات": (11.0, 14.5 + (litter_size - 1) * 1.2, 62.0, 34.0, 21.0, 3.5, 8.0, 0.65, 0.38, "نعاج مرضعات"),
        "حامل_أخير": (9.5, 13.0, 58.0, 36.0, 23.0, 3.2, 8.0, 0.55, 0.32, "نعاج في الحمل المتأخر"),
        "حامل_متوسط": (8.0, 11.2, 54.0, 40.0, 25.0, 3.0, 8.5, 0.45, 0.28, "نعاج في الحمل المتوسط"),
        "صيانة": (6.5, 9.5, 48.0, 44.0, 28.0, 2.5, 8.5, 0.38, 0.24, "صيانة أغنام"),
    }
    row = table.get(state_type, table["تسمين_عادي"])
    sex_lbl = "ذكر" if is_male else "أنثى"
    return AnimalRequirement(*row, note=f"{sex_lbl} — {weight_kg:.0f} كجم — NRC (2007)")


def get_goat_requirements(state_type: str, is_male: bool = False, milk_yield: float = 2.0) -> AnimalRequirement:
    table = {
        "تسمين_جديان": (11.0, 15.0, 66.0, 30.0, 18.0, 3.6, 7.5, 0.60, 0.35, "تسمين جديان"),
        "تيوس": (8.5, 12.0, 56.0, 38.0, 24.0, 3.0, 8.0, 0.45, 0.28, "تيوس"),
        "حلابة_عالي": (12.5, 16.5 + max(0.0, (milk_yield - 2.0) * 0.4), 65.0, 32.0, 20.0, 3.8, 7.5, 0.65, 0.38, "ماعز حلابة عالية"),
        "حلابة_متوسط": (10.5, 14.2, 60.0, 35.0, 22.0, 3.4, 8.0, 0.55, 0.32, "ماعز حلابة متوسطة"),
        "حامل_أخير": (9.2, 12.8, 57.0, 37.0, 23.0, 3.2, 8.0, 0.55, 0.32, "ماعز حامل أخير"),
        "صيانة": (6.8, 9.8, 50.0, 42.0, 27.0, 2.6, 8.5, 0.40, 0.25, "صيانة ماعز"),
    }
    row = table.get(state_type, table["حلابة_متوسط"])
    return AnimalRequirement(*row, note="NRC (2007)")


def get_camel_requirements(state_type: str, weight_kg: float = 400.0, milk_yield: float = 5.0) -> AnimalRequirement:
    table = {
        "نمو": (10.0, 14.0, 62.0, 36.0, 23.0, 3.2, 8.0, 0.55, 0.32, "نمو حيران الإبل"),
        "تسمين": (9.5, 13.5, 64.0, 35.0, 22.0, 3.4, 7.5, 0.50, 0.30, "تسمين الإبل"),
        "حليب": (10.5, 14.5, 62.0, 36.0, 23.0, 3.2, 8.0, 0.58, 0.35, "نوق حلابة"),
        "سباق": (11.0, 15.0, 68.0, 32.0, 20.0, 3.6, 7.0, 0.60, 0.36, "إبل السباق"),
        "صيانة": (6.5, 9.5, 50.0, 44.0, 28.0, 2.5, 8.5, 0.40, 0.25, "صيانة الإبل"),
    }
    row = table.get(state_type, table["صيانة"])
    return AnimalRequirement(*row, note=f"{weight_kg:.0f} كجم — FAO (2010)")


def get_horse_requirements(state_type: str, weight_kg: float = 450.0) -> AnimalRequirement:
    table = {
        "رياضة_مكثف": (10.5, 14.0, 66.0, 32.0, 20.0, 3.8, 7.5, 0.65, 0.40, "خيول رياضية جهد مكثف"),
        "رياضة_عادي": (9.0, 12.2, 60.0, 35.0, 22.0, 3.4, 7.5, 0.55, 0.35, "خيول رياضية جهد عادي"),
        "نمو_أمهار": (11.5, 15.5, 65.0, 30.0, 18.0, 3.5, 7.5, 0.75, 0.45, "نمو أمهار"),
        "مرضعات": (11.0, 14.8, 63.0, 33.0, 21.0, 3.6, 7.5, 0.70, 0.42, "أفراس مرضعات"),
        "صيانة": (6.8, 9.8, 50.0, 42.0, 27.0, 2.8, 8.0, 0.40, 0.25, "صيانة خيول"),
    }
    row = table.get(state_type, table["صيانة"])
    return AnimalRequirement(*row, note=f"{weight_kg:.0f} كجم — NRC (2007)")


def get_poultry_requirements(strain: str, age_weeks: int = 1) -> AnimalRequirement:
    if strain == "بياض":
        return AnimalRequirement(15.5, 18.0, 72.0, 12.0, 5.0, 4.0, 12.0, 3.80, 0.45, "دواجن بياض", "NRC (1994)")
    if age_weeks <= 2:
        return AnimalRequirement(20.0, 23.0, 76.0, 10.0, 4.0, 5.0, 6.5, 1.00, 0.48, "دواجن لاحم بادي", "NRC (1994)")
    if age_weeks <= 4:
        return AnimalRequirement(18.5, 21.0, 76.0, 10.0, 4.0, 5.2, 6.0, 0.90, 0.44, "دواجن لاحم نامي", "NRC (1994)")
    return AnimalRequirement(17.0, 19.5, 75.0, 11.0, 4.5, 5.5, 5.8, 0.85, 0.40, "دواجن لاحم ناهي", "NRC (1994)")


def get_quail_requirements(q_type: str, age_weeks: int = 1) -> AnimalRequirement:
    if q_type == "بياض":
        return AnimalRequirement(17.5, 20.5, 72.0, 12.0, 5.0, 4.2, 10.5, 2.80, 0.45, "سمان بياض", "NRC (1994)")
    return AnimalRequirement(21.0, 24.5, 75.0, 10.0, 4.0, 4.8, 6.5, 0.90, 0.42, "سمان تسمين", "NRC (1994)")


def get_fish_requirements(species: str, stage: str) -> AnimalRequirement:
    if "بادئ" in stage or "زريعة" in stage:
        return AnimalRequirement(32.0, 40.0, 72.0, 8.0, 3.0, 8.0, 10.0, 1.40, 0.80, f"{species} — بادئ زريعة", "NRC (2011)")
    if "نمو" in stage:
        return AnimalRequirement(25.0, 32.0, 70.0, 9.0, 3.5, 7.0, 9.0, 1.20, 0.70, f"{species} — نمو", "NRC (2011)")
    return AnimalRequirement(22.0, 28.0, 68.0, 10.0, 4.0, 6.5, 8.5, 1.10, 0.65, f"{species} — تسمين", "NRC (2011)")


def get_rabbit_requirements(state_type: str, weight_kg: float = 4.0) -> AnimalRequirement:
    table = {
        "تسمين": (13.0, 16.5, 64.0, 30.0, 17.0, 3.5, 7.5, 0.80, 0.45, "تسمين أرانب"),
        "حليب": (14.0, 18.0, 66.0, 28.0, 15.0, 4.0, 8.0, 1.00, 0.55, "أمهات أرانب مرضعات"),
        "صيانة": (10.0, 13.0, 56.0, 34.0, 20.0, 2.8, 7.5, 0.60, 0.35, "صيانة أرانب"),
    }
    row = table.get(state_type, table["تسمين"])
    return AnimalRequirement(*row, note=f"{weight_kg:.1f} كجم")


def requirement_to_standard(req: AnimalRequirement) -> Dict[str, float]:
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


def get_default_selections(animal: str, prod: str, req: AnimalRequirement) -> List[str]:
    if animal in ("أبقار", "أغنام", "ماعز", "إبل", "خيول"):
        return ["ذرة صفراء", "شعير مطحون", "كسب فول صويا 44%", "نخالة قمح (ردة)", "دريس برسيم حجازي", "الحجر الجيري", "فوسفات ثنائي الكالسيوم", "ملح الطعام", "بريمكس مجترات"]
    if animal in ("دواجن", "سمان"):
        return ["ذرة صفراء", "كسب فول صويا 48%", "زيت فول الصويا", "الحجر الجيري", "فوسفات ثنائي الكالسيوم", "ملح الطعام", "بريمكس تسمين دواجن", "ليسين نقي", "ميثيونين نقي"]
    if animal == "أسماك":
        return ["كسب فول صويا 44%", "مسحوق أسماك 60%", "قمح محلي", "زيت السمك (Fish Oil)", "بريمكس أسماك", "فوسفات ثنائي الكالسيوم"]
    return ["ذرة صفراء", "كسب فول صويا 44%", "دريس برسيم حجازي", "نخالة قمح (ردة)", "الحجر الجيري", "فوسفات ثنائي الكالسيوم", "ملح الطعام"]


def compute_formula_nutrients(formula: Dict[str, float]) -> Dict[str, float]:
    lookup = _get_ingredient_lookup()
    total_pct = sum(max(0.0, float(v or 0.0)) for v in (formula or {}).values())
    if total_pct <= 0:
        return {"DP": 0.0, "CP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0}
    keys = ["DP", "CP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P"]
    out = {k: 0.0 for k in keys}
    for ing, pct in (formula or {}).items():
        w = max(0.0, float(pct or 0.0)) / total_pct
        info = lookup.get(ing) or {}
        for k in keys:
            out[k] += w * float(info.get(k, 0.0) or 0.0)
    return {k: round(v, 3) for k, v in out.items()}


def evaluate_difference(diff_pct: float, standard_value: float = 0.0) -> Dict:
    ad = abs(float(diff_pct or 0.0))
    if ad <= 5.0:
        return {"label": "مثالي ✅", "score": 100.0}
    if ad <= 12.0:
        return {"label": "جيد جداً 👍", "score": 85.0}
    if ad <= 22.0:
        return {"label": "مقبول ⚠️", "score": 70.0}
    return {"label": "يحتاج تعديل ❌", "score": 45.0}


def evaluate_quality_weighted(formula: Dict[str, float], standard: Dict[str, float], animal: str = "") -> Tuple[float, Dict]:
    actual = compute_formula_nutrients(formula)
    weights = {"CP": 0.25, "DP": 0.20, "SE": 0.25, "Ca": 0.15, "P": 0.15}
    total_w = 0.0
    weighted_sum = 0.0
    details = {}
    for k, w in weights.items():
        sv = float((standard or {}).get(k, 0.0) or 0.0)
        if sv <= 0:
            continue
        cv = float(actual.get(k, 0.0) or 0.0)
        pct_diff = ((cv - sv) / sv) * 100.0
        ev = evaluate_difference(pct_diff, sv)
        weighted_sum += w * ev["score"]
        total_w += w
        details[k] = ev
    score = (weighted_sum / total_w) if total_w > 0 else 75.0
    return round(min(100.0, max(0.0, score)), 1), details


def auto_formulate_smart(
    selected_ingredients: List[str],
    prices: Dict[str, float],
    standard: Dict[str, float],
    standard_key: str = "",
    basis: str = "DP",
    min_quality: float = 70.0,
    animal_type: str = "",
    production_type: str = "",
) -> Dict:
    lookup = _get_ingredient_lookup()
    ings = [i for i in (selected_ingredients or []) if i in lookup]
    if len(ings) < 2:
        return {"success": False, "message": "يلزم اختيار مكونين على الأقل من المكتبة"}

    n = len(ings)
    c = np.array([float((prices or {}).get(i, lookup[i].get("price", 300.0))) for i in ings], dtype=float)
    target_prot_key = "DP" if basis == "DP" and float(standard.get("DP", 0.0) or 0.0) > 0 else "CP"
    target_p = float(standard.get(target_prot_key, 15.0) or 15.0)
    target_se = float(standard.get("SE", 65.0) or 65.0)

    prot_vec = np.array([float(lookup[i].get(target_prot_key, 0.0) or 0.0) for i in ings], dtype=float)
    se_vec = np.array([float(lookup[i].get("SE", 0.0) or 0.0) for i in ings], dtype=float)

    x0 = np.ones(n, dtype=float) / n
    bounds = [(0.0, 1.0)] * n

    if SCIPY_AVAILABLE and callable(minimize):
        def obj(x):
            cost_norm = np.dot(c, x) / max(float(np.max(c)), 1.0)
            p_err = ((np.dot(prot_vec, x) - target_p) / max(target_p, 1.0)) ** 2
            s_err = ((np.dot(se_vec, x) - target_se) / max(target_se, 1.0)) ** 2
            return 0.35 * cost_norm + 0.35 * p_err + 0.30 * s_err

        cons = [{"type": "eq", "fun": lambda x: np.sum(x) - 1.0}]
        res = minimize(obj, x0, method="SLSQP", bounds=bounds, constraints=cons)
        w = res.x if (res is not None and res.success and res.x is not None) else x0
    else:
        w = x0

    w = np.clip(w, 0.0, 1.0)
    w = w / np.sum(w) if np.sum(w) > 0 else x0

    formula = {ings[idx]: round(float(w[idx] * 100.0), 2) for idx in range(n) if float(w[idx] * 100.0) >= 0.05}
    if not formula:
        formula = {ings[0]: 60.0, ings[1]: 40.0}
    tot = sum(formula.values())
    formula = {k: round(v * 100.0 / tot, 2) for k, v in formula.items()}

    actual = compute_formula_nutrients(formula)
    cost = sum((pct / 100.0) * float((prices or {}).get(ing, lookup[ing].get("price", 300.0))) for ing, pct in formula.items())
    quality, _ = evaluate_quality_weighted(formula, standard, animal_type)

    return {
        "success": True,
        "formula": formula,
        "actual_nutrients": actual,
        "cost": round(cost, 2),
        "quality_score": quality,
        "meets_standard": quality >= float(min_quality or 70.0),
    }


def match_ingredient_name(raw_name: str) -> Optional[str]:
    clean = re.sub(r"[0-9.%]+", "", str(raw_name or "")).strip()
    if not clean:
        return None
    lookup = _get_ingredient_lookup()
    if clean in lookup:
        return clean
    for name in lookup:
        if clean in name or name in clean:
            return name
    return None


def _parse_ingredients_from_text(text: str) -> Dict[str, float]:
    out: Dict[str, float] = {}
    for line in str(text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.search(r"(.+?)\s+([0-9]+(?:\.[0-9]+)?)\s*%?\s*$", line)
        if m:
            raw_n, val_s = m.group(1).strip(), m.group(2)
            matched = match_ingredient_name(raw_n) or raw_n
            val = float(val_s)
            if val > 0:
                out[matched] = out.get(matched, 0.0) + val
    return out


def analyze_existing_formula(formula: Dict[str, float], animal_type: str, production_type: str) -> Dict:
    if not formula:
        return {"success": False, "message": "التركيبة فارغة"}
    tot = sum(max(0.0, float(v or 0.0)) for v in formula.values())
    if tot <= 0:
        return {"success": False, "message": "النسب غير صالحة"}
    norm_f = {k: round(max(0.0, float(v or 0.0)) * 100.0 / tot, 2) for k, v in formula.items() if float(v or 0.0) > 0}
    actual = compute_formula_nutrients(norm_f)

    req_map = {
        "أبقار": lambda: get_cattle_requirements(production_type or "حليب_متوسط"),
        "أغنام": lambda: get_sheep_requirements(production_type or "تسمين_عادي"),
        "ماعز": lambda: get_goat_requirements(production_type or "حلابة_متوسط"),
        "إبل": lambda: get_camel_requirements(production_type or "صيانة"),
        "خيول": lambda: get_horse_requirements(production_type or "صيانة"),
        "دواجن": lambda: get_poultry_requirements(production_type or "لاحم", 2),
        "سمان": lambda: get_quail_requirements(production_type or "تسمين", 2),
        "أسماك": lambda: get_fish_requirements("البلطي النيلي", production_type or "نمو"),
        "أرانب": lambda: get_rabbit_requirements(production_type or "تسمين"),
    }
    req = req_map.get(animal_type, lambda: get_cattle_requirements("حليب_متوسط"))()
    std = requirement_to_standard(req)
    quality, _ = evaluate_quality_weighted(norm_f, std, animal_type)

    lookup = _get_ingredient_lookup()
    cost_per_ton = sum((pct / 100.0) * float((lookup.get(ing) or {}).get("price", 300.0)) for ing, pct in norm_f.items())

    comp = []
    for k, lab in [("CP", "بروتين خام"), ("DP", "بروتين مهضوم"), ("SE", "طاقة SE"), ("Ca", "كالسيوم"), ("P", "فسفور")]:
        sv = float(std.get(k, 0.0) or 0.0)
        cv = float(actual.get(k, 0.0) or 0.0)
        diff = cv - sv
        dpct = (diff / sv * 100.0) if sv > 0 else 0.0
        ev = evaluate_difference(dpct, sv)
        comp.append({"العنصر": lab, "المعيار": sv, "المحسوب": cv, "الفرق": diff, "الفرق %": dpct, "التقييم": ev["label"]})

    ca_p = (actual["Ca"] / actual["P"]) if actual["P"] > 0 else 0.0
    e_share = min(100.0, actual["SE"] * 0.9)
    p_share = min(100.0, actual["CP"] * 2.5)

    return {
        "success": True,
        "formula": norm_f,
        "standard": std,
        "actual": actual,
        "cost_per_ton": round(cost_per_ton, 2),
        "quality_score": quality,
        "ca_p_ratio": round(ca_p, 2),
        "energy_share_pct": round(e_share, 1),
        "protein_share_pct": round(p_share, 1),
        "comparison": comp,
        "animal_type": animal_type,
        "production_type": production_type,
        "references": get_references(animal_type, production_type),
    }


def get_references(animal_type: str, production_type: str = "") -> Dict:
    primary_map = {
        "أبقار": "NRC (2001) Nutrient Requirements of Dairy Cattle",
        "أغنام": "NRC (2007) Nutrient Requirements of Small Ruminants",
        "ماعز": "NRC (2007) Nutrient Requirements of Small Ruminants",
        "إبل": "FAO (2010) Camel Nutrition Guidelines",
        "خيول": "NRC (2007) Nutrient Requirements of Horses + MWPS-1",
        "دواجن": "NRC (1994) Nutrient Requirements of Poultry",
        "سمان": "NRC (1994) Nutrient Requirements of Poultry",
        "أسماك": "NRC (2011) Nutrient Requirements of Fish and Shrimp",
        "أرانب": "NRC / INRA Rabbit Nutrition Standards",
    }
    return {
        "primary": primary_map.get(animal_type, "NRC Nutrition Standards"),
        "table": f"{animal_type} — {production_type or 'عام'}",
        "secondary": GENERAL_REFERENCES[:3],
    }


def get_reference_equations(animal_type: str, production_type: str = "") -> Dict:
    return {
        "source": get_references(animal_type, production_type)["primary"],
        "نسبة الكالسيوم للفسفور (Ca:P)": "Ca:P = Ca (%) / P (%)",
        "تقدير الطاقة الممثلة (ME)": "ME (kcal/kg) ≈ SE × 41",
        "example": "نسبة Ca:P المتوازنة للمجترات غالباً بين 1.5:1 و 2.5:1.",
    }


def _get_requirement_for_nlp(animal_type: str, production_type: str) -> Dict[str, float]:
    res = analyze_existing_formula({"ذرة صفراء": 60.0, "كسب فول صويا 44%": 40.0}, animal_type, production_type)
    std = res.get("standard") or {"CP": 15.0, "DP": 11.0, "SE": 65.0}
    return {
        "ME": float(std.get("SE", 65.0)) * 41.0,
        "CP": float(std.get("CP", 15.0)),
        "DP": float(std.get("DP", 11.0)),
    }


def nlp_optimize_feed(
    selected_ingredients: List[str],
    ing_data: Dict[str, Dict],
    prices: Dict[str, float],
    animal_type: str = "",
    production_type: str = "",
    price_product: float = 2.5,
) -> Dict:
    ings = [i for i in (selected_ingredients or []) if i in (ing_data or {})]
    if len(ings) < 2:
        return {"success": False, "message": "اختر مكونين على الأقل"}
    req = _get_requirement_for_nlp(animal_type, production_type)
    target_cp = float(req.get("CP", 15.0))
    target_me = float(req.get("ME", 2500.0))

    n = len(ings)
    c_kg = np.array([float((prices or {}).get(i, (ing_data[i] or {}).get("price", 300.0))) / 1000.0 for i in ings], dtype=float)
    cp_v = np.array([float((ing_data[i] or {}).get("CP", 0.0)) for i in ings], dtype=float)
    me_v = np.array([float((ing_data[i] or {}).get("SE", 0.0)) * 41.0 for i in ings], dtype=float)

    x0 = np.ones(n, dtype=float) / n
    bounds = [(0.0, 1.0)] * n
    if SCIPY_AVAILABLE and callable(minimize):
        def loss(x):
            cost_k = np.dot(c_kg, x)
            cp_pen = ((np.dot(cp_v, x) - target_cp) / max(target_cp, 1.0)) ** 2
            me_pen = ((np.dot(me_v, x) - target_me) / max(target_me, 1.0)) ** 2
            return cost_k + 0.5 * cp_pen + 0.5 * me_pen

        res = minimize(loss, x0, method="SLSQP", bounds=bounds, constraints=[{"type": "eq", "fun": lambda x: np.sum(x) - 1.0}])
        w = res.x if (res is not None and res.success and res.x is not None) else x0
    else:
        w = x0

    w = np.clip(w, 0.0, 1.0)
    w = w / np.sum(w) if np.sum(w) > 0 else x0
    final_cost = float(np.dot(c_kg, w))
    final_me = float(np.dot(me_v, w))
    final_cp = float(np.dot(cp_v, w))
    profit = float(price_product) - final_cost
    formula = {ings[idx]: round(float(w[idx] * 100.0), 2) for idx in range(n) if float(w[idx] * 100.0) >= 0.05}

    return {
        "success": True,
        "formula": formula,
        "final_cost": round(final_cost, 4),
        "final_me": round(final_me, 1),
        "final_cp": round(final_cp, 2),
        "max_profit": round(profit, 4),
        "strategy": "SLSQP غير خطي",
    }


MILK_REPLACER_STANDARDS: Dict[str, Dict] = {
    "عجول أبقار": {"CP": 22.0, "Fat": 16.0, "Lactose": 44.0, "Ca": 0.90, "P": 0.70},
    "حملان أغنام": {"CP": 24.0, "Fat": 22.0, "Lactose": 40.0, "Ca": 1.00, "P": 0.75},
    "جديان ماعز": {"CP": 24.0, "Fat": 20.0, "Lactose": 41.0, "Ca": 0.95, "P": 0.72},
}

MILK_REPLACER_INGREDIENTS: Dict[str, Dict] = {
    "حليب فرز مجفف": {"CP": 34.0, "Fat": 1.0, "Lactose": 51.0, "Ca": 1.25, "P": 1.00, "price": 2.60, "max": 60.0},
    "شرش لبن حلو مجفف": {"CP": 12.5, "Fat": 1.0, "Lactose": 72.0, "Ca": 0.50, "P": 0.65, "price": 1.40, "max": 50.0},
    "دهن نباتي / شحم معالج": {"CP": 0.0, "Fat": 98.0, "Lactose": 0.0, "Ca": 0.0, "P": 0.0, "price": 2.20, "max": 25.0},
    "بروتين صويا معزول / مركز": {"CP": 65.0, "Fat": 2.0, "Lactose": 0.0, "Ca": 0.25, "P": 0.70, "price": 2.90, "max": 20.0},
    "فوسفات ثنائي الكالسيوم نقي": {"CP": 0.0, "Fat": 0.0, "Lactose": 0.0, "Ca": 23.0, "P": 18.0, "price": 1.20, "max": 3.0},
}


def formulate_milk_replacer(animal_label: str, total_kg: float, selected_names: List[str]) -> Dict:
    std = MILK_REPLACER_STANDARDS.get(animal_label, {"CP": 22.0, "Fat": 16.0, "Lactose": 44.0, "Ca": 0.90, "P": 0.70})
    valid = [n for n in (selected_names or []) if n in MILK_REPLACER_INGREDIENTS]
    if len(valid) < 3:
        return {"success": False, "message": "اختر 3 مكونات على الأقل"}
    n = len(valid)
    pct = 100.0 / n
    formula = {name: round(pct, 2) for name in valid}
    cp = sum((pct / 100.0) * MILK_REPLACER_INGREDIENTS[k]["CP"] for k in valid)
    fat = sum((pct / 100.0) * MILK_REPLACER_INGREDIENTS[k]["Fat"] for k in valid)
    ca = sum((pct / 100.0) * MILK_REPLACER_INGREDIENTS[k]["Ca"] for k in valid)
    p = sum((pct / 100.0) * MILK_REPLACER_INGREDIENTS[k]["P"] for k in valid)
    cost_100 = sum(pct * MILK_REPLACER_INGREDIENTS[k]["price"] for k in valid)
    quality = max(55.0, min(95.0, 100.0 - abs(cp - std["CP"]) * 1.5 - abs(fat - std["Fat"]) * 1.2))
    return {
        "success": True,
        "animal": animal_label,
        "total_kg": float(total_kg),
        "formula": formula,
        "quality_score": round(quality, 1),
        "ca_p_ratio": round((ca / p) if p > 0 else 0.0, 2),
        "cost_per_100kg": round(cost_100, 2),
    }


def _preprocess_image_variants(img_bytes: bytes) -> List:
    if not PIL_AVAILABLE:
        return []
    try:
        im = Image.open(io.BytesIO(img_bytes)).convert("L")
        return [im]
    except Exception:
        return []


def _extract_with_confidence(img_bytes: bytes) -> Tuple[str, float]:
    if not OCR_AVAILABLE or pytesseract is None or not PIL_AVAILABLE:
        return "", 0.0
    try:
        variants = _preprocess_image_variants(img_bytes)
        if not variants:
            return "", 0.0
        txt = pytesseract.image_to_string(variants[0], lang="ara+eng")
        return str(txt or ""), 75.0 if txt else 0.0
    except Exception:
        return "", 0.0


def extract_ingredients_from_image(img_bytes: bytes) -> Dict:
    raw_text, conf = _extract_with_confidence(img_bytes)
    parsed = _parse_ingredients_from_text(raw_text)
    if not parsed:
        return {"success": False, "count": 0, "raw_text": raw_text, "message": "لم يتم التعرف على مكونات واضحة في الصورة"}
    return {"success": True, "count": len(parsed), "ingredients": parsed, "raw_text": raw_text, "confidence": conf}


def render_ocr_correction_ui(ings: Dict[str, float]) -> Dict[str, float]:
    import streamlit as st
    import pandas as pd

    df = pd.DataFrame([{"المادة": k, "النسبة %": float(v or 0.0)} for k, v in (ings or {}).items()])
    ed = st.data_editor(df, num_rows="dynamic", use_container_width=True, hide_index=True, key="ocr_edit_tbl")
    out: Dict[str, float] = {}
    for _, r in ed.iterrows():
        m = str(r.get("المادة", "") or "").strip()
        val = float(r.get("النسبة %", 0.0) or 0.0)
        if m and val > 0:
            out[m] = val
    return out


def create_colorful_bar_chart(std_d: Dict, act_d: Dict) -> Optional[bytes]:
    if not PIL_AVAILABLE or not isinstance(std_d, dict) or not isinstance(act_d, dict):
        return None
    try:
        keys = [k for k in std_d.keys() if k in act_d][:5]
        if not keys:
            return None
        w, h = 640, 360
        img = Image.new("RGB", (w, h), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        font = _load_pil_arabic_font(15)
        _draw_centered_ar_text(draw, (w / 2, 28), "مقارنة المعيار والمحسوب", font, (27, 94, 32))
        max_v = max([1.0] + [float(std_d[k] or 0) for k in keys] + [float(act_d[k] or 0) for k in keys])
        step_x = (w - 100) / len(keys)
        for idx, k in enumerate(keys):
            x0 = 60 + idx * step_x
            sv = float(std_d[k] or 0)
            av = float(act_d[k] or 0)
            sh = (sv / max_v) * 210
            ah = (av / max_v) * 210
            draw.rectangle([x0, 290 - sh, x0 + 22, 290], fill=(21, 101, 192))
            draw.rectangle([x0 + 26, 290 - ah, x0 + 48, 290], fill=(46, 125, 50))
            _draw_centered_ar_text(draw, (x0 + 24, 315), str(k), font, (30, 30, 30))
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None


def create_colorful_pie_chart(formula: Dict[str, float]) -> Optional[bytes]:
    if not PIL_AVAILABLE or not formula:
        return None
    try:
        w, h = 520, 340
        img = Image.new("RGB", (w, h), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        font = _load_pil_arabic_font(14)
        _draw_centered_ar_text(draw, (w / 2, 24), "توزيع نسب المكونات", font, (27, 94, 32))
        palette = [(46, 125, 50), (21, 101, 192), (230, 81, 0), (106, 27, 154), (0, 137, 123), (198, 40, 40)]
        tot = sum(max(0.0, float(v or 0.0)) for v in formula.values()) or 1.0
        ang = 0.0
        for idx, (k, v) in enumerate(formula.items()):
            span = (max(0.0, float(v or 0.0)) / tot) * 360.0
            draw.pieslice([80, 60, 280, 260], start=ang, end=ang + span, fill=palette[idx % len(palette)])
            ang += span
            if idx < 8:
                _draw_centered_ar_text(draw, (395, 80 + idx * 28), f"{k}: {float(v or 0):.1f}%", font, palette[idx % len(palette)])
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None


def create_radar_chart(std_d: Dict, act_d: Dict) -> Optional[bytes]:
    return create_colorful_bar_chart(std_d, act_d)


def create_gauge_chart(quality: float) -> Optional[bytes]:
    if not PIL_AVAILABLE:
        return None
    try:
        w, h = 420, 220
        img = Image.new("RGB", (w, h), (255, 255, 255))
        draw = ImageDraw.Draw(img)
        font = _load_pil_arabic_font(20)
        q = max(0.0, min(100.0, float(quality or 0.0)))
        col = (27, 94, 32) if q >= 70.0 else (198, 40, 40)
        draw.rectangle([40, 90, 380, 130], fill=(230, 230, 230))
        draw.rectangle([40, 90, 40 + int(3.4 * q), 130], fill=col)
        _draw_centered_ar_text(draw, (w / 2, 55), f"مؤشر الجودة: {q:.1f}%", font, col)
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        return None


def create_ca_p_ratio_chart(ca_val: float, p_val: float) -> Optional[bytes]:
    return create_colorful_bar_chart({"Ca": ca_val, "P": p_val}, {"Ca": ca_val, "P": p_val})


def create_nlp_profit_curve(result: Dict, sels: List[str], ing_data: Dict, prices: Dict):
    if not PLOTLY_AVAILABLE:
        return None
    try:
        base_cost = float(result.get("final_cost", 1.0) or 1.0)
        xs = [round(1.0 + i * 0.2, 2) for i in range(11)]
        ys = [round(p - base_cost, 4) for p in xs]
        fig = go.Figure(data=[go.Scatter(x=xs, y=ys, mode="lines+markers", name="الربح/كجم")])
        fig.update_layout(title="منحنى الربحية حسب سعر المنتج ($/كجم)", xaxis_title="سعر المنتج ($/كجم)", yaxis_title="هامش الربح ($/كجم)")
        return fig
    except Exception:
        return None


def chart_fig_to_png_bytes(fig) -> Optional[bytes]:
    if fig is None:
        return None
    try:
        return fig.to_image(format="png")
    except Exception:
        return None


class _PDFGenerator:
    def _draw_page(self, canvas, doc):
        if not REPORTLAB_AVAILABLE:
            return
        try:
            font_name = _get_font_name()
            canvas.saveState()
            canvas.setFont(font_name, 10)
            canvas.setFillColor(HexColor("#1b5e20"))
            canvas.drawRightString(A4[0] - 40, A4[1] - 45, _safe_ar(f"{APP_NAME} — {SUPERVISOR}"))
            canvas.drawRightString(A4[0] - 40, 35, _safe_ar(f"{DUA_SHORT} | صفحة {doc.page}"))
            canvas.restoreState()
        except Exception:
            pass

    def _add_references_page(self, story: list, animal_type: str, prod_type: str):
        if not REPORTLAB_AVAILABLE or not isinstance(story, list):
            return
        try:
            font_name = _get_font_name()
            story.append(Spacer(1, 14))
            story.append(Paragraph(_safe_ar("المراجع العلمية المعتمدة"), ParagraphStyle("ref_h", fontName=font_name, fontSize=14, alignment=TA_RIGHT, textColor=HexColor("#1b5e20"))))
            for ref in GENERAL_REFERENCES:
                story.append(Paragraph(_safe_ar(f"• {ref}"), ParagraphStyle("ref_i", fontName=font_name, fontSize=10, alignment=TA_RIGHT, spaceAfter=4)))
        except Exception:
            pass

    def generate_report(
        self,
        formula: Dict[str, float],
        requirement: AnimalRequirement,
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
            doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=70, bottomMargin=65)
            story = [
                Paragraph(_safe_ar(f"تقرير تركيبة علفية — {animal_type} ({breed})"), ParagraphStyle("t1", fontName=font_name, fontSize=17, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), spaceAfter=10)),
                Paragraph(_safe_ar(f"الجودة: {quality_score:.1f}% | التكلفة: ${cost:.2f}/طن | الأساس: {protein_basis}"), ParagraphStyle("t2", fontName=font_name, fontSize=11, alignment=TA_RIGHT, spaceAfter=10)),
            ]
            rows = [[_safe_ar("النسبة %"), _safe_ar("المكوّن")]]
            for ing, pct in (formula or {}).items():
                rows.append([f"{float(pct or 0):.2f}%", _safe_ar(ing)])
            tbl = Table(rows, colWidths=[140, 350])
            tbl.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), HexColor("#e8f5e9")), ("GRID", (0, 0), (-1, -1), 0.6, HexColor("#bdbdbd")), ("FONTNAME", (0, 0), (-1, -1), font_name), ("ALIGN", (0, 0), (-1, -1), "RIGHT"), ("PADDING", (0, 0), (-1, -1), 6)]))
            story.append(tbl)
            _append_pdf_stamp_and_photo_block(story, font_name, SUPERVISOR, SUPERVISOR_TITLE)
            self._add_references_page(story, animal_type, breed)
            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buf.seek(0)
            return buf.getvalue()
        except Exception:
            return None

    def generate_ocr_report(self, ings: Dict, nut: Dict, raw_text: str = "") -> Optional[bytes]:
        if not REPORTLAB_AVAILABLE:
            return None
        try:
            font_name = _get_font_name()
            buf = io.BytesIO()
            doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=70, bottomMargin=65)
            story = [
                Paragraph(_safe_ar("تقرير استخراج المكونات بالصور (OCR)"), ParagraphStyle("o1", fontName=font_name, fontSize=16, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), spaceAfter=10)),
            ]
            for k, v in (ings or {}).items():
                story.append(Paragraph(_safe_ar(f"• {k}: {v}"), ParagraphStyle("o2", fontName=font_name, fontSize=11, alignment=TA_RIGHT, spaceAfter=4)))
            _append_pdf_stamp_and_photo_block(story, font_name, SUPERVISOR, SUPERVISOR_TITLE)
            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buf.seek(0)
            return buf.getvalue()
        except Exception:
            return None


pdf_gen = _PDFGenerator()


def generate_nlp_math_pdf(result: Dict, animal: str, prod: str, sels: List[str], ing_data: Dict, prices: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        font_name = _get_font_name()
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=70, bottomMargin=65)
        story = [
            Paragraph(_safe_ar(f"تقرير التحسين غير الخطي (NLP) — {animal} ({prod})"), ParagraphStyle("n1", fontName=font_name, fontSize=16, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), spaceAfter=10)),
            Paragraph(_safe_ar(f"التكلفة: ${float(result.get('final_cost', 0)):.4f}/كجم | الربح التقديري: ${float(result.get('max_profit', 0)):.4f}/كجم"), ParagraphStyle("n2", fontName=font_name, fontSize=11, alignment=TA_RIGHT, spaceAfter=10)),
        ]
        for k, v in (result.get("formula") or {}).items():
            story.append(Paragraph(_safe_ar(f"• {k}: {float(v or 0):.2f}%"), ParagraphStyle("n3", fontName=font_name, fontSize=11, alignment=TA_RIGHT, spaceAfter=4)))
        _append_pdf_stamp_and_photo_block(story, font_name, SUPERVISOR, SUPERVISOR_TITLE)
        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buf.seek(0)
        return buf.getvalue()
    except Exception:
        return None


def generate_milk_replacer_pdf(res: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        font_name = _get_font_name()
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=70, bottomMargin=65)
        story = [
            Paragraph(_safe_ar(f"تقرير بديل الحليب — {res.get('animal', '')}"), ParagraphStyle("m1", fontName=font_name, fontSize=16, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), spaceAfter=10)),
            Paragraph(_safe_ar(f"الجودة: {float(res.get('quality_score', 0)):.1f}% | تكلفة 100 كجم: ${float(res.get('cost_per_100kg', 0)):.2f}"), ParagraphStyle("m2", fontName=font_name, fontSize=11, alignment=TA_RIGHT, spaceAfter=10)),
        ]
        for k, v in (res.get("formula") or {}).items():
            story.append(Paragraph(_safe_ar(f"• {k}: {float(v or 0):.2f}%"), ParagraphStyle("m3", fontName=font_name, fontSize=11, alignment=TA_RIGHT, spaceAfter=4)))
        _append_pdf_stamp_and_photo_block(story, font_name, SUPERVISOR, SUPERVISOR_TITLE)
        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buf.seek(0)
        return buf.getvalue()
    except Exception:
        return None


def generate_lab_pdf(result: Dict, ctx: Dict = None) -> Optional[bytes]:
    ctx = ctx or {}
    return pdf_gen.generate_report(
        formula=result.get("formula") or {},
        requirement=AnimalRequirement(10.0, 14.0, 62.0, 32.0, 20.0, 3.5, 7.5, 0.6, 0.35, ctx.get("production", "تحليل")),
        animal_type=ctx.get("animal", "تحليل"),
        breed=ctx.get("production", "مختبر"),
        cost=float(result.get("cost_per_ton", 0.0) or 0.0),
        protein_basis="CP",
        quality_score=float(result.get("quality_score", 0.0) or 0.0),
    )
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
    import urllib.parse
    import streamlit as st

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
                direction: rtl; text-align: right;">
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
    import streamlit as st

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
    import streamlit as st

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
    import streamlit as st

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


def _load_first_existing_b64_uncached(paths_tuple) -> Optional[str]:
    for p in paths_tuple:
        if p and os.path.exists(p) and os.path.getsize(p) > 0:
            try:
                with open(p, "rb") as f:
                    return base64.b64encode(f.read()).decode("utf-8")
            except Exception:
                pass
    return None


try:
    import streamlit as _st_cache

    _load_first_existing_b64 = _st_cache.cache_data(ttl=3600)(_load_first_existing_b64_uncached)
except Exception:
    _load_first_existing_b64 = _load_first_existing_b64_uncached


def get_img_b64(paths) -> Optional[str]:
    if not paths:
        return None
    return _load_first_existing_b64(tuple(paths))


def get_owner_photo() -> Optional[str]:
    return _load_first_existing_b64(("24027.jpg", "owner.jpg", "owner.png", "14686.jpg"))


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
                [_safe_ar("مربط خيول علمي"), _safe_ar("النوع")],
                [_safe_ar(str(dims.get("num_horses", "—"))), _safe_ar("عدد الخيول")],
                [_safe_ar(dims.get("stall_type_ar", "—")), _safe_ar("نوع المربط")],
                [_safe_ar(dims.get("stall_dimensions", "—")), _safe_ar("أبعاد المربط")],
                [_safe_ar(f"{dims.get('rows_count', 1)} صف × {dims.get('stalls_per_row', 1)}"), _safe_ar("الصفوف")],
                [_safe_ar(f"{dims.get('total_area_m2', 0)} م²"), _safe_ar("المساحة")],
                [f"${float(dims.get('cost_total_usd', 0.0)):,.0f}", _safe_ar("التكلفة التقديرية")],
                [_safe_ar(dims.get("reference", "—")), _safe_ar("المرجع")],
            ]
        else:
            info = [
                [_safe_ar(std.get("name_ar", "—")), _safe_ar("الحيوان")],
                [_safe_ar(str(dims.get("count", "—"))), _safe_ar("العدد")],
                [_safe_ar(f"{dims.get('total_area_m2', 0)} م²"), _safe_ar("المساحة")],
                [f"${float(dims.get('cost_total_usd', 0.0)):,.0f}", _safe_ar("التكلفة التقديرية")],
            ]

        t = Table(info, colWidths=[330, 160])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (1, 0), (1, -1), HexColor("#e8f5e9")),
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
            <h4 style="color:#1b5e20; margin:0;">👑 المالك</h4>
            <p style="font-size:0.82rem;">إدارة كاملة + موافقة PDF</p></div>""",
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
# ═══════════════════════════════════════════════════════════════════════
# الجزء ٤ — الواجهة الرئيسية، التبويبات، النماذج التفاعلية، والتذييل
# ═══════════════════════════════════════════════════════════════════════

role = st.session_state.get("user_role") or "guest"
role_labels = {
    "owner": "👑 المالك",
    "specialist": "🔬 مختص",
    "guest": "👥 زائر",
}
role_badge = role_labels.get(role, "👥 زائر")

st.markdown('<div class="main-box" style="direction:rtl;">', unsafe_allow_html=True)

# ── الترويسة وإدارة الجلسة ──
h_col1, h_col2, h_col3 = st.columns([0.55, 0.25, 0.20])
with h_col1:
    st.markdown(
        f"<h2 style='color:#1b5e20; margin:0;'>🌾 {html.escape(str(_APP_NAME))}</h2>"
        f"<p style='color:#455a64; margin:4px 0 0 0; font-size:0.95rem;'>"
        f"{html.escape(str(_SUPERVISOR))} — {html.escape(str(_SUPERVISOR_TITLE))}</p>",
        unsafe_allow_html=True,
    )
with h_col2:
    st.markdown(
        f"<div style='text-align:center; padding:8px 12px; background:#e8f5e9; "
        f"border-radius:10px; border:1.5px solid #2e7d32; font-weight:700; color:#1b5e20;'>"
        f"{role_badge}</div>",
        unsafe_allow_html=True,
    )
with h_col3:
    if st.button("🚪 خروج", use_container_width=True, key="btn_logout_v1111"):
        for k in ["approved", "user_role", "owner_attempts", "owner_lock_until"]:
            st.session_state[k] = False if k == "approved" else (None if k == "user_role" else 0)
        st.rerun()

if _DUA_VISITOR:
    st.markdown(
        f'<div class="visitor-dua-banner">🤲 {html.escape(str(_DUA_VISITOR))}</div>',
        unsafe_allow_html=True,
    )

st.markdown("---")


def _get_all_ingredients_flat() -> Dict[str, Dict]:
    lib = _g("BIG_FEEDS_LIBRARY", {})
    out: Dict[str, Dict] = {}
    if isinstance(lib, dict):
        for _, items in lib.items():
            if isinstance(items, dict):
                for k, v in items.items():
                    if isinstance(v, dict):
                        out[k] = dict(v)
    return out


def _render_formula_editor_and_analysis(tab_key: str, default_animal: str = "أبقار", default_prod: str = "حليب_متوسط"):
    all_ings = _get_all_ingredients_flat()
    ing_names = list(all_ings.keys())
    if not ing_names:
        st.warning("⚠️ مكتبة الأعلاف غير متوفرة حالياً.")
        return

    c_a, c_p = st.columns(2)
    animals = ["أبقار", "أغنام", "ماعز", "إبل", "خيول", "دواجن", "سمان", "أسماك", "أرانب"]
    a_idx = animals.index(default_animal) if default_animal in animals else 0
    with c_a:
        sel_animal = st.selectbox("🐾 نوع الحيوان", animals, index=a_idx, key=f"anim_{tab_key}")
    with c_p:
        sel_prod = st.text_input("🎯 المرحلة / الإنتاج", value=default_prod, key=f"prod_{tab_key}")

    current_f = st.session_state.get("active_formula") or {}
    default_sels = [k for k in current_f.keys() if k in all_ings]
    if not default_sels:
        default_sels = _call_if_exists(
            "get_default_selections",
            sel_animal,
            sel_prod,
            None,
            default=ing_names[: min(6, len(ing_names))],
        )
        default_sels = [k for k in (default_sels or []) if k in all_ings] or ing_names[: min(4, len(ing_names))]

    picked = st.multiselect(
        "🧪 اختر المكونات العلفية",
        options=ing_names,
        default=default_sels,
        key=f"pick_{tab_key}",
    )

    prices_custom: Dict[str, float] = {}
    pct_inputs: Dict[str, float] = {}

    if picked:
        st.markdown("#### ⚖️ تحديد النسب (%) والأسعار ($/طن)")
        n_cols = 2
        for idx, ing in enumerate(picked):
            col = st.columns(n_cols)[idx % n_cols]
            base_price = float((all_ings[ing] or {}).get("price", 300.0) or 300.0)
            init_pct = float(current_f.get(ing, round(100.0 / len(picked), 2)) or 0.0)
            with col:
                pct_val = st.number_input(
                    f"{ing} (%)",
                    min_value=0.0,
                    max_value=100.0,
                    value=min(100.0, max(0.0, init_pct)),
                    step=0.5,
                    key=f"pct_{tab_key}_{idx}_{ing}",
                )
                price_val = st.number_input(
                    f"سعر {ing} ($/طن)",
                    min_value=0.0,
                    max_value=10000.0,
                    value=base_price,
                    step=5.0,
                    key=f"prc_{tab_key}_{idx}_{ing}",
                )
                pct_inputs[ing] = pct_val
                prices_custom[ing] = price_val

    tot_pct = sum(pct_inputs.values())
    st.caption(f"مجموع النسب المدخلة حالياً: **{tot_pct:.2f}%** (يتم التطبيع تلقائياً إلى 100% عند الحساب)")

    b1, b2, b3 = st.columns(3)
    with b1:
        run_analyze = st.button("🔬 تحليل التركيبة", type="primary", use_container_width=True, key=f"btn_ana_{tab_key}")
    with b2:
        run_auto = st.button("⚡ تحسين تلقائي", use_container_width=True, key=f"btn_opt_{tab_key}")
    with b3:
        run_nlp = st.button("🧮 تحسين غير خطي (NLP)", use_container_width=True, key=f"btn_nlp_{tab_key}")

    result = st.session_state.get("lab_result")

    if run_analyze and pct_inputs:
        for k, p_val in prices_custom.items():
            if k in all_ings:
                all_ings[k]["price"] = p_val
        res = _call_if_exists("analyze_existing_formula", pct_inputs, sel_animal, sel_prod)
        if isinstance(res, dict) and res.get("success"):
            # إعادة حساب التكلفة بالأسعار المعدلة إن وجدت
            cost_adj = sum(
                (float(pct) / 100.0) * float(prices_custom.get(ing, (all_ings.get(ing) or {}).get("price", 300.0)))
                for ing, pct in (res.get("formula") or {}).items()
            )
            res["cost_per_ton"] = round(cost_adj, 2)
            st.session_state["lab_result"] = res
            st.session_state["lab_context"] = {"animal": sel_animal, "production": sel_prod}
            st.session_state["active_formula"] = dict(res.get("formula") or {})
            result = res
        else:
            st.error((res or {}).get("message", "تعذر تحليل التركيبة"))

    if run_auto and len(picked) >= 2:
        std_res = _call_if_exists("analyze_existing_formula", {"ذرة صفراء": 60.0, "كسب فول صويا 44%": 40.0}, sel_animal, sel_prod)
        std_dict = (std_res or {}).get("standard") or {"CP": 15.0, "DP": 11.0, "SE": 65.0, "Ca": 0.6, "P": 0.35}
        opt = _call_if_exists(
            "auto_formulate_smart",
            picked,
            prices_custom,
            std_dict,
            standard_key=f"{sel_animal}_{sel_prod}",
            basis="DP",
            animal_type=sel_animal,
            production_type=sel_prod,
        )
        if isinstance(opt, dict) and opt.get("success"):
            st.session_state["active_formula"] = dict(opt.get("formula") or {})
            res = _call_if_exists("analyze_existing_formula", opt.get("formula") or {}, sel_animal, sel_prod)
            if isinstance(res, dict) and res.get("success"):
                res["cost_per_ton"] = opt.get("cost", res.get("cost_per_ton", 0.0))
                res["quality_score"] = opt.get("quality_score", res.get("quality_score", 0.0))
                st.session_state["lab_result"] = res
                st.session_state["lab_context"] = {"animal": sel_animal, "production": sel_prod}
                result = res

    if run_nlp and len(picked) >= 2:
        nlp_res = _call_if_exists(
            "nlp_optimize_feed",
            picked,
            all_ings,
            prices_custom,
            sel_animal,
            sel_prod,
            2.5,
        )
        if isinstance(nlp_res, dict) and nlp_res.get("success"):
            st.session_state["active_formula"] = dict(nlp_res.get("formula") or {})
            res = _call_if_exists("analyze_existing_formula", nlp_res.get("formula") or {}, sel_animal, sel_prod)
            if isinstance(res, dict) and res.get("success"):
                res["cost_per_ton"] = round(float(nlp_res.get("final_cost", 0.0)) * 1000.0, 2)
                st.session_state["lab_result"] = res
                st.session_state["lab_context"] = {"animal": sel_animal, "production": sel_prod}
                result = res

    if isinstance(result, dict) and result.get("success"):
        q_score = float(result.get("quality_score", 0.0) or 0.0)
        c_ton = float(result.get("cost_per_ton", 0.0) or 0.0)
        ca_p = float(result.get("ca_p_ratio", 0.0) or 0.0)

        box_cls = "quality-good-v113" if q_score >= 70.0 else "quality-bad-v113"
        st.markdown(
            f'<div class="{box_cls}">'
            f'<h4 style="margin:0 0 8px 0;">📊 نتيجة التقييم — {html.escape(sel_animal)} ({html.escape(sel_prod)})</h4>'
            f'<div>مؤشر الجودة: <b>{q_score:.1f}%</b> | التكلفة: <b>${c_ton:,.2f}/طن</b> | نسبة Ca:P: <b>{ca_p:.2f}</b></div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        f_dict = result.get("formula") or {}
        if f_dict:
            st.markdown("#### 📋 التركيبة المعتمدة")
            for k, v in f_dict.items():
                st.markdown(f'<div class="formula-item">{html.escape(str(k))} — {float(v or 0):.2f}%</div>', unsafe_allow_html=True)

        comp_rows = result.get("comparison") or []
        if comp_rows:
            st.markdown("#### 🧪 مقارنة العناصر الغذائية بالمعيار")
            st.dataframe(pd.DataFrame(comp_rows), use_container_width=True, hide_index=True)

        ch1, ch2 = st.columns(2)
        with ch1:
            _render_chart_image(_call_if_exists("create_colorful_bar_chart", result.get("standard"), result.get("actual")), "المعيار مقابل المحسوب")
        with ch2:
            _render_chart_image(_call_if_exists("create_colorful_pie_chart", f_dict), "توزيع نسب المكونات")

        pdf_bytes = _call_if_exists("generate_lab_pdf", result, {"animal": sel_animal, "production": sel_prod})
        _call_if_exists(
            "render_pdf_download_with_approval",
            pdf_bytes,
            f"formula_{sel_animal}_{tab_key}.pdf",
            f"تركيبة {sel_animal} - {sel_prod}",
            role,
            st.session_state.get("chat_username", ""),
            {"animal": sel_animal, "production": sel_prod, "cost_per_ton": c_ton, "quality": q_score},
            f"{tab_key}_lab",
        )
        render_share_buttons(f_dict, sel_animal, q_score, c_ton, f"{tab_key}_sh")


def _render_barn_3d_tab(tab_key: str):
    st.markdown('<div class="section-title">🏗️ تصميم الحظائر ومربط الخيول 3D</div>', unsafe_allow_html=True)
    mode = st.radio(
        "اختر نوع المنشأة",
        ["حظائر المواشي والدواجن", "مربط الخيول العلمي"],
        horizontal=True,
        key=f"barn_mode_{tab_key}",
    )

    if mode == "مربط الخيول العلمي":
        c1, c2, c3 = st.columns(3)
        with c1:
            n_horses = st.number_input("عدد الخيول", min_value=1, max_value=60, value=8, step=1, key=f"h_cnt_{tab_key}")
        with c2:
            stall_types = list(_g("HORSE_STALL_SCIENCE", {}).keys()) or ["box_standard"]
            s_type = st.selectbox("نوع المربط", stall_types, key=f"h_st_{tab_key}")
        with c3:
            inc_srv = st.checkbox("تضمين غرف الخدمات والمخازن", value=True, key=f"h_srv_{tab_key}")

        dims = _call_if_exists("calculate_horse_barn_scientific", int(n_horses), s_type, inc_srv)
    else:
        stds = _g("BARN_DESIGN_STANDARDS", {})
        keys = list(stds.keys()) if isinstance(stds, dict) else ["دواجن_لاحم", "أبقار", "أغنام"]
        c1, c2, c3 = st.columns(3)
        with c1:
            b_key = st.selectbox("النوع / النظام", keys, key=f"b_key_{tab_key}")
        with c2:
            b_cnt = st.number_input("العدد", min_value=1, max_value=50000, value=100, step=10, key=f"b_cnt_{tab_key}")
        with c3:
            b_sys = st.selectbox("نظام التربية", ["أرضي مفتوح", "مغلق متكامل", "بطاريات"], key=f"b_sys_{tab_key}")

        dims = _call_if_exists("calculate_barn_dimensions", b_key, int(b_cnt), b_sys)

    if isinstance(dims, dict):
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("المساحة الإجمالية", f"{dims.get('total_area_m2', 0)} م²")
        m2.metric("الأبعاد (ط×ع×ذ)", f"{dims.get('length_m', 0)}×{dims.get('width_m', 0)}×{dims.get('ridge_height_m', 0)} م")
        m3.metric("الاحتياج المائي اليومي", f"{dims.get('water_per_day_L', 0)} لتر")
        m4.metric("التكلفة التقديرية", f"${float(dims.get('cost_total_usd', 0)):,.0f}")

        fig3d = _call_if_exists("create_barn_3d_figure", dims)
        if fig3d is not None:
            st.plotly_chart(fig3d, use_container_width=True, key=f"fig3d_{tab_key}")

        pdf_b = _call_if_exists("generate_barn_pdf_report", dims)
        _call_if_exists(
            "render_pdf_download_with_approval",
            pdf_b,
            f"barn_report_{tab_key}.pdf",
            f"تقرير حظيرة — {dims.get('barn_key', mode)}",
            role,
            st.session_state.get("chat_username", ""),
            {"area_m2": dims.get("total_area_m2"), "cost_usd": dims.get("cost_total_usd")},
            f"{tab_key}_barn",
        )


def _render_chat_tab(tab_key: str):
    st.markdown('<div class="section-title">💬 غرفة التواصل والنقاش</div>', unsafe_allow_html=True)
    rooms = _call_if_exists("_load_chat_rooms", default={"🌾 النقاش العام": []}) or {"🌾 النقاش العام": []}
    room_names = list(rooms.keys()) or ["🌾 النقاش العام"]

    col_r, col_u = st.columns(2)
    with col_r:
        active_room = st.selectbox("اختر الغرفة", room_names, key=f"room_sel_{tab_key}")
    with col_u:
        uname = st.text_input(
            "الاسم الظاهر",
            value=st.session_state.get("chat_username") or ("المالك" if role == "owner" else ("مختص" if role == "specialist" else "زائر")),
            key=f"uname_{tab_key}",
        )
        st.session_state["chat_username"] = uname

    if role == "owner":
        new_r = st.text_input("إضافة غرفة نقاش جديدة", key=f"new_room_{tab_key}")
        if st.button("➕ إنشاء الغرفة", key=f"btn_new_room_{tab_key}") and new_r.strip():
            if _call_if_exists("create_chat_room", new_r.strip(), default=False):
                st.success("✅ تم إنشاء الغرفة")
                st.rerun()

    msgs = (rooms.get(active_room) or [])[-50:]
    for m in msgs:
        st.markdown(
            f"<div class='formula-item'><b>{html.escape(str(m.get('user', 'مستخدم')))}</b> "
            f"<span style='color:#666; font-size:0.85rem;'>({html.escape(str(m.get('ts', '')))})</span><br>"
            f"{html.escape(str(m.get('msg', '')))}</div>",
            unsafe_allow_html=True,
        )

    txt = st.text_area("اكتب رسالتك", key=f"msg_in_{tab_key}")
    if st.button("📨 إرسال", type="primary", key=f"btn_send_{tab_key}") and txt.strip():
        if not _call_if_exists("check_rate_limit", "chat", 20, 60, default=True):
            st.warning("⚠️ تم تجاوز حد الإرسال المؤقت، انتظر قليلاً.")
        elif _call_if_exists("add_chat_message", active_room, uname, txt.strip(), default=False):
            st.rerun()


def _render_references_and_guide(tab_key: str):
    st.markdown('<div class="section-title">📚 المراجع العلمية ودليل الاستخدام</div>', unsafe_allow_html=True)
    refs = _g("GENERAL_REFERENCES", [])
    for r in refs:
        st.markdown(f"- {html.escape(str(r))}")
    eqs = _call_if_exists("get_reference_equations", "أبقار", "حليب", default={}) or {}
    if eqs:
        st.markdown("#### 📐 معادلات مرجعية")
        for k, v in eqs.items():
            st.markdown(f"- **{html.escape(str(k))}:** `{html.escape(str(v))}`")


# ── التبويبات حسب الدور ──
if role == "owner":
    tab_titles = [
        "🧪 مختبر التركيبات",
        "🏗️ الحظائر 3D",
        "📋 طلبات PDF",
        "💬 غرفة التواصل",
        "📚 المراجع والدليل",
    ]
    tabs = st.tabs(tab_titles)
    with tabs[0]:
        _render_formula_editor_and_analysis("own_lab")
    with tabs[1]:
        _render_barn_3d_tab("own_barn")
    with tabs[2]:
        _call_if_exists("render_pdf_requests_admin")
    with tabs[3]:
        _render_chat_tab("own_chat")
    with tabs[4]:
        _render_references_and_guide("own_ref")

elif role == "specialist":
    tab_titles = [
        "🧪 مختبر التركيبات",
        "🏗️ الحظائر 3D",
        "💬 غرفة التواصل",
        "📚 المراجع والدليل",
    ]
    tabs = st.tabs(tab_titles)
    with tabs[0]:
        _render_formula_editor_and_analysis("spc_lab")
    with tabs[1]:
        _render_barn_3d_tab("spc_barn")
    with tabs[2]:
        _render_chat_tab("spc_chat")
    with tabs[3]:
        _render_references_and_guide("spc_ref")

else:
    tab_titles = [
        "🧪 مختبر التركيبات",
        "💬 غرفة التواصل",
        "📚 المراجع والدليل",
    ]
    tabs = st.tabs(tab_titles)
    with tabs[0]:
        _render_formula_editor_and_analysis("gst_lab")
    with tabs[1]:
        _render_chat_tab("gst_chat")
    with tabs[2]:
        _render_references_and_guide("gst_ref")

st.markdown("</div>", unsafe_allow_html=True)

# ── التذييل وشريط الدعاء الثابت ──
st.markdown(
    f'<div class="mini-signature">{html.escape(str(_SUPERVISOR))} — {html.escape(str(_SUPERVISOR_TITLE))}</div>',
    unsafe_allow_html=True,
)
st.markdown(
    f'<div class="dua-fixed-banner">🤲 {html.escape(str(_DUA_SHORT))} — {html.escape(str(_APP_NAME))}</div>',
    unsafe_allow_html=True,
)

