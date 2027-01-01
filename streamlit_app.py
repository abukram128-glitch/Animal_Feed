# ═══════════════════════════════════════════════════════════════════════
# تاور نولجي TAWOR NOLOGY 11.11.1  ← [مصحّح: 11.11.0]
# د. عبدالقادر إسماعيل تاور
# 🕌 رحم الله والدي إسماعيل تاور وأختي ابتسام 🕌
# ═══════════════════════════════════════════════════════════════════════

import base64
import hashlib
import hmac
import io
import json
import os
import random
import re
import threading
import time as _time
import traceback
import urllib.request
import warnings
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from functools import lru_cache, wraps
from typing import Any, Dict, List, Optional, Set, Tuple, Union

import numpy as np
import pandas as pd
import streamlit as st

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────────────────────────────
# 🔊 HOOK التوجيه الصوتي (placeholder — يُستكمل في الأجزاء التالية)
# ─────────────────────────────────────────────────────────────────────
_VOICE_ENABLED: bool = True          # يُتحكَّم به من واجهة المستخدم لاحقًا
_VOICE_MUTEX = threading.Lock()      # منع تداخل الأصوات


def voice_hook(step: str, text: str = "", tab: str = "") -> None:
    """
    نقطة ربط التوجيه الصوتي.
    ستُستبدل/تُوسَّع في الأجزاء القادمة (TTS عربي / ملفات صوتية).
    """
    try:
        if not _VOICE_ENABLED:
            return
        # placeholder — لا يفعل شيئًا حاليًا
        # في الأجزاء القادمة: _speak(text or step, tab=tab)
        _ = (step, text, tab)
    except Exception:
        pass


try:
    from scipy.optimize import linprog, minimize

    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    linprog = None
    minimize = None

try:
    import plotly.express as px
    import plotly.graph_objects as go

    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

try:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib import animation, font_manager as mpl_fm
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Rectangle, Wedge
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    mpl_fm = None

try:
    from PIL import Image as PILImage, ImageDraw, ImageFont, ImageOps

    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    ImageDraw = None
    ImageFont = None
    ImageOps = None

try:
    import cv2
    import pytesseract

    OCR_AVAILABLE = True
except ImportError:
    OCR_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False

try:
    from reportlab.lib.colors import HexColor, black, white
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
    from reportlab.lib.pagesizes import A4, letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.platypus import (
        HRFlowable,
        Image as RLImage,
        KeepTogether,
        PageBreak,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

try:
    import arabic_reshaper
    from bidi.algorithm import get_display

    ARABIC_AVAILABLE = True
except ImportError:
    ARABIC_AVAILABLE = False

try:
    import qrcode

    QRCODE_AVAILABLE = True
except ImportError:
    QRCODE_AVAILABLE = False


# ═══════════════════════════════════════════════════════════════════════
# 🔤 إدارة الخطوط العربية ومعالجة النص (RTL) لـ PDF و Matplotlib
# ═══════════════════════════════════════════════════════════════════════

FONT_DIR = "fonts"
os.makedirs(FONT_DIR, exist_ok=True)


class ArabicFontManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        self.font_name = "Helvetica"
        self.font_path: Optional[str] = None
        self.mpl_font_prop = None
        self.ready = False

        paths = [
            os.path.join(FONT_DIR, "Amiri-Regular.ttf"),
            "Amiri-Regular.ttf",
            "/usr/share/fonts/truetype/amiri/Amiri-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
        for p in paths:
            if os.path.exists(p) and os.path.getsize(p) > 0:
                if self._register(p):
                    return

        try:
            url = "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Regular.ttf"
            target = os.path.join(FONT_DIR, "Amiri-Regular.ttf")
            if not os.path.exists(target) or os.path.getsize(target) == 0:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=12) as resp:
                    with open(target, "wb") as f:
                        f.write(resp.read())
            self._register(target)
        except Exception:
            pass

    def _register(self, path: str) -> bool:
        registered_any = False
        self.font_path = path

        if REPORTLAB_AVAILABLE:
            try:
                pdfmetrics.registerFont(TTFont("TaworArabic", path))
                self.font_name = "TaworArabic"
                registered_any = True
            except Exception:
                pass

        if MATPLOTLIB_AVAILABLE and mpl_fm is not None:
            try:
                mpl_fm.fontManager.addfont(path)
                self.mpl_font_prop = mpl_fm.FontProperties(fname=path)
                plt.rcParams["font.family"] = self.mpl_font_prop.get_name()
                plt.rcParams["axes.unicode_minus"] = False
                registered_any = True
            except Exception:
                pass

        self.ready = registered_any
        return registered_any


font_mgr = ArabicFontManager()


@lru_cache(maxsize=2000)
def _ar_cached(text: Optional[str]) -> str:
    if text is None:
        return ""
    s = str(text)
    if not s.strip():
        return s
    if not ARABIC_AVAILABLE:
        return s
    try:
        configuration = {
            "delete_harakat": False,
            "support_ligatures": True,
            "RIAL SIGN": True,
        }
        reshaper = arabic_reshaper.ArabicReshaper(configuration=configuration)
        reshaped = reshaper.reshape(s)
        return get_display(reshaped, base_dir="R")
    except Exception:
        try:
            return get_display(arabic_reshaper.reshape(s), base_dir="R")
        except Exception:
            return s


def ar(text: Optional[str]) -> str:
    """تشكيل الحروف العربية وربطها وضبط اتجاهها من اليمين إلى اليسار."""
    return _ar_cached(text)


# ═══════════════════════════════════════════════════════════════════════
# 🖼️ مساعد عرض الصور (متوافق مع Streamlit قديم/جديد)
# ═══════════════════════════════════════════════════════════════════════


def _img_stretch(img_data, caption=None):
    """عرض الصورة بعرض الحاوية مع توافقية الإصدارات."""
    try:
        st.image(img_data, caption=caption, use_container_width=True)
    except TypeError:
        st.image(img_data, caption=caption, width="stretch")


# ═══════════════════════════════════════════════════════════════════════
# 🔐 الأمان
# ═══════════════════════════════════════════════════════════════════════


def _sha256(s: str) -> str:
    return hashlib.sha256(str(s).encode("utf-8")).hexdigest()


def audit_log(event: str, details: str = ""):
    try:
        with open("tawor_audit.log", "a", encoding="utf-8") as f:
            f.write(
                f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {event} | {str(details)[:200]}\n"
            )
    except Exception:
        pass


def _get_owner_code_hash() -> Optional[str]:
    try:
        if hasattr(st, "secrets") and "owner_code_hash" in st.secrets:
            val = str(st.secrets["owner_code_hash"]).strip()
            if val:
                return val.lower()
        env_hash = os.environ.get("TAWOR_OWNER_CODE_HASH", "").strip()
        if env_hash:
            return env_hash.lower()
        _blob = "Nzg2MjAy"
        decoded = base64.b64decode(_blob).decode("utf-8")[::-1]
        return _sha256(decoded)
    except Exception:
        return None


def check_owner_code(user_input: Optional[str]) -> bool:
    if not user_input or not str(user_input).strip():
        audit_log("LOGIN_EMPTY", "")
        return False
    expected = _get_owner_code_hash()
    if not expected:
        audit_log("LOGIN_NO_HASH", "")
        return False
    actual = _sha256(str(user_input).strip())
    ok = hmac.compare_digest(actual, expected)
    audit_log("LOGIN_OK" if ok else "LOGIN_FAIL", "owner")
    return ok


def _session_valid() -> bool:
    role = st.session_state.get("user_role")
    if not st.session_state.get("approved", False):
        return False
    if role not in ("owner", "specialist", "guest"):
        return False
    if role == "owner" and not _get_owner_code_hash():
        return False
    return True


def check_rate_limit(key: str, max_calls: int = 30, window: int = 60) -> bool:
    now = _time.time()
    skey = f"_rl_{key}"
    calls = [t for t in st.session_state.get(skey, []) if now - t < window]
    if len(calls) >= max_calls:
        st.session_state[skey] = calls
        return False
    calls.append(now)
    st.session_state[skey] = calls
    return True


def generate_csrf_token() -> str:
    if "csrf_token" not in st.session_state:
        st.session_state["csrf_token"] = base64.b64encode(os.urandom(32)).decode("utf-8")
    return st.session_state["csrf_token"]


def _sanitize_message(msg: Optional[str], max_len: int = 500) -> str:
    if not msg:
        return ""
    clean = str(msg).strip()[:max_len]
    clean = re.sub(r"<[^>]+>", "", clean)
    clean = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", clean)
    return clean


def _safe_username() -> str:
    if "chat_username" not in st.session_state:
        role = st.session_state.get("user_role", "guest")
        prefix = {
            "owner": "المالك",
            "specialist": "مختص",
            "guest": "زائر",
        }.get(role, "زائر")
        st.session_state["chat_username"] = f"{prefix}_{random.randint(1000, 9999)}"
    return st.session_state["chat_username"]


# ═══════════════════════════════════════════════════════════════════════
# 📚 المراجع العلمية
# ═══════════════════════════════════════════════════════════════════════

STANDARD_REFERENCES = {
    "أبقار_حليب_عالي": {
        "primary": "NRC (2001) — Nutrient Requirements of Dairy Cattle, 7th Ed.",
        "table": "Table 15-1: Lactating dairy cows (high production)",
        "secondary": ["INRA (2018) — Feeding System for Ruminants", "NRC (2001) — Table 15-2"],
    },
    "أبقار_حليب_متوسط": {
        "primary": "NRC (2001) — Dairy Cattle, 7th Ed.",
        "table": "Table 15-1: Lactating dairy cows (medium)",
        "secondary": ["INRA (2018)"],
    },
    "أبقار_حليب_منخفض": {
        "primary": "NRC (2001) — Dairy Cattle",
        "table": "Table 15-1: Low production",
        "secondary": ["INRA (2018)"],
    },
    "أبقار_تسمين_مكثف": {
        "primary": "NRC (2001) + NRC (1996)",
        "table": "Table 15-1: Growing/finishing",
        "secondary": ["INRA (2018)"],
    },
    "أبقار_تسمين_عادي": {
        "primary": "NRC (1996) — Beef Cattle",
        "table": "Table 10-1: Growth",
        "secondary": [],
    },
    "أبقار_حمل_أخير": {
        "primary": "NRC (2001)",
        "table": "Table 15-3: Gestating",
        "secondary": [],
    },
    "أبقار_صيانة": {
        "primary": "NRC (2001)",
        "table": "Table 15-4: Maintenance",
        "secondary": [],
    },
    "أغنام_تسمين_مكثف": {
        "primary": "NRC (2007) — Small Ruminants",
        "table": "Table 11-1: Growing lambs",
        "secondary": ["INRA (2018)"],
    },
    "أغنام_تسمين_عادي": {
        "primary": "NRC (2007)",
        "table": "Table 11-1",
        "secondary": [],
    },
    "أغنام_مرضعات": {
        "primary": "NRC (2007)",
        "table": "Table 11-2: Lactating ewes",
        "secondary": ["INRA (2018)"],
    },
    "أغنام_حامل_أخير": {
        "primary": "NRC (2007)",
        "table": "Table 11-2",
        "secondary": [],
    },
    "أغنام_حامل_متوسط": {
        "primary": "NRC (2007)",
        "table": "Table 11-2",
        "secondary": [],
    },
    "أغنام_صيانة": {
        "primary": "NRC (2007)",
        "table": "Table 11-3",
        "secondary": [],
    },
    "أغنام_حملان_تيد": {
        "primary": "NRC (2007)",
        "table": "Table 11-1",
        "secondary": [],
    },
    "ماعز_حلابة_عالي": {
        "primary": "NRC (2007)",
        "table": "Table 12-1",
        "secondary": ["INRA (2018)"],
    },
    "ماعز_حلابة_متوسط": {
        "primary": "NRC (2007)",
        "table": "Table 12-1",
        "secondary": [],
    },
    "ماعز_تسمين_جديان": {
        "primary": "NRC (2007)",
        "table": "Table 12-2",
        "secondary": [],
    },
    "ماعز_تيوس": {
        "primary": "NRC (2007)",
        "table": "Table 12-2",
        "secondary": [],
    },
    "ماعز_صيانة": {
        "primary": "NRC (2007)",
        "table": "Table 12-3",
        "secondary": [],
    },
    "ماعز_حامل_أخير": {
        "primary": "NRC (2007)",
        "table": "Table 12-2",
        "secondary": [],
    },
    "إبل_حليب": {
        "primary": "FAO (2010) — Camel Nutrition",
        "table": "Section 4",
        "secondary": ["Al-Jassim et al. (2002)"],
    },
    "إبل_تسمين": {
        "primary": "FAO (2010)",
        "table": "Section 5",
        "secondary": [],
    },
    "إبل_نمو": {
        "primary": "FAO (2010)",
        "table": "Section 3",
        "secondary": [],
    },
    "إبل_سباق": {
        "primary": "FAO (2010)",
        "table": "Section 6",
        "secondary": [],
    },
    "إبل_صيانة": {
        "primary": "FAO (2010)",
        "table": "Section 2",
        "secondary": [],
    },
    "خيول_رياضة_مكثف": {
        "primary": "NRC (2007) — Horses, 6th Ed.",
        "table": "Table 10-1: Intense work",
        "secondary": [],
    },
    "خيول_رياضة_عادي": {
        "primary": "NRC (2007)",
        "table": "Table 10-1",
        "secondary": [],
    },
    "خيول_نمو_أمهار": {
        "primary": "NRC (2007)",
        "table": "Table 10-2",
        "secondary": [],
    },
    "خيول_مرضعات": {
        "primary": "NRC (2007)",
        "table": "Table 10-3",
        "secondary": [],
    },
    "خيول_صيانة": {
        "primary": "NRC (2007)",
        "table": "Table 10-4",
        "secondary": [],
    },
    "دواجن_لاحم": {
        "primary": "Ross 308 (2020)",
        "table": "Nutrient requirements",
        "secondary": ["NRC (1994) — Poultry"],
    },
    "دواجن_بياض": {
        "primary": "NRC (1994) — Poultry",
        "table": "Table 4",
        "secondary": ["Lohmann (2020)"],
    },
    "سمان_تسمين": {
        "primary": "NRC (1994)",
        "table": "Table 12",
        "secondary": [],
    },
    "سمان_بياض": {
        "primary": "NRC (1994)",
        "table": "Table 12",
        "secondary": [],
    },
    "أسماك_بادئ": {
        "primary": "NRC (2011) — Fish Nutrition",
        "table": "Table 6-1",
        "secondary": ["FAO (2018)"],
    },
    "أسماك_نمو": {
        "primary": "NRC (2011)",
        "table": "Table 6-2",
        "secondary": [],
    },
    "أسماك_تسمين": {
        "primary": "NRC (2011)",
        "table": "Table 6-3",
        "secondary": [],
    },
    "أرانب_تسمين": {
        "primary": "NRC (2007)",
        "table": "Rabbit chapter",
        "secondary": ["INRA (2018)"],
    },
    "أرانب_حليب": {
        "primary": "NRC (2007)",
        "table": "Lactating does",
        "secondary": [],
    },
    "أرانب_صيانة": {
        "primary": "NRC (2007)",
        "table": "Maintenance",
        "secondary": [],
    },
    "خيول_مربط": {
        "primary": "NRC (2007) — Horses + MWPS-1 Structures Handbook",
        "table": "Stall dimensions & ventilation standards",
        "secondary": ["ASAE (2005) — Ventilation Standards", "FAO (2012) — Rural Structures"],
    },
}

GENERAL_REFERENCES = [
    "NRC (2001) — Nutrient Requirements of Dairy Cattle, 7th Ed.",
    "NRC (2007) — Nutrient Requirements of Small Ruminants",
    "NRC (2012) — Nutrient Requirements of Swine, 11th Ed.",
    "NRC (1994) — Nutrient Requirements of Poultry, 9th Ed.",
    "NRC (2007) — Nutrient Requirements of Horses, 6th Ed.",
    "NRC (2011) — Fish and Shrimp Nutrition",
    "INRA (2018) — INRA Feeding System for Ruminants",
    "FAO (2010) — Camel Nutrition",
    "Ross 308 (2020) — Broiler Nutrition Specification",
    "Schaeffer (1978) — Heart Girth Weight Equation",
    "Carroll & Huntington (1988) — Horse Weight Formula",
    "Danø & Højsgaard (2005) — LP in Ration Formulation",
    "Kraft (1988) — SLSQP Algorithm",
    "Nocedal & Wright (2006) — Numerical Optimization",
    "MWPS-1 (2000) — Structures and Environment Handbook",
    "ASAE (2005) — Ventilation Standards",
]


def get_references(animal_type: str, production_type: str) -> Dict[str, Any]:
    key = f"{animal_type}_{production_type}"
    if key in STANDARD_REFERENCES:
        return STANDARD_REFERENCES[key]
    for k, v in STANDARD_REFERENCES.items():
        if k.startswith(f"{animal_type}_"):
            return v
    return {"primary": "NRC (2012) — general", "table": "—", "secondary": ["INRA (2018)", "FAO (2010)"]}


REFERENCE_EQUATIONS = {
    "أبقار_حليب_عالي": {
        "DP": "DP = 9.0 + (الحليب × 0.175)  [سقف 16%]",
        "CP": "CP = DP ÷ 0.72",
        "SE": "SE = 60 + (الحليب × 0.35)",
        "Ca": "Ca = 0.55 + (الحليب × 0.003)",
        "P": "P = 0.33 + (الحليب × 0.0015)",
        "example": "بقرة 20 لتر → DP = 12.5% | CP ≈ 17.4%",
        "source": "NRC (2001) — Table 15-1",
    },
    "أبقار_حليب_متوسط": {
        "DP": "DP = 8.5 + (الحليب × 0.17)  [سقف 14%]",
        "CP": "CP = DP ÷ 0.72",
        "SE": "SE = 55 + (الحليب × 0.30)",
        "source": "NRC (2001)",
    },
    "أبقار_حليب_منخفض": {
        "DP": "DP = 8.0 + (الحليب × 0.16)  [سقف 12.5%]",
        "CP": "CP = DP ÷ 0.75",
        "source": "NRC (2001)",
    },
    "أبقار_تسمين_مكثف": {"DP": "11.5%", "CP": "14.5%", "SE": "72", "source": "NRC (1996)"},
    "أبقار_تسمين_عادي": {"DP": "9.5%", "CP": "12%", "SE": "65", "source": "NRC (1996)"},
    "أبقار_حمل_أخير": {"DP": "11.5%", "CP": "14.5%", "SE": "67", "source": "NRC (2001)"},
    "أبقار_صيانة": {"DP": "7.5%", "CP": "10%", "SE": "53", "source": "NRC (2001)"},
    "أغنام_تسمين_مكثف": {"DP": "11.5%", "CP": "14.5%", "SE": "64", "source": "NRC (2007)"},
    "أغنام_تسمين_عادي": {"DP": "9.5%", "CP": "12%", "SE": "59", "source": "NRC (2007)"},
    "أغنام_مرضعات": {
        "DP": "10.5 + (المواليد - 1) × 1.5",
        "CP": "DP ÷ 0.72",
        "source": "NRC (2007)",
    },
    "أغنام_حامل_أخير": {"DP": "10.5%", "CP": "13.5%", "SE": "62", "source": "NRC (2007)"},
    "أغنام_حامل_متوسط": {"DP": "8.5%", "CP": "11%", "SE": "55", "source": "NRC (2007)"},
    "أغنام_صيانة": {"DP": "7.2%", "CP": "9.5%", "SE": "48", "source": "NRC (2007)"},
    "أغنام_حملان_تيد": {"DP": "8.5%", "CP": "11%", "SE": "55", "source": "NRC (2007)"},
    "ماعز_حلابة_عالي": {
        "DP": "9.5 + (الحليب × 0.35)",
        "CP": "DP ÷ 0.72",
        "source": "NRC (2007)",
    },
    "ماعز_حلابة_متوسط": {
        "DP": "8.5 + (الحليب × 0.30)",
        "CP": "DP ÷ 0.72",
        "source": "NRC (2007)",
    },
    "ماعز_تسمين_جديان": {"DP": "11%", "CP": "14%", "SE": "62", "source": "NRC (2007)"},
    "ماعز_تيوس": {"DP": "9%", "CP": "11.5%", "SE": "57", "source": "NRC (2007)"},
    "ماعز_صيانة": {"DP": "6.8%", "CP": "9%", "SE": "46", "source": "NRC (2007)"},
    "ماعز_حامل_أخير": {"DP": "10%", "CP": "13%", "SE": "60", "source": "NRC (2007)"},
    "إبل_حليب": {
        "DP": "10.5 + (الحليب × 0.20)",
        "SE": "62 + (الحليب × 0.4)",
        "source": "FAO (2010)",
    },
    "إبل_تسمين": {"DP": "9.5%", "SE": "65", "source": "FAO (2010)"},
    "إبل_نمو": {"DP": "10.5%", "SE": "60", "source": "FAO (2010)"},
    "إبل_سباق": {"DP": "14%", "SE": "72", "source": "FAO (2010)"},
    "إبل_صيانة": {"DP": "7%", "SE": "48", "source": "FAO (2010)"},
    "خيول_رياضة_مكثف": {"DP": "10.5%", "SE": "70", "source": "NRC (2007)"},
    "خيول_رياضة_عادي": {"DP": "9%", "SE": "63", "source": "NRC (2007)"},
    "خيول_نمو_أمهار": {"DP": "12%", "SE": "65", "source": "NRC (2007)"},
    "خيول_مرضعات": {"DP": "12.5%", "SE": "68", "source": "NRC (2007)"},
    "خيول_صيانة": {"DP": "7.2%", "SE": "53", "source": "NRC (2007)"},
    "دواجن_لاحم": {
        "DP": "20% → 16.5%",
        "CP": "23% → 19%",
        "SE": "76 → 75",
        "example": "بادي: CP=23%, SE=76",
        "source": "Ross 308 (2020)",
    },
    "دواجن_بياض": {"DP": "15.5%", "CP": "18%", "source": "NRC (1994)"},
    "سمان_تسمين": {"DP": "18.5% → 17%", "SE": "72 → 70", "source": "NRC (1994)"},
    "سمان_بياض": {"DP": "15%", "SE": "68", "source": "NRC (1994)"},
    "أسماك_بادئ": {"DP": "32%", "CP": "40%", "source": "NRC (2011)"},
    "أسماك_نمو": {"DP": "25%", "CP": "32%", "source": "NRC (2011)"},
    "أسماك_تسمين": {"DP": "22%", "CP": "28%", "source": "NRC (2011)"},
    "أرانب_تسمين": {"DP": "15%", "CP": "17%", "source": "NRC (2007)"},
    "أرانب_حليب": {"DP": "18%", "CP": "20%", "source": "NRC (2007)"},
    "أرانب_صيانة": {"DP": "12%", "CP": "14%", "source": "NRC (2007)"},
    "خيول_مربط": {
        "المربط": "3.5 م × 3.5 م = 12.25 م² لكل حصان",
        "الممر": "3.5 م",
        "التهوية الصيف": "25 تجديد/ساعة",
        "التهوية الشتاء": "5 تجديد/ساعة",
        "الماء": "45 لتر/حصان/يوم",
        "source": "NRC (2007) + MWPS-1",
    },
    "معادلة_التركيب_LP": {
        "الهدف": "min Z = Σ(سعر_i × x_i)",
        "قيد_المجموع": "Σ x_i = 100%",
        "قيد_البروتين": "Σ(CP_i × x_i) = CP",
        "قيد_الطاقة": "Σ(SE_i × 41 × x_i) ≥ 0.90 × ME",
        "قيد_التوازن": "Σ(طاقة) - Σ(بروتين) ≥ 10%",
        "source": "Danø & Højsgaard (2005)",
    },
    "معادلة_التركيب_NLP": {
        "الهدف": "max Z = سعر × (ME/ME_هدف) × (CP/CP_هدف) - Σ(سعر_i × x_i)",
        "الطريقة": "SLSQP",
        "المستويات": "8 مستويات (100% → 70%)",
        "source": "Kraft (1988)",
    },
}


def get_reference_equations(animal_type: str, production_type: str) -> Dict[str, Any]:
    key = f"{animal_type}_{production_type}"
    if key in REFERENCE_EQUATIONS:
        return REFERENCE_EQUATIONS[key]
    for k, v in REFERENCE_EQUATIONS.items():
        if k.startswith(f"{animal_type}_"):
            return v
    return {}


# ═══════════════════════════════════════════════════════════════════════
# دوال مساعدة احتياطية لـ NLP
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class _FallbackReq:
    """قيم احتياطية عند غياب دوال get_*_requirements الحقيقية."""
    SE: float = 65.0    # % TDN
    CP: float = 16.0    # % بروتين خام
    DP: float = 12.0    # % بروتين مهضوم
    ME: float = 2665.0  # kcal/kg — افتراضي (65 × 41)
    # ملاحظة: إذا كانت الدالة الحقيقية تُرجع ME صراحةً فسيُستخدم هو.


def _fallback_animal_limits(animal_type: str) -> Dict[str, Tuple[float, float]]:
    return {}


def _fallback_oil_ingredients() -> Set[str]:
    return {"زيت صويا", "زيت ذرة", "زيت نباتي", "دهن حيواني"}


def _fallback_oil_standard(key: str) -> Dict[str, float]:
    return {"min": 0.0, "max": 5.0}


def _get_requirement_for_nlp(animal_type: str, production_type: str) -> Dict[str, float]:
    """
    إرجاع ME (kcal/kg)، CP (%)، DP (%) للحيوان/الإنتاج المطلوب.
    يستخدم ME الأصلي إن وُجد، وإلا يحوّل SE × 41 (تقريب TDN% → kcal/kg).
    """
    try:
        req = None
        g = globals()
        if animal_type == "أبقار" and "get_cattle_requirements" in g:
            req = g["get_cattle_requirements"](production_type)
        elif animal_type == "أغنام" and "get_sheep_requirements" in g:
            req = g["get_sheep_requirements"](production_type, is_male=True)
        elif animal_type == "ماعز" and "get_goat_requirements" in g:
            req = g["get_goat_requirements"](production_type, is_male=False)
        elif animal_type == "إبل" and "get_camel_requirements" in g:
            req = g["get_camel_requirements"](production_type)
        elif animal_type == "خيول" and "get_horse_requirements" in g:
            req = g["get_horse_requirements"](production_type)
        elif animal_type == "دواجن" and "get_poultry_requirements" in g:
            req = g["get_poultry_requirements"](
                "بياض" if "بياض" in production_type else "لاحم"
            )
        elif animal_type == "سمان" and "get_quail_requirements" in g:
            req = g["get_quail_requirements"](
                "بياض" if "بياض" in production_type else "لاحم"
            )
        elif animal_type == "أسماك" and "get_fish_requirements" in g:
            req = g["get_fish_requirements"]("البلطي النيلي", production_type)
        elif animal_type == "أرانب" and "get_rabbit_requirements" in g:
            req = g["get_rabbit_requirements"](production_type)

        if req is None:
            req = _FallbackReq()

        # ✅ أولاً: هل ME متوفر صراحةً؟
        me_explicit = getattr(req, "ME", None)
        if me_explicit is None or float(me_explicit) <= 0:
            # تحويل تقريبي: 1% TDN ≈ 41 kcal/kg ME (خاص بالأعلاف الخشنة)
            # الأفضل: الدوال الحقيقية تُرجع ME مباشرة.
            se_val = float(getattr(req, "SE", 65.0))
            me_val = se_val * 41.0
        else:
            me_val = float(me_explicit)

        return {
            "ME": me_val,
            "CP": float(getattr(req, "CP", 16.0)),
            "DP": float(getattr(req, "DP", 12.0)),
        }
    except Exception:
        return {"ME": 2665.0, "CP": 16.0, "DP": 12.0}


def _diagnose_nlp_failure(
    me_vals: np.ndarray,
    cp_vals: np.ndarray,
    bounds: List[Tuple[float, float]],
    target_me: float,
    target_cp: float,
) -> Dict[str, Any]:
    hi = np.array([b[1] for b in bounds], dtype=float)
    hi_sum = float(hi.sum())
    hi_norm = hi / hi_sum if hi_sum > 0 else hi
    max_me = float(np.dot(me_vals, hi_norm))
    max_cp = float(np.dot(cp_vals, hi_norm))
    issues = []
    if max_me < target_me:
        issues.append(f"⚡ أقصى ME ممكن ≈ {max_me:.0f} < {target_me:.0f} (kcal/kg)")
    if max_cp < target_cp:
        issues.append(f"🧬 أقصى CP ممكن ≈ {max_cp:.2f}% < {target_cp:.2f}%")
    return {
        "issues": issues,
        "max_me": round(max_me, 1),
        "max_cp": round(max_cp, 2),
        "tips": [
            "➕ أضف مكوناً عالي الطاقة (ذرة/شعير)",
            "➕ أضف مكوناً عالي البروتين (كسب فول صويا)",
            "🔧 ارفع سقف المكوّنات الأساسية (max_per_ing)",
        ],
    }


# ═══════════════════════════════════════════════════════════════════════
# NLP محسّن (مع إصلاحات 11.11.1)
# ═══════════════════════════════════════════════════════════════════════


def nlp_optimize_feed(
    ingredient_names: List[str],
    ingredient_data: Dict[str, Dict[str, float]],
    prices: Dict[str, float],
    animal_type: str = "أبقار",
    production_type: str = "حليب_عالي",
    target_me: Optional[float] = None,
    target_cp: Optional[float] = None,
    price_product: float = 2.5,
    max_per_ing: float = 0.6,
    verbose: bool = False,
) -> Dict[str, Any]:
    n = len(ingredient_names)
    if n < 2:
        return {"success": False, "message": "يلزم مكونان على الأقل"}
    if not SCIPY_AVAILABLE or minimize is None:
        return {"success": False, "message": "مكتبة SciPy غير متوفرة"}

    voice_hook("nlp_start", "بدء تحسين التركيبة بالبرمجة غير الخطية")

    req = _get_requirement_for_nlp(animal_type, production_type)
    if target_me is None:
        target_me = req["ME"]
    if target_cp is None:
        target_cp = req["CP"]

    me_vals = np.array(
        [float(ingredient_data.get(i, {}).get("SE", 0.0)) * 41.0 for i in ingredient_names],
        dtype=float,
    )
    cp_vals = np.array(
        [float(ingredient_data.get(i, {}).get("CP", 0.0)) for i in ingredient_names],
        dtype=float,
    )
    cost_vals = np.array(
        [float(prices.get(i, 300.0)) / 1000.0 for i in ingredient_names],
        dtype=float,
    )

    # ✅ إصلاح #3: min_use يُقيَّد بحيث لا يتجاوز مجموع الحدود الدنيا 0.8
    min_use = min(0.005, 0.8 / max(n, 1))

    limits_fn = globals().get("get_animal_limits", _fallback_animal_limits)
    oil_ings_fn = globals().get("get_oil_ingredients", _fallback_oil_ingredients)
    oil_std_fn = globals().get("get_oil_standard", _fallback_oil_standard)

    animal_limits = limits_fn(animal_type)
    bounds: List[Tuple[float, float]] = []
    for ing in ingredient_names:
        lim = animal_limits.get(ing)
        if lim:
            lb = max(min_use, float(lim[0]) / 100.0)
            ub = min(float(max_per_ing), float(lim[1]) / 100.0)
        else:
            lb, ub = min_use, float(max_per_ing)
        if lb > ub:
            lb = ub
        bounds.append((lb, ub))

    energy_idx = [
        i
        for i, ing in enumerate(ingredient_names)
        if float(ingredient_data.get(ing, {}).get("SE", 0.0)) > 40.0
        and float(ingredient_data.get(ing, {}).get("CP", 0.0)) < 20.0
    ]
    protein_idx = [
        i
        for i, ing in enumerate(ingredient_names)
        if float(ingredient_data.get(ing, {}).get("CP", 0.0)) >= 20.0
    ]
    oils_idx = [i for i, ing in enumerate(ingredient_names) if ing in oil_ings_fn()]
    oil_max = float(oil_std_fn(f"{animal_type}_{production_type}").get("max", 5.0)) / 100.0

    def objective(x):
        me = float(np.dot(me_vals, x))
        cp = float(np.dot(cp_vals, x))
        quality = (me / max(target_me, 1e-6)) * (cp / max(target_cp, 1e-6))
        return -(price_product * quality - float(np.dot(cost_vals, x)))

    def objective_penalty(x, lam: float = 500.0):
        base = objective(x)
        pen_me = lam * (max(0.0, target_me - float(np.dot(me_vals, x))) / max(target_me, 1e-6)) ** 2
        pen_cp = lam * (max(0.0, target_cp - float(np.dot(cp_vals, x))) / max(target_cp, 1e-6)) ** 2
        pen_oil = lam * max(0.0, sum(float(x[i]) for i in oils_idx) - oil_max) ** 2
        pen_sum = 1000.0 * (float(np.sum(x)) - 1.0) ** 2
        pen_balance = 0.0
        if energy_idx and protein_idx:
            e_share = sum(float(x[i]) for i in energy_idx)
            p_share = sum(float(x[i]) for i in protein_idx)
            pen_balance = lam * max(0.0, p_share - e_share + 0.10) ** 2
        return base + pen_me + pen_cp + pen_oil + pen_sum + pen_balance

    # ─── Warm-start عبر LP ────────────────────────────────────────────
    lp_warm = None
    if linprog is not None:
        # ✅ إصلاح #6: محاولتان — مع قيد التوازن ثم بدونه
        lp_variants = []
        base_A = [list(-me_vals), list(-cp_vals)]
        base_b = [-target_me * 0.90, -target_cp * 0.95]
        oil_row_opt = None
        if oils_idx:
            oil_row_opt = [1.0 if i in oils_idx else 0.0 for i in range(n)]
            base_A_with_oil = base_A + [oil_row_opt]
            base_b_with_oil = base_b + [oil_max]
        else:
            base_A_with_oil = base_A
            base_b_with_oil = base_b

        bal_row = None
        if energy_idx and protein_idx:
            bal_row = [0.0] * n
            for i in energy_idx:
                bal_row[i] = -1.0
            for i in protein_idx:
                bal_row[i] = 1.0

        if bal_row is not None:
            lp_variants.append((base_A_with_oil + [bal_row], base_b_with_oil + [-0.10]))
        lp_variants.append((base_A_with_oil, base_b_with_oil))

        for A_ub_try, b_ub_try in lp_variants:
            try:
                lp_res = linprog(
                    np.zeros(n),
                    A_ub=A_ub_try,
                    b_ub=b_ub_try,
                    A_eq=[[1.0] * n],
                    b_eq=[1.0],
                    bounds=bounds,
                    method="highs",
                    options={"presolve": True, "time_limit": 8},
                )
                if lp_res.success and lp_res.x is not None:
                    lp_warm = np.clip(lp_res.x, 0.0, None)
                    s = float(lp_warm.sum())
                    if s > 0:
                        lp_warm = lp_warm / s
                    break
            except Exception:
                continue

    def make_initial_points() -> List[np.ndarray]:
        pts: List[np.ndarray] = []
        if lp_warm is not None:
            pts.append(lp_warm.copy())
        pts.append(np.ones(n) / n)
        pts.append(np.eye(n)[int(np.argmin(cost_vals))])
        pts.append(np.eye(n)[int(np.argmax(cp_vals))])
        pts.append(np.eye(n)[int(np.argmax(me_vals))])
        if energy_idx and protein_idx:
            mix1 = np.zeros(n)
            e = energy_idx[0]
            p = protein_idx[0]
            others = [i for i in range(n) if i not in (e, p)]
            if others:
                mix1[e] = 0.60
                mix1[p] = 0.30
                for i in others:
                    mix1[i] = 0.10 / len(others)
            else:
                mix1[e] = 0.65
                mix1[p] = 0.35
            pts.append(mix1)
        rng = np.random.RandomState(42)
        for _ in range(3):
            p_ = rng.rand(n)
            s_ = float(p_.sum())
            if s_ > 0:
                pts.append(p_ / s_)
        return pts

    relaxation_levels = [
        ("صارم 100%", 1.00, True),
        ("خفيف 97%", 0.97, True),
        ("مرن 95%", 0.95, True),
        ("مرن 92%", 0.92, True),
        ("مرن 90%", 0.90, True),
        ("مرن 85%", 0.85, True),
        ("مرن 80%", 0.80, True),
        ("طوارئ 70%", 0.70, False),
    ]

    best = None
    attempts_log: List[Tuple[str, str, bool]] = []
    lb_arr = np.array([b[0] for b in bounds], dtype=float)
    ub_arr = np.array([b[1] for b in bounds], dtype=float)

    for level_name, mult, enforce_balance in relaxation_levels:
        tme = target_me * mult
        tcp = target_cp * mult
        constraints = [
            {"type": "eq", "fun": lambda x: float(np.sum(x)) - 1.0},
            {"type": "ineq", "fun": lambda x, t=tme: float(np.dot(me_vals, x)) - t},
            {"type": "ineq", "fun": lambda x, t=tcp: float(np.dot(cp_vals, x)) - t},
        ]
        if oils_idx:
            constraints.append(
                {
                    "type": "ineq",
                    "fun": lambda x: oil_max - sum(float(x[i]) for i in oils_idx),
                }
            )
        if enforce_balance and energy_idx and protein_idx:
            constraints.append(
                {
                    "type": "ineq",
                    "fun": lambda x: sum(float(x[i]) for i in energy_idx)
                    - sum(float(x[i]) for i in protein_idx)
                    - 0.05,
                }
            )

        for x0 in make_initial_points():
            x0 = np.clip(x0, lb_arr, ub_arr)
            s = float(x0.sum())
            if s <= 0:
                continue
            x0 = x0 / s
            try:
                res = minimize(
                    objective,
                    x0,
                    method="SLSQP",
                    bounds=bounds,
                    constraints=constraints,
                    options={"maxiter": 1000, "ftol": 1e-8},
                )
                if not res.success or res.x is None:
                    attempts_log.append((level_name, "SLSQP فشل", False))
                    continue
                x_norm = np.clip(res.x, 0.0, None)
                ss = float(x_norm.sum())
                if ss <= 0:
                    continue
                x_norm = x_norm / ss
                actual_me = float(np.dot(me_vals, x_norm))
                actual_cp = float(np.dot(cp_vals, x_norm))
                if actual_me >= tme * 0.98 and actual_cp >= tcp * 0.98:
                    best = (res, x_norm, level_name, mult, actual_me, actual_cp)
                    attempts_log.append((level_name, "✅ نجح", True))
                    break
                else:
                    attempts_log.append(
                        (
                            level_name,
                            f"قيود (ME={actual_me:.0f}, CP={actual_cp:.2f}%)",
                            False,
                        )
                    )
            except Exception as e:
                attempts_log.append((level_name, f"استثناء: {e}", False))
                continue
        if best:
            break

    # ─── خطة بديلة: Penalty ───────────────────────────────────────────
    if not best:
        for x0 in make_initial_points():
            try:
                x0 = np.clip(x0, lb_arr, ub_arr)
                s = float(x0.sum())
                if s <= 0:
                    continue
                x0 = x0 / s
                res = minimize(
                    objective_penalty,
                    x0,
                    method="SLSQP",
                    bounds=bounds,
                    options={"maxiter": 3000, "ftol": 1e-5},
                )
                if res.x is None:
                    continue
                x_norm = np.clip(res.x, 0.0, None)
                ss = float(x_norm.sum())
                if ss <= 0:
                    continue
                x_norm = x_norm / ss
                # ✅ إصلاح #8: فحص قبول أخير — لا نقبل حلًا عقوبيًا مخالفًا بشدة
                actual_me = float(np.dot(me_vals, x_norm))
                actual_cp = float(np.dot(cp_vals, x_norm))
                if actual_me < target_me * 0.75 or actual_cp < target_cp * 0.75:
                    continue  # مرفوض
                best = (res, x_norm, "عقوبات Penalty", 0.80, actual_me, actual_cp)
                break
            except Exception:
                continue

    if not best:
        diag = _diagnose_nlp_failure(me_vals, cp_vals, bounds, target_me, target_cp)
        voice_hook("nlp_fail", "لم يُعثر على تركيبة مناسبة")
        return {
            "success": False,
            "message": "لا يوجد حل",
            "diagnosis": diag,
            "attempts_log": attempts_log[-50:],
            "animal_type": animal_type,
            "target_me": target_me,
            "target_cp": target_cp,
        }

    res, x_opt, level_name, mult, actual_me, actual_cp = best
    x_pct = x_opt * 100.0
    formula = {
        name: round(float(x_pct[i]), 2)
        for i, name in enumerate(ingredient_names)
        if x_pct[i] > 0.05
    }
    final_cost = float(np.dot(cost_vals, x_opt))
    me_ratio = actual_me / max(target_me, 1e-6)
    cp_ratio = actual_cp / max(target_cp, 1e-6)
    max_profit = float(price_product * (me_ratio * cp_ratio) - final_cost)

    warnings_list: List[str] = []
    if mult < 1.0:
        warnings_list.append(f"⚠️ خُففت القيود إلى {mult * 100:.0f}%")
    if mult < 0.85:
        warnings_list.append("🟠 حل طوارئ")

    # ✅ إصلاح #4: استخدام x_pct الكامل بدل formula المفلتر
    e_share = sum(float(x_pct[i]) for i in energy_idx if i < len(x_pct))
    p_share = sum(float(x_pct[i]) for i in protein_idx if i < len(x_pct))
    if p_share > e_share:
        warnings_list.append(f"⚠️ بروتين ({p_share:.1f}%) > طاقة ({e_share:.1f}%)")

    final_warning = "\n".join(warnings_list) if warnings_list else None

    voice_hook("nlp_done", f"تم إيجاد تركيبة. التكلفة {final_cost:.2f}، ME {actual_me:.0f}")

    return {
        "success": True,
        "formula": formula,
        "x_opt": x_opt.tolist(),
        "final_cost": final_cost,
        "final_me": actual_me,
        "final_cp": actual_cp,
        "target_me": float(target_me),
        "target_cp": float(target_cp),
        "max_profit": max_profit,
        "iterations": int(getattr(res, "nit", 0)),
        "strategy": level_name,
        "relaxation_mult": mult,
        "warning": final_warning,
        "animal_type": animal_type,
        "production_type": production_type,
        # ✅ إصلاح #5: تقليم attempts_log دائمًا إلى آخر 50
        "attempts_log": attempts_log[-50:],
        "energy_share_pct": round(e_share, 1),
        "protein_share_pct": round(p_share, 1),
    }


def create_nlp_profit_curve(result, ingredient_names, ingredient_data, prices):
    if not PLOTLY_AVAILABLE:
        return None
    if not result or not result.get("success"):
        return None
    try:
        me_vals = np.array(
            [float(ingredient_data.get(i, {}).get("SE", 0.0)) * 41.0 for i in ingredient_names]
        )
        cp_vals = np.array(
            [float(ingredient_data.get(i, {}).get("CP", 0.0)) for i in ingredient_names]
        )
        cost_vals = np.array(
            [float(prices.get(i, 300.0)) / 1000.0 for i in ingredient_names]
        )
        x_opt = np.array(result["x_opt"], dtype=float)
        prices_range = np.linspace(1.0, 5.0, 40)
        profits = []
        for p in prices_range:
            qv = (float(np.dot(me_vals, x_opt)) / max(float(result["target_me"]), 1e-6)) * (
                float(np.dot(cp_vals, x_opt)) / max(float(result["target_cp"]), 1e-6)
            )
            profits.append(float(p) * qv - float(np.dot(cost_vals, x_opt)))
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=prices_range,
                y=profits,
                mode="lines+markers",
                line=dict(color="#1b5e20", width=3),
                name="صافي العائد",
            )
        )
        fig.add_hline(
            y=0,
            line_dash="dash",
            line_color="#c62828",
            annotation_text="نقطة التعادل",
        )
        fig.update_layout(
            title="منحنى الربحية (سعر بيع المنتج × جودة التركيبة − التكلفة)",
            xaxis_title="سعر بيع المنتج (وحدة/كجم)",
            yaxis_title="صافي العائد (وحدة)",
            height=420,
            paper_bgcolor="white",
        )
        return fig
    except Exception:
        return None
        # ═══════════════════════════════════════════════════════════════════════
# ✅ v11.11.1 — الجزء الثاني (مصحّح)
# شريط القياس + الدردشة + الاستديو + الختم الرسمي + الفيديو التوضيحي
# ═══════════════════════════════════════════════════════════════════════

import textwrap  # ✅ إصلاح #1: للفّ النص في الشرائح (بديل wrap=True)


WEIGHT_TAPE_CONFIG = {
    "أبقار": {
        "hg_min": 100.0, "hg_max": 260.0, "hg_default": 180.0,
        "bl_min": 100.0, "bl_max": 220.0, "bl_default": 150.0,
        "hg_label": "محيط الصدر (سم)", "bl_label": "طول الجسم (سم)",
        "hg_tip": "خلف الأرجل الأمامية مباشرة",
        "bl_tip": "من مقدمة الكتف إلى عظم الحوض",
        "source": "Schaeffer (1978)", "accuracy": "±5%",
        "calc": lambda hg, bl: (hg**2 * bl) / 10840.0,
    },
    "أغنام": {
        "hg_min": 40.0, "hg_max": 120.0, "hg_default": 75.0,
        "bl_min": 40.0, "bl_max": 100.0, "bl_default": 65.0,
        "hg_label": "محيط الصدر (سم)", "bl_label": "طول الجسم (سم)",
        "hg_tip": "خلف الأرجل الأمامية", "bl_tip": "من الكتف للحوض",
        "source": "Schaeffer (1978)", "accuracy": "±7%",
        "calc": lambda hg, bl: (hg**2 * bl) / 10840.0,
    },
    "ماعز": {
        "hg_min": 35.0, "hg_max": 110.0, "hg_default": 70.0,
        "bl_min": 35.0, "bl_max": 95.0, "bl_default": 62.0,
        "hg_label": "محيط الصدر (سم)", "bl_label": "طول الجسم (سم)",
        "hg_tip": "خلف الأرجل الأمامية", "bl_tip": "من الكتف للحوض",
        "source": "Schaeffer (1978)", "accuracy": "±7%",
        "calc": lambda hg, bl: (hg**2 * bl) / 10840.0,
    },
    "إبل": {
        "hg_min": 130.0, "hg_max": 280.0, "hg_default": 210.0,
        "bl_min": 100.0, "bl_max": 220.0, "bl_default": 155.0,
        "hg_label": "محيط الصدر (سم)", "bl_label": "طول الجسم (سم)",
        "hg_tip": "خلف السنام", "bl_tip": "من الصدر للذيل",
        "source": "FAO Camel (2010)", "accuracy": "±10%",
        "calc": lambda hg, bl: (hg**2 * bl) / 11880.0,
    },
    "خيول": {
        "hg_min": 120.0, "hg_max": 240.0, "hg_default": 175.0,
        "bl_min": 100.0, "bl_max": 210.0, "bl_default": 155.0,
        "hg_label": "محيط الصدر (سم)", "bl_label": "طول الجسم (سم)",
        "hg_tip": "خلف الكتف", "bl_tip": "من الكتف للمؤخرة",
        "source": "Carroll & Huntington (1988)", "accuracy": "±5%",
        "calc": lambda hg, bl: (hg**2 * bl) / 11877.0,
    },
}

ANIMAL_PHOTOS = {
    "أبقار": [
        "assets/cattle.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/0/0c/Cow_female_black_white.jpg/1024px-Cow_female_black_white.jpg",
    ],
    "أغنام": [
        "assets/sheep.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8a/Sheep_in_lesser_himalayas.JPG/1024px-Sheep_in_lesser_himalayas.JPG",
    ],
    "ماعز": [
        "assets/goat.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b2/Goat_chewing_a_can_%28cropped%29.jpg/1024px-Goat_chewing_a_can_%28cropped%29.jpg",
    ],
    "إبل": [
        "assets/camel.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4e/Camel_in_Dubai.jpg/1024px-Camel_in_Dubai.jpg",
    ],
    "خيول": [
        "assets/horse.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/d/de/Nokota_Horses_cropped.jpg/1024px-Nokota_Horses_cropped.jpg",
    ],
    "دواجن": [
        "assets/poultry.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1a/Hen_in_a_field.jpg/1024px-Hen_in_a_field.jpg",
    ],
    "أسماك": [
        "assets/fish.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1e/Tilapia_nilotica.jpg/1024px-Tilapia_nilotica.jpg",
    ],
    "أرانب": [
        "assets/rabbit.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/3/3f/Oryctolagus_cuniculus_Tasmania_2.jpg/1024px-Oryctolagus_cuniculus_Tasmania_2.jpg",
    ],
    "سمان": [
        "assets/quail.jpg",
        "https://upload.wikimedia.org/wikipedia/commons/thumb/8/8b/Coturnix_coturnix_%28aka%29.jpg/1024px-Coturnix_coturnix_%28aka%29.jpg",
    ],
}


@st.cache_data(ttl=86400, show_spinner=False)
def _load_real_animal_photo(animal_type: str) -> Optional[bytes]:
    """تحميل صورة فوتوغرافية حقيقية للحيوان (محلياً أولاً ثم من الإنترنت)."""
    sources = ANIMAL_PHOTOS.get(animal_type, ANIMAL_PHOTOS["أبقار"])
    if isinstance(sources, str):
        sources = [sources]

    for src in sources:
        if not src.startswith("http"):
            if os.path.exists(src) and os.path.getsize(src) > 0:
                try:
                    with open(src, "rb") as f:
                        return f.read()
                except Exception:
                    continue
        else:
            try:
                req = urllib.request.Request(
                    src,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) TaworNology/11.11"
                    },
                )
                with urllib.request.urlopen(req, timeout=12) as resp:
                    data = resp.read()
                    if data and len(data) > 1000:
                        return data
            except Exception:
                continue
    # ✅ إصلاح #6: تسجيل الفشل صوتيًا
    audit_log("PHOTO_LOAD_FAIL", animal_type)
    voice_hook("photo_fail", f"تعذر تحميل صورة {animal_type}")
    return None


def draw_tape_guide(animal_type: str) -> Optional[io.BytesIO]:
    """رسم دليل شريط القياس بأسهم دقيقة فوق صورة فوتوغرافية حقيقية للحيوان."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    try:
        voice_hook("tape_draw", f"رسم دليل القياس لـ {animal_type}")
        img_bytes = _load_real_animal_photo(animal_type)
        fp = font_mgr.mpl_font_prop

        fig, ax = plt.subplots(figsize=(12, 7.5), dpi=140)
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)

        img_loaded = False
        if img_bytes and PIL_AVAILABLE:
            try:
                img = PILImage.open(io.BytesIO(img_bytes)).convert("RGB")
                ax.imshow(img, extent=[0, 1, 0, 1], aspect="auto", zorder=1)
                ax.add_patch(
                    Rectangle((0, 0), 1, 1, facecolor="black", alpha=0.10,
                              transform=ax.transAxes, zorder=2)
                )
                img_loaded = True
            except Exception:
                img_loaded = False

        if not img_loaded:
            ax.set_facecolor("#f4f6f4")
            ax.text(
                0.5, 0.52,
                ar(f"تعذّر تحميل الصورة الحقيقية لـ ({animal_type}) — تأكد من الاتصال بالإنترنت"),
                ha="center", va="center", fontsize=18,
                transform=ax.transAxes, color="#b71c1c", fontweight="bold",
                fontproperties=fp,
            )

        TAPE_POSITIONS = {
            "أبقار": {"girth_x": 0.43, "girth_y_top": 0.62, "girth_y_bot": 0.24,
                      "length_left": 0.24, "length_right": 0.83, "length_y": 0.68},
            "أغنام": {"girth_x": 0.42, "girth_y_top": 0.64, "girth_y_bot": 0.26,
                      "length_left": 0.25, "length_right": 0.80, "length_y": 0.70},
            "ماعز":  {"girth_x": 0.44, "girth_y_top": 0.64, "girth_y_bot": 0.26,
                      "length_left": 0.26, "length_right": 0.80, "length_y": 0.70},
            "إبل":  {"girth_x": 0.41, "girth_y_top": 0.60, "girth_y_bot": 0.24,
                      "length_left": 0.22, "length_right": 0.82, "length_y": 0.66},
            "خيول": {"girth_x": 0.43, "girth_y_top": 0.63, "girth_y_bot": 0.25,
                      "length_left": 0.23, "length_right": 0.84, "length_y": 0.69},
        }
        pos = TAPE_POSITIONS.get(animal_type, TAPE_POSITIONS["أبقار"])

        ax.annotate(
            "",
            xy=(pos["girth_x"], pos["girth_y_top"]),
            xytext=(pos["girth_x"], pos["girth_y_bot"]),
            xycoords="axes fraction", textcoords="axes fraction",
            arrowprops=dict(arrowstyle="<->,head_width=0.55,head_length=0.65",
                            color="#ff1744", lw=4.5),
            zorder=10,
        )
        ax.text(
            pos["girth_x"] + 0.03,
            (pos["girth_y_top"] + pos["girth_y_bot"]) / 2.0,
            ar("1. محيط الصدر"),
            color="#b71c1c", fontweight="bold", fontsize=13,
            ha="left", va="center", transform=ax.transAxes, fontproperties=fp,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white", alpha=0.94,
                      edgecolor="#d32f2f", linewidth=2.2),
            zorder=12,
        )

        ax.annotate(
            "",
            xy=(pos["length_left"], pos["length_y"]),
            xytext=(pos["length_right"], pos["length_y"]),
            xycoords="axes fraction", textcoords="axes fraction",
            arrowprops=dict(arrowstyle="<->,head_width=0.55,head_length=0.65",
                            color="#00b0ff", lw=4.5),
            zorder=10,
        )
        mid_length = (pos["length_left"] + pos["length_right"]) / 2.0
        ax.text(
            mid_length, pos["length_y"] + 0.06,
            ar("2. طول الجسم"),
            color="#0d47a1", fontweight="bold", fontsize=13,
            ha="center", va="bottom", transform=ax.transAxes, fontproperties=fp,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white", alpha=0.94,
                      edgecolor="#1565c0", linewidth=2.2),
            zorder=12,
        )

        cfg = WEIGHT_TAPE_CONFIG.get(animal_type, {})
        ax.text(
            0.5, 0.035,
            ar(f"1. محيط الصدر: {cfg.get('hg_tip', '')}   |   2. طول الجسم: {cfg.get('bl_tip', '')}"),
            transform=ax.transAxes, ha="center", va="center",
            fontsize=11.5, color="#1a1a1a", fontweight="bold", fontproperties=fp,
            bbox=dict(boxstyle="round,pad=0.5", facecolor="#fffde7", alpha=0.95,
                      edgecolor="#d4af37", linewidth=2.2),
            zorder=13,
        )

        ax.set_title(
            ar(f"دليل القياس الفعلي — {animal_type} | "
               f"المرجع: {cfg.get('source', '')} | الدقة: {cfg.get('accuracy', '')}"),
            fontsize=15, fontweight="bold", color="#1b5e20",
            pad=14, fontproperties=fp,
        )
        ax.set_xticks([]); ax.set_yticks([]); ax.axis("off")

        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=140, bbox_inches="tight",
                    facecolor="white", pad_inches=0.15)
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        audit_log("TAPE_DRAW_FAIL", animal_type)
        voice_hook("tape_fail", f"فشل رسم دليل القياس لـ {animal_type}")
        return None


def weight_tape_widget(
    animal_type: str, key_prefix: str, default_weight: Optional[float] = None
) -> float:
    cfg = WEIGHT_TAPE_CONFIG.get(animal_type)
    if cfg is None:
        return float(
            st.number_input(
                "⚖️ الوزن (كجم):", 0.05, 50.0,
                float(default_weight) if default_weight is not None else 2.0,
                0.1, key=f"{key_prefix}_manual",
            )
        )

    mode_key = f"{key_prefix}_mode"
    if hasattr(st, "segmented_control"):
        mode = st.segmented_control(
            "طريقة الحساب:",
            options=["📏 شريط القياس", "⚖️ إدخال يدوي"],
            default="📏 شريط القياس",
            key=mode_key,
        )
        if mode is None:
            mode = "📏 شريط القياس"
    else:
        mode = st.radio(
            "طريقة الحساب:",
            ["📏 شريط القياس", "⚖️ إدخال يدوي"],
            horizontal=True, key=mode_key,
        )

    if mode == "📏 شريط القياس":
        voice_hook("tape_mode", f"اخترت شريط القياس لـ {animal_type}")
        img = draw_tape_guide(animal_type)
        if img:
            _img_stretch(img.getvalue())
        c1, c2 = st.columns(2)
        with c1:
            hg = st.slider(f"① {cfg['hg_label']}", cfg["hg_min"], cfg["hg_max"],
                           cfg["hg_default"], 0.5, key=f"{key_prefix}_hg")
        with c2:
            bl = st.slider(f"② {cfg['bl_label']}", cfg["bl_min"], cfg["bl_max"],
                           cfg["bl_default"], 0.5, key=f"{key_prefix}_bl")
        weight = float(cfg["calc"](hg, bl))
        st.success(f"⚖️ الوزن التقديري = **{weight:.1f} كجم**")
        voice_hook("tape_done", f"الوزن التقديري {weight:.1f} كيلوجرام")
        return weight
    else:
        voice_hook("manual_mode", "اخترت الإدخال اليدوي للوزن")
        lo = float(cfg["calc"](cfg["hg_min"], cfg["bl_min"]))
        hi = float(cfg["calc"](cfg["hg_max"], cfg["bl_max"]))
        fallback_val = (
            float(default_weight) if default_weight is not None
            else float(cfg["calc"](cfg["hg_default"], cfg["bl_default"]))
        )
        return float(
            st.number_input(
                "⚖️ الوزن (كجم):", float(lo * 0.5), float(hi * 1.5),
                fallback_val, 5.0, key=f"{key_prefix}_manual",
            )
        )


# ═══════════════════════════════════════════════════════════════════════
# الدردشة والاستديو
# ═══════════════════════════════════════════════════════════════════════

CHAT_FILE = "tawor_chat_rooms.json"
STUDIO_FILE = "tawor_studio_content.json"


def _load_chat_rooms() -> Dict[str, List[Dict[str, Any]]]:
    try:
        if os.path.exists(CHAT_FILE):
            with open(CHAT_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {"🌾 النقاش العام": [], "🧬 نقاش علمي": [], "💰 نقاش اقتصادي": []}


def _save_chat_rooms(data: Dict[str, Any]):
    try:
        tmp = CHAT_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CHAT_FILE)
    except Exception:
        pass


def add_chat_message(room: str, user: str, message: str) -> bool:
    msg = _sanitize_message(message)
    usr = _sanitize_message(user, 40)
    if not msg or not usr:
        return False
    rooms = _load_chat_rooms()
    rooms.setdefault(room, [])
    rooms[room].append(
        {
            "user": usr, "msg": msg,
            "ts": datetime.now().strftime("%H:%M:%S"),
            "date": datetime.now().strftime("%Y-%m-%d"),
            "role": st.session_state.get("user_role", "guest"),
        }
    )
    rooms[room] = rooms[room][-500:]
    _save_chat_rooms(rooms)
    voice_hook("chat_sent", f"تم إرسال رسالة إلى غرفة {room}")  # ✅ إصلاح #8
    return True


def create_chat_room(room_name: str) -> bool:
    rooms = _load_chat_rooms()
    name = _sanitize_message(room_name, 40)
    if name and name not in rooms:
        rooms[name] = []
        _save_chat_rooms(rooms)
        voice_hook("chat_room_created", f"تم إنشاء غرفة {name}")
        return True
    return False


def _load_studio() -> Dict[str, List[Any]]:
    try:
        if os.path.exists(STUDIO_FILE):
            with open(STUDIO_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {"videos": [], "slides": [], "notes": []}


def _save_studio(data: Dict[str, Any]):
    try:
        tmp = STUDIO_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STUDIO_FILE)
    except Exception:
        pass


# ═══════════════════════════════════════════════════════════════════════
# الثوابت
# ═══════════════════════════════════════════════════════════════════════

DUA_SHORT = "رحم الله والدي إسماعيل تاور وأختي ابتسام"
DUA_FULL = "رحم الله والدي إسماعيل تاور وأختي ابتسام وأسكنهما فسيح جناته"
DUA_QURAN = "﴿ رَبَّنَا اغْفِرْ لِي وَلِوَالِدَيَّ وَلِلْمُؤْمِنِينَ يَوْمَ يَقُومُ الْحِسَابُ ﴾"
DUA_VERSE = "﴿ وَقُل رَّبِّ ارْحَمْهُمَا كَمَا رَبَّيَانِي صَغِيرًا ﴾"
DUA_VISITOR = """🕌 <b>إلى زوارنا الكرام:</b><br>
هذه المنصة صدقةٌ جارية عن <b>والدي إسماعيل تاور</b> و<b>أختي ابتسام</b>.<br>
نسألكم بظهر الغيب أن تشاركوا الدعاء. 🤲"""

APP_NAME = "تاور نولجي Tawor Nology"
APP_TAGLINE = "للإنتاج الحيواني وتغذية الحيوان"
APP_VERSION = "11.11.1"  # ✅ تحديث الإصدار
SUPERVISOR = "عبدالقادر إسماعيل تاور"
SUPERVISOR_TITLE = "اختصاصي إنتاج حيواني وتغذية الحيوان"
PLATFORM_URL = "https://tawor-nology.streamlit.app"
WHATSAPP_NUMBER = "+249123533489"
OWNER_EMAIL = "abukram128@gmail.com"
OWNER_PHOTO_FILE = "24027.jpg"
PHOTO_OPTIONS = ["24027.jpg", "14686.jpg", "1000069464.jpg", "14686.JPG"]
LOGO_OPTIONS = ["logo.png", "logo.jpg"]

st.set_page_config(
    page_title=f"{APP_NAME} | {APP_TAGLINE}",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def ensure_owner_photo_saved(target_path: str = OWNER_PHOTO_FILE) -> Optional[str]:
    """حفظ الصورة الشخصية المرفقة أو تجهيز نسخة مصقولة بإطار أنيق."""
    if os.path.exists(target_path) and os.path.getsize(target_path) > 0:
        return target_path
    st_bytes = st.session_state.get("_owner_photo_bytes")
    if st_bytes:
        try:
            with open(target_path, "wb") as f:
                f.write(st_bytes)
            return target_path
        except Exception:
            pass
    return None


def _get_lanczos_filter():
    """✅ إصلاح #4: توافقية Pillow < 9.1."""
    try:
        return PILImage.Resampling.LANCZOS
    except AttributeError:
        return PILImage.LANCZOS


def get_styled_owner_photo_bytes(target_path: str = OWNER_PHOTO_FILE) -> Optional[bytes]:
    """إرجاع الصورة الشخصية بإطار دائري/مقصوص متناسق مع هوية المنصة."""
    p = ensure_owner_photo_saved(target_path)
    if not p or not os.path.exists(p):
        return None
    if not PIL_AVAILABLE or ImageOps is None or ImageDraw is None:
        try:
            with open(p, "rb") as f:
                return f.read()
        except Exception:
            return None
    try:
        img = PILImage.open(p).convert("RGBA")
        size = 360
        resample = _get_lanczos_filter()
        img_sq = ImageOps.fit(img, (size, size), method=resample)

        mask = PILImage.new("L", (size, size), 0)
        draw_m = ImageDraw.Draw(mask)
        draw_m.ellipse((6, 6, size - 6, size - 6), fill=255)

        out = PILImage.new("RGBA", (size, size), (0, 0, 0, 0))
        out.paste(img_sq, (0, 0), mask)

        draw_o = ImageDraw.Draw(out)
        draw_o.ellipse((5, 5, size - 5, size - 5), outline=(27, 94, 32, 255), width=8)
        draw_o.ellipse((12, 12, size - 12, size - 12), outline=(212, 175, 55, 255), width=3)

        buf = io.BytesIO()
        out.save(buf, format="PNG")
        buf.seek(0)
        return buf.getvalue()
    except Exception:
        try:
            with open(p, "rb") as f:
                return f.read()
        except Exception:
            return None


def generate_official_pdf_stamp_png(
    title: str = "ختم معتمد — دراسة جدوى",
    subtitle: str = "عبدالقادر إسماعيل تاور",
    date_str: Optional[str] = None,
) -> Optional[io.BytesIO]:
    """توليد ختم رسمي عربي أنيق ومتصل الحروف (RTL) بصيغة PNG لتقارير PDF."""
    if not MATPLOTLIB_AVAILABLE:
        voice_hook("stamp_fail", "مكتبة الرسم غير متوفرة")
        return None
    try:
        voice_hook("stamp_start", "توليد الختم الرسمي")
        dt_label = date_str or datetime.now().strftime("%Y-%m-%d")
        fp = font_mgr.mpl_font_prop

        # ✅ إصلاح #5: تحقق من توفر الخط العربي
        if fp is None:
            audit_log("STAMP_NO_FONT", "font_mgr.mpl_font_prop is None")
            voice_hook("stamp_warn", "لم يتم تحميل الخط العربي — قد يظهر النص مشوّها")

        fig, ax = plt.subplots(figsize=(4.2, 4.2), dpi=240)
        ax.set_xlim(-1.25, 1.25)
        ax.set_ylim(-1.25, 1.25)
        ax.set_aspect("equal")
        ax.axis("off")

        bg_disk = Circle((0, 0), 1.12, facecolor="#f9fbf9", edgecolor="none", alpha=0.88)
        ax.add_patch(bg_disk)

        outer_ring = Circle((0, 0), 1.12, fill=False, edgecolor="#145219", linewidth=4.5)
        gold_ring = Circle((0, 0), 1.02, fill=False, edgecolor="#c59b27",
                           linewidth=2.0, linestyle=(0, (4, 2)))
        inner_ring = Circle((0, 0), 0.90, fill=False, edgecolor="#1b5e20", linewidth=2.2)
        ax.add_patch(outer_ring); ax.add_patch(gold_ring); ax.add_patch(inner_ring)

        for angle_deg in (0, 45, 90, 135, 180, 225, 270, 315):
            rad = np.deg2rad(angle_deg)
            r_mark = 0.96
            marker_style = "*" if angle_deg % 90 == 0 else "o"
            m_size = 7.5 if angle_deg % 90 == 0 else 3.2
            ax.plot(np.cos(rad) * r_mark, np.sin(rad) * r_mark,
                    marker=marker_style, markersize=m_size, color="#c59b27")

        ax.text(0, 0.56, ar("منصة تاور نولجي العلمية"),
                ha="center", va="center", fontsize=11.0, fontweight="bold",
                color="#145219", fontproperties=fp)

        ax.text(
            0, 0.16, ar(title),
            ha="center", va="center", fontsize=10.5, fontweight="bold",
            color="#8e1b1b", fontproperties=fp,
            bbox=dict(boxstyle="round,pad=0.36", facecolor="#fffdf5",
                      edgecolor="#c59b27", linewidth=1.6),
        )

        ax.plot([-0.62, 0.62], [-0.10, -0.10], color="#c59b27", linewidth=1.2, alpha=0.85)

        ax.text(0, -0.30, ar(subtitle),
                ha="center", va="center", fontsize=10.0, fontweight="bold",
                color="#1a1a1a", fontproperties=fp)

        ax.text(0, -0.54, ar("الإنتاج الحيواني وتغذية الحيوان"),
                ha="center", va="center", fontsize=8.0,
                color="#2e5932", fontproperties=fp)

        ax.text(0, -0.72, ar(f"التاريخ: {dt_label}"),
                ha="center", va="center", fontsize=8.2, fontweight="bold",
                color="#37474f", fontproperties=fp)

        buf = io.BytesIO()
        plt.savefig(buf, format="png", transparent=True,
                    bbox_inches="tight", pad_inches=0.05)
        plt.close(fig)
        buf.seek(0)
        voice_hook("stamp_done", f"تم توليد الختم: {title}")
        return buf
    except Exception as e:
        audit_log("STAMP_FAIL", str(e))
        voice_hook("stamp_fail", "فشل توليد الختم")
        return None


def chart_fig_to_png_bytes(fig: Any, width_px: int = 1100, height_px: int = 520) -> Optional[bytes]:
    """تحويل رسم بياني (Plotly أو Matplotlib) إلى بايتات PNG لتضمينه في PDF أو الجدوى."""
    if fig is None:
        return None
    fp = font_mgr.mpl_font_prop
    try:
        if MATPLOTLIB_AVAILABLE and hasattr(fig, "savefig"):
            buf = io.BytesIO()
            fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
            buf.seek(0)
            return buf.getvalue()

        if PLOTLY_AVAILABLE and hasattr(fig, "to_image"):
            try:
                return fig.to_image(format="png", width=width_px, height=height_px, scale=1.5)
            except Exception:
                pass

        if MATPLOTLIB_AVAILABLE and hasattr(fig, "data"):
            mfig, ax = plt.subplots(figsize=(9, 4.2), dpi=140)
            for tr in getattr(fig, "data", []):
                x_vals = getattr(tr, "x", None)
                y_vals = getattr(tr, "y", None)
                name_lbl = getattr(tr, "name", "")
                if x_vals is not None and y_vals is not None:
                    ax.plot(x_vals, y_vals, marker="o", linewidth=2, label=ar(name_lbl))
            title_txt = ""
            if hasattr(fig, "layout") and getattr(fig.layout, "title", None):
                title_txt = getattr(fig.layout.title, "text", "") or ""
            if title_txt:
                ax.set_title(ar(title_txt), fontsize=12, fontweight="bold", fontproperties=fp)
            ax.grid(True, linestyle="--", alpha=0.4)
            # ✅ إصلاح #3: تجنّب legend(prop=None)
            has_names = any(getattr(tr, "name", None) for tr in getattr(fig, "data", []))
            if has_names:
                if fp is not None:
                    ax.legend(prop=fp)
                else:
                    ax.legend()
            buf = io.BytesIO()
            mfig.savefig(buf, format="png", dpi=140, bbox_inches="tight", facecolor="white")
            plt.close(mfig)
            buf.seek(0)
            return buf.getvalue()
    except Exception:
        pass
    return None


def get_platform_voiceover_script() -> List[Dict[str, str]]:
    """نص تعليق صوتي متزامن مع شرائح الفيديو التوضيحي لشرح عمل المنصة."""
    return [
        {
            "step": "المقدمة والهوية",
            "narration": (
                "أهلاً بكم في منصة تاور نولجي للإنتاج الحيواني وتغذية الحيوان، "
                "من إعداد وتطوير عبدالقادر إسماعيل تاور، وهي صدقة جارية عن والدي إسماعيل تاور وأختي ابتسام."
            ),
        },
        {
            "step": "تركيب الأعلاف وبدائل الحليب",
            "narration": (
                "توفر المنصة أدوات متقدمة لتركيب الأعلاف باستخدام البرمجة الخطية وغير الخطية "
                "وفق المعايير العالمية مثل NRC وINRA وFAO وRoss 308 مع موازنة البروتين والطاقة والمعادن والزيوت وتقليل التكلفة."
            ),
        },
        {
            "step": "قياس الأوزان ودراسات الجدوى",
            "narration": (
                "تتيح المنصة تقدير الأوزان بشريط القياس التفاعلي على الصورة، وحساب التهوية والأبعاد، "
                "إلى جانب إجراء دراسات جدوى فنية واقتصادية شاملة تشمل التكاليف والإيرادات ونقطة التعادل."
            ),
        },
        {
            "step": "التقارير المعتمدة والختم",
            "narration": (
                "يمكنك تصدير تقارير PDF متكاملة باللغة العربية تتضمن البيانات الفنية والاقتصادية والرسوم البيانية والختم الرسمي المعتمد."
            ),
        },
    ]


def build_walkthrough_video_mp4(
    output_path: str = "tawor_walkthrough.mp4",
    photo_path: Optional[str] = None,
) -> Optional[str]:
    """إنشاء فيديو توضيحي يشرح أقسام المنصة وأسلوب عملها."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fp = font_mgr.mpl_font_prop
    voice_hook("video_start", "بدء إنشاء الفيديو التوضيحي")
    try:
        slides_data = [
            (
                "تاور نولجي Tawor Nology",
                "منصة متكاملة للإنتاج الحيواني وتغذية الحيوان — الإصدار 11.11.1",
                "عبدالقادر إسماعيل تاور | رحم الله والدي إسماعيل تاور وأختي ابتسام",
            ),
            (
                "1. تركيب الأعلاف وبدائل الحليب",
                "تحسين خطي LP وغير خطي SLSQP وفق معايير NRC و INRA و FAO و Ross 308",
                "تحليل دقيق للبروتين والطاقة والألياف والمعادن والزيوت وتكلفة العليقة",
            ),
            (
                "2. قياس الأوزان والدراسات العلمية",
                "شريط القياس بأسهم دقيقة على الصورة، والتهوية والأبعاد، ودراسات الجدوى الاقتصادية",
                "مؤشرات فنية واقتصادية شاملة ونقاط التعادل وصافي العائد",
            ),
            (
                "3. تقارير PDF المعتمدة بالرسوم والختم",
                "تصدير كل دراسة أو تركيبة أو حليب مع الرسوم البيانية المرافقة والختم الرسمي",
                "تقارير عربية واضحة وجاهزة للطباعة والمشاركة العملية",
            ),
        ]

        fig, ax = plt.subplots(figsize=(10, 5.6), dpi=120)
        _last_slide = {"idx": -1}

        def _render_frame(frame_idx: int):
            slide_idx = min(frame_idx // 25, len(slides_data) - 1)
            if slide_idx != _last_slide["idx"]:
                _last_slide["idx"] = slide_idx
                voice_hook("video_slide", slides_data[slide_idx][0])

            ax.clear()
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis("off")

            title_s, body_s, foot_s = slides_data[slide_idx]

            bg = Rectangle((0.02, 0.03), 0.96, 0.94, facecolor="#f4f8f4",
                           edgecolor="#1b5e20", linewidth=3)
            ax.add_patch(bg)

            header_bar = Rectangle((0.02, 0.80), 0.96, 0.17, facecolor="#1b5e20",
                                   edgecolor="#d4af37", linewidth=2)
            ax.add_patch(header_bar)

            ax.text(0.5, 0.885, ar(title_s), ha="center", va="center",
                    fontsize=18, fontweight="bold", color="white", fontproperties=fp)

            # ✅ إصلاح #1: لفّ النص يدويًا بدل wrap=True (غير مدعوم قبل Matplotlib 3.7)
            wrapped_body = "\n".join(textwrap.wrap(body_s, width=42))
            display_body = "\n".join(ar(line) for line in wrapped_body.split("\n"))
            ax.text(0.5, 0.56, display_body, ha="center", va="center",
                    fontsize=13.5, fontweight="bold", color="#1a237e",
                    fontproperties=fp, linespacing=1.6)

            ax.text(0.5, 0.35, ar(foot_s), ha="center", va="center",
                    fontsize=11, color="#333333", fontproperties=fp)

            progress = ((frame_idx % 25) + 1) / 25.0
            ax.add_patch(Rectangle((0.15, 0.16), 0.70, 0.035,
                                   facecolor="#e0e0e0", edgecolor="none"))
            ax.add_patch(Rectangle((0.15, 0.16), 0.70 * progress, 0.035,
                                   facecolor="#2e7d32", edgecolor="none"))

            # ✅ إصلاح #2: صورة المالك بنسب صحيحة
            img_p = photo_path or ensure_owner_photo_saved()
            if img_p and os.path.exists(img_p) and PIL_AVAILABLE:
                try:
                    p_img = PILImage.open(img_p)
                    w, h = p_img.size
                    img_ratio = w / max(h, 1)
                    bx0, by0, bx1, by1 = 0.05, 0.05, 0.19, 0.27
                    box_w, box_h = bx1 - bx0, by1 - by0
                    box_ratio = box_w / box_h
                    if img_ratio > box_ratio:
                        new_w = box_w
                        new_h = box_w / img_ratio
                    else:
                        new_h = box_h
                        new_w = box_h * img_ratio
                    cx = (bx0 + bx1) / 2
                    cy = (by0 + by1) / 2
                    ax.imshow(p_img,
                              extent=[cx - new_w / 2, cx + new_w / 2,
                                      cy - new_h / 2, cy + new_h / 2],
                              aspect="auto", zorder=5)
                except Exception:
                    pass

        total_frames = len(slides_data) * 25
        anim = animation.FuncAnimation(fig, _render_frame, frames=total_frames, interval=120)

        saved_path = None
        try:
            writer = animation.FFMpegWriter(fps=8, bitrate=1200)
            anim.save(output_path, writer=writer)
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                saved_path = output_path
        except Exception:
            try:
                gif_path = os.path.splitext(output_path)[0] + ".gif"
                anim.save(gif_path, writer="pillow", fps=6)
                if os.path.exists(gif_path) and os.path.getsize(gif_path) > 0:
                    saved_path = gif_path
            except Exception:
                saved_path = None

        plt.close(fig)
        if saved_path:
            voice_hook("video_done", f"تم إنشاء الفيديو: {os.path.basename(saved_path)}")
        else:
            voice_hook("video_fail", "فشل إنشاء الفيديو التوضيحي")
        return saved_path
    except Exception as e:
        audit_log("VIDEO_FAIL", str(e))
        voice_hook("video_fail", "فشل إنشاء الفيديو التوضيحي")
        return None
        # ═══════════════════════════════════════════════════════════════════════
# 📚 مكتبة الأعلاف — v11.11.1 (مصحّح)
# ═══════════════════════════════════════════════════════════════════════


def _feed(cp, dc, se, ndf, adf, ee, ash, ca, p, lys, met, price, desc, src):
    """
    مُنشئ سجل علفي موحّد.
    الوحدات:
      CP, SE, NDF, ADF, EE, ASH, Ca, P, Lys, Met : %
      DC : معامل الهضم (0–1)
      price : وحدة/طن
    """
    return {
        "CP": cp,
        "DC": dc,
        "SE": se,
        "NDF": ndf,
        "ADF": adf,
        "EE": ee,
        "ASH": ash,
        "Ca": ca,
        "P": p,
        "Lys": lys,
        "Met": met,
        "price": price,
        "desc": desc,
        "src": src,
    }


BIG_FEEDS_LIBRARY = {
    "🌾 الحبوب ومصادر الطاقة": {
        "ذرة صفراء": _feed(8.5, 0.85, 80, 9.5, 3.2, 3.8, 1.3, 0.02, 0.27, 0.24, 0.17, 230, "الطاقة", "NRC 2012"),
        "ذرة بيضاء": _feed(8.8, 0.83, 78, 10.2, 3.5, 3.5, 1.4, 0.02, 0.26, 0.25, 0.18, 225, "بديل", "NRC 2012"),
        "ذرة شامية": _feed(8.3, 0.86, 82, 9, 3, 4, 1.2, 0.02, 0.28, 0.23, 0.16, 240, "طاقة", "NRC 2012"),
        "ذرة رفيعة (سورجم)": _feed(10, 0.78, 70, 12.5, 5.5, 3, 1.8, 0.03, 0.3, 0.22, 0.17, 195, "بديل", "NRC 2012"),
        "شعير مطحون": _feed(11.5, 0.8, 71, 18.5, 7.5, 2.2, 2.5, 0.05, 0.35, 0.42, 0.2, 210, "مجترات", "NRC 2012"),
        "شعير كامل": _feed(10.8, 0.75, 68, 22, 9, 2, 2.8, 0.05, 0.33, 0.4, 0.18, 200, "جرش", "NRC 2012"),
        "قمح محلي": _feed(12, 0.85, 75, 11.5, 3.8, 2, 1.6, 0.04, 0.32, 0.35, 0.2, 240, "طاقة", "NRC 2012"),
        "قمح مستورد": _feed(11.5, 0.87, 78, 11, 3.5, 1.9, 1.5, 0.04, 0.33, 0.34, 0.19, 245, "طاقة", "NRC 2012"),
        "جريش أرز": _feed(7.8, 0.82, 82, 5.5, 2.5, 8.5, 4.2, 0.06, 0.3, 0.28, 0.18, 240, "عالية", "NRC 2012"),
        "دخن محلي": _feed(11, 0.75, 68, 15.5, 6.5, 4, 2.2, 0.05, 0.31, 0.28, 0.2, 220, "بديل", "NRC 2012"),
        "شوفان علفي": _feed(11, 0.76, 62, 27.5, 13.5, 5, 3, 0.08, 0.35, 0.4, 0.18, 260, "خيول", "NRC 2007"),
        "كسرة خبز": _feed(10.5, 0.82, 75, 8, 3.5, 5.5, 3.5, 0.1, 0.2, 0.28, 0.17, 160, "اقتصادي", "INRA 2018"),
        "مكرونة مكسرة": _feed(11, 0.88, 80, 3.5, 1.5, 1.5, 1, 0.03, 0.2, 0.28, 0.15, 190, "طاقة", "INRA 2018"),
        "تمر مجفف (دقل)": _feed(5.5, 0.85, 68, 15, 8.5, 1, 3.5, 0.1, 0.1, 0.1, 0.05, 180, "اقتصادي", "FAO 2010"),
        "تفل بنجر السكر": _feed(8.5, 0.65, 55, 45, 28, 1, 8.5, 0.7, 0.1, 0.3, 0.15, 190, "مجترات", "INRA 2018"),
        "تفل زيتون": _feed(8, 0.55, 35, 50, 35, 12, 7, 0.5, 0.15, 0.2, 0.1, 130, "زيوت", "INRA 2018"),
    },
    "🌱 الأكساب ومصادر البروتين": {
        "كسب فول صويا 44%": _feed(44, 0.9, 74, 13.5, 8, 1.8, 6, 0.35, 0.65, 2.7, 0.6, 440, "رئيسي", "NRC 2012"),
        "كسب فول صويا 48%": _feed(48, 0.91, 76, 12, 7, 1.5, 6.2, 0.35, 0.65, 3, 0.68, 480, "مرتفع", "NRC 2012"),
        "أمباز الفول السوداني": _feed(46, 0.88, 73, 15.5, 8.5, 1.5, 5.5, 0.2, 0.65, 1.6, 0.45, 460, "ممتاز", "NRC 2012"),
        "كسب عباد الشمس 36%": _feed(36, 0.76, 42, 38.5, 25.5, 2.5, 6.5, 0.4, 1, 1.2, 0.7, 310, "اقتصادي", "NRC 2012"),
        "كسب عباد الشمس 32%": _feed(32, 0.72, 38, 42, 28, 2, 7, 0.42, 0.95, 1.1, 0.65, 290, "اقتصادي", "NRC 2012"),
        "كسب بذور القطن": _feed(41, 0.78, 55, 24.5, 15.5, 1.2, 6.5, 0.2, 1.1, 1.8, 0.6, 290, "جوسيبول", "NRC 2012"),
        "كسب بذور الكتان": _feed(32, 0.82, 65, 18.5, 10.5, 2.8, 5.8, 0.35, 0.85, 1.2, 0.55, 340, "أوميغا3", "NRC 2007"),
        "كسب السمسم": _feed(42, 0.84, 70, 14.5, 9.5, 8.5, 12.5, 2, 1.2, 1.3, 1, 520, "غني Ca", "NRC 2007"),
        "كسب جلوتين 60%": _feed(60, 0.92, 85, 8.5, 5.5, 2.5, 3.5, 0.15, 0.5, 1.1, 1.8, 520, "Met", "NRC 2012"),
        "كسب نواة النخيل": _feed(16, 0.65, 52, 55.5, 35.5, 6.5, 4.5, 0.3, 0.55, 0.55, 0.28, 200, "رخيص", "FAO 2010"),
        "كسب الكانولا": _feed(36, 0.82, 60, 28, 18, 3.5, 6.5, 0.65, 1.1, 1.9, 0.7, 400, "متوازن", "NRC 2012"),
        "فول صويا كامل": _feed(38, 0.85, 78, 15, 10, 18, 4.5, 0.25, 0.55, 2.5, 0.55, 420, "معالجة", "NRC 2012"),
        "بازلاء علفية": _feed(22, 0.82, 70, 15, 8, 1.5, 3, 0.1, 0.4, 1.5, 0.25, 320, "متوازن", "NRC 2012"),
    },
    "🚜 المخلفات الزراعية": {
        "نخالة قمح (ردة)": _feed(15, 0.72, 45, 35.5, 12.5, 3.5, 5.5, 0.12, 1.1, 0.6, 0.25, 150, "اقتصادية", "NRC 2001"),
        "نخالة ذرة": _feed(9.5, 0.65, 40, 40, 15, 4, 2, 0.1, 0.75, 0.3, 0.15, 140, "اقتصادية", "NRC 2001"),
        "البرسيم الجاف": _feed(16.5, 0.6, 35, 42.5, 32.5, 2, 10.5, 1.5, 0.25, 0.85, 0.25, 170, "بروتين", "NRC 2001"),
        "برسيم حجازي": _feed(18, 0.62, 38, 40, 30, 2.2, 11, 1.6, 0.26, 0.9, 0.28, 175, "أفضل", "NRC 2001"),
        "مولاس قصب السكر": _feed(4, 0.95, 50, 1.5, 0.8, 0.5, 8.5, 0.7, 0.05, 0.03, 0.02, 120, "طاقة", "NRC 2001"),
        "تبن قمح": _feed(3.2, 0.35, 18, 72.5, 45.5, 1.5, 8.5, 0.3, 0.08, 0.15, 0.05, 80, "حشو", "NRC 2001"),
        "تبن فول": _feed(4.5, 0.4, 22, 68, 42, 1.2, 7.5, 0.35, 0.1, 0.18, 0.08, 90, "أفضل", "NRC 2001"),
        "قش أرز": _feed(3.5, 0.3, 15, 70, 45, 1.5, 12, 0.2, 0.06, 0.12, 0.05, 65, "حشو", "NRC 2007"),
        "سعف نخيل مطحون": _feed(4, 0.3, 20, 65, 42, 2, 7, 0.35, 0.08, 0.15, 0.06, 55, "ألياف", "FAO 2010"),
        "مخلفات النخيل": _feed(6.5, 0.7, 60, 25, 15, 5, 3.5, 0.15, 0.15, 0.25, 0.1, 100, "إبل", "FAO 2010"),
    },
    "🧬 مصادر البروتين الحيواني": {
        "مسحوق أسماك 60%": _feed(60, 0.85, 65, 2.5, 1.5, 8.5, 22.5, 5.5, 3.2, 4.5, 1.8, 850, "ممتاز", "NRC 2012"),
        "مسحوق أسماك 72%": _feed(72, 0.9, 72, 2, 1, 9.5, 18.5, 4.8, 2.8, 5.5, 2.2, 1100, "مرتفع", "NRC 2012"),
        "مسحوق اللحم والعظم": _feed(50, 0.75, 50, 3.5, 2.5, 10.5, 32.5, 9, 4.5, 2.5, 0.7, 620, "Ca+P", "NRC 2012"),
        "مسحوق الدم": _feed(80, 0.65, 55, 1, 0.5, 1.5, 6, 0.3, 0.3, 7, 1, 780, "هضم منخفض", "NRC 2012"),
        "مسحوق ريش": _feed(82, 0.7, 60, 1.5, 1, 3, 4, 0.25, 0.35, 2, 0.5, 650, "معالجة", "NRC 2012"),
        "مركزات دواجن": _feed(40, 0.85, 60, 8.5, 4.5, 3.5, 12.5, 2.5, 1.2, 2.5, 0.9, 650, "جاهزة", "NRC 2012"),
        "مركزات مواشي": _feed(36, 0.8, 55, 15.5, 8.5, 3, 15.5, 3, 1.5, 2, 0.7, 600, "جاهزة", "NRC 2001"),
        "حشرات مجففة (BSF)": _feed(42, 0.8, 68, 8, 5, 35, 8, 0.8, 0.9, 2.6, 0.85, 1800, "مستدام", "FAO 2013"),
    },
    "🌰 الزيوت النباتية والحيوانية": {
        "زيت ذرة": _feed(0, 0, 220, 0, 0, 100, 0, 0, 0, 0, 0, 1500, "أوميغا6", "NRC 2012"),
        "زيت فول الصويا": _feed(0, 0, 215, 0, 0, 100, 0, 0, 0, 0, 0, 1350, "متوازن", "Ross 308"),
        "زيت عباد الشمس": _feed(0, 0, 210, 0, 0, 100, 0, 0, 0, 0, 0, 1300, "أوميغا6", "NRC 2007"),
        "زيت الكتان": _feed(0, 0, 205, 0, 0, 100, 0, 0, 0, 0, 0, 1700, "أوميغا3", "NRC 2007"),
        "زيت جوز الهند": _feed(0, 0, 230, 0, 0, 100, 0, 0, 0, 0, 0, 1900, "MCT", "NRC 2012"),
        "زيت النخيل": _feed(0, 0, 215, 0, 0, 100, 0, 0, 0, 0, 0, 1100, "مقاوم", "NRC 2012"),
        "زيت الكانولا": _feed(0, 0, 200, 0, 0, 100, 0, 0, 0, 0, 0, 1450, "متوازن", "NRC 2012"),
        "شحم حيواني (Tallow)": _feed(0, 0, 230, 0, 0, 100, 0, 0, 0, 0, 0, 900, "طاقة", "NRC 2012"),
        "زيت السمك (Fish Oil)": _feed(0, 0, 235, 0, 0, 100, 0, 0, 0, 0, 0, 3800, "EPA", "NRC Fish"),
    },
    "🧪 الأحماض الأمينية": {
        "ليسين نقي": _feed(94, 1, 0, 0, 0, 0, 0.5, 0, 0, 94, 0, 4200, "أساسي", "NRC 2012"),
        "ميثيونين نقي": _feed(58, 1, 0, 0, 0, 0, 0.3, 0, 0, 0, 58, 5800, "دواجن", "NRC 2012"),
        "ثريونين نقي": _feed(72, 1, 0, 0, 0, 0, 0.2, 0, 0, 0, 0, 4800, "ثالث", "NRC 2012"),
        "تريبتوفان نقي": _feed(85, 1, 0, 0, 0, 0, 0.1, 0, 0, 0, 0, 9500, "دواجن", "NRC 2012"),
    },
    "🔬 الإنزيمات والبريمكسات": {
        "بريمكس تسمين دواجن": _feed(0, 0, 0, 0, 0, 0, 100, 18, 8, 0, 0, 4800, "فيتامينات", "NRC 1994"),
        "بريمكس بياض": _feed(0, 0, 0, 0, 0, 0, 100, 22, 7, 0, 0, 5000, "بياض", "NRC 1994"),
        "بريمكس أبقار": _feed(0, 0, 0, 0, 0, 0, 100, 20, 10, 0, 0, 5200, "أبقار", "NRC 2001"),
        "بريمكس مجترات": _feed(0, 0, 0, 0, 0, 0, 100, 18, 9, 0, 0, 4500, "مجترات", "NRC 2007"),
        "بريمكس خيول": _feed(0, 0, 0, 0, 0, 0, 100, 15, 8, 0, 0, 5500, "خيول", "NRC 2007"),
        "بريمكس إبل": _feed(0, 0, 0, 0, 0, 0, 100, 20, 10, 0, 0, 5300, "إبل", "FAO 2010"),
        "بريمكس أسماك": _feed(0, 0, 0, 0, 0, 0, 100, 15, 7, 0, 0, 5800, "أسماك", "NRC Fish"),
        "إنزيم فايتيز": _feed(0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 0, 4200, "تحرير P", "NRC 2012"),
        "خمائر حية": _feed(45, 0.75, 30, 8, 4, 1, 8, 0.15, 1.2, 3, 0.7, 8500, "مجترات", "NRC 2001"),
    },
    "🪨 الأملاح والمعادن": {
        "الحجر الجيري": _feed(0, 0, 0, 0, 0, 0, 99.5, 38, 0, 0, 0, 40, "Ca", "NRC 2012"),
        "فوسفات ثنائي الكالسيوم": _feed(0, 0, 0, 0, 0, 0, 98.5, 23, 18, 0, 0, 280, "Ca+P", "NRC 2012"),
        "فوسفات أحادي الكالسيوم": _feed(0, 0, 0, 0, 0, 0, 99, 17, 22, 0, 0, 320, "P", "NRC 2012"),
        "ملح الطعام": _feed(0, 0, 0, 0, 0, 0, 99.9, 0, 0, 0, 0, 30, "NaCl", "NRC 2012"),
        "بيكربونات الصوديوم": _feed(0, 0, 0, 0, 0, 0, 99, 0, 0, 0, 0, 340, "مضاد", "NRC 2001"),
        "أكسيد المغنيسيوم": _feed(0, 0, 0, 0, 0, 0, 99.5, 0, 0, 0, 0, 480, "Mg", "NRC 2007"),
        "يوريا علفية": _feed(287, 0.95, 0, 0, 0, 0, 1, 0, 0, 0, 0, 480, "NPN", "NRC 2001"),
        "مضاد سموم فطرية": _feed(0, 0, 0, 0, 0, 0, 85, 0, 0, 0, 0, 950, "أفلاتوكسين", "NRC 2012"),
    },
    "💊 الفيتامينات": {
        "فيتامين A": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 4200, "نمو", "NRC 2012"),
        "فيتامين D3": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 5200, "Ca", "NRC 2012"),
        "فيتامين E": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 5800, "أكسدة", "NRC 2012"),
        "كولين كلوريد": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 3200, "B4", "NRC 2012"),
    },
}


# ═══════════════════════════════════════════════════════════════════════
# 🔍 الفهارس والمساعدات
# ═══════════════════════════════════════════════════════════════════════

@lru_cache(maxsize=1)
def _get_ingredient_lookup() -> Dict[str, Dict[str, float]]:
    """فهرس مسطّح لكل الأعلاف (اسم → بيانات). يُبنى مرة واحدة."""
    lookup: Dict[str, Dict[str, float]] = {}
    for cat in BIG_FEEDS_LIBRARY.values():
        for name, data in cat.items():
            lookup[name] = data
    return lookup


@lru_cache(maxsize=1)
def get_oil_ingredients_set() -> frozenset:
    """✅ إصلاح #4: مجموعة سريعة (frozenset) لأسماء الزيوت."""
    return frozenset(BIG_FEEDS_LIBRARY.get("🌰 الزيوت النباتية والحيوانية", {}).keys())


def get_oil_ingredients() -> Dict[str, Dict[str, float]]:
    """إرجاع قاموس الزيوت (اسم → بيانات). متوافق مع الاستخدام السابق."""
    return BIG_FEEDS_LIBRARY.get("🌰 الزيوت النباتية والحيوانية", {})


def get_total_ingredient_count() -> int:
    return len(_get_ingredient_lookup())


def get_all_categories() -> List[str]:
    """✅ إصلاح #7: مساعد للواجهة — يُرجع قائمة الفئات."""
    return list(BIG_FEEDS_LIBRARY.keys())


def get_category_ingredients(category: str) -> Dict[str, Dict[str, float]]:
    """مساعد للواجهة — يُرجع أعلاف فئة معيّنة."""
    return BIG_FEEDS_LIBRARY.get(category, {})


def get_ingredient_info(name: str) -> Optional[Dict[str, float]]:
    """بحث سريع عن علف بالاسم (يستخدم الفهرس المخزّن)."""
    return _get_ingredient_lookup().get(name)


@lru_cache(maxsize=1)
def _validate_feeds_library() -> Dict[str, Any]:
    """
    ✅ إصلاح #6: فحص اتساق المكتبة مرة واحدة.
    - كل الزيوت EE=100 و CP=0
    - لا قيم سالبة
    - كل الأسماء فريدة (لا تكرار بين الفئات)
    """
    issues: List[str] = []
    seen_names: Set[str] = set()
    duplications: List[str] = []

    for cat, items in BIG_FEEDS_LIBRARY.items():
        for name, data in items.items():
            if name in seen_names:
                duplications.append(name)
            seen_names.add(name)

            # سالب
            for k, v in data.items():
                if isinstance(v, (int, float)) and v < 0:
                    issues.append(f"{name}: قيمة سالبة في {k}={v}")

            # الزيوت: EE=100 و CP=0
            if cat == "🌰 الزيوت النباتية والحيوانية":
                if abs(float(data.get("EE", 0)) - 100.0) > 0.01:
                    issues.append(f"{name}: زيت لكن EE={data.get('EE')} ≠ 100")
                if float(data.get("CP", 0)) != 0:
                    issues.append(f"{name}: زيت لكن CP={data.get('CP')} ≠ 0")

    if duplications:
        issues.append(f"أسماء مكرّرة: {duplications}")

    return {
        "valid": len(issues) == 0,
        "issues": issues,
        "total": len(seen_names),
        "categories": len(BIG_FEEDS_LIBRARY),
    }


# ═══════════════════════════════════════════════════════════════════════
# 🛢️ معايير الزيوت لكل نوع إنتاج
# ═══════════════════════════════════════════════════════════════════════

MAX_OIL_PERCENTAGE = {
    "دواجن_بادي": {"max": 8.0, "optimal": 5.0, "source": "Ross 308"},
    "دواجن_نامي": {"max": 7.0, "optimal": 4.5, "source": "Ross 308"},
    "دواجن_ناهي": {"max": 7.0, "optimal": 4.0, "source": "Ross 308"},
    "دواجن_بياض": {"max": 5.0, "optimal": 2.5, "source": "NRC 1994"},
    # ✅ إصلاح #5: إضافة مفاتيح كانت غائبة
    "دواجن_لاحم": {"max": 8.0, "optimal": 5.0, "source": "Ross 308"},
    "سمان_تسمين": {"max": 6.0, "optimal": 4.0, "source": "NRC 1994"},
    "سمان_بياض": {"max": 4.0, "optimal": 2.5, "source": "NRC 1994"},
    "أبقار_حليب_عالي": {"max": 6.0, "optimal": 4.0, "source": "NRC 2001"},
    "أبقار_حليب_متوسط": {"max": 5.0, "optimal": 3.5, "source": "NRC 2001"},
    "أبقار_حليب_منخفض": {"max": 5.0, "optimal": 3.0, "source": "NRC 2001"},
    "أبقار_تسمين_مكثف": {"max": 5.0, "optimal": 3.5, "source": "NRC 1996"},
    "أبقار_تسمين_عادي": {"max": 4.0, "optimal": 3.0, "source": "NRC 1996"},
    "أغنام_تسمين_مكثف": {"max": 5.0, "optimal": 3.5, "source": "NRC 2007"},
    "أغنام_تسمين_عادي": {"max": 4.0, "optimal": 3.0, "source": "NRC 2007"},
    "أغنام_مرضعات": {"max": 5.0, "optimal": 3.5, "source": "NRC 2007"},
    "ماعز_حلابة_عالي": {"max": 5.0, "optimal": 3.5, "source": "NRC 2007"},
    "ماعز_حلابة_متوسط": {"max": 5.0, "optimal": 3.0, "source": "NRC 2007"},
    "إبل_حليب": {"max": 5.0, "optimal": 3.5, "source": "FAO 2010"},
    "إبل_تسمين": {"max": 4.0, "optimal": 3.0, "source": "FAO 2010"},
    "خيول_رياضة_مكثف": {"max": 10.0, "optimal": 7.0, "source": "NRC Horses"},
    "خيول_رياضة_عادي": {"max": 8.0, "optimal": 5.0, "source": "NRC Horses"},
    "أسماك_بادئ": {"max": 15.0, "optimal": 10.0, "source": "NRC Fish"},
    "أسماك_نمو": {"max": 12.0, "optimal": 8.0, "source": "NRC Fish"},
    "أسماك_تسمين": {"max": 10.0, "optimal": 6.0, "source": "NRC Fish"},
    "أرانب_تسمين": {"max": 3.0, "optimal": 2.0, "source": "NRC 2007"},
    "أرانب_حليب": {"max": 4.0, "optimal": 2.5, "source": "NRC 2007"},
}


def get_oil_standard(key: str) -> Dict[str, Any]:
    """
    إرجاع معيار الزيوت حسب المفتاح `animal_production`.
    - يبحث أولاً عن تطابق تام.
    - ثم عن تطابق بادئة (مثلاً `أبقار_...` لأي إنتاج أبقار).
    - ثم يرجع الافتراضي الآمن (5%).
    """
    if key in MAX_OIL_PERCENTAGE:
        return MAX_OIL_PERCENTAGE[key]

    # ✅ إصلاح #5: استدلال ذكي عند غياب المفتاح
    if key:
        prefix = key.split("_", 1)[0] if "_" in key else key
        for k, v in MAX_OIL_PERCENTAGE.items():
            if k.startswith(prefix + "_"):
                return v

    return {"max": 5.0, "optimal": 3.0, "source": "عام"}


# ═══════════════════════════════════════════════════════════════════════
# 🐄 حدود استخدام المكوّنات حسب نوع الحيوان (%)
# ═══════════════════════════════════════════════════════════════════════

INGREDIENT_LIMITS_BY_ANIMAL = {
    "دواجن": {
        "يوريا علفية": (0, 0),
        "نخالة قمح (ردة)": (0, 10),
        "نخالة ذرة": (0, 5),
        "تبن قمح": (0, 2),
        "قش أرز": (0, 2),
        "كسب بذور القطن": (0, 5),
        "كسب السمسم": (0, 8),
        "كسب الكانولا": (0, 8),
        "ملح الطعام": (0.2, 0.4),
        "الحجر الجيري": (0.8, 2),
        "فوسفات ثنائي الكالسيوم": (0.5, 2.5),
        "بريمكس تسمين دواجن": (0.2, 0.35),
        "بريمكس بياض": (0.2, 0.35),
        "ليسين نقي": (0, 0.5),
        "ميثيونين نقي": (0, 0.4),
    },
    # ✅ إصلاح #1: إضافة حدود سمان (مشابهة للدواجن مع تعديل بسيط)
    "سمان": {
        "يوريا علفية": (0, 0),
        "نخالة قمح (ردة)": (0, 8),
        "نخالة ذرة": (0, 5),
        "تبن قمح": (0, 1.5),
        "قش أرز": (0, 1.5),
        "كسب بذور القطن": (0, 4),
        "كسب السمسم": (0, 6),
        "كسب الكانولا": (0, 6),
        "ملح الطعام": (0.15, 0.35),
        "الحجر الجيري": (0.8, 2),
        "فوسفات ثنائي الكالسيوم": (0.5, 2.5),
        "بريمكس تسمين دواجن": (0.2, 0.35),
        "بريمكس بياض": (0.2, 0.35),
        "ليسين نقي": (0, 0.45),
        "ميثيونين نقي": (0, 0.35),
    },
    "أبقار": {
        "يوريا علفية": (0, 1.5),
        "نخالة قمح (ردة)": (0, 30),
        "كسب بذور القطن": (0, 20),
        "كسب السمسم": (0, 15),
        "ملح الطعام": (0.3, 0.5),
        "بيكربونات الصوديوم": (0.5, 1),
        "الحجر الجيري": (0, 3.5),
        "فوسفات ثنائي الكالسيوم": (0, 2),
        "بريمكس أبقار": (0.15, 0.3),
        "بريمكس مجترات": (0.15, 0.3),
        "مضاد سموم فطرية": (0.05, 0.15),
    },
    "أغنام": {
        "يوريا علفية": (0, 1),
        "نخالة قمح (ردة)": (0, 25),
        "كسب بذور القطن": (0, 15),
        "ملح الطعام": (0.3, 0.5),
        "بيكربونات الصوديوم": (0.5, 1),
        "بريمكس مجترات": (0.15, 0.3),
        "الحجر الجيري": (0, 3),
        "فوسفات ثنائي الكالسيوم": (0, 2),
    },
    "ماعز": {
        "يوريا علفية": (0, 1),
        "نخالة قمح (ردة)": (0, 25),
        "ملح الطعام": (0.3, 0.5),
        "بيكربونات الصوديوم": (0.5, 1),
        "بريمكس مجترات": (0.15, 0.3),
        "الحجر الجيري": (0, 3),
        "فوسفات ثنائي الكالسيوم": (0, 2),
    },
    "إبل": {
        "يوريا علفية": (0, 1),
        "نخالة قمح (ردة)": (0, 20),
        "ملح الطعام": (0.3, 0.5),
        "بيكربونات الصوديوم": (0.5, 1),
        "بريمكس إبل": (0.15, 0.3),
        "الحجر الجيري": (0, 3),
        "فوسفات ثنائي الكالسيوم": (0, 2),
    },
    "خيول": {
        "يوريا علفية": (0, 0.5),
        "نخالة قمح (ردة)": (0, 20),
        "ملح الطعام": (0.3, 0.5),
        "بريمكس خيول": (0.15, 0.3),
        "الحجر الجيري": (0, 2.5),
        "فوسفات ثنائي الكالسيوم": (0, 2),
    },
    "أسماك": {
        "يوريا علفية": (0, 0),
        "نخالة قمح (ردة)": (0, 10),
        "ملح الطعام": (0, 0.3),
        "بريمكس أسماك": (0.15, 0.3),
        "الحجر الجيري": (0, 2),
        "فوسفات ثنائي الكالسيوم": (0, 2),
    },
    "أرانب": {
        "يوريا علفية": (0, 0.5),
        "نخالة قمح (ردة)": (0, 20),
        "ملح الطعام": (0.3, 0.5),
        "بريمكس مجترات": (0.15, 0.3),
        "الحجر الجيري": (0, 2.5),
        "فوسفات ثنائي الكالسيوم": (0, 2),
    },
}


@lru_cache(maxsize=32)
def get_animal_limits(animal: str) -> Dict[str, Tuple[float, float]]:
    """
    إرجاع حدود استخدام المكوّنات لهذا الحيوان (نسب مئوية).
    - إذا لم يُعرَف الحيوان، يُرجَع قاموس فارغ (لا قيود إضافية).
    """
    if animal in INGREDIENT_LIMITS_BY_ANIMAL:
        return INGREDIENT_LIMITS_BY_ANIMAL[animal]

    # ✅ إصلاح #2: تسجيل/تنبيه عند غياب الحيوان
    voice_hook("limits_missing", f"لا توجد حدود خاصة بـ {animal} — تُستخدم القيم العامة")
    audit_log("LIMITS_MISSING", str(animal))
    return {}
    # ═══════════════════════════════════════════════════════════════════════
# الاحتياجات الغذائية — v11.11.1 (مصحّح)
# ═══════════════════════════════════════════════════════════════════════

import textwrap  # (استخدمناها في الجزء الثاني)

# ✅ إصلاح #1: _safe_ar مفقودة تمامًا
def _safe_ar(text) -> str:
    """
    غلاف آمن حول ar() — يعيد "" بدل None ويُخرج str.
    مطلوب لأن دوال الرسوم تستدعي _safe_ar بكثرة.
    """
    try:
        return ar(str(text)) if text else ""
    except Exception:
        return str(text or "")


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
    name_ar: str = ""
    note: str = ""


# ملاحظة #8: weight_kg مُستقبَل لكن غير مستخدم (تبسيط متعمّد — المتطلبات تُبنى على الإنتاج فقط)


def get_cattle_requirements(t, milk_yield=20.0, weight_kg=500.0):
    if t == "حليب_عالي":
        dp = min(9.0 + milk_yield * 0.175, 16.0)
        return AnimalRequirement(
            round(dp, 2), round(dp / .72, 2), round(60 + milk_yield * .35, 1),
            30, 19, 5.5, 8, round(.55 + milk_yield * .003, 3),
            round(.33 + milk_yield * .0015, 3), "أبقار حلابة عالية", f"حليب {milk_yield}",
        )
    if t == "حليب_متوسط":
        dp = min(8.5 + milk_yield * 0.17, 14.0)
        return AnimalRequirement(
            round(dp, 2), round(dp / .72, 2), round(55 + milk_yield * .30, 1),
            33, 21, 4.5, 8, round(.5 + milk_yield * .0025, 3),
            round(.3 + milk_yield * .0012, 3), "أبقار حلابة متوسطة", f"حليب {milk_yield}",
        )
    if t == "حليب_منخفض":
        dp = min(8.0 + milk_yield * 0.16, 12.5)
        return AnimalRequirement(
            round(dp, 2), round(dp / .75, 2), round(50 + milk_yield * .25, 1),
            38, 24, 4, 8.5, round(.45 + milk_yield * .002, 3),
            round(.28 + milk_yield * .001, 3), "أبقار حلابة منخفضة", f"حليب {milk_yield}",
        )
    if t == "تسمين_مكثف":
        return AnimalRequirement(11.5, 14.5, 72, 32, 20, 4.5, 7.5, .65, .38, "تسمين مكثف", "ADG >1.3")
    if t == "تسمين_عادي":
        return AnimalRequirement(9.5, 12, 65, 38, 24, 4, 7.5, .55, .32, "تسمين عادي", "ADG ~0.8")
    if t == "حمل_أخير":
        return AnimalRequirement(11.5, 14.5, 67, 35, 22, 4.2, 8, .7, .42, "حمل آخر", "شهر 7-9")
    return AnimalRequirement(7.5, 10, 53, 45, 28, 3, 8.5, .42, .26, "أبقار صيانة", "بدون إنتاج")


# ✅ إصلاح #4: تصنيف الأنواع حسب الجنس
_SHEEP_FEMALE_TS = {"مرضعات", "حامل_أخير", "حامل_متوسط"}
_SHEEP_MALE_TS   = {"تسمين_مكثف", "تسمين_عادي", "حملان_تيد"}


def get_sheep_requirements(t, is_male=True, weight_kg=50.0, litter_size=1):
    # تصحيح تلقائي عند عدم تطابق الجنس مع نوع الإنتاج
    if t in _SHEEP_FEMALE_TS and is_male:
        voice_hook("sex_fix", f"sheep {t} → female despite is_male=True")
        audit_log("SHEEP_SEX_FIX", f"{t}: True→False")
        is_male = False
    elif t in _SHEEP_MALE_TS and not is_male:
        voice_hook("sex_fix", f"sheep {t} → male despite is_male=False")
        audit_log("SHEEP_SEX_FIX", f"{t}: False→True")
        is_male = True

    if is_male:
        if t == "تسمين_مكثف":
            return AnimalRequirement(11.5, 14.5, 64, 28, 17, 4, 8, .65, .36, "تسمين مكثف", "ADG >250")
        if t == "تسمين_عادي":
            return AnimalRequirement(9.5, 12, 59, 33, 21, 3.6, 8, .55, .32, "تسمين عادي", "ADG ~180")
        return AnimalRequirement(8.5, 11, 55, 38, 24, 3.2, 8.5, .5, .3, "حملان تيد", "بداية")

    if t == "مرضعات":
        dp = 10.5 + (litter_size - 1) * 1.5
        return AnimalRequirement(
            round(dp, 2), round(dp / .72, 2), round(60 + (litter_size - 1) * 5, 1),
            30, 19, 4.5, 8.5, round(.65 + (litter_size - 1) * .1, 3),
            round(.38 + (litter_size - 1) * .05, 3), f"نعاج مرضعات ({litter_size})", "",
        )
    if t == "حامل_أخير":
        return AnimalRequirement(10.5, 13.5, 62, 32, 20, 3.8, 8, .6, .35, "نعاج حامل (4-5)", "")
    if t == "حامل_متوسط":
        return AnimalRequirement(8.5, 11, 55, 38, 24, 3.4, 8, .5, .3, "نعاج حامل (1-3)", "")
    return AnimalRequirement(7.2, 9.5, 48, 45, 28, 3, 8.5, .42, .26, "نعاج صيانة", "")


# ✅ إصلاح #5: تصنيف الأنواع حسب الجنس
_GOAT_FEMALE_TS = {"حلابة_عالي", "حلابة_متوسط", "حامل_أخير"}
_GOAT_MALE_TS   = {"تسمين_جديان", "تيوس"}


def get_goat_requirements(t, is_male=True, milk_yield=2.0):
    if t in _GOAT_FEMALE_TS and is_male:
        voice_hook("sex_fix", f"goat {t} → female despite is_male=True")
        audit_log("GOAT_SEX_FIX", f"{t}: True→False")
        is_male = False
    elif t in _GOAT_MALE_TS and not is_male:
        voice_hook("sex_fix", f"goat {t} → male despite is_male=False")
        audit_log("GOAT_SEX_FIX", f"{t}: False→True")
        is_male = True

    if is_male:
        if t == "تسمين_جديان":
            return AnimalRequirement(11, 14, 62, 30, 19, 3.8, 8, .62, .34, "تسمين جديان", "")
        return AnimalRequirement(9, 11.5, 57, 36, 22, 3.5, 8, .55, .3, "تيوس تسمين", "")

    if t == "حلابة_عالي":
        dp = min(9.5 + milk_yield * 0.35, 13.5)
        return AnimalRequirement(
            round(dp, 2), round(dp / .72, 2), round(58 + milk_yield * .45, 1),
            29, 18, 4.5, 8.5, round(.6 + milk_yield * .008, 3),
            round(.35 + milk_yield * .004, 3), f"عنزات حلابة ({milk_yield})", "",
        )
    if t == "حلابة_متوسط":
        dp = min(8.5 + milk_yield * 0.30, 12.0)
        return AnimalRequirement(
            round(dp, 2), round(dp / .72, 2), round(55 + milk_yield * .40, 1),
            32, 20, 4, 8.5, round(.55 + milk_yield * .006, 3),
            round(.32 + milk_yield * .003, 3), f"عنزات حلابة ({milk_yield})", "",
        )
    if t == "حامل_أخير":
        return AnimalRequirement(10, 13, 60, 33, 21, 3.8, 8, .6, .35, "عنزات حامل", "")
    return AnimalRequirement(6.8, 9, 46, 46, 28, 3, 8.5, .42, .26, "عنزات صيانة", "")


def get_camel_requirements(t, weight_kg=400.0, milk_yield=5.0):
    if t == "نمو":
        return AnimalRequirement(10.5, 13.5, 60, 38, 24, 4, 8, .65, .38, "إبل نمو", f"{weight_kg}")
    if t == "تسمين":
        return AnimalRequirement(9.5, 12, 65, 35, 22, 4.5, 7.5, .6, .35, "إبل تسمين", f"{weight_kg}")
    if t == "حليب":
        dp = min(10.5 + milk_yield * 0.20, 14.0)
        return AnimalRequirement(
            round(dp, 2), round(dp / .72, 2), round(62 + milk_yield * .4, 1),
            32, 20, 5, 8.5, round(.7 + milk_yield * .006, 3),
            round(.4 + milk_yield * .003, 3), f"إبل حلابة ({milk_yield})", "",
        )
    if t == "سباق":
        return AnimalRequirement(14, 17, 72, 28, 17, 6, 9, .85, .5, "إبل سباق", "طاقة عالية")
    return AnimalRequirement(7, 9, 48, 48, 30, 3.5, 9, .42, .26, "إبل صيانة", f"{weight_kg}")


def get_horse_requirements(t, weight_kg=450.0):
    if t == "رياضة_مكثف":
        return AnimalRequirement(10.5, 13.5, 70, 30, 18, 7, 7.5, .7, .4, "خيول رياضة مكثف", "")
    if t == "رياضة_عادي":
        return AnimalRequirement(9, 11.5, 63, 36, 22, 5, 7.5, .55, .32, "خيول رياضة عادي", "")
    if t == "نمو_أمهار":
        return AnimalRequirement(12, 15, 65, 30, 18, 5, 8, .75, .42, "أمهار نمو", "")
    if t == "مرضعات":
        return AnimalRequirement(12.5, 16, 68, 32, 20, 5.5, 8, .8, .45, "فرسات مرضعات", "")
    return AnimalRequirement(7.2, 9.5, 53, 46, 29, 3.5, 8, .45, .28, "خيول صيانة", "")


def get_poultry_requirements(strain, age_weeks=1):
    if strain == "لاحم":
        if age_weeks <= 1:
            return AnimalRequirement(20, 23, 76, 8, 4, 5, 6.5, 1, .5, "بادي", "")
        if age_weeks <= 3:
            return AnimalRequirement(18.5, 21, 74, 9, 5, 5, 6, .9, .45, "نامي", "")
        if age_weeks <= 5:
            return AnimalRequirement(17, 19.5, 75, 10, 5.5, 4.5, 6, .87, .43, "ناهي", "")
        return AnimalRequirement(16.5, 19, 75, 10, 5.5, 4.5, 6, .85, .42, "ناهي+", "")
    if age_weeks <= 6:
        return AnimalRequirement(17, 20, 72, 10, 5.5, 4, 7, 1, .5, "بادي بياض", "")
    if age_weeks <= 18:
        return AnimalRequirement(14.5, 17, 70, 12, 6.5, 4, 9, 1.5, .45, "نامي بياض", "")
    return AnimalRequirement(15.5, 18, 72, 11, 6, 4.2, 11.5, 3.8, .45, "بياض", "")


def get_quail_requirements(strain, age_weeks=1):
    if strain == "بياض":
        return AnimalRequirement(15, 18, 68, 11, 5.5, 4.5, 9, 2.5, .45, "سمان بياض", "")
    if age_weeks <= 2:
        return AnimalRequirement(20.5, 24, 74, 8, 4, 5.5, 6.5, 1, .55, "سمان بادي", "")
    if age_weeks <= 4:
        return AnimalRequirement(18.5, 22, 72, 9, 4.5, 5, 6, .9, .5, "سمان نامي", "")
    return AnimalRequirement(17, 20, 70, 10, 5, 4.5, 6, .85, .45, "سمان ناهي", "")


def get_fish_requirements(species, stage):
    if "بادئ" in stage or "زريعة" in stage:
        return AnimalRequirement(32, 40, 72, 8, 4, 10, 11, 1.5, .9, f"{species} بادئ", "")
    if "نمو" in stage:
        return AnimalRequirement(25, 32, 70, 12, 6, 8, 9, 1, .7, f"{species} نمو", "")
    return AnimalRequirement(22, 28, 68, 13, 7, 8, 9.5, .9, .65, f"{species} تسمين", "")


def get_rabbit_requirements(t, weight_kg=4.0):
    if t == "تسمين":
        return AnimalRequirement(15, 17, 65, 25, 15, 3, 8, .7, .35, "أرانب تسمين", "ADG 40")
    if t == "حليب":
        return AnimalRequirement(18, 20, 68, 25, 15, 4, 8.5, .85, .45, "أرانب حلابة", "أمهات")
    return AnimalRequirement(12, 14, 60, 30, 20, 2.5, 8.5, .6, .3, "أرانب صيانة", "")


def requirement_to_standard(req):
    return {
        "CP": req.CP, "DP": req.DP, "SE": req.SE, "NDF": req.NDF,
        "ADF": req.ADF, "EE": req.EE, "ASH": req.ASH, "Ca": req.Ca, "P": req.P,
    }


# ═══════════════════════════════════════════════════════════════════════
# الحسابات
# ═══════════════════════════════════════════════════════════════════════

def compute_formula_nutrients(formula):
    totals = {k: 0.0 for k in ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P", "Lys", "Met"]}
    if not isinstance(formula, dict):
        return totals
    lookup = _get_ingredient_lookup()
    for ing, pct in formula.items():
        if ing not in lookup:
            continue
        d = lookup[ing]
        try:
            f = float(pct) / 100.0
        except (TypeError, ValueError):
            continue
        for k in totals:
            if k == "DP":
                totals[k] += f * float(d.get("CP", 0.0)) * float(d.get("DC", 0.0))
            else:
                totals[k] += f * float(d.get(k, 0.0))
    return totals


def compute_total_oil_percentage(formula):
    if not isinstance(formula, dict):
        return 0.0
    oils = get_oil_ingredients_set() if "get_oil_ingredients_set" in globals() else set(get_oil_ingredients().keys())
    total_oil = 0.0
    for i, p in formula.items():
        if i in oils:
            try:
                total_oil += float(p)
            except (TypeError, ValueError):
                pass
    return total_oil


def evaluate_difference(pct_diff, standard_value=None):
    try:
        diff_val = float(pct_diff)
    except (TypeError, ValueError):
        diff_val = 0.0
    if standard_value is not None and float(standard_value) == 0.0:
        if abs(diff_val) < 0.001:
            return {"label": "🎯 مطابق", "color": "#0d5302", "bg": "#c8e6c9", "score": 100}
        return {"label": "⚠️ صفر", "color": "#ef6c00", "bg": "#fff3e0", "score": 40}
    a = abs(diff_val)
    if a <= 0.5:
        return {"label": "🎯 مطابق", "color": "#0d5302", "bg": "#c8e6c9", "score": 100}
    if a <= 2:
        return {"label": "🌟 ممتاز", "color": "#1b5e20", "bg": "#dcedc8", "score": 95}
    if a <= 5:
        return {"label": "✅ جيد جداً", "color": "#2e7d32", "bg": "#e8f5e9", "score": 85}
    if a <= 10:
        return {"label": "🟢 جيد", "color": "#558b2f", "bg": "#f1f8e9", "score": 75}
    if a <= 15:
        return {"label": "⭐ مقبول", "color": "#f9a825", "bg": "#fff8e1", "score": 65}
    if a <= 25:
        return {"label": "⚠️ بتحفظ", "color": "#ef6c00", "bg": "#fff3e0", "score": 50}
    if a <= 40:
        return {"label": "🟠 ضعيف", "color": "#e65100", "bg": "#ffe0b2", "score": 35}
    return {"label": "❌ غير مطابق", "color": "#c62828", "bg": "#ffebee", "score": 20}


def evaluate_quality_weighted(formula, targets, animal_type, basis="DP"):
    actual = compute_formula_nutrients(formula)
    targets = targets or {}
    is_rum = animal_type in ("أبقار", "أغنام", "ماعز", "إبل")
    is_poultry = animal_type in ("دواجن", "سمان")
    weights: Dict[str, float] = {}
    weights["DP" if basis == "DP" else "CP"] = 0.30
    if targets.get("SE"):
        weights["SE"] = 0.15
    if targets.get("NDF"):
        weights["NDF"] = 0.15 if is_rum else 0.10
    if targets.get("ADF"):
        weights["ADF"] = 0.10
    if targets.get("Ca"):
        weights["Ca"] = 0.10
    if targets.get("P"):
        weights["P"] = 0.10
    if is_poultry and targets.get("Lys"):
        weights["Lys"] = 0.05
    if is_poultry and targets.get("Met"):
        weights["Met"] = 0.05

    total_w, weighted = 0.0, 0.0
    for nut, w in weights.items():
        t_val = float(targets.get(nut) or 0.0)
        if t_val <= 0:
            continue
        diff_pct = abs(float(actual.get(nut, 0.0)) - t_val) / t_val * 100.0
        ev = evaluate_difference(diff_pct, standard_value=t_val)
        weighted += ev["score"] * w
        total_w += w

    ca = float(actual.get("Ca", 0.0))
    phos = float(actual.get("P", 0.0))
    if ca > 0 and phos > 0 and float(targets.get("Ca", 0.0)) > 0:
        r = ca / phos
        if is_poultry:
            if 1.5 <= r <= 2.2:
                rs = 100
            elif 1.3 <= r < 1.5 or 2.2 < r <= 2.5:
                rs = 80
            elif 1.0 <= r < 1.3 or 2.5 < r <= 3.5:
                rs = 50
            else:
                rs = 10
        else:
            if 1.5 <= r <= 2.0:
                rs = 100
            elif 1.2 <= r < 1.5 or 2.0 < r <= 2.5:
                rs = 85
            elif 0.9 <= r < 1.2 or 2.5 < r <= 3.5:
                rs = 55
            else:
                rs = 15
        weighted += rs * 0.10
        total_w += 0.10
    return (weighted / total_w if total_w > 0 else 0.0), actual


# ✅ إصلاح #6: إضافة الحجر الجيري وفوسفات الكالسيوم لجميع الأنواع (بما فيها الطيور)
def get_default_selections(animal_type, production_type, requirement=None):
    d = {"ملح الطعام", "مضاد سموم فطرية", "الحجر الجيري", "فوسفات ثنائي الكالسيوم"}
    if animal_type in ("أبقار", "أغنام", "ماعز", "إبل"):
        d.add("بيكربونات الصوديوم")
    if animal_type in ("دواجن", "سمان"):
        d.add("بريمكس بياض" if "بياض" in str(production_type) else "بريمكس تسمين دواجن")
    elif animal_type == "أبقار":
        d.add("بريمكس أبقار")
    elif animal_type in ("أغنام", "ماعز", "أرانب"):
        d.add("بريمكس مجترات")
    elif animal_type == "خيول":
        d.add("بريمكس خيول")
    elif animal_type == "إبل":
        d.add("بريمكس إبل")
    elif animal_type == "أسماك":
        d.add("بريمكس أسماك")
    return d


# ✅ إصلاح #7: تحسين التطبيع لتفادي "كسب صويا 48%" → 44%
def _normalize_ingredient_name(name):
    name = re.sub(r"\s+", " ", str(name or "").strip())
    lookup = _get_ingredient_lookup()
    if name in lookup:
        return name

    # 1) مطابقة تامة بعد التطبيع (بدون حساسية لحالة الأحرف)
    nl = name.lower()
    for lib in lookup.keys():
        if lib.lower() == nl:
            return lib

    # 2) إذا احتوى الاسم على نسبة مئوية، ابحث عن المطابقة الدقيقة للنسبة
    pct_match = re.search(r"(\d{1,3})\s*%", name)
    if pct_match:
        pct_num = pct_match.group(1)
        # ابحث في المكتبة عن اسم يحتوي " pct_num%"
        for lib in lookup.keys():
            if f"{pct_num}%" in lib and lib.split("(")[0].split()[0] in name:
                return lib

    # 3) مطابقة جزئية (الأطول يفوز)
    best_match, best_len = None, 0
    for lib in lookup.keys():
        ll = lib.lower()
        if ll in nl or nl in ll:
            if len(lib) > best_len:
                best_match, best_len = lib, len(lib)
    if best_match:
        return best_match

    # 4) كلمات مفتاحية أخيرة
    kw = {
        "ذره": "ذرة صفراء", "ذرة": "ذرة صفراء",
        "صويا": "كسب فول صويا 44%", "فول صويا": "كسب فول صويا 44%",
        "شعير": "شعير مطحون", "قمح": "قمح محلي",
        "نخاله": "نخالة قمح (ردة)", "نخالة": "نخالة قمح (ردة)",
        "ملح": "ملح الطعام", "حجر": "الحجر الجيري",
        "فوسفات": "فوسفات ثنائي الكالسيوم", "يوريا": "يوريا علفية",
    }
    for k, v in kw.items():
        if k in nl:
            return v
    return name


def auto_formulate_smart(
    available_ingredients,
    prices,
    custom_standard,
    standard_key="",
    basis="DP",
    min_quality=70.0,
    animal_type="",
    production_type="",
):
    if not SCIPY_AVAILABLE or linprog is None:
        return {"success": False, "message": "SCIPY غير متوفرة"}

    voice_hook("formulate_start", f"بدء تركيب {animal_type} — {production_type}")

    available_ingredients = [_normalize_ingredient_name(i) for i in (available_ingredients or [])]
    available_ingredients = list(dict.fromkeys(available_ingredients))
    lookup = _get_ingredient_lookup()
    ing_data = {i: lookup[i] for i in available_ingredients if i in lookup}
    valid = list(ing_data.keys())
    if len(valid) < 2:
        return {"success": False, "message": "اختر مكونين على الأقل"}

    custom_standard = custom_standard or {}
    prices = prices or {}
    is_ruminant = animal_type in ("أبقار", "أغنام", "ماعز", "إبل")
    is_poultry = animal_type in ("دواجن", "سمان")
    n = len(valid)
    c = [float(prices.get(i, 300.0)) for i in valid]
    rows: Dict[str, List[float]] = {}
    for nut in ["CP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P", "Lys", "Met"]:
        rows[nut] = [float(ing_data[i].get(nut, 0.0)) for i in valid]
    rows["DP"] = [float(ing_data[i].get("CP", 0.0)) * float(ing_data[i].get("DC", 0.0)) for i in valid]

    target_key = "DP" if basis == "DP" else "CP"
    target_protein = float(custom_standard.get(target_key, 15.0))
    target_ca = float(custom_standard.get("Ca", 0.0))
    target_p = float(custom_standard.get("P", 0.0))
    target_se = float(custom_standard.get("SE", 0.0))
    target_ndf = float(custom_standard.get("NDF", 0.0))
    target_adf = float(custom_standard.get("ADF", 0.0))

    MIN_USE = 0.5
    limits = get_animal_limits(animal_type)
    bounds = []
    for ing in valid:
        lim = limits.get(ing, (0.0, 100.0))
        lb = max(MIN_USE, float(lim[0]))
        ub = min(60.0, float(lim[1]))
        if lb > ub:
            lb = ub
        bounds.append((lb, ub))

    energy_sources_idx = [
        i for i, ing in enumerate(valid)
        if float(ing_data[ing].get("SE", 0.0)) > 40.0
        and float(ing_data[ing].get("CP", 0.0)) < 20.0
    ]
    protein_sources_idx = [
        i for i, ing in enumerate(valid)
        if float(ing_data[ing].get("CP", 0.0)) >= 20.0
    ]

    A_eq_base = [[1.0] * n, rows[target_key]]
    b_eq_base = [100.0, target_protein * 100.0]
    A_ub_base, b_ub_base = [], []

    # ✅ إصلاح #2: القيد الصحيح للطاقة — يجب ضرب الطرف الأيمن في 100
    # الاشتقاق:  x_i نسب مئوية (مجموعها 100)
    #   ME_mix = Σ(frac_i × SE_i × 41) ≥ target_me × 0.9
    #   ⇔ Σ(x_i × SE_i × 41) ≥ target_me × 0.9 × 100
    #   ⇔ -Σ(41 × SE_i × x_i) ≤ -target_me × 90
    target_me = (target_se * 41.0) if target_se > 0 else 2500.0
    if target_me > 0:
        A_ub_base.append([-x * 41.0 for x in rows["SE"]])
        b_ub_base.append(-target_me * 90.0)   # ✅ كان -target_me * 0.90 (خطأ 100×)

    # قيد التوازن: الطاقة ≥ البروتين + 10%
    if energy_sources_idx and protein_sources_idx:
        balance_row = [0.0] * n
        for i in energy_sources_idx:
            balance_row[i] = 1.0
        for i in protein_sources_idx:
            balance_row[i] = -1.0
        A_ub_base.append([-x for x in balance_row])
        b_ub_base.append(-10.0)

    if energy_sources_idx:
        e_row = [1.0 if i in energy_sources_idx else 0.0 for i in range(n)]
        A_ub_base.append([-x for x in e_row])
        b_ub_base.append(-40.0)

    if protein_sources_idx:
        p_row = [1.0 if i in protein_sources_idx else 0.0 for i in range(n)]
        A_ub_base.append(p_row)
        b_ub_base.append(40.0)

    # نسبة Ca:P
    if target_ca > 0 and target_p > 0:
        if is_poultry:
            ca_p_min, ca_p_max = 1.5, 2.2
        elif is_ruminant:
            ca_p_min, ca_p_max = 1.4, 2.5
        else:
            ca_p_min, ca_p_max = 1.5, 2.0
        A_ub_base.append([-rows["Ca"][i] + ca_p_min * rows["P"][i] for i in range(n)])
        b_ub_base.append(0.0)
        A_ub_base.append([rows["Ca"][i] - ca_p_max * rows["P"][i] for i in range(n)])
        b_ub_base.append(0.0)

    if target_ndf > 0 and is_ruminant:
        A_ub_base.append([-x for x in rows["NDF"]])
        b_ub_base.append(-target_ndf * 0.85 * 100.0)
        A_ub_base.append(rows["NDF"])
        b_ub_base.append(target_ndf * 1.20 * 100.0)

    if target_adf > 0:
        A_ub_base.append(rows["ADF"])
        adf_mult = 1.30 if is_ruminant else (1.10 if is_poultry else 1.20)
        b_ub_base.append(target_adf * adf_mult * 100.0)

    oil_std = get_oil_standard(standard_key)
    oil_set = set(get_oil_ingredients().keys())
    oil_ind = [1.0 if ing in oil_set else 0.0 for ing in valid]
    if sum(oil_ind) > 0:
        A_ub_base.append(oil_ind)
        b_ub_base.append(float(oil_std.get("max", 5.0)) * 100.0)

    strategies = [
        ("دقيق 100%", 1.00), ("مرن 97%", 0.97), ("مرن 95%", 0.95),
        ("مرن 92%", 0.92), ("مرن 90%", 0.90), ("مرن 85%", 0.85),
        ("مرن 80%", 0.80), ("طوارئ قصوى", 0.75),
    ]
    best, best_q = None, 0.0
    attempts = []

    for label, mult in strategies:
        try:
            A_eq = list(A_eq_base)
            b_eq = [100.0, target_protein * 100.0 * mult]
            A_ub = list(A_ub_base)
            b_ub = list(b_ub_base)
            res = linprog(
                c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                bounds=bounds, method="highs",
                options={"presolve": True, "time_limit": 15},
            )
            if res.success and res.x is not None:
                formula = {valid[i]: float(res.x[i]) for i in range(n) if float(res.x[i]) > 0.01}
                q, actual = evaluate_quality_weighted(formula, custom_standard, animal_type, basis)
                if q > best_q:
                    best_q = q
                    best = {
                        "success": True, "formula": formula,
                        "cost": float(res.fun) / 100.0,
                        "actual_nutrients": actual, "quality_score": q,
                        "strategy": label, "meets_standard": q >= min_quality,
                        "targets": custom_standard, "basis": basis,
                        "oil_std": oil_std,
                        "total_oil": compute_total_oil_percentage(formula),
                    }
                attempts.append(f"✅ {label}: {q:.1f}%")
                if q >= 92:
                    break
            else:
                attempts.append(f"❌ {label}")
        except Exception as e:
            attempts.append(f"⚠️ {label}: {e}")
            continue

    if best:
        if not best["meets_standard"]:
            best["warning"] = f"⚠️ جودة {best_q:.1f}% < {min_quality}%"
        voice_hook("formulate_done", f"جودة {best_q:.1f}% — تكلفة {best['cost']:.0f}")
        return best

    # حل الطوارئ
    fallback_formula: Dict[str, float] = {}
    remaining = 100.0
    oil_names = [ing for ing in valid if ing in oil_set]
    if oil_names:
        oil_share = min(3.0, 100.0 / (len(valid) + 2))
        for ing in oil_names:
            fallback_formula[ing] = oil_share / len(oil_names)
            remaining -= fallback_formula[ing]

    salt_names = [ing for ing in valid if "ملح" in ing or "حجر" in ing]
    if salt_names:
        salt_share = min(2.0, remaining / (len(valid) + 1))
        for ing in salt_names:
            fallback_formula[ing] = salt_share / len(salt_names)
            remaining -= fallback_formula[ing]

    other = [ing for ing in valid if ing not in fallback_formula]
    if other:
        for ing in other:
            fallback_formula[ing] = remaining / len(other)

    total = sum(fallback_formula.values())
    if total > 0:
        for ing in fallback_formula:
            fallback_formula[ing] *= 100.0 / total

    q, actual = evaluate_quality_weighted(fallback_formula, custom_standard, animal_type, basis)
    voice_hook("formulate_fallback", f"حل طوارئ بجودة {q:.1f}%")
    return {
        "success": True, "formula": fallback_formula,
        "cost": sum(fallback_formula[ing] / 100.0 * float(prices.get(ing, 300.0)) for ing in fallback_formula),
        "actual_nutrients": actual, "quality_score": q,
        "strategy": "🆘 طوارئ", "meets_standard": q >= min_quality,
        "targets": custom_standard, "basis": basis, "oil_std": oil_std,
        "total_oil": compute_total_oil_percentage(fallback_formula),
        "warning": f"⚠️ حل طوارئ — جودة {q:.1f}%",
        "attempts_log": attempts,
    }


def _parse_ingredients_from_text(full_text):
    if not full_text:
        return {}
    fixes = {"٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
             "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4"}
    text = str(full_text)
    for old, new in fixes.items():
        text = text.replace(old, new)
    text = text.replace("٪", "%")
    lookup = _get_ingredient_lookup()
    all_names = sorted(lookup.keys(), key=len, reverse=True)
    ingredients: Dict[str, float] = {}

    for line in text.split("\n"):
        line = line.strip()
        if len(line) < 3:
            continue
        matched_any = False
        for ing_name in all_names:
            if ing_name in line:
                idx = line.find(ing_name) + len(ing_name)
                remainder = line[idx:].strip()
                num_match = re.search(
                    r"[:\-=:\.\s]*(\d{1,3}(?:\.\d{1,2})?)\s*(?:%|كجم|كج|kg|جرام|g)?",
                    remainder,
                )
                if num_match:
                    try:
                        val = float(num_match.group(1))
                        if 0.01 <= val <= 100.0:
                            ingredients[ing_name] = round(val, 2)
                            matched_any = True
                            break
                    except ValueError:
                        continue
        if not matched_any:
            pct_match = re.search(r"(\d{1,3}(?:\.\d{1,2})?)\s*%", line)
            target_match = pct_match or re.search(r"(\d{1,3}(?:\.\d{1,2})?)\s*$", line)
            if target_match:
                try:
                    val = float(target_match.group(1))
                except ValueError:
                    continue
                if 0.01 <= val <= 100.0:
                    name_part = line[: target_match.start()].strip()
                    name_part = re.sub(r"^[\d\.\-\)\(]+\s*", "", name_part)
                    name_part = re.sub(r"[:\-=:\.\s]+$", "", name_part)
                    if len(name_part) > 2:
                        matched = match_ingredient_name(name_part)
                        if matched:
                            ingredients[matched] = round(val, 2)
    return ingredients


def match_ingredient_name(text):
    if not text:
        return None
    tl = str(text).strip().lower()
    lookup = _get_ingredient_lookup()
    for name in lookup.keys():
        if name.lower() == tl:
            return name
    # ✅ إصلاح #7: مطابقة أولية للنسبة قبل المطابقة العامة
    pct_m = re.search(r"(\d{1,3})\s*%", text)
    if pct_m:
        pct_num = pct_m.group(1)
        for name in lookup.keys():
            if f"{pct_num}%" in name:
                # التحقق من تقاطع الكلمات
                words_name = set(name.split())
                words_text = set(text.split())
                if words_name & words_text:
                    return name
    best_match = None
    best_len = 0
    for name in lookup.keys():
        if name.lower() in tl and len(name) > best_len:
            best_match = name
            best_len = len(name)
    if best_match:
        return best_match
    kw = {
        "ذرة": "ذرة صفراء", "ذره": "ذرة صفراء",
        "صويا": "كسب فول صويا 44%", "شعير": "شعير مطحون",
        "قمح": "قمح محلي", "نخالة": "نخالة قمح (ردة)",
        "نخاله": "نخالة قمح (ردة)", "ملح": "ملح الطعام",
        "حجر": "الحجر الجيري", "فوسفات": "فوسفات ثنائي الكالسيوم",
        "يوريا": "يوريا علفية",
    }
    for k, v in kw.items():
        if k in tl:
            return v
    return None


def analyze_existing_formula(formula, animal_type, production_type):
    if not formula or sum(float(v) for v in formula.values()) <= 0:
        return {"success": False, "message": "التركيبة فارغة"}
    total = sum(float(v) for v in formula.values())
    normalized = {k: round(float(v) / total * 100.0, 2) for k, v in formula.items()}
    try:
        if animal_type == "أبقار":
            req = get_cattle_requirements(production_type)
        elif animal_type == "أغنام":
            # ✅ إصلاح #4: مرّر is_male=False للأنواع الأنثوية
            is_male = production_type not in _SHEEP_FEMALE_TS
            req = get_sheep_requirements(production_type, is_male=is_male)
        elif animal_type == "ماعز":
            # ✅ إصلاح #5: مرّر is_male حسب النوع
            is_male = production_type in _GOAT_MALE_TS
            req = get_goat_requirements(production_type, is_male=is_male)
        elif animal_type == "إبل":
            req = get_camel_requirements(production_type)
        elif animal_type == "خيول":
            req = get_horse_requirements(production_type)
        elif animal_type == "دواجن":
            req = get_poultry_requirements("بياض" if "بياض" in str(production_type) else "لاحم")
        elif animal_type == "سمان":
            req = get_quail_requirements("بياض" if "بياض" in str(production_type) else "لاحم")
        elif animal_type == "أسماك":
            req = get_fish_requirements("البلطي النيلي", production_type)
        elif animal_type == "أرانب":
            req = get_rabbit_requirements(production_type)
        else:
            return {"success": False, "message": "حيوان غير مدعوم"}
    except Exception as e:
        return {"success": False, "message": f"خطأ: {e}"}

    standard = requirement_to_standard(req)
    actual = compute_formula_nutrients(normalized)
    labels = {
        "CP": "بروتين خام", "DP": "بروتين مهضوم", "SE": "طاقة SE",
        "NDF": "NDF", "ADF": "ADF", "EE": "دهن", "ASH": "رماد",
        "Ca": "Ca", "P": "P", "Lys": "Lys", "Met": "Met",
    }
    comparison = []
    for k, sv in standard.items():
        if sv == 0:
            continue
        cv = actual.get(k, 0.0)
        diff = cv - sv
        pct = (diff / sv * 100.0) if sv else 0.0
        ev = evaluate_difference(pct, standard_value=sv)
        comparison.append({
            "key": k, "العنصر": labels.get(k, k),
            "المعيار": sv, "المحسوب": cv, "الفرق": diff,
            "الفرق %": pct, "التقييم": ev["label"], "score": ev["score"],
        })

    quality, _ = evaluate_quality_weighted(normalized, standard, animal_type)
    ca, phos = actual.get("Ca", 0.0), actual.get("P", 0.0)
    ca_p = ca / phos if phos > 0 else 0.0
    lookup = _get_ingredient_lookup()
    energy_ings = [
        ing for ing in normalized
        if float(lookup.get(ing, {}).get("SE", 0.0)) > 40.0
        and float(lookup.get(ing, {}).get("CP", 0.0)) < 20.0
    ]
    protein_ings = [ing for ing in normalized if float(lookup.get(ing, {}).get("CP", 0.0)) >= 20.0]
    energy_share = sum(normalized[ing] for ing in energy_ings)
    protein_share = sum(normalized[ing] for ing in protein_ings)
    cost = sum(
        normalized.get(ing, 0.0) / 100.0 * float(lookup.get(ing, {}).get("price", 300.0))
        for ing in normalized
    )
    refs = get_references(animal_type, production_type) if "get_references" in globals() else {}

    return {
        "success": True, "formula": normalized, "original": dict(formula),
        "standard": standard, "actual": actual, "comparison": comparison,
        "quality_score": quality, "ca_p_ratio": ca_p,
        "energy_share_pct": round(energy_share, 1),
        "protein_share_pct": round(protein_share, 1),
        "cost_per_ton": round(cost, 2),
        "requirement_name": req.name_ar, "requirement_note": req.note,
        "animal_type": animal_type, "production_type": production_type,
        "references": refs, "total_oil": compute_total_oil_percentage(normalized),
    }


MILK_REPLACER_STANDARDS = {
    "عجول (Calves)": {"CP": 24, "Fat": 20, "Lactose": 45, "Ca": 0.85, "P": 0.7, "Lys": 2.2, "Met": 0.65, "source": "NRC Dairy Cattle", "Ca_P_optimal": (1.2, 1.5)},
    "حملان (Lambs)": {"CP": 24, "Fat": 24, "Lactose": 40, "Ca": 0.9, "P": 0.7, "Lys": 2.4, "Met": 0.7, "source": "NRC Small Ruminants", "Ca_P_optimal": (1.2, 1.6)},
    "جديان (Goat Kids)": {"CP": 24, "Fat": 24, "Lactose": 42, "Ca": 0.9, "P": 0.7, "Lys": 2.3, "Met": 0.7, "source": "NRC Small Ruminants", "Ca_P_optimal": (1.2, 1.6)},
    "إبل (Camels)": {"CP": 26, "Fat": 28, "Lactose": 38, "Ca": 0.95, "P": 0.75, "Lys": 2.5, "Met": 0.8, "source": "FAO Camel", "Ca_P_optimal": (1.2, 1.5)},
    "أمهار (Foals)": {"CP": 22, "Fat": 18, "Lactose": 48, "Ca": 1.0, "P": 0.8, "Lys": 2.1, "Met": 0.6, "source": "NRC Horses", "Ca_P_optimal": (1.2, 1.4)},
}

MILK_REPLACER_INGREDIENTS = {
    "حليب مجفف منزوع الدسم": {"CP": 34, "Fat": 1, "Lactose": 52, "Ca": 1.3, "P": 1, "Lys": 2.7, "Met": 0.9, "price": 3200, "max": 60, "type": "بروتين"},
    "حليب مجفف كامل الدسم": {"CP": 26, "Fat": 28, "Lactose": 38, "Ca": 0.95, "P": 0.75, "Lys": 2.1, "Met": 0.65, "price": 3800, "max": 70, "type": "بروتين+دهن"},
    "شرش حليب مجفف": {"CP": 12, "Fat": 1.5, "Lactose": 75, "Ca": 0.9, "P": 0.75, "Lys": 0.9, "Met": 0.2, "price": 1800, "max": 35, "type": "كربوهيدرات"},
    "بروتين شرش WPC 80%": {"CP": 80, "Fat": 5, "Lactose": 8, "Ca": 0.5, "P": 0.3, "Lys": 7.5, "Met": 1.6, "price": 8500, "max": 25, "type": "بروتين"},
    "مركز بروتين صويا": {"CP": 66, "Fat": 1, "Lactose": 0, "Ca": 0.2, "P": 0.8, "Lys": 4.2, "Met": 0.9, "price": 2800, "max": 15, "type": "نباتي"},
    "زيت جوز الهند": {"CP": 0, "Fat": 100, "Lactose": 0, "Ca": 0, "P": 0, "Lys": 0, "Met": 0, "price": 2200, "max": 15, "type": "دهن"},
    "زيت النخيل": {"CP": 0, "Fat": 100, "Lactose": 0, "Ca": 0, "P": 0, "Lys": 0, "Met": 0, "price": 1200, "max": 15, "type": "دهن"},
    "لاكتوز نقي": {"CP": 0, "Fat": 0, "Lactose": 100, "Ca": 0, "P": 0, "Lys": 0, "Met": 0, "price": 1400, "max": 25, "type": "كربوهيدرات"},
    "ليسين L-Lysine": {"CP": 94, "Fat": 0, "Lactose": 0, "Ca": 0, "P": 0, "Lys": 94, "Met": 0, "price": 4200, "max": 1, "type": "أميني"},
    "ميثيونين": {"CP": 58, "Fat": 0, "Lactose": 0, "Ca": 0, "P": 0, "Lys": 0, "Met": 58, "price": 5800, "max": 0.8, "type": "أميني"},
    "بريمكس فيتامينات": {"CP": 0, "Fat": 0, "Lactose": 0, "Ca": 5, "P": 3, "Lys": 0, "Met": 0, "price": 6500, "max": 1, "type": "بريمكس"},
    "كالسيوم كربونات": {"CP": 0, "Fat": 0, "Lactose": 0, "Ca": 38, "P": 0, "Lys": 0, "Met": 0, "price": 200, "max": 2.5, "type": "معدن"},
    "فوسفات ثنائي الكالسيوم": {"CP": 0, "Fat": 0, "Lactose": 0, "Ca": 23, "P": 18, "Lys": 0, "Met": 0, "price": 1100, "max": 2.5, "type": "معدن"},
    "ملح طعام": {"CP": 0, "Fat": 0, "Lactose": 0, "Ca": 0, "P": 0, "Lys": 0, "Met": 0, "price": 150, "max": 0.5, "type": "معدن"},
}


def formulate_milk_replacer(animal, volume=100.0, selected=None):
    if not SCIPY_AVAILABLE or linprog is None:
        return {"success": False, "message": "SCIPY غير متوفرة"}
    std = MILK_REPLACER_STANDARDS.get(animal)
    if not std:
        return {"success": False, "message": "حيوان غير مدعوم"}

    voice_hook("milk_start", f"بدء تركيب بديل الحليب — {animal}")

    valid = [i for i in (selected or list(MILK_REPLACER_INGREDIENTS.keys())) if i in MILK_REPLACER_INGREDIENTS]
    n = len(valid)
    if n < 3:
        return {"success": False, "message": "اختر 3 مكونات على الأقل"}
    min_util_by_count = {3: 0.40, 4: 0.50, 5: 0.60, 6: 0.65, 7: 0.70, 8: 0.75}
    min_util = min_util_by_count.get(n, 0.75)

    c = [MILK_REPLACER_INGREDIENTS[i]["price"] for i in valid]
    cp = [MILK_REPLACER_INGREDIENTS[i]["CP"] for i in valid]
    fat = [MILK_REPLACER_INGREDIENTS[i]["Fat"] for i in valid]
    lac = [MILK_REPLACER_INGREDIENTS[i]["Lactose"] for i in valid]
    ca = [MILK_REPLACER_INGREDIENTS[i]["Ca"] for i in valid]
    p = [MILK_REPLACER_INGREDIENTS[i]["P"] for i in valid]
    lys = [MILK_REPLACER_INGREDIENTS[i]["Lys"] for i in valid]
    met = [MILK_REPLACER_INGREDIENTS[i]["Met"] for i in valid]
    base_bounds = [(0.0, MILK_REPLACER_INGREDIENTS[i].get("max", 100.0)) for i in valid]

    s1_ub = [
        (lac, std["Lactose"] * 1.15 * 100.0),
        ([-x for x in lac], -std["Lactose"] * 0.85 * 100.0),
        ([-x for x in lys], -std["Lys"] * 0.70 * 100.0),
        ([-x for x in met], -std["Met"] * 0.70 * 100.0),
        ([-x for x in ca], -std["Ca"] * 0.85 * 100.0),
        ([-x for x in p], -std["P"] * 0.85 * 100.0),
    ]
    s2_ub = s1_ub[:2] + s1_ub[4:]
    s3_ub = [
        (cp, std["CP"] * 1.05 * 100.0),
        ([-x for x in cp], -std["CP"] * 0.95 * 100.0),
        (fat, std["Fat"] * 1.05 * 100.0),
        ([-x for x in fat], -std["Fat"] * 0.95 * 100.0),
    ]
    s4_ub = [
        (cp, std["CP"] * 1.15 * 100.0),
        ([-x for x in cp], -std["CP"] * 0.85 * 100.0),
        (fat, std["Fat"] * 1.30 * 100.0),
        ([-x for x in fat], -std["Fat"] * 0.50 * 100.0),
    ]
    strategies = [
        ("S1", [[1.0] * n, cp, fat], [100.0, std["CP"] * 100.0, std["Fat"] * 100.0],
         [u for u, _ in s1_ub], [b for _, b in s1_ub]),
        ("S2", [[1.0] * n, cp, fat], [100.0, std["CP"] * 100.0, std["Fat"] * 100.0],
         [u for u, _ in s2_ub], [b for _, b in s2_ub]),
        ("S3", [[1.0] * n], [100.0],
         [u for u, _ in s3_ub], [b for _, b in s3_ub]),
        ("S4", [[1.0] * n], [100.0],
         [u for u, _ in s4_ub], [b for _, b in s4_ub]),
    ]

    best = None
    best_effective = 0.0
    for label, A_eq, b_eq, A_ub, b_ub in strategies:
        try:
            res = linprog(
                c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                bounds=base_bounds, method="highs",
                options={"presolve": True, "time_limit": 10},
            )
            if not res.success or res.x is None:
                continue
            formula = {valid[i]: float(res.x[i]) for i in range(n) if float(res.x[i]) > 0.001}
            used = sum(1 for v in formula.values() if v > 0.5)
            used_pct = used / n * 100.0
            actual = {k: 0.0 for k in ["CP", "Fat", "Lactose", "Ca", "P", "Lys", "Met"]}
            for ing, pct in formula.items():
                d = MILK_REPLACER_INGREDIENTS[ing]
                for k in actual:
                    actual[k] += pct / 100.0 * float(d.get(k, 0.0))
            scores = []
            for k in ["CP", "Fat", "Lactose", "Ca", "P", "Lys", "Met"]:
                t = std.get(k, 0.0)
                if t <= 0:
                    continue
                diff = abs(actual[k] - t) / t * 100.0
                if diff <= 2:
                    scores.append(100.0)
                elif diff <= 5:
                    scores.append(92.0)
                elif diff <= 10:
                    scores.append(78.0)
                elif diff <= 15:
                    scores.append(62.0)
                elif diff <= 25:
                    scores.append(45.0)
                else:
                    scores.append(max(0.0, 100.0 - diff))
            ca_p = actual["Ca"] / actual["P"] if actual["P"] > 0 else 0.0
            cp_min, cp_max = std.get("Ca_P_optimal", (1.2, 1.5))
            if cp_min <= ca_p <= cp_max:
                scores.append(100.0)
            elif cp_min * 0.8 <= ca_p <= cp_max * 1.3:
                scores.append(75.0)
            else:
                scores.append(30.0)
            quality = sum(scores) / len(scores) if scores else 0.0
            util_factor = 1.0 if used_pct >= min_util * 100.0 else used_pct / (min_util * 100.0)
            effective = quality * (0.7 + 0.3 * util_factor)
            if effective > best_effective:
                best_effective = effective
                # ✅ إصلاح #3: res.fun = Σ(price_i × x_i%) = 100 × price_per_ton
                #   price_per_100kg = price_per_ton / 10 = res.fun / 1000
                #   price_per_kg    = price_per_ton / 1000 = res.fun / 100000
                best = {
                    "formula": formula,
                    "cost_per_100kg": float(res.fun) / 1000.0,   # ✅ كان /100
                    "cost_per_kg":    float(res.fun) / 100000.0, # ✅ كان /10000
                    "used_count": used, "used_pct": used_pct,
                    "actual": actual, "quality_score": quality,
                    "ca_p_ratio": ca_p, "strategy": label,
                }
            if quality >= 90 and used_pct >= min_util * 100.0:
                break
        except Exception:
            continue

    if not best:
        voice_hook("milk_fail", f"لا يوجد حل لبديل حليب {animal}")
        return {"success": False, "message": "لا يوجد حل"}
    warning = f"⚠️ تم استخدام {best['used_count']}/{n}" if best["used_pct"] < min_util * 100.0 else None
    voice_hook("milk_done", f"جودة {best['quality_score']:.1f}% — {best['cost_per_kg']:.2f} وحدة/كجم")
    return {
        "success": True,
        "formula": best["formula"],
        "cost_per_100kg": best["cost_per_100kg"],
        "cost_per_kg": best["cost_per_kg"],
        "standard": std, "actual": best["actual"],
        "animal": animal, "volume": volume,
        "used_count": best["used_count"], "used_pct": best["used_pct"],
        "quality_score": best["quality_score"], "ca_p_ratio": best["ca_p_ratio"],
        "strategy": best["strategy"], "warning": warning,
        "targets": {k: std.get(k, 0) for k in ["CP", "Fat", "Lactose", "Ca", "P", "Lys", "Met"]},
    }


# ═══ OCR (بدون تغييرات جوهرية) ═══
def _preprocess_image_variants(img):
    variants = []
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    variants.append(enhanced)
    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    variants.append(otsu)
    variants.append(cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 15, 5))
    variants.append(cv2.fastNlMeansDenoising(enhanced, None, 10, 7, 21))
    variants.append(cv2.bitwise_not(gray))
    return variants


def _extract_with_confidence(image):
    try:
        data = pytesseract.image_to_data(
            image, lang="ara+eng", output_type=pytesseract.Output.DICT,
            config=r"--oem 3 --psm 6",
        )
        good_lines = []
        current_line = []
        current_y = None
        for i, word in enumerate(data["text"]):
            if int(data["conf"][i]) < 30:
                continue
            word = word.strip()
            if not word:
                continue
            y = data["top"][i]
            if current_y is None:
                current_y = y
            if abs(y - current_y) > 15:
                if current_line:
                    good_lines.append(" ".join(current_line))
                current_line = [word]
                current_y = y
            else:
                current_line.append(word)
        if current_line:
            good_lines.append(" ".join(current_line))
        return "\n".join(good_lines), len(good_lines)
    except Exception:
        return "", 0


def extract_ingredients_from_image(image_bytes):
    if not OCR_AVAILABLE:
        return {"success": False, "message": "pytesseract غير مثبتة"}
    voice_hook("ocr_start", "بدء تحليل الصورة")
    try:
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            return {"success": False, "message": "تعذر قراءة الصورة"}
        h, w = img.shape[:2]
        if max(h, w) < 1500:
            scale = 1800.0 / max(h, w)
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        variants = _preprocess_image_variants(img)
        best_text, best_score, all_texts = "", 0, []
        for variant in variants:
            try:
                txt, score = _extract_with_confidence(variant)
                if score > best_score:
                    best_score, best_text = score, txt
                if txt and len(txt.strip()) > 5:
                    all_texts.append(txt)
            except Exception:
                continue
        if not all_texts:
            voice_hook("ocr_fail", "لم يتم استخراج نص")
            return {"success": False, "message": "لم يتم استخراج نص"}
        full_text = "\n".join(dict.fromkeys(all_texts))
        ingredients = _parse_ingredients_from_text(full_text)
        voice_hook("ocr_done", f"تم استخراج {len(ingredients)} مادة")
        return {
            "success": True, "ingredients": ingredients,
            "raw_text": full_text, "best_text": best_text,
            "count": len(ingredients), "total": sum(ingredients.values()),
            "quality": "جيد" if best_score > 3 else "ضعيف",
        }
    except Exception as e:
        return {"success": False, "message": f"خطأ: {e}"}


def render_ocr_correction_ui(ingredients):
    st.markdown("### ✏️ تصحيح يدوي")
    corrected = {}
    all_names = sorted(_get_ingredient_lookup().keys())
    if ingredients:
        for i, (name, pct) in enumerate(list(ingredients.items())):
            ca, cb, cc = st.columns([0.5, 0.3, 0.2])
            with ca:
                idx = all_names.index(name) if name in all_names else 0
                new_name = st.selectbox(f"المادة {i + 1}", options=all_names, index=idx, key=f"ocr_fix_name_{i}")
            with cb:
                new_pct = st.number_input("النسبة %", 0.0, 100.0, float(pct), 0.5, key=f"ocr_fix_pct_{i}")
            with cc:
                keep = st.checkbox("احتفظ", value=True, key=f"ocr_keep_{i}")
            if keep and new_pct > 0:
                corrected[new_name] = new_pct
    return corrected


# ═══ الرسوم البيانية (الآن _safe_ar مُعرَّفة، صحيحة) ═══
def _get_mpl_fp():
    fm_obj = globals().get("font_mgr")
    return getattr(fm_obj, "mpl_font_prop", None) if fm_obj is not None else None


def create_colorful_bar_chart(standard, actual, keys=None):
    if not MATPLOTLIB_AVAILABLE:
        return None
    standard = standard or {}
    actual = actual or {}
    fp = _get_mpl_fp()
    try:
        if keys is None:
            keys = ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH"]
        nuts = [n for n in keys if n in standard and float(standard[n] or 0) > 0]
        if not nuts:
            return None
        fig, ax = plt.subplots(figsize=(9, 4.5))
        x = np.arange(len(nuts))
        width = 0.35
        b1 = ax.bar(x - width / 2, [float(standard[n]) for n in nuts], width,
                    label=_safe_ar("المعيار"), color="#1976d2", edgecolor="#0d47a1", linewidth=1.5)
        b2 = ax.bar(x + width / 2, [float(actual.get(n, 0.0) or 0.0) for n in nuts], width,
                    label=_safe_ar("المحسوب"), color="#43a047", edgecolor="#1b5e20", linewidth=1.5)
        for bar in b1:
            hh = bar.get_height()
            if hh > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, hh, f"{hh:.1f}",
                        ha="center", va="bottom", fontsize=9, fontweight="bold")
        for bar in b2:
            hh = bar.get_height()
            if hh > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, hh, f"{hh:.1f}",
                        ha="center", va="bottom", fontsize=9, fontweight="bold")
        ax.set_title(_safe_ar("مقارنة العناصر"), fontsize=13, fontweight="bold",
                     color="#1b5e20", fontproperties=fp)
        ax.set_xticks(x)
        ax.set_xticklabels(nuts)
        if fp is not None:
            ax.legend(loc="upper right", prop=fp)
        else:
            ax.legend(loc="upper right")
        ax.grid(axis="y", alpha=0.3)
        ax.set_facecolor("#fafafa")
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        return None


def create_colorful_pie_chart(formula):
    if not MATPLOTLIB_AVAILABLE or not isinstance(formula, dict) or len(formula) < 2:
        return None
    fp = _get_mpl_fp()
    try:
        colors = ["#e53935", "#8e24aa", "#3949ab", "#1e88e5", "#00897b",
                  "#43a047", "#7cb342", "#fdd835", "#fb8c00", "#6d4c41"]
        names = [_safe_ar(n) for n in formula.keys()]
        vals = [float(v or 0.0) for v in formula.values()]
        if sum(vals) <= 0:
            return None
        fig, ax = plt.subplots(figsize=(8, 5))
        _, _, autotexts = ax.pie(
            vals, autopct="%1.1f%%", colors=colors[: len(names)],
            startangle=90, pctdistance=0.75,
            wedgeprops=dict(edgecolor="white", linewidth=2),
        )
        for t in autotexts:
            t.set_color("white"); t.set_fontweight("bold"); t.set_fontsize(9)
        if fp is not None:
            ax.legend(names, loc="center left", bbox_to_anchor=(1, 0, 0.5, 1),
                      fontsize=9, prop=fp)
        else:
            ax.legend(names, loc="center left", bbox_to_anchor=(1, 0, 0.5, 1), fontsize=9)
        ax.set_title(_safe_ar("توزيع المكونات"), fontsize=13, fontweight="bold",
                     color="#1b5e20", fontproperties=fp)
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        return None


def create_radar_chart(standard, actual, keys=None):
    if not MATPLOTLIB_AVAILABLE:
        return None
    standard = standard or {}
    actual = actual or {}
    fp = _get_mpl_fp()
    try:
        if keys is None:
            keys = ["CP", "DP", "SE", "NDF", "ADF", "EE", "Ca", "P"]
        nuts = [n for n in keys if n in standard and float(standard[n] or 0) > 0]
        if len(nuts) < 3:
            return None
        std_norm = [100.0] * len(nuts)
        act_norm = [(float(actual.get(n, 0.0) or 0.0) / float(standard[n])) * 100.0 for n in nuts]
        angles = np.linspace(0, 2 * np.pi, len(nuts), endpoint=False).tolist()
        std_norm += std_norm[:1]; act_norm += act_norm[:1]; angles += angles[:1]
        fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
        ax.plot(angles, std_norm, "o-", linewidth=2.5, color="#1976d2", label=_safe_ar("المعيار"))
        ax.fill(angles, std_norm, alpha=0.15, color="#1976d2")
        ax.plot(angles, act_norm, "o-", linewidth=2.5, color="#43a047", label=_safe_ar("المحسوب"))
        ax.fill(angles, act_norm, alpha=0.25, color="#43a047")
        ax.set_xticks(angles[:-1]); ax.set_xticklabels(nuts)
        ax.set_title(_safe_ar("المقارنة %"), fontweight="bold",
                     color="#1b5e20", pad=20, fontproperties=fp)
        if fp is not None:
            ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1), prop=fp)
        else:
            ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        return None


def create_gauge_chart(score):
    if not MATPLOTLIB_AVAILABLE:
        return None
    try:
        sc = max(0.0, min(100.0, float(score or 0.0)))
        fig, ax = plt.subplots(figsize=(4, 4), subplot_kw=dict(aspect="equal"))
        colors = ["#c62828", "#ef6c00", "#f9a825", "#7cb342", "#43a047", "#1b5e20"]
        for i, c in enumerate(colors):
            t1 = 180 - (i * 30); t2 = 180 - ((i + 1) * 30)
            ax.add_patch(Wedge((0, 0), 1, t2, t1, width=0.3,
                               facecolor=c, edgecolor="white", linewidth=2))
        angle = 180 - (sc / 100.0) * 180.0
        rad = np.radians(angle)
        ax.plot([0, 0.85 * np.cos(rad)], [0, 0.85 * np.sin(rad)],
                color="#1a1a1a", linewidth=3, zorder=10)
        ax.add_patch(Circle((0, 0), 0.08, color="#1a1a1a", zorder=11))
        ax.text(0, -0.25, f"{sc:.0f}%", ha="center", fontsize=20,
                fontweight="bold", color="#1b5e20")
        ax.set_xlim(-1.2, 1.2); ax.set_ylim(-0.7, 1.2); ax.axis("off")
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        return None


def create_ca_p_ratio_chart(ca, p, target_ca=0, target_p=0):
    if not MATPLOTLIB_AVAILABLE:
        return None
    p_val = float(p or 0.0); ca_val = float(ca or 0.0)
    if p_val <= 0:
        return None
    fp = _get_mpl_fp()
    try:
        ratio = ca_val / p_val
        fig, ax = plt.subplots(figsize=(8, 3))
        zones = [(0, 0.8, "#b71c1c"), (0.8, 1.2, "#ef6c00"),
                 (1.2, 1.5, "#f9a825"), (1.5, 2.0, "#2e7d32"),
                 (2.0, 3.0, "#f9a825"), (3.0, 5.0, "#ef6c00"),
                 (5.0, 8.0, "#b71c1c")]
        for x0, x1, c in zones:
            ax.axvspan(x0, x1, alpha=0.35, color=c)
        ratio_clipped = min(max(ratio, 0.0), 7.9)
        ax.axvline(ratio_clipped, color="#0d47a1", linewidth=4, zorder=10)
        ax.text(ratio_clipped, 0.85, f"{ratio:.2f}", ha="center", fontsize=18,
                fontweight="bold", color="#0d47a1",
                bbox=dict(boxstyle="round,pad=0.5", facecolor="white",
                          edgecolor="#0d47a1", linewidth=2))
        ax.set_xlim(0, 8); ax.set_ylim(0, 1.2); ax.set_yticks([])
        ax.set_title(
            _safe_ar(f"نسبة الكالسيوم للفوسفور Ca:P — Ca={ca_val:.2f}% | P={p_val:.2f}%"),
            fontweight="bold", color="#1b5e20", fontproperties=fp,
        )
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        return None


def create_quality_breakdown_chart(rows):
    if not MATPLOTLIB_AVAILABLE or not rows:
        return None
    fp = _get_mpl_fp()
    try:
        labels = [_safe_ar(r.get("العنصر", "")) for r in rows[:9]]
        scores = [float(r.get("score", 50) or 50) for r in rows[:9]]
        colors = []
        for s in scores:
            if s >= 95: colors.append("#1b5e20")
            elif s >= 85: colors.append("#43a047")
            elif s >= 70: colors.append("#7cb342")
            elif s >= 55: colors.append("#f9a825")
            else: colors.append("#c62828")
        fig, ax = plt.subplots(figsize=(9, 4))
        bars = ax.bar(labels, scores, color=colors, edgecolor="#333")
        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh, f"{hh:.0f}",
                    ha="center", va="bottom", fontweight="bold")
        ax.axhline(y=70, color="#c62828", linestyle="--", linewidth=2,
                   label=_safe_ar("حد القبول 70%"))
        ax.set_ylim(0, 105)
        ax.set_title(_safe_ar("تقييم العناصر"), fontweight="bold",
                     color="#1b5e20", fontproperties=fp)
        if fp is not None:
            ax.legend(loc="lower right", prop=fp)
        else:
            ax.legend(loc="lower right")
        ax.grid(axis="y", alpha=0.3)
        plt.xticks(rotation=30, ha="right")
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        return None
        # ═══════════════════════════════════════════════════════════════════════
# دوال مساعدة آمنة للتنسيق والأمان وتقارير PDF — v11.11.1 (مصحّح)
# ═══════════════════════════════════════════════════════════════════════
#
# ⚠️ ملاحظة مهمة: _safe_ar مُعرَّفة هنا. لديك تعريف مكرر في الجزء
#    الرابع (الأقصر). احذف التعريف من الجزء الرابع واترك هذا فقط —
#    هذه النسخة تحتوي على سلسلة fallback أذكى (ar → reshaper+display
#    → str كما هو).
# ═══════════════════════════════════════════════════════════════════════


def _safe_ar(text) -> str:
    """
    غلاف آمن حول ar() — لا يرمي استثناءات أبدًا.
    سلسلة fallback:
      1) ar() من الجزء الأول (إن وُجدت)
      2) arabic_reshaper + get_display مباشرة
      3) النص كما هو
    """
    if text is None:
        return ""
    s = str(text)
    if not s:
        return ""
    # 1) ar() إن وُجدت
    _ar_fn = globals().get("ar")
    if callable(_ar_fn):
        try:
            return _ar_fn(s)
        except Exception:
            pass
    # 2) reshaper + bidi مباشرة
    if ARABIC_AVAILABLE:
        try:
            return get_display(arabic_reshaper.reshape(s), base_dir="R")
        except Exception:
            pass
    # 3) كما هو
    return s


def _safe_sanitize(text, max_len: int = 200) -> str:
    """تنظيف نص — يستخدم _sanitize_message إن وُجدت، وإلا fallback بسيط."""
    if text is None:
        return ""
    _san_fn = globals().get("_sanitize_message")
    if callable(_san_fn):
        try:
            return _san_fn(text, max_len)
        except Exception:
            pass
    cleaned = " ".join(str(text).split())
    return cleaned[:max_len]


def _get_font_name() -> str:
    """اسم الخط العربي المسجَّل في ReportLab (أو Helvetica كافتراضي)."""
    fm = globals().get("font_mgr")
    if fm is not None:
        name = getattr(fm, "font_name", None)
        if name:
            return name
    return "Helvetica"


def _get_global(name: str, default):
    """قراءة متغيّر عام بأمان — إن كان None يُرجع default."""
    val = globals().get(name, default)
    return default if val is None else val


def _append_pdf_stamp_and_photo_block(
    story,
    font_name: str,
    supervisor: str,
    supervisor_title: str = "",
    stamp_title: str = "ختم معتمد",
    include_photo: bool = True,
):
    """
    إضافة كتلة التوقيع + الصورة الشخصية + الختم الرسمي في نهاية PDF.

    المعاملات:
      story            : list من Flowables (SimpleDocTemplate.build)
      font_name        : اسم الخط العربي المسجَّل (استخدم _get_font_name())
      supervisor       : اسم المشرف (يُطبع تحت الصورة)
      supervisor_title : مسمّى المشرف (اختياري)
      stamp_title      : عنوان الختم (يظهر داخل الختم) — تجاوز الافتراضي
      include_photo    : هل تُضمَّن الصورة الشخصية؟ (افتراضي True)
    """
    if not REPORTLAB_AVAILABLE:
        return

    _voice = globals().get("voice_hook")
    _audit = globals().get("audit_log")

    def _vh(step, text=""):
        if callable(_voice):
            try:
                _voice(step, text)
            except Exception:
                pass

    def _al(event, details=""):
        if callable(_audit):
            try:
                _audit(event, details)
            except Exception:
                pass

    try:
        _vh("pdf_stamp_start", "إضافة كتلة التوقيع والختم الرسمي")
        story.append(Spacer(1, 14))

        # ─── 1) توليد الختم PNG ────────────────────────────────────────
        stamp_fn = _get_global("generate_official_pdf_stamp_png", None)
        stamp_buf = None
        if callable(stamp_fn):
            try:
                # محاولة تمرير عنوان مخصص أولاً (توقيع الدالة في الجزء الثاني يدعمها)
                stamp_buf = stamp_fn(title=stamp_title, subtitle=supervisor or "")
            except TypeError:
                # توقيع قديم — بدون kwargs
                try:
                    stamp_buf = stamp_fn()
                except Exception as e:
                    _al("PDF_STAMP_GEN_FAIL", str(e))
                    stamp_buf = None
            except Exception as e:
                _al("PDF_STAMP_GEN_FAIL", str(e))
                stamp_buf = None

        # ─── 2) البحث عن الصورة الشخصية ───────────────────────────────
        photo_path = None
        if include_photo:
            owner_photo = _get_global("OWNER_PHOTO_FILE", "24027.jpg")
            photo_options = list(_get_global("PHOTO_OPTIONS", []))
            candidates = [owner_photo] + photo_options
            for cand in candidates:
                if cand and os.path.exists(cand) and os.path.getsize(cand) > 0:
                    photo_path = cand
                    break

        # ─── 3) بناء الخلايا الثلاث ────────────────────────────────────
        row_cells = []

        # الخلية 0: الصورة الشخصية (أو فارغ)
        if photo_path:
            try:
                row_cells.append(RLImage(photo_path, width=72, height=72))
            except Exception as e:
                _al("PDF_PHOTO_LOAD_FAIL", f"{photo_path}: {e}")
                row_cells.append(
                    Paragraph("", ParagraphStyle("empty_s", fontName=font_name, fontSize=8))
                )
        else:
            row_cells.append(
                Paragraph("", ParagraphStyle("empty_s", fontName=font_name, fontSize=8))
            )

        # الخلية 1: الاسم + المسمّى + التاريخ
        info_lines = [_safe_ar(supervisor or "عبدالقادر إسماعيل تاور")]
        if supervisor_title:
            info_lines.append(_safe_ar(supervisor_title))
        info_lines.append(_safe_ar(datetime.now().strftime("%Y-%m-%d")))
        row_cells.append(
            Paragraph(
                "<br/>".join(info_lines),
                ParagraphStyle(
                    "sig_blk",
                    fontName=font_name,
                    fontSize=11,
                    alignment=TA_CENTER,
                    textColor=HexColor("#1b5e20"),
                    leading=16,
                ),
            )
        )

        # الخلية 2: الختم (PNG أو نص بديل)
        if stamp_buf:
            try:
                # ✅ seek(0) قبل القراءة — مهم للـ BytesIO
                try:
                    stamp_buf.seek(0)
                except Exception:
                    pass
                row_cells.append(RLImage(stamp_buf, width=88, height=88))
            except Exception as e:
                _al("PDF_STAMP_RENDER_FAIL", str(e))
                row_cells.append(
                    Paragraph(
                        _safe_ar("ختم معتمد"),
                        ParagraphStyle(
                            "st_txt",
                            fontName=font_name,
                            fontSize=11,
                            alignment=TA_CENTER,
                            textColor=HexColor("#8b0000"),
                        ),
                    )
                )
        else:
            row_cells.append(
                Paragraph(
                    _safe_ar("ختم معتمد"),
                    ParagraphStyle(
                        "st_txt",
                        fontName=font_name,
                        fontSize=11,
                        alignment=TA_CENTER,
                        textColor=HexColor("#8b0000"),
                    ),
                )
            )

        # ─── 4) الجدول (نسب بدل قيم مطلقة → لا overflow) ──────────────
        # ✅ إصلاح: [120, 230, 140] = 490pt قد يتجاوز A4 مع هوامش 1".
        #    استخدام نسب (proportional) يجعل ReportLab يحسبها تلقائيًا
        #    من عرض الحاوية الفعلي.
        sig_tbl = Table([row_cells], colWidths=[1.0, 2.0, 1.2])
        sig_tbl.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("BOX", (0, 0), (-1, -1), 1.0, HexColor("#d4af37")),
                    ("BACKGROUND", (0, 0), (-1, -1), HexColor("#fcfdf8")),
                    ("PADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(sig_tbl)

        _vh("pdf_stamp_done", "تمت إضافة الختم والتوقيع")
    except Exception as e:
        _al("PDF_STAMP_BLOCK_FAIL", str(e))
        _vh("pdf_stamp_fail", "فشل إضافة كتلة الختم")
        # ═══════════════════════════════════════════════════════════════════════
# PDF Generator — v11.11.1 (مصحّح)
# ═══════════════════════════════════════════════════════════════════════

# ✅ إصلاح #1: تعريف pdf_gen مرة واحدة فقط — كان مُعرَّفًا هنا وفي آخر الملف


class PDFGenerator:
    """
    مولّد تقارير PDF عربي (RTL) مع:
      - رأس/تذييل ثابت
      - علامة مائية خفيفة (ختم + نص) على كل صفحة  ← 🆕
      - كتلة توقيع + صورة + ختم رسمي في النهاية
      - رسوم بيانية مضمّنة
    """
    # 🆕 سمات قابلة للتخصيص
    WATERMARK_ENABLED: bool = True
    WATERMARK_TEXT: str = "تاور نولجي — للإنتاج الحيواني"
    WATERMARK_ALPHA: float = 0.07          # شفافية الختم الخفيف
    WATERMARK_TEXT_ALPHA: float = 0.10     # شفافية النص المائل
    WATERMARK_ANGLE: float = 45.0
    SHOW_LOGO_IN_HEADER: bool = True

    def __init__(self):
        self.font_name = _get_font_name()
        self.logo_path = None
        logo_candidates = list(_get_global("LOGO_OPTIONS", [])) + list(_get_global("PHOTO_OPTIONS", []))
        for lp in logo_candidates:
            if lp and os.path.exists(lp):
                self.logo_path = lp
                break
        # 🆕 ختم PNG خفيف يُعاد استخدامه كعلامة مائية (يُولّد مرة واحدة)
        self._wm_stamp_buf: Optional[bytes] = None
        self._wm_stamp_gen_failed: bool = False

    # ────────────────────────────────────────────────────────────────
    # 🆕 توليد/تخزين ختم PNG كعلامة مائية (مرة واحدة)
    # ────────────────────────────────────────────────────────────────
    def _get_watermark_stamp_bytes(self) -> Optional[bytes]:
        if self._wm_stamp_gen_failed:
            return None
        if self._wm_stamp_buf is not None:
            return self._wm_stamp_buf
        gen_fn = _get_global("generate_official_pdf_stamp_png", None)
        if not callable(gen_fn):
            self._wm_stamp_gen_failed = True
            return None
        try:
            buf = gen_fn(title="تاور نولجي", subtitle="للإنتاج الحيواني")
            if buf:
                try:
                    buf.seek(0)
                except Exception:
                    pass
                self._wm_stamp_buf = buf.getvalue()
                return self._wm_stamp_buf
        except Exception:
            self._wm_stamp_gen_failed = True
        return None

    def _ar(self, t) -> str:
        return _safe_ar(t)

    def _para_style(
        self,
        name: str,
        size: int = 11,
        align=None,
        color: str = "#1a1a1a",
        space_after: int = 6,
        leading_mult: float = 1.6,
        font_name: Optional[str] = None,
        left_indent: int = 0,
    ):
        if not REPORTLAB_AVAILABLE:
            return None
        if align is None:
            align = TA_RIGHT
        return ParagraphStyle(
            name=name,
            fontName=font_name or self.font_name,
            fontSize=size,
            alignment=align,
            textColor=HexColor(color),
            spaceAfter=space_after,
            leading=max(size * leading_mult, size + 2),
            leftIndent=left_indent,
        )

    # ────────────────────────────────────────────────────────────────
    # 🆕 رسم العلامة المائية (ختم + نص مائل)
    # ────────────────────────────────────────────────────────────────
    def _draw_watermark(self, canvas_obj, w: float, h: float):
        """علامة مائية: ختم PNG شفاف + نص مائل مكرر."""
        if not self.WATERMARK_ENABLED:
            return
        try:
            canvas_obj.saveState()

            # 1) ختم شفاف في المنتصف (إن أمكن توليده)
            stamp_bytes = self._get_watermark_stamp_bytes()
            if stamp_bytes:
                try:
                    from reportlab.lib.utils import ImageReader  # محلي لتجنّب مشاكل الاستيراد
                    img_reader = ImageReader(io.BytesIO(stamp_bytes))
                    size = min(w, h) * 0.55
                    cx, cy = w / 2.0, h / 2.0
                    canvas_obj.setFillAlpha(self.WATERMARK_ALPHA)
                    canvas_obj.setStrokeAlpha(self.WATERMARK_ALPHA)
                    canvas_obj.drawImage(
                        img_reader,
                        cx - size / 2.0,
                        cy - size / 2.0,
                        width=size,
                        height=size,
                        mask="auto",
                        preserveAspectRatio=True,
                    )
                except Exception:
                    pass  # لو فشل الختم نخلي النص فقط

            # 2) نص مائل مكرر (3 مواقع)
            if self.WATERMARK_TEXT:
                try:
                    canvas_obj.setFillAlpha(self.WATERMARK_TEXT_ALPHA)
                    canvas_obj.setFillColor(HexColor("#1b5e20"))
                    canvas_obj.setFont(self.font_name, 26)
                    txt = self._ar(self.WATERMARK_TEXT)
                    positions = [
                        (w * 0.30, h * 0.78),
                        (w * 0.65, h * 0.50),
                        (w * 0.35, h * 0.22),
                    ]
                    for px, py in positions:
                        canvas_obj.saveState()
                        canvas_obj.translate(px, py)
                        canvas_obj.rotate(self.WATERMARK_ANGLE)
                        canvas_obj.drawCentredString(0, 0, txt)
                        canvas_obj.restoreState()
                except Exception:
                    pass

            canvas_obj.restoreState()
        except Exception:
            pass

    # ────────────────────────────────────────────────────────────────
    # رأس/تذييل/علامة مائية لكل صفحة
    # ────────────────────────────────────────────────────────────────
    def _draw_page(self, canvas_obj, doc):
        if not REPORTLAB_AVAILABLE:
            return
        audit_fn = _get_global("audit_log", None)
        try:
            canvas_obj.saveState()
            w, h = doc.pagesize
            supervisor = _get_global("SUPERVISOR", "عبدالقادر إسماعيل تاور")
            dua_short = _get_global("DUA_SHORT", "رحم الله والدي إسماعيل تاور وأختي ابتسام")
            page_no = canvas_obj.getPageNumber()

            # ✅ علامة مائية أولًا (خلف كل شيء)
            self._draw_watermark(canvas_obj, w, h)

            # ─── رأس ───────────────────────────────────────────────────
            canvas_obj.setFillColor(HexColor("#1b5e20"))
            canvas_obj.rect(0, h - 90, w, 90, fill=1, stroke=0)
            canvas_obj.setFillColor(HexColor("#d4af37"))
            canvas_obj.rect(0, h - 95, w, 5, fill=1, stroke=0)

            # 🆕 شعار في الزاوية (إن وُجد)
            if self.SHOW_LOGO_IN_HEADER and self.logo_path:
                try:
                    from reportlab.lib.utils import ImageReader
                    canvas_obj.drawImage(
                        ImageReader(self.logo_path),
                        w - 78, h - 80,
                        width=60, height=60,
                        mask="auto", preserveAspectRatio=True,
                    )
                except Exception:
                    pass

            canvas_obj.setFillColor(white)
            canvas_obj.setFont(self.font_name, 20)
            canvas_obj.drawCentredString(w / 2, h - 38, self._ar("تاور نولجي  Tawor Nology"))

            canvas_obj.setFont(self.font_name, 12)
            canvas_obj.setFillColor(HexColor("#e8f5e9"))
            canvas_obj.drawCentredString(w / 2, h - 58, self._ar("للإنتاج الحيواني وتغذية الحيوان"))

            canvas_obj.setFont(self.font_name, 10)
            canvas_obj.setFillColor(HexColor("#d4af37"))
            canvas_obj.drawCentredString(w / 2, h - 76, self._ar(f"إعداد: {supervisor}"))

            # ─── تذييل علوي (دعاء) ────────────────────────────────────
            canvas_obj.setFillColor(HexColor("#1b5e20"))
            canvas_obj.rect(0, 42, w, 42, fill=1, stroke=0)
            canvas_obj.setFillColor(HexColor("#d4af37"))
            canvas_obj.rect(0, 84, w, 3, fill=1, stroke=0)
            canvas_obj.setFillColor(HexColor("#ffeb3b"))
            canvas_obj.setFont(self.font_name, 10)
            canvas_obj.drawCentredString(w / 2, 62, self._ar(f"🤲 {dua_short} 🤲"))

            # ─── تذييل سفلي ───────────────────────────────────────────
            canvas_obj.setFillColor(HexColor("#1b5e20"))
            canvas_obj.rect(0, 0, w, 42, fill=1, stroke=0)
            canvas_obj.setFillColor(white)
            canvas_obj.setFont(self.font_name, 8)
            canvas_obj.drawCentredString(w / 2, 25, self._ar(f"تاور نولجي © {datetime.now().year}"))
            canvas_obj.setFont(self.font_name, 7)
            canvas_obj.drawCentredString(
                w / 2, 11, self._ar(f"صفحة {page_no} — {datetime.now():%Y-%m-%d}")
            )

            canvas_obj.restoreState()

            if callable(audit_fn):
                try:
                    audit_fn("PDF_PAGE_RENDERED", f"page={page_no}")
                except Exception:
                    pass
        except Exception as e:
            if callable(audit_fn):
                try:
                    audit_fn("PDF_PAGE_RENDER_FAIL", str(e))
                except Exception:
                    pass

    # ────────────────────────────────────────────────────────────────
    # صفحة المراجع
    # ────────────────────────────────────────────────────────────────
    def _add_references_page(self, story, animal_type, production_type):
        if not REPORTLAB_AVAILABLE:
            return
        try:
            get_refs_fn = _get_global("get_references", lambda a, p: {})
            get_eqs_fn = _get_global("get_reference_equations", lambda a, p: {})
            gen_refs = _get_global("GENERAL_REFERENCES", [])

            refs = get_refs_fn(animal_type, production_type) or {}
            eqs = get_eqs_fn(animal_type, production_type) or {}

            story.append(PageBreak())
            story.append(
                Paragraph(
                    self._ar("📚 المراجع والمعادلات"),
                    self._para_style("rt", size=16, align=TA_CENTER, color="#1b5e20", space_after=15),
                )
            )
            if refs.get("primary"):
                story.append(
                    Paragraph(
                        self._ar(f"📖 المرجع: {refs['primary']}"),
                        self._para_style("rp", size=11, align=TA_RIGHT, color="#0d47a1", space_after=8),
                    )
                )
            if refs.get("table"):
                story.append(
                    Paragraph(
                        self._ar(f"📑 الجدول: {refs['table']}"),
                        self._para_style("rt2", size=10, align=TA_RIGHT, color="#1565c0", space_after=8),
                    )
                )
            if eqs:
                story.append(Spacer(1, 10))
                story.append(
                    Paragraph(
                        self._ar("📐 المعادلات المرجعية:"),
                        self._para_style("eqt", size=12, align=TA_RIGHT, color="#2e7d32", space_after=8),
                    )
                )
                eq_data = [[self._ar("المؤشر"), self._ar("المعادلة")]]
                for k, v in eqs.items():
                    if k in ("source", "example"):
                        continue
                    eq_data.append([self._ar(k), self._ar(v)])
                if len(eq_data) > 1:
                    et = Table(eq_data, colWidths=[110, 380])
                    et.setStyle(
                        TableStyle(
                            [
                                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#2e7d32")),
                                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                                ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")),
                                ("INNERGRID", (0, 0), (-1, -1), 0.5, HexColor("#c8e6c9")),
                                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                                ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                                ("FONTSIZE", (0, 0), (-1, -1), 9),
                                ("PADDING", (0, 0), (-1, -1), 5),
                            ]
                        )
                    )
                    story.append(et)

                if eqs.get("example"):
                    story.append(Spacer(1, 8))
                    story.append(
                        Paragraph(
                            self._ar(f"💡 مثال: {eqs['example']}"),
                            self._para_style("ex", size=10, align=TA_RIGHT, color="#c62828"),
                        )
                    )

            if refs.get("secondary"):
                story.append(Spacer(1, 12))
                story.append(
                    Paragraph(
                        self._ar("📚 مراجع داعمة:"),
                        self._para_style("rst", size=11, align=TA_RIGHT, color="#2e7d32", space_after=6),
                    )
                )
                for sec in refs["secondary"]:
                    story.append(
                        Paragraph(
                            self._ar(f"• {sec}"),
                            self._para_style("rs", size=10, align=TA_RIGHT, space_after=4),
                        )
                    )

            if gen_refs:
                story.append(Spacer(1, 15))
                story.append(HRFlowable(width="100%", thickness=1.5, color=HexColor("#d4af37")))
                story.append(Spacer(1, 10))
                story.append(
                    Paragraph(
                        self._ar("📖 مراجع عامة:"),
                        self._para_style("rg", size=11, align=TA_RIGHT, color="#1b5e20", space_after=8),
                    )
                )
                for i, ref in enumerate(gen_refs, 1):
                    ref_str = str(ref)
                    has_arabic = any("\u0600" <= ch <= "\u06ff" for ch in ref_str)
                    story.append(
                        Paragraph(
                            self._ar(f"{i}. {ref_str}") if has_arabic else f"{i}. {ref_str}",
                            self._para_style(
                                f"rli_{i}", size=9,
                                align=TA_RIGHT if has_arabic else TA_LEFT,
                                space_after=4, leading_mult=1.35,
                                font_name=self.font_name if has_arabic else "Helvetica",
                                left_indent=0 if has_arabic else 10,
                            ),
                        )
                    )
        except Exception as e:
            story.append(
                Paragraph(
                    self._ar(f"تعذر تحميل المراجع: {e}"),
                    self._para_style("err", size=9, align=TA_RIGHT, color="#c62828"),
                )
            )

    def _comparison_table(self, std: Dict, calc: Dict):
        labels = {
            "CP": "بروتين", "DP": "مهضوم", "SE": "SE", "NDF": "NDF",
            "ADF": "ADF", "EE": "دهن", "ASH": "رماد", "Ca": "Ca", "P": "P",
        }
        eval_fn = _get_global(
            "evaluate_difference",
            lambda pct, standard_value=0: {"label": "—", "bg": "#ffffff"},
        )
        data = [[self._ar(x) for x in ["العنصر", "المعيار", "المحسوب", "الفرق", "%", "التقييم"]]]
        cmds = [
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), self.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 1, HexColor("#9e9e9e")),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]
        row = 1
        for k in ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P"]:
            if k not in std or not std[k]:
                continue
            sv = float(std[k])
            cv = float(calc.get(k, 0) or 0)
            diff = cv - sv
            pct = (diff / sv * 100.0) if sv else 0.0
            ev = eval_fn(pct, standard_value=sv) or {}
            bg_hex = ev.get("bg", "#ffffff")
            data.append([
                self._ar(labels[k]), f"{sv:.2f}", f"{cv:.2f}",
                f"{diff:+.3f}", f"{pct:+.2f}%", self._ar(ev.get("label", "—")),
            ])
            try:
                cmds.append(("BACKGROUND", (0, row), (-1, row), HexColor(bg_hex)))
            except Exception:
                pass
            row += 1

        if len(data) == 1:
            data.append([self._ar("لا توجد بيانات مقارنة"), "—", "—", "—", "—", "—"])

        t = Table(data, colWidths=[100, 70, 70, 70, 70, 105])
        t.setStyle(TableStyle(cmds))
        return t

    # ────────────────────────────────────────────────────────────────
    # التقرير الرئيسي (تركيبة علفية)
    # ────────────────────────────────────────────────────────────────
    def generate_report(
        self,
        formula: Dict,
        requirement,
        animal_type: str,
        breed: str,
        cost: float,
        city: str = "",
        local_cost: Optional[float] = None,
        local_sym: str = "",
        requester_name: str = "",
        protein_basis: str = "DP",
        standard_key: str = "",
        include_charts: bool = True,
        quality_score: float = 0.0,
    ) -> Optional[bytes]:
        if not REPORTLAB_AVAILABLE:
            return None
        _vh = _get_global("voice_hook", None)
        if callable(_vh):
            try:
                _vh("pdf_report_start", f"بدء توليد تقرير تركيبة {animal_type}")
            except Exception:
                pass
        try:
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(
                buffer, pagesize=A4,
                rightMargin=40, leftMargin=40,
                topMargin=115, bottomMargin=145,
            )
            story = []

            def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
                return Paragraph(
                    self._ar(text),
                    self._para_style("rep_p", size=size, align=align, color=color),
                )

            story.append(P("تقرير فني رسمي", size=20, align=TA_CENTER, color="#1b5e20"))
            story.append(Spacer(1, 6))
            story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor("#d4af37")))
            story.append(Spacer(1, 12))

            client = [
                [self._ar("👤 طالب:"), self._ar(requester_name or "—")],
                [self._ar("🐾 الفصيل:"), self._ar(f"{animal_type or '—'} — {breed or '—'}")],
                [self._ar("📍 الموقع:"), self._ar(city or "—")],
                [self._ar("🧬 الأساس:"), self._ar(protein_basis or "—")],
                [self._ar("📅 التاريخ:"), datetime.now().strftime("%Y-%m-%d")],
            ]
            ct = Table(client, colWidths=[150, 340])
            ct.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, -1), HexColor("#e8f5e9")),
                ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")),
                ("INNERGRID", (0, 0), (-1, -1), 0.6, HexColor("#c8e6c9")),
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 11),
                ("PADDING", (0, 0), (-1, -1), 8),
            ]))
            story.append(ct)
            story.append(Spacer(1, 15))

            req_to_std = _get_global("requirement_to_standard", lambda r: {})
            comp_nutrients = _get_global("compute_formula_nutrients", lambda f: {})
            std_vals = req_to_std(requirement) or {}
            calc_vals = comp_nutrients(formula or {}) or {}

            q_score = float(quality_score or 0.0)
            passed = q_score >= 70.0
            qd = [
                [self._ar("الجودة"), self._ar("الحالة"), self._ar("حد القبول 70%")],
                [f"{q_score:.1f}%",
                 self._ar("✅ ناجح" if passed else "⚠️ يحتاج تحسين"),
                 self._ar("✅" if passed else "❌")],
            ]
            qt = Table(qd, colWidths=[130, 200, 160])
            qt.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1565c0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("BACKGROUND", (0, 1), (-1, -1), HexColor("#e8f5e9" if passed else "#ffebee")),
                ("GRID", (0, 0), (-1, -1), 1, HexColor("#1976d2")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), self.font_name),
            ]))
            story.append(qt)
            story.append(Spacer(1, 15))

            story.append(P("📊 مقارنة العناصر", size=14, color="#1b5e20"))
            story.append(Spacer(1, 8))
            story.append(self._comparison_table(std_vals, calc_vals))

            if include_charts:
                story.append(Spacer(1, 15))
                ca_val = float(calc_vals.get("Ca", 0.0) or 0.0)
                p_val = float(calc_vals.get("P", 0.0) or 0.0)
                chart_specs = [
                    ("create_colorful_bar_chart", (std_vals, calc_vals)),
                    ("create_colorful_pie_chart", (formula or {},)),
                    ("create_radar_chart", (std_vals, calc_vals)),
                    ("create_gauge_chart", (q_score,)),
                    ("create_ca_p_ratio_chart", (ca_val, p_val)),
                ]
                for fn_name, args in chart_specs:
                    fn = _get_global(fn_name, None)
                    if callable(fn):
                        try:
                            c = fn(*args)
                            if c:
                                story.append(RLImage(c, width=450, height=230))
                                story.append(Spacer(1, 10))
                        except Exception:
                            pass

            story.append(PageBreak())
            story.append(P("💰 التكاليف", size=14, color="#1b5e20"))
            cost_val = float(cost or 0.0)
            cost_data = [
                [self._ar("البند"), self._ar("القيمة")],
                [self._ar("التكلفة/طن (دولار)"), f"${cost_val:.2f}"],
            ]
            if local_cost is not None:
                try:
                    lc_num = float(local_cost)
                    sym_clean = _safe_sanitize(local_sym, 15)
                    cost_data.append([
                        self._ar("التكلفة/طن (محلي)"),
                        self._ar(f"{lc_num:.2f} {sym_clean}".strip()),
                    ])
                except Exception:
                    pass

            tc = Table(cost_data, colWidths=[280, 210])
            tc.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("GRID", (0, 0), (-1, -1), 1, HexColor("#2e7d32")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), self.font_name),
            ]))
            story.append(tc)
            story.append(Spacer(1, 18))

            if formula:
                story.append(P("🌾 المكونات للطن", size=14, color="#1b5e20"))
                ing_data = [[self._ar("المكون"), self._ar("%"), self._ar("كجم/طن")]]
                for ing, pct in formula.items():
                    pct_val = float(pct or 0.0)
                    ing_data.append([self._ar(ing), f"{pct_val:.2f}%", f"{pct_val * 10.0:.1f}"])
                ti = Table(ing_data, colWidths=[270, 110, 110])
                ti.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), HexColor("#2e7d32")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                    ("GRID", (0, 0), (-1, -1), 1, HexColor("#bdbdbd")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                     [HexColor("#ffffff"), HexColor("#f5f5f5")]),
                ]))
                story.append(ti)
                story.append(Spacer(1, 16))

            _append_pdf_stamp_and_photo_block(
                story, self.font_name,
                _get_global("SUPERVISOR", "عبدالقادر إسماعيل تاور"),
                _get_global("SUPERVISOR_TITLE", "اختصاصي إنتاج حيواني وتغذية الحيوان"),
                stamp_title="تركيبة علفية معتمدة",
            )

            # ✅ إصلاح #5: تمرير production_type الصحيح للمراجع
            # كان: standard_key or breed  → breed مثل "هولشتاين" ليس مفتاحًا
            ref_prod = standard_key or ""
            if not ref_prod and "_" in (animal_type or ""):
                ref_prod = animal_type.split("_", 1)[1]
            self._add_references_page(story, animal_type, ref_prod)

            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buffer.seek(0)

            if callable(_vh):
                try:
                    _vh("pdf_report_done", f"تم توليد تقرير {animal_type}")
                except Exception:
                    pass
            return buffer.getvalue()
        except Exception as e:
            _al = _get_global("audit_log", None)
            if callable(_al):
                try:
                    _al("PDF_REPORT_FAIL", str(e))
                except Exception:
                    pass
            if callable(_vh):
                try:
                    _vh("pdf_report_fail", "فشل توليد التقرير")
                except Exception:
                    pass
            return None

    # ────────────────────────────────────────────────────────────────
    # تقرير OCR
    # ────────────────────────────────────────────────────────────────
    def generate_ocr_report(self, ingredients: Dict, nutrients: Dict = None, raw_text: str = "") -> Optional[bytes]:
        if not REPORTLAB_AVAILABLE:
            return None
        _vh = _get_global("voice_hook", None)
        if callable(_vh):
            try:
                _vh("pdf_ocr_start", "بدء توليد تقرير OCR")
            except Exception:
                pass
        try:
            ingredients = ingredients or {}
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(
                buffer, pagesize=A4,
                rightMargin=40, leftMargin=40,
                topMargin=115, bottomMargin=145,
            )
            story = []

            def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
                return Paragraph(
                    self._ar(text),
                    self._para_style("ocr_p", size=size, align=align, color=color),
                )

            story.append(P("تقرير تحليل OCR", size=20, align=TA_CENTER, color="#1b5e20"))
            story.append(Spacer(1, 6))
            story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor("#d4af37")))
            story.append(Spacer(1, 12))

            total_pct = 0.0
            data = [[self._ar("المادة"), self._ar("%")]]
            for k, v in ingredients.items():
                val = float(v or 0.0)
                total_pct += val
                data.append([self._ar(k), f"{val:.2f}%"])
            data.append([self._ar("الإجمالي"), f"{total_pct:.2f}%"])

            t = Table(data, colWidths=[300, 200])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                ("GRID", (0, 0), (-1, -1), 1, HexColor("#bdbdbd")),
                ("BACKGROUND", (0, -1), (-1, -1), HexColor("#ffe0b2")),
            ]))
            story.append(t)

            if len(ingredients) >= 2:
                pie_fn = _get_global("create_colorful_pie_chart", None)
                if callable(pie_fn):
                    pf = pie_fn(ingredients)
                    if pf:
                        story.append(Spacer(1, 12))
                        story.append(RLImage(pf, width=420, height=230))

            if nutrients:
                story.append(Spacer(1, 16))
                story.append(P("🧪 العناصر الغذائية المستخرجة", size=14, color="#1b5e20"))
                ndata = [[self._ar("العنصر"), self._ar("القيمة")]]
                for nk, nv in nutrients.items():
                    ndata.append([self._ar(nk), self._ar(nv)])
                nt = Table(ndata, colWidths=[300, 200])
                nt.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1565c0")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                    ("GRID", (0, 0), (-1, -1), 0.8, HexColor("#bdbdbd")),
                ]))
                story.append(nt)

            if raw_text:
                story.append(Spacer(1, 14))
                story.append(P("📝 النص الخام المستخرج", size=12, color="#1565c0"))
                story.append(P(_safe_sanitize(raw_text, 1000), size=9, color="#333333"))

            _append_pdf_stamp_and_photo_block(
                story, self.font_name,
                _get_global("SUPERVISOR", "عبدالقادر إسماعيل تاور"),
                _get_global("SUPERVISOR_TITLE", "اختصاصي إنتاج حيواني وتغذية الحيوان"),
                stamp_title="تحليل OCR معتمد",
            )

            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buffer.seek(0)

            if callable(_vh):
                try:
                    _vh("pdf_ocr_done", "تم توليد تقرير OCR")
                except Exception:
                    pass
            return buffer.getvalue()
        except Exception as e:
            _al = _get_global("audit_log", None)
            if callable(_al):
                try:
                    _al("PDF_OCR_FAIL", str(e))
                except Exception:
                    pass
            return None


# ✅ إصلاح #1: تعريف واحد فقط
pdf_gen = PDFGenerator()


# ═══════════════════════════════════════════════════════════════════════
# مولّدات تقارير متخصصة
# ═══════════════════════════════════════════════════════════════════════

# 🆕 إصلاح #4: خريطة أنواع بدائل الحليب → مفاتيح المراجع
_MILK_ANIMAL_TO_REF = {
    "عجول (Calves)":       ("أبقار", "حليب_عالي"),
    "حملان (Lambs)":       ("أغنام", "مرضعات"),
    "جديان (Goat Kids)":   ("ماعز",  "حلابة_عالي"),
    "إبل (Camels)":        ("إبل",   "حليب"),
    "أمهار (Foals)":       ("خيول",  "مرضعات"),
}


def generate_nlp_math_pdf(
    result: Dict,
    animal_type: str,
    production_type: str,
    nlp_sel=None,
    ing_data=None,
    nlp_prices=None,
) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE or not isinstance(result, dict):
        return None
    _vh = _get_global("voice_hook", None)
    if callable(_vh):
        try:
            _vh("pdf_nlp_start", f"بدء توليد تقرير NLP — {animal_type}")
        except Exception:
            pass
    try:
        font_name = _get_font_name()
        supervisor = _get_global("SUPERVISOR", "عبدالقادر إسماعيل تاور")
        supervisor_title = _get_global("SUPERVISOR_TITLE", "اختصاصي إنتاج حيواني وتغذية الحيوان")
        ref_eqs_all = _get_global("REFERENCE_EQUATIONS", {})
        comp_nutrients = _get_global("compute_formula_nutrients", lambda f: {})
        get_nlp_req = _get_global("_get_requirement_for_nlp", lambda a, p: {})

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            rightMargin=40, leftMargin=40,
            topMargin=115, bottomMargin=145,
        )
        story = []

        def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(
                _safe_ar(text),
                ParagraphStyle(
                    "nlp_p", fontName=font_name, fontSize=size,
                    alignment=align, textColor=HexColor(color),
                    spaceAfter=6, leading=size * 1.6,
                ),
            )

        story.append(P("تقرير التحسين غير الخطي (NLP)", size=20, align=TA_CENTER, color="#1b5e20"))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor("#d4af37")))
        story.append(Spacer(1, 12))

        info = [
            [_safe_ar("الحيوان"), _safe_ar(animal_type or "—")],
            [_safe_ar("الحالة"), _safe_ar(production_type or "—")],
            [_safe_ar("الاستراتيجية"), _safe_ar(result.get("strategy", "—"))],
            [_safe_ar("التكلفة"), f"${float(result.get('final_cost', 0.0)):.4f}/كجم"],
            [_safe_ar("الطاقة"), f"{float(result.get('final_me', 0.0)):.0f} kcal/kg"],
            [_safe_ar("البروتين"), f"{float(result.get('final_cp', 0.0)):.2f}%"],
            [_safe_ar("صافي الربح"), f"${float(result.get('max_profit', 0.0)):.4f}"],
        ]
        t = Table(info, colWidths=[160, 330])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), HexColor("#e8f5e9")),
            ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")),
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t)
        story.append(Spacer(1, 15))

        nlp_eq = ref_eqs_all.get("معادلة_التركيب_NLP", {})
        if nlp_eq:
            story.append(P("📐 المعادلات", size=14, color="#1565c0"))
            story.append(Spacer(1, 8))
            eq_data = [[_safe_ar("البند"), _safe_ar("القيمة")]]
            for k, v in nlp_eq.items():
                if k == "source":
                    continue
                eq_data.append([_safe_ar(k), _safe_ar(v)])
            et = Table(eq_data, colWidths=[130, 360])
            et.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1565c0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("GRID", (0, 0), (-1, -1), 0.6, HexColor("#bbdefb")),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]))
            story.append(et)

        formula_map = result.get("formula") or {}
        if formula_map:
            story.append(PageBreak())
            story.append(P("🌾 التركيبة", size=16, color="#1b5e20"))
            ing_pdf = [[_safe_ar("المكوّن"), _safe_ar("%"), _safe_ar("كجم/طن")]]
            for ing, pct in formula_map.items():
                pct_val = float(pct or 0.0)
                ing_pdf.append([_safe_ar(ing), f"{pct_val:.2f}%", f"{pct_val * 10.0:.1f}"])
            it = Table(ing_pdf, colWidths=[280, 110, 110])
            it.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#2e7d32")),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("GRID", (0, 0), (-1, -1), 0.8, HexColor("#bdbdbd")),
            ]))
            story.append(it)

        bar_fn = _get_global("create_colorful_bar_chart", None)
        pie_fn = _get_global("create_colorful_pie_chart", None)
        profit_fn = _get_global("create_nlp_profit_curve", None)
        chart_to_png = _get_global("chart_fig_to_png_bytes", None)
        if callable(bar_fn) or callable(pie_fn) or callable(profit_fn):
            story.append(PageBreak())
            story.append(P("📈 الرسوم", size=16, color="#1b5e20"))
            story.append(Spacer(1, 10))
            if callable(bar_fn):
                try:
                    actual = comp_nutrients(formula_map) or {}
                    nlp_req = get_nlp_req(animal_type, production_type) or {}
                    if "ME" in nlp_req and "CP" in nlp_req and "DP" in nlp_req:
                        std_c = {
                            "ME/100": float(nlp_req["ME"]) / 100.0,
                            "CP": float(nlp_req["CP"]),
                            "DP": float(nlp_req["DP"]),
                        }
                        act_c = {
                            "ME/100": float(actual.get("SE", 0.0)) * 41.0 / 100.0,
                            "CP": float(actual.get("CP", 0.0)),
                            "DP": float(actual.get("DP", 0.0)),
                        }
                        bf = bar_fn(std_c, act_c)
                        if bf:
                            story.append(RLImage(bf, width=470, height=240))
                            story.append(P("1️⃣ مقارنة ME/CP/DP", size=9, align=TA_CENTER, color="#555555"))
                            story.append(Spacer(1, 8))
                except Exception:
                    pass
            if callable(pie_fn) and formula_map:
                try:
                    pf = pie_fn(formula_map)
                    if pf:
                        story.append(RLImage(pf, width=380, height=230))
                        story.append(P("2️⃣ التوزيع", size=9, align=TA_CENTER, color="#555555"))
                        story.append(Spacer(1, 8))
                except Exception:
                    pass
            if callable(profit_fn) and callable(chart_to_png) and nlp_sel and ing_data and nlp_prices:
                try:
                    pfig = profit_fn(result, list(nlp_sel), ing_data, nlp_prices)
                    png_b = chart_to_png(pfig)
                    if png_b:
                        story.append(RLImage(io.BytesIO(png_b), width=460, height=220))
                        story.append(P("3️⃣ منحنى الربحية", size=9, align=TA_CENTER, color="#555555"))
                except Exception:
                    pass

        pdf_gen._add_references_page(story, animal_type, production_type)
        _append_pdf_stamp_and_photo_block(
            story, font_name, supervisor, supervisor_title,
            stamp_title="تحسين NLP معتمد",
        )

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)

        if callable(_vh):
            try:
                _vh("pdf_nlp_done", "تم توليد تقرير NLP")
            except Exception:
                pass
        return buffer.getvalue()
    except Exception as e:
        _al = _get_global("audit_log", None)
        if callable(_al):
            try:
                _al("PDF_NLP_FAIL", str(e))
            except Exception:
                pass
        return None


def generate_milk_replacer_pdf(result: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE or not isinstance(result, dict):
        return None
    _vh = _get_global("voice_hook", None)
    if callable(_vh):
        try:
            _vh("pdf_milk_start", "بدء توليد تقرير بديل الحليب")
        except Exception:
            pass
    try:
        font_name = _get_font_name()
        supervisor = _get_global("SUPERVISOR", "عبدالقادر إسماعيل تاور")
        supervisor_title = _get_global("SUPERVISOR_TITLE", "اختصاصي إنتاج حيواني وتغذية الحيوان")

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            rightMargin=40, leftMargin=40,
            topMargin=115, bottomMargin=145,
        )
        story = []

        def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(
                _safe_ar(text),
                ParagraphStyle(
                    "mr_p", fontName=font_name, fontSize=size,
                    alignment=align, textColor=HexColor(color),
                    spaceAfter=6, leading=size * 1.6,
                ),
            )

        std = result.get("standard") or {}
        actual = result.get("actual") or {}
        quality = float(result.get("quality_score", 0.0) or 0.0)
        formula = result.get("formula") or {}
        volume = float(result.get("volume", 100.0) or 100.0)
        animal_name = result.get("animal", "عجول")

        story.append(P("تقرير بديل الحليب", size=20, align=TA_CENTER, color="#1b5e20"))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor("#d4af37")))
        story.append(Spacer(1, 10))

        info = [
            [_safe_ar("الحيوان:"), _safe_ar(animal_name)],
            [_safe_ar("المرجع:"), _safe_ar(std.get("source", "—"))],
            [_safe_ar("الجودة:"), f"{quality:.1f}%"],
            [_safe_ar("الكمية:"), _safe_ar(f"{volume:.0f} كجم")],
        ]
        ct = Table(info, colWidths=[160, 330])
        ct.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), HexColor("#e3f2fd")),
            ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#1565c0")),
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("PADDING", (0, 0), (-1, -1), 7),
        ]))
        story.append(ct)
        story.append(Spacer(1, 15))

        if formula:
            story.append(P("🍼 المكونات", size=14, color="#1b5e20"))
            ing_data = [[_safe_ar("المكون"), _safe_ar("%"), _safe_ar("كجم")]]
            for ing, pct in formula.items():
                pct_val = float(pct or 0.0)
                kg = pct_val * volume / 100.0
                ing_data.append([_safe_ar(ing), f"{pct_val:.2f}%", f"{kg:.2f}"])
            it = Table(ing_data, colWidths=[200, 130, 130])
            it.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#2e7d32")),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("GRID", (0, 0), (-1, -1), 0.8, HexColor("#bdbdbd")),
            ]))
            story.append(it)
            story.append(Spacer(1, 12))

        bar_fn = _get_global("create_colorful_bar_chart", None)
        pie_fn = _get_global("create_colorful_pie_chart", None)
        if callable(bar_fn) and std and actual:
            bf = bar_fn(std, actual, keys=["CP", "Fat", "Lactose", "Ca", "P", "Lys", "Met"])
            if bf:
                story.append(RLImage(bf, width=450, height=220))
                story.append(Spacer(1, 10))
        if callable(pie_fn) and len(formula) >= 2:
            pf = pie_fn(formula)
            if pf:
                story.append(RLImage(pf, width=400, height=220))
                story.append(Spacer(1, 10))

        # ✅ إصلاح #4: خريطة نوع بديل الحليب → مفتاح المراجع الصحيح
        ref_animal, ref_prod = _MILK_ANIMAL_TO_REF.get(animal_name, ("أبقار", "حليب_عالي"))
        pdf_gen._add_references_page(story, ref_animal, ref_prod)

        _append_pdf_stamp_and_photo_block(
            story, font_name, supervisor, supervisor_title,
            stamp_title="بديل حليب معتمد",
        )

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)

        if callable(_vh):
            try:
                _vh("pdf_milk_done", f"تم توليد تقرير {animal_name}")
            except Exception:
                pass
        return buffer.getvalue()
    except Exception as e:
        _al = _get_global("audit_log", None)
        if callable(_al):
            try:
                _al("PDF_MILK_FAIL", str(e))
            except Exception:
                pass
        return None


def generate_lab_pdf(result: Dict, ctx: Dict = None) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE or not isinstance(result, dict):
        return None
    _vh = _get_global("voice_hook", None)
    if callable(_vh):
        try:
            _vh("pdf_lab_start", "بدء توليد تقرير تحليل مختبري")
        except Exception:
            pass
    try:
        ctx = ctx or {}
        font_name = _get_font_name()
        supervisor = _get_global("SUPERVISOR", "عبدالقادر إسماعيل تاور")
        supervisor_title = _get_global("SUPERVISOR_TITLE", "اختصاصي إنتاج حيواني وتغذية الحيوان")
        get_eqs_fn = _get_global("get_reference_equations", lambda a, p: {})

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            rightMargin=40, leftMargin=40,
            topMargin=115, bottomMargin=145,
        )
        story = []

        def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(
                _safe_ar(text),
                ParagraphStyle(
                    "lab_p", fontName=font_name, fontSize=size,
                    alignment=align, textColor=HexColor(color),
                    spaceAfter=6, leading=size * 1.6,
                ),
            )

        story.append(P("تقرير تحليل تركيبة", size=18, align=TA_CENTER, color="#1b5e20"))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor("#d4af37")))
        story.append(Spacer(1, 10))

        q_score = float(result.get("quality_score", 0.0) or 0.0)
        actual = result.get("actual") or {}
        standard = result.get("standard") or {}
        formula = result.get("formula") or {}

        info = [
            [_safe_ar("الحيوان"), _safe_ar(ctx.get("animal") or result.get("animal_type") or "—")],
            [_safe_ar("الإنتاج"), _safe_ar(ctx.get("production") or result.get("production_type") or "—")],
            [_safe_ar("الجودة"), f"{q_score:.1f}%"],
            [_safe_ar("Ca:P"), f"{float(result.get('ca_p_ratio', 0.0) or 0.0):.2f}"],
            [_safe_ar("التكلفة"), f"${float(result.get('cost_per_ton', 0.0) or 0.0):.2f}"],
            [_safe_ar("التاريخ"), datetime.now().strftime("%Y-%m-%d %H:%M")],
        ]
        t = Table(info, colWidths=[160, 330])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), HexColor("#e8f5e9")),
            ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")),
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t)
        story.append(Spacer(1, 15))

        comp_rows = result.get("comparison") or []
        if comp_rows:
            story.append(P("📊 المقارنة", size=14, color="#1b5e20"))
            data = [[_safe_ar(x) for x in ["العنصر", "المعيار", "المحسوب", "الفرق", "%", "التقييم"]]]
            cmds = [
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("GRID", (0, 0), (-1, -1), 0.8, HexColor("#9e9e9e")),
            ]
            for i, c in enumerate(comp_rows, 1):
                std_v = float(c.get("المعيار", 0.0) or 0.0)
                calc_v = float(c.get("المحسوب", 0.0) or 0.0)
                diff_v = float(c.get("الفرق", calc_v - std_v) or 0.0)
                pct_v = float(c.get("الفرق %", 0.0) or 0.0)
                score_v = float(c.get("score", 0.0) or 0.0)
                data.append([
                    _safe_ar(c.get("العنصر", "—")),
                    f"{std_v:.2f}", f"{calc_v:.2f}",
                    f"{diff_v:+.3f}", f"{pct_v:+.2f}%",
                    _safe_ar(c.get("التقييم", "—")),
                ])
                bg = "#e8f5e9" if score_v >= 70 else "#ffebee" if score_v < 50 else "#fff8e1"
                cmds.append(("BACKGROUND", (0, i), (-1, i), HexColor(bg)))
            ct = Table(data, colWidths=[90, 65, 65, 65, 65, 120])
            ct.setStyle(TableStyle(cmds))
            story.append(ct)

        story.append(Spacer(1, 12))
        for fn_name, args in [
            ("create_colorful_bar_chart", (standard, actual)),
            ("create_colorful_pie_chart", (formula,)),
            ("create_quality_breakdown_chart", (comp_rows,)),
            ("create_gauge_chart", (q_score,)),
            ("create_ca_p_ratio_chart",
             (float(actual.get("Ca", 0.0) or 0.0), float(actual.get("P", 0.0) or 0.0))),
        ]:
            fn = _get_global(fn_name, None)
            if callable(fn):
                try:
                    img_b = fn(*args)
                    if img_b:
                        story.append(RLImage(img_b, width=440, height=215))
                        story.append(Spacer(1, 8))
                except Exception:
                    pass

        animal_t = result.get("animal_type") or ctx.get("animal") or "عام"
        prod_t = result.get("production_type") or ctx.get("production") or "عام"
        eqs = get_eqs_fn(animal_t, prod_t) or {}
        if eqs:
            story.append(PageBreak())
            story.append(P("📐 المعادلات المرجعية", size=14, color="#1565c0"))
            eq_data = [[_safe_ar("المؤشر"), _safe_ar("المعادلة")]]
            for k, v in eqs.items():
                if k in ("source", "example"):
                    continue
                eq_data.append([_safe_ar(k), _safe_ar(v)])
            if len(eq_data) > 1:
                et = Table(eq_data, colWidths=[100, 390])
                et.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1565c0")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), white),
                    ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
                    ("FONTNAME", (0, 0), (-1, -1), font_name),
                    ("GRID", (0, 0), (-1, -1), 0.6, HexColor("#bbdefb")),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                ]))
                story.append(et)

        pdf_gen._add_references_page(story, animal_t, prod_t)
        _append_pdf_stamp_and_photo_block(
            story, font_name, supervisor, supervisor_title,
            stamp_title="تحليل تركيبة معتمد",
        )

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)

        if callable(_vh):
            try:
                _vh("pdf_lab_done", "تم توليد تقرير التحليل")
            except Exception:
                pass
        return buffer.getvalue()
    except Exception as e:
        _al = _get_global("audit_log", None)
        if callable(_al):
            try:
                _al("PDF_LAB_FAIL", str(e))
            except Exception:
                pass
        return None
        # ═══════════════════════════════════════════════════════════════════════
# ✅ v11.11.1 — نظام الموافقة على PDF (مصحّح)
# ═══════════════════════════════════════════════════════════════════════

# ✅ إصلاح #1: urllib.parse كان مفقودًا — NameError عند أي زر استشارة
import urllib.parse

PDF_REQUESTS_FILE = "tawor_pdf_requests.json"
PDF_STORAGE_DIR = "pdf_storage"
os.makedirs(PDF_STORAGE_DIR, exist_ok=True)

# ثوابت حد أقصى
_MAX_REQUESTS_KEPT = 500        # ✅ إصلاح #8: كان 200
_MAX_APPROVED_KEPT = 100        # نحتفظ بآخر 100 موافق عليها للأرشفة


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


def _prune_requests(reqs: List[Dict]) -> List[Dict]:
    """
    ✅ إصلاح #8: تقليم ذكي.
    - يُبقي كل pending/rejected الحديثة حتى 500
    - يحتفظ بآخر 100 approved (للأرشفة والتحميل لاحقًا)
    """
    if len(reqs) <= _MAX_REQUESTS_KEPT:
        return reqs
    pending = [r for r in reqs if r.get("status") == "pending"]
    rejected = [r for r in reqs if r.get("status") == "rejected"]
    approved = [r for r in reqs if r.get("status") == "approved"]
    # نأخذ أحدث 500 من "غير الموافق عليها" + أحدث 100 من الموافق عليها
    others_kept = (pending + rejected)[-_MAX_REQUESTS_KEPT:]
    approved_kept = approved[-_MAX_APPROVED_KEPT:]
    # نعيدهم بترتيب زمني (created_at)
    combined = others_kept + approved_kept
    combined.sort(key=lambda r: r.get("created_at", ""))
    return combined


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


# ✅ إصلاح #4: رسائل خطأ عربية مفهومة
_PDF_ERRORS_AR = {
    "ERR_EMPTY_PDF": "ملف PDF فارغ — لا يمكن إرسال الطلب",
    "ERR_INVALID_PATH": "مسار التخزين غير صالح",
    "ERR_SAVE_FAILED": "فشل حفظ الطلب — تحقق من صلاحيات القرص",
}
_PDF_ERRORS_AR_SHORT = {
    "ERR_EMPTY_PDF": "ملف فارغ",
    "ERR_INVALID_PATH": "مسار غير صالح",
    "ERR_SAVE_FAILED": "فشل الحفظ",
}


def create_pdf_request(
    user_name: str,
    user_role: str,
    pdf_bytes: bytes,
    doc_title: str,
    doc_context: Dict = None,
) -> str:
    _vh = _get_global("voice_hook", None)
    _al = _get_global("audit_log", None)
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
        data["requests"].append({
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
        })
        # ✅ تقليم ذكي بدل [-200:]
        data["requests"] = _prune_requests(data["requests"])

        if not _save_pdf_requests(data):
            return "ERR_SAVE_FAILED"

        if callable(_al):
            try:
                _al("PDF_REQUEST_CREATED", f"{request_id} | {user_name} | {doc_title}")
            except Exception:
                pass
        if callable(_vh):
            try:
                _vh("pdf_request_created", f"تم إرسال طلب الموافقة على {doc_title}")
            except Exception:
                pass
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
    _al = _get_global("audit_log", None)
    _vh = _get_global("voice_hook", None)
    data = _load_pdf_requests()
    for req in data["requests"]:
        if req.get("id") == request_id:
            req["status"] = "approved"
            req["reviewed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ok = _save_pdf_requests(data)
            if ok and callable(_al):
                try:
                    _al("PDF_REQUEST_APPROVED", request_id)
                except Exception:
                    pass
            if ok and callable(_vh):
                try:
                    _vh("pdf_request_approved", "تمت الموافقة على الطلب")
                except Exception:
                    pass
            return ok
    return False


def reject_pdf_request(request_id: str, reason: str = "") -> bool:
    _al = _get_global("audit_log", None)
    _vh = _get_global("voice_hook", None)
    data = _load_pdf_requests()
    for req in data["requests"]:
        if req.get("id") == request_id:
            req["status"] = "rejected"
            req["reviewed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            req["rejection_reason"] = _safe_sanitize(reason, 200)
            ok = _save_pdf_requests(data)
            if ok and callable(_al):
                try:
                    _al("PDF_REQUEST_REJECTED", f"{request_id} | {reason}")
                except Exception:
                    pass
            if ok and callable(_vh):
                try:
                    _vh("pdf_request_rejected", "تم رفض الطلب")
                except Exception:
                    pass
            return ok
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
    _vh = _get_global("voice_hook", None)
    supervisor = _safe_sanitize(_get_global("SUPERVISOR", "عبدالقادر إسماعيل تاور"), 80)
    supervisor_title = _safe_sanitize(
        _get_global("SUPERVISOR_TITLE", "اختصاصي إنتاج حيواني وتغذية الحيوان"), 120
    )
    app_name = _safe_sanitize(_get_global("APP_NAME", "تاور نولجي"), 80)
    wa_raw = str(_get_global("WHATSAPP_NUMBER", "") or "")
    wa_clean = "".join(ch for ch in wa_raw if ch.isdigit())
    owner_email = _safe_sanitize(_get_global("OWNER_EMAIL", ""), 120)

    if callable(_vh):
        try:
            _vh("consultation_buttons", "أزرار التواصل والاستشارة")
        except Exception:
            pass

    st.markdown(f"""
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
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns(3)
    consult_msg = urllib.parse.quote(
        f"السلام عليكم {supervisor}،\nأرغب في استشارة حول تركيبة علفية.\nالمنصة: {app_name}"
    )

    with col1:
        if wa_clean:
            wa_url = f"https://wa.me/{wa_clean}?text={consult_msg}"
            st.markdown(f"""
            <a href="{wa_url}" target="_blank" rel="noopener noreferrer"
               style="display:block; padding:14px; background:#25d366;
                      color:white; text-decoration:none; border-radius:10px;
                      text-align:center; font-weight:700; font-size:1rem;
                      border:2px solid #128c7e;">
                📱 استشارة واتساب
            </a>
            """, unsafe_allow_html=True)
        else:
            st.button("📱 واتساب غير متاح", disabled=True,
                      use_container_width=True, key=f"wa_dis_{key_suffix}")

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
            st.markdown(f"""
            <a href="{em_consult}"
               style="display:block; padding:14px; background:#1565c0;
                      color:white; text-decoration:none; border-radius:10px;
                      text-align:center; font-weight:700; font-size:1rem;
                      border:2px solid #0d47a1;">
                ✉️ استشارة بريد
            </a>
            """, unsafe_allow_html=True)
        else:
            st.button("✉️ بريد غير متاح", disabled=True,
                      use_container_width=True, key=f"em_dis_{key_suffix}")

    with col3:
        if wa_clean:
            st.markdown(f"""
            <a href="tel:+{wa_clean}"
               style="display:block; padding:14px; background:#c62828;
                      color:white; text-decoration:none; border-radius:10px;
                      text-align:center; font-weight:700; font-size:1rem;
                      border:2px solid #8e0000;">
                📞 اتصال مباشر
            </a>
            """, unsafe_allow_html=True)
        else:
            st.button("📞 اتصال غير متاح", disabled=True,
                      use_container_width=True, key=f"tel_dis_{key_suffix}")


def render_pdf_download_with_approval(
    pdf_bytes: bytes,
    file_name: str,
    doc_title: str,
    user_role: str,
    user_name: str = "",
    doc_context: Dict = None,
    key_suffix: str = "",
):
    """عرض زر تحميل PDF مع نظام الموافقة + توجيه صوتي لكل حالة."""
    _vh = _get_global("voice_hook", None)

    def _voice(step, text=""):
        if callable(_vh):
            try:
                _vh(step, text)
            except Exception:
                pass

    # ─── المالك: تحميل مباشر ──────────────────────────────────────
    if user_role == "owner":
        if pdf_bytes:
            _voice("pdf_download_owner", "تحميل مباشر لمالك المنصة")
            st.download_button(
                "📄 تحميل PDF (مالك)", pdf_bytes, file_name=file_name,
                mime="application/pdf", use_container_width=True,
                type="primary", key=f"pdf_direct_{key_suffix}",
            )
        else:
            st.warning("⚠️ تعذر إنشاء ملف PDF لهذا التقرير")
        return

    # ─── المستخدم: نظام الموافقة ──────────────────────────────────
    resolved_user = _safe_sanitize(
        user_name or st.session_state.get("chat_username", "مستخدم"), 50
    ) or "مستخدم"
    clean_title = _safe_sanitize(doc_title, 100) or "تقرير PDF"

    existing = get_user_pending_request(resolved_user, clean_title)

    if existing:
        status = existing.get("status")
        req_id = existing.get("id", "")

        if status == "approved":
            pdf_data = _read_pdf_bytes(req_id)
            if pdf_data:
                _voice("pdf_approved_ready", "تمت الموافقة، يمكنك تحميل الملف")
                st.success("✅ تمت الموافقة بواسطة المالك — يمكنك التحميل الآن")
                st.download_button(
                    "📄 تحميل PDF (موافق عليه)", pdf_data, file_name=file_name,
                    mime="application/pdf", use_container_width=True,
                    type="primary", key=f"pdf_approved_{key_suffix}",
                )
            else:
                st.error("⚠️ الملف غير متوفر — أعد طلب الموافقة")
                if pdf_bytes and st.button(
                    "📤 إرسال ملف جديد للموافقة",
                    use_container_width=True, key=f"pdf_req_reupload_{key_suffix}",
                ):
                    rid = create_pdf_request(
                        resolved_user, user_role, pdf_bytes, clean_title, doc_context
                    )
                    if rid.startswith("REQ_"):
                        st.success(f"✅ تم إرسال الطلب: {rid}")
                        st.rerun()
                    else:
                        st.error(f"❌ {_PDF_ERRORS_AR_SHORT.get(rid, rid)}")

        elif status == "pending":
            _voice("pdf_pending", "طلبك قيد المراجعة من المالك")
            st.warning(
                f"⏳ طلبك قيد المراجعة من المالك\n"
                f"رقم الطلب: `{req_id}`\n"
                f"تاريخ الطلب: {existing.get('created_at', '—')}"
            )
            st.info("💡 سيتم إعلامك عند الموافقة. يمكنك أيضاً التواصل مباشرة مع المشرف")

        elif status == "rejected":
            reason = existing.get("rejection_reason") or "غير محدد"
            _voice("pdf_rejected", "تم رفض طلبك")
            st.error(f"❌ تم رفض طلبك\nالسبب: {reason}")
            if pdf_bytes and st.button(
                "🔄 إعادة طلب الموافقة",
                use_container_width=True, key=f"pdf_req_retry_{key_suffix}",
            ):
                rid = create_pdf_request(
                    resolved_user, user_role, pdf_bytes, clean_title, doc_context
                )
                if rid.startswith("REQ_"):
                    st.success(f"✅ تم إرسال طلب جديد: {rid}")
                    st.rerun()
                else:
                    st.error(f"❌ {_PDF_ERRORS_AR_SHORT.get(rid, rid)}")
    else:
        _voice("pdf_no_request", "تحميل PDF يتطلب موافقة المالك")
        st.info("🔒 تحميل PDF يتطلب موافقة المالك\nاضغط على الزر لطلب الموافقة")
        if pdf_bytes and st.button(
            "📤 طلب موافقة على تحميل PDF", type="primary",
            use_container_width=True, key=f"pdf_req_new_{key_suffix}",
        ):
            rid = create_pdf_request(
                resolved_user, user_role, pdf_bytes, clean_title, doc_context
            )
            if rid.startswith("REQ_"):
                st.success(f"✅ تم إرسال الطلب: {rid}\nسيتم المراجعة قريباً")
                st.rerun()
            else:
                st.error(f"❌ {_PDF_ERRORS_AR_SHORT.get(rid, rid)}")

    st.markdown("---")
    render_consultation_buttons(key_suffix)


def render_pdf_requests_admin():
    """إدارة طلبات الموافقة — للمالك فقط + توجيه صوتي عند الدخول وعند كل إجراء."""
    _vh = _get_global("voice_hook", None)

    def _voice(step, text=""):
        if callable(_vh):
            try:
                _vh(step, text)
            except Exception:
                pass

    st.markdown('<div class="section-title">📋 إدارة طلبات PDF</div>',
                unsafe_allow_html=True)

    data = _load_pdf_requests()
    requests = data.get("requests", [])

    pending = [r for r in requests if r.get("status") == "pending"]
    approved = [r for r in requests if r.get("status") == "approved"]
    rejected = [r for r in requests if r.get("status") == "rejected"]

    # 🆕 صوت عند الدخول + عند تغيّر عدد الطلبات المعلّقة
    enter_key = "_admin_pdf_entered"
    count_key = "_admin_pdf_pending_count"
    if not st.session_state.get(enter_key):
        st.session_state[enter_key] = True
        _voice("admin_panel_open",
               f"لوحة إدارة طلبات PDF. يوجد {len(pending)} طلب معلق")
    elif st.session_state.get(count_key) != len(pending):
        _voice("admin_pending_changed",
               f"تحديث: عدد الطلبات المعلقة الآن {len(pending)}")
    st.session_state[count_key] = len(pending)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("📊 الإجمالي", len(requests))
    c2.metric("⏳ قيد المراجعة", len(pending))
    c3.metric("✅ موافق عليها", len(approved))
    c4.metric("❌ مرفوضة", len(rejected))

    st.markdown("---")
    tab1, tab2, tab3 = st.tabs([
        f"⏳ قيد المراجعة ({len(pending)})",
        f"✅ موافق عليها ({len(approved)})",
        f"❌ مرفوضة ({len(rejected)})",
    ])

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
                            st.markdown(
                                f"- {_safe_sanitize(k, 50)}: {_safe_sanitize(v, 100)}"
                            )

                    pdf_preview = _read_pdf_bytes(req_id)
                    if pdf_preview:
                        st.download_button(
                            "👁️ معاينة PDF", pdf_preview,
                            file_name=f"{req_id}_preview.pdf",
                            mime="application/pdf",
                            use_container_width=True, key=f"preview_{req_id}",
                        )
                    else:
                        st.caption("⚠️ ملف المعاينة غير موجود على القرص")

                    ac1, ac2 = st.columns(2)
                    with ac1:
                        if st.button(
                            "✅ موافقة", type="primary",
                            use_container_width=True, key=f"approve_{req_id}",
                        ):
                            if approve_pdf_request(req_id):
                                st.success("✅ تمت الموافقة")
                                st.rerun()
                    with ac2:
                        if st.button(
                            "❌ رفض",
                            use_container_width=True, key=f"reject_{req_id}",
                        ):
                            st.session_state[f"show_reject_{req_id}"] = True

                    if st.session_state.get(f"show_reject_{req_id}"):
                        reason = st.text_input(
                            "سبب الرفض:", key=f"reject_reason_{req_id}"
                        )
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
                st.markdown(
                    f"✅ **{req['doc_title']}** — {req['user_name']} "
                    f"({req['created_at']})"
                )

    with tab3:
        if not rejected:
            st.info("💡 لا توجد طلبات مرفوضة")
        else:
            for req in reversed(rejected[-30:]):
                st.markdown(
                    f"❌ **{req['doc_title']}** — {req['user_name']} "
                    f"({req['created_at']})"
                )
                if req.get("rejection_reason"):
                    st.caption(f"السبب: {req['rejection_reason']}")


# ═══════════════════════════════════════════════════════════════════════
# ✅ v11.11.1 — الفيديو التعريفي (مصحّح)
# ═══════════════════════════════════════════════════════════════════════


def get_intro_video_path() -> Optional[str]:
    for p in ["intro_video.mp4", "intro.mp4", "تعريفي.mp4",
              "tutorial.mp4", "video/intro.mp4"]:
        if os.path.exists(p):
            return p
    return None


def render_welcome_with_video() -> bool:
    _vh = _get_global("voice_hook", None)

    def _voice(step, text=""):
        if callable(_vh):
            try:
                _vh(step, text)
            except Exception:
                pass

    if "video_watched" not in st.session_state:
        st.session_state["video_watched"] = False

    if st.session_state["video_watched"]:
        return False

    # 🆕 صوت عند عرض الفيديو
    _voice("welcome_video_shown", "مرحبا بك في تاور نولجي. شاهد الفيديو التعريفي")

    video_path = get_intro_video_path()

    st.markdown("""
    <div style="background: linear-gradient(135deg, #e8f5e9, #c8e6c9);
                padding: 20px; border-radius: 16px;
                border: 3px solid #2e7d32; margin: 20px 0;
                direction: rtl; text-align: right;">
        <h3 style="color:#1b5e20; margin: 0 0 10px 0;">🎬 مرحباً بك في تاور نولجي</h3>
        <p style="color:#555; margin: 0;">شاهد الفيديو التعريفي لفهم كيفية استخدام المنصة</p>
    </div>
    """, unsafe_allow_html=True)

    if video_path:
        try:
            st.video(video_path)
        except Exception as e:
            st.warning(f"⚠️ تعذر تشغيل الفيديو: {e}")
    else:
        st.info("📹 ضع ملف `intro_video.mp4` في مجلد التطبيق ليظهر تلقائياً")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ شاهدت الفيديو — متابعة", type="primary",
                     use_container_width=True, key="video_continue"):
            st.session_state["video_watched"] = True
            _voice("video_continue", "متابعة بعد مشاهدة الفيديو")
            st.rerun()
    with col2:
        if st.button("⏭️ تخطي", use_container_width=True, key="video_skip"):
            st.session_state["video_watched"] = True
            _voice("video_skip", "تم تخطي الفيديو")
            st.rerun()

    return True


# ═══ الصور الحقيقية (بدون تغيير — تعمل بشكل صحيح) ═══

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
    return _load_first_existing_b64(("24027.jpg", "owner.jpg", "owner.png", "14686.jpg"))


img_base64 = get_img_b64(_get_global("PHOTO_OPTIONS", ()))
owner_b64 = get_owner_photo()
# ═══════════════════════════════════════════════════════════════════════
# مربط الخيول + الحظائر — v11.11.1 (مصحّح)
# ═══════════════════════════════════════════════════════════════════════ 
import html   # ✅ إصلاح: كان محذوفًا خطأً في تصحيح سابق
HORSE_STALL_SCIENCE = {
    "box_standard": {
        "width": 3.5, "length": 3.5, "area": 12.25,
        "name_ar": "مربط صندوقي قياسي", "usage": "حصان 500-600 كجم",
    },
    "box_large": {
        "width": 4.0, "length": 4.0, "area": 16.0,
        "name_ar": "مربط كبير", "usage": "حصان >600",
    },
    "box_foaling": {
        "width": 4.0, "length": 5.0, "area": 20.0,
        "name_ar": "مربط ولادة", "usage": "فرس حامل",
    },
    "box_pony": {
        "width": 3.0, "length": 3.0, "area": 9.0,
        "name_ar": "مربط بوني", "usage": "بوني",
    },
}

HORSE_BARN_SCIENCE = {
    "aisle_width_m": 3.5, "ceiling_height_m": 4.0, "wall_height_m": 3.5,
    "door_width_m": 1.3, "door_height_m": 2.4,
    "front_partition_m": 1.5, "side_partition_m": 2.0, "bedding_cm": 20,
    "ach_winter": 5, "ach_summer": 25, "fresh_air_m3h_per_horse": 30,
    "window_area_pct": 0.10,
    "service_room_m2": 25, "tack_room_m2": 12,
    "wash_bay_m2": 16, "hay_storage_m2": 20,
}


def calculate_horse_barn_scientific(
    num_horses: int, stall_type: str = "box_standard", include_service: bool = True
) -> Dict:
    _vh = _get_global("voice_hook", None)
    _al = _get_global("audit_log", None)

    def _voice(step, text=""):
        if callable(_vh):
            try:
                _vh(step, text)
            except Exception:
                pass

    try:
        num_horses = max(1, int(num_horses or 1))
        if stall_type not in HORSE_STALL_SCIENCE:
            stall_type = "box_standard"
        stall = HORSE_STALL_SCIENCE[stall_type]
        sci = HORSE_BARN_SCIENCE

        _voice("horse_barn_start",
               f"بدء حساب مربط خيول علمي لعدد {num_horses}")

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
            (sci["service_room_m2"] + sci["tack_room_m2"]
             + sci["wash_bay_m2"] + sci["hay_storage_m2"])
            if include_service else 0.0
        )
        total_area = building_width * building_length + service_area
        building_volume = building_width * building_length * sci["ceiling_height_m"]

        vent_summer = building_volume * sci["ach_summer"]
        vent_winter = building_volume * sci["ach_winter"]
        vent_summer_cfm = vent_summer * 35.3147 / 60.0
        vent_winter_cfm = vent_winter * 35.3147 / 60.0
        tunnel_fans = max(1, int(np.ceil(vent_summer_cfm / 20000.0)))
        side_fans = max(1, int(np.ceil(vent_winter_cfm / 8000.0)))

        wall_area = (2 * building_length * sci["wall_height_m"]
                     + 2 * building_width * sci["wall_height_m"])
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
            cost_structure + cost_roof + cost_stalls + cost_aisle_floor
            + cost_service + cost_ventilation + cost_lighting + cost_windows, 0,
        )

        _voice("horse_barn_done",
               f"تم حساب المربط. مساحة {total_area:.0f} متر مربع، "
               f"تكلفة {cost_total:.0f} دولار")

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
    except Exception as e:
        if callable(_al):
            try:
                _al("HORSE_BARN_FAIL", str(e))
            except Exception:
                pass
        _voice("horse_barn_fail", "فشل حساب مربط الخيول")
        return {}


BARN_DESIGN_STANDARDS = {
    "دواجن_لاحم": {
        "name_ar": "دواجن لاحم", "area_per_head": 0.10,
        "feeder_cm_per_head": 5.0, "drinker_cm_per_head": 2.5,
        "height_m": 2.8, "width_m": 12.0,
        "ach_summer": 60, "ach_winter": 8, "vent_open_ratio": 0.20,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "خطية", "drinker_type": "حلمات",
        "aisle_m": 1.2, "central_aisle": True,
        "structure_type": "هيكل معدني", "roof_material": "ساندوتش",
        "wall_material": "ستائر", "floor_material": "خرسانة",
        "insulation_thickness_cm": 5.0, "ventilation_type": "نفق",
        "tunnel_fan_cfm": 12000, "tunnel_fan_hp": 1.5, "tunnel_fan_diameter_cm": 90,
        "side_fan_cfm": 5000, "side_fan_hp": 0.75,
        "cooling_pad_enabled": True, "cooling_pad_m2_per_1000cfm": 0.5,
        "lighting_lux": 30, "light_hours": 18, "water_per_head_L": 0.25,
    },
    "أبقار": {
        "name_ar": "أبقار", "area_per_head": 5.0,
        "feeder_cm_per_head": 70.0, "drinker_cm_per_head": 6.0,
        "height_m": 4.5, "width_m": 15.0,
        "ach_summer": 25, "ach_winter": 4, "vent_open_ratio": 0.35,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "وسطية", "drinker_type": "حوض",
        "aisle_m": 3.5, "central_aisle": True,
        "structure_type": "هيكل معدني ثقيل", "roof_material": "صاج",
        "wall_material": "شبك", "floor_material": "خرسانة",
        "insulation_thickness_cm": 3.0, "ventilation_type": "تقطيعي",
        "tunnel_fan_cfm": 20000, "tunnel_fan_hp": 2.0, "tunnel_fan_diameter_cm": 120,
        "side_fan_cfm": 8000, "side_fan_hp": 1.0,
        "cooling_pad_enabled": False, "cooling_pad_m2_per_1000cfm": 0.4,
        "lighting_lux": 200, "light_hours": 16, "water_per_head_L": 80,
    },
    "أغنام": {
        "name_ar": "أغنام", "area_per_head": 1.5,
        "feeder_cm_per_head": 35.0, "drinker_cm_per_head": 4.0,
        "height_m": 3.5, "width_m": 10.0,
        "ach_summer": 30, "ach_winter": 5, "vent_open_ratio": 0.30,
        "roof_type": "gable", "slope_pct": 25.0,
        "feeder_type": "خرسانية", "drinker_type": "حوض",
        "aisle_m": 2.0, "central_aisle": True,
        "structure_type": "هيكل معدني", "roof_material": "صاج",
        "wall_material": "شبك", "floor_material": "خرسانة",
        "insulation_thickness_cm": 2.5, "ventilation_type": "طبيعي",
        "tunnel_fan_cfm": 14000, "tunnel_fan_hp": 1.5, "tunnel_fan_diameter_cm": 90,
        "side_fan_cfm": 6000, "side_fan_hp": 1.0,
        "cooling_pad_enabled": False, "cooling_pad_m2_per_1000cfm": 0.3,
        "lighting_lux": 100, "light_hours": 14, "water_per_head_L": 6,
    },
    "إبل": {
        "name_ar": "إبل", "area_per_head": 10.0,
        "feeder_cm_per_head": 100.0, "drinker_cm_per_head": 8.0,
        "height_m": 4.5, "width_m": 15.0,
        "ach_summer": 20, "ach_winter": 4, "vent_open_ratio": 0.40,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "مرتفعة", "drinker_type": "حوض كبير",
        "aisle_m": 4.0, "central_aisle": True,
        "structure_type": "هيكل ثقيل", "roof_material": "صاج",
        "wall_material": "شبك", "floor_material": "رمل",
        "insulation_thickness_cm": 3.0, "ventilation_type": "طبيعي",
        "tunnel_fan_cfm": 20000, "tunnel_fan_hp": 2.0, "tunnel_fan_diameter_cm": 120,
        "side_fan_cfm": 8000, "side_fan_hp": 1.0,
        "cooling_pad_enabled": True, "cooling_pad_m2_per_1000cfm": 0.4,
        "lighting_lux": 100, "light_hours": 12, "water_per_head_L": 50,
    },
    "سمان": {
        "name_ar": "سمان", "area_per_head": 0.025,
        "feeder_cm_per_head": 2.0, "drinker_cm_per_head": 1.0,
        "height_m": 2.0, "width_m": 6.0,
        "ach_summer": 50, "ach_winter": 8, "vent_open_ratio": 0.25,
        "roof_type": "mono", "slope_pct": 15.0,
        "feeder_type": "خطية", "drinker_type": "حلمات",
        "aisle_m": 0.8, "central_aisle": False,
        "structure_type": "خفيف", "roof_material": "ساندوبانل",
        "wall_material": "شبك", "floor_material": "بطاريات",
        "insulation_thickness_cm": 4.0, "ventilation_type": "نفق",
        "tunnel_fan_cfm": 10000, "tunnel_fan_hp": 1.0, "tunnel_fan_diameter_cm": 60,
        "side_fan_cfm": 4000, "side_fan_hp": 0.75,
        "cooling_pad_enabled": True, "cooling_pad_m2_per_1000cfm": 0.5,
        "lighting_lux": 20, "light_hours": 16, "water_per_head_L": 0.06,
    },
    "أرانب": {
        "name_ar": "أرانب", "area_per_head": 0.30,
        "feeder_cm_per_head": 8.0, "drinker_cm_per_head": 2.0,
        "height_m": 2.5, "width_m": 8.0,
        "ach_summer": 40, "ach_winter": 6, "vent_open_ratio": 0.25,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "معدنية", "drinker_type": "نبل",
        "aisle_m": 1.2, "central_aisle": True,
        "structure_type": "خفيف", "roof_material": "ساندوتش",
        "wall_material": "شبك", "floor_material": "بطاريات",
        "insulation_thickness_cm": 3.0, "ventilation_type": "نفق",
        "tunnel_fan_cfm": 8000, "tunnel_fan_hp": 0.75, "tunnel_fan_diameter_cm": 60,
        "side_fan_cfm": 3000, "side_fan_hp": 0.5,
        "cooling_pad_enabled": True, "cooling_pad_m2_per_1000cfm": 0.4,
        "lighting_lux": 30, "light_hours": 16, "water_per_head_L": 0.35,
    },
}


def calculate_barn_dimensions(key: str, count: int, barn_system: str = "أرضي مفتوح") -> Optional[Dict]:
    _vh = _get_global("voice_hook", None)
    _al = _get_global("audit_log", None)

    def _voice(step, text=""):
        if callable(_vh):
            try:
                _vh(step, text)
            except Exception:
                pass

    std = BARN_DESIGN_STANDARDS.get(key)
    if not std:
        if callable(_al):
            try:
                _al("BARN_STD_MISSING", str(key))
            except Exception:
                pass
        _voice("barn_std_missing", f"لا يوجد معيار لـ {key}")
        return None

    _voice("barn_calc_start", f"بدء حساب حظيرة {std.get('name_ar', key)}")

    try:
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
        tunnel_fans = max(
            1, int(np.ceil(vent_summer_cfm / max(float(std.get("tunnel_fan_cfm", 12000.0)), 1.0)))
        )
        side_fans = max(
            1, int(np.ceil(vent_winter_cfm / max(float(std.get("side_fan_cfm", 5000.0)), 1.0)))
        )

        cooling_pad = 0.0
        if std.get("cooling_pad_enabled", False):
            cooling_pad = round(
                vent_summer_cfm * float(std.get("cooling_pad_m2_per_1000cfm", 0.4)) / 1000.0, 2
            )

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
            cost_structure + cost_roof + cost_walls + cost_floor
            + cost_fans + cost_cooling + cost_lighting + cost_feeders + cost_drinkers, 0,
        )

        _voice("barn_calc_done",
               f"تم حساب الحظيرة. مساحة {area:.0f} متر مربع، "
               f"تكلفة {cost_total:.0f} دولار")

        return {
            "standard": std, "barn_system": barn_system, "count": count,
            "total_area_m2": round(area, 2),
            "length_m": round(length, 2), "width_m": round(width, 2),
            "height_m": round(height, 2), "ridge_height_m": round(ridge, 2),
            "volume_m3": round(volume, 1),
            "roof_type": std["roof_type"], "slope_pct": std["slope_pct"],
            "roof_area_m2": round(roof_area, 2), "wall_area_m2": round(wall_area, 2),
            "feeders_count": feeders, "drinkers_count": drinkers,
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
    except Exception as e:
        if callable(_al):
            try:
                _al("BARN_CALC_FAIL", f"{key}: {e}")
            except Exception:
                pass
        _voice("barn_calc_fail", f"فشل حساب حظيرة {key}")
        return None


def create_barn_3d_figure(dims: Dict):
    """3D مع إسطبلات خيول محسّنة."""
    if not PLOTLY_AVAILABLE or not isinstance(dims, dict):
        return None

    _vh = _get_global("voice_hook", None)
    if callable(_vh):
        try:
            _vh("barn_3d_start", "رسم الحظيرة ثلاثي الأبعاد")
        except Exception:
            pass

    try:
        std = dims.get("standard") or {"name_ar": "حظيرة"}
        L = max(float(dims.get("length_m", 10.0) or 10.0), 1.0)
        W = max(float(dims.get("width_m", 8.0) or 8.0), 1.0)
        H = max(float(dims.get("height_m", 3.0) or 3.0), 1.0)
        RH = max(float(dims.get("ridge_height_m", H + 1.0) or H + 1.0), H)
        max_dim = max(L, W, RH, 1.0)
        ax_x, ax_y, ax_z = L / max_dim, W / max_dim, max(RH / max_dim, 0.15)

        fig = go.Figure()

        fig.add_trace(go.Mesh3d(
            x=[0, L, L, 0], y=[0, 0, W, W], z=[0, 0, 0, 0],
            i=[0, 0], j=[1, 2], k=[2, 3],
            color="#d7ccc8", opacity=0.7, name="الأرضية", hoverinfo="skip",
        ))

        for xp in [0, L]:
            fig.add_trace(go.Mesh3d(
                x=[xp] * 4, y=[0, W, W, 0], z=[0, 0, H, H],
                i=[0, 0], j=[1, 2], k=[2, 3],
                color="#a1887f", opacity=0.3, showlegend=False, hoverinfo="skip",
            ))
        for yp in [0, W]:
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[yp] * 4, z=[0, 0, H, H],
                i=[0, 0], j=[1, 2], k=[2, 3],
                color="#a1887f", opacity=0.3, showlegend=False, hoverinfo="skip",
            ))

        if dims.get("roof_type") == "gable":
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[0, 0, W / 2, W / 2], z=[H, H, RH, RH],
                i=[0, 0], j=[1, 2], k=[2, 3],
                color="#8d6e63", opacity=0.55, name="السقف", hoverinfo="skip",
            ))
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[W / 2, W / 2, W, W], z=[RH, RH, H, H],
                i=[0, 0], j=[1, 2], k=[2, 3],
                color="#8d6e63", opacity=0.55, showlegend=False, hoverinfo="skip",
            ))

        fan_count = int(dims.get("tunnel_fans_count", 0) or 0)
        for i in range(min(fan_count, 20)):
            xc = L - 0.05
            yc = (i + 0.5) * (W / max(fan_count, 1))
            fig.add_trace(go.Scatter3d(
                x=[xc], y=[yc], z=[H * 0.5],
                mode="markers+text",
                marker=dict(size=15, color="#1976d2", symbol="circle"),
                text=[f"م{i+1}"], textposition="middle center",
                textfont=dict(size=8, color="white"),
                name="مروحة" if i == 0 else None,
                showlegend=(i == 0),
            ))

        side_count = int(dims.get("side_fans_count", 0) or 0)
        for i in range(min(side_count, 20)):
            xc = (i + 0.5) * (L / max(side_count, 1))
            fig.add_trace(go.Scatter3d(
                x=[xc], y=[0.1], z=[H * 0.7],
                mode="markers",
                marker=dict(size=10, color="#00897b", symbol="diamond"),
                name="مروحة جانبية" if i == 0 else None,
                showlegend=(i == 0),
            ))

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
            fig.add_trace(go.Mesh3d(
                x=xv, y=yv, z=zv, i=ii, j=ji, k=ki,
                color="#ff8f00", opacity=0.9,
                name="معلف" if idx == 0 else None,
                showlegend=(idx == 0), hoverinfo="skip",
            ))

        nd = int(dims.get("drinkers_count", 0) or 0)
        for i in range(min(nd, 20)):
            xc = (i + 0.5) * (L / max(nd, 1))
            yc = W - aisle - 0.5 if dims.get("central_aisle", True) else W - 1.5
            fig.add_trace(go.Scatter3d(
                x=[xc], y=[min(max(yc, 0.2), W - 0.2)], z=[0.4],
                mode="markers+text",
                marker=dict(size=10, color="#1976d2", symbol="diamond"),
                text=[f"م{i+1}"], textposition="top center",
                textfont=dict(size=8, color="#0d47a1"),
                name="سقاية" if i == 0 else None,
                showlegend=(i == 0),
            ))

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
                fig.add_trace(go.Scatter3d(
                    x=ax_, y=ay_, z=az_, mode="markers",
                    marker=dict(size=2.5, color="#1b5e20", opacity=0.7),
                    name=f"حيوانات ({count})",
                ))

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

                    fig.add_trace(go.Mesh3d(
                        x=[x_offset, x_offset + 0.5, x_offset + 0.5, x_offset],
                        y=[y_front] * 4, z=[0, 0, wall_h, wall_h],
                        i=[0, 0], j=[1, 2], k=[2, 3],
                        color="#8d6e63", opacity=0.6,
                        showlegend=False, hoverinfo="skip",
                    ))
                    fig.add_trace(go.Mesh3d(
                        x=[x_offset + stall_w - 0.5, x_offset + stall_w,
                           x_offset + stall_w, x_offset + stall_w - 0.5],
                        y=[y_front] * 4, z=[0, 0, wall_h, wall_h],
                        i=[0, 0], j=[1, 2], k=[2, 3],
                        color="#8d6e63", opacity=0.6,
                        showlegend=False, hoverinfo="skip",
                    ))
                    fig.add_trace(go.Mesh3d(
                        x=[x_offset, x_offset + stall_w, x_offset + stall_w, x_offset],
                        y=[y_front] * 4, z=[H * 0.6, H * 0.6, wall_h, wall_h],
                        i=[0, 0], j=[1, 2], k=[2, 3],
                        color="#8d6e63", opacity=0.5,
                        showlegend=False, hoverinfo="skip",
                    ))
                    x_right = x_offset + stall_w
                    fig.add_trace(go.Mesh3d(
                        x=[x_right] * 4,
                        y=[y_offset, y_offset + stall_l, y_offset + stall_l, y_offset],
                        z=[0, 0, wall_h, wall_h], i=[0, 0], j=[1, 2], k=[2, 3],
                        color="#6d4c41", opacity=0.55,
                        showlegend=False, hoverinfo="skip",
                    ))
                    y_back = y_offset + stall_l if row == 0 else y_offset
                    fig.add_trace(go.Mesh3d(
                        x=[x_offset, x_offset + stall_w, x_offset + stall_w, x_offset],
                        y=[y_back] * 4, z=[0, 0, wall_h, wall_h],
                        i=[0, 0], j=[1, 2], k=[2, 3],
                        color="#6d4c41", opacity=0.55,
                        showlegend=False, hoverinfo="skip",
                    ))
                    fig.add_trace(go.Mesh3d(
                        x=[x_offset, x_offset + stall_w, x_offset + stall_w, x_offset],
                        y=[y_offset, y_offset, y_offset + stall_l, y_offset + stall_l],
                        z=[0.05, 0.05, 0.05, 0.05], i=[0, 0], j=[1, 2], k=[2, 3],
                        color="#ffd54f", opacity=0.5,
                        showlegend=False, hoverinfo="skip",
                    ))
                    horse_cx = x_offset + stall_w / 2.0
                    horse_cy = y_offset + stall_l / 2.0
                    fig.add_trace(go.Scatter3d(
                        x=[horse_cx], y=[horse_cy], z=[0.7],
                        mode="markers",
                        marker=dict(size=22, color="#5d4037", symbol="square",
                                    line=dict(color="#3e2723", width=2)),
                        name="حصان" if row == 0 and col == 0 else None,
                        showlegend=(row == 0 and col == 0),
                        hovertemplate=f"حصان {stall_num}<extra></extra>",
                    ))
                    fig.add_trace(go.Scatter3d(
                        x=[horse_cx + 0.3], y=[horse_cy], z=[1.0],
                        mode="markers",
                        marker=dict(size=12, color="#4e342e", symbol="circle"),
                        showlegend=False, hoverinfo="skip",
                    ))
                    feed_x = x_offset + stall_w * 0.3
                    y_feed_1 = y_back - 0.2 if row == 0 else y_back + 0.2
                    y_feed_2 = y_back - 0.5 if row == 0 else y_back + 0.5
                    fig.add_trace(go.Mesh3d(
                        x=[feed_x, feed_x + 0.4, feed_x + 0.4, feed_x],
                        y=[y_feed_1, y_feed_1, y_feed_2, y_feed_2],
                        z=[0, 0, 0.5, 0.5], i=[0, 0], j=[1, 2], k=[2, 3],
                        color="#66bb6a", opacity=0.85,
                        showlegend=False, hoverinfo="skip",
                    ))
                    water_x = x_offset + stall_w * 0.7
                    fig.add_trace(go.Scatter3d(
                        x=[water_x],
                        y=[y_back - 0.3 if row == 0 else y_back + 0.3],
                        z=[0.3], mode="markers",
                        marker=dict(size=12, color="#1976d2", symbol="circle",
                                    line=dict(color="#0d47a1", width=1.5)),
                        showlegend=False, hoverinfo="skip",
                    ))
                    fig.add_trace(go.Scatter3d(
                        x=[x_offset + stall_w / 2.0], y=[y_front], z=[wall_h + 0.3],
                        mode="text", text=[f"🐎 {stall_num}"],
                        textfont=dict(size=11, color="#c62828"),
                        showlegend=False,
                    ))

        fig.update_layout(
            title=dict(
                text=f"🏗️ {std.get('name_ar', 'حظيرة')} — {count} | {L:.1f}×{W:.1f}×{RH:.1f} م",
                font=dict(size=13, color="#1b5e20"), x=0.5,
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

        if callable(_vh):
            try:
                _vh("barn_3d_done", "تم رسم الحظيرة ثلاثية الأبعاد")
            except Exception:
                pass
        return fig
    except Exception as e:
        _al = _get_global("audit_log", None)
        if callable(_al):
            try:
                _al("BARN_3D_FAIL", str(e))
            except Exception:
                pass
        if callable(_vh):
            try:
                _vh("barn_3d_fail", "فشل رسم الحظيرة")
            except Exception:
                pass
        return None


def generate_barn_pdf_report(dims: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE or not isinstance(dims, dict):
        return None

    _vh = _get_global("voice_hook", None)
    _al = _get_global("audit_log", None)

    def _voice(step, text=""):
        if callable(_vh):
            try:
                _vh(step, text)
            except Exception:
                pass

    _voice("barn_pdf_start", "بدء توليد تقرير الحظيرة")

    try:
        font_name = _get_font_name()
        supervisor = _get_global("SUPERVISOR", "عبدالقادر إسماعيل تاور")
        supervisor_title = _get_global(
            "SUPERVISOR_TITLE", "اختصاصي إنتاج حيواني وتغذية الحيوان"
        )

        buffer = io.BytesIO()
        doc = SimpleDocTemplate(
            buffer, pagesize=A4,
            rightMargin=40, leftMargin=40,
            topMargin=115, bottomMargin=145,
        )
        story = []

        def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(
                _safe_ar(text),
                ParagraphStyle(
                    "barn_p", fontName=font_name, fontSize=size,
                    alignment=align, textColor=HexColor(color),
                    spaceAfter=6, leading=size * 1.6,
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
                [_safe_ar("الصفوف"), _safe_ar(
                    f"{dims.get('rows_count', 1)} صف × {dims.get('stalls_per_row', 1)}"
                )],
                [_safe_ar("المساحة"), _safe_ar(f"{dims.get('total_area_m2', 0)} م²")],
                [_safe_ar("التكلفة التقديرية"),
                 f"${float(dims.get('cost_total_usd') or 0.0):,.0f}"],
                [_safe_ar("المرجع"), _safe_ar(dims.get("reference", "—"))],
            ]
        else:
            info = [
                [_safe_ar("الحيوان"), _safe_ar(std.get("name_ar", "—"))],
                [_safe_ar("العدد"), _safe_ar(str(dims.get("count", "—")))],
                [_safe_ar("المساحة"), _safe_ar(f"{dims.get('total_area_m2', 0)} م²")],
                [_safe_ar("التكلفة التقديرية"),
                 f"${float(dims.get('cost_total_usd') or 0.0):,.0f}"],
            ]

        t = Table(info, colWidths=[160, 330])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), HexColor("#e8f5e9")),
            ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")),
            ("INNERGRID", (0, 0), (-1, -1), 0.6, HexColor("#c8e6c9")),
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(t)
        story.append(Spacer(1, 12))

        chart_to_png = _get_global("chart_fig_to_png_bytes", None)
        if callable(chart_to_png):
            try:
                _voice("barn_pdf_3d", "رسم الحظيرة ثلاثية الأبعاد للتقرير")
                barn_fig = create_barn_3d_figure(dims)
                png_bytes = chart_to_png(barn_fig) if barn_fig is not None else None
                if png_bytes:
                    story.append(RLImage(io.BytesIO(png_bytes), width=460, height=260))
                    story.append(Spacer(1, 10))
            except Exception:
                pass

        _append_pdf_stamp_and_photo_block(
            story, font_name, supervisor, supervisor_title,
            stamp_title="حظيرة معتمدة",
        )

        # ✅ إصلاح #2: تقسيم barn_key إلى (animal, production) للرجوع الصحيح
        # مثال: "خيول_مربط" → ("خيول", "مربط") → key = "خيول_مربط" ✓
        # بينما قبل: "خيول_مربط" + "عام" → key = "خيول_مربط_عام" → fallback خاطئ
        _pdf_gen = _get_global("pdf_gen", None)
        if _pdf_gen is not None and hasattr(_pdf_gen, "_add_references_page"):
            barn_key = dims.get("barn_key") or "أبقار"
            if "_" in str(barn_key):
                animal_ref, prod_ref = str(barn_key).split("_", 1)
            else:
                animal_ref = str(barn_key)
                prod_ref = "عام"
            _pdf_gen._add_references_page(story, animal_ref, prod_ref)

        # ✅ إصلاح #5: بناء المستند مع أو بدون onPage حسب توفّر pdf_gen
        build_kwargs = {}
        if _pdf_gen is not None and hasattr(_pdf_gen, "_draw_page"):
            build_kwargs["onFirstPage"] = _pdf_gen._draw_page
            build_kwargs["onLaterPages"] = _pdf_gen._draw_page

        doc.build(story, **build_kwargs)
        buffer.seek(0)

        _voice("barn_pdf_done", "تم توليد تقرير الحظيرة")
        return buffer.getvalue()

    except Exception as e:
        if callable(_al):
            try:
                _al("BARN_PDF_FAIL", str(e))
            except Exception:
                pass
        _voice("barn_pdf_fail", "فشل توليد تقرير الحظيرة")
        return None


# ═══════════════════════════════════════════════════════════════════════
# 🛠️ مساعدات إضافية (مسماة بوضوح لتجنّب التضارب)
# ═══════════════════════════════════════════════════════════════════════
# ✅ إصلاح #4: تمّ حذف الاستيرادات المكررة (كلها مستوردة في الأجزاء السابقة).
#              لم يعد هناك أي import في هذا الملف.
#
# ⚠️ ملاحظة: `_g` دالة جديدة لكنها مطابقة لـ `_get_global` الموجودة سابقًا.
#           أبقيتُها كـ alias للتوافقية مع أي كود يستدعيها.


def _g(name: str, default=None):
    """اختصار لـ _get_global — يُستخدَم داخليًا إن أردت اختصارًا."""
    return _get_global(name, default)


def _call_if_exists(name: str, *args, default=None, **kwargs):
    """استدعاء دالة ديناميكيًا بأمان إن وُجدت."""
    fn = globals().get(name)
    if callable(fn):
        return fn(*args, **kwargs)
    return default


# ✅ إصلاح #7: fallback لـ use_container_width في Streamlit القديم
def _render_chart_image(chart_obj, caption: str = ""):
    if not chart_obj:
        return
    try:
        data = chart_obj.getvalue() if hasattr(chart_obj, "getvalue") else chart_obj
        if not data:
            return
        try:
            st.image(data, caption=caption, use_container_width=True)
        except TypeError:
            try:
                st.image(data, caption=caption, width="stretch")
            except TypeError:
                st.image(data, caption=caption)
    except Exception:
        pass
        # ═══════════════════════════════════════════════════════════════════════
# الجلسة — v11.11.1 (مصحّح)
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

# ✅ إصلاح #2: fallback لـ time إذا لم يكن _time متاحًا
_time_mod = globals().get("_time")
if _time_mod is None:
    import time as _time_mod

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
    "last_activity": _time_mod.time(),
    "show_new_room": False,
    "shared_comments": f"• مرحباً في {_APP_NAME}\n• {_DUA_SHORT}\n",
    "last_ocr_result": None,
    "last_ocr_nutrients": None,
    "invoices": [],
    "video_watched": False,
}

# ✅ إصلاح #1: صوت ترحيب مرة واحدة فقط عند بدء الجلسة الحقيقية
_vh_session = _g("voice_hook", None)
_al_session = _g("audit_log", None)

_is_new_session = not st.session_state.get("_session_voice_announced", False)
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

if _is_new_session:
    st.session_state["_session_voice_announced"] = True
    if callable(_al_session):
        try:
            _al_session("SESSION_START", f"app={_APP_NAME}")
        except Exception:
            pass
    if callable(_vh_session):
        try:
            _vh_session("session_start",
                        f"مرحباً بك في {_APP_NAME}. {_SUPERVISOR_TITLE}")
        except Exception:
            pass

# ✅ إصلاح #5: تهيئة المخزون مرة واحدة فقط
big_feeds_lib = _g("BIG_FEEDS_LIBRARY", {})
_inventory_needs_init = (
    not st.session_state.get("_inventory_initialized", False)
    and not st.session_state["inventory"]
    and isinstance(big_feeds_lib, dict)
)

if _inventory_needs_init:
    _inv_count = 0
    for cat in big_feeds_lib.values():
        if isinstance(cat, dict):
            for ing in cat:
                st.session_state["inventory"][ing] = {
                    "quantity": 25.0,
                    "min_threshold": 5.0,
                    "unit": "طن",
                }
                _inv_count += 1
    st.session_state["_inventory_initialized"] = True
    if callable(_vh_session):
        try:
            _vh_session("inventory_ready",
                        f"تم تجهيز مخزون افتراضي لـ {_inv_count} مادة")
        except Exception:
            pass


def build_whatsapp_link(formula: Dict, animal: str, quality: float, cost: float) -> str:
    formula = formula or {}
    body = f"🌾 *{_APP_NAME}*\n\n"
    body += (
        f"🐾 {animal or '—'}\n"
        f"⭐ {float(quality or 0.0):.1f}%\n"
        f"💰 ${float(cost or 0.0):.2f}/طن\n\n"
    )
    for ing, pct in formula.items():
        body += f"• {ing}: {float(pct or 0.0):.2f}%\n"
    body += f"\n📱 {_SUPERVISOR}"
    num = "".join(ch for ch in str(_WHATSAPP_NUMBER or "") if ch.isdigit())
    return f"https://wa.me/{num}?text={urllib.parse.quote(body)}"


def build_email_link(formula: Dict, animal: str, quality: float, cost: float) -> str:
    formula = formula or {}
    body = (
        f"تركيبة {animal or '—'}\n"
        f"الجودة: {float(quality or 0.0):.1f}%\n"
        f"التكلفة: ${float(cost or 0.0):.2f}/طن\n\n"
    )
    for ing, pct in formula.items():
        body += f"  - {ing}: {float(pct or 0.0):.2f}%\n"
    subject = f"تركيبة — {animal or '—'}"
    email_addr = str(_OWNER_EMAIL or "").strip()
    return (
        f"mailto:{email_addr}"
        f"?subject={urllib.parse.quote(subject)}"
        f"&body={urllib.parse.quote(body)}"
    )


def render_share_buttons(
    formula: Dict,
    animal: str,
    quality: float,
    cost: float,
    key_suffix: str = "",
):
    # ✅ إصلاح #1: توجيه صوتي عند ظهور الأزرار (مرة واحدة لكل key_suffix)
    _vh = _g("voice_hook", None)
    _al = _g("audit_log", None)

    _announce_key = f"_share_shown_{key_suffix or 'default'}"
    if not st.session_state.get(_announce_key, False):
        st.session_state[_announce_key] = True
        if callable(_vh):
            try:
                _vh("share_shown",
                    f"أزرار المشاركة جاهزة. الجودة {float(quality or 0.0):.0f} في المئة")
            except Exception:
                pass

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
        if callable(_al):
            try:
                _al("SHARE_WHATSAPP_BUILT", animal or "—")
            except Exception:
                pass

    with c2:
        st.markdown(
            f'<a href="{em}" '
            f'style="display:block; padding:12px; background:#1565c0; '
            f'color:#ffffff !important; text-decoration:none; border-radius:10px; '
            f'text-align:center; font-weight:700;">✉️ بريد</a>',
            unsafe_allow_html=True,
        )
        if callable(_al):
            try:
                _al("SHARE_EMAIL_BUILT", animal or "—")
            except Exception:
                pass


# ═══════════════════════════════════════════════════════════════════════
# CSS (بدون تغيير — يعمل بشكل صحيح)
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
    """
    ✅ إصلاح #4: نستخدم الـ global أولًا (مُخزَّن من الجزء 7) بدل إعادة قراءة
    الملف من القرص في كل rerun.
    """
    # 1) global جاهز من الجزء 7
    existing = globals().get("owner_b64")
    if existing:
        return existing

    # 2) دالة get_owner_photo من الجزء 7
    fn = globals().get("get_owner_photo")
    if callable(fn):
        try:
            p = fn()
            if p:
                return p
        except Exception:
            pass

    # 3) قارئ عام
    loader = globals().get("_load_first_existing_b64")
    if callable(loader):
        try:
            return loader(("24027.jpg", "owner.jpg", "owner.png", "14686.jpg"))
        except Exception:
            pass

    # 4) fallback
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
# الواجهة الرئيسية — v11.11.1 (مصحّح)
# ═══════════════════════════════════════════════════════════════════════

# ✅ إصلاح #5: defensive import
try:
    urllib.parse.quote("test")
except AttributeError:
    import urllib.parse

# ✅ إصلاح #1: helpers صوتية جديدة
_vh_main = _g("voice_hook", None)
_al_main = _g("audit_log", None)


def _voice(step: str, text: str = ""):
    """غلاف آمن لـ voice_hook."""
    if callable(_vh_main):
        try:
            _vh_main(step, text)
        except Exception:
            pass


def _audit(event: str, details: str = ""):
    """غلاف آمن لـ audit_log."""
    if callable(_al_main):
        try:
            _al_main(event, details)
        except Exception:
            pass


def _tab_voice_intro(tab_key: str, intro: str):
    """
    ✅ إصلاح #1/#6: زر اختياري في أعلى كل تبويب لسماع شرحه.
    Streamlit لا يسمح باكتشاف التبويب النشط برمجيًا، لذلك نعتمد
    على زرّ «🔊» يجعل التشغيل الصوتي بيد المستخدم (بلا إزعاج).
    """
    c1, c2 = st.columns([0.12, 0.88])
    with c1:
        if st.button("🔊", key=f"vt_{tab_key}",
                     help="اضغط لسماع شرح هذا التبويب"):
            _voice(f"tab_{tab_key}", intro)
            st.toast(f"🔊 {intro[:80]}" + ("..." if len(intro) > 80 else ""))
    with c2:
        st.caption(f"💡 {intro[:100]}" + ("..." if len(intro) > 100 else ""))


# ✅ إصلاح #2: دالة أمان URL — تُستخدم الآن فعليًا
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
    role_label = {
        "owner": "المالك 👑", "specialist": "مختص 🔬", "guest": "زائر 👥",
    }.get(st.session_state.get("user_role"), "—")
    st.markdown(
        f"<div style='text-align:left; padding:10px; background:#f5f5f5;"
        f"border-radius:10px;'>الحساب: <b>{role_label}</b></div>",
        unsafe_allow_html=True,
    )
    if st.button("🚪 خروج", use_container_width=True, key="logout_btn_v1111"):
        # ✅ إصلاح #4: صوت + تدقيق قبل مسح الجلسة
        _voice("logout", "مع السلامة، إلى اللقاء")
        _audit("LOGOUT", st.session_state.get("user_role", "?"))
        st.session_state.clear()
        st.rerun()

c3, c4 = st.columns([0.3, 0.7])
with c3:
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
with c4:
    st.markdown(
        f"<h1 style='color:#0d3011; text-align:right; font-weight:900;'>🌾 {html.escape(str(_APP_NAME))}</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<p style='color:#1565C0; text-align:right; font-size:1.25rem;'>{html.escape(str(_APP_TAGLINE))}</p>",
        unsafe_allow_html=True,
    )

if _DUA_VISITOR:
    st.markdown(
        f'<div class="visitor-dua-banner">{html.escape(str(_DUA_VISITOR))}</div>',
        unsafe_allow_html=True,
    )
st.markdown("<hr style='border-top: 3px solid #2e7d32;'>", unsafe_allow_html=True)

role = st.session_state.get("user_role", "guest")

if role == "owner":
    tabs_titles = [
        "🔬 النمذجة", "🧪 مختبر التركيبات", "🎯 NLP", "🌰 الزيوت",
        "🍼 بدائل الحليب", "📷 OCR", "🏗️ الحظائر 3D", "📊 الجدوى",
        "🐔 المزارع", "🏭 المستودعات", "📋 طلبات PDF", "🧾 الفواتير",
        "🖨️ الديباجة", "📈 التحليلات", "💬 غرفة التواصل", "🎬 الاستديو",
        "📚 المراجع", "📖 الدليل",
    ]
elif role == "specialist":
    tabs_titles = [
        "🔬 النمذجة", "🧪 مختبر التركيبات", "🎯 NLP", "🌰 الزيوت",
        "🍼 بدائل الحليب", "📷 OCR", "🏗️ الحظائر 3D", "📊 الجدوى",
        "🐔 المزارع", "💬 غرفة التواصل", "📚 المراجع", "📖 الدليل",
    ]
else:
    tabs_titles = [
        "🧮 حاسبة مبسطة", "🧪 مختبر التركيبات",
        "💬 غرفة التواصل", "📚 المراجع", "📖 الدليل",
    ]

tabs = st.tabs(tabs_titles)
tab_map = dict(zip(tabs_titles, tabs))


def _render_consult_button(animal: str = "", quality: float = 0.0,
                            cost: float = 0.0, key_suffix: str = ""):
    num = "".join(ch for ch in str(_WHATSAPP_NUMBER or "") if ch.isdigit())
    email_addr = str(_OWNER_EMAIL or "").strip()
    if not num and not email_addr:
        return
    msg = (
        f"مرحباً {_SUPERVISOR}، أود استشارة حول تركيبة/تقرير في {_APP_NAME} "
        f"(الحيوان: {animal or '—'} | الجودة: {float(quality or 0.0):.1f}% "
        f"| التكلفة: ${float(cost or 0.0):.2f}/طن)."
    )
    href = (
        f"https://wa.me/{num}?text={urllib.parse.quote(msg)}"
        if num
        else f"mailto:{email_addr}?subject={urllib.parse.quote(f'استشارة — {_APP_NAME}')}"
             f"&body={urllib.parse.quote(msg)}"
    )
    # ✅ إصلاح #2: تحقق أمني قبل العرض
    if not _is_safe_url(href):
        st.warning("⚠️ رابط الاستشارة غير آمن")
        return
    st.markdown(
        f'<a href="{href}" target="_blank" rel="noopener noreferrer" '
        f'style="display:block; margin-top:8px; padding:10px; background:#0d3011; '
        f'color:#ffeb3b !important; text-decoration:none; border-radius:10px; '
        f'text-align:center; font-weight:700; border:1.5px solid #d4af37;">🩺 استشارة مباشرة</a>',
        unsafe_allow_html=True,
    )


# ═══ 🧪 مختبر التركيبات ═══

def render_lab_tab(role: str = "guest"):
    st.markdown('<div class="section-title">🧪 مختبر التركيبات</div>', unsafe_allow_html=True)
    st.caption("🔬 حلّل أي تركيبة — أدخل النسب فقط من المكتبة الكاملة")

    # ✅ إصلاح #7: صوت شرح التبويب
    _tab_voice_intro(
        "lab",
        "مختبر التركيبات: أدخل نسب المكونات بالجدول أو النص أو من آخر تركيبة، "
        "ثم اضغط تشغيل المختبر لتحليلها وفق معايير NRC."
    )

    lib = _g("BIG_FEEDS_LIBRARY", {}) or {}
    col1, col2 = st.columns(2)
    with col1:
        lab_animal = st.selectbox(
            "🐾 الحيوان:",
            ["أبقار", "أغنام", "ماعز", "إبل", "خيول", "دواجن", "سمان", "أسماك", "أرانب"],
            key="lab_animal_v1111",
        )
        _voice("lab_animal", f"الحيوان المختار {lab_animal}")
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
        lab_prod = st.selectbox(
            "🎯 الإنتاج:",
            lab_prod_map.get(lab_animal, ["عام"]),
            key="lab_prod_v1111",
        )

    st.markdown("### 📝 المكونات")
    input_method = st.radio(
        "طريقة الإدخال:",
        ["📊 جدول المكتبة الكاملة", "📋 لصق نص", "💾 من آخر تركيبة"],
        horizontal=True,
        key="lab_method_v1111",
    )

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
                    cat_name.replace("🌾 ", "").replace("🌱 ", "").replace("🚜 ", "")
                    .replace("🧬 ", "").replace("🌰 ", "").replace("🧪 ", "")
                    .replace("🔬 ", "").replace("🪨 ", "").replace("💊 ", "")
                )
                all_ings_rows.append({
                    "المكوّن": ing_name, "الفئة": clean_cat,
                    "CP %": float(ing_data.get("CP", 0) or 0),
                    "SE": float(ing_data.get("SE", 0) or 0),
                    "السعر": float(ing_data.get("price", 300) or 300),
                    "✅ النسبة % (أدخل)": float(
                        st.session_state["lab_full_proportions"].get(ing_name, 0.0)
                    ),
                })

        if not all_ings_rows:
            st.warning("⚠️ لا توجد مكونات مطابقة")
        else:
            st.caption(f"📊 {len(all_ings_rows)} مكوّن متاح")
            df_full = pd.DataFrame(all_ings_rows)

            edited = st.data_editor(
                df_full, use_container_width=True, hide_index=True, height=550,
                column_config={
                    "المكوّن": st.column_config.TextColumn(disabled=True, width="medium"),
                    "الفئة": st.column_config.TextColumn(disabled=True, width="small"),
                    "CP %": st.column_config.NumberColumn(disabled=True, width="small", format="%.1f"),
                    "SE": st.column_config.NumberColumn(disabled=True, width="small", format="%.0f"),
                    "السعر": st.column_config.NumberColumn(disabled=True, width="small", format="$%.0f"),
                    "✅ النسبة % (أدخل)": st.column_config.NumberColumn(
                        min_value=0.0, max_value=100.0, step=0.5, format="%.2f%%", width="small"
                    ),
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
                _voice("lab_clear", "تم مسح جميع النسب")
                st.rerun()

    elif input_method == "📋 لصق نص":
        st.caption("مثال: `ذرة صفراء 45` أو `كسب فول صويا 44% 25`")
        text_input = st.text_area(
            "الصق:", height=200, key="lab_text_v1111",
            placeholder="ذرة صفراء 45\nكسب فول صويا 44% 25\nشعير مطحون 20",
        )
        if text_input:
            parsed = _call_if_exists("_parse_ingredients_from_text", text_input, default={}) or {}
            if parsed:
                formula_input = parsed
                _voice("lab_parsed", f"تم تحليل النص، {len(parsed)} مكوّن")
                st.success(f"✅ {len(parsed)} مكوّن")
                st.dataframe(
                    pd.DataFrame([{"المكوّن": k, "النسبة %": f"{float(v):.2f}"}
                                  for k, v in parsed.items()]),
                    use_container_width=True, hide_index=True,
                )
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

    if st.button("🔬 تشغيل المختبر", type="primary",
                 use_container_width=True, key="lab_run_v1111"):
        if not formula_input:
            st.error("⚠️ أدخل التركيبة")
            _voice("lab_no_input", "الرجاء إدخال التركيبة أولاً")
        else:
            # ✅ إصلاح #7: صوت بدء التشغيل
            _voice("lab_start", f"بدء تحليل تركيبة {lab_animal} — {lab_prod}")
            _audit("LAB_RUN", f"{lab_animal}/{lab_prod} — {len(formula_input)} مادة")
            with st.spinner("🧪 جاري التحليل..."):
                result = _call_if_exists(
                    "analyze_existing_formula", formula_input, lab_animal, lab_prod,
                    default={"success": False, "message": "دالة التحليل غير متاحة"},
                )
            if not result or not result.get("success"):
                st.error(f"❌ {(result or {}).get('message', 'تعذر التحليل')}")
                _voice("lab_fail", "فشل التحليل")
            else:
                st.session_state["lab_result"] = result
                st.session_state["lab_context"] = {"animal": lab_animal, "production": lab_prod}
                _voice("lab_done",
                       f"التحليل انتهى. الجودة {float(result.get('quality_score', 0)):.0f} في المئة")

    if not st.session_state.get("lab_result"):
        return

    result = st.session_state["lab_result"]
    ctx = st.session_state.get("lab_context", {})
    quality = float(result.get("quality_score", 0.0) or 0.0)
    meets = quality >= 70.0

    st.markdown("---")
    if meets:
        st.markdown(f"""<div class="quality-good-v113">
            <h3 style="color:#1b5e20; margin:0;">✅ جودة: {quality:.1f}%</h3></div>""",
            unsafe_allow_html=True)
    else:
        st.markdown(f"""<div class="quality-bad-v113">
            <h3 style="color:#c62828; margin:0;">⚠️ جودة: {quality:.1f}%</h3></div>""",
            unsafe_allow_html=True)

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
    bal3.metric("⚠️ الحالة" if p_share > e_share else "✅ الحالة",
                "بروتين أعلى!" if p_share > e_share else "متوازن")

    st.markdown("### 📋 جدول المقارنة")
    comp_df = pd.DataFrame([
        {
            "العنصر": c.get("العنصر", "—"),
            "المعيار": f"{float(c.get('المعيار', 0.0)):.2f}",
            "المحسوب": f"{float(c.get('المحسوب', 0.0)):.2f}",
            "الفرق": f"{float(c.get('الفرق', 0.0)):+.3f}",
            "الفرق %": f"{float(c.get('الفرق %', 0.0)):+.2f}%",
            "التقييم": c.get("التقييم", "—"),
        }
        for c in (result.get("comparison") or [])
    ])
    if not comp_df.empty:
        st.dataframe(comp_df, use_container_width=True, hide_index=True)

    with st.expander("📐 المعادلات المرجعية", expanded=False):
        eqs = _call_if_exists("get_reference_equations",
                              result.get("animal_type", lab_animal),
                              result.get("production_type", lab_prod), default={})
        if eqs:
            st.markdown(f"**📖 {eqs.get('source', '')}**")
            for k, v in eqs.items():
                if k in ("source", "example"): continue
                st.markdown(f"- **{k}:** `{v}`")
            if eqs.get("example"):
                st.info(f"💡 {eqs['example']}")

    ch1, ch2 = st.columns(2)
    with ch1:
        _render_chart_image(
            _call_if_exists("create_colorful_bar_chart", result.get("standard"), result.get("actual")),
            caption="المقارنة",
        )
    with ch2:
        _render_chart_image(
            _call_if_exists("create_colorful_pie_chart", result.get("formula")),
            caption="التوزيع",
        )

    refs = result.get("references") or {}
    if refs:
        with st.expander("📚 المراجع", expanded=False):
            if refs.get("primary"): st.markdown(f"**📖 {refs['primary']}**")
            if refs.get("table"):   st.markdown(f"**📑 {refs['table']}**")

    try:
        pdf_bytes = _call_if_exists("generate_lab_pdf", result, ctx)
        fname = f"Lab_{ctx.get('animal','Analysis')}_{datetime.now():%Y%m%d}.pdf"
        _call_if_exists(
            "render_pdf_download_with_approval",
            pdf_bytes=pdf_bytes, file_name=fname,
            doc_title=f"مختبر — {ctx.get('animal','')} — {ctx.get('production','')}",
            user_role=role,
            user_name=st.session_state.get("chat_username", "مستخدم"),
            doc_context={"الحيوان": ctx.get("animal", ""),
                         "الإنتاج": ctx.get("production", ""),
                         "الجودة": f"{quality:.1f}%"},
            key_suffix="lab_v1111",
        )
    except Exception as e:
        st.error(f"⚠️ PDF: {e}")

    render_share_buttons(result.get("formula") or {}, ctx.get("animal", ""),
                          quality, float(result.get("cost_per_ton", 0.0) or 0.0),
                          key_suffix="lab_v1111")
    _render_consult_button(ctx.get("animal", ""), quality,
                            float(result.get("cost_per_ton", 0.0) or 0.0), "lab_v1111")


if "🧪 مختبر التركيبات" in tab_map:
    with tab_map["🧪 مختبر التركيبات"]:
        try:
            render_lab_tab(role=role)
        except Exception as e:
            st.error(f"⚠️ {e}")
            with st.expander("التفاصيل"):
                st.code(traceback.format_exc())


# ═══ 🧮 حاسبة الزائر ═══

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

            # ✅ إصلاح #8: صوت شرح التبويب
            _tab_voice_intro(
                "guest_calc",
                "الحاسبة المبسطة للزائر: اختر الحيوان والغرض، ثم اضغط احسب "
                "لتحصل على تركيبة استرشادية مع الرسوم والتقييم."
            )

            c1, c2 = st.columns(2)
            with c1:
                g_animal = st.selectbox("🐾 الحيوان:", list(GUEST_PRODUCTION.keys()), key="g_animal_v1111")
                prod_opts = GUEST_PRODUCTION[g_animal]
                g_prod = st.selectbox("🎯 الغرض:", list(prod_opts.keys()),
                                       format_func=lambda x: prod_opts[x]["label"],
                                       key="g_prod_v1111")
                g_weight = st.number_input("⚖️ الوزن (كجم):", 1.0, 900.0, 400.0, 5.0, key="g_w_v1111")
            with c2:
                g_count = st.number_input("🔢 العدد:", 1, 100000, 1, 1, key="g_cnt_v1111")
                g_name = st.text_input("👤 اسمك:", placeholder="اتركه فارغاً", key="g_name_v1111")

            if st.button("🧮 احسب", type="primary", use_container_width=True, key="g_calc_v1111"):
                _voice("guest_calc_start", f"بدء حساب تركيبة {g_animal} — {g_prod}")
                _audit("GUEST_CALC", f"{g_animal}/{g_prod}")

                prod_info = prod_opts[g_prod]
                if g_animal in ("أبقار", "أغنام"):
                    rough = {"ذرة صفراء": 40.0, "شعير مطحون": 20.0, "كسب فول صويا 44%": 18.0,
                             "نخالة قمح (ردة)": 15.0, "الحجر الجيري": 1.5, "ملح الطعام": 0.5,
                             "بريمكس مجترات": 0.25, "فوسفات ثنائي الكالسيوم": 0.75}
                elif g_animal == "دواجن":
                    if "بادي" in g_prod:
                        rough = {"ذرة صفراء": 52.0, "كسب فول صويا 48%": 36.0, "زيت فول الصويا": 4.0,
                                 "الحجر الجيري": 1.2, "فوسفات ثنائي الكالسيوم": 1.8,
                                 "ملح الطعام": 0.3, "بريمكس تسمين دواجن": 0.3,
                                 "ليسين نقي": 0.25, "ميثيونين نقي": 0.15}
                    elif "بياض" in g_prod:
                        rough = {"ذرة صفراء": 58.0, "كسب فول صويا 44%": 22.0, "نخالة قمح (ردة)": 6.0,
                                 "الحجر الجيري": 8.0, "فوسفات ثنائي الكالسيوم": 1.8,
                                 "ملح الطعام": 0.3, "بريمكس بياض": 0.3, "ميثيونين نقي": 0.1}
                    else:
                        rough = {"ذرة صفراء": 55.0, "كسب فول صويا 48%": 32.0, "زيت فول الصويا": 4.0,
                                 "الحجر الجيري": 1.2, "فوسفات ثنائي الكالسيوم": 1.8,
                                 "ملح الطعام": 0.3, "بريمكس تسمين دواجن": 0.3,
                                 "ليسين نقي": 0.2, "ميثيونين نقي": 0.15}
                else:
                    if "بادئ" in g_prod:
                        rough = {"كسب فول صويا 44%": 30.0, "مسحوق أسماك 60%": 40.0,
                                 "قمح محلي": 20.0, "زيت السمك (Fish Oil)": 6.0,
                                 "بريمكس أسماك": 0.3, "فوسفات ثنائي الكالسيوم": 2.0}
                    else:
                        rough = {"كسب فول صويا 44%": 40.0, "مسحوق أسماك 60%": 25.0,
                                 "قمح محلي": 25.0, "زيت السمك (Fish Oil)": 5.0,
                                 "بريمكس أسماك": 0.3, "فوسفات ثنائي الكالسيوم": 2.0}

                lookup = _call_if_exists("_get_ingredient_lookup", default={}) or {}
                actual = _call_if_exists("compute_formula_nutrients", rough, default={}) or {}
                std_chart = {"DP": prod_info["dp"], "CP": prod_info["cp"], "SE": prod_info["se"]}
                act_chart = {
                    "DP": float(actual.get("DP", 0.0) or 0.0),
                    "CP": float(actual.get("CP", 0.0) or 0.0),
                    "SE": float(actual.get("SE", 0.0) or 0.0),
                }
                q_res = _call_if_exists("evaluate_quality_weighted", rough, std_chart,
                                         g_animal, default=(0.0, {}))
                quality = float(q_res[0] if isinstance(q_res, (tuple, list)) else (q_res or 0.0))
                cost = sum(
                    (float(pct) / 100.0) * float((lookup.get(ing) or {}).get("price", 300.0) or 300.0)
                    for ing, pct in rough.items()
                )

                # ✅ إصلاح #8: صوت النتيجة
                _voice("guest_calc_done",
                       f"التركيبة جاهزة. الجودة {quality:.0f} في المئة، والتكلفة {cost:.0f} دولار للطن")

                if quality >= 70.0:
                    st.markdown(f"""<div class="quality-good-v113">
                        <h3 style="color:#1b5e20; margin:0;">✅ جودة: {quality:.1f}%</h3></div>""",
                        unsafe_allow_html=True)
                else:
                    st.markdown(f"""<div class="quality-bad-v113">
                        <h3 style="color:#c62828; margin:0;">⚠️ جودة: {quality:.1f}%</h3></div>""",
                        unsafe_allow_html=True)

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
                for k, lab, target in [
                    ("DP", "بروتين مهضوم", prod_info["dp"]),
                    ("CP", "بروتين خام", prod_info["cp"]),
                    ("SE", "طاقة SE", prod_info["se"]),
                ]:
                    cv = float(actual.get(k, 0.0) or 0.0)
                    diff = cv - target
                    pct = (diff / target * 100.0) if target else 0.0
                    ev = _call_if_exists("evaluate_difference", pct,
                                         standard_value=target, default={"label": "—"}) or {}
                    cmp_data.append({"العنصر": lab, "المعيار": f"{target:.1f}",
                                     "المحسوب": f"{cv:.1f}", "الفرق": f"{diff:+.2f}",
                                     "الفرق %": f"{pct:+.1f}%", "التقييم": ev.get("label", "—")})
                st.dataframe(pd.DataFrame(cmp_data), use_container_width=True, hide_index=True)

                eqs = _call_if_exists("get_reference_equations", g_animal, g_prod, default={})
                if eqs:
                    with st.expander("📐 المعادلات المرجعية", expanded=False):
                        if eqs.get("source"): st.markdown(f"**📖 {eqs['source']}**")
                        for k, v in eqs.items():
                            if k in ("source", "example"): continue
                            st.markdown(f"- **{k}:** {v}")
                        if eqs.get("example"): st.info(f"💡 {eqs['example']}")

                st.markdown("### 🌾 المكونات")
                for ing, pct in rough.items():
                    st.markdown(
                        f'<div class="formula-item">▪️ <b>{html.escape(str(ing))}:</b> {float(pct):.1f}%</div>',
                        unsafe_allow_html=True)

                st.markdown("### 📈 الرسوم البيانية")
                ch1, ch2 = st.columns(2)
                with ch1:
                    _render_chart_image(
                        _call_if_exists("create_colorful_bar_chart", std_chart, act_chart),
                        caption="المقارنة")
                with ch2:
                    _render_chart_image(
                        _call_if_exists("create_colorful_pie_chart", rough),
                        caption="التوزيع")

                ch3, ch4 = st.columns(2)
                with ch3:
                    _render_chart_image(
                        _call_if_exists("create_radar_chart", std_chart, act_chart),
                        caption="الرادار")
                with ch4:
                    _render_chart_image(
                        _call_if_exists("create_gauge_chart", quality),
                        caption="الجودة")

                if p_val > 0:
                    _render_chart_image(
                        _call_if_exists("create_ca_p_ratio_chart", ca_val, p_val),
                        caption="⚖️ Ca:P")

                daily = float(g_weight) * 0.025 * int(g_count)
                st.info(f"📊 العلف اليومي: **{daily:.1f} كجم**")

                try:
                    req_cls = _g("AnimalRequirement", None)
                    pdf_generator_obj = _g("pdf_gen", None)
                    if callable(req_cls) and pdf_generator_obj and hasattr(pdf_generator_obj, "generate_report"):
                        guest_req = req_cls(
                            DP=prod_info["dp"], CP=prod_info["cp"], SE=prod_info["se"],
                            NDF=30, ADF=20, EE=4, ASH=8, Ca=0.7, P=0.4,
                            name_ar=prod_info["name"], note="تقرير استرشادي",
                        )
                        pdf_bytes = pdf_generator_obj.generate_report(
                            formula=rough, requirement=guest_req,
                            animal_type=g_animal, breed=prod_info["name"],
                            cost=cost, city="—", local_cost=cost, local_sym="USD",
                            requester_name=g_name.strip() or "زائر",
                            protein_basis="CP", standard_key="",
                            include_charts=True, quality_score=quality,
                        )
                        _call_if_exists(
                            "render_pdf_download_with_approval",
                            pdf_bytes=pdf_bytes,
                            file_name=f"Guest_{g_animal}_{datetime.now():%Y%m%d}.pdf",
                            doc_title=f"زائر — {g_animal} — {prod_info['name']}",
                            user_role=role,
                            user_name=g_name.strip() or st.session_state.get("chat_username", "زائر"),
                            doc_context={"الحيوان": g_animal, "الغرض": prod_info["name"],
                                         "الجودة": f"{quality:.1f}%"},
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


# ═══ 🔬 النمذجة ═══

if "🔬 النمذجة" in tab_map:
    with tab_map["🔬 النمذجة"]:
        try:
            st.markdown('<div class="section-title">🧬 أساس البروتين</div>', unsafe_allow_html=True)

            # ✅ إصلاح #9: صوت شرح التبويب
            _tab_voice_intro(
                "modeling",
                "النمذجة: اختر أساس البروتين، ثم اختر الحيوان وحالته، "
                "ثم اختر المكونات والأسعار واضغط تشغيل المحرك."
            )

            pb = st.radio(
                "الأساس:",
                ["البروتين المهضوم (DP) — الأدق", "البروتين الخام (CP) — الأسهل"],
                horizontal=True, key="protein_basis_v1111",
            )
            basis_code = "DP" if "DP" in pb else "CP"

            st.markdown('<div class="section-title">🐾 اختر الحيوان</div>', unsafe_allow_html=True)
            a_tabs = st.tabs(
                ["🐄 أبقار", "🐏 أغنام", "🐐 ماعز", "🐪 إبل", "🐎 خيول",
                 "🐔 دواجن", "🦆 سمان", "🐟 أسماك", "🐇 أرانب"]
            )

            animal_choice = None
            production_type = None
            requirement = None
            std_key_global = ""

            with a_tabs[0]:
                st.markdown("### 🐄 الأبقار — NRC 2001")
                ct = st.selectbox(
                    "الحالة:",
                    ["حليب_عالي", "حليب_متوسط", "حليب_منخفض",
                     "تسمين_مكثف", "تسمين_عادي", "حمل_أخير", "صيانة"],
                    format_func=lambda x: {
                        "حليب_عالي": "🐄 حلابة عالية",
                        "حليب_متوسط": "🐄 حلابة متوسطة",
                        "حليب_منخفض": "🐄 حلابة منخفضة",
                        "تسمين_مكثف": "💪 تسمين مكثف",
                        "تسمين_عادي": "💪 تسمين عادي",
                        "حمل_أخير": "🤰 حمل آخر",
                        "صيانة": "🌿 صيانة",
                    }.get(x, x),
                    key="cattle_t_v1111",
                )
                cp_ = {}
                if "حليب" in ct:
                    cp_["milk_yield"] = st.number_input("🥛 الحليب:", 5.0, 60.0, 20.0, 1.0,
                                                         key="cattle_m_v1111")
                w_tape = _g("weight_tape_widget", None)
                cp_["weight_kg"] = (
                    w_tape("أبقار", "cattle_w_v1111", 500.0) if callable(w_tape)
                    else st.number_input("⚖️ الوزن:", 50.0, 1000.0, 500.0, 10.0, key="cattle_w_fb")
                )
                rp = _call_if_exists("get_cattle_requirements", ct, **cp_)
                if rp:
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_cattle_v1111"):
                        animal_choice = "أبقار"
                        production_type = ct
                        requirement = rp
                        std_key_global = f"أبقار_{ct}"
                        _voice("animal_selected", f"تم اعتماد {rp.name_ar}")

            with a_tabs[1]:
                st.markdown("### 🐏 الأغنام — NRC 2007")
                sg = st.radio("الجنس:", ["ذكر", "أنثى"], horizontal=True, key="sheep_g_v1111")
                is_m = "ذكر" in sg
                stype = st.selectbox(
                    "الحالة:",
                    ["تسمين_مكثف", "تسمين_عادي", "حملان_تيد"]
                    if is_m else ["مرضعات", "حامل_أخير", "حامل_متوسط", "صيانة"],
                    key="sheep_t_v1111",
                )
                lit = 1
                if stype == "مرضعات":
                    lit = st.number_input("المواليد:", 1, 3, 1, 1, key="sheep_l_v1111")
                w_tape = _g("weight_tape_widget", None)
                ws = (
                    w_tape("أغنام", "sheep_w_v1111", 50.0) if callable(w_tape)
                    else st.number_input("⚖️ الوزن:", 10.0, 150.0, 50.0, 2.0, key="sheep_w_fb")
                )
                rp = _call_if_exists("get_sheep_requirements", stype,
                                     is_male=is_m, weight_kg=ws, litter_size=lit)
                if rp:
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_sheep_v1111"):
                        animal_choice = "أغنام"
                        production_type = stype
                        requirement = rp
                        std_key_global = f"أغنام_{stype}"
                        _voice("animal_selected", f"تم اعتماد {rp.name_ar}")

            with a_tabs[2]:
                st.markdown("### 🐐 الماعز — NRC 2007")
                gg = st.radio("الجنس:", ["ذكر", "أنثى"], horizontal=True, key="goat_g_v1111")
                is_m = "ذكر" in gg
                mg = 0.0
                gtype = st.selectbox(
                    "الحالة:",
                    ["تسمين_جديان", "تيوس"] if is_m
                    else ["حلابة_عالي", "حلابة_متوسط", "حامل_أخير", "صيانة"],
                    key="goat_t_v1111",
                )
                if "حلابة" in gtype:
                    mg = st.number_input("🥛 الحليب:", 0.5, 8.0, 2.0, 0.25, key="goat_m_v1111")
                w_tape = _g("weight_tape_widget", None)
                if callable(w_tape):
                    # ✅ إصلاح #3: الوزن لا يُستخدم في متطلبات الماعز (NRC 2007)
                    #     النداء للعرض فقط. نُبقيه للاتساق البصري.
                    w_tape("ماعز", "goat_w_v1111", 45.0)
                rp = _call_if_exists("get_goat_requirements", gtype,
                                     is_male=is_m, milk_yield=mg)
                if rp:
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_goat_v1111"):
                        animal_choice = "ماعز"
                        production_type = gtype
                        requirement = rp
                        std_key_global = f"ماعز_{gtype}"
                        _voice("animal_selected", f"تم اعتماد {rp.name_ar}")

            with a_tabs[3]:
                st.markdown("### 🐪 الإبل — FAO 2010")
                cmt = st.selectbox("الحالة:", ["نمو", "تسمين", "حليب", "سباق", "صيانة"],
                                    key="camel_t_v1111")
                cm = 5.0
                if cmt == "حليب":
                    cm = st.number_input("🥛 الحليب:", 2.0, 20.0, 5.0, 0.5, key="camel_m_v1111")
                w_tape = _g("weight_tape_widget", None)
                cwt = (
                    w_tape("إبل", "camel_w_v1111", 400.0) if callable(w_tape)
                    else st.number_input("⚖️ الوزن:", 50.0, 900.0, 400.0, 10.0, key="camel_w_fb")
                )
                rp = _call_if_exists("get_camel_requirements", cmt,
                                     weight_kg=cwt, milk_yield=cm)
                if rp:
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_camel_v1111"):
                        animal_choice = "إبل"
                        production_type = cmt
                        requirement = rp
                        std_key_global = f"إبل_{cmt}"
                        _voice("animal_selected", f"تم اعتماد {rp.name_ar}")

            with a_tabs[4]:
                st.markdown("### 🐎 الخيول — NRC 2007")
                ht = st.selectbox(
                    "الحالة:",
                    ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار", "مرضعات", "صيانة"],
                    key="horse_t_v1111",
                )
                w_tape = _g("weight_tape_widget", None)
                hwt = (
                    w_tape("خيول", "horse_w_v1111", 450.0) if callable(w_tape)
                    else st.number_input("⚖️ الوزن:", 50.0, 900.0, 450.0, 10.0, key="horse_w_fb")
                )
                rp = _call_if_exists("get_horse_requirements", ht, weight_kg=hwt)
                if rp:
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_horse_v1111"):
                        animal_choice = "خيول"
                        production_type = ht
                        requirement = rp
                        std_key_global = f"خيول_{ht}"
                        _voice("animal_selected", f"تم اعتماد {rp.name_ar}")

            with a_tabs[5]:
                st.markdown("### 🐔 الدواجن")
                ps = st.radio("السلالة:", ["لاحم", "بياض"],
                              horizontal=True, key="poultry_s_v1111")
                pa = st.number_input("العمر (أسبوع):", 1, 20, 1, 1, key="poultry_a_v1111")
                rp = _call_if_exists("get_poultry_requirements", ps, pa)
                if rp:
                    p1, p2, p3, p4 = st.columns(4)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    p4.metric("Ca", f"{rp.Ca}%")
                    if st.checkbox("✅ اعتماد", key="u_poultry_v1111"):
                        animal_choice = "دواجن"
                        production_type = ps
                        requirement = rp
                        name_ar = getattr(rp, "name_ar", "") or ""
                        if "بادي" in name_ar:
                            std_key_global = "دواجن_بادي"
                        elif "نامي" in name_ar:
                            std_key_global = "دواجن_نامي"
                        elif "بياض" in name_ar:
                            std_key_global = "دواجن_بياض"
                        else:
                            std_key_global = "دواجن_ناهي"
                        _voice("animal_selected", f"تم اعتماد {rp.name_ar}")

            with a_tabs[6]:
                st.markdown("### 🦆 السمان")
                qs = st.radio("النوع:", ["تسمين", "بياض"],
                              horizontal=True, key="quail_s_v1111")
                qa = st.number_input("العمر:", 1, 8, 1, 1, key="quail_a_v1111")
                rp = _call_if_exists("get_quail_requirements", qs, qa)
                if rp:
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_quail_v1111"):
                        animal_choice = "سمان"
                        production_type = qs
                        requirement = rp
                        std_key_global = "سمان_بياض" if qs == "بياض" else "سمان_بادي"
                        _voice("animal_selected", f"تم اعتماد {rp.name_ar}")

            with a_tabs[7]:
                st.markdown("### 🐟 الأسماك")
                fs = st.selectbox("النوع:",
                                   ["البلطي النيلي", "القرموط الأفريقي", "الكارب"],
                                   key="fish_sp_v1111")
                fst = st.selectbox("المرحلة:", ["بادئ زريعة", "نمو", "تسمين"],
                                    key="fish_stage_v1111")
                rp = _call_if_exists("get_fish_requirements", fs, fst)
                if rp:
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_fish_v1111"):
                        animal_choice = "أسماك"
                        production_type = fst
                        requirement = rp
                        if "بادئ" in fst or "زريعة" in fst:
                            std_key_global = "أسماك_بادئ"
                        elif "نمو" in fst:
                            std_key_global = "أسماك_نمو"
                        else:
                            std_key_global = "أسماك_تسمين"
                        _voice("animal_selected", f"تم اعتماد {rp.name_ar}")

            with a_tabs[8]:
                st.markdown("### 🐇 الأرانب")
                rt = st.selectbox("الحالة:", ["تسمين", "حليب", "صيانة"], key="rabbit_t_v1111")
                rwt = st.number_input("⚖️ الوزن:", 1.0, 8.0, 4.0, 0.5, key="rabbit_w_v1111")
                rp = _call_if_exists("get_rabbit_requirements", rt, rwt)
                if rp:
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_rabbit_v1111"):
                        animal_choice = "أرانب"
                        production_type = rt
                        requirement = rp
                        std_key_global = f"أرانب_{rt}"
                        _voice("animal_selected", f"تم اعتماد {rp.name_ar}")

            ready = bool(animal_choice and requirement)
            if not ready:
                st.warning("⚠️ اختر حيواناً وفعّل ✅ الاعتماد")

            if ready:
                p_req = float(getattr(requirement, "P", 0.0) or 0.0)
                ca_req = float(getattr(requirement, "Ca", 0.0) or 0.0)
                ca_p_val = (ca_req / p_req) if p_req > 0 else 0.0
                st.markdown(
                    f"""<div class="physio-card">
                    <h4>🧬 الحالة المعتمدة</h4>
                    <p style="color:#1a237e; font-size:1.15rem; font-weight:700; margin:0;">
                        {html.escape(str(animal_choice))} — <span style="color:#c62828;">{html.escape(str(requirement.name_ar))}</span>
                    </p>
                    <div style="display:flex; gap:12px; margin-top:10px; flex-wrap:wrap;">
                        <span style="background:#fff; padding:6px 14px; border-radius:8px;">🧬 DP: <b>{requirement.DP}%</b></span>
                        <span style="background:#fff; padding:6px 14px; border-radius:8px;">🧬 CP: <b>{requirement.CP}%</b></span>
                        <span style="background:#fff; padding:6px 14px; border-radius:8px;">🌽 SE: <b>{requirement.SE}</b></span>
                        <span style="background:#fff; padding:6px 14px; border-radius:8px;">⚖️ Ca:P: <b>{ca_p_val:.2f}</b></span>
                    </div>
                </div>""",
                    unsafe_allow_html=True,
                )

                eqs = _call_if_exists("get_reference_equations",
                                       animal_choice, production_type, default={})
                if eqs:
                    with st.expander("📐 المعادلات المرجعية", expanded=False):
                        if eqs.get("source"): st.markdown(f"**📖 {eqs['source']}**")
                        for k, v in eqs.items():
                            if k in ("source", "example"): continue
                            st.markdown(f"- **{k}:** `{v}`")
                        if eqs.get("example"): st.info(f"💡 {eqs['example']}")

                oil_std_info = _call_if_exists(
                    "get_oil_standard", std_key_global,
                    default={"max": 5.0, "optimal": 2.5}
                ) or {"max": 5.0, "optimal": 2.5}
                st.info(f"🌰 الزيوت: أقصى {oil_std_info.get('max', 5.0)}% | مثالي {oil_std_info.get('optimal', 2.5)}%")

                requester_name = st.text_input("👤 اسم الطالب:", key="req_name_v1111")

                st.markdown('<div class="section-title">🌾 المكونات</div>', unsafe_allow_html=True)
                sq = st.text_input("🔍 بحث:", key="ing_search_v1111")
                selected = []
                default_set = set(
                    _call_if_exists("get_default_selections",
                                    animal_choice, production_type, requirement,
                                    default=[]) or []
                )
                lookup_all = _call_if_exists("_get_ingredient_lookup", default={}) or {}

                for cat_name, items in (big_feeds_lib or {}).items():
                    if not isinstance(items, dict):
                        continue
                    filt = {k: v for k, v in items.items() if sq.lower() in k.lower()} if sq else items
                    if not filt:
                        continue
                    expanded = any(x in cat_name for x in ["الحبوب", "الأكساب", "الزيوت", "الأملاح"])
                    with st.expander(f"📁 {cat_name} ({len(filt)})", expanded=expanded):
                        sc = st.columns(3)
                        for idx, ing_name in enumerate(filt.keys()):
                            with sc[idx % 3]:
                                dflt = ing_name in default_set
                                if st.checkbox(ing_name, value=dflt,
                                                key=f"pick_{animal_choice}_{ing_name}_v1111"):
                                    selected.append(ing_name)

                st.markdown("### 💰 الأسعار")
                prices_dict: Dict[str, float] = {}
                if selected:
                    pcols = st.columns(min(3, len(selected)))
                    for idx, ing in enumerate(selected):
                        with pcols[idx % 3]:
                            default_price = float((lookup_all.get(ing) or {}).get("price", 350.0) or 350.0)
                            prices_dict[ing] = st.number_input(
                                f"💵 {ing} ($/طن)",
                                min_value=5.0, value=default_price, step=10.0,
                                key=f"p_sel_{animal_choice}_{ing}_v1111",
                            )
                st.success(f"✅ المختارة: **{len(selected)}** مادة")

                if st.button("🚀 تشغيل المحرك (لن يفشل)", type="primary",
                             use_container_width=True, key="run_btn_v1111"):
                    if len(selected) < 2:
                        st.error("⚠️ اختر مكونين على الأقل")
                        _voice("modeling_no_selection", "الرجاء اختيار مكونين على الأقل")
                    else:
                        custom_std = _call_if_exists(
                            "requirement_to_standard", requirement, default={}
                        ) or {}
                        # ✅ إصلاح #9: صوت بدء التشغيل
                        _voice("modeling_start",
                               f"بدء التركيب وفق أساس {basis_code} لـ {animal_choice}")
                        _audit("MODELING_RUN",
                               f"{animal_choice}/{production_type} — basis={basis_code} — {len(selected)} مادة")
                        with st.spinner(f"⏳ جاري التركيب ({basis_code})..."):
                            result = _call_if_exists(
                                "auto_formulate_smart",
                                selected, prices_dict, custom_std,
                                standard_key=std_key_global, basis=basis_code,
                                min_quality=70.0, animal_type=animal_choice,
                                production_type=production_type,
                                default={"success": False, "message": "تعذر تشغيل المحرك"},
                            )
                        if result and result.get("success"):
                            st.session_state["last_formulation_result"] = result
                            st.session_state["last_formulation_context"] = {
                                "animal_choice": animal_choice,
                                "requirement_name": requirement.name_ar,
                                "basis_label": basis_code,
                                "requirement": requirement,
                                "custom_standard": custom_std,
                                "requester_name": requester_name,
                                "std_key_global": std_key_global,
                                "animal_type": animal_choice,
                                "production_type": production_type,
                            }
                            st.session_state["active_formula"] = result.get("formula") or {}
                            st.session_state["edited_result"] = None
                            st.session_state["edited_ctx"] = None
                            edit_key = f"edit_df_{animal_choice}_{production_type}"
                            st.session_state[edit_key] = pd.DataFrame(
                                [{"المكوّن": ing, "النسبة %": pct}
                                 for ing, pct in (result.get("formula") or {}).items()]
                            )
                            st.session_state["formulation_history"].append({
                                "التاريخ": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                "الحيوان": animal_choice,
                                "الحالة": requirement.name_ar,
                                "الجودة": f"{float(result.get('quality_score', 0.0)):.1f}%",
                                "التكلفة $": f"{float(result.get('cost', 0.0)):.2f}",
                            })
                            _voice("modeling_done",
                                   f"التركيبة جاهزة. الجودة {float(result.get('quality_score', 0)):.0f} في المئة")
                        else:
                            st.error(f"❌ {(result or {}).get('message', 'فشل التركيب')}")
                            _voice("modeling_fail", "فشل التركيب")

                if st.session_state.get("last_formulation_result"):
                    result = st.session_state["last_formulation_result"]
                    ctx = st.session_state["last_formulation_context"] or {}
                    formula = result.get("formula") or {}
                    actual = result.get("actual_nutrients") or {}
                    cost = float(result.get("cost", 0.0) or 0.0)
                    custom_std = ctx.get("custom_standard") or {}
                    quality = float(result.get("quality_score", 0.0) or 0.0)
                    meets = bool(result.get("meets_standard", False))
                    p_act = float(actual.get("P", 0.0) or 0.0)
                    ca_act = float(actual.get("Ca", 0.0) or 0.0)
                    ca_p = (ca_act / p_act) if p_act > 0 else 0.0

                    if result.get("warning"):
                        st.warning(result["warning"])

                    if meets:
                        st.markdown(f"""<div class="quality-good-v113">
                            <h3 style="color:#1b5e20; margin:0;">✅ جودة: {quality:.1f}%</h3>
                            <p style="color:#2e7d32;">Ca:P = {ca_p:.2f}</p></div>""",
                            unsafe_allow_html=True)
                    else:
                        st.markdown(f"""<div class="quality-bad-v113">
                            <h3 style="color:#c62828; margin:0;">⚠️ جودة: {quality:.1f}%</h3></div>""",
                            unsafe_allow_html=True)

                    compare_rows = []
                    labels = {
                        "CP": "بروتين", "DP": "مهضوم", "SE": "SE",
                        "NDF": "NDF", "ADF": "ADF", "EE": "دهن",
                        "ASH": "رماد", "Ca": "Ca", "P": "P",
                    }
                    for k, sv in custom_std.items():
                        sv_f = float(sv or 0.0)
                        if sv_f == 0: continue
                        cv = float(actual.get(k, 0.0) or 0.0)
                        diff = cv - sv_f
                        pct = (diff / sv_f * 100.0) if sv_f else 0.0
                        ev = _call_if_exists("evaluate_difference", pct,
                                             standard_value=sv_f,
                                             default={"label": "—", "score": 0}) or {}
                        compare_rows.append({
                            "العنصر": labels.get(k, k),
                            "المعيار": f"{sv_f:.2f}", "المحسوب": f"{cv:.2f}",
                            "الفرق": f"{diff:+.3f}", "الفرق %": f"{pct:+.2f}%",
                            "التقييم": ev.get("label", "—"),
                        })
                    if compare_rows:
                        st.dataframe(pd.DataFrame(compare_rows),
                                     use_container_width=True, hide_index=True)

                    st.markdown("### 🌾 المكونات:")
                    for ing, pct in formula.items():
                        pct_f = float(pct or 0.0)
                        st.markdown(
                            f'<div class="formula-item">▪️ <b>{html.escape(str(ing))}:</b> '
                            f'{pct_f:.2f}% ({pct_f * 10.0:.1f} كجم/طن)</div>',
                            unsafe_allow_html=True)

                    st.metric("💰 التكلفة:", f"${cost:.2f}")
                    render_share_buttons(formula, ctx.get("animal_choice", ""),
                                          quality, cost, key_suffix="model_v1111")
                    _render_consult_button(ctx.get("animal_choice", ""),
                                            quality, cost, "model_v1111")

                    ch1, ch2 = st.columns(2)
                    with ch1:
                        _render_chart_image(
                            _call_if_exists("create_colorful_bar_chart", custom_std, actual),
                            caption="المقارنة")
                    with ch2:
                        _render_chart_image(
                            _call_if_exists("create_colorful_pie_chart", formula),
                            caption="التوزيع")

                    ch3, ch4 = st.columns(2)
                    with ch3:
                        _render_chart_image(
                            _call_if_exists("create_radar_chart", custom_std, actual),
                            caption="الرادار")
                    with ch4:
                        _render_chart_image(
                            _call_if_exists("create_gauge_chart", quality),
                            caption="الجودة")

                    if p_act > 0:
                        _render_chart_image(
                            _call_if_exists("create_ca_p_ratio_chart", ca_act, p_act),
                            caption="⚖️ Ca:P")

                    try:
                        pdf_generator_obj = _g("pdf_gen", None)
                        if pdf_generator_obj and hasattr(pdf_generator_obj, "generate_report"):
                            pdf_bytes = pdf_generator_obj.generate_report(
                                formula=formula, requirement=ctx.get("requirement"),
                                animal_type=ctx.get("animal_type", ""),
                                breed=ctx.get("requirement_name", ""),
                                cost=cost, city="—", local_cost=cost, local_sym="USD",
                                requester_name=ctx.get("requester_name", ""),
                                protein_basis=ctx.get("basis_label", "DP"),
                                standard_key=ctx.get("std_key_global", ""),
                                include_charts=True, quality_score=quality,
                            )
                            _call_if_exists(
                                "render_pdf_download_with_approval",
                                pdf_bytes=pdf_bytes,
                                file_name=f"Tawor_{ctx.get('animal_type','')}_{datetime.now():%Y%m%d_%H%M}.pdf",
                                doc_title=f"تركيبة {ctx.get('animal_type','')} — {ctx.get('requirement_name','')}",
                                user_role=role,
                                user_name=st.session_state.get("chat_username", "مستخدم"),
                                doc_context={
                                    "الحيوان": ctx.get("animal_type", ""),
                                    "الحالة": ctx.get("requirement_name", ""),
                                    "الجودة": f"{quality:.1f}%",
                                    "التكلفة": f"${cost:.2f}/طن",
                                },
                                key_suffix="model_v1111",
                            )
                    except Exception as e:
                        st.error(f"⚠️ {e}")

                    # ═══ تصحيح التركيبة يدوياً ═══
                    st.markdown("---")
                    st.markdown('<div class="section-title">✏️ تصحيح التركيبة يدوياً</div>',
                                unsafe_allow_html=True)
                    st.caption("💡 عدّل النسب ثم اضغط 'تحقق'")

                    edit_data = [{"المكوّن": ing, "النسبة %": float(pct or 0.0)}
                                 for ing, pct in formula.items()]
                    edit_key = f"edit_df_{ctx.get('animal_type','')}_{ctx.get('production_type','')}"
                    if edit_key not in st.session_state:
                        st.session_state[edit_key] = pd.DataFrame(edit_data)

                    edited_formula_df = st.data_editor(
                        st.session_state[edit_key], num_rows="dynamic",
                        use_container_width=True, hide_index=True,
                        column_config={
                            "المكوّن": st.column_config.SelectboxColumn(
                                options=sorted(lookup_all.keys()), required=True, width="medium"
                            ),
                            "النسبة %": st.column_config.NumberColumn(
                                min_value=0.0, max_value=100.0, step=0.5,
                                format="%.2f%%", width="small",
                            ),
                        },
                        key=f"edit_editor_{ctx.get('animal_type','')}_{ctx.get('production_type','')}_v1111",
                    )
                    st.session_state[edit_key] = edited_formula_df

                    edit_total = sum(
                        float(r["النسبة %"] or 0.0)
                        for _, r in edited_formula_df.iterrows()
                        if float(r["النسبة %"] or 0.0) > 0
                    )
                    if edit_total > 0:
                        if abs(edit_total - 100.0) > 0.5:
                            st.warning(f"⚠️ مجموع = {edit_total:.1f}% — سيتم التطبيع")
                        else:
                            st.success(f"✅ مجموع = {edit_total:.1f}%")

                    v_col1, v_col2 = st.columns(2)
                    with v_col1:
                        verify_btn = st.button(
                            "🔄 تحقق من التصحيح", type="primary",
                            use_container_width=True,
                            key=f"verify_v1111_{ctx.get('animal_type','')}",
                            disabled=(edit_total <= 0),
                        )
                    with v_col2:
                        reset_btn = st.button(
                            "↩️ استرجع الأصلية", use_container_width=True,
                            key=f"reset_v1111_{ctx.get('animal_type','')}",
                        )

                    if reset_btn:
                        st.session_state[edit_key] = pd.DataFrame(edit_data)
                        st.session_state["edited_result"] = None
                        _voice("reset_original", "تم استرجاع التركيبة الأصلية")
                        st.rerun()

                    if verify_btn:
                        edited_f: Dict[str, float] = {}
                        for _, r in edited_formula_df.iterrows():
                            pct_val = float(r["النسبة %"] or 0.0)
                            ing_val = r["المكوّن"]
                            if ing_val and pct_val > 0:
                                edited_f[ing_val] = pct_val

                        if edited_f:
                            # ✅ إصلاح #9: صوت بدء التحقق
                            _voice("verify_start", "بدء التحقق من التركيبة المعدلة")
                            _audit("MODELING_VERIFY",
                                   f"{ctx.get('animal_type','')} — {len(edited_f)} مادة")
                            with st.spinner("🧪 جاري التحقق..."):
                                new_res = _call_if_exists(
                                    "analyze_existing_formula", edited_f,
                                    ctx.get("animal_type", ""),
                                    ctx.get("production_type", ""),
                                    default={"success": False, "message": "تعذر التحقق"},
                                )
                            if new_res and new_res.get("success"):
                                st.session_state["edited_result"] = new_res
                                st.session_state["edited_ctx"] = {
                                    "animal": ctx.get("animal_type", ""),
                                    "production": ctx.get("production_type", ""),
                                }
                                _voice("verify_done",
                                       f"التركيبة المعدلة جودتها {float(new_res.get('quality_score', 0)):.0f} في المئة")
                                st.rerun()
                            else:
                                st.error(f"❌ {(new_res or {}).get('message', 'تعذر التحقق')}")
                                _voice("verify_fail", "فشل التحقق")

                    if st.session_state.get("edited_result"):
                        er = st.session_state["edited_result"]
                        e_quality = float(er.get("quality_score", 0.0) or 0.0)
                        e_meets = e_quality >= 70.0

                        st.markdown("---")
                        st.markdown("### 📊 نتيجة التركيبة المعدلة")

                        if e_meets:
                            st.markdown(f"""<div class="quality-good-v113">
                                <h3 style="color:#1b5e20; margin:0;">✅ جودة المعدلة: {e_quality:.1f}%</h3>
                            </div>""", unsafe_allow_html=True)
                        else:
                            st.markdown(f"""<div class="quality-bad-v113">
                                <h3 style="color:#c62828; margin:0;">⚠️ جودة المعدلة: {e_quality:.1f}%</h3>
                            </div>""", unsafe_allow_html=True)

                        em1, em2, em3, em4 = st.columns(4)
                        em1.metric("🧬 الجودة", f"{e_quality:.1f}%")
                        em2.metric("💰 التكلفة", f"${float(er.get('cost_per_ton', 0.0)):.2f}/طن")
                        em3.metric("⚖️ Ca:P", f"{float(er.get('ca_p_ratio', 0.0)):.2f}")
                        em4.metric("📊 المكونات", len(er.get("formula") or {}))

                        cmp_df2 = pd.DataFrame([
                            {"العنصر": c.get("العنصر", "—"),
                             "المعيار": f"{float(c.get('المعيار', 0.0)):.2f}",
                             "المحسوب": f"{float(c.get('المحسوب', 0.0)):.2f}",
                             "الفرق %": f"{float(c.get('الفرق %', 0.0)):+.2f}%",
                             "التقييم": c.get("التقييم", "—")}
                            for c in (er.get("comparison") or [])
                        ])
                        if not cmp_df2.empty:
                            st.dataframe(cmp_df2, use_container_width=True, hide_index=True)

                        ech1, ech2 = st.columns(2)
                        with ech1:
                            _render_chart_image(
                                _call_if_exists("create_colorful_bar_chart",
                                                er.get("standard"), er.get("actual")),
                                caption="المقارنة")
                        with ech2:
                            _render_chart_image(
                                _call_if_exists("create_colorful_pie_chart", er.get("formula")),
                                caption="التوزيع")

                        try:
                            edited_pdf = _call_if_exists(
                                "generate_lab_pdf", er, st.session_state.get("edited_ctx")
                            )
                            _call_if_exists(
                                "render_pdf_download_with_approval",
                                pdf_bytes=edited_pdf,
                                file_name=f"Edited_{ctx.get('animal_type','')}_{datetime.now():%Y%m%d}.pdf",
                                doc_title=f"تركيبة معدلة — {ctx.get('animal_type','')} — {ctx.get('requirement_name','')}",
                                user_role=role,
                                user_name=st.session_state.get("chat_username", "مستخدم"),
                                doc_context={
                                    "الحيوان": ctx.get("animal_type", ""),
                                    "الحالة": f"{ctx.get('requirement_name','')} (معدلة)",
                                    "الجودة": f"{e_quality:.1f}%",
                                },
                                key_suffix="edited_v1111",
                            )
                        except Exception as e:
                            st.error(f"⚠️ PDF: {e}")
        except Exception as e:
            st.error(f"⚠️ {e}")
            with st.expander("التفاصيل"):
                st.code(traceback.format_exc())


# ═══ 🎯 NLP ═══

if "🎯 NLP" in tab_map:
    with tab_map["🎯 NLP"]:
        try:
            st.markdown('<div class="section-title">🎯 التحسين غير الخطي</div>',
                        unsafe_allow_html=True)

            # ✅ إصلاح #10: صوت شرح التبويب
            _tab_voice_intro(
                "nlp",
                "التحسين غير الخطي NLP: يحسّن التركيبة لتعظيم الربح بناءً على "
                "سعر المنتج وتكلفة المكونات، مع احترام احتياجات الطاقة والبروتين."
            )

            scipy_ok = bool(_g("SCIPY_AVAILABLE", False)) and callable(_g("minimize", None))
            if not scipy_ok:
                st.error("⚠️ SCIPY غير مثبتة أو غير متاحة")
            else:
                nc1, nc2 = st.columns(2)
                with nc1:
                    nlp_animal = st.selectbox(
                        "نوع الحيوان:",
                        ["أبقار", "أغنام", "ماعز", "إبل", "خيول", "دواجن", "سمان", "أسماك", "أرانب"],
                        key="nlp_animal_v1111",
                    )
                with nc2:
                    prod_options = {
                        "أبقار": ["حليب_عالي", "حليب_متوسط", "حليب_منخفض", "تسمين_مكثف", "تسمين_عادي", "حمل_أخير", "صيانة"],
                        "أغنام": ["تسمين_مكثف", "تسمين_عادي", "حملان_تيد", "مرضعات", "حامل_أخير", "حامل_متوسط", "صيانة"],
                        "ماعز": ["تسمين_جديان", "تيوس", "حلابة_عالي", "حلابة_متوسط", "حامل_أخير", "صيانة"],
                        "إبل": ["نمو", "تسمين", "حليب", "سباق", "صيانة"],
                        "خيول": ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار", "مرضعات", "صيانة"],
                        "دواجن": ["لاحم", "بياض"],
                        "سمان": ["تسمين", "بياض"],
                        "أسماك": ["بادئ زريعة", "نمو", "تسمين"],
                        "أرانب": ["تسمين", "حليب", "صيانة"],
                    }.get(nlp_animal, ["عام"])
                    nlp_prod = st.selectbox("الحالة:", prod_options, key="nlp_prod_v1111")

                nlp_req = _call_if_exists(
                    "_get_requirement_for_nlp", nlp_animal, nlp_prod,
                    default={"ME": 2500.0, "CP": 15.0, "DP": 11.0},
                ) or {"ME": 2500.0, "CP": 15.0, "DP": 11.0}

                m1, m2 = st.columns(2)
                m1.metric("🎯 ME", f"{float(nlp_req.get('ME', 0.0)):.0f} kcal/kg")
                m2.metric("🎯 CP", f"{float(nlp_req.get('CP', 0.0)):.2f}%")

                active = st.session_state.get("active_formula") or {}
                lookup = _call_if_exists("_get_ingredient_lookup", default={}) or {}
                all_ings = list(lookup.keys())
                default_nlp = [k for k in list(active.keys())[:5] if k in lookup]

                nlp_sel = st.multiselect(
                    "المكونات:", options=all_ings, default=default_nlp,
                    max_selections=10, key="nlp_sel_v1111",
                )

                if len(nlp_sel) >= 2:
                    ing_data = {i: lookup[i] for i in nlp_sel}
                    nlp_prices: Dict[str, float] = {}
                    pcols = st.columns(min(3, len(nlp_sel)))
                    for i, ing in enumerate(nlp_sel):
                        with pcols[i % 3]:
                            nlp_prices[ing] = st.number_input(
                                f"{ing}:", min_value=10.0,
                                value=float((lookup[ing] or {}).get("price", 300.0) or 300.0),
                                step=10.0, key=f"nlp_p_{ing}_v1111",
                            )
                    price_product = st.number_input("💵 سعر المنتج:", 0.5, 100.0, 2.5, 0.1,
                                                     key="nlp_pp_v1111")

                    if st.button("🚀 تشغيل NLP", type="primary",
                                 use_container_width=True, key="nlp_run_v1111"):
                        # ✅ إصلاح #10: صوت بدء NLP
                        _voice("nlp_ui_start",
                               f"بدء التحسين غير الخطي لـ {nlp_animal} — {nlp_prod}")
                        _audit("NLP_RUN",
                               f"{nlp_animal}/{nlp_prod} — {len(nlp_sel)} مادة — سعر {price_product}")
                        with st.spinner("⏳ جاري التحسين..."):
                            result = _call_if_exists(
                                "nlp_optimize_feed",
                                nlp_sel, ing_data, nlp_prices,
                                animal_type=nlp_animal, production_type=nlp_prod,
                                price_product=price_product,
                                default={"success": False, "message": "تعذر تشغيل التحسين"},
                            )
                        if result and result.get("success"):
                            if result.get("warning"):
                                st.warning(result["warning"])
                            st.success(
                                f"✅ ربح: ${float(result.get('max_profit', 0.0)):.4f} | "
                                f"استراتيجية: {result.get('strategy', '—')}"
                            )
                            # ✅ إصلاح #10: صوت النجاح
                            _voice("nlp_ui_done",
                                   f"التحسين انتهى. الربح {float(result.get('max_profit', 0)):.2f}")

                            m1, m2, m3, m4 = st.columns(4)
                            m1.metric("💰 التكلفة", f"${float(result.get('final_cost', 0.0)):.4f}")
                            m2.metric("⚡ ME", f"{float(result.get('final_me', 0.0)):.0f}")
                            m3.metric("🧬 CP", f"{float(result.get('final_cp', 0.0)):.2f}%")
                            m4.metric("📈 الربح", f"${float(result.get('max_profit', 0.0)):.4f}")

                            nlp_formula = result.get("formula") or {}
                            for ing, pct in nlp_formula.items():
                                st.markdown(
                                    f'<div class="formula-item">▪️ <b>{html.escape(str(ing))}:</b> '
                                    f'{float(pct or 0.0):.2f}%</div>',
                                    unsafe_allow_html=True)

                            st.markdown("### 📊 تقييم أولي ومقارنة بالقياسي")
                            nlp_actual = _call_if_exists(
                                "compute_formula_nutrients", nlp_formula, default={}
                            ) or {}
                            me_act = float(nlp_actual.get("SE", 0.0) or 0.0) * 41.0
                            cp_act = float(nlp_actual.get("CP", 0.0) or 0.0)
                            dp_act = float(nlp_actual.get("DP", 0.0) or 0.0)
                            me_std = float(nlp_req.get("ME", 0.0) or 0.0)
                            cp_std = float(nlp_req.get("CP", 0.0) or 0.0)
                            dp_std = float(nlp_req.get("DP", 0.0) or 0.0)

                            cmp_nlp = [
                                {"العنصر": "ME (kcal/kg)", "المعيار": f"{me_std:.0f}",
                                 "المحسوب": f"{me_act:.0f}",
                                 "التقييم": "✅" if me_act >= me_std * 0.9 else "⚠️"},
                                {"العنصر": "CP (%)", "المعيار": f"{cp_std:.2f}",
                                 "المحسوب": f"{cp_act:.2f}",
                                 "التقييم": "✅" if cp_act >= cp_std * 0.95 else "⚠️"},
                                {"العنصر": "DP (%)", "المعيار": f"{dp_std:.2f}",
                                 "المحسوب": f"{dp_act:.2f}",
                                 "التقييم": "✅" if dp_act >= dp_std * 0.95 else "⚠️"},
                            ]
                            st.dataframe(pd.DataFrame(cmp_nlp),
                                         use_container_width=True, hide_index=True)

                            r_col1, r_col2 = st.columns(2)
                            with r_col1:
                                chart_std = {"ME/100": me_std / 100.0, "CP": cp_std, "DP": dp_std}
                                chart_act = {"ME/100": me_act / 100.0, "CP": cp_act, "DP": dp_act}
                                _render_chart_image(
                                    _call_if_exists("create_colorful_bar_chart",
                                                    chart_std, chart_act),
                                    caption="مقارنة ME/CP/DP")
                            with r_col2:
                                _render_chart_image(
                                    _call_if_exists("create_colorful_pie_chart", nlp_formula),
                                    caption="توزيع المكونات")

                            fig_curve = _call_if_exists(
                                "create_nlp_profit_curve", result, nlp_sel,
                                ing_data, nlp_prices
                            )
                            if fig_curve:
                                st.plotly_chart(fig_curve, use_container_width=True)

                            try:
                                pdf_nlp = _call_if_exists(
                                    "generate_nlp_math_pdf", result,
                                    nlp_animal, nlp_prod, nlp_sel, ing_data, nlp_prices
                                )
                                if pdf_nlp:
                                    _call_if_exists(
                                        "render_pdf_download_with_approval",
                                        pdf_bytes=pdf_nlp,
                                        file_name=f"NLP_Full_{nlp_animal}_{datetime.now():%Y%m%d}.pdf",
                                        doc_title=f"NLP — {nlp_animal} — {nlp_prod}",
                                        user_role=role,
                                        user_name=st.session_state.get("chat_username", "مستخدم"),
                                        doc_context={
                                            "الحيوان": nlp_animal, "الحالة": nlp_prod,
                                            "التكلفة": f"${float(result.get('final_cost', 0.0)):.4f}",
                                        },
                                        key_suffix="nlp_v1111",
                                    )
                            except Exception as e:
                                st.warning(f"⚠️ PDF: {e}")
                        else:
                            st.error(f"❌ {(result or {}).get('message', 'فشل التحسين')}")
                            _voice("nlp_ui_fail", "فشل التحسين")
                else:
                    st.info("💡 اختر مكونين على الأقل")
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 🌰 الزيوت ═══

if "🌰 الزيوت" in tab_map:
    with tab_map["🌰 الزيوت"]:
        try:
            st.markdown('<div class="section-title">🌰 مكتبة الزيوت</div>',
                        unsafe_allow_html=True)

            # ✅ إصلاح #11: صوت شرح التبويب
            _tab_voice_intro(
                "oils",
                "مكتبة الزيوت: تعرض معايير إضافة الزيوت لكل حيوان وفق NRC "
                "و Ross 308، مع القيم الغذائية والأسعار."
            )

            max_oil_pct = _g("MAX_OIL_PERCENTAGE", {}) or {}
            if max_oil_pct:
                oil_rows = [
                    {"الحيوان": k,
                     "أقصى %": f"{float(v.get('max', 0.0)):.1f}%",
                     "مثالي %": f"{float(v.get('optimal', 0.0)):.1f}%",
                     "المرجع": v.get("source", "—")}
                    for k, v in max_oil_pct.items()
                    if isinstance(v, dict)
                ]
                if oil_rows:
                    st.dataframe(pd.DataFrame(oil_rows),
                                 use_container_width=True, hide_index=True)

            oils = _call_if_exists("get_oil_ingredients", default={}) or {}
            for ing_name, ing_data in oils.items():
                if not isinstance(ing_data, dict):
                    continue
                with st.expander(f"🌰 {ing_name}"):
                    se_val = float(ing_data.get("SE", 0.0) or 0.0)
                    c1, c2, c3 = st.columns(3)
                    c1.metric("SE", f"{se_val:.0f}")
                    c2.metric("kcal/kg", f"{se_val * 41.0:.0f}")
                    c3.metric("السعر", f"${float(ing_data.get('price', 0.0) or 0.0):.0f}")
                    if ing_data.get("desc"):
                        st.info(f"📝 {ing_data['desc']}")
        except Exception as e:
            st.error(f"⚠️ {e}")
# ═══ 🍼 بدائل الحليب ═══
if "🍼 بدائل الحليب" in tab_map:
    with tab_map["🍼 بدائل الحليب"]:
        try:
            st.markdown('<div class="section-title">🍼 بدائل الحليب</div>',
                        unsafe_allow_html=True)

            # ✅ إصلاح #1: صوت شرح التبويب
            _tab_voice_intro(
                "milk",
                "بدائل الحليب: اختر الحيوان والكمية، ثم فعّل المكونات المطلوبة "
                "لتوليد تركيبة بديل حليب وفق NRC و FAO."
            )

            mr_stds = _g("MILK_REPLACER_STANDARDS", {}) or {}
            mr_ings = _g("MILK_REPLACER_INGREDIENTS", {}) or {}

            if not mr_stds or not mr_ings:
                st.warning("⚠️ بيانات بدائل الحليب غير متوفرة حالياً")
                _voice("milk_no_data", "بيانات بدائل الحليب غير متوفرة")
            else:
                mr1, mr2 = st.columns(2)
                with mr1:
                    mr_a = st.selectbox("الحيوان:", list(mr_stds.keys()), key="mr_a_v1111")
                    mr_v = st.number_input("الكمية (كجم):", 1.0, 10000.0, 100.0, 10.0,
                                            key="mr_v_v1111")
                with mr2:
                    std_mr = mr_stds.get(mr_a, {})
                    st.markdown(
                        f"""<div style="background:#f1f8e9; padding:20px;
                        border-radius:16px; border-right:5px solid #2e7d32;">
                        <b>📊 {html.escape(str(mr_a))}:</b><br>
                        بروتين: {std_mr.get('CP', '—')}% | دهن: {std_mr.get('Fat', '—')}% |
                        لاكتوز: {std_mr.get('Lactose', '—')}%<br>
                        Ca: {std_mr.get('Ca', '—')}% | P: {std_mr.get('P', '—')}%
                    </div>""",
                        unsafe_allow_html=True,
                    )

                mr_sel = []
                cols = st.columns(3)
                for i, (name, data) in enumerate(mr_ings.items()):
                    if not isinstance(data, dict):
                        continue
                    with cols[i % 3]:
                        with st.expander(f"{name}"):
                            st.caption(
                                f"💵 ${float(data.get('price', 0.0)):.2f}/كجم "
                                f"| حد: {float(data.get('max', 0.0)):.1f}%"
                            )
                            if st.checkbox("إضافة", key=f"mr_{name}_v1111"):
                                mr_sel.append(name)

                if st.button("🧪 تركيب", type="primary",
                             use_container_width=True, key="mr_run_v1111"):
                    if len(mr_sel) < 3:
                        st.warning("⚠️ اختر 3 مكونات على الأقل")
                        _voice("milk_too_few",
                               "الرجاء اختيار ثلاثة مكونات على الأقل")
                    else:
                        # ✅ إصلاح #5: صوت + audit قبل البدء
                        _voice("milk_start",
                               f"بدء تركيب بديل حليب لـ {mr_a}. عدد المواد {len(mr_sel)}")
                        _audit("MILK_RUN",
                               f"{mr_a} — {len(mr_sel)} مادة — {mr_v:.0f} كجم")
                        with st.spinner("⏳ جاري التركيب..."):
                            r = _call_if_exists(
                                "formulate_milk_replacer",
                                mr_a, mr_v, mr_sel,
                                default={"success": False,
                                         "message": "تعذر تركيب بديل الحليب"},
                            )
                        if r and r.get("success"):
                            quality = float(r.get("quality_score", 0.0) or 0.0)
                            meets70 = quality >= 70.0
                            bg = "quality-good-v113" if meets70 else "quality-bad-v113"
                            # ✅ إصلاح #5: صوت النجاح
                            _voice("milk_done",
                                   f"بديل الحليب جاهز. الجودة {quality:.0f} في المئة، "
                                   f"التكلفة {float(r.get('cost_per_kg', 0)):.2f} دولار للكيلو")

                            st.markdown(
                                f"""<div class="{bg}">
                                <h3 style="color:{'#1b5e20' if meets70 else '#c62828'};
                                    margin:0;">جودة: {quality:.1f}%</h3>
                                <p>Ca:P = {float(r.get('ca_p_ratio', 0.0)):.2f}</p>
                            </div>""",
                                unsafe_allow_html=True,
                            )
                            if r.get("warning"):
                                st.warning(r["warning"])
                            for ing, pct in (r.get("formula") or {}).items():
                                pct_f = float(pct or 0.0)
                                kg = pct_f * float(mr_v) / 100.0
                                st.markdown(
                                    f'<div class="formula-item">▪️ '
                                    f'<b>{html.escape(str(ing))}:</b> '
                                    f'{pct_f:.2f}% ({kg:.2f} كجم)</div>',
                                    unsafe_allow_html=True,
                                )
                            st.metric("💰 تكلفة 100 كجم",
                                      f"${float(r.get('cost_per_100kg', 0.0)):.2f}")

                            pdf_mr = _call_if_exists("generate_milk_replacer_pdf", r)
                            if pdf_mr:
                                # ✅ إصلاح #4: اسم ملف آمن
                                safe_a = _safe_sanitize(
                                    str(mr_a).split()[0] if mr_a else "Milk", 20
                                ) or "Milk"
                                _call_if_exists(
                                    "render_pdf_download_with_approval",
                                    pdf_bytes=pdf_mr,
                                    file_name=f"Milk_{safe_a}_{datetime.now():%Y%m%d}.pdf",
                                    doc_title=f"بديل حليب — {mr_a}",
                                    user_role=role,
                                    user_name=st.session_state.get("chat_username", "مستخدم"),
                                    doc_context={
                                        "الحيوان": mr_a,
                                        "الجودة": f"{quality:.1f}%",
                                        "الكمية": f"{float(mr_v):.0f} كجم",
                                    },
                                    key_suffix="milk_v1111",
                                )
                        else:
                            st.error(f"❌ {(r or {}).get('message', 'فشل التركيب')}")
                            # ✅ إصلاح #5: صوت الفشل
                            _voice("milk_fail", "فشل تركيب بديل الحليب")
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 📷 OCR ═══
if "📷 OCR" in tab_map:
    with tab_map["📷 OCR"]:
        try:
            st.markdown('<div class="section-title">📷 OCR</div>',
                        unsafe_allow_html=True)

            # ✅ إصلاح #1: صوت شرح التبويب
            _tab_voice_intro(
                "ocr",
                "التعرف الضوئي OCR: ارفع صورة قائمة مكونات وسيقوم النظام "
                "باستخراج النسب تلقائيًا ثم يمكنك تصحيحها يدويًا."
            )

            if not bool(_g("OCR_AVAILABLE", False)):
                st.error("⚠️ pytesseract غير مثبتة")
                _voice("ocr_unavailable",
                       "مكتبة التعرف الضوئي غير مثبتة على هذا النظام")
            else:
                up = st.file_uploader("ارفع الصورة:",
                                       type=["jpg", "jpeg", "png"],
                                       key="ocr_upload_v1111")
                if up:
                    uploaded = up.read()
                    # ✅ إصلاح #3: فحص أن البايتات غير فارغة
                    if not uploaded:
                        st.warning("⚠️ الملف فارغ")
                        _voice("ocr_empty_file", "الملف المرفوع فارغ")
                    else:
                        # ملاحظة: _render_chart_image يقبل bytes ويستخدم st.image
                        # داخليًا — يعمل صحيحًا لكن التسمية غير دقيقة.
                        _render_chart_image(uploaded, caption="الصورة المرفوعة")

                        if st.button("🔍 تحليل", type="primary",
                                     use_container_width=True, key="ocr_run_v1111"):
                            # ✅ إصلاح #1: صوت البدء
                            _voice("ocr_start",
                                   f"بدء تحليل الصورة بحجم {len(uploaded) // 1024} كيلوبايت")
                            _audit("OCR_RUN", f"{len(uploaded)} bytes")
                            with st.spinner("🔬 جاري التحليل..."):
                                result = _call_if_exists(
                                    "extract_ingredients_from_image",
                                    uploaded,
                                    default={"success": False, "count": 0,
                                             "message": "تعذر استخراج النص"},
                                )
                            if result and result.get("success") and int(result.get("count", 0)) > 0:
                                ings = result.get("ingredients") or {}
                                # ✅ إصلاح #1: صوت النجاح
                                _voice("ocr_done",
                                       f"تم استخراج {result['count']} مادة من الصورة")
                                st.success(f"✅ {result['count']} مادة")
                                nut = _call_if_exists(
                                    "compute_formula_nutrients", ings, default={}
                                ) or {}
                                st.dataframe(
                                    pd.DataFrame(
                                        [{"المادة": k, "النسبة": v}
                                         for k, v in ings.items()]
                                    ),
                                    use_container_width=True, hide_index=True,
                                )
                                n1, n2, n3, n4 = st.columns(4)
                                n1.metric("CP", f"{float(nut.get('CP', 0.0)):.2f}%")
                                n2.metric("DP", f"{float(nut.get('DP', 0.0)):.2f}%")
                                n3.metric("SE", f"{float(nut.get('SE', 0.0)):.1f}")
                                n4.metric("NDF", f"{float(nut.get('NDF', 0.0)):.2f}%")

                                with st.expander("✏️ تصحيح", expanded=True):
                                    corrected = _call_if_exists(
                                        "render_ocr_correction_ui", ings
                                    )
                                    if st.button("✅ تطبيق", type="primary",
                                                 use_container_width=True,
                                                 key="ocr_apply_v1111"):
                                        if corrected:
                                            st.session_state["last_ocr_result"] = corrected
                                            st.session_state["last_ocr_nutrients"] = _call_if_exists(
                                                "compute_formula_nutrients",
                                                corrected, default={}
                                            )
                                            _voice("ocr_applied",
                                                   f"تم تطبيق {len(corrected)} مادة مصححة")
                                            _audit("OCR_APPLIED",
                                                   f"{len(corrected)} مادة")
                                            st.success("✅")
                                            st.rerun()

                                try:
                                    pdf_gen_obj = _g("pdf_gen", None)
                                    if pdf_gen_obj and hasattr(pdf_gen_obj, "generate_ocr_report"):
                                        pdf_ocr = pdf_gen_obj.generate_ocr_report(
                                            ings, nut, raw_text=result.get("raw_text", "")
                                        )
                                        _call_if_exists(
                                            "render_pdf_download_with_approval",
                                            pdf_bytes=pdf_ocr,
                                            file_name=f"OCR_{datetime.now():%Y%m%d}.pdf",
                                            doc_title="تحليل OCR — صورة",
                                            user_role=role,
                                            user_name=st.session_state.get(
                                                "chat_username", "مستخدم"
                                            ),
                                            doc_context={
                                                "عدد المواد": str(result["count"])
                                            },
                                            key_suffix="ocr_v1111",
                                        )
                                except Exception as e:
                                    st.warning(f"⚠️ PDF: {e}")
                            else:
                                st.warning(
                                    f"⚠️ {(result or {}).get('message', 'لم يتم العثور على مكونات')}"
                                )
                                # ✅ إصلاح #1: صوت الفشل
                                _voice("ocr_fail",
                                       "لم يتم العثور على مكونات في الصورة")
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 🏗️ الحظائر 3D ═══
if "🏗️ الحظائر 3D" in tab_map:
    with tab_map["🏗️ الحظائر 3D"]:
        try:
            st.markdown('<div class="section-title">🏗️ مصمم الحظائر 3D</div>',
                        unsafe_allow_html=True)

            # ✅ إصلاح #1: صوت شرح التبويب
            _tab_voice_intro(
                "barn",
                "مصمم الحظائر: اختر بين حظيرة قياسية أو مربط خيول علمي، "
                "أدخل العدد ليتم حساب الأبعاد والتهوية والتكاليف مع مجسم ثلاثي الأبعاد."
            )

            barn_mode = st.radio(
                "نوع الحساب:",
                ["🏠 حظيرة قياسية", "🐎 مربط خيول علمي"],
                horizontal=True, key="barn_mode_v1111",
            )

            # ✅ إصلاح #7: صوت عند تبديل النمط (يُقرأ عند الحاجة)
            if "🐎" in barn_mode:
                _voice("barn_mode_horse", "اخترت مربط الخيول العلمي")

            horse_stall_sci = _g("HORSE_STALL_SCIENCE", {}) or {}
            horse_barn_sci = _g("HORSE_BARN_SCIENCE", {}) or {}
            barn_stds = _g("BARN_DESIGN_STANDARDS", {}) or {}

            if "🐎" in barn_mode:
                st.markdown("### 🐎 مربط خيول علمي (NRC 2007 + MWPS-1)")
                if not horse_stall_sci:
                    st.warning("⚠️ معايير مربط الخيول غير متوفرة")
                    _voice("barn_no_data", "معايير مربط الخيول غير متوفرة")
                else:
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        horse_count = st.number_input(
                            "🔢 عدد الخيول:", 1, 100, 10, 1, key="horse_count_v1111"
                        )
                    with c2:
                        stall_type = st.selectbox(
                            "📦 نوع المربط:",
                            list(horse_stall_sci.keys()),
                            format_func=lambda k: (
                                f"{horse_stall_sci[k].get('name_ar', k)} — "
                                f"{horse_stall_sci[k].get('width', 0)}×"
                                f"{horse_stall_sci[k].get('length', 0)} م"
                            ),
                            key="stall_type_v1111",
                        )
                    with c3:
                        include_service = st.checkbox("🚿 خدمات", value=True,
                                                       key="service_v1111")

                    if st.button("🏗️ حساب المربط", type="primary",
                                 use_container_width=True, key="horse_calc_v1111"):
                        # ✅ إصلاح #1: صوت البدء
                        _voice("horse_barn_start",
                               f"بدء حساب مربط علمي لـ {horse_count} حصان")
                        _audit("HORSE_BARN_RUN",
                               f"{horse_count} حصان — {stall_type}")
                        dims = _call_if_exists(
                            "calculate_horse_barn_scientific",
                            horse_count, stall_type, include_service,
                        )
                        if dims:
                            st.session_state["horse_barn_dims"] = dims
                            _voice("horse_barn_done",
                                   f"تم الحساب. المساحة "
                                   f"{dims.get('total_area_m2', 0):.0f} متر مربع، "
                                   f"التكلفة {dims.get('cost_total_usd', 0):.0f} دولار")
                        else:
                            _voice("horse_barn_fail", "فشل حساب مربط الخيول")

                    if st.session_state.get("horse_barn_dims"):
                        dims = st.session_state["horse_barn_dims"]
                        st.markdown(
                            f"""<div class="physio-card">
                            <h4>🐎 {html.escape(str(dims.get('stall_type_ar', '')))}</h4>
                            <p style="color:#1a237e; font-size:1.1rem; font-weight:700; margin:0;">
                                {html.escape(str(dims.get('stall_dimensions', '')))} | المساحة: {dims.get('stall_area_m2', 0)} م²
                            </p>
                            <p style="color:#555; margin:8px 0 0 0;">📖 {html.escape(str(dims.get('reference', '')))}</p>
                        </div>""",
                            unsafe_allow_html=True,
                        )

                        eqs = _call_if_exists("get_reference_equations",
                                               "خيول", "مربط", default={})
                        if eqs:
                            with st.expander("📐 معادلات المربط", expanded=False):
                                if eqs.get("source"):
                                    st.markdown(f"**📖 {eqs['source']}**")
                                for k, v in eqs.items():
                                    if k in ("source", "example"):
                                        continue
                                    st.markdown(f"- **{k}:** {v}")

                        st.markdown("### 📐 الأبعاد الكلية")
                        k1, k2, k3, k4 = st.columns(4)
                        k1.metric("📏 المساحة", f"{dims.get('total_area_m2', 0)} م²")
                        k2.metric("📐 الأبعاد",
                                   f"{dims.get('building_length_m', 0)}×"
                                   f"{dims.get('building_width_m', 0)} م")
                        k3.metric("🏔️ الارتفاع", f"{dims.get('building_height_m', 0)} م")
                        k4.metric("📦 الحجم", f"{dims.get('volume_m3', 0)} م³")

                        k5, k6, k7, k8 = st.columns(4)
                        k5.metric("🐎 مربطات",
                                   f"{dims.get('num_horses', 0)} "
                                   f"({dims.get('rows_count', 0)} صف × "
                                   f"{dims.get('stalls_per_row', 0)})")
                        k6.metric("🚪 الممر", f"{dims.get('aisle_width_m', 0)} م")
                        k7.metric("🍽️ معالف", f"{dims.get('feeders_count', 0)}")
                        k8.metric("💧 سقايات", f"{dims.get('drinkers_count', 0)}")

                        st.markdown("### 🌀 التهوية")
                        v1, v2, v3, v4 = st.columns(4)
                        v1.metric("💨 الصيف",
                                   f"{float(dims.get('vent_summer_m3h', 0)):,.0f} م³/س")
                        v2.metric("💨 الشتاء",
                                   f"{float(dims.get('vent_winter_m3h', 0)):,.0f} م³/س")
                        v3.metric("🌀 مراوح نفق", f"{dims.get('tunnel_fans_count', 0)}")
                        v4.metric("🌀 مراوح جانبية", f"{dims.get('side_fans_count', 0)}")

                        st.markdown("### 🚪 الأبواب والنوافذ والفرشة")
                        d1, d2, d3, d4 = st.columns(4)
                        d1.metric("🚪 الأبواب",
                                   f"{dims.get('doors_count', 0)} × "
                                   f"{dims.get('door_dimensions', '')}")
                        d2.metric("🪟 النوافذ", f"{dims.get('window_area_m2', 0)} م²")
                        d3.metric("🧱 الحاجز",
                                   f"{horse_barn_sci.get('front_partition_m', '—')} م")
                        d4.metric("🛏️ الفرشة",
                                   f"{dims.get('bedding_cm', 0)} سم "
                                   f"({dims.get('bedding_m3', 0)} م³)")

                        st.markdown("### 🏗️ المجسم 3D (إسطبلات كاملة)")
                        try:
                            fig3d = _call_if_exists("create_barn_3d_figure", dims)
                            if fig3d:
                                st.plotly_chart(fig3d, use_container_width=True)
                        except Exception as e:
                            st.warning(f"⚠️ 3D: {e}")

                        st.markdown("### 💰 التكاليف")
                        cost_data = {
                            "الهيكل": float(dims.get("cost_structure_usd", 0) or 0),
                            "السقف": float(dims.get("cost_roof_usd", 0) or 0),
                            "المربطات": float(dims.get("cost_stalls_usd", 0) or 0),
                            "الممر": float(dims.get("cost_aisle_floor_usd", 0) or 0),
                            "الخدمات": float(dims.get("cost_service_usd", 0) or 0),
                            "التهوية": float(dims.get("cost_ventilation_usd", 0) or 0),
                            "الإضاءة": float(dims.get("cost_lighting_usd", 0) or 0),
                            "النوافذ": float(dims.get("cost_windows_usd", 0) or 0),
                        }
                        cost_df = pd.DataFrame(
                            [{"البند": k, "التكلفة ($)": f"${v:,.0f}"}
                             for k, v in cost_data.items()]
                        )
                        st.dataframe(cost_df, use_container_width=True, hide_index=True)
                        st.metric("💰 إجمالي",
                                   f"${float(dims.get('cost_total_usd', 0) or 0):,.0f}")

                        try:
                            pdf_b = _call_if_exists("generate_barn_pdf_report", dims)
                            if pdf_b:
                                _call_if_exists(
                                    "render_pdf_download_with_approval",
                                    pdf_bytes=pdf_b,
                                    file_name=f"Horse_Barn_{horse_count}_{datetime.now():%Y%m%d}.pdf",
                                    doc_title=f"مربط خيول — {horse_count} حصان",
                                    user_role=role,
                                    user_name=st.session_state.get("chat_username", "مستخدم"),
                                    doc_context={
                                        "عدد الخيول": str(horse_count),
                                        "نوع المربط": dims.get("stall_type_ar", ""),
                                        "المساحة": f"{dims.get('total_area_m2', 0)} م²",
                                    },
                                    key_suffix="horse_barn_v1111",
                                )
                        except Exception as e:
                            st.error(f"⚠️ PDF: {e}")
            else:
                if not barn_stds:
                    st.warning("⚠️ معايير الحظائر غير متوفرة")
                    _voice("barn_no_data", "معايير الحظائر غير متوفرة")
                else:
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        barn_a = st.selectbox(
                            "🐾 الحيوان:",
                            list(barn_stds.keys()),
                            format_func=lambda k: barn_stds[k].get("name_ar", k),
                            key="barn_animal_v1111",
                        )
                    with c2:
                        barn_c = st.number_input("🔢 العدد:", 1, 100000, 1000, 50,
                                                  key="barn_count_v1111")
                    with c3:
                        barn_s = st.selectbox("🏠 النظام:",
                                               ["أرضي مفتوح", "بطاريات"],
                                               key="barn_system_v1111")

                    _voice("barn_regular_show",
                           f"حساب حظيرة {barn_stds.get(barn_a, {}).get('name_ar', barn_a)} "
                           f"لعدد {barn_c}")

                    dims = _call_if_exists("calculate_barn_dimensions",
                                            barn_a, barn_c, barn_s)
                    if dims:
                        k1, k2, k3, k4 = st.columns(4)
                        k1.metric("📏 المساحة", f"{dims.get('total_area_m2', 0)} م²")
                        k2.metric("📐 الأبعاد",
                                   f"{dims.get('length_m', 0)}×{dims.get('width_m', 0)} م")
                        k3.metric("🏔️ القمة", f"{dims.get('ridge_height_m', 0)} م")
                        k4.metric("📦 الحجم", f"{dims.get('volume_m3', 0)} م³")

                        v1, v2, v3, v4 = st.columns(4)
                        v1.metric("🌀 مراوح نفق", f"{dims.get('tunnel_fans_count', 0)}")
                        v2.metric("🌀 مراوح جانبية", f"{dims.get('side_fans_count', 0)}")
                        v3.metric(
                            "❄️ ألواح تبريد",
                            f"{dims.get('cooling_pad_area_m2', 0)} م²"
                            if dims.get("cooling_pad_enabled") else "—",
                        )
                        v4.metric("💧 ماء/يوم",
                                   f"{float(dims.get('water_per_day_L', 0) or 0):,.0f} لتر")

                        fig3d = _call_if_exists("create_barn_3d_figure", dims)
                        if fig3d:
                            st.plotly_chart(fig3d, use_container_width=True)

                        try:
                            pdf_b = _call_if_exists("generate_barn_pdf_report", dims)
                            if pdf_b:
                                _call_if_exists(
                                    "render_pdf_download_with_approval",
                                    pdf_bytes=pdf_b,
                                    file_name=f"Barn_{barn_a}_{datetime.now():%Y%m%d}.pdf",
                                    doc_title=f"حظيرة {barn_a} — {barn_c} رأس",
                                    user_role=role,
                                    user_name=st.session_state.get("chat_username", "مستخدم"),
                                    doc_context={
                                        "الحيوان": barn_a,
                                        "العدد": str(barn_c),
                                        "المساحة": f"{dims.get('total_area_m2', 0)} م²",
                                    },
                                    key_suffix="barn_v1111",
                                )
                        except Exception as e:
                            st.error(f"⚠️ PDF: {e}")
        except Exception as e:
            st.error(f"⚠️ {e}")
            with st.expander("التفاصيل"):
                st.code(traceback.format_exc())


# ═══ 📊 الجدوى ═══
if "📊 الجدوى" in tab_map:
    with tab_map["📊 الجدوى"]:
        try:
            st.markdown('<div class="section-title">📊 دراسة الجدوى</div>',
                        unsafe_allow_html=True)

            # ✅ إصلاح #1: صوت شرح التبويب
            _tab_voice_intro(
                "feasibility",
                "دراسة الجدوى: اختر النوع — فنية أو اقتصادية — لرؤية الأبعاد "
                "والتكاليف والإيرادات التقديرية."
            )

            barn_stds = _g("BARN_DESIGN_STANDARDS", {}) or {}
            if not barn_stds:
                st.warning("⚠️ معايير الجدوى غير متوفرة")
                _voice("feas_no_data", "معايير الجدوى غير متوفرة")
            else:
                mode = st.radio("النوع:",
                                 ["🔬 فنية", "💰 اقتصادية"],
                                 horizontal=True, key="feas_mode_v1111")
                # ✅ صوت تبديل النمط
                if "اقتصادية" in mode:
                    _voice("feas_mode_econ", "دراسة الجدوى الاقتصادية")
                else:
                    _voice("feas_mode_tech", "دراسة الجدوى الفنية")

                f1, f2 = st.columns(2)
                fp = 350.0
                pp = 2.5
                with f1:
                    # ملاحظة #9: هذه القائمة تعرض مفاتيح BARN_DESIGN_STANDARDS
                    # الكاملة (بما فيها مثل "دواجن_لاحم"). للتبسيط في دراسة الجدوى
                    # نقبل هذا كمستوى أول. يمكن لاحقًا تصفيتها إلى الحيوان فقط.
                    feas_k = st.selectbox(
                        "الحيوان:",
                        list(barn_stds.keys()),
                        format_func=lambda k: barn_stds[k].get("name_ar", k),
                        key="feas_animal_v1111",
                    )
                    feas_c = st.number_input("العدد:", 1, 100000, 1000, 50,
                                              key="feas_count_v1111")
                with f2:
                    if "اقتصادية" in mode:
                        fp = st.number_input("💵 سعر العلف ($/طن):",
                                              50.0, 5000.0, 350.0, 10.0,
                                              key="feas_fp_v1111")
                        pp = st.number_input("💵 سعر المنتج ($/كجم):",
                                              0.1, 10000.0, 2.5, 0.1,
                                              key="feas_pp_v1111")

                dims = _call_if_exists("calculate_barn_dimensions", feas_k, feas_c)
                if dims:
                    fc1, fc2, fc3, fc4 = st.columns(4)
                    fc1.metric("📏 المساحة", f"{dims.get('total_area_m2', 0)} م²")
                    fc2.metric("📦 الحجم", f"{dims.get('volume_m3', 0)} م³")
                    fc3.metric("💧 ماء/يوم",
                                f"{float(dims.get('water_per_day_L', 0) or 0):,.0f} لتر")
                    fc4.metric("💰 تكلفة الحظيرة",
                                f"${float(dims.get('cost_total_usd', 0) or 0):,.0f}")

                    if "اقتصادية" in mode:
                        est_feed_tons = float(feas_c) * 0.08 * 30.0 / 1000.0
                        est_prod_kg = float(feas_c) * 1.8
                        est_feed_cost = est_feed_tons * float(fp)
                        est_rev = est_prod_kg * float(pp)
                        e1, e2, e3 = st.columns(3)
                        e1.metric("🌾 علف تقديري/دورة", f"{est_feed_tons:.1f} طن")
                        e2.metric("💵 تكلفة علف تقديرية", f"${est_feed_cost:,.0f}")
                        e3.metric("📈 إيراد تقديري", f"${est_rev:,.0f}")

                        # ✅ صوت النتيجة الاقتصادية
                        _voice("feas_econ_done",
                               f"إيراد تقديري {est_rev:.0f} دولار، "
                               f"تكلفة علف {est_feed_cost:.0f} دولار")
                        _audit("FEAS_ECON",
                               f"{feas_k} — {feas_c} — إيراد={est_rev:.0f}")
                    else:
                        _voice("feas_tech_done",
                               f"المساحة {dims.get('total_area_m2', 0):.0f} متر مربع")
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 🐔 المزارع ═══
if "🐔 المزارع" in tab_map:
    with tab_map["🐔 المزارع"]:
        try:
            st.markdown('<div class="section-title">🐔 إدارة المزارع</div>',
                        unsafe_allow_html=True)

            # ✅ إصلاح #1: صوت شرح التبويب
            _tab_voice_intro(
                "farms",
                "إدارة المزارع: أنشئ مزرعة جديدة ثم سجّل قراءات يومية "
                "لمتابعة نسبة الحيوية ومتوسط الوزن."
            )

            farms = st.session_state.setdefault("broiler_farms", {})
            with st.form("new_farm_v1111", clear_on_submit=True):
                c1, c2 = st.columns(2)
                with c1:
                    nf_name = st.text_input("اسم المزرعة *", key="nf_n_v1111")
                    nf_strain = st.selectbox("السلالة",
                                              ["Ross 308", "Cobb 500"],
                                              key="nf_s_v1111")
                with c2:
                    nf_birds = st.number_input("الطيور:", 100, 100000, 1000, 50,
                                                key="nf_b_v1111")
                    nf_date = st.date_input("التاريخ", key="nf_d_v1111")
                if (st.form_submit_button("💾 حفظ", type="primary",
                                          use_container_width=True)
                        and nf_name.strip()):
                    clean_name = nf_name.strip()
                    if clean_name not in farms:
                        farms[clean_name] = {
                            "strain": nf_strain,
                            "start_birds": int(nf_birds),
                            "start_date": str(nf_date),
                            "records": [],
                        }
                        # ✅ إصلاح #8: صوت + audit
                        _voice("farm_saved",
                               f"تم حفظ مزرعة {clean_name} بسلالة {nf_strain} "
                               f"و {nf_birds} طائر")
                        _audit("FARM_SAVED",
                               f"{clean_name} — {nf_strain} — {nf_birds} طائر")
                        st.success(f"✅ {clean_name}")
                        st.rerun()
                    else:
                        st.warning("⚠️ موجودة")
                        _voice("farm_exists", "المزرعة موجودة مسبقًا")

            if farms:
                sel = st.selectbox("اختر مزرعة:", list(farms.keys()),
                                    key="farm_sel_v1111")
                farm = farms[sel]
                safe_sel_key = abs(hash(sel)) % 1000000
                st.markdown(f"### 📝 {html.escape(str(farm.get('strain', '')))} — قراءة يومية")
                with st.form(f"rec_{safe_sel_key}_v1111"):
                    rc = st.columns(3)
                    with rc[0]:
                        age = st.number_input("العمر", 1, 60, 1,
                                               key=f"r_age_{safe_sel_key}")
                    with rc[1]:
                        alive = st.number_input(
                            "حي", 0,
                            int(farm.get("start_birds", 1000)),
                            value=int(farm.get("start_birds", 1000)),
                            key=f"r_alive_{safe_sel_key}",
                        )
                    with rc[2]:
                        wt = st.number_input("وزن (كجم)", 0.01, 5.0, 0.045, 0.005,
                                              key=f"r_wt_{safe_sel_key}")
                    if st.form_submit_button("➕ تسجيل", type="primary",
                                              use_container_width=True):
                        farm.setdefault("records", []).append({
                            "date": str(datetime.now().date()),
                            "age": int(age),
                            "alive": int(alive),
                            "wt": float(wt),
                        })
                        # ✅ إصلاح #8: صوت + audit
                        _voice("farm_record_saved",
                               f"تم تسجيل قراءة اليوم {age}: "
                               f"{alive} حي، الوزن {wt:.3f} كجم")
                        _audit("FARM_RECORD", f"{sel} — age={age} — alive={alive}")
                        st.success("✅")
                        st.rerun()

                if farm.get("records"):
                    latest = farm["records"][-1]
                    start_b = max(1, int(farm.get("start_birds", 1)))
                    liv = float(latest.get("alive", 0)) / start_b * 100.0
                    m = st.columns(3)
                    m[0].metric("🐦 حيوية", f"{liv:.1f}%")
                    m[1].metric("⚖️ الوزن", f"{float(latest.get('wt', 0.0)):.3f} كجم")
                    m[2].metric("📅 العمر", f"{latest.get('age', 0)} يوم")
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ تبويبات المالك ═══
if role == "owner":
    if "🏭 المستودعات" in tab_map:
        with tab_map["🏭 المستودعات"]:
            try:
                st.markdown('<div class="section-title">🏭 المستودعات</div>',
                            unsafe_allow_html=True)
                _tab_voice_intro(
                    "warehouse",
                    "المستودعات: عرض وتحديث كميات المواد الخام في المخزون "
                    "مع تحديد الحد الأدنى للتنبيه."
                )
                inv = st.session_state.setdefault("inventory", {})
                q = [float(v.get("quantity", 0.0) or 0.0)
                     for v in inv.values() if isinstance(v, dict)]
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("📦 المواد", len(inv))
                c2.metric("🟢 آمنة", sum(1 for x in q if x >= 5.0))
                c3.metric("🟡 منخفضة", sum(1 for x in q if 0.0 < x < 5.0))
                c4.metric("🔴 نافذة", sum(1 for x in q if x <= 0.0))

                inv_df = pd.DataFrame([
                    {"المادة": name,
                     "الكمية (طن)": float(inv[name].get("quantity", 0.0) or 0.0),
                     "الحد الأدنى": float(inv[name].get("min_threshold", 0.0) or 0.0)}
                    for name in inv.keys()
                    if isinstance(inv[name], dict)
                ])
                edited = st.data_editor(
                    inv_df, use_container_width=True, hide_index=True,
                    column_config={
                        "المادة": st.column_config.TextColumn(disabled=True),
                        "الكمية (طن)": st.column_config.NumberColumn(
                            min_value=0.0, step=1.0),
                        "الحد الأدنى": st.column_config.NumberColumn(
                            min_value=0.0, step=1.0),
                    },
                    key="inv_editor_v1111",
                )
                if st.button("💾 حفظ", type="primary",
                             use_container_width=True, key="inv_save_v1111"):
                    updated = 0
                    for _, r in edited.iterrows():
                        name = r["المادة"]
                        if name in inv:
                            inv[name]["quantity"] = float(r["الكمية (طن)"] or 0.0)
                            inv[name]["min_threshold"] = float(r["الحد الأدنى"] or 0.0)
                            updated += 1
                    # ✅ إصلاح #8: صوت + audit
                    _voice("warehouse_saved",
                           f"تم حفظ {updated} مادة في المخزون")
                    _audit("WAREHOUSE_SAVED", f"{updated} مادة")
                    st.success("✅")
                    st.rerun()
            except Exception as e:
                st.error(f"⚠️ {e}")

    if "📋 طلبات PDF" in tab_map:
        with tab_map["📋 طلبات PDF"]:
            try:
                _call_if_exists("render_pdf_requests_admin")
            except Exception as e:
                st.error(f"⚠️ {e}")
                with st.expander("التفاصيل"):
                    st.code(traceback.format_exc())

    if "🧾 الفواتير" in tab_map:
        with tab_map["🧾 الفواتير"]:
            try:
                st.markdown('<div class="section-title">🧾 الفواتير</div>',
                            unsafe_allow_html=True)
                _tab_voice_intro(
                    "invoices",
                    "نظام الفواتير: قيد الإنشاء. سيتم إضافة إصدار "
                    "فواتير كاملة مع أرقام ضريبية قريبًا."
                )
                st.info("💡 نظام فواتير كامل — قيد الإنشاء في إصدار قادم")
            except Exception as e:
                st.error(f"⚠️ {e}")

    if "🖨️ الديباجة" in tab_map:
        with tab_map["🖨️ الديباجة"]:
            try:
                st.markdown('<div class="section-title">🖨️ الديباجة</div>',
                            unsafe_allow_html=True)
                _tab_voice_intro(
                    "letterhead",
                    "الديباجة الرسمية: معاينة رأس الورق الرسمي للمنصة "
                    "مع اسم المشرف والتاريخ والدعاء."
                )
                st.markdown(
                    f"""<div style="border:3px solid #1b5e20;
                    padding:50px 30px; border-radius:15px;
                    background:linear-gradient(135deg,#f1f8e9,#e8f5e9);
                    direction:rtl; text-align:center;">
                    <h1 style="color:#1b5e20;">{html.escape(str(_g("APP_NAME", "تاور نولجي")))}</h1>
                    <h3 style="color:#1565C0;">{html.escape(str(_g("APP_TAGLINE", "")))}</h3>
                    <h2 style="color:#c62828;">{html.escape(str(_g("SUPERVISOR", "")))}</h2>
                    <p style="color:#0d47a1;">{html.escape(str(_g("SUPERVISOR_TITLE", "")))}</p>
                    <p>📅 {datetime.now():%Y-%m-%d}</p>
                    <p style="color:#c62828;">🤲 {html.escape(str(_g("DUA_SHORT", "")))} 🤲</p>
                </div>""",
                    unsafe_allow_html=True,
                )
            except Exception as e:
                st.error(f"⚠️ {e}")

    if "📈 التحليلات" in tab_map:
        with tab_map["📈 التحليلات"]:
            try:
                st.markdown('<div class="section-title">📈 التحليلات</div>',
                            unsafe_allow_html=True)
                _tab_voice_intro(
                    "analytics",
                    "التحليلات: لوحة إحصائية لعدد الخلطات والمزارع "
                    "والمواد في المخزون."
                )
                history = st.session_state.get("formulation_history", [])
                m1, m2, m3 = st.columns(3)
                m1.metric("🧬 خلطات", len(history))
                m2.metric("🐔 مزارع", len(st.session_state.get("broiler_farms", {})))
                m3.metric("📦 مواد", len(st.session_state.get("inventory", {})))
                if history:
                    st.dataframe(pd.DataFrame(history),
                                 use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"⚠️ {e}")
                # ═══ 💬 غرفة التواصل ═══
if "💬 غرفة التواصل" in tab_map:
    with tab_map["💬 غرفة التواصل"]:
        try:
            st.markdown('<div class="section-title">💬 غرفة التواصل</div>',
                        unsafe_allow_html=True)
            st.caption("🔒 نقاش علمي — مشاركة العلفة والنتائج")

            # ✅ إصلاح #1: صوت شرح التبويب
            _tab_voice_intro(
                "chat",
                "غرفة التواصل: نقاش علمي واقتصادي بين المستخدمين، "
                "مع إمكانية إرفاق التركيبة الحالية للرسالة."
            )

            rooms = dict(_call_if_exists("_load_chat_rooms", default={}) or {})
            for dr in ["🌾 النقاش العام", "🧬 نقاش علمي", "💰 نقاش اقتصادي"]:
                if dr not in rooms:
                    rooms[dr] = []
            _call_if_exists("_save_chat_rooms", rooms)

            c1, c2, c3 = st.columns([0.5, 0.25, 0.25])
            with c1:
                current_room = st.selectbox("🏠 الغرفة:", list(rooms.keys()),
                                             key="comm_room_v1111")
            with c2:
                if role in ("owner", "specialist"):
                    if st.button("➕ غرفة جديدة", use_container_width=True,
                                 key="comm_new_v1111"):
                        st.session_state["show_new_room"] = True
            with c3:
                if role == "owner" and st.button("🗑️ حذف",
                                                   use_container_width=True,
                                                   key="comm_del_v1111"):
                    # ✅ إصلاح #4: تحذير واضح عند محاولة حذف آخر غرفة
                    if len(rooms) <= 1:
                        st.warning("⚠️ لا يمكن حذف آخر غرفة")
                        _voice("chat_delete_last", "لا يمكن حذف آخر غرفة في المنتدى")
                    elif current_room in rooms:
                        del rooms[current_room]
                        _call_if_exists("_save_chat_rooms", rooms)
                        _voice("chat_room_deleted",
                               f"تم حذف الغرفة {current_room}")
                        _audit("CHAT_ROOM_DELETED", current_room)
                        st.rerun()

            if st.session_state.get("show_new_room"):
                nr = st.text_input("اسم الغرفة:", key="comm_nr_v1111")
                if st.button("إنشاء", key="comm_nr_btn_v1111") and nr.strip():
                    clean_nr = nr.strip()[:40]
                    if _call_if_exists("create_chat_room", clean_nr, default=False):
                        st.session_state["show_new_room"] = False
                        # ✅ إصلاح #5: صوت + audit
                        _voice("chat_room_created",
                               f"تم إنشاء الغرفة {clean_nr}")
                        _audit("CHAT_ROOM_CREATED", clean_nr)
                        st.rerun()
                    else:
                        st.warning("⚠️ اسم الغرفة مكرر أو غير صالح")
                        _voice("chat_room_duplicate", "اسم الغرفة مكرر أو غير صالح")

            username = _call_if_exists(
                "_safe_username",
                default=st.session_state.get("chat_username", "مستخدم"),
            )
            msgs = (rooms.get(current_room) or [])[-80:]
            st.caption(f"👤 {username} | 🏠 {current_room} | عدد: {len(msgs)}")

            # ✅ إصلاح #11: صوت عند وصول رسالة جديدة
            if msgs:
                last_msg = msgs[-1]
                last_msg_id = f"{last_msg.get('user','')}|{last_msg.get('ts','')}|{last_msg.get('msg','')[:30]}"
                seen_key = f"_chat_seen_{current_room}"
                if st.session_state.get(seen_key) != last_msg_id:
                    prev_id = st.session_state.get(seen_key)
                    st.session_state[seen_key] = last_msg_id
                    if prev_id is not None and last_msg.get("user") != username:
                        _voice("chat_new_message",
                               f"رسالة جديدة من {last_msg.get('user','مجهول')}")

            chat_html = (
                '<div style="background:#fafafa; padding:15px; border-radius:14px; '
                'height:450px; overflow-y:auto; border:1px solid #e0e0e0; direction:rtl;">'
            )
            if not msgs:
                chat_html += '<p style="text-align:center;color:#999;">لا رسائل — كن أول من يكتب 👋</p>'
            for m in msgs:
                is_mine = m.get("user") == username
                role_icon = {"owner": "👑", "specialist": "🔬", "guest": "👥"}.get(
                    m.get("role", "guest"), ""
                )
                bg = "#dcedc8" if is_mine else "#e3f2fd"
                nc = "#1b5e20" if is_mine else "#1565c0"
                safe_user = html.escape(str(m.get("user", "")))
                safe_ts = html.escape(str(m.get("ts", "")))
                safe_msg = html.escape(str(m.get("msg", ""))).replace("\n", "<br>")
                chat_html += (
                    f'<div style="background:{bg}; padding:8px 14px; border-radius:10px; '
                    f'margin-bottom:6px; border-right:3px solid {nc};">'
                    f'<b style="color:{nc};">{role_icon} {safe_user}</b> '
                    f'<small style="color:#888;">{safe_ts}</small><br>'
                    f'<span style="white-space:pre-wrap;">{safe_msg}</span></div>'
                )
            chat_html += "</div>"
            st.markdown(chat_html, unsafe_allow_html=True)

            # ✅ إصلاح #2: مفتاح ثابت عبر الجلسات بدل hash() غير الحتمي
            try:
                _room_hash_src = f"{current_room}|{username}".encode("utf-8")
                safe_room_key = int(hashlib.md5(_room_hash_src).hexdigest()[:8], 16) % 1000000
            except Exception:
                safe_room_key = abs(sum(ord(c) for c in str(current_room))) % 1000000

            with st.form(f"comm_form_{safe_room_key}_v1111", clear_on_submit=True):
                msg_text = st.text_area("✍️ رسالتك:", height=80,
                                         key=f"comm_msg_{safe_room_key}_v1111")
                cc1, cc2 = st.columns([0.75, 0.25])
                with cc1:
                    share_formula = st.checkbox("📎 إرفاق التركيبة", value=False,
                                                 key="comm_attach_v1111")
                with cc2:
                    send = st.form_submit_button("📤 إرسال", type="primary",
                                                  use_container_width=True)
                if send:
                    # ✅ إصلاح #3: تحقق قبل الإرسال
                    if not msg_text.strip() and not share_formula:
                        st.warning("⚠️ اكتب رسالة أو فعّل إرفاق التركيبة")
                        _voice("chat_empty_send",
                               "الرجاء كتابة رسالة أو تفعيل إرفاق التركيبة")
                    else:
                        rate_ok = _call_if_exists(
                            "check_rate_limit", "comm",
                            max_calls=30, window=60, default=True,
                        )
                        if not rate_ok:
                            st.warning("⏳ تهدئة — أرسل ببطء أكثر")
                            _voice("chat_rate_limited",
                                   "الرجاء الانتظار قبل إرسال رسائل أخرى")
                        else:
                            final_msg = msg_text.strip()
                            if share_formula:
                                active = st.session_state.get("active_formula") or {}
                                if active:
                                    fs = " | ".join(
                                        f"{k}: {float(v):.1f}%"
                                        for k, v in active.items()
                                    )
                                    final_msg = (
                                        f"{final_msg}\n\n📋 التركيبة:\n{fs}"
                                    ).strip()

                            if final_msg and _call_if_exists(
                                "add_chat_message", current_room,
                                username, final_msg, default=False,
                            ):
                                _voice("chat_sent",
                                       "تم إرسال رسالتك")
                                _audit("CHAT_SENT",
                                       f"{current_room} | {len(final_msg)} حرف")
                                st.rerun()
                            else:
                                st.error("⚠️ فشل الإرسال")
                                _voice("chat_send_fail", "فشل إرسال الرسالة")

            if st.button("🔄 تحديث", key="comm_refresh_v1111"):
                _voice("chat_refresh", "تحديث الرسائل")
                st.rerun()
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 🎬 الاستديو ═══
if "🎬 الاستديو" in tab_map:
    with tab_map["🎬 الاستديو"]:
        try:
            st.markdown('<div class="section-title">🎬 الاستديو</div>',
                        unsafe_allow_html=True)

            # ✅ إصلاح #1: صوت شرح التبويب
            _tab_voice_intro(
                "studio",
                "الاستديو: مكتبة فيديوهات وشرائح وملاحظات علمية "
                "يمكن لجميع المستخدمين إضافة محتوى إليها."
            )

            studio = dict(_call_if_exists("_load_studio", default={}) or {})
            studio.setdefault("videos", [])
            studio.setdefault("slides", [])
            studio.setdefault("notes", [])

            sub_s1, sub_s2, sub_s3 = st.tabs(
                ["📹 فيديوهات", "📊 شرائح", "📝 ملاحظات"]
            )

            with sub_s1:
                with st.form("sv_v1111", clear_on_submit=True):
                    vt = st.text_input("العنوان:", key="vid_t_v1111")
                    vu = st.text_input("رابط:", key="vid_u_v1111")
                    vd = st.text_area("الوصف:", key="vid_d_v1111")
                    if (st.form_submit_button("➕ إضافة", type="primary")
                            and vt.strip() and vu.strip()):
                        if not _is_safe_url(vu.strip()):
                            st.error("⚠️ يرجى إدخال رابط يبدأ بـ http:// أو https://")
                            _voice("studio_video_bad_url", "الرابط غير آمن")
                        else:
                            sanitize = lambda x, n: _call_if_exists(
                                "_sanitize_message", x, n, default=x
                            )
                            studio["videos"].append({
                                "title": sanitize(vt.strip(), 100),
                                "url": vu.strip()[:500],
                                "desc": sanitize(vd.strip(), 500),
                                "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            })
                            _call_if_exists("_save_studio", studio)
                            # ✅ إصلاح #6: صوت + audit
                            _voice("studio_video_added",
                                   f"تم إضافة فيديو {sanitize(vt.strip(), 50)}")
                            _audit("STUDIO_VIDEO_ADDED", vt.strip()[:80])
                            st.rerun()

                for i, v in enumerate(list(studio["videos"])):
                    with st.expander(f"🎬 {v.get('title', '')} — {v.get('ts', '')}"):
                        if _is_safe_url(v.get("url", "")):
                            st.markdown(f"🔗 [فتح]({v.get('url', '')})")
                        else:
                            st.caption(f"🔗 {v.get('url', '')}")
                        if v.get("desc"):
                            st.caption(v["desc"])
                        if st.button("🗑️", key=f"del_vid_{i}_v1111"):
                            studio["videos"].pop(i)
                            _call_if_exists("_save_studio", studio)
                            _voice("studio_video_deleted",
                                   "تم حذف الفيديو")
                            _audit("STUDIO_VIDEO_DELETED",
                                   v.get("title", "")[:80])
                            st.rerun()

            with sub_s2:
                with st.form("ss_v1111", clear_on_submit=True):
                    s_title = st.text_input("العنوان:", key="sl_t_v1111")
                    s_url = st.text_input("رابط الصورة:", key="sl_u_v1111")
                    if (st.form_submit_button("➕ إضافة", type="primary")
                            and s_title.strip() and s_url.strip()):
                        if not _is_safe_url(s_url.strip()):
                            st.error("⚠️ يرجى إدخال رابط صورة يبدأ بـ http:// أو https://")
                            _voice("studio_slide_bad_url", "الرابط غير آمن")
                        else:
                            sanitize = lambda x, n: _call_if_exists(
                                "_sanitize_message", x, n, default=x
                            )
                            studio["slides"].append({
                                "title": sanitize(s_title.strip(), 100),
                                "url": s_url.strip()[:500],
                                "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            })
                            _call_if_exists("_save_studio", studio)
                            _voice("studio_slide_added",
                                   f"تم إضافة شريحة {sanitize(s_title.strip(), 50)}")
                            _audit("STUDIO_SLIDE_ADDED", s_title.strip()[:80])
                            st.rerun()

                for i, s in enumerate(list(studio["slides"])):
                    st.markdown(f"**{s.get('title', '')}**")
                    if _is_safe_url(s.get("url", "")):
                        try:
                            st.image(s.get("url", ""), use_container_width=True)
                        except Exception:
                            st.caption(f"🔗 {s.get('url', '')}")
                    else:
                        st.caption(f"🔗 {s.get('url', '')}")
                    if st.button("🗑️", key=f"del_sl_{i}_v1111"):
                        studio["slides"].pop(i)
                        _call_if_exists("_save_studio", studio)
                        _voice("studio_slide_deleted", "تم حذف الشريحة")
                        _audit("STUDIO_SLIDE_DELETED", s.get("title", "")[:80])
                        st.rerun()

            with sub_s3:
                with st.form("sn_v1111", clear_on_submit=True):
                    nt = st.text_area("ملاحظة:", key="note_t_v1111")
                    if (st.form_submit_button("➕ حفظ", type="primary")
                            and nt.strip()):
                        sanitize = lambda x, n: _call_if_exists(
                            "_sanitize_message", x, n, default=x
                        )
                        author = _call_if_exists(
                            "_safe_username",
                            default=st.session_state.get("chat_username", "مستخدم"),
                        )
                        studio["notes"].append({
                            "text": sanitize(nt.strip(), 1000),
                            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "author": author,
                        })
                        _call_if_exists("_save_studio", studio)
                        _voice("studio_note_added", "تم حفظ الملاحظة")
                        _audit("STUDIO_NOTE_ADDED",
                               f"{author} | {len(nt.strip())} حرف")
                        st.rerun()

                total_notes = len(studio["notes"])
                for i, n in enumerate(reversed(list(studio["notes"]))):
                    ri = total_notes - 1 - i
                    st.markdown(
                        f'<div class="formula-item">'
                        f'<b>{html.escape(str(n.get("author", "")))}</b> — '
                        f'<small>{html.escape(str(n.get("ts", "")))}</small><br>'
                        f'{html.escape(str(n.get("text", ""))).replace(chr(10), "<br>")}'
                        f'</div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("🗑️", key=f"del_note_{ri}_v1111"):
                        if 0 <= ri < len(studio["notes"]):
                            studio["notes"].pop(ri)
                            _call_if_exists("_save_studio", studio)
                            _voice("studio_note_deleted", "تم حذف الملاحظة")
                            _audit("STUDIO_NOTE_DELETED", f"idx={ri}")
                            st.rerun()
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 📚 المراجع ═══
if "📚 المراجع" in tab_map:
    with tab_map["📚 المراجع"]:
        try:
            st.markdown('<div class="section-title">📚 المراجع</div>',
                        unsafe_allow_html=True)

            # ✅ إصلاح #1: صوت شرح التبويب
            _tab_voice_intro(
                "references",
                "المراجع العلمية: يعرض المرجع الأساسي والجدول والمعادلات "
                "لكل حالة إنتاج وفق NRC و INRA و FAO."
            )

            st.markdown("### 🎯 مراجع حسب الحالة")
            ref_animal = st.selectbox(
                "اختر الحيوان:",
                ["أبقار", "أغنام", "ماعز", "إبل", "خيول",
                 "دواجن", "سمان", "أسماك", "أرانب"],
                key="ref_animal_v1111",
            )
            ref_prod_map = {
                "أبقار": ["حليب_عالي", "حليب_متوسط", "حليب_منخفض",
                          "تسمين_مكثف", "تسمين_عادي", "حمل_أخير", "صيانة"],
                "أغنام": ["تسمين_مكثف", "تسمين_عادي", "حملان_تيد",
                          "مرضعات", "حامل_أخير", "حامل_متوسط", "صيانة"],
                "ماعز": ["تسمين_جديان", "تيوس", "حلابة_عالي",
                         "حلابة_متوسط", "حامل_أخير", "صيانة"],
                "إبل": ["نمو", "تسمين", "حليب", "سباق", "صيانة"],
                "خيول": ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار",
                         "مرضعات", "صيانة", "مربط"],
                "دواجن": ["لاحم", "بياض"],
                "سمان": ["تسمين", "بياض"],
                "أسماك": ["بادئ زريعة", "نمو", "تسمين"],
                "أرانب": ["تسمين", "حليب", "صيانة"],
            }
            ref_prod = st.selectbox(
                "نوع الإنتاج:", ref_prod_map.get(ref_animal, ["عام"]),
                key="ref_prod_v1111",
            )

            refs = _call_if_exists("get_references",
                                    ref_animal, ref_prod, default={}) or {}
            eqs = _call_if_exists("get_reference_equations",
                                   ref_animal, ref_prod, default={}) or {}

            # ✅ صوت عند اختيار مرجع جديد
            _voice("reference_shown",
                   f"المرجع لـ {ref_animal} — {ref_prod} هو: "
                   f"{refs.get('primary', 'غير محدد')[:60]}")

            st.markdown(
                f"""<div class="physio-card">
                <h4>📖 المرجع الأساسي</h4>
                <p style="color:#1a237e; font-size:1.15rem; font-weight:700; margin:0;">
                    {html.escape(str(refs.get('primary', '—')))}
                </p>
                <p style="color:#555; margin:8px 0 0 0;">
                    📑 <b>الجدول:</b> {html.escape(str(refs.get('table', '—')))}
                </p>
            </div>""",
                unsafe_allow_html=True,
            )

            if eqs:
                st.markdown("### 📐 المعادلات المرجعية")
                eq_data = [
                    {"المؤشر": k, "المعادلة": v}
                    for k, v in eqs.items()
                    if k not in ("source", "example")
                ]
                if eq_data:
                    # ✅ إصلاح #8: dataframe بدل table (قابل للفرز والبحث)
                    st.dataframe(
                        pd.DataFrame(eq_data),
                        use_container_width=True,
                        hide_index=True,
                    )
                if eqs.get("source"):
                    st.caption(f"📖 المصدر: {eqs['source']}")
                if eqs.get("example"):
                    st.info(f"💡 **مثال:** {eqs['example']}")

            if refs.get("secondary"):
                st.markdown("### 📚 مراجع داعمة")
                for s in refs["secondary"]:
                    st.markdown(f"- {s}")

            gen_refs = _g("GENERAL_REFERENCES", []) or []
            if gen_refs:
                st.markdown("---")
                st.markdown("### 📖 المراجع العامة")
                for i, ref in enumerate(gen_refs, 1):
                    st.markdown(f"{i}. {ref}")
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 📖 الدليل ═══
if "📖 الدليل" in tab_map:
    with tab_map["📖 الدليل"]:
        try:
            st.markdown('<div class="section-title">📖 دليل المستخدم</div>',
                        unsafe_allow_html=True)

            # ✅ إصلاح #1: صوت شرح التبويب
            _tab_voice_intro(
                "guide",
                "دليل المستخدم: نظرة عامة على ميزات المنصة "
                "وطرق التواصل مع المشرف."
            )

            app_n = _g("APP_NAME", "تاور نولجي")
            app_v = _g("APP_VERSION", "11.11.1")
            oils_cnt = len(_call_if_exists("get_oil_ingredients", default={}) or {})
            wa_num = _g("WHATSAPP_NUMBER", "")
            own_mail = _g("OWNER_EMAIL", "")
            dua_f = _g("DUA_FULL", "")

            st.markdown(f"""
### 🎯 الغرض
**{app_n} v{app_v}** — منصة ذكية لتركيب الأعلاف.

### ✨ الميزات الرئيسية
- 🐄 9 قطاعات × متغيرات متعددة
- 🌰 {oils_cnt} زيتاً + معايير
- 🧬 DP/CP
- ✅ ضمان جودة ≥ 70%
- 🎯 محرك NLP (SLSQP)
- 📏 شريط قياس بصور حيوانات مع أسهم
- 🧪 مختبر بالمكتبة الكاملة
- 💬 غرفة تواصل
- 🎬 استديو
- 📷 OCR
- 🏗️ حظائر 3D + **إسطبلات خيول كاملة**
- 📊 جدوى
- 🍼 بدائل حليب
- 📄 PDF بختم رسمي + مراجع NRC + **نظام موافقة**
- 📱 مشاركة واتساب + بريد + **استشارة مباشرة**

### 🔐 بوابات الدخول
- 👑 **المالك:** كود آمن + تحميل PDF مباشر + إدارة طلبات
- 🔬 **المختص:** دخول مباشر (PDF بموافقة المالك)
- 👥 **الزائر:** مجاني بحاسبة + مختبر + PDF (بموافقة)

### 📞 التواصل
📧 {own_mail}
📱 {wa_num}

---
{dua_f}
""")
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════
# التذييل
# ═══════════════════════════════════════════════════════════════════════
_app_ver = _g("APP_VERSION", "11.11.1")
_year_now = datetime.now().year

st.markdown(
    f'<div class="mini-signature">'
    f'🌾 {html.escape(str(_g("APP_NAME", "تاور نولجي")))} '
    f'v{html.escape(str(_app_ver))} | '
    f'{html.escape(str(_g("SUPERVISOR", "")))} '
    f'© {_year_now}</div>',
    unsafe_allow_html=True,
)

if _g("DUA_SHORT", ""):
    st.markdown(
        f'<div class="dua-fixed-banner">'
        f'🤲 {html.escape(str(_g("DUA_SHORT", "")))} 🤲'
        f'</div>',
        unsafe_allow_html=True,
    )
st.markdown("</div>", unsafe_allow_html=True)
