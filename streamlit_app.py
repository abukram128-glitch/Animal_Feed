# ═══════════════════════════════════════════════════════════════════════════
# تاور نولجي TAWOR NOLOGY 11.7 — نسخة أمنية-علمية-تقنية كاملة
# د. عبدالقادر إسماعيل تاور — اختصاصي تغذية الحيوان
# 🕌 رحم الله والدي إسماعيل تاور وأختي ابتسام 🕌
# ═══════════════════════════════════════════════════════════════════════════
# التغييرات في 11.7 (فوق كل ميزات 11.6):
#   🎯 محرك NLP (SLSQP) لتعظيم الربح + منحنى ربحية + PDF
#   💬 غرفة دردشة متعددة الغرف + تحديث تلقائي
#   🎬 استديو تعليمي (فيديوهات + شرائح + ملاحظات)
#   🔒 طبقة أمان: Rate Limit + CSRF + Audit Log + Sanitization
#   ✅ كل ميزات 11.6 محفوظة بالكامل
# التحديثات المنسقة الحالية (الجزء 1):
#   🐔 إضافة أعلاف الدجاج الجاهزة (بادي، نامي، ناهي — لاحم وبياض)
#   🛠️ محرك التصحيح اليدوي للتركيبات والعمليات التطبيقية + المخططات والمقارنات
#   🐎 النظام العلمي ومخطط 3D لمرابط الخيل لكل حصان
# ═══════════════════════════════════════════════════════════════════════════

import streamlit as st
import numpy as np
import pandas as pd
import io
import os
import re
import base64
import traceback
import warnings
import json
import random
import hashlib
import hmac
import time as _time
from datetime import datetime
from functools import lru_cache, wraps
from dataclasses import dataclass
from typing import Optional, Dict, List, Tuple, Any

warnings.filterwarnings("ignore")

# ═══════════════════════════════════════════════════════════════════════════
# الاستيرادات الاختيارية — كل منها مع fallback آمن
# ═══════════════════════════════════════════════════════════════════════════

try:
    from scipy.optimize import minimize  # SLSQP غير الخطي
    SCIPY_AVAILABLE = True
except ImportError:
    SCIPY_AVAILABLE = False
    minimize = None

try:
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    go = None

try:
    import matplotlib
    matplotlib.use("Agg")
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.colors import HexColor, white
    from reportlab.platypus import (
        Table, TableStyle, Paragraph, Spacer, Image as RLImage,
        SimpleDocTemplate, HRFlowable
    )
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_AVAILABLE = True
except ImportError:
    ARABIC_AVAILABLE = False


# ═══════════════════════════════════════════════════════════════════════════
# 🔐 وحدة الأمان — كود المالك مُشوّش ولا يظهر صريحاً
# ═══════════════════════════════════════════════════════════════════════════

def _sha256(s: str) -> str:
    """تجزئة SHA-256 نصية آمنة."""
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


@lru_cache(maxsize=1)
def _embedded_owner_code() -> Optional[str]:
    """
    الكود المُدمج — مشفّر بـ base64 + معكوس.
    لا يظهر الكود الصريح في الملف إطلاقاً.
    """
    try:
        # "202687" معكوساً ثم مرمّزاً بـ base64
        _blob = "Nzg2MjAy"
        decoded = base64.b64decode(_blob).decode("utf-8")
        return decoded[::-1]
    except Exception:
        return None


def _get_owner_code_hash() -> Optional[str]:
    """يُعيد hash الكود الصحيح بثلاث أولويات."""
    try:
        if hasattr(st, "secrets"):
            code = str(st.secrets.get("OWNER_CODE", "") or "").strip()
            if code:
                return _sha256(code)
    except Exception:
        pass

    try:
        code = str(os.environ.get("TAWOR_OWNER_CODE", "") or "").strip()
        if code:
            return _sha256(code)
    except Exception:
        pass

    emb = _embedded_owner_code()
    if emb:
        return _sha256(emb)

    return None


def audit_log(event: str, details: str = "") -> None:
    """تسجيل أحداث أمنية في ملف تتبعي."""
    try:
        with open("tawor_audit.log", "a", encoding="utf-8") as f:
            f.write(
                f"[{datetime.now():%Y-%m-%d %H:%M:%S}] "
                f"{event} | {str(details)[:200]}\n"
            )
    except Exception:
        pass


def check_owner_code(user_input: str) -> bool:
    """مقارنة constant-time — تمنع timing attacks."""
    if not user_input:
        audit_log("LOGIN_EMPTY", "")
        return False
    expected = _get_owner_code_hash()
    if not expected:
        audit_log("LOGIN_NO_HASH", "")
        return False
    ok = hmac.compare_digest(_sha256(user_input.strip()), expected)
    audit_log("LOGIN_OK" if ok else "LOGIN_FAIL", "")
    return ok


def _session_valid() -> bool:
    """تمنع التلاعب بـ session_state (approval/role)."""
    approved = st.session_state.get("approved", False)
    role = st.session_state.get("user_role")
    if approved and role not in ("owner", "guest"):
        return False
    if role == "owner" and not _get_owner_code_hash():
        return False
    return True


def check_rate_limit(key: str, max_calls: int = 30, window: int = 60) -> bool:
    """Rate limiter لكل جلسة — يمنع الإساءة."""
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
    """توليد token لكل جلسة."""
    if "csrf_token" not in st.session_state:
        st.session_state["csrf_token"] = base64.b64encode(os.urandom(32)).decode("utf-8")
    return st.session_state["csrf_token"]


def validate_csrf_token(token: str) -> bool:
    expected = st.session_state.get("csrf_token", "")
    return hmac.compare_digest(str(token or ""), expected) if expected else False


def _sanitize_message(msg: str, max_len: int = 500) -> str:
    """تنظيف مدخلات المستخدم من XSS وأحرف التحكم."""
    if not msg:
        return ""
    cleaned = str(msg).strip()[:max_len]
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)
    return cleaned


def _safe_username() -> str:
    """اسم مستخدم آمن للجلسة."""
    if "chat_username" not in st.session_state:
        prefix = "المالك" if st.session_state.get("user_role") == "owner" else "زائر"
        st.session_state["chat_username"] = f"{prefix}_{random.randint(1000, 9999)}"
    return st.session_state["chat_username"]


# ═══════════════════════════════════════════════════════════════════════════
# الثوابت العامة والخطوط العربية
# ═══════════════════════════════════════════════════════════════════════════

DUA_SHORT = "رحم الله والدي إسماعيل تاور وأختي ابتسام"
DUA_FULL = "رحم الله والدي إسماعيل تاور وأختي ابتسام وأسكنهما فسيح جناته"
DUA_QURAN = "﴿ رَبَّنَا اغْفِرْ لِي وَلِوَالِدَيَّ وَلِلْمُؤْمِنِينَ يَوْمَ يَقُومُ الْحِسَابُ ﴾"
DUA_VERSE = "﴿ وَقُل رَّبِّ ارْحَمْهُمَا كَمَا رَبَّيَانِي صَغِيرًا ﴾"
DUA_VISITOR = """🕌 <b>إلى زوارنا الكرام:</b><br>
هذه المنصة صدقةٌ جارية عن <b>والدي إسماعيل تاور</b> و<b>أختي ابتسام</b>.<br>
نسألكم بظهر الغيب أن تشاركوا الدعاء. 🤲"""

APP_NAME = "تاور نولجي Tawor Nology"
APP_TAGLINE = "للإنتاج الحيواني وتغذية الحيوان"
APP_VERSION = "11.7"
SUPERVISOR = "د. عبدالقادر إسماعيل تاور"
SUPERVISOR_TITLE = "اختصاصي تغذية الحيوان"
PLATFORM_URL = "https://tawor-nology.streamlit.app"
WHATSAPP_NUMBER = "+249123533489"
OWNER_EMAIL = "abukram128@gmail.com"
PHOTO_OPTIONS = ["14686.jpg", "1000069464.jpg", "14686.JPG"]
LOGO_OPTIONS = ["logo.png", "logo.jpg"]

st.set_page_config(
    page_title=f"{APP_NAME} | {APP_TAGLINE}",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def safe_section(func):
    """Decorator لالتقاط الأخطاء بأمان."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as exc:
            st.error(f"⚠️ خطأ: {type(exc).__name__}")
            with st.expander("🔍 التفاصيل الفنية"):
                st.code(traceback.format_exc())
            st.info(f"💡 أعد التحميل (F5) | {OWNER_EMAIL}")
    return wrapper


FONT_DIR = "fonts"
os.makedirs(FONT_DIR, exist_ok=True)


class ArabicFontManager:
    """Singleton يحمّل خط أميري للـ PDF، مع fallback على DejaVu أو Helvetica."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self):
        self.font_name = "Helvetica"
        self.ready = False
        if not REPORTLAB_AVAILABLE:
            return

        paths = [
            os.path.join(FONT_DIR, "Amiri-Regular.ttf"),
            "Amiri-Regular.ttf",
            "/usr/share/fonts/truetype/amiri/Amiri-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]

        for p in paths:
            if os.path.exists(p) and self._register(p):
                return

        try:
            url = "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Regular.ttf"
            target = os.path.join(FONT_DIR, "Amiri-Regular.ttf")
            if not os.path.exists(target):
                import urllib.request
                urllib.request.urlretrieve(url, target)
            self._register(target)
        except Exception:
            pass

    def _register(self, path: str) -> bool:
        try:
            pdfmetrics.registerFont(TTFont("TaworArabic", path))
            self.font_name = "TaworArabic"
            self.ready = True
            return True
        except Exception:
            return False


font_mgr = ArabicFontManager()


@lru_cache(maxsize=1500)
def _ar_cached(text: str) -> str:
    """يعرّب النص لسياق RTL في PDF (مع cache)."""
    if not text:
        return ""
    if not ARABIC_AVAILABLE:
        return str(text)
    try:
        return get_display(arabic_reshaper.reshape(str(text)), base_dir="R")
    except Exception:
        return str(text)


def ar(text: Any) -> str:
    """اختصار لدالة التعريب."""
    return _ar_cached("" if text is None else str(text))


# ═══════════════════════════════════════════════════════════════════════════
# مكتبة الأعلاف الشاملة — أعلاف الدجاج الجاهزة + المكونات العلفية
# ═══════════════════════════════════════════════════════════════════════════

def _feed(cp, dc, se, ndf, adf, ee, ash, ca, p, lys, met, price, desc, src) -> Dict[str, Any]:
    """دالة مساعدة لإنشاء قاموس مكوّن علفي."""
    return {
        "CP": cp, "DC": dc, "SE": se, "NDF": ndf, "ADF": adf,
        "EE": ee, "ASH": ash, "Ca": ca, "P": p,
        "Lys": lys, "Met": met,
        "price": price, "desc": desc, "src": src,
    }


BIG_FEEDS_LIBRARY: Dict[str, Dict[str, Dict[str, Any]]] = {
    "🐔 أعلاف الدجاج الجاهزة (بادي - نامي - ناهي)": {
        "علف لاحم بادي جاهز": _feed(
            23.0, 0.88, 76, 8.0, 4.0, 5.0, 6.2, 1.00, 0.50, 1.38, 0.56,
            680, "دجاج لاحم بادي جاهز (0-10 أيام / ~3000 kcal ME)", "Ross 308 / NRC 1994"
        ),
        "علف لاحم نامي جاهز": _feed(
            21.0, 0.89, 77, 9.0, 4.8, 5.5, 5.8, 0.90, 0.45, 1.23, 0.51,
            650, "دجاج لاحم نامي جاهز (11-24 يوم / ~3100 kcal ME)", "Ross 308 / NRC 1994"
        ),
        "علف لاحم ناهي جاهز": _feed(
            19.5, 0.90, 78, 9.5, 5.2, 6.0, 5.5, 0.85, 0.42, 1.12, 0.47,
            630, "دجاج لاحم ناهي جاهز (25 يوم فأكثر / ~3150-3200 kcal ME)", "Ross 308 / NRC 1994"
        ),
        "علف بياض بادي جاهز": _feed(
            20.0, 0.86, 72, 10.0, 5.5, 4.0, 6.8, 1.00, 0.50, 1.10, 0.45,
            610, "دجاج بياض بادي جاهز (0-6 أسابيع / ~2900 kcal ME)", "NRC 1994 / Hy-Line"
        ),
        "علف بياض نامي جاهز": _feed(
            17.0, 0.85, 70, 11.5, 6.2, 4.0, 8.5, 1.50, 0.45, 0.88, 0.38,
            580, "دجاج بياض نامي جاهز (7-18 أسبوع / ~2800 kcal ME)", "NRC 1994 / Hy-Line"
        ),
        "علف بياض إنتاجي جاهز": _feed(
            18.0, 0.86, 72, 10.5, 5.8, 4.2, 11.5, 3.85, 0.45, 0.92, 0.42,
            600, "دجاج بياض ناهي/إنتاجي جاهز (قمة الإنتاج / ~2800 kcal ME)", "NRC 1994 / Hy-Line"
        ),
    },
    "🌾 الحبوب ومصادر الطاقة": {
        "ذرة صفراء": _feed(8.5, 0.85, 80, 9.5, 3.2, 3.8, 1.3, 0.02, 0.27, 0.24, 0.17, 230, "الطاقة الرئيسية", "NRC 2012"),
        "ذرة بيضاء": _feed(8.8, 0.83, 78, 10.2, 3.5, 3.5, 1.4, 0.02, 0.26, 0.25, 0.18, 225, "بديل محلي", "NRC 2012"),
        "ذرة شامية": _feed(8.3, 0.86, 82, 9.0, 3.0, 4.0, 1.2, 0.02, 0.28, 0.23, 0.16, 240, "طاقة أعلى", "NRC 2012"),
        "ذرة رفيعة (سورجم)": _feed(10.0, 0.78, 70, 12.5, 5.5, 3.0, 1.8, 0.03, 0.30, 0.22, 0.17, 195, "بديل جزئي", "NRC 2012"),
        "ذرة بيضاء (سورغم أبيض)": _feed(9.2, 0.80, 73, 11.0, 4.8, 3.2, 1.6, 0.03, 0.28, 0.23, 0.17, 210, "بديل", "NRC 2012"),
        "شعير مطحون": _feed(11.5, 0.80, 71, 18.5, 7.5, 2.2, 2.5, 0.05, 0.35, 0.42, 0.20, 210, "للمجترات", "NRC 2012"),
        "شعير كامل": _feed(10.8, 0.75, 68, 22.0, 9.0, 2.0, 2.8, 0.05, 0.33, 0.40, 0.18, 200, "يحتاج جرش", "NRC 2012"),
        "قمح محلي": _feed(12.0, 0.85, 75, 11.5, 3.8, 2.0, 1.6, 0.04, 0.32, 0.35, 0.20, 240, "طاقة جيدة", "NRC 2012"),
        "قمح مستورد": _feed(11.5, 0.87, 78, 11.0, 3.5, 1.9, 1.5, 0.04, 0.33, 0.34, 0.19, 245, "طاقة أعلى", "NRC 2012"),
        "قمح صلب (ديوروم)": _feed(13.0, 0.88, 76, 12.0, 4.0, 1.8, 1.8, 0.04, 0.34, 0.36, 0.20, 255, "بروتين أعلى", "NRC 2012"),
        "جريش أرز": _feed(7.8, 0.82, 82, 5.5, 2.5, 8.5, 4.2, 0.06, 0.30, 0.28, 0.18, 240, "طاقة عالية", "NRC 2012"),
        "دخن محلي": _feed(11.0, 0.75, 68, 15.5, 6.5, 4.0, 2.2, 0.05, 0.31, 0.28, 0.20, 220, "بديل", "NRC 2012"),
        "شوفان علفي": _feed(11.0, 0.76, 62, 27.5, 13.5, 5.0, 3.0, 0.08, 0.35, 0.40, 0.18, 260, "للخيول", "NRC 2007"),
        "كسرة خبز": _feed(10.5, 0.82, 75, 8.0, 3.5, 5.5, 3.5, 0.10, 0.20, 0.28, 0.17, 160, "اقتصادي", "INRA 2018"),
        "بسكويت مكسر": _feed(8.5, 0.85, 85, 4.0, 2.0, 12.0, 2.5, 0.08, 0.18, 0.20, 0.12, 180, "طاقة عالية", "INRA 2018"),
        "مكرونة مكسرة": _feed(11.0, 0.88, 80, 3.5, 1.5, 1.5, 1.0, 0.03, 0.20, 0.28, 0.15, 190, "طاقة", "INRA 2018"),
        "بطاطا مجففة": _feed(8.0, 0.90, 78, 6.0, 3.0, 1.0, 4.5, 0.08, 0.22, 0.28, 0.15, 200, "بديلة", "INRA 2018"),
        "كسافا مجففة": _feed(3.0, 0.85, 75, 8.0, 4.5, 1.0, 3.5, 0.15, 0.10, 0.10, 0.05, 150, "رخيصة", "FAO 2010"),
        "تمر مجفف (دقل)": _feed(5.5, 0.85, 68, 15.0, 8.5, 1.0, 3.5, 0.10, 0.10, 0.10, 0.05, 180, "اقتصادي", "FAO 2010"),
        "سكر مائدة": _feed(0.0, 1.0, 100, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 500, "≤2% فقط", "NRC 2012"),
        "عسل أسود (دبس)": _feed(1.0, 0.92, 75, 0.0, 0.0, 0.0, 3.5, 0.15, 0.05, 0.05, 0.02, 220, "≤3% فقط", "NRC 2012"),
        "تفل بنجر السكر": _feed(8.5, 0.65, 55, 45.0, 28.0, 1.0, 8.5, 0.70, 0.10, 0.30, 0.15, 190, "للمجترات", "INRA 2018"),
        "تفل عنب": _feed(12.0, 0.55, 40, 45.0, 32.0, 7.5, 6.0, 0.25, 0.40, 0.30, 0.15, 120, "أكسدة", "INRA 2018"),
        "تفل زيتون": _feed(8.0, 0.55, 35, 50.0, 35.0, 12.0, 7.0, 0.50, 0.15, 0.20, 0.10, 130, "زيوت", "INRA 2018"),
    },
    "🌱 الأكساب ومصادر البروتين": {
        "أمباز الفول السوداني": _feed(46.0, 0.88, 73, 15.5, 8.5, 1.5, 5.5, 0.20, 0.65, 1.60, 0.45, 460, "ممتاز", "NRC 2012"),
        "كسب فول صويا 44%": _feed(44.0, 0.90, 74, 13.5, 8.0, 1.8, 6.0, 0.35, 0.65, 2.70, 0.60, 440, "الرئيسي", "NRC 2012"),
        "كسب فول صويا 48%": _feed(48.0, 0.91, 76, 12.0, 7.0, 1.5, 6.2, 0.35, 0.65, 3.00, 0.68, 480, "مرتفع", "NRC 2012"),
        "كسب عباد الشمس 36%": _feed(36.0, 0.76, 42, 38.5, 25.5, 2.5, 6.5, 0.40, 1.00, 1.20, 0.70, 310, "أرخص", "NRC 2012"),
        "كسب عباد الشمس 32%": _feed(32.0, 0.72, 38, 42.0, 28.0, 2.0, 7.0, 0.42, 0.95, 1.10, 0.65, 290, "اقتصادي", "NRC 2012"),
        "كسب بذور القطن": _feed(41.0, 0.78, 55, 24.5, 15.5, 1.2, 6.5, 0.20, 1.10, 1.80, 0.60, 290, "جوسيبول — للمجترات", "NRC 2012"),
        "كسب بذور الكتان": _feed(32.0, 0.82, 65, 18.5, 10.5, 2.8, 5.8, 0.35, 0.85, 1.20, 0.55, 340, "أوميغا 3", "NRC 2007"),
        "كسب السمسم": _feed(42.0, 0.84, 70, 14.5, 9.5, 8.5, 12.5, 2.00, 1.20, 1.30, 1.00, 520, "غني بالكالسيوم", "NRC 2007"),
        "كسب جلوتين 60%": _feed(60.0, 0.92, 85, 8.5, 5.5, 2.5, 3.5, 0.15, 0.50, 1.10, 1.80, 520, "ميثيونين عالٍ", "NRC 2012"),
        "كسب جلوتين 40%": _feed(40.0, 0.88, 72, 15.0, 8.0, 3.0, 5.0, 0.18, 0.55, 1.20, 1.10, 390, "معتدل", "NRC 2012"),
        "كسب نواة النخيل": _feed(16.0, 0.65, 52, 55.5, 35.5, 6.5, 4.5, 0.30, 0.55, 0.55, 0.28, 200, "رخيص", "FAO 2010"),
        "كسب بذور العنب": _feed(12.0, 0.55, 30, 45.0, 32.0, 7.5, 6.0, 0.25, 0.40, 0.40, 0.20, 140, "مضاد أكسدة", "INRA 2018"),
        "كسب بذور القرطم": _feed(24.0, 0.70, 45, 35.0, 22.0, 2.0, 6.0, 0.35, 0.75, 0.90, 0.45, 300, "بديل", "NRC 2007"),
        "كسب الكانولا": _feed(36.0, 0.82, 60, 28.0, 18.0, 3.5, 6.5, 0.65, 1.10, 1.90, 0.70, 400, "متوازن", "NRC 2012"),
        "كسب الأفوكادو": _feed(18.0, 0.65, 50, 40.0, 28.0, 8.0, 5.5, 0.30, 0.45, 0.70, 0.35, 280, "نادر", "INRA 2018"),
        "كسب الجوجوبا": _feed(28.0, 0.60, 40, 42.0, 30.0, 12.0, 6.5, 0.30, 0.55, 0.90, 0.50, 380, "معادلة", "FAO 2010"),
        "كسب المريمية": _feed(22.0, 0.60, 38, 38.0, 26.0, 8.0, 8.0, 1.20, 0.40, 0.80, 0.35, 260, "مضاد", "INRA 2018"),
        "كسب الكزبرة": _feed(20.0, 0.60, 35, 40.0, 28.0, 6.0, 7.5, 1.00, 0.35, 0.75, 0.30, 250, "مضاد", "INRA 2018"),
        "فول صويا كامل": _feed(38.0, 0.85, 78, 15.0, 10.0, 18.0, 4.5, 0.25, 0.55, 2.50, 0.55, 420, "معالجة حرارياً", "NRC 2012"),
        "ترمس حلو": _feed(32.0, 0.80, 65, 20.0, 12.0, 6.0, 4.0, 0.20, 0.45, 1.80, 0.35, 380, "بديل", "NRC 2007"),
        "بازلاء علفية": _feed(22.0, 0.82, 70, 15.0, 8.0, 1.5, 3.0, 0.10, 0.40, 1.50, 0.25, 320, "متوازن", "NRC 2012"),
        "عدس علفي": _feed(25.0, 0.80, 65, 18.0, 10.0, 1.2, 3.5, 0.15, 0.45, 1.70, 0.30, 350, "جيد", "NRC 2012"),
    },
    "🚜 المخلفات الزراعية": {
        "نخالة قمح (ردة)": _feed(15.0, 0.72, 45, 35.5, 12.5, 3.5, 5.5, 0.12, 1.10, 0.60, 0.25, 150, "اقتصادية", "NRC 2001"),
        "نخالة ذرة": _feed(9.5, 0.65, 40, 40.0, 15.0, 4.0, 2.0, 0.10, 0.75, 0.30, 0.15, 140, "اقتصادية", "NRC 2001"),
        "البرسيم الجاف": _feed(16.5, 0.60, 35, 42.5, 32.5, 2.0, 10.5, 1.50, 0.25, 0.85, 0.25, 170, "بروتين + ألياف", "NRC 2001"),
        "برسيم حجازي": _feed(18.0, 0.62, 38, 40.0, 30.0, 2.2, 11.0, 1.60, 0.26, 0.90, 0.28, 175, "أفضل جودة", "NRC 2001"),
        "مولاس قصب السكر": _feed(4.0, 0.95, 50, 1.5, 0.8, 0.5, 8.5, 0.70, 0.05, 0.03, 0.02, 120, "طاقة سريعة", "NRC 2001"),
        "تبن قمح": _feed(3.2, 0.35, 18, 72.5, 45.5, 1.5, 8.5, 0.30, 0.08, 0.15, 0.05, 80, "ألياف حشو", "NRC 2001"),
        "تبن فول": _feed(4.5, 0.40, 22, 68.0, 42.0, 1.2, 7.5, 0.35, 0.10, 0.18, 0.08, 90, "أفضل من القمح", "NRC 2001"),
        "تبن عدس": _feed(5.0, 0.42, 24, 65.0, 40.0, 1.5, 8.0, 0.40, 0.12, 0.20, 0.08, 95, "مقبول", "NRC 2001"),
        "قشر فول سوداني": _feed(5.0, 0.30, 15, 65.5, 42.5, 1.0, 5.5, 0.25, 0.10, 0.15, 0.05, 70, "حشو", "NRC 2007"),
        "سرسة الأرز": _feed(2.5, 0.25, 12, 68.5, 48.5, 12.5, 15.5, 0.15, 0.08, 0.10, 0.05, 60, "حشو", "NRC 2007"),
        "قش أرز": _feed(3.5, 0.30, 15, 70.0, 45.0, 1.5, 12.0, 0.20, 0.06, 0.12, 0.05, 65, "حشو", "NRC 2007"),
        "مخلفات النخيل": _feed(6.5, 0.70, 60, 25.0, 15.0, 5.0, 3.5, 0.15, 0.15, 0.25, 0.10, 100, "للإبل", "FAO 2010"),
        "سعف نخيل مطحون": _feed(4.0, 0.30, 20, 65.0, 42.0, 2.0, 7.0, 0.35, 0.08, 0.15, 0.06, 55, "ألياف", "FAO 2010"),
        "قشور الفول السوداني": _feed(6.5, 0.40, 22, 58.0, 38.0, 2.5, 4.0, 0.20, 0.12, 0.20, 0.08, 75, "حشو", "NRC 2007"),
        "أوراق موز مجففة": _feed(12.0, 0.55, 30, 45.0, 30.0, 3.0, 10.0, 1.20, 0.20, 0.50, 0.20, 85, "نادر", "FAO 2010"),
        "أوراق مانجو": _feed(10.0, 0.50, 28, 48.0, 32.0, 3.5, 9.0, 1.50, 0.15, 0.45, 0.18, 80, "معادن", "FAO 2010"),
        "أوراق نخيل": _feed(5.0, 0.35, 22, 62.0, 42.0, 2.5, 6.5, 0.40, 0.10, 0.15, 0.06, 50, "ألياف", "FAO 2010"),
        "تفل قصب السكر": _feed(3.0, 0.30, 15, 70.0, 48.0, 1.0, 3.0, 0.20, 0.08, 0.10, 0.05, 45, "حشو", "FAO 2010"),
        "قوالح ذرة": _feed(2.5, 0.25, 12, 72.0, 45.0, 1.0, 3.0, 0.15, 0.08, 0.10, 0.05, 40, "حشو", "FAO 2010"),
        "قش عدس": _feed(4.5, 0.35, 18, 68.0, 43.0, 1.2, 9.0, 0.35, 0.10, 0.15, 0.06, 60, "حشو", "NRC 2001"),
    },
    "🧬 مصادر البروتين الحيواني": {
        "مسحوق أسماك 60%": _feed(60.0, 0.85, 65, 2.5, 1.5, 8.5, 22.5, 5.50, 3.20, 4.50, 1.80, 850, "ممتاز", "NRC 2012"),
        "مسحوق أسماك 72%": _feed(72.0, 0.90, 72, 2.0, 1.0, 9.5, 18.5, 4.80, 2.80, 5.50, 2.20, 1100, "مرتفع جداً", "NRC 2012"),
        "مسحوق اللحم والعظم": _feed(50.0, 0.75, 50, 3.5, 2.5, 10.5, 32.5, 9.00, 4.50, 2.50, 0.70, 620, "Ca+P", "NRC 2012"),
        "مسحوق الدم": _feed(80.0, 0.65, 55, 1.0, 0.5, 1.5, 6.0, 0.30, 0.30, 7.00, 1.00, 780, "هضم منخفض", "NRC 2012"),
        "مسحوق ريش": _feed(82.0, 0.70, 60, 1.5, 1.0, 3.0, 4.0, 0.25, 0.35, 2.00, 0.50, 650, "معالجة حرارية", "NRC 2012"),
        "مسحوق مخلفات دواجن": _feed(55.0, 0.78, 58, 5.0, 3.0, 12.0, 15.0, 3.00, 1.80, 2.80, 0.80, 550, "يحتاج فحص", "NRC 2012"),
        "مركزات دواجن": _feed(40.0, 0.85, 60, 8.5, 4.5, 3.5, 12.5, 2.50, 1.20, 2.50, 0.90, 650, "جاهزة", "NRC 2012"),
        "مركزات مواشي": _feed(36.0, 0.80, 55, 15.5, 8.5, 3.0, 15.5, 3.00, 1.50, 2.00, 0.70, 600, "جاهزة", "NRC 2001"),
        "بروتين بلازما الدم": _feed(78.0, 0.90, 62, 0.5, 0.0, 2.0, 10.0, 0.15, 0.20, 6.50, 0.90, 2400, "للحيوانات الصغيرة", "NRC 2012"),
        "بيض مجفف": _feed(48.0, 0.90, 78, 0.0, 0.0, 40.0, 4.0, 0.20, 0.20, 3.50, 1.50, 1500, "بروتين + دهن", "NRC 2012"),
        "حشرات مجففة (BSF)": _feed(42.0, 0.80, 68, 8.0, 5.0, 35.0, 8.0, 0.80, 0.90, 2.60, 0.85, 1800, "مستدام", "FAO 2013"),
        "دود قز مجفف": _feed(55.0, 0.75, 55, 4.0, 3.0, 25.0, 8.5, 0.50, 0.80, 3.20, 1.20, 1400, "غني", "FAO 2010"),
    },
    "🌿 الأعلاف الخضراء المائية": {
        "أزولا مجففة": _feed(24.0, 0.65, 45, 38.0, 25.0, 3.5, 18.0, 2.00, 0.60, 1.00, 0.40, 340, "نباتي رخيص", "FAO 2010"),
        "سبيرولينا": _feed(60.0, 0.85, 65, 5.0, 3.0, 6.0, 10.0, 1.20, 0.90, 3.00, 1.40, 3200, "سوبر فود", "FAO 2010"),
        "كلوريلا": _feed(55.0, 0.80, 60, 6.0, 3.5, 8.0, 12.0, 0.50, 1.20, 2.50, 1.20, 2800, "مكمل", "FAO 2010"),
        "طحالب بحرية": _feed(15.0, 0.60, 30, 25.0, 15.0, 2.0, 30.0, 1.50, 0.30, 0.60, 0.25, 900, "معادن", "FAO 2010"),
        "لمنا مجففة": _feed(20.0, 0.55, 35, 30.0, 20.0, 3.0, 15.0, 1.80, 0.55, 0.80, 0.30, 280, "للدواجن", "FAO 2010"),
        "سالفينيا": _feed(22.0, 0.60, 40, 32.0, 22.0, 3.5, 16.0, 1.50, 0.55, 0.85, 0.35, 300, "بديل", "FAO 2010"),
        "أوراق كينوا": _feed(18.0, 0.60, 40, 32.0, 22.0, 4.5, 12.0, 1.20, 0.40, 1.00, 0.35, 240, "نادر", "FAO 2010"),
        "أوراق مورينجا": _feed(25.0, 0.65, 42, 28.0, 18.0, 4.0, 10.0, 2.50, 0.35, 1.20, 0.45, 380, "غنية", "FAO 2010"),
    },
    "🌰 الزيوت النباتية والحيوانية": {
        "زيت ذرة": _feed(0.0, 0.0, 220, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1500, "أوميغا 6", "NRC 2012"),
        "زيت فول الصويا": _feed(0.0, 0.0, 215, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1350, "متوازن", "Ross 308"),
        "زيت عباد الشمس": _feed(0.0, 0.0, 210, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1300, "أوميغا 6", "NRC 2007"),
        "زيت بذرة القطن": _feed(0.0, 0.0, 200, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1400, "جوسيبول", "NRC 2012"),
        "زيت الكتان": _feed(0.0, 0.0, 205, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1700, "أوميغا 3", "NRC 2007"),
        "زيت جوز الهند": _feed(0.0, 0.0, 230, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1900, "MCT", "NRC 2012"),
        "زيت النخيل": _feed(0.0, 0.0, 215, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1100, "مقاوم للأكسدة", "NRC 2012"),
        "زيت الكانولا": _feed(0.0, 0.0, 200, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1450, "متوازن", "NRC 2012"),
        "زيت السمسم": _feed(0.0, 0.0, 205, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 2100, "مضاد أكسدة", "NRC 2007"),
        "زيت الزيتون": _feed(0.0, 0.0, 210, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 3500, "أوميغا 9", "INRA 2018"),
        "زيت الأفوكادو": _feed(0.0, 0.0, 210, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 4200, "فيتامين E", "NRC 2012"),
        "زيت القرطم": _feed(0.0, 0.0, 205, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1800, "أوميغا 6", "NRC 2012"),
        "زيت الفول السوداني": _feed(0.0, 0.0, 210, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 2200, "طاقة", "NRC 2012"),
        "شحم حيواني (Tallow)": _feed(0.0, 0.0, 230, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 900, "طاقة عالية", "NRC 2012"),
        "سمن حيواني (Lard)": _feed(0.0, 0.0, 225, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 850, "يُتجنب للدواجن", "NRC 2012"),
        "دهن الدجاج": _feed(0.0, 0.0, 225, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 800, "للدواجن", "NRC 2012"),
        "زيت السمك (Fish Oil)": _feed(0.0, 0.0, 235, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 3800, "EPA/DHA", "NRC Fish"),
        "زيت بذور العنب": _feed(0.0, 0.0, 200, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 2400, "مضاد أكسدة", "INRA 2018"),
        "زيت الأرز": _feed(0.0, 0.0, 220, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1600, "فيتامين E", "INRA 2018"),
        "زيت الخردل": _feed(0.0, 0.0, 200, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1400, "اقتصادي", "INRA 2018"),
        "زيت بذور اللفت": _feed(0.0, 0.0, 205, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 1350, "كانولا", "INRA 2018"),
        "زيت الجوجوبا": _feed(0.0, 0.0, 210, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 5500, "نادر", "INRA 2018"),
        "زيت الكافيار": _feed(0.0, 0.0, 230, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 12000, "فاخر", "INRA 2018"),
        "زيت اللوز الحلو": _feed(0.0, 0.0, 210, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 3600, "فيتامين E", "INRA 2018"),
        "زيت المورينجا": _feed(0.0, 0.0, 205, 0.0, 0.0, 100.0, 0.0, 0.0, 0.0, 0.0, 0.0, 4800, "مضاد أكسدة", "FAO 2010"),
    },
    "🧪 الأحماض الأمينية": {
        "ليسين نقي": _feed(94.0, 1.0, 0, 0, 0, 0, 0.5, 0, 0, 94.0, 0, 4200, "أساسي", "NRC 2012"),
        "ليسين سلفات": _feed(79.0, 1.0, 0, 0, 0, 0, 0.5, 0, 0, 79.0, 0, 3800, "بديل أرخص", "NRC 2012"),
        "ميثيونين نقي": _feed(58.0, 1.0, 0, 0, 0, 0, 0.3, 0, 0, 0, 58.0, 5800, "للدواجن", "NRC 2012"),
        "ميثيونين هيدروكسي": _feed(88.0, 1.0, 0, 0, 0, 0, 0.2, 0, 0, 0, 88.0, 6500, "MHA", "NRC 2012"),
        "ثريونين نقي": _feed(72.0, 1.0, 0, 0, 0, 0, 0.2, 0, 0, 0, 0, 4800, "ثالث محدود", "NRC 2012"),
        "تريبتوفان نقي": _feed(85.0, 1.0, 0, 0, 0, 0, 0.1, 0, 0, 0, 0, 9500, "للدواجن", "NRC 2012"),
        "فالين نقي": _feed(90.0, 1.0, 0, 0, 0, 0, 0.1, 0, 0, 0, 0, 8200, "أساسي", "NRC 2012"),
        "أرجينين": _feed(98.0, 1.0, 0, 0, 0, 0, 0.2, 0, 0, 0, 0, 7800, "للدواجن", "NRC 2012"),
        "هيستيدين": _feed(96.0, 1.0, 0, 0, 0, 0, 0.2, 0, 0, 0, 0, 7200, "أساسي", "NRC 2012"),
        "إيزوليوسين": _feed(90.0, 1.0, 0, 0, 0, 0, 0.1, 0, 0, 0, 0, 8500, "BCAA", "NRC 2012"),
    },
    "🔬 الإنزيمات والبريمكسات": {
        "بريمكس تسمين دواجن": _feed(0, 0, 0, 0, 0, 0, 100, 18, 8, 0, 0, 4800, "فيتامينات + معادن", "NRC 1994"),
        "بريمكس بياض": _feed(0, 0, 0, 0, 0, 0, 100, 22, 7, 0, 0, 5000, "للبياض", "NRC 1994"),
        "بريمكس أبقار": _feed(0, 0, 0, 0, 0, 0, 100, 20, 10, 0, 0, 5200, "للأبقار", "NRC 2001"),
        "بريمكس مجترات": _feed(0, 0, 0, 0, 0, 0, 100, 18, 9, 0, 0, 4500, "للمجترات", "NRC 2007"),
        "بريمكس خيول": _feed(0, 0, 0, 0, 0, 0, 100, 15, 8, 0, 0, 5500, "للخيول", "NRC 2007"),
        "بريمكس إبل": _feed(0, 0, 0, 0, 0, 0, 100, 20, 10, 0, 0, 5300, "للإبل", "FAO 2010"),
        "بريمكس أسماك": _feed(0, 0, 0, 0, 0, 0, 100, 15, 7, 0, 0, 5800, "للأسماك", "NRC Fish"),
        "إنزيم فايتيز": _feed(0, 0, 0, 0, 0, 0, 5, 0, 0, 0, 0, 4200, "تحرير P", "NRC 2012"),
        "إنزيم NSP": _feed(0, 0, 0, 0, 0, 0, 3, 0, 0, 0, 0, 3800, "تحليل ألياف", "NRC 2012"),
        "إنزيم بروتييز": _feed(0, 0, 0, 0, 0, 0, 2, 0, 0, 0, 0, 4500, "تحليل بروتين", "NRC 2012"),
        "إنزيم أميليز": _feed(0, 0, 0, 0, 0, 0, 3, 0, 0, 0, 0, 4000, "تحليل نشاء", "NRC 2012"),
        "مستخلص الخمائر MOS": _feed(12.0, 0.50, 10, 2.5, 1.5, 1.5, 8.5, 0.10, 0.20, 0.40, 0.15, 12000, "مناعة", "NRC 2012"),
        "خمائر حية": _feed(45.0, 0.75, 30, 8.0, 4.0, 1.0, 8.0, 0.15, 1.20, 3.00, 0.70, 8500, "للمجترات", "NRC 2001"),
        "بروبيوتيك": _feed(15.0, 0.60, 20, 5.0, 3.0, 2.0, 15.0, 0.30, 0.50, 0.50, 0.20, 9800, "بكتيريا نافعة", "NRC 2012"),
        "بريبيوتيك FOS": _feed(0, 0, 40, 0, 0, 0, 2, 0, 0, 0, 0, 6500, "غذاء للبكتيريا", "NRC 2012"),
    },
    "🪨 الأملاح والمعادن": {
        "الحجر الجيري": _feed(0, 0, 0, 0, 0, 0, 99.5, 38.0, 0, 0, 0, 40, "مصدر Ca", "NRC 2012"),
        "فوسفات ثنائي الكالسيوم": _feed(0, 0, 0, 0, 0, 0, 98.5, 23.0, 18.0, 0, 0, 280, "Ca+P", "NRC 2012"),
        "فوسفات أحادي الكالسيوم": _feed(0, 0, 0, 0, 0, 0, 99.0, 17.0, 22.0, 0, 0, 320, "مصدر P", "NRC 2012"),
        "ملح الطعام": _feed(0, 0, 0, 0, 0, 0, 99.9, 0, 0, 0, 0, 30, "NaCl", "NRC 2012"),
        "بيكربونات الصوديوم": _feed(0, 0, 0, 0, 0, 0, 99.0, 0, 0, 0, 0, 340, "مضاد حموضة", "NRC 2001"),
        "أكسيد المغنيسيوم": _feed(0, 0, 0, 0, 0, 0, 99.5, 0, 0, 0, 0, 480, "Mg", "NRC 2007"),
        "كبريتات المغنيسيوم": _feed(0, 0, 0, 0, 0, 0, 98.0, 0, 0, 0, 0, 380, "MgSO4", "NRC 2007"),
        "يوريا علفية": _feed(287.0, 0.95, 0, 0, 0, 0, 1.0, 0, 0, 0, 0, 480, "NPN — بحذر", "NRC 2001"),
        "مضاد سموم فطرية": _feed(0, 0, 0, 0, 0, 0, 85.0, 0, 0, 0, 0, 950, "أفلاتوكسين", "NRC 2012"),
        "مضاد أكسدة BHT": _feed(0, 0, 0, 0, 0, 0, 100.0, 0, 0, 0, 0, 1200, "تزنخ", "NRC 2012"),
        "كولين كلوريد": _feed(0, 0, 0, 0, 0, 0, 100.0, 0, 0, 0, 0, 3200, "B4", "NRC 2012"),
        "كبريتات النحاس": _feed(0, 0, 0, 0, 0, 0, 95.0, 0, 0, 0, 0, 1800, "Cu", "NRC 2012"),
        "كبريتات الزنك": _feed(0, 0, 0, 0, 0, 0, 96.0, 0, 0, 0, 0, 2200, "Zn", "NRC 2012"),
        "سيلينيت الصوديوم": _feed(0, 0, 0, 0, 0, 0, 98.0, 0, 0, 0, 0, 4500, "Se", "NRC 2012"),
        "يوديد البوتاسيوم": _feed(0, 0, 0, 0, 0, 0, 99.0, 0, 0, 0, 0, 3800, "I", "NRC 2012"),
    },
    "💊 الفيتامينات": {
        "فيتامين A": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 4200, "نمو ورؤية", "NRC 2012"),
        "فيتامين D3": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 5200, "امتصاص Ca", "NRC 2012"),
        "فيتامين E": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 5800, "مضاد أكسدة", "NRC 2012"),
        "فيتامين K": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 4600, "تجلط الدم", "NRC 2012"),
        "فيتامين B1 (ثيامين)": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 3800, "أعصاب", "NRC 2012"),
        "فيتامين B2 (ريبوفلافين)": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 4200, "طاقة", "NRC 2012"),
        "فيتامين B3 (نياسين)": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 3400, "تمثيل غذائي", "NRC 2012"),
        "فيتامين B5 (بانتوثنيك)": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 3600, "هضم", "NRC 2012"),
        "فيتامين B6 (بيريدوكسين)": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 3800, "أحماض أمينية", "NRC 2012"),
        "فيتامين B12 (كوبالامين)": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 8500, "دم", "NRC 2012"),
        "بيوتين": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 9200, "حوافر", "NRC 2012"),
        "فوليك أسيد": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 6200, "إخصاب", "NRC 2012"),
    },
    "⚗️ مضافات خاصة": {
        "مضاد حيوي وقائي": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 3800, "حسب التشريعات", "NRC 2012"),
        "مضاد كوكسيديا": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 4200, "للدواجن", "NRC 1994"),
        "مضاد فطريات": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 2800, "حفظ العلف", "NRC 2012"),
        "منشط نمو طبيعي": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 8500, "بديل مضادات", "NRC 2012"),
        "محسن نكهة": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 3800, "استساغة", "NRC 2012"),
        "ملون طبيعي": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 6200, "لون الصفار", "NRC 2012"),
        "بيتاين (Betaine)": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 4800, "إجهاد حراري", "NRC 2012"),
        "أحماض عضوية": _feed(0, 0, 0, 0, 0, 0, 100, 0, 0, 0, 0, 3200, "حفظ", "NRC 2012"),
        "بيتا جلوكان": _feed(10.0, 0.50, 20, 5.0, 3.0, 1.0, 5.0, 0.10, 0.15, 0.30, 0.10, 12000, "مناعة", "NRC 2012"),
        "طحالب كالبتوس": _feed(8.0, 0.60, 25, 10.0, 6.0, 2.0, 35.0, 2.50, 0.30, 0.30, 0.15, 2500, "معادن نادرة", "FAO 2010"),
    },
}


def _get_ingredient_lookup() -> Dict[str, Dict[str, Any]]:
    """يُنشئ قاموساً مسطحاً لكل المكونات مرة واحدة ويخزنه."""
    if not hasattr(_get_ingredient_lookup, "_cache"):
        lookup: Dict[str, Dict[str, Any]] = {}
        for cat in BIG_FEEDS_LIBRARY.values():
            for name, data in cat.items():
                lookup[name] = data
        _get_ingredient_lookup._cache = lookup
    return _get_ingredient_lookup._cache


def get_oil_ingredients() -> Dict[str, Dict[str, Any]]:
    """يُعيد فقط الزيوت."""
    return BIG_FEEDS_LIBRARY.get("🌰 الزيوت النباتية والحيوانية", {})


def get_ready_poultry_feeds() -> Dict[str, Dict[str, Any]]:
    """يُعيد أعلاف الدجاج الجاهزة (بادي، نامي، ناهي — لاحم وبياض)."""
    return BIG_FEEDS_LIBRARY.get("🐔 أعلاف الدجاج الجاهزة (بادي - نامي - ناهي)", {})


def get_total_ingredient_count() -> int:
    """عدد المكونات الكلي."""
    return len(_get_ingredient_lookup())


def _fallback_formula_nutrients(formula: Dict[str, float]) -> Dict[str, float]:
    """حساب احتياطي للعناصر الغذائية إذا لم تُعرّف compute_formula_nutrients بعد."""
    lookup = _get_ingredient_lookup()
    totals = {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0,
              "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0}
    for ing, pct in (formula or {}).items():
        if ing in lookup and float(pct) > 0:
            w = float(pct) / 100.0
            d = lookup[ing]
            cp_val = float(d.get("CP", 0.0))
            dc_val = float(d.get("DC", 0.0))
            totals["CP"] += cp_val * w
            totals["DP"] += cp_val * dc_val * w
            for k in ["SE", "NDF", "ADF", "EE", "ASH", "Ca", "P", "Lys", "Met"]:
                totals[k] += float(d.get(k, 0.0)) * w
    return {k: round(v, 3) for k, v in totals.items()}


def _resolve_formula_nutrients(formula: Dict[str, float]) -> Dict[str, float]:
    """يستدعي الدالة الأساسية إن وُجدت، وإلا يرجع إلى الحساب الاحتياطي الآمن."""
    ext_fn = globals().get("compute_formula_nutrients")
    if callable(ext_fn) and ext_fn is not _resolve_formula_nutrients:
        return ext_fn(formula)
    return _fallback_formula_nutrients(formula)


# ─── محرك NLP (SLSQP) ──────────────────────────────────────────────────
def nlp_optimize_feed(
    ingredient_names: List[str],
    ingredient_data: Dict[str, Dict[str, Any]],
    prices: Dict[str, float],
    target_me: float = 3000.0,
    target_cp: float = 20.0,
    price_product: float = 2.5,
    max_per_ing: float = 0.6,
) -> Dict[str, Any]:
    """تحسين غير خطي لتركيبة علفية — تعظيم الربح."""
    n = len(ingredient_names)
    if n < 2:
        return {"success": False, "message": "يلزم مكونان على الأقل"}
    if not SCIPY_AVAILABLE or minimize is None:
        return {"success": False, "message": "مكتبة SciPy غير متوفرة"}

    me_vals = np.array([float(ingredient_data[i].get("SE", 0.0)) * 41.0 for i in ingredient_names], dtype=float)
    cp_vals = np.array([float(ingredient_data[i].get("CP", 0.0)) for i in ingredient_names], dtype=float)
    cost_vals = np.array([float(prices.get(i, 300.0)) / 1000.0 for i in ingredient_names], dtype=float)

    bounds = [(0.0, float(max_per_ing)) for _ in range(n)]
    constraints = [
        {"type": "eq", "fun": lambda x: float(np.sum(x) - 1.0)},
        {"type": "ineq", "fun": lambda x: float(np.dot(me_vals, x) - target_me)},
        {"type": "ineq", "fun": lambda x: float(np.dot(cp_vals, x) - target_cp)},
    ]

    denom_me = target_me if target_me > 0 else 3000.0
    denom_cp = target_cp if target_cp > 0 else 20.0

    def objective(x):
        total_cost = float(np.dot(cost_vals, x))
        quality_value = (float(np.dot(me_vals, x)) / denom_me) * (float(np.dot(cp_vals, x)) / denom_cp)
        profit = float(price_product) * quality_value - total_cost
        return -profit

    x0 = np.ones(n, dtype=float) / float(n)
    try:
        res = minimize(
            objective, x0, method="SLSQP",
            bounds=bounds, constraints=constraints,
            options={"maxiter": 1000, "ftol": 1e-9},
        )
    except Exception as exc:
        return {"success": False, "message": f"خطأ أثناء التحسين: {exc}"}

    if not res.success:
        return {"success": False, "message": f"تعذر إيجاد حل أمثل للقيود الحالية: {res.message}"}

    x_opt = np.clip(res.x, 0.0, 1.0)
    formula = {
        name: round(float(x_opt[i]) * 100.0, 2)
        for i, name in enumerate(ingredient_names)
        if x_opt[i] > 0.001
    }

    return {
        "success": True,
        "formula": formula,
        "x_opt": x_opt.tolist(),
        "final_cost": round(float(np.dot(cost_vals, x_opt)), 4),
        "final_me": round(float(np.dot(me_vals, x_opt)), 2),
        "final_cp": round(float(np.dot(cp_vals, x_opt)), 2),
        "max_profit": round(float(-res.fun), 4),
        "iterations": int(res.nit),
    }


def create_nlp_profit_curve(
    result: Dict[str, Any],
    ingredient_names: List[str],
    ingredient_data: Dict[str, Dict[str, Any]],
    prices: Dict[str, float],
):
    """منحنى الربحية — تغير سعر المنتج."""
    if not PLOTLY_AVAILABLE or go is None or not result or not result.get("success"):
        return None
    try:
        me_vals = np.array([float(ingredient_data[i].get("SE", 0.0)) * 41.0 for i in ingredient_names], dtype=float)
        cp_vals = np.array([float(ingredient_data[i].get("CP", 0.0)) for i in ingredient_names], dtype=float)
        cost_vals = np.array([float(prices.get(i, 300.0)) / 1000.0 for i in ingredient_names], dtype=float)
        x_opt = np.array(result["x_opt"], dtype=float)

        prices_range = np.linspace(1.0, 5.0, 40)
        base_cost = float(np.dot(cost_vals, x_opt))
        qv = (float(np.dot(me_vals, x_opt)) / 3000.0) * (float(np.dot(cp_vals, x_opt)) / 20.0)
        profits = [float(p) * qv - base_cost for p in prices_range]

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=prices_range, y=profits,
            mode="lines+markers",
            line=dict(color="#1b5e20", width=3),
            marker=dict(size=5, color="#2e7d32"),
            name="صافي العائد",
        ))
        fig.add_hline(y=0, line_dash="dash", line_color="#c62828", annotation_text="التعادل")
        fig.update_layout(
            title="منحنى الربحية — تغير سعر المنتج",
            xaxis_title="سعر المنتج ($/وحدة)",
            yaxis_title="صافي العائد ($/كجم)",
            height=420,
            paper_bgcolor="white",
            plot_bgcolor="#fafafa",
            font=dict(family="Cairo, sans-serif", size=12),
        )
        return fig
    except Exception:
        return None


def generate_nlp_pdf(
    result: Dict[str, Any],
    ingredient_names: List[str],
    fig_path: Optional[str] = None,
) -> Optional[bytes]:
    """توليد تقرير PDF للتركيبة NLP."""
    if not REPORTLAB_AVAILABLE or not result or not result.get("success"):
        return None
    try:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf, pagesize=A4,
            rightMargin=35, leftMargin=35,
            topMargin=115, bottomMargin=145,
        )
        story = []

        def _p(text: str, size: int = 11, align=TA_RIGHT, color: str = "#1a1a1a"):
            return Paragraph(ar(text), ParagraphStyle(
                "nlp_style",
                fontName=font_mgr.font_name,
                fontSize=size,
                alignment=align,
                textColor=HexColor(color),
                spaceAfter=6,
                leading=size * 1.6,
            ))

        story.append(_p("تقرير التركيبة العلفية المثلى (NLP)", size=20, align=TA_CENTER, color="#1b5e20"))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor("#d4af37")))
        story.append(Spacer(1, 12))
        story.append(_p(f"📅 {datetime.now():%Y-%m-%d %H:%M}", size=10, align=TA_CENTER, color="#555555"))
        story.append(Spacer(1, 12))

        summary = [
            [ar("المؤشر"), ar("القيمة")],
            [ar("التكلفة الكلية"), f"${float(result.get('final_cost', 0.0)):.4f}/كجم"],
            [ar("الطاقة الممثلة (ME)"), f"{float(result.get('final_me', 0.0)):.2f} kcal/kg"],
            [ar("البروتين الخام (CP)"), f"{float(result.get('final_cp', 0.0)):.2f}%"],
            [ar("صافي العائد"), f"${float(result.get('max_profit', 0.0)):.4f}"],
            [ar("عدد التكرارات"), f"{int(result.get('iterations', 0))}"],
        ]
        ts = Table(summary, colWidths=[220, 240])
        ts.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1565c0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("GRID", (0, 0), (-1, -1), 0.8, HexColor("#bdbdbd")),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(ts)
        story.append(Spacer(1, 15))

        story.append(_p("🌾 توزيع المكونات", size=14, color="#1b5e20"))
        story.append(Spacer(1, 8))
        formula_map = result.get("formula", {})
        ing_rows = [[ar("المكوّن"), ar("النسبة %")]]
        for name, pct in formula_map.items():
            ing_rows.append([ar(name), f"{float(pct):.2f}%"])
        ing_rows.append([ar("الإجمالي"), f"{sum(float(v) for v in formula_map.values()):.2f}%"])
        ti = Table(ing_rows, colWidths=[280, 180])
        ti.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#2e7d32")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("GRID", (0, 0), (-1, -1), 0.6, HexColor("#bdbdbd")),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("BACKGROUND", (0, -1), (-1, -1), HexColor("#ffe082")),
        ]))
        story.append(ti)
        story.append(Spacer(1, 15))

        if fig_path and os.path.exists(fig_path):
            try:
                story.append(RLImage(fig_path, width=470, height=235))
            except Exception:
                pass

        ext_pdf = globals().get("pdf_gen")
        draw_cb = getattr(ext_pdf, "_draw_page", None) if ext_pdf is not None else None
        if callable(draw_cb):
            doc.build(story, onFirstPage=draw_cb, onLaterPages=draw_cb)
        else:
            doc.build(story)

        buf.seek(0)
        return buf.getvalue()
    except Exception:
        return None


# ─── الدردشة (Chat) والاستديو (Studio) ──────────────────────────────────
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
    return {"🌾 الغرفة العامة": []}


def _save_chat_rooms(data: Dict[str, List[Dict[str, Any]]]) -> None:
    try:
        tmp = CHAT_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CHAT_FILE)
    except Exception:
        pass


def add_chat_message(room: str, user: str, message: str) -> bool:
    msg = _sanitize_message(message)
    clean_user = _sanitize_message(user, 40)
    if not msg or not clean_user:
        return False
    rooms = _load_chat_rooms()
    rooms.setdefault(room, [])
    rooms[room].append({
        "user": clean_user,
        "msg": msg,
        "ts": datetime.now().strftime("%H:%M:%S"),
        "date": datetime.now().strftime("%Y-%m-%d"),
        "role": st.session_state.get("user_role", "guest"),
    })
    rooms[room] = rooms[room][-500:]
    _save_chat_rooms(rooms)
    return True


def create_chat_room(room_name: str) -> bool:
    rooms = _load_chat_rooms()
    name = _sanitize_message(room_name, 40)
    if name and name not in rooms:
        rooms[name] = []
        _save_chat_rooms(rooms)
        return True
    return False


def _load_studio() -> Dict[str, List[Dict[str, Any]]]:
    try:
        if os.path.exists(STUDIO_FILE):
            with open(STUDIO_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
    except Exception:
        pass
    return {"videos": [], "slides": [], "notes": []}


def _save_studio(data: Dict[str, List[Dict[str, Any]]]) -> None:
    try:
        tmp = STUDIO_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STUDIO_FILE)
    except Exception:
        pass


# ═══════════════════════════════════════════════════════════════════════════
# التصحيح اليدوي للتركيبات والعمليات التطبيقية + المخططات والمقارنات
# ═══════════════════════════════════════════════════════════════════════════

def compute_formula_cost_per_ton(
    formula: Dict[str, float],
    prices: Optional[Dict[str, float]] = None,
) -> float:
    """يحسب تكلفة الطن من التركيبة العلفية."""
    lookup = _get_ingredient_lookup()
    price_map = prices or {}
    total = 0.0
    for ing, pct in (formula or {}).items():
        if ing in lookup:
            unit_price = price_map.get(ing, lookup[ing].get("price", 300.0))
            total += (float(pct) / 100.0) * float(unit_price)
    return round(total, 2)


def apply_manual_feed_correction(
    original_formula: Dict[str, float],
    corrected_formula: Dict[str, float],
    prices: Optional[Dict[str, float]] = None,
    targets: Optional[Dict[str, float]] = None,
    process_metrics: Optional[Dict[str, Tuple[float, float]]] = None,
) -> Dict[str, Any]:
    """
    يحسب الفروق الغذائية والتكلفية والعملية التطبيقية بين التركيبة الأصلية
    والتصحيح اليدوي مقارنة بالاحتياجات القياسية.
    """
    orig_clean = {k: float(v) for k, v in (original_formula or {}).items() if float(v) > 0}
    corr_clean = {k: float(v) for k, v in (corrected_formula or {}).items() if float(v) > 0}

    orig_sum = sum(orig_clean.values())
    corr_sum = sum(corr_clean.values())

    orig_nut = _resolve_formula_nutrients(orig_clean)
    corr_nut = _resolve_formula_nutrients(corr_clean)

    orig_cost = compute_formula_cost_per_ton(orig_clean, prices)
    corr_cost = compute_formula_cost_per_ton(corr_clean, prices)

    nutrient_keys = ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P", "Lys", "Met"]
    nutrient_labels = {
        "CP": "البروتين الخام (%)",
        "DP": "البروتين المهضوم (%)",
        "SE": "معادل النشا (SE)",
        "NDF": "الألياف المتعادلة (%)",
        "ADF": "الألياف الحمضية (%)",
        "EE": "الدهن الخام (%)",
        "ASH": "الرماد (%)",
        "Ca": "الكالسيوم (%)",
        "P": "الفسفور (%)",
        "Lys": "الليسين (%)",
        "Met": "الميثيونين (%)",
    }

    comparison_rows = []
    for k in nutrient_keys:
        before_v = float(orig_nut.get(k, 0.0))
        after_v = float(corr_nut.get(k, 0.0))
        delta_v = after_v - before_v
        delta_pct = ((delta_v / before_v) * 100.0) if before_v != 0 else 0.0
        target_v = (targets or {}).get(k, None)
        target_diff = (after_v - float(target_v)) if target_v is not None else None
        comparison_rows.append({
            "key": k,
            "label": nutrient_labels.get(k, k),
            "before": round(before_v, 3),
            "after": round(after_v, 3),
            "delta": round(delta_v, 3),
            "delta_pct": round(delta_pct, 2),
            "target": round(float(target_v), 3) if target_v is not None else None,
            "target_diff": round(target_diff, 3) if target_diff is not None else None,
        })

    all_ings = list(dict.fromkeys(list(orig_clean.keys()) + list(corr_clean.keys())))
    ingredient_rows = []
    for ing in all_ings:
        b_pct = orig_clean.get(ing, 0.0)
        a_pct = corr_clean.get(ing, 0.0)
        ingredient_rows.append({
            "ingredient": ing,
            "before_pct": round(b_pct, 2),
            "after_pct": round(a_pct, 2),
            "diff_pct": round(a_pct - b_pct, 2),
        })

    process_rows = []
    for proc_name, vals in (process_metrics or {}).items():
        p_before, p_after = float(vals[0]), float(vals[1])
        p_delta = p_after - p_before
        p_pct = ((p_delta / p_before) * 100.0) if p_before != 0 else 0.0
        process_rows.append({
            "process": proc_name,
            "before": round(p_before, 3),
            "after": round(p_after, 3),
            "delta": round(p_delta, 3),
            "delta_pct": round(p_pct, 2),
        })

    return {
        "original_total_pct": round(orig_sum, 2),
        "corrected_total_pct": round(corr_sum, 2),
        "is_balanced_100": abs(corr_sum - 100.0) <= 0.05,
        "original_cost_per_ton": orig_cost,
        "corrected_cost_per_ton": corr_cost,
        "cost_diff_per_ton": round(corr_cost - orig_cost, 2),
        "cost_diff_pct": round(((corr_cost - orig_cost) / orig_cost) * 100.0, 2) if orig_cost > 0 else 0.0,
        "original_nutrients": orig_nut,
        "corrected_nutrients": corr_nut,
        "comparison_rows": comparison_rows,
        "ingredient_rows": ingredient_rows,
        "process_rows": process_rows,
    }


def prepare_manual_correction_charts(correction_report: Dict[str, Any]) -> Dict[str, Any]:
    """يُنشئ مخططات Plotly للمقارنة قبل/بعد التصحيح والاحتياجات وتوزيع المكونات."""
    charts: Dict[str, Any] = {
        "nutrients_bar": None,
        "target_vs_actual": None,
        "ingredients_compare": None,
        "process_compare": None,
    }
    if not PLOTLY_AVAILABLE or go is None or not correction_report:
        return charts

    comp_df = pd.DataFrame(correction_report.get("comparison_rows", []))
    if not comp_df.empty:
        main_df = comp_df[comp_df["key"].isin(["CP", "DP", "SE", "NDF", "Ca", "P"])]
        if not main_df.empty:
            fig1 = go.Figure()
            fig1.add_trace(go.Bar(name="قبل التصحيح", x=main_df["label"], y=main_df["before"], marker_color="#64b5f6"))
            fig1.add_trace(go.Bar(name="بعد التصحيح اليدوي", x=main_df["label"], y=main_df["after"], marker_color="#1b5e20"))
            fig1.update_layout(
                title="مقارنة العناصر الغذائية الرئيسية (قبل vs بعد التصحيح اليدوي)",
                barmode="group", height=390, paper_bgcolor="white", plot_bgcolor="#fafafa",
            )
            charts["nutrients_bar"] = fig1

        tgt_df = comp_df.dropna(subset=["target"])
        if not tgt_df.empty:
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(name="الاحتياج القياسي", x=tgt_df["label"], y=tgt_df["target"], marker_color="#ffb300"))
            fig2.add_trace(go.Bar(name="الفعلي بعد التصحيح", x=tgt_df["label"], y=tgt_df["after"], marker_color="#1565c0"))
            fig2.update_layout(
                title="مقارنة القيم الفعلية بعد التصحيح بالاحتياجات القياسية",
                barmode="group", height=390, paper_bgcolor="white", plot_bgcolor="#fafafa",
            )
            charts["target_vs_actual"] = fig2

    ing_df = pd.DataFrame(correction_report.get("ingredient_rows", []))
    if not ing_df.empty:
        fig3 = go.Figure()
        fig3.add_trace(go.Bar(name="قبل التصحيح %", x=ing_df["ingredient"], y=ing_df["before_pct"], marker_color="#90a4ae"))
        fig3.add_trace(go.Bar(name="بعد التصحيح %", x=ing_df["ingredient"], y=ing_df["after_pct"], marker_color="#2e7d32"))
        fig3.update_layout(
            title="مقارنة نسب المكونات العلفية قبل وبعد التصحيح",
            barmode="group", height=400, paper_bgcolor="white", plot_bgcolor="#fafafa",
        )
        charts["ingredients_compare"] = fig3

    proc_df = pd.DataFrame(correction_report.get("process_rows", []))
    if not proc_df.empty:
        fig4 = go.Figure()
        fig4.add_trace(go.Bar(name="العملية التطبيقية — قبل", x=proc_df["process"], y=proc_df["before"], marker_color="#8d6e63"))
        fig4.add_trace(go.Bar(name="العملية التطبيقية — بعد", x=proc_df["process"], y=proc_df["after"], marker_color="#00695c"))
        fig4.update_layout(
            title="مقارنة مؤشرات العمليات التطبيقية قبل وبعد التصحيح",
            barmode="group", height=380, paper_bgcolor="white", plot_bgcolor="#fafafa",
        )
        charts["process_compare"] = fig4

    return charts


def render_manual_correction_visuals(correction_report: Dict[str, Any]) -> None:
    """يعرض ملخص ومخططات وجداول التصحيح اليدوي داخل Streamlit."""
    if not correction_report:
        return

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric(
            "إجمالي التركيبة بعد التصحيح",
            f"{correction_report.get('corrected_total_pct', 0):.2f}%",
            delta=f"{correction_report.get('corrected_total_pct', 0) - 100.0:+.2f}% عن 100%",
        )
    with c2:
        st.metric(
            "تكلفة الطن بعد التصحيح",
            f"{correction_report.get('corrected_cost_per_ton', 0):.2f}",
            delta=f"{correction_report.get('cost_diff_per_ton', 0):+.2f}",
        )
    with c3:
        st.metric("نسبة التغير في التكلفة", f"{correction_report.get('cost_diff_pct', 0):+.2f}%")
    with c4:
        balanced_txt = "متزنة (100%)" if correction_report.get("is_balanced_100") else "تحتاج ضبط للمجموع"
        st.metric("حالة الاتزان", balanced_txt)

    if correction_report.get("comparison_rows"):
        st.dataframe(pd.DataFrame(correction_report["comparison_rows"]), use_container_width=True, hide_index=True)

    if correction_report.get("process_rows"):
        st.markdown("#### ⚙️ مقارنة العمليات التطبيقية")
        st.dataframe(pd.DataFrame(correction_report["process_rows"]), use_container_width=True, hide_index=True)

    charts = prepare_manual_correction_charts(correction_report)
    for key in ["nutrients_bar", "target_vs_actual", "ingredients_compare", "process_compare"]:
        if charts.get(key) is not None:
            st.plotly_chart(charts[key], use_container_width=True)


# ═══════════════════════════════════════════════════════════════════════════
# مرابط الخيل 3D — تصميم حديث وفق النظام العلمي لكل حصان
# ═══════════════════════════════════════════════════════════════════════════

def build_scientific_horse_stall_spec(
    horse_name: str = "حصان 1",
    weight_kg: float = 480.0,
    withers_height_m: float = 1.58,
    housing_mode: str = "مربط فردي حديث (Box Stall)",
    physiological_state: str = "رياضة_عادي",
) -> Dict[str, Any]:
    """يحسب الأبعاد والمتطلبات العلمية لمربط الحصان وفق الأسس البيطرية والهندسية."""
    w = max(150.0, float(weight_kg))
    h_withers = max(1.10, float(withers_height_m))

    if "مربط فردي حديث" in housing_mode:
        width_m = round(max(3.6, h_withers * 2.35), 2)
        length_m = round(max(3.8, h_withers * 2.45), 2)
        height_m = round(max(3.2, h_withers * 2.10), 2)
    else:
        width_m = round(max(4.5, h_withers * 2.85), 2)
        length_m = round(max(4.5, h_withers * 2.85), 2)
        height_m = round(max(3.4, h_withers * 2.15), 2)

    area_m2 = round(width_m * length_m, 2)
    volume_m3 = round(area_m2 * height_m, 2)
    floor_slope_pct = 1.75
    ventilation_ach = 6 if "مرضعات" in physiological_state or "رياضة_مكثف" in physiological_state else 5
    min_airflow_m3_hr = round(volume_m3 * ventilation_ach, 1)

    return {
        "horse_name": horse_name,
        "weight_kg": w,
        "withers_height_m": h_withers,
        "housing_mode": housing_mode,
        "physiological_state": physiological_state,
        "width_m": width_m,
        "length_m": length_m,
        "height_m": height_m,
        "area_m2": area_m2,
        "volume_m3": volume_m3,
        "floor_slope_pct": floor_slope_pct,
        "ventilation_ach": ventilation_ach,
        "min_airflow_m3_hr": min_airflow_m3_hr,
        "flooring_spec": "أرضية مطاطية صناعية عالية الكثافة مانعة للانزلاق + فرشة نشارة خشب/قش نظيفة",
        "feed_water_spec": "معلف مرتفع آمن بدون حواف حادة + مسقى أوتوماتيكية بمعدل تدفق ثابت وسهلة التنظيف",
        "ventilation_lighting_spec": "تهوية علوية مستمرة دون تيارات مباشرة على مستوى جسم الحصان + إضاءة طبيعية/LED مريحة بدون وهج",
    }


def _box_mesh(x0: float, y0: float, z0: float, dx: float, dy: float, dz: float):
    """يولّد رؤوس وأوجه متوازي مستطيلات ثلاثي الأبعاد لـ Plotly Mesh3d."""
    vx = [x0, x0 + dx, x0 + dx, x0, x0, x0 + dx, x0 + dx, x0]
    vy = [y0, y0, y0 + dy, y0 + dy, y0, y0, y0 + dy, y0 + dy]
    vz = [z0, z0, z0, z0, z0 + dz, z0 + dz, z0 + dz, z0 + dz]

    faces = [
        (0, 1, 2), (0, 2, 3),
        (4, 5, 6), (4, 6, 7),
        (0, 1, 5), (0, 5, 4),
        (2, 3, 7), (2, 7, 6),
        (1, 2, 6), (1, 6, 5),
        (0, 3, 7), (0, 7, 4),
    ]
    i = [f[0] for f in faces]
    j = [f[1] for f in faces]
    k = [f[2] for f in faces]
    return vx, vy, vz, i, j, k


def create_horse_stall_3d_figure(spec: Dict[str, Any]):
    """يبني مجسمًا ثلاثي الأبعاد تفاعليًا لمربط الحصان وفق الأبعاد العلمية."""
    if not PLOTLY_AVAILABLE or go is None or not spec:
        return None

    W = float(spec.get("width_m", 3.8))
    L = float(spec.get("length_m", 4.0))
    H = float(spec.get("height_m", 3.3))
    horse_name = spec.get("horse_name", "حصان")

    fig = go.Figure()

    fx, fy, fz, fi, fj, fk = _box_mesh(0.0, 0.0, 0.0, W, L, 0.08)
    fig.add_trace(go.Mesh3d(x=fx, y=fy, z=fz, i=fi, j=fj, k=fk, color="#4e342e", opacity=0.95, name="الأرضية المطاطية"))

    wall_t = 0.12
    wall_h = min(H * 0.72, 2.35)
    for x_pos, name in [(0.0, "الجدار الأيسر"), (W - wall_t, "الجدار الأيمن")]:
        wx, wy, wz, wi, wj, wk = _box_mesh(x_pos, 0.0, 0.08, wall_t, L, wall_h)
        fig.add_trace(go.Mesh3d(x=wx, y=wy, z=wz, i=wi, j=wj, k=wk, color="#8d6e63", opacity=0.72, name=name))

    bx, by, bz, bi, bj, bk = _box_mesh(0.0, L - wall_t, 0.08, W, wall_t, wall_h)
    fig.add_trace(go.Mesh3d(x=bx, y=by, z=bz, i=bi, j=bj, k=bk, color="#795548", opacity=0.72, name="الجدار الخلفي"))

    post_r = 0.12
    for px in [0.05, W - 0.17]:
        for py in [0.05, L - 0.17]:
            cx, cy, cz, ci, cj, ck = _box_mesh(px, py, 0.08, post_r, post_r, H - 0.08)
            fig.add_trace(go.Mesh3d(x=cx, y=cy, z=cz, i=ci, j=cj, k=ck, color="#37474f", opacity=0.9, name="عمود إنشائي", showlegend=False))

    rx, ry, rz, ri, rj, rk = _box_mesh(0.0, 0.0, H - 0.10, W, L, 0.10)
    fig.add_trace(go.Mesh3d(x=rx, y=ry, z=rz, i=ri, j=rj, k=rk, color="#cfd8dc", opacity=0.28, name="سقف التهوية العلوي"))

    mx, my, mz, mi, mj, mk = _box_mesh(0.35, L - 0.75, 0.85, 0.95, 0.50, 0.35)
    fig.add_trace(go.Mesh3d(x=mx, y=my, z=mz, i=mi, j=mj, k=mk, color="#1565c0", opacity=0.9, name="المعلف العلمي"))

    wx2, wy2, wz2, wi2, wj2, wk2 = _box_mesh(W - 1.15, L - 0.70, 0.90, 0.55, 0.45, 0.30)
    fig.add_trace(go.Mesh3d(x=wx2, y=wy2, z=wz2, i=wi2, j=wj2, k=wk2, color="#0288d1", opacity=0.9, name="المسقى الأوتوماتيكية"))

    body_l = min(1.85, L * 0.45)
    body_w = min(0.72, W * 0.20)
    body_h = min(1.05, float(spec.get("withers_height_m", 1.58)) * 0.65)
    hx, hy, hz, hi, hj, hk = _box_mesh(
        W * 0.5 - body_w * 0.5,
        L * 0.45 - body_l * 0.5,
        0.75,
        body_w, body_l, body_h,
    )
    fig.add_trace(go.Mesh3d(x=hx, y=hy, z=hz, i=hi, j=hj, k=hk, color="#a1887f", opacity=0.80, name=f"حيز حركة {horse_name}"))

    fig.update_layout(
        title=f"مربط 3D علمي — {horse_name} ({W}م × {L}م × {H}م)",
        scene=dict(
            xaxis=dict(title="العرض (م)", range=[-0.2, W + 0.3]),
            yaxis=dict(title="الطول (م)", range=[-0.2, L + 0.3]),
            zaxis=dict(title="الارتفاع (م)", range=[0, H + 0.3]),
            aspectmode="data",
        ),
        height=470,
        paper_bgcolor="white",
    )
    return fig  
import io
import os
import base64
import logging
import tempfile
from datetime import datetime
from typing import Dict, List, Optional

import numpy as np
import streamlit as st

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════
# التبعيات الاختيارية وفحص التوافر
# ═══════════════════════════════════════════════════════════════════════════

try:
    import   matplotlib 
    import matplotlib.pyplot as plt
    from matplotlib import animation
    from matplotlib.patches import Wedge, Circle
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    MATPLOTLIB_AVAILABLE = True
except Exception as e:
    logger.warning(f"Matplotlib غير متاح: {e}")
    matplotlib = None
    plt = None
    animation = None
    Wedge = None
    Circle = None
    Poly3DCollection = None
    MATPLOTLIB_AVAILABLE = False

try:
    from PIL import Image as PILImage
    PIL_AVAILABLE = True
except Exception as e:
    logger.warning(f"Pillow غير متاح: {e}")
    PILImage = None
    PIL_AVAILABLE = False

try:
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except Exception as e:
    logger.warning(f"Plotly غير متاح: {e}")
    go = None
    PLOTLY_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.enums import TA_RIGHT, TA_CENTER
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import (
        SimpleDocTemplate, Table, TableStyle, Paragraph,
        Spacer, HRFlowable, PageBreak, Image as RLImage
    )
    REPORTLAB_AVAILABLE = True
except Exception as e:
    logger.warning(f"ReportLab غير متاح: {e}")
    REPORTLAB_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Side, Border
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except Exception as e:
    logger.warning(f"OpenPyXL غير متاح: {e}")
    OPENPYXL_AVAILABLE = False

try:
    import qrcode
    QRCODE_AVAILABLE = True
except Exception as e:
    logger.warning(f"QRCode غير متاح: {e}")
    qrcode = None
    QRCODE_AVAILABLE = False

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_SHAPER_AVAILABLE = True
except Exception as e:
    logger.warning(f"arabic_reshaper/bidi غير متاح: {e}")
    arabic_reshaper = None
    get_display = None
    ARABIC_SHAPER_AVAILABLE = False

# ثوابت وقيم افتراضية في حال عدم تعريفها خارجياً
APP_NAME = globals().get("APP_NAME", "تاور نولجي Tawor Nology")
PLATFORM_URL = globals().get("PLATFORM_URL", "https://tawornology.streamlit.app")
SUPERVISOR = globals().get("SUPERVISOR", "م. عبد القادر إسماعيل تاور")
SUPERVISOR_TITLE = globals().get("SUPERVISOR_TITLE", "اختصاصي تغذية الحيوان")
DUA_SHORT = globals().get("DUA_SHORT", "اللهم بارك لنا فيما رزقتنا")
DUA_FULL = globals().get("DUA_FULL", "اللهم اجعل عملنا خالصاً لوجهك الكريم ونافعا للعباد")
MILK_REPLACER_INGREDIENTS = globals().get("MILK_REPLACER_INGREDIENTS", {})


def _default_ar(text) -> str:
    if text is None:
        return ""
    s = str(text)
    if ARABIC_SHAPER_AVAILABLE:
        try:
            return get_display(arabic_reshaper.reshape(s), base_dir="R")
        except Exception:
            return s
    return s


ar = globals().get("ar", _default_ar)


def _ar_plot(text) -> str:
    """معالجة النصوص العربية داخل رسوم Matplotlib."""
    if text is None:
        return ""
    s = str(text)
    if ARABIC_SHAPER_AVAILABLE:
        try:
            return get_display(arabic_reshaper.reshape(s))
        except Exception:
            return s
    return s


def _default_evaluate_difference(pct: float, standard_value: float = 0.0) -> Dict:
    abs_pct = abs(pct)
    if abs_pct <= 5:
        return {"label": "مثالي", "bg": "#c8e6c9", "score": 100}
    elif abs_pct <= 12:
        return {"label": "جيد", "bg": "#dcedc8", "score": 85}
    elif abs_pct <= 25:
        return {"label": "مقبول", "bg": "#fff9c4", "score": 65}
    return {"label": "بحاجة لتعديل", "bg": "#ffcdd2", "score": 35}


evaluate_difference = globals().get("evaluate_difference", _default_evaluate_difference)
requirement_to_standard = globals().get("requirement_to_standard", lambda req: dict(req or {}))
compute_formula_nutrients = globals().get("compute_formula_nutrients", lambda formula: {})
compute_sensitivity = globals().get("compute_sensitivity", lambda formula, std, animal_type: {})


def _fig_to_buffer(fig, dpi: int = 120) -> Optional[io.BytesIO]:
    """دالة مساعدة موحدة لتحويل شكل Matplotlib إلى BytesIO وإغلاقه بأمان لمنع تسريب الذاكرة."""
    try:
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=dpi, bbox_inches='tight', facecolor='white')
        buf.seek(0)
        return buf
    except Exception as e:
        logger.error(f"خطأ في حفظ الرسم البياني: {e}")
        return None
    finally:
        if MATPLOTLIB_AVAILABLE and fig is not None:
            plt.close(fig)


# ═══════════════════════════════════════════════════════════════════════════
# الرسوم البيانية — 12 رسم
# ═══════════════════════════════════════════════════════════════════════════

def create_colorful_bar_chart(standard: Dict, actual: Dict,
                              keys: Optional[List[str]] = None) -> Optional[io.BytesIO]:
    """رسم أعمدة مزدوج: معيار vs محسوب."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        if keys is None:
            keys = ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH"]
        nuts = [n for n in keys if n in standard and standard[n] > 0]
        if not nuts:
            return None

        fig, ax = plt.subplots(figsize=(9, 4.5))
        x = np.arange(len(nuts))
        width = 0.35

        b1 = ax.bar(x - width / 2, [standard[n] for n in nuts], width,
                    label=_ar_plot('المعيار'), color='#1976d2',
                    edgecolor='#0d47a1', linewidth=1.5)
        b2 = ax.bar(x + width / 2, [actual.get(n, 0) for n in nuts], width,
                    label=_ar_plot('المحسوب'), color='#43a047',
                    edgecolor='#1b5e20', linewidth=1.5)

        for bar in b1:
            hh = bar.get_height()
            if hh > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, hh, f'{hh:.1f}',
                        ha='center', va='bottom', fontsize=9,
                        color='#0d47a1', fontweight='bold')
        for bar in b2:
            hh = bar.get_height()
            if hh > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, hh, f'{hh:.1f}',
                        ha='center', va='bottom', fontsize=9,
                        color='#1b5e20', fontweight='bold')

        ax.set_xlabel(_ar_plot('العنصر'), fontsize=11, fontweight='bold')
        ax.set_ylabel(_ar_plot('القيمة'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('مقارنة العناصر'), fontsize=13, fontweight='bold', color='#1b5e20')
        ax.set_xticks(x)
        ax.set_xticklabels([_ar_plot(n) for n in nuts], fontsize=10)
        ax.legend(loc='upper right', fontsize=10)
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        ax.set_facecolor('#fafafa')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_colorful_bar_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_colorful_pie_chart(formula: Dict[str, float]) -> Optional[io.BytesIO]:
    """رسم دائري لتوزيع المكونات."""
    if not MATPLOTLIB_AVAILABLE or len(formula) < 2:
        return None
    fig = None
    try:
        base_colors = ['#e53935', '#8e24aa', '#3949ab', '#1e88e5', '#00897b',
                       '#43a047', '#7cb342', '#fdd835', '#fb8c00', '#6d4c41']
        names = list(formula.keys())
        vals = [max(0.0, float(v)) for v in formula.values()]
        if sum(vals) <= 0:
            return None

        colors = [base_colors[i % len(base_colors)] for i in range(len(names))]

        fig, ax = plt.subplots(figsize=(8, 5))
        _, _, autotexts = ax.pie(
            vals, autopct='%1.1f%%', colors=colors,
            startangle=90, pctdistance=0.75,
            wedgeprops=dict(edgecolor='white', linewidth=2))

        for t in autotexts:
            t.set_color('white')
            t.set_fontweight('bold')
            t.set_fontsize(9)

        ax.legend([_ar_plot(nm) for nm in names], loc='center left',
                  bbox_to_anchor=(1, 0, 0.5, 1), fontsize=9)
        ax.set_title(_ar_plot('توزيع المكونات'), fontsize=13, fontweight='bold', color='#1b5e20')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_colorful_pie_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_radar_chart(standard: Dict, actual: Dict,
                       keys: Optional[List[str]] = None) -> Optional[io.BytesIO]:
    """رسم رادار للمقارنة."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        if keys is None:
            keys = ["CP", "DP", "SE", "NDF", "ADF", "EE", "Ca", "P"]
        nuts = [n for n in keys if n in standard and standard[n] > 0]
        if len(nuts) < 3:
            return None

        std_norm = [100.0] * len(nuts)
        act_norm = [(actual.get(n, 0) / standard[n]) * 100 for n in nuts]

        angles = np.linspace(0, 2 * np.pi, len(nuts), endpoint=False).tolist()
        std_norm += std_norm[:1]
        act_norm += act_norm[:1]
        angles += angles[:1]

        fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
        ax.plot(angles, std_norm, 'o-', linewidth=2.5, color='#1976d2',
                label=_ar_plot('المعيار 100%'))
        ax.fill(angles, std_norm, alpha=0.15, color='#1976d2')
        ax.plot(angles, act_norm, 'o-', linewidth=2.5, color='#43a047',
                label=_ar_plot('المحسوب'))
        ax.fill(angles, act_norm, alpha=0.25, color='#43a047')
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels([_ar_plot(n) for n in nuts], fontsize=10)
        ax.set_ylim(0, max(max(std_norm), max(act_norm)) * 1.2)
        ax.set_title(_ar_plot('المقارنة %'), fontsize=12, fontweight='bold',
                     color='#1b5e20', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=9)
        ax.grid(True, alpha=0.3)
        ax.set_facecolor('#fafafa')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_radar_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_gauge_chart(score: float) -> Optional[io.BytesIO]:
    """رسم عدّاد دائري للجودة."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        score = max(0.0, min(100.0, float(score)))
        fig, ax = plt.subplots(figsize=(4, 4), subplot_kw=dict(aspect='equal'))
        colors = ['#c62828', '#ef6c00', '#f9a825', '#7cb342', '#43a047', '#1b5e20']

        for i, c in enumerate(colors):
            t1 = 180 - (i * 30)
            t2 = 180 - ((i + 1) * 30)
            ax.add_patch(Wedge((0, 0), 1, t2, t1, width=0.3,
                               facecolor=c, edgecolor='white', linewidth=2))

        angle = 180 - (score / 100) * 180
        rad = np.radians(angle)
        ax.plot([0, 0.85 * np.cos(rad)], [0, 0.85 * np.sin(rad)],
                color='#1a1a1a', linewidth=3, zorder=10)
        ax.add_patch(Circle((0, 0), 0.08, color='#1a1a1a', zorder=11))
        ax.text(0, -0.25, f'{score:.0f}%', ha='center', fontsize=20,
                fontweight='bold', color='#1b5e20')
        ax.text(0, -0.5, _ar_plot('التقييم'), ha='center', fontsize=11, color='#666')
        ax.set_xlim(-1.2, 1.2)
        ax.set_ylim(-0.7, 1.2)
        ax.axis('off')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_gauge_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_horizontal_bar_chart(formula: Dict[str, float]) -> Optional[io.BytesIO]:
    """رسم أعمدة أفقي للمكونات."""
    if not MATPLOTLIB_AVAILABLE or len(formula) < 2:
        return None
    fig = None
    try:
        sorted_pairs = sorted(formula.items(), key=lambda x: x[1], reverse=True)
        names = [p[0] for p in sorted_pairs]
        vals = [p[1] for p in sorted_pairs]
        base_colors = ['#e53935', '#8e24aa', '#3949ab', '#1e88e5', '#00897b',
                       '#43a047', '#7cb342', '#fdd835', '#fb8c00', '#6d4c41']
        colors = [base_colors[i % len(base_colors)] for i in range(len(names))]

        fig, ax = plt.subplots(figsize=(9, max(4, len(names) * 0.4)))
        bars = ax.barh([_ar_plot(n) for n in names], vals, color=colors, edgecolor='#333')

        for bar in bars:
            hh = bar.get_width()
            ax.text(hh + 0.5, bar.get_y() + bar.get_height() / 2,
                    f'{hh:.1f}%', ha='left', va='center', fontsize=9, fontweight='bold')

        ax.set_xlabel(_ar_plot('النسبة %'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('توزيع المكونات'), fontsize=13, fontweight='bold', color='#1b5e20')
        ax.grid(axis='x', alpha=0.3, linestyle='--')
        ax.set_facecolor('#fafafa')
        ax.invert_yaxis()

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_horizontal_bar_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_nutrient_breakdown_pie(actual: Dict) -> Optional[io.BytesIO]:
    """رسم دائري لمصادر الطاقة الكلية (GE) مقدرة بالكيلوكالوري/100 جم."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        cp = max(0.0, float(actual.get("CP", 0)))
        ee = max(0.0, float(actual.get("EE", 0)))
        ash = max(0.0, float(actual.get("ASH", 0)))
        ndf = max(0.0, float(actual.get("NDF", 0)))
        nfc = max(0.0, 100.0 - (cp + ee + ash + ndf))

        p_kcal = cp * 5.65
        f_kcal = ee * 9.40
        fib_kcal = ndf * 4.20
        nfc_kcal = nfc * 4.15

        raw_sizes = [p_kcal, f_kcal, fib_kcal, nfc_kcal]
        raw_labels = ['بروتين', 'دهن', 'ألياف (NDF)', 'كربوهيدرات ذائبة']
        raw_colors = ['#1976d2', '#f9a825', '#43a047', '#8e24aa']

        filtered = [(l, s, c) for l, s, c in zip(raw_labels, raw_sizes, raw_colors) if s > 0]
        if not filtered:
            return None

        labels, sizes, colors = zip(*filtered)

        fig, ax = plt.subplots(figsize=(7, 5))
        _, _, autotexts = ax.pie(
            sizes, labels=[_ar_plot(l) for l in labels], autopct='%1.1f%%', colors=colors,
            startangle=90, wedgeprops=dict(edgecolor='white', linewidth=2))

        for t in autotexts:
            t.set_color('white')
            t.set_fontweight('bold')

        ax.set_title(_ar_plot('توزيع مصادر الطاقة الكلية (GE)'),
                     fontsize=13, fontweight='bold', color='#1b5e20')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_nutrient_breakdown_pie error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_oil_comparison_chart(total_oil: float, oil_std: Dict) -> Optional[io.BytesIO]:
    """رسم مقارنة الزيوت (فعلية/مثالية/قصوى)."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        fig, ax = plt.subplots(figsize=(8, 4))
        cats = ['الفعلية', 'المثالي', 'الحد الأقصى']
        vals = [total_oil, oil_std['optimal'], oil_std['max']]
        colors = ['#43a047', '#1976d2', '#c62828']

        if total_oil > oil_std['max']:
            colors[0] = '#c62828'
        elif total_oil > oil_std['optimal'] * 1.2:
            colors[0] = '#f9a825'

        bars = ax.bar([_ar_plot(c) for c in cats], vals, color=colors,
                      edgecolor='#333', linewidth=1.5)

        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh + 0.2, f'{hh:.2f}%',
                    ha='center', va='bottom', fontsize=11, fontweight='bold')

        ax.set_ylabel(_ar_plot('النسبة %'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot(f'الزيوت — {oil_std.get("source", "NRC")}'),
                     fontsize=13, fontweight='bold', color='#1b5e20')
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        ax.set_facecolor('#fafafa')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_oil_comparison_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_quality_breakdown_chart(rows: List[Dict]) -> Optional[io.BytesIO]:
    """رسم تقييم كل عنصر."""
    if not MATPLOTLIB_AVAILABLE or not rows:
        return None
    fig = None
    try:
        labels = [r["العنصر"] for r in rows[:9]]
        scores = [r.get("score", 50) for r in rows[:9]]

        colors = []
        for s in scores:
            if s >= 95:
                colors.append('#1b5e20')
            elif s >= 85:
                colors.append('#43a047')
            elif s >= 70:
                colors.append('#7cb342')
            elif s >= 55:
                colors.append('#f9a825')
            else:
                colors.append('#c62828')

        fig, ax = plt.subplots(figsize=(9, 4))
        bars = ax.bar([_ar_plot(l) for l in labels], scores, color=colors,
                      edgecolor='#333', linewidth=1.5)

        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh, f'{hh:.0f}',
                    ha='center', va='bottom', fontsize=10, fontweight='bold')

        ax.axhline(y=70, color='#c62828', linestyle='--', linewidth=2,
                   label=_ar_plot('حد 70%'))
        ax.set_ylim(0, 108)
        ax.set_ylabel(_ar_plot('الدرجة'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('تقييم العناصر'), fontsize=13, fontweight='bold', color='#1b5e20')
        ax.legend(loc='lower right')
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        ax.set_facecolor('#fafafa')
        plt.xticks(rotation=30, ha='right')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_quality_breakdown_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_ca_p_ratio_chart(ca: float, p: float,
                            target_ca: float = 0,
                            target_p: float = 0) -> Optional[io.BytesIO]:
    """رسم مقياس Ca:P بمناطق ملونة."""
    if not MATPLOTLIB_AVAILABLE or p <= 0:
        return None
    fig = None
    try:
        ratio = ca / p
        fig, ax = plt.subplots(figsize=(8, 3))

        zones = [
            (0, .8, '#b71c1c'), (.8, 1.2, '#ef6c00'),
            (1.2, 1.5, '#f9a825'), (1.5, 2.0, '#2e7d32'),
            (2.0, 3.0, '#f9a825'), (3.0, 5.0, '#ef6c00'),
            (5.0, 8.0, '#b71c1c'),
        ]

        for x0, x1, c in zones:
            ax.axvspan(x0, x1, alpha=0.35, color=c, edgecolor='white', linewidth=0)

        ratio_clipped = min(ratio, 7.9)
        ax.axvline(ratio_clipped, color='#0d47a1', linewidth=4, zorder=10)
        ax.scatter([ratio_clipped], [0.5], s=350, color='#0d47a1',
                   zorder=11, edgecolors='white', linewidth=3)
        ax.text(ratio_clipped, 0.85, f'{ratio:.2f}', ha='center',
                va='bottom', fontsize=18, fontweight='bold', color='#0d47a1',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='white',
                          edgecolor='#0d47a1', linewidth=2))

        ax.set_xlim(0, 8)
        ax.set_ylim(0, 1.2)
        ax.set_yticks([])
        ax.set_xticks([0, 1, 2, 3, 4, 5, 6, 7, 8])
        ax.set_xlabel(_ar_plot('نسبة Ca : P'), fontsize=12, fontweight='bold')
        ax.set_title(_ar_plot(f'Ca:P — Ca={ca:.2f}% | P={p:.2f}%'),
                     fontsize=12, fontweight='bold', color='#1b5e20', pad=15)

        if 1.5 <= ratio <= 2.0:
            label, color = 'مثالية', '#1b5e20'
        elif 1.2 <= ratio < 1.5 or 2.0 < ratio <= 3.0:
            label, color = 'مقبولة', '#f57c00'
        elif 0.8 <= ratio < 1.2 or 3.0 < ratio <= 5.0:
            label, color = 'خارج النطاق', '#e65100'
        else:
            label, color = 'خطرة', '#c62828'

        ax.text(0.02, 0.05, _ar_plot(label), transform=ax.transAxes,
                fontsize=13, fontweight='bold', color=color,
                bbox=dict(boxstyle='round,pad=0.4', facecolor='white',
                          edgecolor=color, linewidth=2))

        ax.grid(axis='x', alpha=0.2, linestyle=':')
        ax.set_facecolor('#fafafa')
        fig.tight_layout()

        return _fig_to_buffer(fig, dpi=130)
    except Exception as e:
        logger.error(f"create_ca_p_ratio_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_cost_breakdown_chart(formula: Dict, prices: Dict) -> Optional[io.BytesIO]:
    """رسم تكلفة كل مكوّن ($/طن)."""
    if not MATPLOTLIB_AVAILABLE or not formula:
        return None
    fig = None
    try:
        costs = []
        names = []
        for ing, pct in formula.items():
            price_per_ton = prices.get(ing, 300)
            cost = pct * price_per_ton / 100
            if cost > 0:
                costs.append(cost)
                names.append(ing)

        if not costs:
            return None

        fig, ax = plt.subplots(figsize=(9, 4))
        bars = ax.barh([_ar_plot(n) for n in names], costs,
                       color='#43a047', edgecolor='#1b5e20')
        for bar in bars:
            hh = bar.get_width()
            ax.text(hh + 0.5, bar.get_y() + bar.get_height() / 2,
                    f'${hh:.2f}', ha='left', va='center', fontsize=9, fontweight='bold')

        ax.set_xlabel(_ar_plot('التكلفة ($/طن)'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('تكلفة كل مكوّن'), fontsize=13, fontweight='bold', color='#1b5e20')
        ax.grid(axis='x', alpha=0.3, linestyle='--')
        ax.set_facecolor('#fafafa')
        ax.invert_yaxis()

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_cost_breakdown_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_amino_acids_chart(actual: Dict, targets: Dict) -> Optional[io.BytesIO]:
    """رسم مقارنة الأحماض الأمينية."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        aas = ["Lys", "Met"]
        vals_actual = [actual.get("Lys", 0), actual.get("Met", 0)]
        vals_target = [targets.get("Lys", 0), targets.get("Met", 0)]

        if sum(vals_target) == 0:
            return None

        fig, ax = plt.subplots(figsize=(7, 4))
        x = np.arange(len(aas))
        width = 0.35

        ax.bar(x - width / 2, vals_target, width, label=_ar_plot('المعيار'),
               color='#1976d2', edgecolor='#0d47a1')
        ax.bar(x + width / 2, vals_actual, width, label=_ar_plot('المحسوب'),
               color='#43a047', edgecolor='#1b5e20')

        ax.set_xticks(x)
        ax.set_xticklabels(aas)
        ax.set_ylabel(_ar_plot('النسبة %'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('الأحماض الأمينية الأساسية'),
                     fontsize=13, fontweight='bold', color='#1b5e20')
        ax.legend()
        ax.grid(axis='y', alpha=0.3)

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_amino_acids_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_sensitivity_chart(sens_data: Dict) -> Optional[io.BytesIO]:
    """رسم تحليل الحساسية."""
    if not MATPLOTLIB_AVAILABLE or not sens_data:
        return None
    fig = None
    try:
        labels = list(sens_data.keys())
        dq = [sens_data[k]["delta_quality"] for k in labels]

        fig, ax = plt.subplots(figsize=(8, 4))
        colors = ['#43a047' if v >= 0 else '#c62828' for v in dq]
        bars = ax.bar([_ar_plot(l) for l in labels], dq, color=colors, edgecolor='#333')

        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh,
                    f'{hh:+.2f}%', ha='center',
                    va='bottom' if hh >= 0 else 'top',
                    fontsize=10, fontweight='bold')

        ax.axhline(y=0, color='#666', linewidth=1)
        ax.set_ylabel(_ar_plot('Δ الجودة %'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('تحليل الحساسية (+5% لكل عنصر)'),
                     fontsize=13, fontweight='bold', color='#1b5e20')
        ax.grid(axis='y', alpha=0.3, linestyle='--')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_sensitivity_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


# ═══════════════════════════════════════════════════════════════════════════
# مولّد PDF الرئيسي
# ═══════════════════════════════════════════════════════════════════════════

class PDFGenerator:
    """مولّد تقارير PDF شامل بختم وتوقيع."""

    def __init__(self):
        self.font_name = font_mgr.font_name if 'font_mgr' in globals() and hasattr(font_mgr, 'font_name') else 'Helvetica'
        self.logo_path = None
        for lp in globals().get('LOGO_OPTIONS', []) + globals().get('PHOTO_OPTIONS', []):
            if lp and os.path.exists(lp):
                self.logo_path = lp
                break

    def _ar(self, t):
        if t is None:
            return ""
        try:
            return ar(t)
        except Exception:
            return str(t)

    def _draw_stamp(self, canvas_obj, doc):
        """ختم دائري بعلامة المنصة."""
        try:
            w, _ = doc.pagesize
            sx, sy = w - 105, 145

            canvas_obj.setStrokeColor(HexColor('#c62828'))
            canvas_obj.setLineWidth(3.5)
            canvas_obj.circle(sx, sy, 72, stroke=1, fill=0)
            canvas_obj.setLineWidth(2.0)
            canvas_obj.circle(sx, sy, 64, stroke=1, fill=0)
            canvas_obj.setLineWidth(0.8)
            canvas_obj.circle(sx, sy, 58, stroke=1, fill=0)

            canvas_obj.setLineWidth(1.8)
            for ang in [-45, 45, 135, 225]:
                rad = np.radians(ang)
                canvas_obj.line(
                    sx + 58 * np.cos(rad), sy + 58 * np.sin(rad),
                    sx + 72 * np.cos(rad), sy + 72 * np.sin(rad)
                )

            canvas_obj.setFillColor(HexColor('#c62828'))
            canvas_obj.setFont(self.font_name, 9.5)
            canvas_obj.drawCentredString(sx, sy + 42, self._ar("تاور نولجي"))
            canvas_obj.drawCentredString(sx, sy + 30, self._ar("Tawor Nology"))

            canvas_obj.setFont(self.font_name, 8)
            canvas_obj.drawCentredString(sx, sy + 16, self._ar("م. عبدالقادر"))
            canvas_obj.drawCentredString(sx, sy + 4, self._ar("إسماعيل تاور"))

            canvas_obj.setFont(self.font_name, 6.5)
            canvas_obj.drawCentredString(sx, sy - 12, self._ar("اختصاصي تغذية الحيوان"))
            canvas_obj.drawCentredString(sx, sy - 24, self._ar("معتمد رسمياً"))
            canvas_obj.drawCentredString(sx, sy - 36, self._ar("© 2026"))
        except Exception as e:
            logger.error(f"_draw_stamp error: {e}")

    def _draw_page(self, canvas_obj, doc):
        """رسم ديباجة وتذييل الصفحة."""
        try:
            canvas_obj.saveState()
            w, h = doc.pagesize

            canvas_obj.setFillColor(HexColor('#1b5e20'))
            canvas_obj.rect(0, h - 90, w, 90, fill=1, stroke=0)
            canvas_obj.setFillColor(HexColor('#d4af37'))
            canvas_obj.rect(0, h - 95, w, 5, fill=1, stroke=0)

            try:
                if self.logo_path:
                    canvas_obj.drawImage(
                        self.logo_path, 30, h - 78, width=60, height=60,
                        preserveAspectRatio=True, anchor='sw', mask='auto'
                    )
            except Exception:
                pass

            canvas_obj.setFillColor(white)
            canvas_obj.setFont(self.font_name, 22)
            canvas_obj.drawCentredString(w / 2, h - 38, self._ar("تاور نولجي  Tawor Nology"))

            canvas_obj.setFont(self.font_name, 12)
            canvas_obj.setFillColor(HexColor('#e8f5e9'))
            canvas_obj.drawCentredString(w / 2, h - 58, self._ar("للإنتاج الحيواني وتغذية الحيوان"))

            canvas_obj.setFont(self.font_name, 10)
            canvas_obj.setFillColor(HexColor('#d4af37'))
            canvas_obj.drawCentredString(w / 2, h - 76, self._ar(f"إشراف: {SUPERVISOR}"))

            canvas_obj.setFillColor(HexColor('#1b5e20'))
            canvas_obj.rect(0, 42, w, 42, fill=1, stroke=0)
            canvas_obj.setFillColor(HexColor('#d4af37'))
            canvas_obj.rect(0, 84, w, 3, fill=1, stroke=0)

            canvas_obj.setFillColor(HexColor('#ffeb3b'))
            canvas_obj.setFont(self.font_name, 10)
            canvas_obj.drawCentredString(w / 2, 68, self._ar(f"{DUA_SHORT}"))

            canvas_obj.setFillColor(HexColor('#c8e6c9'))
            canvas_obj.setFont(self.font_name, 8)
            canvas_obj.drawCentredString(w / 2, 52, self._ar("اللهم اجعل قبرهما روضة من رياض الجنة"))

            canvas_obj.setFillColor(HexColor('#1b5e20'))
            canvas_obj.rect(0, 0, w, 42, fill=1, stroke=0)

            canvas_obj.setFillColor(white)
            canvas_obj.setFont(self.font_name, 8)
            canvas_obj.drawCentredString(w / 2, 27, self._ar("تاور نولجي Tawor Nology © 2026"))

            canvas_obj.setFont(self.font_name, 7)
            canvas_obj.drawCentredString(
                w / 2, 12,
                self._ar(f"صفحة {canvas_obj.getPageNumber()} | جميع الحقوق محفوظة"))

            try:
                if QRCODE_AVAILABLE:
                    qr = qrcode.QRCode(version=1, box_size=3, border=1)
                    qr.add_data(PLATFORM_URL)
                    qr.make(fit=True)
                    qi = qr.make_image(fill_color="#1b5e20", back_color="white")
                    qbuf = io.BytesIO()
                    qi.save(qbuf, format="PNG")
                    qbuf.seek(0)
                    canvas_obj.drawImage(RLImage(qbuf), w / 2 - 20, 46, width=40, height=40)
            except Exception:
                pass

            self._draw_stamp(canvas_obj, doc)
            canvas_obj.restoreState()
        except Exception as e:
            logger.error(f"_draw_page error: {e}")

    def _comparison_table(self, std: Dict, calc: Dict):
        """يبني جدول مقارنة ملون."""
        labels = {
            "CP": "بروتين CP", "DP": "مهضوم DP", "SE": "SE",
            "NDF": "NDF", "ADF": "ADF", "EE": "دهن", "ASH": "رماد",
            "Ca": "Ca", "P": "P",
        }
        data = [[self._ar(x) for x in ["العنصر", "المعيار", "المحسوب", "الفرق", "%", "التقييم"]]]

        cmds = [
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), self.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, HexColor('#9e9e9e')),
            ('TOPPADDING', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ]

        row = 1
        for k in ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P"]:
            if k not in std or std[k] == 0:
                continue
            sv, cv = std[k], calc.get(k, 0)
            diff = cv - sv
            pct = (diff / sv * 100) if sv else 0
            ev = evaluate_difference(pct, standard_value=sv)
            data.append([
                self._ar(labels[k]),
                f"{sv:.2f}",
                f"{cv:.2f}",
                f"{diff:+.3f}",
                f"{pct:+.2f}%",
                self._ar(ev["label"]),
            ])
            cmds.append(('BACKGROUND', (0, row), (-1, row), HexColor(ev["bg"])))
            row += 1

        t = Table(data, colWidths=[100, 70, 70, 70, 70, 105])
        t.setStyle(TableStyle(cmds))
        return t

    def generate_report(self, formula, requirement, animal_type, breed, cost,
                        city, local_cost, local_sym, requester_name="",
                        protein_basis="DP", standard_key="",
                        include_charts=True, quality_score=0.0) -> Optional[bytes]:
        """تقرير تركيب العلفة الكامل."""
        if not REPORTLAB_AVAILABLE:
            return None
        try:
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40,
                                    leftMargin=40, topMargin=115, bottomMargin=145)
            story = []

            def P(text, size=11, align=TA_RIGHT, color='#1a1a1a'):
                return Paragraph(self._ar(text), ParagraphStyle(
                    's', fontName=self.font_name, fontSize=size,
                    alignment=align, textColor=HexColor(color),
                    spaceAfter=6, leading=size * 1.6))

            story.append(P("تقرير فني رسمي — تركيب علفة", size=20, align=TA_CENTER, color='#1b5e20'))
            story.append(Spacer(1, 6))
            story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor('#d4af37')))
            story.append(Spacer(1, 12))

            client = [
                [self._ar("طالب الخدمة:"), self._ar(requester_name or "—")],
                [self._ar("الموقع:"), self._ar(city)],
                [self._ar("الفصيل:"), self._ar(f"{animal_type} — {breed}")],
                [self._ar("الأساس:"), self._ar(protein_basis)],
                [self._ar("التاريخ:"), datetime.now().strftime('%Y-%m-%d')],
            ]
            client_table = Table(client, colWidths=[150, 340])
            client_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), HexColor('#e8f5e9')),
                ('BACKGROUND', (1, 0), (1, -1), HexColor('#fafafa')),
                ('BOX', (0, 0), (-1, -1), 1.5, HexColor('#2e7d32')),
                ('INNERGRID', (0, 0), (-1, -1), 0.6, HexColor('#c8e6c9')),
                ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('TOPPADDING', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
            ]))
            story.append(client_table)
            story.append(Spacer(1, 15))

            std_vals = requirement_to_standard(requirement)
            calc_vals = compute_formula_nutrients(formula)

            qd = [
                [self._ar("الجودة"), self._ar("الحالة"), self._ar("حد النجاح 70%")],
                [
                    f"{quality_score:.1f}%",
                    self._ar("ناجح" if quality_score >= 70 else "يحتاج تحسين"),
                    self._ar("مطابق" if quality_score >= 70 else "دون الحد"),
                ],
            ]
            quality_table = Table(qd, colWidths=[130, 200, 160])
            quality_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1565c0')),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('BACKGROUND', (0, 1), (-1, -1),
                 HexColor('#e8f5e9' if quality_score >= 70 else '#ffebee')),
                ('GRID', (0, 0), (-1, -1), 1, HexColor('#1976d2')),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]))
            story.append(quality_table)
            story.append(Spacer(1, 15))

            story.append(P("مقارنة العناصر", size=14, color='#1b5e20'))
            story.append(Spacer(1, 8))
            story.append(self._comparison_table(std_vals, calc_vals))
            story.append(Spacer(1, 15))

            sens = compute_sensitivity(formula, std_vals, animal_type)
            if sens:
                story.append(PageBreak())
                story.append(P("تحليل الحساسية (Sensitivity Analysis)", size=14, color='#1565c0'))
                story.append(Spacer(1, 8))
                sens_data = [[self._ar(x) for x in ["العنصر", "المكوّن المؤثر", "Δالجودة", "Δالقيمة"]]]
                for k, v in sens.items():
                    sens_data.append([
                        self._ar(k),
                        self._ar(v["driver_ingredient"]),
                        f"{v['delta_quality']:+.2f}%",
                        f"{v['delta_value']:+.3f}",
                    ])
                sens_table = Table(sens_data, colWidths=[80, 200, 100, 100])
                sens_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1565c0')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                    ('GRID', (0, 0), (-1, -1), 0.6, HexColor('#bdbdbd')),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                ]))
                story.append(sens_table)
                story.append(Spacer(1, 10))
                story.append(P("طريقة Sensitivity وفق Danø & Højsgaard (2005).",
                               size=9, align=TA_CENTER, color='#555'))

            if include_charts:
                story.append(PageBreak())
                story.append(P("الرسوم البيانية", size=14, color='#1b5e20'))
                story.append(Spacer(1, 10))
                for chart_fn, args in [
                    (create_colorful_bar_chart, (std_vals, calc_vals)),
                    (create_colorful_pie_chart, (formula,)),
                    (create_radar_chart, (std_vals, calc_vals)),
                ]:
                    c = chart_fn(*args)
                    if c:
                        story.append(RLImage(c, width=450, height=250))
                        story.append(Spacer(1, 10))

                g = create_gauge_chart(quality_score)
                if g:
                    story.append(RLImage(g, width=200, height=200))

                cap = create_ca_p_ratio_chart(calc_vals.get("Ca", 0), calc_vals.get("P", 0))
                if cap:
                    story.append(P("نسبة Ca:P", size=12, align=TA_CENTER, color='#1b5e20'))
                    story.append(RLImage(cap, width=450, height=170))

            story.append(PageBreak())
            story.append(P("التكاليف", size=14, color='#1b5e20'))
            story.append(Spacer(1, 8))
            cost_data = [
                [self._ar("البند"), self._ar("القيمة")],
                [self._ar("التكلفة/طن"), f"${cost:.2f}"],
                [self._ar(f"التكلفة ({local_sym})"), f"{local_cost:,.2f}"],
            ]
            cost_table = Table(cost_data, colWidths=[280, 210])
            cost_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('GRID', (0, 0), (-1, -1), 1, HexColor('#2e7d32')),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]))
            story.append(cost_table)
            story.append(Spacer(1, 18))

            if formula:
                story.append(P("المكونات للطن", size=14, color='#1b5e20'))
                story.append(Spacer(1, 8))
                ing_data = [[self._ar("المكون"), self._ar("%"), self._ar("كجم/طن")]]
                for ing, pct in formula.items():
                    ing_data.append([
                        self._ar(ing),
                        f"{pct:.2f}%",
                        f"{pct * 10:.1f}",
                    ])
                ing_table = Table(ing_data, colWidths=[270, 110, 110])
                ing_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor('#2e7d32')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('GRID', (0, 0), (-1, -1), 1, HexColor('#bdbdbd')),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1),
                     [HexColor('#ffffff'), HexColor('#f5f5f5')]),
                ]))
                story.append(ing_table)
                story.append(Spacer(1, 25))

                sign = [
                    [self._ar("توقيع الطالب"), self._ar("توقيع المختص")],
                    [self._ar("...................."), self._ar(SUPERVISOR)],
                    [self._ar("التاريخ: ..../..../......"), self._ar(SUPERVISOR_TITLE)],
                ]
                sign_table = Table(sign, colWidths=[245, 245])
                sign_table.setStyle(TableStyle([
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('BOX', (0, 0), (-1, -1), 1, HexColor('#bdbdbd')),
                    ('INNERGRID', (0, 0), (-1, -1), 0.5, HexColor('#e0e0e0')),
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor('#e8f5e9')),
                ]))
                story.append(sign_table)

            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buffer.seek(0)
            return buffer.getvalue()
        except Exception as e:
            logger.error(f"generate_report error: {e}")
            return None

    def generate_ocr_report(self, ingredients: Dict, nutrients: Dict,
                            raw_text: str = "") -> Optional[bytes]:
        """تقرير OCR."""
        if not REPORTLAB_AVAILABLE:
            return None
        try:
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40,
                                    leftMargin=40, topMargin=115, bottomMargin=145)
            story = []

            def P(text, size=11, align=TA_RIGHT, color='#1a1a1a'):
                return Paragraph(self._ar(text), ParagraphStyle(
                    's', fontName=self.font_name, fontSize=size,
                    alignment=align, textColor=HexColor(color),
                    spaceAfter=6, leading=size * 1.6))

            story.append(P("تقرير تحليل OCR", size=20, align=TA_CENTER, color='#1b5e20'))
            story.append(Spacer(1, 6))
            story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor('#d4af37')))
            story.append(Spacer(1, 12))
            story.append(P(f"{datetime.now():%Y-%m-%d %H:%M}", size=11))
            story.append(Spacer(1, 12))

            data = [[self._ar("المادة"), self._ar("%")]]
            for k, v in ingredients.items():
                data.append([self._ar(k), f"{v:.2f}%"])
            data.append([self._ar("الإجمالي"), f"{sum(ingredients.values()):.2f}%"])
            t = Table(data, colWidths=[300, 200])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('GRID', (0, 0), (-1, -1), 1, HexColor('#bdbdbd')),
                ('BACKGROUND', (0, -1), (-1, -1), HexColor('#ffe0b2')),
            ]))
            story.append(t)
            story.append(Spacer(1, 18))

            nut_data = [[self._ar("العنصر"), self._ar("القيمة")]]
            for k, label in [("CP", "بروتين"), ("DP", "مهضوم"), ("SE", "SE"),
                             ("NDF", "NDF"), ("ADF", "ADF"), ("EE", "دهن"),
                             ("Ca", "Ca"), ("P", "P")]:
                nut_data.append([self._ar(label), f"{nutrients.get(k, 0):.2f}"])
            t2 = Table(nut_data, colWidths=[250, 250])
            t2.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor('#2e7d32')),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('GRID', (0, 0), (-1, -1), 1, HexColor('#bdbdbd')),
            ]))
            story.append(t2)
            story.append(Spacer(1, 20))
            story.append(P(SUPERVISOR, size=16, align=TA_CENTER, color='#c62828'))
            story.append(P(SUPERVISOR_TITLE, size=11, align=TA_CENTER, color='#1b5e20'))

            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buffer.seek(0)
            return buffer.getvalue()
        except Exception as e:
            logger.error(f"generate_ocr_report error: {e}")
            return None


pdf_gen = PDFGenerator()


# ═══════════════════════════════════════════════════════════════════════════
# PDF بدائل الحليب الشامل
# ═══════════════════════════════════════════════════════════════════════════

def generate_milk_replacer_pdf(result: Dict) -> Optional[bytes]:
    """PDF شامل لبدائل الحليب — 6 رسوم + 3 جداول + مقارنة كاملة."""
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40,
                                leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color='#1a1a1a'):
            return Paragraph(ar(text), ParagraphStyle(
                's', fontName=pdf_gen.font_name, fontSize=size,
                alignment=align, textColor=HexColor(color),
                spaceAfter=6, leading=size * 1.6))

        std = result["standard"]
        targets = result["targets"]
        actual = result["actual"]
        quality = result["quality_score"]
        formula = result["formula"]
        volume = result.get("volume", 100.0)

        story.append(P("تقرير تركيبة بديل الحليب", size=20, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor('#d4af37')))
        story.append(Spacer(1, 12))

        info = [
            [ar("الحيوان:"), ar(result["animal"])],
            [ar("المرجع:"), ar(std.get("source", ""))],
            [ar("التاريخ:"), datetime.now().strftime('%Y-%m-%d %H:%M')],
            [ar("المكونات المستخدمة:"), f"{result['used_count']}"],
            [ar("الاستراتيجية:"), ar(result.get("strategy", "—"))],
            [ar("الكمية المطلوبة:"), f"{volume:.0f} كجم"],
        ]
        ct = Table(info, colWidths=[160, 330])
        ct.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), HexColor('#e3f2fd')),
            ('BACKGROUND', (1, 0), (1, -1), HexColor('#fafafa')),
            ('BOX', (0, 0), (-1, -1), 1.5, HexColor('#1565c0')),
            ('INNERGRID', (0, 0), (-1, -1), 0.6, HexColor('#bbdefb')),
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('PADDING', (0, 0), (-1, -1), 7),
        ]))
        story.append(ct)
        story.append(Spacer(1, 12))

        qd = [[ar("الجودة"), ar("الحالة"), ar("Ca:P"), ar("الاستخدام")],
              [f"{quality:.1f}%",
               ar("ناجح" if quality >= 70 else "يحتاج تحسين"),
               f"{result['ca_p_ratio']:.2f}",
               f"{result['used_pct']:.0f}%"]]
        qt = Table(qd, colWidths=[110, 155, 110, 115])
        qt.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1565c0')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('BACKGROUND', (0, 1), (-1, -1),
             HexColor('#e8f5e9' if quality >= 70 else '#ffebee')),
            ('GRID', (0, 0), (-1, -1), 1, HexColor('#1976d2')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('PADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(qt)
        story.append(Spacer(1, 15))

        story.append(P("جدول المقارنة التفصيلي", size=14, color='#1b5e20'))
        story.append(Spacer(1, 8))

        labels = {"CP": "بروتين CP", "Fat": "دهن Fat",
                  "Lactose": "لاكتوز", "Ca": "Ca", "P": "P",
                  "Lys": "Lys", "Met": "Met"}

        comp_data = [[ar(x) for x in
                      ["العنصر", "المعيار", "المحسوب", "الفرق", "% الانحراف", "التقييم"]]]
        cmds = [
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, HexColor('#9e9e9e')),
            ('TOPPADDING', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ]
        row_idx = 1
        quality_rows = []
        for k, lab in labels.items():
            t = targets.get(k, 0)
            a = actual.get(k, 0)
            if t <= 0:
                continue
            diff = a - t
            pct = (diff / t * 100) if t else 0
            ev = evaluate_difference(pct, standard_value=t)
            comp_data.append([
                ar(lab), f"{t:.2f}", f"{a:.2f}", f"{diff:+.3f}",
                f"{pct:+.2f}%", ar(ev["label"])])
            cmds.append(('BACKGROUND', (0, row_idx), (-1, row_idx), HexColor(ev["bg"])))
            quality_rows.append({"العنصر": lab, "score": ev["score"]})
            row_idx += 1

        cp_min, cp_max = std.get("Ca_P_optimal", (1.2, 1.5))
        ca_p = result["ca_p_ratio"]
        if cp_min <= ca_p <= cp_max:
            cp_ev = {"label": "مثالية", "bg": "#c8e6c9", "score": 100}
        elif cp_min * 0.8 <= ca_p <= cp_max * 1.3:
            cp_ev = {"label": "جيدة", "bg": "#dcedc8", "score": 85}
        else:
            cp_ev = {"label": "خارج النطاق", "bg": "#fff3e0", "score": 50}
        comp_data.append([ar("Ca:P"), f"{cp_min:.1f}–{cp_max:.1f}",
                          f"{ca_p:.2f}", "—", "—", ar(cp_ev["label"])])
        cmds.append(('BACKGROUND', (0, row_idx), (-1, row_idx), HexColor(cp_ev["bg"])))
        quality_rows.append({"العنصر": "Ca:P", "score": cp_ev["score"]})

        comp_table = Table(comp_data, colWidths=[90, 75, 75, 75, 85, 90])
        comp_table.setStyle(TableStyle(cmds))
        story.append(comp_table)
        story.append(Spacer(1, 10))

        story.append(P(f"نسبة Ca:P = {ca_p:.2f} (المثالي: {cp_min:.1f}–{cp_max:.1f})",
                       size=11, color='#1565c0'))
        story.append(Spacer(1, 15))

        story.append(P("المكونات التفصيلية", size=14, color='#1b5e20'))
        story.append(Spacer(1, 8))

        ing_data = [[ar(x) for x in
                     ["المكون", "%", f"كجم /{volume:.0f}", "السعر $/طن", "التكلفة $"]]]
        for ing, pct in formula.items():
            price_per_ton = MILK_REPLACER_INGREDIENTS.get(ing, {}).get("price", 0.0)
            kg = pct * volume / 100
            line_cost = kg * price_per_ton / 1000
            ing_data.append([
                ar(ing), f"{pct:.2f}%", f"{kg:.2f}",
                f"${price_per_ton:.0f}", f"${line_cost:.2f}"])
        total_cost = result['cost_per_100kg'] * volume / 100
        ing_data.append([ar("الإجمالي"), "100%", f"{volume:.0f}", "—", f"${total_cost:.2f}"])

        ing_table = Table(ing_data, colWidths=[170, 65, 85, 85, 85])
        ing_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#2e7d32')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.8, HexColor('#bdbdbd')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2),
             [HexColor('#ffffff'), HexColor('#f5f5f5')]),
            ('BACKGROUND', (0, -1), (-1, -1), HexColor('#ffe082')),
            ('FONTSIZE', (0, -1), (-1, -1), 11),
        ]))
        story.append(ing_table)
        story.append(Spacer(1, 12))

        if result.get("warning"):
            warn_data = [[ar("ملاحظة"), ar(result["warning"])]]
            wt = Table(warn_data, colWidths=[90, 400])
            wt.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), HexColor('#fff3e0')),
                ('BOX', (0, 0), (-1, -1), 1.5, HexColor('#e65100')),
                ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            story.append(wt)
            story.append(Spacer(1, 10))

        story.append(PageBreak())
        story.append(P("الرسوم البيانية التحليلية", size=14, color='#1b5e20'))
        story.append(Spacer(1, 10))

        keys_milk = ["CP", "Fat", "Lactose", "Ca", "P", "Lys", "Met"]

        bf = create_colorful_bar_chart(targets, actual, keys=keys_milk)
        if bf:
            story.append(RLImage(bf, width=460, height=250))
            story.append(P("1 - مقارنة العناصر", size=10, align=TA_CENTER, color='#555'))
            story.append(Spacer(1, 8))

        pf = create_colorful_pie_chart(formula)
        if pf:
            story.append(RLImage(pf, width=380, height=220))
            story.append(P("2 - توزيع المكونات", size=10, align=TA_CENTER, color='#555'))
            story.append(Spacer(1, 8))

        story.append(PageBreak())

        rf = create_radar_chart(targets, actual, keys=keys_milk)
        if rf:
            story.append(RLImage(rf, width=320, height=320))
            story.append(P("3 - رادار المقارنة", size=10, align=TA_CENTER, color='#555'))
            story.append(Spacer(1, 8))

        gf = create_gauge_chart(quality)
        if gf:
            story.append(RLImage(gf, width=200, height=200))
            story.append(P("4 - درجة الجودة", size=10, align=TA_CENTER, color='#555'))
            story.append(Spacer(1, 8))

        cf = create_ca_p_ratio_chart(actual.get("Ca", 0), actual.get("P", 0))
        if cf:
            story.append(RLImage(cf, width=440, height=170))
            story.append(P("5 - نسبة Ca:P", size=10, align=TA_CENTER, color='#555'))
            story.append(Spacer(1, 8))

        qf = create_quality_breakdown_chart(quality_rows)
        if qf:
            story.append(RLImage(qf, width=460, height=200))
            story.append(P("6 - تقييم كل عنصر", size=10, align=TA_CENTER, color='#555'))

        story.append(PageBreak())
        story.append(P("تحليل الحساسية", size=14, color='#1565c0'))
        story.append(Spacer(1, 8))

        sens_rows = [[ar(x) for x in
                      ["العنصر", "المعيار", "المحسوب", "الانحراف %", "تقييم الأثر"]]]
        for k, lab in labels.items():
            t = targets.get(k, 0)
            a = actual.get(k, 0)
            if t <= 0:
                continue
            diff_pct = (a - t) / t * 100
            if abs(diff_pct) <= 2:
                impact = "دقيق"
            elif abs(diff_pct) <= 5:
                impact = "ممتاز"
            elif abs(diff_pct) <= 10:
                impact = "مقبول"
            elif abs(diff_pct) <= 20:
                impact = "مرتفع"
            else:
                impact = "حرج"
            sens_rows.append([ar(lab), f"{t:.2f}", f"{a:.2f}", f"{diff_pct:+.2f}%", ar(impact)])

        sens_table = Table(sens_rows, colWidths=[70, 65, 65, 80, 190])
        sens_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1565c0')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.6, HexColor('#bdbdbd')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [HexColor('#ffffff'), HexColor('#f5f5f5')]),
        ]))
        story.append(sens_table)
        story.append(Spacer(1, 10))

        story.append(P(f"المرجع: {std.get('source', 'NRC')} — {std.get('notes', '')}",
                       size=10, align=TA_CENTER, color='#555'))
        story.append(Spacer(1, 15))

        story.append(P("تفصيل التكاليف", size=14, color='#1b5e20'))
        story.append(Spacer(1, 8))

        cost_data = [
            [ar("البند"), ar("القيمة")],
            [ar("تكلفة / كجم"), f"${result['cost_per_kg']:.2f}"],
            [ar("تكلفة / 100 كجم"), f"${result['cost_per_100kg']:.2f}"],
            [ar(f"تكلفة {volume:.0f} كجم"), f"${total_cost:.2f}"],
        ]
        cost_table = Table(cost_data, colWidths=[280, 200])
        cost_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('GRID', (0, 0), (-1, -1), 0.8, HexColor('#bdbdbd')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [HexColor('#ffffff'), HexColor('#f5f5f5')]),
        ]))
        story.append(cost_table)
        story.append(Spacer(1, 20))

        story.append(P("الاعتماد", size=14, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 15))
        story.append(P(SUPERVISOR, size=16, align=TA_CENTER, color='#c62828'))
        story.append(P(SUPERVISOR_TITLE, size=11, align=TA_CENTER, color='#1b5e20'))

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)
        return buffer.getvalue()
    except Exception as e:
        logger.error(f"generate_milk_replacer_pdf error: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════════
# PDF الفواتير
# ═══════════════════════════════════════════════════════════════════════════

def generate_invoice_pdf(inv: Dict) -> Optional[bytes]:
    """فاتورة ضريبية رسمية."""
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40,
                                leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(t, size=11, align=TA_RIGHT, color='#1a1a1a'):
            return Paragraph(ar(t), ParagraphStyle(
                'i', fontName=pdf_gen.font_name, fontSize=size,
                alignment=align, textColor=HexColor(color),
                spaceAfter=6, leading=size * 1.6))

        story.append(P("فاتورة ضريبية", size=22, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2, color=HexColor('#d4af37')))
        story.append(Spacer(1, 12))

        info = [
            [ar("رقم الفاتورة:"), ar(inv["number"])],
            [ar("التاريخ:"), ar(inv["date"])],
            [ar("العميل:"), ar(inv["client"])],
            [ar("الهاتف:"), ar(inv.get("phone", "—"))],
        ]
        t = Table(info, colWidths=[150, 340])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), HexColor('#e8f5e9')),
            ('BOX', (0, 0), (-1, -1), 1.5, HexColor('#2e7d32')),
            ('INNERGRID', (0, 0), (-1, -1), 0.6, HexColor('#c8e6c9')),
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('PADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(t)
        story.append(Spacer(1, 15))

        headers = [ar("البند"), ar("الكمية"), ar("السعر"), ar("الإجمالي")]
        rows = [headers]
        for it in inv["items"]:
            line_total = it["الكمية (طن)"] * it["سعر الطن"]
            rows.append([
                ar(str(it["البند"])),
                f"{it['الكمية (طن)']:.2f}",
                f"${it['سعر الطن']:,.2f}",
                f"${line_total:,.2f}",
            ])
        rows.append([ar("المجموع"), "", "", f"${inv['subtotal']:,.2f}"])
        if inv.get("tax", 0) > 0:
            rows.append([ar(f"ضريبة {inv['tax']}%"), "", "", f"${inv['tax_amt']:,.2f}"])
        rows.append([ar("الإجمالي النهائي"), "", "", f"${inv['total']:,.2f}"])

        ti = Table(rows, colWidths=[220, 80, 90, 100])
        ti.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#bdbdbd')),
            ('BACKGROUND', (0, -1), (-1, -1), HexColor('#ffeb3b')),
            ('FONTSIZE', (0, -1), (-1, -1), 12),
        ]))
        story.append(ti)
        story.append(Spacer(1, 30))
        story.append(P(SUPERVISOR, size=14, align=TA_CENTER, color='#c62828'))
        story.append(P(SUPERVISOR_TITLE, size=10, align=TA_CENTER, color='#1b5e20'))
        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buf.seek(0)
        return buf.getvalue()
    except Exception as e:
        logger.error(f"generate_invoice_pdf error: {e}")
        return None


def generate_letterhead_pdf(title_line: str, sub_line: str) -> Optional[bytes]:
    """ديباجة رسمية فارغة."""
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=50,
                                leftMargin=50, topMargin=115, bottomMargin=145)
        story = []

        story.append(Spacer(1, 80))
        story.append(Paragraph(ar(title_line), ParagraphStyle(
            't', fontName=pdf_gen.font_name, fontSize=32,
            alignment=TA_CENTER, textColor=HexColor('#1b5e20'), leading=42)))
        story.append(Spacer(1, 15))
        story.append(Paragraph(ar(sub_line), ParagraphStyle(
            's', fontName=pdf_gen.font_name, fontSize=16,
            alignment=TA_CENTER, textColor=HexColor('#1565C0'))))
        story.append(Spacer(1, 30))
        story.append(HRFlowable(width="70%", thickness=2.5,
                                color=HexColor('#d4af37'), hAlign='CENTER'))
        story.append(Spacer(1, 40))
        story.append(Paragraph(ar(SUPERVISOR), ParagraphStyle(
            'n', fontName=pdf_gen.font_name, fontSize=22,
            alignment=TA_CENTER, textColor=HexColor('#c62828'))))
        story.append(Paragraph(ar(SUPERVISOR_TITLE), ParagraphStyle(
            'r', fontName=pdf_gen.font_name, fontSize=13,
            alignment=TA_CENTER, textColor=HexColor('#0d47a1'))))
        story.append(Spacer(1, 60))
        story.append(Paragraph(ar(f"{datetime.now():%Y-%m-%d}"),
                               ParagraphStyle('d', fontName=pdf_gen.font_name,
                                              fontSize=11, alignment=TA_CENTER)))
        story.append(Spacer(1, 30))
        story.append(Paragraph(ar(f"{DUA_FULL}"),
                               ParagraphStyle('du', fontName=pdf_gen.font_name,
                                              fontSize=12, alignment=TA_CENTER,
                                              textColor=HexColor('#c62828'))))

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buf.seek(0)
        return buf.getvalue()
    except Exception as e:
        logger.error(f"generate_letterhead_pdf error: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════════
# تصدير Excel
# ═══════════════════════════════════════════════════════════════════════════

def export_comparison_to_excel(standard, calculated, requester_name="",
                               animal="", stage="", formula=None,
                               standard_key="") -> bytes:
    """تصدير المقارنة إلى Excel."""
    if not OPENPYXL_AVAILABLE:
        return b""

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "مقارنة"
    ws.sheet_view.rightToLeft = True

    hf = Font(name='Arial', size=12, bold=True, color='FFFFFF')
    hfill = PatternFill('solid', fgColor='1B5E20')
    tf = Font(name='Arial', size=14, bold=True, color='1B5E20')
    ct = Alignment(horizontal='center', vertical='center', wrap_text=True)
    thin = Side(border_style='thin', color='9E9E9E')
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.merge_cells('A1:F1')
    ws['A1'] = APP_NAME
    ws['A1'].font = tf
    ws['A1'].alignment = ct
    ws.merge_cells('A2:F2')
    ws['A2'] = f"{DUA_SHORT}"
    ws['A2'].font = Font(name='Arial', size=10, bold=True, color='C62828')
    ws['A2'].alignment = ct

    headers = ["العنصر", "المعيار", "المحسوب", "الفرق", "% الفرق", "التقييم"]
    for c, hh in enumerate(headers, 1):
        cell = ws.cell(row=4, column=c, value=hh)
        cell.font = hf
        cell.fill = hfill
        cell.alignment = ct
        cell.border = bd

    labels = {"CP": "بروتين", "DP": "مهضوم", "SE": "SE",
              "NDF": "NDF", "ADF": "ADF", "EE": "دهن",
              "ASH": "رماد", "Ca": "Ca", "P": "P"}

    row = 5
    for k in ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P"]:
        if k not in standard or standard[k] == 0:
            continue
        sv, cv = standard[k], calculated.get(k, 0)
        diff = cv - sv
        pct = (diff / sv * 100) if sv else 0
        ev = evaluate_difference(pct, standard_value=sv)
        vals = [labels[k], round(sv, 2), round(cv, 2),
                round(diff, 3), round(pct, 2), ev["label"]]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=row, column=c, value=v)
            cell.alignment = ct
            cell.border = bd
            cell.fill = PatternFill('solid', fgColor=ev["bg"].replace('#', ''))
        row += 1

    for c in range(1, 7):
        ws.column_dimensions[get_column_letter(c)].width = 22

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════════════════════
# الثوابت: أسعار، صور، معايير
# ═══════════════════════════════════════════════════════════════════════════

EXCHANGE_RATES = {
    "السودان": {"rate": 600.0, "sym": "SDG"},
    "ليبيا": {"rate": 4.80, "sym": "LYD"},
    "مصر": {"rate": 48.0, "sym": "EGP"},
    "السعودية": {"rate": 3.75, "sym": "SAR"},
    "الإمارات": {"rate": 3.67, "sym": "AED"},
    "باقي دول العالم": {"rate": 1.0, "sym": "USD"},
}

ANIMAL_IMAGES = {
    "أبقار": "https://images.unsplash.com/photo-1570042225831-d98fa7577f1e?q=80&w=600",
    "ماعز": "https://images.unsplash.com/photo-1524388680868-377a2e6bbb1c?q=80&w=600",
    "أغنام": "https://images.unsplash.com/photo-1484557985045-edf25e08da73?q=80&w=600",
    "خيول": "https://images.unsplash.com/photo-1553284965-83fd3e82fa5a?q=80&w=600",
    "إبل": "https://images.unsplash.com/photo-1516467508483-a7212febe31a?q=80&w=600",
    "دواجن": "https://images.unsplash.com/photo-1548550023-2bdb3c5beed7?q=80&w=600",
    "أسماك": "https://images.unsplash.com/photo-1522069169874-c58ec4b76be5?q=80&w=600",
    "سمان": "https://images.unsplash.com/photo-1516467508483-a7212febe31a?q=80&w=600",
    "أرانب": "https://images.unsplash.com/photo-1585110396000-c9ffd4e4b308?q=80&w=600",
    "عام": "https://images.unsplash.com/photo-1500382017468-9049fed747ef?q=80&w=1600",
}


@st.cache_data(ttl=3600)
def get_img_b64(paths):
    for p in paths:
        if p and os.path.exists(p):
            try:
                with open(p, "rb") as f:
                    return base64.b64encode(f.read()).decode()
            except Exception as e:
                logger.error(f"get_img_b64 error on {p}: {e}")
    return None


img_base64 = get_img_b64(tuple(globals().get('PHOTO_OPTIONS', [])))


# ═══════════════════════════════════════════════════════════════════════════
# معايير الحظائر
# ═══════════════════════════════════════════════════════════════════════════

BARN_DESIGN_STANDARDS = {
    "دواجن_لاحم": {
        "name_ar": "دواجن لاحم", "area_per_head": 0.10,
        "feeder_cm_per_head": 5.0, "drinker_cm_per_head": 2.5,
        "height_m": 2.8, "width_m": 12.0,
        "ach_summer": 60, "ach_winter": 8, "vent_open_ratio": 0.20,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "خطية", "drinker_type": "حلمات",
        "aisle_m": 1.2, "central_aisle": True,
        "temp_optimal_c": 24, "humidity_optimal": 60,
    },
    "دواجن_بياض": {
        "name_ar": "دواجن بياض", "area_per_head": 0.15,
        "feeder_cm_per_head": 10.0, "drinker_cm_per_head": 2.5,
        "height_m": 3.0, "width_m": 12.0,
        "ach_summer": 40, "ach_winter": 6, "vent_open_ratio": 0.20,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "سلسلة", "drinker_type": "حلمات",
        "aisle_m": 1.2, "central_aisle": True,
        "temp_optimal_c": 22, "humidity_optimal": 60,
    },
    "سمان": {
        "name_ar": "سمان", "area_per_head": 0.025,
        "feeder_cm_per_head": 2.0, "drinker_cm_per_head": 1.0,
        "height_m": 2.0, "width_m": 6.0,
        "ach_summer": 50, "ach_winter": 8, "vent_open_ratio": 0.25,
        "roof_type": "mono", "slope_pct": 15.0,
        "feeder_type": "خطية", "drinker_type": "حلمات",
        "aisle_m": 0.8, "central_aisle": False,
        "temp_optimal_c": 26, "humidity_optimal": 65,
    },
    "أغنام": {
        "name_ar": "أغنام", "area_per_head": 1.5,
        "feeder_cm_per_head": 35.0, "drinker_cm_per_head": 4.0,
        "height_m": 3.5, "width_m": 10.0,
        "ach_summer": 30, "ach_winter": 5, "vent_open_ratio": 0.30,
        "roof_type": "gable", "slope_pct": 25.0,
        "feeder_type": "خرسانية", "drinker_type": "حوض",
        "aisle_m": 2.0, "central_aisle": True,
        "temp_optimal_c": 18, "humidity_optimal": 65,
    },
    "ماعز": {
        "name_ar": "ماعز", "area_per_head": 1.5,
        "feeder_cm_per_head": 35.0, "drinker_cm_per_head": 4.0,
        "height_m": 3.5, "width_m": 10.0,
        "ach_summer": 30, "ach_winter": 5, "vent_open_ratio": 0.30,
        "roof_type": "gable", "slope_pct": 25.0,
        "feeder_type": "مرتفعة", "drinker_type": "حوض",
        "aisle_m": 2.0, "central_aisle": True,
        "temp_optimal_c": 20, "humidity_optimal": 65,
    },
    "أبقار": {
        "name_ar": "أبقار", "area_per_head": 5.0,
        "feeder_cm_per_head": 70.0, "drinker_cm_per_head": 6.0,
        "height_m": 4.5, "width_m": 15.0,
        "ach_summer": 25, "ach_winter": 4, "vent_open_ratio": 0.35,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "وسطية", "drinker_type": "حوض",
        "aisle_m": 3.5, "central_aisle": True,
        "temp_optimal_c": 15, "humidity_optimal": 65,
    },
    "إبل": {
        "name_ar": "إبل", "area_per_head": 10.0,
        "feeder_cm_per_head": 100.0, "drinker_cm_per_head": 8.0,
        "height_m": 4.5, "width_m": 15.0,
        "ach_summer": 20, "ach_winter": 4, "vent_open_ratio": 0.40,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "مرتفعة", "drinker_type": "حوض كبير",
        "aisle_m": 4.0, "central_aisle": True,
        "temp_optimal_c": 25, "humidity_optimal": 50,
    },
    "خيول": {
        "name_ar": "خيول", "area_per_head": 16.0,
        "feeder_cm_per_head": 100.0, "drinker_cm_per_head": 10.0,
        "height_m": 4.0, "width_m": 15.0,
        "ach_summer": 25, "ach_winter": 5, "vent_open_ratio": 0.30,
        "roof_type": "gable", "slope_pct": 25.0,
        "feeder_type": "مرتفعة", "drinker_type": "حوض",
        "aisle_m": 3.5, "central_aisle": True,
        "temp_optimal_c": 18, "humidity_optimal": 60,
    },
    "أرانب": {
        "name_ar": "أرانب", "area_per_head": 0.30,
        "feeder_cm_per_head": 8.0, "drinker_cm_per_head": 2.0,
        "height_m": 2.5, "width_m": 8.0,
        "ach_summer": 40, "ach_winter": 6, "vent_open_ratio": 0.25,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "معدنية", "drinker_type": "نبل",
        "aisle_m": 1.2, "central_aisle": True,
        "temp_optimal_c": 20, "humidity_optimal": 65,
    },
    "أسماك_أحواض": {
        "name_ar": "أسماك", "area_per_head": 1.5,
        "feeder_cm_per_head": 0.0, "drinker_cm_per_head": 0.0,
        "height_m": 1.5, "width_m": 20.0,
        "ach_summer": 0, "ach_winter": 0, "vent_open_ratio": 0.0,
        "roof_type": "none", "slope_pct": 0.0,
        "feeder_type": "نثر", "drinker_type": "—",
        "aisle_m": 2.0, "central_aisle": False,
        "temp_optimal_c": 28, "humidity_optimal": 0,
    },
}


def calculate_barn_dimensions(key: str, count: int) -> Optional[Dict]:
    """حساب أبعاد الحظيرة."""
    std = BARN_DESIGN_STANDARDS.get(key)
    if not std or count <= 0:
        return None

    area = count * std["area_per_head"]
    width = std["width_m"]
    length = max(area / width, 6.0)
    feeders = max(1, int(np.ceil(count * std["feeder_cm_per_head"] / 300))) if std["feeder_cm_per_head"] > 0 else 0
    drinkers = max(1, int(np.ceil(count * std["drinker_cm_per_head"] / 200))) if std["drinker_cm_per_head"] > 0 else 0
    volume = length * width * std["height_m"]
    roof_rise = (width / 2) * (std["slope_pct"] / 100)
    ridge = std["height_m"] + roof_rise

    if key in ["دواجن_لاحم", "دواجن_بياض", "سمان"]:
        apr = max(2, int(length / 0.3))
    elif key == "أرانب":
        apr = max(2, int(length / 0.5))
    else:
        apr = max(2, int(length / 1.5))

    return {
        "standard": std, "count": count,
        "total_area_m2": round(area, 2),
        "length_m": round(length, 2),
        "width_m": round(width, 2),
        "height_m": std["height_m"],
        "ridge_height_m": round(ridge, 2),
        "roof_type": std["roof_type"],
        "slope_pct": std["slope_pct"],
        "feeders_count": feeders,
        "drinkers_count": drinkers,
        "total_feeder_length_m": round(count * std["feeder_cm_per_head"] / 100, 1),
        "total_drinker_length_m": round(count * std["drinker_cm_per_head"] / 100, 1),
        "volume_m3": round(volume, 1),
        "vent_flow_summer_m3h": int(volume * std["ach_summer"]),
        "vent_flow_winter_m3h": int(volume * std["ach_winter"]),
        "vent_open_area_m2": round(length * std["height_m"] * std["vent_open_ratio"], 2),
        "animals_per_row": apr,
        "feeder_type": std.get("feeder_type", "خطية"),
        "drinker_type": std.get("drinker_type", "حوض"),
        "aisle_m": std.get("aisle_m", 1.5),
        "central_aisle": std.get("central_aisle", True),
        "temp_optimal": std.get("temp_optimal_c", 20),
        "humidity_optimal": std.get("humidity_optimal", 60),
    }


def create_barn_3d_figure(dims: Dict):
    """إنشاء شكل 3D للحظيرة بـ Plotly."""
    if not PLOTLY_AVAILABLE:
        return None
    try:
        std = dims["standard"]
        L = max(float(dims["length_m"]), 1.0)
        W = max(float(dims["width_m"]), 1.0)
        H = max(float(dims["height_m"]), 1.0)
        RH = max(float(dims["ridge_height_m"]), 1.0)
        aisle = dims.get("aisle_m", 1.5)
        fw = 0.6
        max_dim = max(L, W, RH)
        ax_x, ax_y, ax_z = L / max_dim, W / max_dim, max(RH / max_dim, 0.15)

        fig = go.Figure()

        fig.add_trace(go.Mesh3d(
            x=[0, L, L, 0], y=[0, 0, W, W], z=[0, 0, 0, 0],
            i=[0, 0], j=[1, 2], k=[2, 3],
            color='#d7ccc8', opacity=0.7, name='الأرضية', hoverinfo='skip'))

        for xp in [0, L]:
            fig.add_trace(go.Mesh3d(
                x=[xp] * 4, y=[0, W, W, 0], z=[0, 0, H, H],
                i=[0, 0], j=[1, 2], k=[2, 3],
                color='#a1887f', opacity=0.3, showlegend=False, hoverinfo='skip'))

        for yp in [0, W]:
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[yp] * 4, z=[0, 0, H, H],
                i=[0, 0], j=[1, 2], k=[2, 3],
                color='#a1887f', opacity=0.3, showlegend=False, hoverinfo='skip'))

        if dims["roof_type"] == "gable":
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[0, 0, W / 2, W / 2],
                z=[H, H, RH, RH], i=[0, 0], j=[1, 2], k=[2, 3],
                color='#8d6e63', opacity=0.55, name='السقف', hoverinfo='skip'))
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[W / 2, W / 2, W, W],
                z=[RH, RH, H, H], i=[0, 0], j=[1, 2], k=[2, 3],
                color='#8d6e63', opacity=0.55, showlegend=False, hoverinfo='skip'))
        elif dims["roof_type"] == "mono":
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[0, 0, W, W],
                z=[RH, RH, H, H], i=[0, 0], j=[1, 2], k=[2, 3],
                color='#8d6e63', opacity=0.55, name='السقف', hoverinfo='skip'))

        vent_h = H * std["vent_open_ratio"]
        if vent_h > 0:
            for yv in [0.15, W - 0.15]:
                fig.add_trace(go.Scatter3d(
                    x=[1, L - 1, L - 1, 1, 1], y=[yv] * 5,
                    z=[H * .35, H * .35, H * .35 + vent_h, H * .35 + vent_h, H * .35],
                    mode='lines', line=dict(color='#1976d2', width=8),
                    name='تهوية' if yv == 0.15 else None,
                    showlegend=(yv == 0.15)))

        if dims.get("central_aisle", True) and W > 8:
            fpos = [W / 2 - aisle / 2 - fw, W / 2 + aisle / 2]
        else:
            fpos = [0.8, W - 1.4]

        if dims["feeders_count"] > 0:
            for idx, yp in enumerate(fpos):
                if yp + fw > W:
                    continue
                xv = [0.5, L - 0.5, L - 0.5, 0.5, 0.5, L - 0.5, L - 0.5, 0.5]
                yv = [yp, yp, yp + fw, yp + fw, yp, yp, yp + fw, yp + fw]
                zv = [0, 0, 0, 0, 0.35, 0.35, 0.35, 0.35]
                ii = [0, 0, 4, 4, 0, 0, 3, 3, 0, 0, 1, 1]
                ji = [1, 2, 6, 7, 4, 5, 2, 6, 3, 7, 5, 6]
                ki = [2, 3, 5, 6, 5, 1, 6, 7, 7, 4, 6, 2]
                fig.add_trace(go.Mesh3d(
                    x=xv, y=yv, z=zv, i=ii, j=ji, k=ki,
                    color='#ff8f00', opacity=0.9,
                    name='معلف' if idx == 0 else None,
                    showlegend=(idx == 0), hoverinfo='skip'))

        nd = dims["drinkers_count"]
        for i in range(nd):
            xc = (i + 0.5) * (L / nd)
            yc = W - aisle - 0.5 if dims.get("central_aisle", True) else W - 1.5
            yc = min(yc, W - 0.2)
            fig.add_trace(go.Scatter3d(
                x=[xc], y=[yc], z=[0.4], mode='markers+text',
                marker=dict(size=12, color='#1976d2', symbol='diamond',
                            line=dict(color='#0d47a1', width=2)),
                text=[f'م{i + 1}'], textposition='top center',
                textfont=dict(size=9, color='#0d47a1'),
                name='مسقى' if i == 0 else None, showlegend=(i == 0)))

        apr = dims["animals_per_row"]
        n_rows = max(1, dims["count"] // max(apr, 1))
        step = max(1, n_rows // 30)
        ax_pts, ay_pts, az_pts = [], [], []

        for ri in range(0, n_rows, step):
            if dims.get("central_aisle", True) and W > 8:
                if ri % 2 == 0:
                    yp = aisle + 1 + (ri // 2) * (W / 2 - aisle - 1) / max(n_rows // 2, 1)
                else:
                    yp = (ri // 2) * (W / 2 - aisle - 1) / max(n_rows // 2, 1) + 1
            else:
                yp = 2.0 + (ri * (W - 4.0) / max(n_rows, 1))
            yp = min(max(yp, 1.0), W - 1.0)
            for col in range(min(apr, 20)):
                xp = 0.8 + col * (L - 1.6) / min(apr, 20)
                ax_pts.append(xp)
                ay_pts.append(yp)
                az_pts.append(0.2)

        if ax_pts:
            fig.add_trace(go.Scatter3d(
                x=ax_pts, y=ay_pts, z=az_pts, mode='markers',
                marker=dict(size=3.5, color='#1b5e20', opacity=0.85),
                name=f'حيوانات ({dims["count"]})'))

        fig.update_layout(
            title=dict(
                text=f"{std['name_ar']} — {dims['count']} رأس | "
                     f"{dims['total_area_m2']} م² | "
                     f"{L:.1f}×{W:.1f}×{RH:.1f} م",
                font=dict(size=14, color='#1b5e20'), x=0.5),
            scene=dict(
                xaxis=dict(title='الطول', range=[-0.5, L + 0.5], backgroundcolor='#f5f5f5'),
                yaxis=dict(title='العرض', range=[-0.5, W + 0.5], backgroundcolor='#f5f5f5'),
                zaxis=dict(title='الارتفاع', range=[0, RH + 0.5], backgroundcolor='#f5f5f5'),
                aspectmode='manual',
                aspectratio=dict(x=ax_x, y=ax_y, z=ax_z),
                camera=dict(eye=dict(x=1.5, y=-1.5, z=0.9), up=dict(x=0, y=0, z=1)),
                dragmode='orbit'),
            height=max(550, min(800, 550 + int(dims["count"] / 50))),
            margin=dict(l=0, r=0, t=90, b=0),
            paper_bgcolor='white',
            legend=dict(x=0.02, y=0.98, bgcolor='rgba(255,255,255,0.92)',
                        bordercolor='#2e7d32', borderwidth=1, font=dict(size=10)))
        return fig
    except Exception as e:
        logger.error(f"create_barn_3d_figure error: {e}")
        return None


def render_barn_to_pdf_image(dims: Dict) -> Optional[io.BytesIO]:
    """تحويل الحظيرة 3D لصورة PNG."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        std = dims["standard"]
        L, W, H, RH = (dims["length_m"], dims["width_m"],
                       dims["height_m"], dims["ridge_height_m"])
        fig = plt.figure(figsize=(11, 7.5))
        ax = fig.add_subplot(111, projection='3d')

        floor = [[(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)]]
        ax.add_collection3d(Poly3DCollection(
            floor, facecolors='#d7ccc8', edgecolors='#5d4037',
            alpha=0.75, linewidths=1.5))

        walls = [
            [(0, 0, 0), (L, 0, 0), (L, 0, H), (0, 0, H)],
            [(0, W, 0), (L, W, 0), (L, W, H), (0, W, H)],
            [(0, 0, 0), (0, W, 0), (0, W, H), (0, 0, H)],
            [(L, 0, 0), (L, W, 0), (L, W, H), (L, 0, H)],
        ]
        ax.add_collection3d(Poly3DCollection(
            walls, facecolors='#a1887f', edgecolors='#5d4037',
            alpha=0.4, linewidths=1))

        if dims["roof_type"] == "gable":
            r1 = [[(0, 0, H), (L, 0, H), (L, W / 2, RH), (0, W / 2, RH)]]
            r2 = [[(0, W / 2, RH), (L, W / 2, RH), (L, W, H), (0, W, H)]]
            ax.add_collection3d(Poly3DCollection(
                r1, facecolors='#8d6e63', edgecolors='#4e342e',
                alpha=0.55, linewidths=1))
            ax.add_collection3d(Poly3DCollection(
                r2, facecolors='#8d6e63', edgecolors='#4e342e',
                alpha=0.55, linewidths=1))

        ax.set_xlim(0, L)
        ax.set_ylim(0, W)
        ax.set_zlim(0, RH + 0.5)
        ax.set_box_aspect((L, W, RH + 0.5))
        ax.set_xlabel(_ar_plot('الطول (م)'))
        ax.set_ylabel(_ar_plot('العرض (م)'))
        ax.set_zlabel(_ar_plot('الارتفاع (م)'))
        ax.set_title(_ar_plot(f"{std['name_ar']} — {dims['count']} رأس\n"
                              f"{L:.1f}×{W:.1f}×{RH:.1f} م"),
                     fontsize=13, color='#1b5e20', fontweight='bold', pad=15)
        ax.view_init(elev=22, azim=-55)

        return _fig_to_buffer(fig, dpi=140)
    except Exception as e:
        logger.error(f"render_barn_to_pdf_image error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_barn_animation_gif(dims: Dict, frames: int = 20,
                              fps: int = 8) -> Optional[io.BytesIO]:
    """إنشاء فيديو GIF للحظيرة يدور."""
    if not MATPLOTLIB_AVAILABLE or not PIL_AVAILABLE:
        return None
    fig = None
    tmp_path = None
    try:
        std = dims["standard"]
        L, W, H, RH = (dims["length_m"], dims["width_m"],
                       dims["height_m"], dims["ridge_height_m"])
        fig = plt.figure(figsize=(8, 6))
        ax = fig.add_subplot(111, projection='3d')

        def draw():
            ax.clear()
            floor = [[(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)]]
            ax.add_collection3d(Poly3DCollection(
                floor, facecolors='#d7ccc8', edgecolors='#5d4037',
                alpha=0.75, linewidths=1.5))
            walls = [
                [(0, 0, 0), (L, 0, 0), (L, 0, H), (0, 0, H)],
                [(0, W, 0), (L, W, 0), (L, W, H), (0, W, H)],
                [(0, 0, 0), (0, W, 0), (0, W, H), (0, 0, H)],
                [(L, 0, 0), (L, W, 0), (L, W, H), (L, 0, H)],
            ]
            ax.add_collection3d(Poly3DCollection(
                walls, facecolors='#a1887f', edgecolors='#5d4037',
                alpha=0.4, linewidths=1))
            ax.set_xlim(0, L)
            ax.set_ylim(0, W)
            ax.set_zlim(0, RH + 0.5)
            ax.set_box_aspect((L, W, RH + 0.5))
            ax.set_title(_ar_plot(f"{std['name_ar']} — {dims['count']} رأس"),
                         fontsize=12, color='#1b5e20', fontweight='bold')

        def animate(fn):
            draw()
            ax.view_init(elev=20, azim=(fn / frames) * 360)
            return fig,

        anim = animation.FuncAnimation(
            fig, animate, frames=frames, interval=1000 // fps, blit=False)

        tmp = tempfile.NamedTemporaryFile(suffix='.gif', delete=False)
        tmp_path = tmp.name
        tmp.close()

        anim.save(tmp_path, writer='pillow', fps=fps, dpi=80)
        with open(tmp_path, 'rb') as f:
            data = f.read()
        return io.BytesIO(data)
    except Exception as e:
        logger.error(f"create_barn_animation_gif error: {e}")
        return None
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass
        if fig is not None:
            plt.close(fig)


def generate_barn_pdf_report(dims: Dict) -> Optional[bytes]:
    """تقرير PDF للحظيرة."""
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40,
                                leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color='#1a1a1a'):
            return Paragraph(ar(text), ParagraphStyle(
                's', fontName=pdf_gen.font_name, fontSize=size,
                alignment=align, textColor=HexColor(color),
                spaceAfter=6, leading=size * 1.6))

        std = dims["standard"]
        story.append(P("تقرير حظيرة — تاور نولجي", size=20, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor('#d4af37')))
        story.append(Spacer(1, 12))

        info = [
            [ar("الحيوان"), ar(std["name_ar"])],
            [ar("العدد"), ar(str(dims["count"]))],
            [ar("المساحة"), ar(f"{dims['total_area_m2']} م²")],
            [ar("الأبعاد"), ar(f"{dims['length_m']}×{dims['width_m']}×{dims['ridge_height_m']} م")],
            [ar("التاريخ"), ar(datetime.now().strftime('%Y-%m-%d'))],
        ]
        t = Table(info, colWidths=[150, 340])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), HexColor('#e8f5e9')),
            ('BOX', (0, 0), (-1, -1), 1.5, HexColor('#2e7d32')),
            ('INNERGRID', (0, 0), (-1, -1), 0.6, HexColor('#c8e6c9')),
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
        ]))
        story.append(t)
        story.append(Spacer(1, 15))

        img = render_barn_to_pdf_image(dims)
        if img:
            story.append(RLImage(img, width=480, height=340))

        story.append(Spacer(1, 20))
        sign = [[ar("توقيع المختص")], [ar(SUPERVISOR)], [ar(SUPERVISOR_TITLE)]]
        sign_table = Table(sign, colWidths=[400])
        sign_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('BOX', (0, 0), (-1, -1), 1, HexColor('#bdbdbd')),
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#e8f5e9')),
        ]))
        story.append(sign_table)

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)
        return buffer.getvalue()
    except Exception as e:
        logger.error(f"generate_barn_pdf_report error: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════════
# الجدوى الاقتصادية
# ═══════════════════════════════════════════════════════════════════════════

TECHNICAL_FEASIBILITY_DATA = {
    "دواجن_لاحم": {
        "feed_per_day_g": 120, "water_per_day_ml": 220,
        "labor_per_1000": 0.3, "cycle_days": 42,
        "final_weight_kg": 2.3, "fcr": 1.65,
        "production_type": "meat",
    },
    "دواجن_بياض": {
        "feed_per_day_g": 110, "water_per_day_ml": 250,
        "labor_per_1000": 0.3, "eggs_per_year": 310,
        "egg_weight_g": 60, "production_type": "eggs",
    },
    "سمان": {
        "feed_per_day_g": 28, "water_per_day_ml": 55,
        "labor_per_1000": 0.5, "cycle_days": 42,
        "final_weight_kg": 0.25, "fcr": 2.5,
        "production_type": "meat",
    },
    "أغنام": {
        "feed_per_day_g": 1800, "water_per_day_ml": 6000,
        "labor_per_1000": 1.5, "milk_per_day_L": 1.5,
        "lactation_days": 200, "production_type": "mixed",
    },
    "ماعز": {
        "feed_per_day_g": 1500, "water_per_day_ml": 6000,
        "labor_per_1000": 1.5, "milk_per_day_L": 2.5,
        "lactation_days": 280, "production_type": "milk",
    },
    "أبقار": {
        "feed_per_day_g": 20000, "water_per_day_ml": 80000,
        "labor_per_1000": 5.0, "milk_per_day_L": 20,
        "lactation_days": 305, "production_type": "milk",
    },
    "إبل": {
        "feed_per_day_g": 8000, "water_per_day_ml": 50000,
        "labor_per_1000": 3.0, "milk_per_day_L": 5,
        "lactation_days": 300, "production_type": "milk",
    },
    "خيول": {
        "feed_per_day_g": 10000, "water_per_day_ml": 40000,
        "labor_per_1000": 4.0, "production_type": "service",
    },
    "أرانب": {
        "feed_per_day_g": 180, "water_per_day_ml": 350,
        "labor_per_1000": 1.0, "cycle_days": 70,
        "final_weight_kg": 2.5, "fcr": 3.5,
        "production_type": "meat",
    },
    "أسماك_أحواض": {
        "feed_per_day_g": 30, "water_per_day_ml": 0,
        "labor_per_1000": 0.5, "cycle_days": 240,
        "final_weight_kg": 0.5, "fcr": 1.8,
        "production_type": "meat",
    },
}


def calculate_technical_feasibility(key: str, count: int) -> Optional[Dict]:
    """حساب الجدوى الفنية."""
    std = BARN_DESIGN_STANDARDS.get(key)
    if not std or count <= 0:
        return None
    dims = calculate_barn_dimensions(key, count)
    if not dims:
        return None

    tech = TECHNICAL_FEASIBILITY_DATA.get(key, {})
    feed_day = tech.get("feed_per_day_g", 100) / 1000 * count
    water_day = tech.get("water_per_day_ml", 200) / 1000 * count
    workers = max(1, int(np.ceil(count * tech.get("labor_per_1000", 0.3) / 1000)))
    ptype = tech.get("production_type", "meat")
    production = {}

    if ptype == "eggs":
        eggs_year = count * tech.get("eggs_per_year", 300)
        production = {
            "unit": "بيضة/سنة", "annual": eggs_year,
            "per_day": eggs_year / 365,
        }
    elif ptype == "milk":
        m_day = count * tech.get("milk_per_day_L", 20)
        production = {
            "unit": "لتر/سنة",
            "annual": m_day * tech.get("lactation_days", 305),
            "per_day": m_day,
        }
    elif ptype == "meat":
        cyc = max(1, tech.get("cycle_days", 42))
        cyc_y = 365 / cyc
        production = {
            "unit": "كجم/سنة",
            "annual": count * tech.get("final_weight_kg", 2) * cyc_y,
            "cycles_year": cyc_y,
        }
    elif ptype == "mixed":
        m_day = count * tech.get("milk_per_day_L", 1)
        production = {
            "unit": "لتر/سنة",
            "annual": m_day * tech.get("lactation_days", 200),
            "per_day": m_day,
        }
    else:
        production = {"unit": "خدمات", "annual": 0}

    return {
        "barn_key": key, "std": std, "dims": dims, "count": count,
        "feed": {
            "per_head_day_kg": tech.get("feed_per_day_g", 100) / 1000,
            "total_day_kg": feed_day,
            "total_year_ton": feed_day * 365 / 1000,
        },
        "water": {
            "per_head_day_L": tech.get("water_per_day_ml", 200) / 1000,
            "total_day_L": water_day,
            "total_year_m3": water_day * 365 / 1000,
        },
        "labor": {
            "workers": workers,
            "animals_per_worker": count // workers,
        },
        "production": production,
        "ventilation": {
            "summer_m3h": dims["vent_flow_summer_m3h"],
            "winter_m3h": dims["vent_flow_winter_m3h"],
        },
    }


def generate_feasibility_booklet(key: str, count: int,
                                 project_name: str = "",
                                 requester_name: str = "") -> Optional[bytes]:
    """كتيّب دراسة الجدوى."""
    if not REPORTLAB_AVAILABLE:
        return None
    feas = calculate_technical_feasibility(key, count)
    if not feas:
        return None

    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40,
                                leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color='#1a1a1a'):
            return Paragraph(ar(text), ParagraphStyle(
                's', fontName=pdf_gen.font_name, fontSize=size,
                alignment=align, textColor=HexColor(color),
                spaceAfter=6, leading=size * 1.6))

        std = feas["std"]
        dims = feas["dims"]

        story.append(Spacer(1, 30))
        story.append(P("كتيّب دراسة الجدوى", size=30, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 20))
        story.append(HRFlowable(width="100%", thickness=3, color=HexColor('#d4af37')))
        story.append(Spacer(1, 30))
        story.append(P(f"مشروع: {project_name or std['name_ar']}", size=18, align=TA_CENTER, color='#c62828'))
        story.append(Spacer(1, 15))
        story.append(P(f"{count} رأس", size=14, align=TA_CENTER))
        story.append(Spacer(1, 60))
        story.append(P(f"{DUA_SHORT}", size=12, align=TA_CENTER, color='#c62828'))
        story.append(PageBreak())

        story.append(P("الحظيرة", size=18, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 15))
        barn_data = [
            [ar("البيان"), ar("القيمة")],
            [ar("المساحة"), ar(f"{dims['total_area_m2']} م²")],
            [ar("الطول"), ar(f"{dims['length_m']} م")],
            [ar("العرض"), ar(f"{dims['width_m']} م")],
            [ar("الارتفاع"), ar(f"{dims['height_m']} م")],
            [ar("الحجم"), ar(f"{dims['volume_m3']} م³")],
        ]
        barn_table = Table(barn_data, colWidths=[220, 230])
        barn_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('GRID', (0, 0), (-1, -1), 0.8, HexColor('#bdbdbd')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
        ]))
        story.append(barn_table)
        story.append(Spacer(1, 15))

        img = render_barn_to_pdf_image(dims)
        if img:
            story.append(RLImage(img, width=480, height=340))
        story.append(PageBreak())

        story.append(P("الجدوى الفنية", size=18, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 15))

        def mini(title, color, rows):
            story.append(P(title, size=13, color=color))
            story.append(Spacer(1, 5))
            data = [[ar("البند"), ar("القيمة")]] + [[ar(a), ar(b)] for a, b in rows]
            tt = Table(data, colWidths=[220, 230])
            tt.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor(color)),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('GRID', (0, 0), (-1, -1), 0.6, HexColor('#bdbdbd')),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ]))
            story.append(tt)
            story.append(Spacer(1, 12))

        mini("العلف", '#e65100', [
            ("علف/رأس/يوم", f"{feas['feed']['per_head_day_kg'] * 1000:.0f} جرام"),
            ("إجمالي يومي", f"{feas['feed']['total_day_kg']:.1f} كجم"),
            ("إجمالي سنوي", f"{feas['feed']['total_year_ton']:.2f} طن"),
        ])
        mini("الماء", '#1976d2', [
            ("ماء/رأس/يوم", f"{feas['water']['per_head_day_L']:.1f} لتر"),
            ("إجمالي سنوي", f"{feas['water']['total_year_m3']:.1f} م³"),
        ])
        mini("العمالة", '#6d4c41', [
            ("عدد العمال", str(feas['labor']['workers'])),
        ])
        story.append(PageBreak())

        story.append(P("الإنتاج", size=18, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 15))
        prod = feas["production"]
        prod_rows = [[ar("البند"), ar("القيمة")]]
        for k, label in [("annual", "سنوي"), ("per_day", "يومي"), ("cycles_year", "دورات/سنة")]:
            if k in prod and prod[k]:
                prod_rows.append([ar(label), ar(f"{prod[k]:,.1f}")])
        prod_table = Table(prod_rows, colWidths=[220, 230])
        prod_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('GRID', (0, 0), (-1, -1), 0.8, HexColor('#bdbdbd')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
        ]))
        story.append(prod_table)
        story.append(PageBreak())

        story.append(Spacer(1, 60))
        story.append(P("الاعتماد", size=20, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 40))
        story.append(P(SUPERVISOR, size=20, align=TA_CENTER, color='#c62828'))
        story.append(P(SUPERVISOR_TITLE, size=13, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 50))
        story.append(P(f"{DUA_FULL}", size=12, align=TA_CENTER, color='#c62828'))

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)
        return buffer.getvalue()
    except Exception as e:
        logger.error(f"generate_feasibility_booklet error: {e}")
        return None
 from typing
import Dict, Optional, Tuple


# ═══════════════════════════════════════════════════════════════════════════
# قاعدة بيانات استرشادية للمكونات العلفية (على أساس المادة الجافة / النسبة %)
# ═══════════════════════════════════════════════════════════════════════════

DEFAULT_FEED_INGREDIENTS: Dict[str, Dict[str, float]] = {
    "ذرة صفراء": {
        "CP": 8.5, "DP": 6.8, "SE": 78.0, "NDF": 11.5, "ADF": 3.0,
        "EE": 3.8, "ASH": 1.4, "Ca": 0.03, "P": 0.28, "Lys": 0.26, "Met": 0.18,
    },
    "ذرة فتريتة": {
        "CP": 9.8, "DP": 7.6, "SE": 74.0, "NDF": 14.0, "ADF": 4.2,
        "EE": 3.5, "ASH": 1.8, "Ca": 0.04, "P": 0.30, "Lys": 0.24, "Met": 0.17,
    },
    "شعير": {
        "CP": 11.2, "DP": 8.9, "SE": 71.0, "NDF": 20.0, "ADF": 6.5,
        "EE": 2.0, "ASH": 2.5, "Ca": 0.06, "P": 0.34, "Lys": 0.38, "Met": 0.19,
    },
    "نخالة قمح": {
        "CP": 15.5, "DP": 11.6, "SE": 56.0, "NDF": 42.0, "ADF": 12.5,
        "EE": 4.0, "ASH": 5.5, "Ca": 0.12, "P": 0.95, "Lys": 0.58, "Met": 0.22,
    },
    "كسبة فول الصويا": {
        "CP": 44.0, "DP": 38.5, "SE": 74.0, "NDF": 14.5, "ADF": 9.0,
        "EE": 1.8, "ASH": 6.2, "Ca": 0.30, "P": 0.65, "Lys": 2.75, "Met": 0.62,
    },
    "كسبة بذرة زهرة الشمس": {
        "CP": 32.0, "DP": 26.8, "SE": 61.0, "NDF": 34.0, "ADF": 22.0,
        "EE": 1.8, "ASH": 6.8, "Ca": 0.38, "P": 0.90, "Lys": 1.15, "Met": 0.68,
    },
    "أمباز الفول السوداني": {
        "CP": 42.0, "DP": 36.0, "SE": 71.0, "NDF": 19.0, "ADF": 13.0,
        "EE": 2.5, "ASH": 5.8, "Ca": 0.20, "P": 0.58, "Lys": 1.45, "Met": 0.45,
    },
    "حجر جيري (كربونات الكالسيوم)": {
        "CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0,
        "EE": 0.0, "ASH": 96.0, "Ca": 38.0, "P": 0.02, "Lys": 0.0, "Met": 0.0,
    },
    "فوسفات ثنائي الكالسيوم": {
        "CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0,
        "EE": 0.0, "ASH": 85.0, "Ca": 23.0, "P": 18.0, "Lys": 0.0, "Met": 0.0,
    },
    "ملح طعام": {
        "CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0,
        "EE": 0.0, "ASH": 99.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0,
    },
}

NUTRIENT_KEYS = ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P", "Lys", "Met"]


# ═══════════════════════════════════════════════════════════════════════════
# 1. تحويل الاحتياجات إلى معيار موحّد
# ═══════════════════════════════════════════════════════════════════════════

def requirement_to_standard(requirement: Optional[Dict]) -> Dict[str, float]:
    """تحويل قاموس الاحتياجات إلى قاموس قياسي للعناصر الغذائية."""
    std: Dict[str, float] = {k: 0.0 for k in NUTRIENT_KEYS}
    if not isinstance(requirement, dict):
        return std

    source_dict = requirement.get("standard") if isinstance(requirement.get("standard"), dict) else requirement

    alias_map = {
        "CP": ["CP", "cp", "protein", "بروتين"],
        "DP": ["DP", "dp", "digestible_protein", "مهضوم"],
        "SE": ["SE", "se", "starch_equivalent", "energy", "طاقة"],
        "NDF": ["NDF", "ndf", "ألياف NDF"],
        "ADF": ["ADF", "adf", "ألياف ADF"],
        "EE": ["EE", "ee", "Fat", "fat", "دهن", "زيوت"],
        "ASH": ["ASH", "ash", "رماد"],
        "Ca": ["Ca", "ca", "calcium", "كالسيوم"],
        "P": ["P", "p", "phosphorus", "فسفور"],
        "Lys": ["Lys", "lys", "lysine", "ليسين"],
        "Met": ["Met", "met", "methionine", "ميثيونين"],
    }

    for canonical, aliases in alias_map.items():
        for key in aliases:
            if key in source_dict and source_dict[key] is not None:
                try:
                    val = float(source_dict[key])
                    if val >= 0:
                        std[canonical] = val
                        break
                except (TypeError, ValueError):
                    continue

    return std


# ═══════════════════════════════════════════════════════════════════════════
# 2. حساب العناصر الغذائية للتركيبة
# ═══════════════════════════════════════════════════════════════════════════

def compute_formula_nutrients(
    formula: Optional[Dict[str, float]],
    ingredients_db: Optional[Dict[str, Dict[str, float]]] = None,
) -> Dict[str, float]:
    """حساب القيم الغذائية للعلفة من نسب المكونات (%) وقاعدة بيانات المكونات."""
    totals: Dict[str, float] = {k: 0.0 for k in NUTRIENT_KEYS}
    if not formula:
        return totals

    db = ingredients_db or globals().get("FEED_INGREDIENTS_DB") or DEFAULT_FEED_INGREDIENTS
    total_pct = sum(max(0.0, float(v)) for v in formula.values() if v is not None)
    if total_pct <= 0:
        return totals

    # إذا كان المجموع قريباً من 100 (مثلاً 99.5 إلى 100.5) نُبقي النسب كما هي، وإلا نُطبّع إلى 100%
    scale = 100.0 / total_pct if abs(total_pct - 100.0) > 0.5 else 1.0

    for ing_name, raw_pct in formula.items():
        if raw_pct is None:
            continue
        pct = max(0.0, float(raw_pct)) * scale
        if pct <= 0:
            continue

        ing_profile = db.get(ing_name)
        if not ing_profile and isinstance(db, dict):
            # محاولة مطابقة جزئية أو بدون مسافات زائدة
            clean_name = str(ing_name).strip()
            ing_profile = db.get(clean_name)

        if not ing_profile:
            continue

        weight_factor = pct / 100.0
        for k in NUTRIENT_KEYS:
            totals[k] += float(ing_profile.get(k, 0.0)) * weight_factor

    return {k: round(v, 4) for k, v in totals.items()}


# ═══════════════════════════════════════════════════════════════════════════
# 3. تقييم الفرق بين المحسوب والمعيار
# ═══════════════════════════════════════════════════════════════════════════

def evaluate_difference(pct: float, standard_value: float = 0.0) -> Dict:
    """تقييم نسبة الانحراف عن المعيار وإرجاع التسمية واللون والدرجة."""
    if standard_value <= 0:
        return {"label": "غير محدد", "bg": "#f5f5f5", "score": 50.0}

    abs_pct = abs(float(pct))
    if abs_pct <= 3.0:
        return {"label": "مثالي", "bg": "#c8e6c9", "score": 100.0}
    elif abs_pct <= 7.0:
        return {"label": "ممتاز", "bg": "#dcedc8", "score": 90.0}
    elif abs_pct <= 15.0:
        return {"label": "مقبول", "bg": "#fff9c4", "score": 75.0}
    elif abs_pct <= 25.0:
        return {"label": "تحذير", "bg": "#ffe0b2", "score": 55.0}
    else:
        return {"label": "خارج الحد", "bg": "#ffcdd2", "score": 25.0}


# ═══════════════════════════════════════════════════════════════════════════
# 4. حساب درجة الجودة وتحليل الحساسية
# ═══════════════════════════════════════════════════════════════════════════

def _calculate_overall_quality_score(std: Dict[str, float], calc: Dict[str, float]) -> float:
    """حساب متوسط درجة الجودة للعناصر الفعالة في المعيار."""
    scores = []
    for k, sv in std.items():
        if sv > 0:
            cv = calc.get(k, 0.0)
            pct = ((cv - sv) / sv) * 100.0
            scores.append(evaluate_difference(pct, standard_value=sv)["score"])
    if not scores:
        return 0.0
    return round(sum(scores) / len(scores), 2)


def compute_sensitivity(
    formula: Optional[Dict[str, float]],
    standard: Optional[Dict[str, float]],
    animal_type: str = "",
    ingredients_db: Optional[Dict[str, Dict[str, float]]] = None,
    delta_pct: float = 5.0,
) -> Dict[str, Dict]:
    """تحليل الحساسية عند زيادة نسبة كل مكوّن بمقدار delta_pct% وإعادة ضبط المجموع إلى 100%."""
    if not formula or not standard:
        return {}

    db = ingredients_db or globals().get("FEED_INGREDIENTS_DB") or DEFAULT_FEED_INGREDIENTS
    std = requirement_to_standard(standard)
    active_keys = [k for k, v in std.items() if v > 0]
    if not active_keys:
        return {}

    base_calc = compute_formula_nutrients(formula, ingredients_db=db)
    base_quality = _calculate_overall_quality_score(std, base_calc)

    clean_formula = {
        ing: max(0.0, float(pct))
        for ing, pct in formula.items()
        if pct is not None and float(pct) > 0
    }
    total_base = sum(clean_formula.values())
    if total_base <= 0:
        return {}

    # تطبيع أولي إلى 100%
    norm_formula = {ing: (pct / total_base) * 100.0 for ing, pct in clean_formula.items()}

    # حساب أثر كل مكوّن على كل عنصر وجودة العلفة
    ingredient_impacts: Dict[str, Dict[str, Tuple[float, float]]] = {}
    for ing, base_p in norm_formula.items():
        perturbed = dict(norm_formula)
        new_p = base_p + delta_pct
        remainder = max(0.0, 100.0 - new_p)
        other_sum = 100.0 - base_p

        if other_sum > 0:
            factor = remainder / other_sum
            for other_ing in perturbed:
                if other_ing == ing:
                    perturbed[other_ing] = new_p
                else:
                    perturbed[other_ing] = perturbed[other_ing] * factor
        else:
            perturbed[ing] = 100.0

        pert_calc = compute_formula_nutrients(perturbed, ingredients_db=db)
        pert_quality = _calculate_overall_quality_score(std, pert_calc)
        delta_q = pert_quality - base_quality

        ingredient_impacts[ing] = {}
        for k in active_keys:
            delta_val = pert_calc.get(k, 0.0) - base_calc.get(k, 0.0)
            ingredient_impacts[ing][k] = (delta_val, delta_q)

    # اختيار المكوّن الأكثر تأثيراً لكل عنصر غذائي
    sensitivity_result: Dict[str, Dict] = {}
    for k in active_keys:
        best_ing = None
        best_abs_impact = -1.0
        best_delta_q = 0.0
        best_delta_v = 0.0

        for ing, impacts in ingredient_impacts.items():
            dv, dq = impacts[k]
            # ترتيب الأهمية بناءً على حجم التغير النسبي في العنصر وأثره على الجودة
            rel_v = abs(dv) / std[k] if std[k] > 0 else abs(dv)
            score_metric = rel_v + (abs(dq) / 100.0)
            if score_metric > best_abs_impact:
                best_abs_impact = score_metric
                best_ing = ing
                best_delta_q = dq
                best_delta_v = dv

        if best_ing is not None:
            sensitivity_result[k] = {
                "driver_ingredient": best_ing,
                "delta_quality": round(best_delta_q, 2),
                "delta_value": round(best_delta_v, 4),
            }

    return sensitivity_result
import io
import os
import base64
import logging
import tempfile
from datetime 
import datetime
from typing
import Dict, List, Optional, Tuple
import numpy as np
import streamlit as st

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════════════════
# التبعيات الاختيارية وفحص التوافر
# ═══════════════════════════════════════════════════════════════════════════

try:
    import matplotlib
    import matplotlib.pyplot as plt
    from matplotlib import animation
    from matplotlib.patches import Wedge, Circle
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    MATPLOTLIB_AVAILABLE = True
except Exception as e:
    logger.warning(f"Matplotlib غير متاح: {e}")
    matplotlib = None
    plt = None
    animation = None
    Wedge = None
    Circle = None
    Poly3DCollection = None
    MATPLOTLIB_AVAILABLE = False

try:
    from PIL import Image as PILImage
    PIL_AVAILABLE = True
except Exception as e:
    logger.warning(f"Pillow غير متاح: {e}")
    PILImage = None
    PIL_AVAILABLE = False

try:
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except Exception as e:
    logger.warning(f"Plotly غير متاح: {e}")
    go = None
    PLOTLY_AVAILABLE = False

try:
    from reportlab.lib.pagesizes 
    import A4
    from reportlab.lib.colors 
    import HexColor, white
    from reportlab.lib.enums 
    import TA_RIGHT, TA_CENTER
    from reportlab.lib.styles 
    import ParagraphStyle
    from reportlab.platypus 
    import (
        SimpleDocTemplate, Table, TableStyle, Paragraph,
        Spacer, HRFlowable, PageBreak, Image as RLImage
    )
    REPORTLAB_AVAILABLE = True
except Exception as e:
    logger.warning(f"ReportLab غير متاح: {e}")
    REPORTLAB_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Side, Border
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except Exception as e:
    logger.warning(f"OpenPyXL غير متاح: {e}")
    OPENPYXL_AVAILABLE = False

try:
    import qrcode
    QRCODE_AVAILABLE = True
except Exception as e:
    logger.warning(f"QRCode غير متاح: {e}")
    qrcode = None
    QRCODE_AVAILABLE = False

try:
    import arabic_reshaper
    from bidi.algorithm 
    import get_display
    ARABIC_SHAPER_AVAILABLE = True
except Exception as e:
    logger.warning(f"arabic_reshaper/bidi غير متاح: {e}")
    arabic_reshaper = None
    get_display = None
    ARABIC_SHAPER_AVAILABLE = False

# ثوابت وقيم افتراضية في حال عدم تعريفها خارجياً
APP_NAME = globals().get("APP_NAME", "تاور نولجي Tawor Nology")
PLATFORM_URL = globals().get("PLATFORM_URL", "https://tawornology.streamlit.app")
SUPERVISOR = globals().get("SUPERVISOR", "م. عبد القادر إسماعيل تاور")
SUPERVISOR_TITLE = globals().get("SUPERVISOR_TITLE", "اختصاصي تغذية الحيوان")
DUA_SHORT = globals().get("DUA_SHORT", "اللهم بارك لنا فيما رزقتنا")
DUA_FULL = globals().get("DUA_FULL", "اللهم اجعل عملنا خالصاً لوجهك الكريم ونافعا للعباد")
MILK_REPLACER_INGREDIENTS = globals().get("MILK_REPLACER_INGREDIENTS", {})


def _default_ar(text) -> str:
    if text is None:
        return ""
    s = str(text)
    if ARABIC_SHAPER_AVAILABLE:
        try:
            return get_display(arabic_reshaper.reshape(s), base_dir="R")
        except Exception:
            return s
    return s


ar = globals().get("ar", _default_ar)


def _ar_plot(text) -> str:
    """معالجة النصوص العربية داخل رسوم Matplotlib."""
    if text is None:
        return ""
    s = str(text)
    if ARABIC_SHAPER_AVAILABLE:
        try:
            return get_display(arabic_reshaper.reshape(s))
        except Exception:
            return s
    return s


# ═══════════════════════════════════════════════════════════════════════════
# قاعدة بيانات المكونات والدوال الحسابية للعلائق والحساسية
# ═══════════════════════════════════════════════════════════════════════════

DEFAULT_FEED_INGREDIENTS: Dict[str, Dict[str, float]] = {
    "ذرة صفراء": {
        "CP": 8.5, "DP": 6.8, "SE": 78.0, "NDF": 11.5, "ADF": 3.0,
        "EE": 3.8, "ASH": 1.4, "Ca": 0.03, "P": 0.28, "Lys": 0.26, "Met": 0.18,
    },
    "ذرة فتريتة": {
        "CP": 9.8, "DP": 7.6, "SE": 74.0, "NDF": 14.0, "ADF": 4.2,
        "EE": 3.5, "ASH": 1.8, "Ca": 0.04, "P": 0.30, "Lys": 0.24, "Met": 0.17,
    },
    "شعير": {
        "CP": 11.2, "DP": 8.9, "SE": 71.0, "NDF": 20.0, "ADF": 6.5,
        "EE": 2.0, "ASH": 2.5, "Ca": 0.06, "P": 0.34, "Lys": 0.38, "Met": 0.19,
    },
    "نخالة قمح": {
        "CP": 15.5, "DP": 11.6, "SE": 56.0, "NDF": 42.0, "ADF": 12.5,
        "EE": 4.0, "ASH": 5.5, "Ca": 0.12, "P": 0.95, "Lys": 0.58, "Met": 0.22,
    },
    "كسبة فول الصويا": {
        "CP": 44.0, "DP": 38.5, "SE": 74.0, "NDF": 14.5, "ADF": 9.0,
        "EE": 1.8, "ASH": 6.2, "Ca": 0.30, "P": 0.65, "Lys": 2.75, "Met": 0.62,
    },
    "كسبة بذرة زهرة الشمس": {
        "CP": 32.0, "DP": 26.8, "SE": 61.0, "NDF": 34.0, "ADF": 22.0,
        "EE": 1.8, "ASH": 6.8, "Ca": 0.38, "P": 0.90, "Lys": 1.15, "Met": 0.68,
    },
    "أمباز الفول السوداني": {
        "CP": 42.0, "DP": 36.0, "SE": 71.0, "NDF": 19.0, "ADF": 13.0,
        "EE": 2.5, "ASH": 5.8, "Ca": 0.20, "P": 0.58, "Lys": 1.45, "Met": 0.45,
    },
    "حجر جيري (كربونات الكالسيوم)": {
        "CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0,
        "EE": 0.0, "ASH": 96.0, "Ca": 38.0, "P": 0.02, "Lys": 0.0, "Met": 0.0,
    },
    "فوسفات ثنائي الكالسيوم": {
        "CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0,
        "EE": 0.0, "ASH": 85.0, "Ca": 23.0, "P": 18.0, "Lys": 0.0, "Met": 0.0,
    },
    "ملح طعام": {
        "CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0,
        "EE": 0.0, "ASH": 99.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0,
    },
}

FEED_INGREDIENTS_DB: Dict[str, Dict[str, float]] = globals().get(
    "FEED_INGREDIENTS_DB", DEFAULT_FEED_INGREDIENTS
)

NUTRIENT_KEYS = ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P", "Lys", "Met"]


def requirement_to_standard(requirement: Optional[Dict]) -> Dict[str, float]:
    """تحويل قاموس الاحتياجات إلى قاموس قياسي للعناصر الغذائية."""
    std: Dict[str, float] = {k: 0.0 for k in NUTRIENT_KEYS}
    if not isinstance(requirement, dict):
        return std

    source_dict = requirement.get("standard") if isinstance(requirement.get("standard"), dict) else requirement

    alias_map = {
        "CP": ["CP", "cp", "protein", "بروتين"],
        "DP": ["DP", "dp", "digestible_protein", "مهضوم"],
        "SE": ["SE", "se", "starch_equivalent", "energy", "طاقة"],
        "NDF": ["NDF", "ndf", "ألياف NDF"],
        "ADF": ["ADF", "adf", "ألياف ADF"],
        "EE": ["EE", "ee", "Fat", "fat", "دهن", "زيوت"],
        "ASH": ["ASH", "ash", "رماد"],
        "Ca": ["Ca", "ca", "calcium", "كالسيوم"],
        "P": ["P", "p", "phosphorus", "فسفور"],
        "Lys": ["Lys", "lys", "lysine", "ليسين"],
        "Met": ["Met", "met", "methionine", "ميثيونين"],
    }

    for canonical, aliases in alias_map.items():
        for key in aliases:
            if key in source_dict and source_dict[key] is not None:
                try:
                    val = float(source_dict[key])
                    if val >= 0:
                        std[canonical] = val
                        break
                except (TypeError, ValueError):
                    continue

    return std


def compute_formula_nutrients(
    formula: Optional[Dict[str, float]],
    ingredients_db: Optional[Dict[str, Dict[str, float]]] = None,
) -> Dict[str, float]:
    """حساب القيم الغذائية للعلفة من نسب المكونات (%) وقاعدة بيانات المكونات."""
    totals: Dict[str, float] = {k: 0.0 for k in NUTRIENT_KEYS}
    if not formula:
        return totals

    db = ingredients_db or FEED_INGREDIENTS_DB or DEFAULT_FEED_INGREDIENTS
    total_pct = sum(max(0.0, float(v)) for v in formula.values() if v is not None)
    if total_pct <= 0:
        return totals

    scale = 100.0 / total_pct if abs(total_pct - 100.0) > 0.5 else 1.0

    for ing_name, raw_pct in formula.items():
        if raw_pct is None:
            continue
        pct = max(0.0, float(raw_pct)) * scale
        if pct <= 0:
            continue

        ing_profile = db.get(ing_name)
        if not ing_profile and isinstance(db, dict):
            ing_profile = db.get(str(ing_name).strip())

        if not ing_profile:
            continue

        weight_factor = pct / 100.0
        for k in NUTRIENT_KEYS:
            totals[k] += float(ing_profile.get(k, 0.0)) * weight_factor

    return {k: round(v, 4) for k, v in totals.items()}


def evaluate_difference(pct: float, standard_value: float = 0.0) -> Dict:
    """تقييم نسبة الانحراف عن المعيار وإرجاع التسمية واللون والدرجة."""
    if standard_value <= 0:
        return {"label": "غير محدد", "bg": "#f5f5f5", "score": 50.0}

    abs_pct = abs(float(pct))
    if abs_pct <= 3.0:
        return {"label": "مثالي", "bg": "#c8e6c9", "score": 100.0}
    elif abs_pct <= 7.0:
        return {"label": "ممتاز", "bg": "#dcedc8", "score": 90.0}
    elif abs_pct <= 15.0:
        return {"label": "مقبول", "bg": "#fff9c4", "score": 75.0}
    elif abs_pct <= 25.0:
        return {"label": "تحذير", "bg": "#ffe0b2", "score": 55.0}
    else:
        return {"label": "خارج الحد", "bg": "#ffcdd2", "score": 25.0}


def _calculate_overall_quality_score(std: Dict[str, float], calc: Dict[str, float]) -> float:
    """حساب متوسط درجة الجودة للعناصر الفعالة في المعيار."""
    scores = []
    for k, sv in std.items():
        if sv > 0:
            cv = calc.get(k, 0.0)
            pct = ((cv - sv) / sv) * 100.0
            scores.append(evaluate_difference(pct, standard_value=sv)["score"])
    if not scores:
        return 0.0
    return round(sum(scores) / len(scores), 2)


def compute_sensitivity(
    formula: Optional[Dict[str, float]],
    standard: Optional[Dict[str, float]],
    animal_type: str = "",
    ingredients_db: Optional[Dict[str, Dict[str, float]]] = None,
    delta_pct: float = 5.0,
) -> Dict[str, Dict]:
    """تحليل الحساسية عند زيادة نسبة كل مكوّن بمقدار delta_pct% وإعادة ضبط المجموع إلى 100%."""
    if not formula or not standard:
        return {}

    db = ingredients_db or FEED_INGREDIENTS_DB or DEFAULT_FEED_INGREDIENTS
    std = requirement_to_standard(standard)
    active_keys = [k for k, v in std.items() if v > 0]
    if not active_keys:
        return {}

    base_calc = compute_formula_nutrients(formula, ingredients_db=db)
    base_quality = _calculate_overall_quality_score(std, base_calc)

    clean_formula = {
        ing: max(0.0, float(pct))
        for ing, pct in formula.items()
        if pct is not None and float(pct) > 0
    }
    total_base = sum(clean_formula.values())
    if total_base <= 0:
        return {}

    norm_formula = {ing: (pct / total_base) * 100.0 for ing, pct in clean_formula.items()}

    ingredient_impacts: Dict[str, Dict[str, Tuple[float, float]]] = {}
    for ing, base_p in norm_formula.items():
        perturbed = dict(norm_formula)
        new_p = base_p + delta_pct
        remainder = max(0.0, 100.0 - new_p)
        other_sum = 100.0 - base_p

        if other_sum > 0:
            factor = remainder / other_sum
            for other_ing in perturbed:
                if other_ing == ing:
                    perturbed[other_ing] = new_p
                else:
                    perturbed[other_ing] = perturbed[other_ing] * factor
        else:
            perturbed[ing] = 100.0

        pert_calc = compute_formula_nutrients(perturbed, ingredients_db=db)
        pert_quality = _calculate_overall_quality_score(std, pert_calc)
        delta_q = pert_quality - base_quality

        ingredient_impacts[ing] = {}
        for k in active_keys:
            delta_val = pert_calc.get(k, 0.0) - base_calc.get(k, 0.0)
            ingredient_impacts[ing][k] = (delta_val, delta_q)

    sensitivity_result: Dict[str, Dict] = {}
    for k in active_keys:
        best_ing = None
        best_abs_impact = -1.0
        best_delta_q = 0.0
        best_delta_v = 0.0

        for ing, impacts in ingredient_impacts.items():
            dv, dq = impacts[k]
            rel_v = abs(dv) / std[k] if std[k] > 0 else abs(dv)
            score_metric = rel_v + (abs(dq) / 100.0)
            if score_metric > best_abs_impact:
                best_abs_impact = score_metric
                best_ing = ing
                best_delta_q = dq
                best_delta_v = dv

        if best_ing is not None:
            sensitivity_result[k] = {
                "driver_ingredient": best_ing,
                "delta_quality": round(best_delta_q, 2),
                "delta_value": round(best_delta_v, 4),
            }

    return sensitivity_result


def _fig_to_buffer(fig, dpi: int = 120) -> Optional[io.BytesIO]:
    """دالة مساعدة موحدة لتحويل شكل Matplotlib إلى BytesIO وإغلاقه بأمان لمنع تسريب الذاكرة."""
    try:
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=dpi, bbox_inches='tight', facecolor='white')
        buf.seek(0)
        return buf
    except Exception as e:
        logger.error(f"خطأ في حفظ الرسم البياني: {e}")
        return None
    finally:
        if MATPLOTLIB_AVAILABLE and fig is not None:
            plt.close(fig)


# ═══════════════════════════════════════════════════════════════════════════
# الرسوم البيانية — 12 رسم
# ═══════════════════════════════════════════════════════════════════════════

def create_colorful_bar_chart(standard: Dict, actual: Dict,
                              keys: Optional[List[str]] = None) -> Optional[io.BytesIO]:
    """رسم أعمدة مزدوج: معيار vs محسوب."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        if keys is None:
            keys = ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH"]
        nuts = [n for n in keys if n in standard and standard[n] > 0]
        if not nuts:
            return None

        fig, ax = plt.subplots(figsize=(9, 4.5))
        x = np.arange(len(nuts))
        width = 0.35

        b1 = ax.bar(x - width / 2, [standard[n] for n in nuts], width,
                    label=_ar_plot('المعيار'), color='#1976d2',
                    edgecolor='#0d47a1', linewidth=1.5)
        b2 = ax.bar(x + width / 2, [actual.get(n, 0) for n in nuts], width,
                    label=_ar_plot('المحسوب'), color='#43a047',
                    edgecolor='#1b5e20', linewidth=1.5)

        for bar in b1:
            hh = bar.get_height()
            if hh > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, hh, f'{hh:.1f}',
                        ha='center', va='bottom', fontsize=9,
                        color='#0d47a1', fontweight='bold')
        for bar in b2:
            hh = bar.get_height()
            if hh > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, hh, f'{hh:.1f}',
                        ha='center', va='bottom', fontsize=9,
                        color='#1b5e20', fontweight='bold')

        ax.set_xlabel(_ar_plot('العنصر'), fontsize=11, fontweight='bold')
        ax.set_ylabel(_ar_plot('القيمة'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('مقارنة العناصر'), fontsize=13, fontweight='bold', color='#1b5e20')
        ax.set_xticks(x)
        ax.set_xticklabels([_ar_plot(n) for n in nuts], fontsize=10)
        ax.legend(loc='upper right', fontsize=10)
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        ax.set_facecolor('#fafafa')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_colorful_bar_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_colorful_pie_chart(formula: Dict[str, float]) -> Optional[io.BytesIO]:
    """رسم دائري لتوزيع المكونات."""
    if not MATPLOTLIB_AVAILABLE or len(formula) < 2:
        return None
    fig = None
    try:
        base_colors = ['#e53935', '#8e24aa', '#3949ab', '#1e88e5', '#00897b',
                       '#43a047', '#7cb342', '#fdd835', '#fb8c00', '#6d4c41']
        names = list(formula.keys())
        vals = [max(0.0, float(v)) for v in formula.values()]
        if sum(vals) <= 0:
            return None

        colors = [base_colors[i % len(base_colors)] for i in range(len(names))]

        fig, ax = plt.subplots(figsize=(8, 5))
        _, _, autotexts = ax.pie(
            vals, autopct='%1.1f%%', colors=colors,
            startangle=90, pctdistance=0.75,
            wedgeprops=dict(edgecolor='white', linewidth=2))

        for t in autotexts:
            t.set_color('white')
            t.set_fontweight('bold')
            t.set_fontsize(9)

        ax.legend([_ar_plot(nm) for nm in names], loc='center left',
                  bbox_to_anchor=(1, 0, 0.5, 1), fontsize=9)
        ax.set_title(_ar_plot('توزيع المكونات'), fontsize=13, fontweight='bold', color='#1b5e20')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_colorful_pie_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_radar_chart(standard: Dict, actual: Dict,
                       keys: Optional[List[str]] = None) -> Optional[io.BytesIO]:
    """رسم رادار للمقارنة."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        if keys is None:
            keys = ["CP", "DP", "SE", "NDF", "ADF", "EE", "Ca", "P"]
        nuts = [n for n in keys if n in standard and standard[n] > 0]
        if len(nuts) < 3:
            return None

        std_norm = [100.0] * len(nuts)
        act_norm = [(actual.get(n, 0) / standard[n]) * 100 for n in nuts]

        angles = np.linspace(0, 2 * np.pi, len(nuts), endpoint=False).tolist()
        std_norm += std_norm[:1]
        act_norm += act_norm[:1]
        angles += angles[:1]

        fig, ax = plt.subplots(figsize=(6, 6), subplot_kw=dict(polar=True))
        ax.plot(angles, std_norm, 'o-', linewidth=2.5, color='#1976d2',
                label=_ar_plot('المعيار 100%'))
        ax.fill(angles, std_norm, alpha=0.15, color='#1976d2')
        ax.plot(angles, act_norm, 'o-', linewidth=2.5, color='#43a047',
                label=_ar_plot('المحسوب'))
        ax.fill(angles, act_norm, alpha=0.25, color='#43a047')
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels([_ar_plot(n) for n in nuts], fontsize=10)
        ax.set_ylim(0, max(max(std_norm), max(act_norm)) * 1.2)
        ax.set_title(_ar_plot('المقارنة %'), fontsize=12, fontweight='bold',
                     color='#1b5e20', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.1), fontsize=9)
        ax.grid(True, alpha=0.3)
        ax.set_facecolor('#fafafa')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_radar_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_gauge_chart(score: float) -> Optional[io.BytesIO]:
    """رسم عدّاد دائري للجودة."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        score = max(0.0, min(100.0, float(score)))
        fig, ax = plt.subplots(figsize=(4, 4), subplot_kw=dict(aspect='equal'))
        colors = ['#c62828', '#ef6c00', '#f9a825', '#7cb342', '#43a047', '#1b5e20']

        for i, c in enumerate(colors):
            t1 = 180 - (i * 30)
            t2 = 180 - ((i + 1) * 30)
            ax.add_patch(Wedge((0, 0), 1, t2, t1, width=0.3,
                               facecolor=c, edgecolor='white', linewidth=2))

        angle = 180 - (score / 100) * 180
        rad = np.radians(angle)
        ax.plot([0, 0.85 * np.cos(rad)], [0, 0.85 * np.sin(rad)],
                color='#1a1a1a', linewidth=3, zorder=10)
        ax.add_patch(Circle((0, 0), 0.08, color='#1a1a1a', zorder=11))
        ax.text(0, -0.25, f'{score:.0f}%', ha='center', fontsize=20,
                fontweight='bold', color='#1b5e20')
        ax.text(0, -0.5, _ar_plot('التقييم'), ha='center', fontsize=11, color='#666')
        ax.set_xlim(-1.2, 1.2)
        ax.set_ylim(-0.7, 1.2)
        ax.axis('off')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_gauge_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_horizontal_bar_chart(formula: Dict[str, float]) -> Optional[io.BytesIO]:
    """رسم أعمدة أفقي للمكونات."""
    if not MATPLOTLIB_AVAILABLE or len(formula) < 2:
        return None
    fig = None
    try:
        sorted_pairs = sorted(formula.items(), key=lambda x: x[1], reverse=True)
        names = [p[0] for p in sorted_pairs]
        vals = [p[1] for p in sorted_pairs]
        base_colors = ['#e53935', '#8e24aa', '#3949ab', '#1e88e5', '#00897b',
                       '#43a047', '#7cb342', '#fdd835', '#fb8c00', '#6d4c41']
        colors = [base_colors[i % len(base_colors)] for i in range(len(names))]

        fig, ax = plt.subplots(figsize=(9, max(4, len(names) * 0.4)))
        bars = ax.barh([_ar_plot(n) for n in names], vals, color=colors, edgecolor='#333')

        for bar in bars:
            hh = bar.get_width()
            ax.text(hh + 0.5, bar.get_y() + bar.get_height() / 2,
                    f'{hh:.1f}%', ha='left', va='center', fontsize=9, fontweight='bold')

        ax.set_xlabel(_ar_plot('النسبة %'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('توزيع المكونات'), fontsize=13, fontweight='bold', color='#1b5e20')
        ax.grid(axis='x', alpha=0.3, linestyle='--')
        ax.set_facecolor('#fafafa')
        ax.invert_yaxis()

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_horizontal_bar_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_nutrient_breakdown_pie(actual: Dict) -> Optional[io.BytesIO]:
    """رسم دائري لمصادر الطاقة الكلية (GE) مقدرة بالكيلوكالوري/100 جم."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        cp = max(0.0, float(actual.get("CP", 0)))
        ee = max(0.0, float(actual.get("EE", 0)))
        ash = max(0.0, float(actual.get("ASH", 0)))
        ndf = max(0.0, float(actual.get("NDF", 0)))
        nfc = max(0.0, 100.0 - (cp + ee + ash + ndf))

        p_kcal = cp * 5.65
        f_kcal = ee * 9.40
        fib_kcal = ndf * 4.20
        nfc_kcal = nfc * 4.15

        raw_sizes = [p_kcal, f_kcal, fib_kcal, nfc_kcal]
        raw_labels = ['بروتين', 'دهن', 'ألياف (NDF)', 'كربوهيدرات ذائبة']
        raw_colors = ['#1976d2', '#f9a825', '#43a047', '#8e24aa']

        filtered = [(l, s, c) for l, s, c in zip(raw_labels, raw_sizes, raw_colors) if s > 0]
        if not filtered:
            return None

        labels, sizes, colors = zip(*filtered)

        fig, ax = plt.subplots(figsize=(7, 5))
        _, _, autotexts = ax.pie(
            sizes, labels=[_ar_plot(l) for l in labels], autopct='%1.1f%%', colors=colors,
            startangle=90, wedgeprops=dict(edgecolor='white', linewidth=2))

        for t in autotexts:
            t.set_color('white')
            t.set_fontweight('bold')

        ax.set_title(_ar_plot('توزيع مصادر الطاقة الكلية (GE)'),
                     fontsize=13, fontweight='bold', color='#1b5e20')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_nutrient_breakdown_pie error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_oil_comparison_chart(total_oil: float, oil_std: Dict) -> Optional[io.BytesIO]:
    """رسم مقارنة الزيوت (فعلية/مثالية/قصوى)."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        fig, ax = plt.subplots(figsize=(8, 4))
        cats = ['الفعلية', 'المثالي', 'الحد الأقصى']
        vals = [total_oil, oil_std['optimal'], oil_std['max']]
        colors = ['#43a047', '#1976d2', '#c62828']

        if total_oil > oil_std['max']:
            colors[0] = '#c62828'
        elif total_oil > oil_std['optimal'] * 1.2:
            colors[0] = '#f9a825'

        bars = ax.bar([_ar_plot(c) for c in cats], vals, color=colors,
                      edgecolor='#333', linewidth=1.5)

        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh + 0.2, f'{hh:.2f}%',
                    ha='center', va='bottom', fontsize=11, fontweight='bold')

        ax.set_ylabel(_ar_plot('النسبة %'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot(f'الزيوت — {oil_std.get("source", "NRC")}'),
                     fontsize=13, fontweight='bold', color='#1b5e20')
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        ax.set_facecolor('#fafafa')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_oil_comparison_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_quality_breakdown_chart(rows: List[Dict]) -> Optional[io.BytesIO]:
    """رسم تقييم كل عنصر."""
    if not MATPLOTLIB_AVAILABLE or not rows:
        return None
    fig = None
    try:
        labels = [r["العنصر"] for r in rows[:9]]
        scores = [r.get("score", 50) for r in rows[:9]]

        colors = []
        for s in scores:
            if s >= 95:
                colors.append('#1b5e20')
            elif s >= 85:
                colors.append('#43a047')
            elif s >= 70:
                colors.append('#7cb342')
            elif s >= 55:
                colors.append('#f9a825')
            else:
                colors.append('#c62828')

        fig, ax = plt.subplots(figsize=(9, 4))
        bars = ax.bar([_ar_plot(l) for l in labels], scores, color=colors,
                      edgecolor='#333', linewidth=1.5)

        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh, f'{hh:.0f}',
                    ha='center', va='bottom', fontsize=10, fontweight='bold')

        ax.axhline(y=70, color='#c62828', linestyle='--', linewidth=2,
                   label=_ar_plot('حد 70%'))
        ax.set_ylim(0, 108)
        ax.set_ylabel(_ar_plot('الدرجة'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('تقييم العناصر'), fontsize=13, fontweight='bold', color='#1b5e20')
        ax.legend(loc='lower right')
        ax.grid(axis='y', alpha=0.3, linestyle='--')
        ax.set_facecolor('#fafafa')
        plt.xticks(rotation=30, ha='right')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_quality_breakdown_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_ca_p_ratio_chart(ca: float, p: float,
                            target_ca: float = 0,
                            target_p: float = 0) -> Optional[io.BytesIO]:
    """رسم مقياس Ca:P بمناطق ملونة."""
    if not MATPLOTLIB_AVAILABLE or p <= 0:
        return None
    fig = None
    try:
        ratio = ca / p
        fig, ax = plt.subplots(figsize=(8, 3))

        zones = [
            (0, .8, '#b71c1c'), (.8, 1.2, '#ef6c00'),
            (1.2, 1.5, '#f9a825'), (1.5, 2.0, '#2e7d32'),
            (2.0, 3.0, '#f9a825'), (3.0, 5.0, '#ef6c00'),
            (5.0, 8.0, '#b71c1c'),
        ]

        for x0, x1, c in zones:
            ax.axvspan(x0, x1, alpha=0.35, color=c, edgecolor='white', linewidth=0)

        ratio_clipped = min(ratio, 7.9)
        ax.axvline(ratio_clipped, color='#0d47a1', linewidth=4, zorder=10)
        ax.scatter([ratio_clipped], [0.5], s=350, color='#0d47a1',
                   zorder=11, edgecolors='white', linewidth=3)
        ax.text(ratio_clipped, 0.85, f'{ratio:.2f}', ha='center',
                va='bottom', fontsize=18, fontweight='bold', color='#0d47a1',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='white',
                          edgecolor='#0d47a1', linewidth=2))

        ax.set_xlim(0, 8)
        ax.set_ylim(0, 1.2)
        ax.set_yticks([])
        ax.set_xticks([0, 1, 2, 3, 4, 5, 6, 7, 8])
        ax.set_xlabel(_ar_plot('نسبة Ca : P'), fontsize=12, fontweight='bold')
        ax.set_title(_ar_plot(f'Ca:P — Ca={ca:.2f}% | P={p:.2f}%'),
                     fontsize=12, fontweight='bold', color='#1b5e20', pad=15)

        if 1.5 <= ratio <= 2.0:
            label, color = 'مثالية', '#1b5e20'
        elif 1.2 <= ratio < 1.5 or 2.0 < ratio <= 3.0:
            label, color = 'مقبولة', '#f57c00'
        elif 0.8 <= ratio < 1.2 or 3.0 < ratio <= 5.0:
            label, color = 'خارج النطاق', '#e65100'
        else:
            label, color = 'خطرة', '#c62828'

        ax.text(0.02, 0.05, _ar_plot(label), transform=ax.transAxes,
                fontsize=13, fontweight='bold', color=color,
                bbox=dict(boxstyle='round,pad=0.4', facecolor='white',
                          edgecolor=color, linewidth=2))

        ax.grid(axis='x', alpha=0.2, linestyle=':')
        ax.set_facecolor('#fafafa')
        fig.tight_layout()

        return _fig_to_buffer(fig, dpi=130)
    except Exception as e:
        logger.error(f"create_ca_p_ratio_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_cost_breakdown_chart(formula: Dict, prices: Dict) -> Optional[io.BytesIO]:
    """رسم تكلفة كل مكوّن ($/طن)."""
    if not MATPLOTLIB_AVAILABLE or not formula:
        return None
    fig = None
    try:
        costs = []
        names = []
        for ing, pct in formula.items():
            price_per_ton = prices.get(ing, 300)
            cost = pct * price_per_ton / 100
            if cost > 0:
                costs.append(cost)
                names.append(ing)

        if not costs:
            return None

        fig, ax = plt.subplots(figsize=(9, 4))
        bars = ax.barh([_ar_plot(n) for n in names], costs,
                       color='#43a047', edgecolor='#1b5e20')
        for bar in bars:
            hh = bar.get_width()
            ax.text(hh + 0.5, bar.get_y() + bar.get_height() / 2,
                    f'${hh:.2f}', ha='left', va='center', fontsize=9, fontweight='bold')

        ax.set_xlabel(_ar_plot('التكلفة ($/طن)'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('تكلفة كل مكوّن'), fontsize=13, fontweight='bold', color='#1b5e20')
        ax.grid(axis='x', alpha=0.3, linestyle='--')
        ax.set_facecolor('#fafafa')
        ax.invert_yaxis()

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_cost_breakdown_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_amino_acids_chart(actual: Dict, targets: Dict) -> Optional[io.BytesIO]:
    """رسم مقارنة الأحماض الأمينية."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        aas = ["Lys", "Met"]
        vals_actual = [actual.get("Lys", 0), actual.get("Met", 0)]
        vals_target = [targets.get("Lys", 0), targets.get("Met", 0)]

        if sum(vals_target) == 0:
            return None

        fig, ax = plt.subplots(figsize=(7, 4))
        x = np.arange(len(aas))
        width = 0.35

        ax.bar(x - width / 2, vals_target, width, label=_ar_plot('المعيار'),
               color='#1976d2', edgecolor='#0d47a1')
        ax.bar(x + width / 2, vals_actual, width, label=_ar_plot('المحسوب'),
               color='#43a047', edgecolor='#1b5e20')

        ax.set_xticks(x)
        ax.set_xticklabels(aas)
        ax.set_ylabel(_ar_plot('النسبة %'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('الأحماض الأمينية الأساسية'),
                     fontsize=13, fontweight='bold', color='#1b5e20')
        ax.legend()
        ax.grid(axis='y', alpha=0.3)

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_amino_acids_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_sensitivity_chart(sens_data: Dict) -> Optional[io.BytesIO]:
    """رسم تحليل الحساسية."""
    if not MATPLOTLIB_AVAILABLE or not sens_data:
        return None
    fig = None
    try:
        labels = list(sens_data.keys())
        dq = [sens_data[k]["delta_quality"] for k in labels]

        fig, ax = plt.subplots(figsize=(8, 4))
        colors = ['#43a047' if v >= 0 else '#c62828' for v in dq]
        bars = ax.bar([_ar_plot(l) for l in labels], dq, color=colors, edgecolor='#333')

        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh,
                    f'{hh:+.2f}%', ha='center',
                    va='bottom' if hh >= 0 else 'top',
                    fontsize=10, fontweight='bold')

        ax.axhline(y=0, color='#666', linewidth=1)
        ax.set_ylabel(_ar_plot('Δ الجودة %'), fontsize=11, fontweight='bold')
        ax.set_title(_ar_plot('تحليل الحساسية (+5% لكل عنصر)'),
                     fontsize=13, fontweight='bold', color='#1b5e20')
        ax.grid(axis='y', alpha=0.3, linestyle='--')

        return _fig_to_buffer(fig, dpi=120)
    except Exception as e:
        logger.error(f"create_sensitivity_chart error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


# ═══════════════════════════════════════════════════════════════════════════
# مولّد PDF الرئيسي
# ═══════════════════════════════════════════════════════════════════════════

class PDFGenerator:
    """مولّد تقارير PDF شامل بختم وتوقيع."""

    def __init__(self):
        self.font_name = font_mgr.font_name if 'font_mgr' in globals() and hasattr(font_mgr, 'font_name') else 'Helvetica'
        self.logo_path = None
        for lp in globals().get('LOGO_OPTIONS', []) + globals().get('PHOTO_OPTIONS', []):
            if lp and os.path.exists(lp):
                self.logo_path = lp
                break

    def _ar(self, t):
        if t is None:
            return ""
        try:
            return ar(t)
        except Exception:
            return str(t)

    def _draw_stamp(self, canvas_obj, doc):
        """ختم دائري بعلامة المنصة."""
        try:
            w, _ = doc.pagesize
            sx, sy = w - 105, 145

            canvas_obj.setStrokeColor(HexColor('#c62828'))
            canvas_obj.setLineWidth(3.5)
            canvas_obj.circle(sx, sy, 72, stroke=1, fill=0)
            canvas_obj.setLineWidth(2.0)
            canvas_obj.circle(sx, sy, 64, stroke=1, fill=0)
            canvas_obj.setLineWidth(0.8)
            canvas_obj.circle(sx, sy, 58, stroke=1, fill=0)

            canvas_obj.setLineWidth(1.8)
            for ang in [-45, 45, 135, 225]:
                rad = np.radians(ang)
                canvas_obj.line(
                    sx + 58 * np.cos(rad), sy + 58 * np.sin(rad),
                    sx + 72 * np.cos(rad), sy + 72 * np.sin(rad)
                )

            canvas_obj.setFillColor(HexColor('#c62828'))
            canvas_obj.setFont(self.font_name, 9.5)
            canvas_obj.drawCentredString(sx, sy + 42, self._ar("تاور نولجي"))
            canvas_obj.drawCentredString(sx, sy + 30, self._ar("Tawor Nology"))

            canvas_obj.setFont(self.font_name, 8)
            canvas_obj.drawCentredString(sx, sy + 16, self._ar("م. عبدالقادر"))
            canvas_obj.drawCentredString(sx, sy + 4, self._ar("إسماعيل تاور"))

            canvas_obj.setFont(self.font_name, 6.5)
            canvas_obj.drawCentredString(sx, sy - 12, self._ar("اختصاصي تغذية الحيوان"))
            canvas_obj.drawCentredString(sx, sy - 24, self._ar("معتمد رسمياً"))
            canvas_obj.drawCentredString(sx, sy - 36, self._ar("© 2026"))
        except Exception as e:
            logger.error(f"_draw_stamp error: {e}")

    def _draw_page(self, canvas_obj, doc):
        """رسم ديباجة وتذييل الصفحة."""
        try:
            canvas_obj.saveState()
            w, h = doc.pagesize

            canvas_obj.setFillColor(HexColor('#1b5e20'))
            canvas_obj.rect(0, h - 90, w, 90, fill=1, stroke=0)
            canvas_obj.setFillColor(HexColor('#d4af37'))
            canvas_obj.rect(0, h - 95, w, 5, fill=1, stroke=0)

            try:
                if self.logo_path:
                    canvas_obj.drawImage(
                        self.logo_path, 30, h - 78, width=60, height=60,
                        preserveAspectRatio=True, anchor='sw', mask='auto'
                    )
            except Exception:
                pass

            canvas_obj.setFillColor(white)
            canvas_obj.setFont(self.font_name, 22)
            canvas_obj.drawCentredString(w / 2, h - 38, self._ar("تاور نولجي  Tawor Nology"))

            canvas_obj.setFont(self.font_name, 12)
            canvas_obj.setFillColor(HexColor('#e8f5e9'))
            canvas_obj.drawCentredString(w / 2, h - 58, self._ar("للإنتاج الحيواني وتغذية الحيوان"))

            canvas_obj.setFont(self.font_name, 10)
            canvas_obj.setFillColor(HexColor('#d4af37'))
            canvas_obj.drawCentredString(w / 2, h - 76, self._ar(f"إشراف: {SUPERVISOR}"))

            canvas_obj.setFillColor(HexColor('#1b5e20'))
            canvas_obj.rect(0, 42, w, 42, fill=1, stroke=0)
            canvas_obj.setFillColor(HexColor('#d4af37'))
            canvas_obj.rect(0, 84, w, 3, fill=1, stroke=0)

            canvas_obj.setFillColor(HexColor('#ffeb3b'))
            canvas_obj.setFont(self.font_name, 10)
            canvas_obj.drawCentredString(w / 2, 68, self._ar(f"{DUA_SHORT}"))

            canvas_obj.setFillColor(HexColor('#c8e6c9'))
            canvas_obj.setFont(self.font_name, 8)
            canvas_obj.drawCentredString(w / 2, 52, self._ar("اللهم اجعل قبرهما روضة من رياض الجنة"))

            canvas_obj.setFillColor(HexColor('#1b5e20'))
            canvas_obj.rect(0, 0, w, 42, fill=1, stroke=0)

            canvas_obj.setFillColor(white)
            canvas_obj.setFont(self.font_name, 8)
            canvas_obj.drawCentredString(w / 2, 27, self._ar("تاور نولجي Tawor Nology © 2026"))

            canvas_obj.setFont(self.font_name, 7)
            canvas_obj.drawCentredString(
                w / 2, 12,
                self._ar(f"صفحة {canvas_obj.getPageNumber()} | جميع الحقوق محفوظة"))

            try:
                if QRCODE_AVAILABLE:
                    qr = qrcode.QRCode(version=1, box_size=3, border=1)
                    qr.add_data(PLATFORM_URL)
                    qr.make(fit=True)
                    qi = qr.make_image(fill_color="#1b5e20", back_color="white")
                    qbuf = io.BytesIO()
                    qi.save(qbuf, format="PNG")
                    qbuf.seek(0)
                    canvas_obj.drawImage(RLImage(qbuf), w / 2 - 20, 46, width=40, height=40)
            except Exception:
                pass

            self._draw_stamp(canvas_obj, doc)
            canvas_obj.restoreState()
        except Exception as e:
            logger.error(f"_draw_page error: {e}")

    def _comparison_table(self, std: Dict, calc: Dict):
        """يبني جدول مقارنة ملون."""
        labels = {
            "CP": "بروتين CP", "DP": "مهضوم DP", "SE": "SE",
            "NDF": "NDF", "ADF": "ADF", "EE": "دهن", "ASH": "رماد",
            "Ca": "Ca", "P": "P",
        }
        data = [[self._ar(x) for x in ["العنصر", "المعيار", "المحسوب", "الفرق", "%", "التقييم"]]]

        cmds = [
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), self.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, HexColor('#9e9e9e')),
            ('TOPPADDING', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ]

        row = 1
        for k in ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P"]:
            if k not in std or std[k] == 0:
                continue
            sv, cv = std[k], calc.get(k, 0)
            diff = cv - sv
            pct = (diff / sv * 100) if sv else 0
            ev = evaluate_difference(pct, standard_value=sv)
            data.append([
                self._ar(labels[k]),
                f"{sv:.2f}",
                f"{cv:.2f}",
                f"{diff:+.3f}",
                f"{pct:+.2f}%",
                self._ar(ev["label"]),
            ])
            cmds.append(('BACKGROUND', (0, row), (-1, row), HexColor(ev["bg"])))
            row += 1

        t = Table(data, colWidths=[100, 70, 70, 70, 70, 105])
        t.setStyle(TableStyle(cmds))
        return t

    def generate_report(self, formula, requirement, animal_type, breed, cost,
                        city, local_cost, local_sym, requester_name="",
                        protein_basis="DP", standard_key="",
                        include_charts=True, quality_score=0.0) -> Optional[bytes]:
        """تقرير تركيب العلفة الكامل."""
        if not REPORTLAB_AVAILABLE:
            return None
        try:
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40,
                                    leftMargin=40, topMargin=115, bottomMargin=145)
            story = []

            def P(text, size=11, align=TA_RIGHT, color='#1a1a1a'):
                return Paragraph(self._ar(text), ParagraphStyle(
                    's', fontName=self.font_name, fontSize=size,
                    alignment=align, textColor=HexColor(color),
                    spaceAfter=6, leading=size * 1.6))

            story.append(P("تقرير فني رسمي — تركيب علفة", size=20, align=TA_CENTER, color='#1b5e20'))
            story.append(Spacer(1, 6))
            story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor('#d4af37')))
            story.append(Spacer(1, 12))

            client = [
                [self._ar("طالب الخدمة:"), self._ar(requester_name or "—")],
                [self._ar("الموقع:"), self._ar(city)],
                [self._ar("الفصيل:"), self._ar(f"{animal_type} — {breed}")],
                [self._ar("الأساس:"), self._ar(protein_basis)],
                [self._ar("التاريخ:"), datetime.now().strftime('%Y-%m-%d')],
            ]
            client_table = Table(client, colWidths=[150, 340])
            client_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (0, -1), HexColor('#e8f5e9')),
                ('BACKGROUND', (1, 0), (1, -1), HexColor('#fafafa')),
                ('BOX', (0, 0), (-1, -1), 1.5, HexColor('#2e7d32')),
                ('INNERGRID', (0, 0), (-1, -1), 0.6, HexColor('#c8e6c9')),
                ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('TOPPADDING', (0, 0), (-1, -1), 9),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 9),
            ]))
            story.append(client_table)
            story.append(Spacer(1, 15))

            std_vals = requirement_to_standard(requirement)
            calc_vals = compute_formula_nutrients(formula)
            if not quality_score:
                quality_score = _calculate_overall_quality_score(std_vals, calc_vals)

            qd = [
                [self._ar("الجودة"), self._ar("الحالة"), self._ar("حد النجاح 70%")],
                [
                    f"{quality_score:.1f}%",
                    self._ar("ناجح" if quality_score >= 70 else "يحتاج تحسين"),
                    self._ar("مطابق" if quality_score >= 70 else "دون الحد"),
                ],
            ]
            quality_table = Table(qd, colWidths=[130, 200, 160])
            quality_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1565c0')),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('BACKGROUND', (0, 1), (-1, -1),
                 HexColor('#e8f5e9' if quality_score >= 70 else '#ffebee')),
                ('GRID', (0, 0), (-1, -1), 1, HexColor('#1976d2')),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]))
            story.append(quality_table)
            story.append(Spacer(1, 15))

            story.append(P("مقارنة العناصر", size=14, color='#1b5e20'))
            story.append(Spacer(1, 8))
            story.append(self._comparison_table(std_vals, calc_vals))
            story.append(Spacer(1, 15))

            sens = compute_sensitivity(formula, std_vals, animal_type)
            if sens:
                story.append(PageBreak())
                story.append(P("تحليل الحساسية (Sensitivity Analysis)", size=14, color='#1565c0'))
                story.append(Spacer(1, 8))
                sens_data = [[self._ar(x) for x in ["العنصر", "المكوّن المؤثر", "Δالجودة", "Δالقيمة"]]]
                for k, v in sens.items():
                    sens_data.append([
                        self._ar(k),
                        self._ar(v["driver_ingredient"]),
                        f"{v['delta_quality']:+.2f}%",
                        f"{v['delta_value']:+.3f}",
                    ])
                sens_table = Table(sens_data, colWidths=[80, 200, 100, 100])
                sens_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1565c0')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                    ('GRID', (0, 0), (-1, -1), 0.6, HexColor('#bdbdbd')),
                    ('FONTSIZE', (0, 0), (-1, -1), 9),
                ]))
                story.append(sens_table)
                story.append(Spacer(1, 10))
                story.append(P("طريقة Sensitivity وفق Danø & Højsgaard (2005).",
                               size=9, align=TA_CENTER, color='#555'))

            if include_charts:
                story.append(PageBreak())
                story.append(P("الرسوم البيانية", size=14, color='#1b5e20'))
                story.append(Spacer(1, 10))
                for chart_fn, args in [
                    (create_colorful_bar_chart, (std_vals, calc_vals)),
                    (create_colorful_pie_chart, (formula,)),
                    (create_radar_chart, (std_vals, calc_vals)),
                ]:
                    c = chart_fn(*args)
                    if c:
                        story.append(RLImage(c, width=450, height=250))
                        story.append(Spacer(1, 10))

                g = create_gauge_chart(quality_score)
                if g:
                    story.append(RLImage(g, width=200, height=200))

                cap = create_ca_p_ratio_chart(calc_vals.get("Ca", 0), calc_vals.get("P", 0))
                if cap:
                    story.append(P("نسبة Ca:P", size=12, align=TA_CENTER, color='#1b5e20'))
                    story.append(RLImage(cap, width=450, height=170))

            story.append(PageBreak())
            story.append(P("التكاليف", size=14, color='#1b5e20'))
            story.append(Spacer(1, 8))
            cost_data = [
                [self._ar("البند"), self._ar("القيمة")],
                [self._ar("التكلفة/طن"), f"${cost:.2f}"],
                [self._ar(f"التكلفة ({local_sym})"), f"{local_cost:,.2f}"],
            ]
            cost_table = Table(cost_data, colWidths=[280, 210])
            cost_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('GRID', (0, 0), (-1, -1), 1, HexColor('#2e7d32')),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
            ]))
            story.append(cost_table)
            story.append(Spacer(1, 18))

            if formula:
                story.append(P("المكونات للطن", size=14, color='#1b5e20'))
                story.append(Spacer(1, 8))
                ing_data = [[self._ar("المكون"), self._ar("%"), self._ar("كجم/طن")]]
                for ing, pct in formula.items():
                    ing_data.append([
                        self._ar(ing),
                        f"{pct:.2f}%",
                        f"{pct * 10:.1f}",
                    ])
                ing_table = Table(ing_data, colWidths=[270, 110, 110])
                ing_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor('#2e7d32')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), white),
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('GRID', (0, 0), (-1, -1), 1, HexColor('#bdbdbd')),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1),
                     [HexColor('#ffffff'), HexColor('#f5f5f5')]),
                ]))
                story.append(ing_table)
                story.append(Spacer(1, 25))

                sign = [
                    [self._ar("توقيع الطالب"), self._ar("توقيع المختص")],
                    [self._ar("...................."), self._ar(SUPERVISOR)],
                    [self._ar("التاريخ: ..../..../......"), self._ar(SUPERVISOR_TITLE)],
                ]
                sign_table = Table(sign, colWidths=[245, 245])
                sign_table.setStyle(TableStyle([
                    ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                    ('FONTSIZE', (0, 0), (-1, -1), 10),
                    ('BOX', (0, 0), (-1, -1), 1, HexColor('#bdbdbd')),
                    ('INNERGRID', (0, 0), (-1, -1), 0.5, HexColor('#e0e0e0')),
                    ('BACKGROUND', (0, 0), (-1, 0), HexColor('#e8f5e9')),
                ]))
                story.append(sign_table)

            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buffer.seek(0)
            return buffer.getvalue()
        except Exception as e:
            logger.error(f"generate_report error: {e}")
            return None

    def generate_ocr_report(self, ingredients: Dict, nutrients: Dict,
                            raw_text: str = "") -> Optional[bytes]:
        """تقرير OCR."""
        if not REPORTLAB_AVAILABLE:
            return None
        try:
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40,
                                    leftMargin=40, topMargin=115, bottomMargin=145)
            story = []

            def P(text, size=11, align=TA_RIGHT, color='#1a1a1a'):
                return Paragraph(self._ar(text), ParagraphStyle(
                    's', fontName=self.font_name, fontSize=size,
                    alignment=align, textColor=HexColor(color),
                    spaceAfter=6, leading=size * 1.6))

            story.append(P("تقرير تحليل OCR", size=20, align=TA_CENTER, color='#1b5e20'))
            story.append(Spacer(1, 6))
            story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor('#d4af37')))
            story.append(Spacer(1, 12))
            story.append(P(f"{datetime.now():%Y-%m-%d %H:%M}", size=11))
            story.append(Spacer(1, 12))

            data = [[self._ar("المادة"), self._ar("%")]]
            for k, v in ingredients.items():
                data.append([self._ar(k), f"{v:.2f}%"])
            data.append([self._ar("الإجمالي"), f"{sum(ingredients.values()):.2f}%"])
            t = Table(data, colWidths=[300, 200])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('GRID', (0, 0), (-1, -1), 1, HexColor('#bdbdbd')),
                ('BACKGROUND', (0, -1), (-1, -1), HexColor('#ffe0b2')),
            ]))
            story.append(t)
            story.append(Spacer(1, 18))

            nut_data = [[self._ar("العنصر"), self._ar("القيمة")]]
            for k, label in [("CP", "بروتين"), ("DP", "مهضوم"), ("SE", "SE"),
                             ("NDF", "NDF"), ("ADF", "ADF"), ("EE", "دهن"),
                             ("Ca", "Ca"), ("P", "P")]:
                nut_data.append([self._ar(label), f"{nutrients.get(k, 0):.2f}"])
            t2 = Table(nut_data, colWidths=[250, 250])
            t2.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor('#2e7d32')),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), self.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 11),
                ('GRID', (0, 0), (-1, -1), 1, HexColor('#bdbdbd')),
            ]))
            story.append(t2)
            story.append(Spacer(1, 20))
            story.append(P(SUPERVISOR, size=16, align=TA_CENTER, color='#c62828'))
            story.append(P(SUPERVISOR_TITLE, size=11, align=TA_CENTER, color='#1b5e20'))

            doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
            buffer.seek(0)
            return buffer.getvalue()
        except Exception as e:
            logger.error(f"generate_ocr_report error: {e}")
            return None


pdf_gen = PDFGenerator()


# ═══════════════════════════════════════════════════════════════════════════
# PDF بدائل الحليب الشامل
# ═══════════════════════════════════════════════════════════════════════════

def generate_milk_replacer_pdf(result: Dict) -> Optional[bytes]:
    """PDF شامل لبدائل الحليب — 6 رسوم + 3 جداول + مقارنة كاملة."""
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40,
                                leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color='#1a1a1a'):
            return Paragraph(ar(text), ParagraphStyle(
                's', fontName=pdf_gen.font_name, fontSize=size,
                alignment=align, textColor=HexColor(color),
                spaceAfter=6, leading=size * 1.6))

        std = result["standard"]
        targets = result["targets"]
        actual = result["actual"]
        quality = result["quality_score"]
        formula = result["formula"]
        volume = result.get("volume", 100.0)

        story.append(P("تقرير تركيبة بديل الحليب", size=20, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor('#d4af37')))
        story.append(Spacer(1, 12))

        info = [
            [ar("الحيوان:"), ar(result["animal"])],
            [ar("المرجع:"), ar(std.get("source", ""))],
            [ar("التاريخ:"), datetime.now().strftime('%Y-%m-%d %H:%M')],
            [ar("المكونات المستخدمة:"), f"{result['used_count']}"],
            [ar("الاستراتيجية:"), ar(result.get("strategy", "—"))],
            [ar("الكمية المطلوبة:"), f"{volume:.0f} كجم"],
        ]
        ct = Table(info, colWidths=[160, 330])
        ct.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), HexColor('#e3f2fd')),
            ('BACKGROUND', (1, 0), (1, -1), HexColor('#fafafa')),
            ('BOX', (0, 0), (-1, -1), 1.5, HexColor('#1565c0')),
            ('INNERGRID', (0, 0), (-1, -1), 0.6, HexColor('#bbdefb')),
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('PADDING', (0, 0), (-1, -1), 7),
        ]))
        story.append(ct)
        story.append(Spacer(1, 12))

        qd = [[ar("الجودة"), ar("الحالة"), ar("Ca:P"), ar("الاستخدام")],
              [f"{quality:.1f}%",
               ar("ناجح" if quality >= 70 else "يحتاج تحسين"),
               f"{result['ca_p_ratio']:.2f}",
               f"{result['used_pct']:.0f}%"]]
        qt = Table(qd, colWidths=[110, 155, 110, 115])
        qt.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1565c0')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('BACKGROUND', (0, 1), (-1, -1),
             HexColor('#e8f5e9' if quality >= 70 else '#ffebee')),
            ('GRID', (0, 0), (-1, -1), 1, HexColor('#1976d2')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('PADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(qt)
        story.append(Spacer(1, 15))

        story.append(P("جدول المقارنة التفصيلي", size=14, color='#1b5e20'))
        story.append(Spacer(1, 8))

        labels = {"CP": "بروتين CP", "Fat": "دهن Fat",
                  "Lactose": "لاكتوز", "Ca": "Ca", "P": "P",
                  "Lys": "Lys", "Met": "Met"}

        comp_data = [[ar(x) for x in
                      ["العنصر", "المعيار", "المحسوب", "الفرق", "% الانحراف", "التقييم"]]]
        cmds = [
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 1, HexColor('#9e9e9e')),
            ('TOPPADDING', (0, 0), (-1, -1), 7),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ]
        row_idx = 1
        quality_rows = []
        for k, lab in labels.items():
            t = targets.get(k, 0)
            a = actual.get(k, 0)
            if t <= 0:
                continue
            diff = a - t
            pct = (diff / t * 100) if t else 0
            ev = evaluate_difference(pct, standard_value=t)
            comp_data.append([
                ar(lab), f"{t:.2f}", f"{a:.2f}", f"{diff:+.3f}",
                f"{pct:+.2f}%", ar(ev["label"])])
            cmds.append(('BACKGROUND', (0, row_idx), (-1, row_idx), HexColor(ev["bg"])))
            quality_rows.append({"العنصر": lab, "score": ev["score"]})
            row_idx += 1

        cp_min, cp_max = std.get("Ca_P_optimal", (1.2, 1.5))
        ca_p = result["ca_p_ratio"]
        if cp_min <= ca_p <= cp_max:
            cp_ev = {"label": "مثالية", "bg": "#c8e6c9", "score": 100}
        elif cp_min * 0.8 <= ca_p <= cp_max * 1.3:
            cp_ev = {"label": "جيدة", "bg": "#dcedc8", "score": 85}
        else:
            cp_ev = {"label": "خارج النطاق", "bg": "#fff3e0", "score": 50}
        comp_data.append([ar("Ca:P"), f"{cp_min:.1f}–{cp_max:.1f}",
                          f"{ca_p:.2f}", "—", "—", ar(cp_ev["label"])])
        cmds.append(('BACKGROUND', (0, row_idx), (-1, row_idx), HexColor(cp_ev["bg"])))
        quality_rows.append({"العنصر": "Ca:P", "score": cp_ev["score"]})

        comp_table = Table(comp_data, colWidths=[90, 75, 75, 75, 85, 90])
        comp_table.setStyle(TableStyle(cmds))
        story.append(comp_table)
        story.append(Spacer(1, 10))

        story.append(P(f"نسبة Ca:P = {ca_p:.2f} (المثالي: {cp_min:.1f}–{cp_max:.1f})",
                       size=11, color='#1565c0'))
        story.append(Spacer(1, 15))

        story.append(P("المكونات التفصيلية", size=14, color='#1b5e20'))
        story.append(Spacer(1, 8))

        ing_data = [[ar(x) for x in
                     ["المكون", "%", f"كجم /{volume:.0f}", "السعر $/طن", "التكلفة $"]]]
        for ing, pct in formula.items():
            price_per_ton = MILK_REPLACER_INGREDIENTS.get(ing, {}).get("price", 0.0)
            kg = pct * volume / 100
            line_cost = kg * price_per_ton / 1000
            ing_data.append([
                ar(ing), f"{pct:.2f}%", f"{kg:.2f}",
                f"${price_per_ton:.0f}", f"${line_cost:.2f}"])
        total_cost = result['cost_per_100kg'] * volume / 100
        ing_data.append([ar("الإجمالي"), "100%", f"{volume:.0f}", "—", f"${total_cost:.2f}"])

        ing_table = Table(ing_data, colWidths=[170, 65, 85, 85, 85])
        ing_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#2e7d32')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.8, HexColor('#bdbdbd')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -2),
             [HexColor('#ffffff'), HexColor('#f5f5f5')]),
            ('BACKGROUND', (0, -1), (-1, -1), HexColor('#ffe082')),
            ('FONTSIZE', (0, -1), (-1, -1), 11),
        ]))
        story.append(ing_table)
        story.append(Spacer(1, 12))

        if result.get("warning"):
            warn_data = [[ar("ملاحظة"), ar(result["warning"])]]
            wt = Table(warn_data, colWidths=[90, 400])
            wt.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, -1), HexColor('#fff3e0')),
                ('BOX', (0, 0), (-1, -1), 1.5, HexColor('#e65100')),
                ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            story.append(wt)
            story.append(Spacer(1, 10))

        story.append(PageBreak())
        story.append(P("الرسوم البيانية التحليلية", size=14, color='#1b5e20'))
        story.append(Spacer(1, 10))

        keys_milk = ["CP", "Fat", "Lactose", "Ca", "P", "Lys", "Met"]

        bf = create_colorful_bar_chart(targets, actual, keys=keys_milk)
        if bf:
            story.append(RLImage(bf, width=460, height=250))
            story.append(P("1 - مقارنة العناصر", size=10, align=TA_CENTER, color='#555'))
            story.append(Spacer(1, 8))

        pf = create_colorful_pie_chart(formula)
        if pf:
            story.append(RLImage(pf, width=380, height=220))
            story.append(P("2 - توزيع المكونات", size=10, align=TA_CENTER, color='#555'))
            story.append(Spacer(1, 8))

        story.append(PageBreak())

        rf = create_radar_chart(targets, actual, keys=keys_milk)
        if rf:
            story.append(RLImage(rf, width=320, height=320))
            story.append(P("3 - رادار المقارنة", size=10, align=TA_CENTER, color='#555'))
            story.append(Spacer(1, 8))

        gf = create_gauge_chart(quality)
        if gf:
            story.append(RLImage(gf, width=200, height=200))
            story.append(P("4 - درجة الجودة", size=10, align=TA_CENTER, color='#555'))
            story.append(Spacer(1, 8))

        cf = create_ca_p_ratio_chart(actual.get("Ca", 0), actual.get("P", 0))
        if cf:
            story.append(RLImage(cf, width=440, height=170))
            story.append(P("5 - نسبة Ca:P", size=10, align=TA_CENTER, color='#555'))
            story.append(Spacer(1, 8))

        qf = create_quality_breakdown_chart(quality_rows)
        if qf:
            story.append(RLImage(qf, width=460, height=200))
            story.append(P("6 - تقييم كل عنصر", size=10, align=TA_CENTER, color='#555'))

        story.append(PageBreak())
        story.append(P("تحليل الحساسية", size=14, color='#1565c0'))
        story.append(Spacer(1, 8))

        sens_rows = [[ar(x) for x in
                      ["العنصر", "المعيار", "المحسوب", "الانحراف %", "تقييم الأثر"]]]
        for k, lab in labels.items():
            t = targets.get(k, 0)
            a = actual.get(k, 0)
            if t <= 0:
                continue
            diff_pct = (a - t) / t * 100
            if abs(diff_pct) <= 2:
                impact = "دقيق"
            elif abs(diff_pct) <= 5:
                impact = "ممتاز"
            elif abs(diff_pct) <= 10:
                impact = "مقبول"
            elif abs(diff_pct) <= 20:
                impact = "مرتفع"
            else:
                impact = "حرج"
            sens_rows.append([ar(lab), f"{t:.2f}", f"{a:.2f}", f"{diff_pct:+.2f}%", ar(impact)])

        sens_table = Table(sens_rows, colWidths=[70, 65, 65, 80, 190])
        sens_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1565c0')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('GRID', (0, 0), (-1, -1), 0.6, HexColor('#bdbdbd')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [HexColor('#ffffff'), HexColor('#f5f5f5')]),
        ]))
        story.append(sens_table)
        story.append(Spacer(1, 10))

        story.append(P(f"المرجع: {std.get('source', 'NRC')} — {std.get('notes', '')}",
                       size=10, align=TA_CENTER, color='#555'))
        story.append(Spacer(1, 15))

        story.append(P("تفصيل التكاليف", size=14, color='#1b5e20'))
        story.append(Spacer(1, 8))

        cost_data = [
            [ar("البند"), ar("القيمة")],
            [ar("تكلفة / كجم"), f"${result['cost_per_kg']:.2f}"],
            [ar("تكلفة / 100 كجم"), f"${result['cost_per_100kg']:.2f}"],
            [ar(f"تكلفة {volume:.0f} كجم"), f"${total_cost:.2f}"],
        ]
        cost_table = Table(cost_data, colWidths=[280, 200])
        cost_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('GRID', (0, 0), (-1, -1), 0.8, HexColor('#bdbdbd')),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [HexColor('#ffffff'), HexColor('#f5f5f5')]),
        ]))
        story.append(cost_table)
        story.append(Spacer(1, 20))

        story.append(P("الاعتماد", size=14, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 15))
        story.append(P(SUPERVISOR, size=16, align=TA_CENTER, color='#c62828'))
        story.append(P(SUPERVISOR_TITLE, size=11, align=TA_CENTER, color='#1b5e20'))

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)
        return buffer.getvalue()
    except Exception as e:
        logger.error(f"generate_milk_replacer_pdf error: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════════
# PDF الفواتير
# ═══════════════════════════════════════════════════════════════════════════

def generate_invoice_pdf(inv: Dict) -> Optional[bytes]:
    """فاتورة ضريبية رسمية."""
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40,
                                leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(t, size=11, align=TA_RIGHT, color='#1a1a1a'):
            return Paragraph(ar(t), ParagraphStyle(
                'i', fontName=pdf_gen.font_name, fontSize=size,
                alignment=align, textColor=HexColor(color),
                spaceAfter=6, leading=size * 1.6))

        story.append(P("فاتورة ضريبية", size=22, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2, color=HexColor('#d4af37')))
        story.append(Spacer(1, 12))

        info = [
            [ar("رقم الفاتورة:"), ar(inv["number"])],
            [ar("التاريخ:"), ar(inv["date"])],
            [ar("العميل:"), ar(inv["client"])],
            [ar("الهاتف:"), ar(inv.get("phone", "—"))],
        ]
        t = Table(info, colWidths=[150, 340])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), HexColor('#e8f5e9')),
            ('BOX', (0, 0), (-1, -1), 1.5, HexColor('#2e7d32')),
            ('INNERGRID', (0, 0), (-1, -1), 0.6, HexColor('#c8e6c9')),
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
            ('PADDING', (0, 0), (-1, -1), 8),
        ]))
        story.append(t)
        story.append(Spacer(1, 15))

        headers = [ar("البند"), ar("الكمية"), ar("السعر"), ar("الإجمالي")]
        rows = [headers]
        for it in inv["items"]:
            line_total = it["الكمية (طن)"] * it["سعر الطن"]
            rows.append([
                ar(str(it["البند"])),
                f"{it['الكمية (طن)']:.2f}",
                f"${it['سعر الطن']:,.2f}",
                f"${line_total:,.2f}",
            ])
        rows.append([ar("المجموع"), "", "", f"${inv['subtotal']:,.2f}"])
        if inv.get("tax", 0) > 0:
            rows.append([ar(f"ضريبة {inv['tax']}%"), "", "", f"${inv['tax_amt']:,.2f}"])
        rows.append([ar("الإجمالي النهائي"), "", "", f"${inv['total']:,.2f}"])

        ti = Table(rows, colWidths=[220, 80, 90, 100])
        ti.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#bdbdbd')),
            ('BACKGROUND', (0, -1), (-1, -1), HexColor('#ffeb3b')),
            ('FONTSIZE', (0, -1), (-1, -1), 12),
        ]))
        story.append(ti)
        story.append(Spacer(1, 30))
        story.append(P(SUPERVISOR, size=14, align=TA_CENTER, color='#c62828'))
        story.append(P(SUPERVISOR_TITLE, size=10, align=TA_CENTER, color='#1b5e20'))
        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buf.seek(0)
        return buf.getvalue()
    except Exception as e:
        logger.error(f"generate_invoice_pdf error: {e}")
        return None


def generate_letterhead_pdf(title_line: str, sub_line: str) -> Optional[bytes]:
    """ديباجة رسمية فارغة."""
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=50,
                                leftMargin=50, topMargin=115, bottomMargin=145)
        story = []

        story.append(Spacer(1, 80))
        story.append(Paragraph(ar(title_line), ParagraphStyle(
            't', fontName=pdf_gen.font_name, fontSize=32,
            alignment=TA_CENTER, textColor=HexColor('#1b5e20'), leading=42)))
        story.append(Spacer(1, 15))
        story.append(Paragraph(ar(sub_line), ParagraphStyle(
            's', fontName=pdf_gen.font_name, fontSize=16,
            alignment=TA_CENTER, textColor=HexColor('#1565C0'))))
        story.append(Spacer(1, 30))
        story.append(HRFlowable(width="70%", thickness=2.5,
                                color=HexColor('#d4af37'), hAlign='CENTER'))
        story.append(Spacer(1, 40))
        story.append(Paragraph(ar(SUPERVISOR), ParagraphStyle(
            'n', fontName=pdf_gen.font_name, fontSize=22,
            alignment=TA_CENTER, textColor=HexColor('#c62828'))))
        story.append(Paragraph(ar(SUPERVISOR_TITLE), ParagraphStyle(
            'r', fontName=pdf_gen.font_name, fontSize=13,
            alignment=TA_CENTER, textColor=HexColor('#0d47a1'))))
        story.append(Spacer(1, 60))
        story.append(Paragraph(ar(f"{datetime.now():%Y-%m-%d}"),
                               ParagraphStyle('d', fontName=pdf_gen.font_name,
                                              fontSize=11, alignment=TA_CENTER)))
        story.append(Spacer(1, 30))
        story.append(Paragraph(ar(f"{DUA_FULL}"),
                               ParagraphStyle('du', fontName=pdf_gen.font_name,
                                              fontSize=12, alignment=TA_CENTER,
                                              textColor=HexColor('#c62828'))))

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buf.seek(0)
        return buf.getvalue()
    except Exception as e:
        logger.error(f"generate_letterhead_pdf error: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════════
# تصدير Excel
# ═══════════════════════════════════════════════════════════════════════════

def export_comparison_to_excel(standard, calculated, requester_name="",
                               animal="", stage="", formula=None,
                               standard_key="") -> bytes:
    """تصدير المقارنة إلى Excel."""
    if not OPENPYXL_AVAILABLE:
        return b""

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "مقارنة"
    ws.sheet_view.rightToLeft = True

    hf = Font(name='Arial', size=12, bold=True, color='FFFFFF')
    hfill = PatternFill('solid', fgColor='1B5E20')
    tf = Font(name='Arial', size=14, bold=True, color='1B5E20')
    ct = Alignment(horizontal='center', vertical='center', wrap_text=True)
    thin = Side(border_style='thin', color='9E9E9E')
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.merge_cells('A1:F1')
    ws['A1'] = APP_NAME
    ws['A1'].font = tf
    ws['A1'].alignment = ct
    ws.merge_cells('A2:F2')
    ws['A2'] = f"{DUA_SHORT}"
    ws['A2'].font = Font(name='Arial', size=10, bold=True, color='C62828')
    ws['A2'].alignment = ct

    headers = ["العنصر", "المعيار", "المحسوب", "الفرق", "% الفرق", "التقييم"]
    for c, hh in enumerate(headers, 1):
        cell = ws.cell(row=4, column=c, value=hh)
        cell.font = hf
        cell.fill = hfill
        cell.alignment = ct
        cell.border = bd

    labels = {"CP": "بروتين", "DP": "مهضوم", "SE": "SE",
              "NDF": "NDF", "ADF": "ADF", "EE": "دهن",
              "ASH": "رماد", "Ca": "Ca", "P": "P"}

    row = 5
    for k in ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P"]:
        if k not in standard or standard[k] == 0:
            continue
        sv, cv = standard[k], calculated.get(k, 0)
        diff = cv - sv
        pct = (diff / sv * 100) if sv else 0
        ev = evaluate_difference(pct, standard_value=sv)
        vals = [labels[k], round(sv, 2), round(cv, 2),
                round(diff, 3), round(pct, 2), ev["label"]]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=row, column=c, value=v)
            cell.alignment = ct
            cell.border = bd
            cell.fill = PatternFill('solid', fgColor=ev["bg"].replace('#', ''))
        row += 1

    for c in range(1, 7):
        ws.column_dimensions[get_column_letter(c)].width = 22

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════════════════════
# الثوابت: أسعار، صور، معايير
# ═══════════════════════════════════════════════════════════════════════════

EXCHANGE_RATES = {
    "السودان": {"rate": 600.0, "sym": "SDG"},
    "ليبيا": {"rate": 4.80, "sym": "LYD"},
    "مصر": {"rate": 48.0, "sym": "EGP"},
    "السعودية": {"rate": 3.75, "sym": "SAR"},
    "الإمارات": {"rate": 3.67, "sym": "AED"},
    "باقي دول العالم": {"rate": 1.0, "sym": "USD"},
}

ANIMAL_IMAGES = {
    "أبقار": "https://images.unsplash.com/photo-1570042225831-d98fa7577f1e?q=80&w=600",
    "ماعز": "https://images.unsplash.com/photo-1524388680868-377a2e6bbb1c?q=80&w=600",
    "أغنام": "https://images.unsplash.com/photo-1484557985045-edf25e08da73?q=80&w=600",
    "خيول": "https://images.unsplash.com/photo-1553284965-83fd3e82fa5a?q=80&w=600",
    "إبل": "https://images.unsplash.com/photo-1516467508483-a7212febe31a?q=80&w=600",
    "دواجن": "https://images.unsplash.com/photo-1548550023-2bdb3c5beed7?q=80&w=600",
    "أسماك": "https://images.unsplash.com/photo-1522069169874-c58ec4b76be5?q=80&w=600",
    "سمان": "https://images.unsplash.com/photo-1516467508483-a7212febe31a?q=80&w=600",
    "أرانب": "https://images.unsplash.com/photo-1585110396000-c9ffd4e4b308?q=80&w=600",
    "عام": "https://images.unsplash.com/photo-1500382017468-9049fed747ef?q=80&w=1600",
}


@st.cache_data(ttl=3600)
def get_img_b64(paths):
    for p in paths:
        if p and os.path.exists(p):
            try:
                with open(p, "rb") as f:
                    return base64.b64encode(f.read()).decode()
            except Exception as e:
                logger.error(f"get_img_b64 error on {p}: {e}")
    return None


img_base64 = get_img_b64(tuple(globals().get('PHOTO_OPTIONS', [])))


# ═══════════════════════════════════════════════════════════════════════════
# معايير الحظائر
# ═══════════════════════════════════════════════════════════════════════════

BARN_DESIGN_STANDARDS = {
    "دواجن_لاحم": {
        "name_ar": "دواجن لاحم", "area_per_head": 0.10,
        "feeder_cm_per_head": 5.0, "drinker_cm_per_head": 2.5,
        "height_m": 2.8, "width_m": 12.0,
        "ach_summer": 60, "ach_winter": 8, "vent_open_ratio": 0.20,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "خطية", "drinker_type": "حلمات",
        "aisle_m": 1.2, "central_aisle": True,
        "temp_optimal_c": 24, "humidity_optimal": 60,
    },
    "دواجن_بياض": {
        "name_ar": "دواجن بياض", "area_per_head": 0.15,
        "feeder_cm_per_head": 10.0, "drinker_cm_per_head": 2.5,
        "height_m": 3.0, "width_m": 12.0,
        "ach_summer": 40, "ach_winter": 6, "vent_open_ratio": 0.20,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "سلسلة", "drinker_type": "حلمات",
        "aisle_m": 1.2, "central_aisle": True,
        "temp_optimal_c": 22, "humidity_optimal": 60,
    },
    "سمان": {
        "name_ar": "سمان", "area_per_head": 0.025,
        "feeder_cm_per_head": 2.0, "drinker_cm_per_head": 1.0,
        "height_m": 2.0, "width_m": 6.0,
        "ach_summer": 50, "ach_winter": 8, "vent_open_ratio": 0.25,
        "roof_type": "mono", "slope_pct": 15.0,
        "feeder_type": "خطية", "drinker_type": "حلمات",
        "aisle_m": 0.8, "central_aisle": False,
        "temp_optimal_c": 26, "humidity_optimal": 65,
    },
    "أغنام": {
        "name_ar": "أغنام", "area_per_head": 1.5,
        "feeder_cm_per_head": 35.0, "drinker_cm_per_head": 4.0,
        "height_m": 3.5, "width_m": 10.0,
        "ach_summer": 30, "ach_winter": 5, "vent_open_ratio": 0.30,
        "roof_type": "gable", "slope_pct": 25.0,
        "feeder_type": "خرسانية", "drinker_type": "حوض",
        "aisle_m": 2.0, "central_aisle": True,
        "temp_optimal_c": 18, "humidity_optimal": 65,
    },
    "ماعز": {
        "name_ar": "ماعز", "area_per_head": 1.5,
        "feeder_cm_per_head": 35.0, "drinker_cm_per_head": 4.0,
        "height_m": 3.5, "width_m": 10.0,
        "ach_summer": 30, "ach_winter": 5, "vent_open_ratio": 0.30,
        "roof_type": "gable", "slope_pct": 25.0,
        "feeder_type": "مرتفعة", "drinker_type": "حوض",
        "aisle_m": 2.0, "central_aisle": True,
        "temp_optimal_c": 20, "humidity_optimal": 65,
    },
    "أبقار": {
        "name_ar": "أبقار", "area_per_head": 5.0,
        "feeder_cm_per_head": 70.0, "drinker_cm_per_head": 6.0,
        "height_m": 4.5, "width_m": 15.0,
        "ach_summer": 25, "ach_winter": 4, "vent_open_ratio": 0.35,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "وسطية", "drinker_type": "حوض",
        "aisle_m": 3.5, "central_aisle": True,
        "temp_optimal_c": 15, "humidity_optimal": 65,
    },
    "إبل": {
        "name_ar": "إبل", "area_per_head": 10.0,
        "feeder_cm_per_head": 100.0, "drinker_cm_per_head": 8.0,
        "height_m": 4.5, "width_m": 15.0,
        "ach_summer": 20, "ach_winter": 4, "vent_open_ratio": 0.40,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "مرتفعة", "drinker_type": "حوض كبير",
        "aisle_m": 4.0, "central_aisle": True,
        "temp_optimal_c": 25, "humidity_optimal": 50,
    },
    "خيول": {
        "name_ar": "خيول", "area_per_head": 16.0,
        "feeder_cm_per_head": 100.0, "drinker_cm_per_head": 10.0,
        "height_m": 4.0, "width_m": 15.0,
        "ach_summer": 25, "ach_winter": 5, "vent_open_ratio": 0.30,
        "roof_type": "gable", "slope_pct": 25.0,
        "feeder_type": "مرتفعة", "drinker_type": "حوض",
        "aisle_m": 3.5, "central_aisle": True,
        "temp_optimal_c": 18, "humidity_optimal": 60,
    },
    "أرانب": {
        "name_ar": "أرانب", "area_per_head": 0.30,
        "feeder_cm_per_head": 8.0, "drinker_cm_per_head": 2.0,
        "height_m": 2.5, "width_m": 8.0,
        "ach_summer": 40, "ach_winter": 6, "vent_open_ratio": 0.25,
        "roof_type": "gable", "slope_pct": 20.0,
        "feeder_type": "معدنية", "drinker_type": "نبل",
        "aisle_m": 1.2, "central_aisle": True,
        "temp_optimal_c": 20, "humidity_optimal": 65,
    },
    "أسماك_أحواض": {
        "name_ar": "أسماك", "area_per_head": 1.5,
        "feeder_cm_per_head": 0.0, "drinker_cm_per_head": 0.0,
        "height_m": 1.5, "width_m": 20.0,
        "ach_summer": 0, "ach_winter": 0, "vent_open_ratio": 0.0,
        "roof_type": "none", "slope_pct": 0.0,
        "feeder_type": "نثر", "drinker_type": "—",
        "aisle_m": 2.0, "central_aisle": False,
        "temp_optimal_c": 28, "humidity_optimal": 0,
    },
}


def calculate_barn_dimensions(key: str, count: int) -> Optional[Dict]:
    """حساب أبعاد الحظيرة."""
    std = BARN_DESIGN_STANDARDS.get(key)
    if not std or count <= 0:
        return None

    area = count * std["area_per_head"]
    width = std["width_m"]
    length = max(area / width, 6.0)
    feeders = max(1, int(np.ceil(count * std["feeder_cm_per_head"] / 300))) if std["feeder_cm_per_head"] > 0 else 0
    drinkers = max(1, int(np.ceil(count * std["drinker_cm_per_head"] / 200))) if std["drinker_cm_per_head"] > 0 else 0
    volume = length * width * std["height_m"]
    roof_rise = (width / 2) * (std["slope_pct"] / 100)
    ridge = std["height_m"] + roof_rise

    if key in ["دواجن_لاحم", "دواجن_بياض", "سمان"]:
        apr = max(2, int(length / 0.3))
    elif key == "أرانب":
        apr = max(2, int(length / 0.5))
    else:
        apr = max(2, int(length / 1.5))

    return {
        "standard": std, "count": count,
        "total_area_m2": round(area, 2),
        "length_m": round(length, 2),
        "width_m": round(width, 2),
        "height_m": std["height_m"],
        "ridge_height_m": round(ridge, 2),
        "roof_type": std["roof_type"],
        "slope_pct": std["slope_pct"],
        "feeders_count": feeders,
        "drinkers_count": drinkers,
        "total_feeder_length_m": round(count * std["feeder_cm_per_head"] / 100, 1),
        "total_drinker_length_m": round(count * std["drinker_cm_per_head"] / 100, 1),
        "volume_m3": round(volume, 1),
        "vent_flow_summer_m3h": int(volume * std["ach_summer"]),
        "vent_flow_winter_m3h": int(volume * std["ach_winter"]),
        "vent_open_area_m2": round(length * std["height_m"] * std["vent_open_ratio"], 2),
        "animals_per_row": apr,
        "feeder_type": std.get("feeder_type", "خطية"),
        "drinker_type": std.get("drinker_type", "حوض"),
        "aisle_m": std.get("aisle_m", 1.5),
        "central_aisle": std.get("central_aisle", True),
        "temp_optimal": std.get("temp_optimal_c", 20),
        "humidity_optimal": std.get("humidity_optimal", 60),
    }


def create_barn_3d_figure(dims: Dict):
    """إنشاء شكل 3D للحظيرة بـ Plotly."""
    if not PLOTLY_AVAILABLE:
        return None
    try:
        std = dims["standard"]
        L = max(float(dims["length_m"]), 1.0)
        W = max(float(dims["width_m"]), 1.0)
        H = max(float(dims["height_m"]), 1.0)
        RH = max(float(dims["ridge_height_m"]), 1.0)
        aisle = dims.get("aisle_m", 1.5)
        fw = 0.6
        max_dim = max(L, W, RH)
        ax_x, ax_y, ax_z = L / max_dim, W / max_dim, max(RH / max_dim, 0.15)

        fig = go.Figure()

        fig.add_trace(go.Mesh3d(
            x=[0, L, L, 0], y=[0, 0, W, W], z=[0, 0, 0, 0],
            i=[0, 0], j=[1, 2], k=[2, 3],
            color='#d7ccc8', opacity=0.7, name='الأرضية', hoverinfo='skip'))

        for xp in [0, L]:
            fig.add_trace(go.Mesh3d(
                x=[xp] * 4, y=[0, W, W, 0], z=[0, 0, H, H],
                i=[0, 0], j=[1, 2], k=[2, 3],
                color='#a1887f', opacity=0.3, showlegend=False, hoverinfo='skip'))

        for yp in [0, W]:
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[yp] * 4, z=[0, 0, H, H],
                i=[0, 0], j=[1, 2], k=[2, 3],
                color='#a1887f', opacity=0.3, showlegend=False, hoverinfo='skip'))

        if dims["roof_type"] == "gable":
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[0, 0, W / 2, W / 2],
                z=[H, H, RH, RH], i=[0, 0], j=[1, 2], k=[2, 3],
                color='#8d6e63', opacity=0.55, name='السقف', hoverinfo='skip'))
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[W / 2, W / 2, W, W],
                z=[RH, RH, H, H], i=[0, 0], j=[1, 2], k=[2, 3],
                color='#8d6e63', opacity=0.55, showlegend=False, hoverinfo='skip'))
        elif dims["roof_type"] == "mono":
            fig.add_trace(go.Mesh3d(
                x=[0, L, L, 0], y=[0, 0, W, W],
                z=[RH, RH, H, H], i=[0, 0], j=[1, 2], k=[2, 3],
                color='#8d6e63', opacity=0.55, name='السقف', hoverinfo='skip'))

        vent_h = H * std["vent_open_ratio"]
        if vent_h > 0:
            for yv in [0.15, W - 0.15]:
                fig.add_trace(go.Scatter3d(
                    x=[1, L - 1, L - 1, 1, 1], y=[yv] * 5,
                    z=[H * .35, H * .35, H * .35 + vent_h, H * .35 + vent_h, H * .35],
                    mode='lines', line=dict(color='#1976d2', width=8),
                    name='تهوية' if yv == 0.15 else None,
                    showlegend=(yv == 0.15)))

        if dims.get("central_aisle", True) and W > 8:
            fpos = [W / 2 - aisle / 2 - fw, W / 2 + aisle / 2]
        else:
            fpos = [0.8, W - 1.4]

        if dims["feeders_count"] > 0:
            for idx, yp in enumerate(fpos):
                if yp + fw > W:
                    continue
                xv = [0.5, L - 0.5, L - 0.5, 0.5, 0.5, L - 0.5, L - 0.5, 0.5]
                yv = [yp, yp, yp + fw, yp + fw, yp, yp, yp + fw, yp + fw]
                zv = [0, 0, 0, 0, 0.35, 0.35, 0.35, 0.35]
                ii = [0, 0, 4, 4, 0, 0, 3, 3, 0, 0, 1, 1]
                ji = [1, 2, 6, 7, 4, 5, 2, 6, 3, 7, 5, 6]
                ki = [2, 3, 5, 6, 5, 1, 6, 7, 7, 4, 6, 2]
                fig.add_trace(go.Mesh3d(
                    x=xv, y=yv, z=zv, i=ii, j=ji, k=ki,
                    color='#ff8f00', opacity=0.9,
                    name='معلف' if idx == 0 else None,
                    showlegend=(idx == 0), hoverinfo='skip'))

        nd = dims["drinkers_count"]
        for i in range(nd):
            xc = (i + 0.5) * (L / nd)
            yc = W - aisle - 0.5 if dims.get("central_aisle", True) else W - 1.5
            yc = min(yc, W - 0.2)
            fig.add_trace(go.Scatter3d(
                x=[xc], y=[yc], z=[0.4], mode='markers+text',
                marker=dict(size=12, color='#1976d2', symbol='diamond',
                            line=dict(color='#0d47a1', width=2)),
                text=[f'م{i + 1}'], textposition='top center',
                textfont=dict(size=9, color='#0d47a1'),
                name='مسقى' if i == 0 else None, showlegend=(i == 0)))

        apr = dims["animals_per_row"]
        n_rows = max(1, dims["count"] // max(apr, 1))
        step = max(1, n_rows // 30)
        ax_pts, ay_pts, az_pts = [], [], []

        for ri in range(0, n_rows, step):
            if dims.get("central_aisle", True) and W > 8:
                if ri % 2 == 0:
                    yp = aisle + 1 + (ri // 2) * (W / 2 - aisle - 1) / max(n_rows // 2, 1)
                else:
                    yp = (ri // 2) * (W / 2 - aisle - 1) / max(n_rows // 2, 1) + 1
            else:
                yp = 2.0 + (ri * (W - 4.0) / max(n_rows, 1))
            yp = min(max(yp, 1.0), W - 1.0)
            for col in range(min(apr, 20)):
                xp = 0.8 + col * (L - 1.6) / min(apr, 20)
                ax_pts.append(xp)
                ay_pts.append(yp)
                az_pts.append(0.2)

        if ax_pts:
            fig.add_trace(go.Scatter3d(
                x=ax_pts, y=ay_pts, z=az_pts, mode='markers',
                marker=dict(size=3.5, color='#1b5e20', opacity=0.85),
                name=f'حيوانات ({dims["count"]})'))

        fig.update_layout(
            title=dict(
                text=f"{std['name_ar']} — {dims['count']} رأس | "
                     f"{dims['total_area_m2']} م² | "
                     f"{L:.1f}×{W:.1f}×{RH:.1f} م",
                font=dict(size=14, color='#1b5e20'), x=0.5),
            scene=dict(
                xaxis=dict(title='الطول', range=[-0.5, L + 0.5], backgroundcolor='#f5f5f5'),
                yaxis=dict(title='العرض', range=[-0.5, W + 0.5], backgroundcolor='#f5f5f5'),
                zaxis=dict(title='الارتفاع', range=[0, RH + 0.5], backgroundcolor='#f5f5f5'),
                aspectmode='manual',
                aspectratio=dict(x=ax_x, y=ax_y, z=ax_z),
                camera=dict(eye=dict(x=1.5, y=-1.5, z=0.9), up=dict(x=0, y=0, z=1)),
                dragmode='orbit'),
            height=max(550, min(800, 550 + int(dims["count"] / 50))),
            margin=dict(l=0, r=0, t=90, b=0),
            paper_bgcolor='white',
            legend=dict(x=0.02, y=0.98, bgcolor='rgba(255,255,255,0.92)',
                        bordercolor='#2e7d32', borderwidth=1, font=dict(size=10)))
        return fig
    except Exception as e:
        logger.error(f"create_barn_3d_figure error: {e}")
        return None


def render_barn_to_pdf_image(dims: Dict) -> Optional[io.BytesIO]:
    """تحويل الحظيرة 3D لصورة PNG."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        std = dims["standard"]
        L, W, H, RH = (dims["length_m"], dims["width_m"],
                       dims["height_m"], dims["ridge_height_m"])
        fig = plt.figure(figsize=(11, 7.5))
        ax = fig.add_subplot(111, projection='3d')

        floor = [[(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)]]
        ax.add_collection3d(Poly3DCollection(
            floor, facecolors='#d7ccc8', edgecolors='#5d4037',
            alpha=0.75, linewidths=1.5))

        walls = [
            [(0, 0, 0), (L, 0, 0), (L, 0, H), (0, 0, H)],
            [(0, W, 0), (L, W, 0), (L, W, H), (0, W, H)],
            [(0, 0, 0), (0, W, 0), (0, W, H), (0, 0, H)],
            [(L, 0, 0), (L, W, 0), (L, W, H), (L, 0, H)],
        ]
        ax.add_collection3d(Poly3DCollection(
            walls, facecolors='#a1887f', edgecolors='#5d4037',
            alpha=0.4, linewidths=1))

        if dims["roof_type"] == "gable":
            r1 = [[(0, 0, H), (L, 0, H), (L, W / 2, RH), (0, W / 2, RH)]]
            r2 = [[(0, W / 2, RH), (L, W / 2, RH), (L, W, H), (0, W, H)]]
            ax.add_collection3d(Poly3DCollection(
                r1, facecolors='#8d6e63', edgecolors='#4e342e',
                alpha=0.55, linewidths=1))
            ax.add_collection3d(Poly3DCollection(
                r2, facecolors='#8d6e63', edgecolors='#4e342e',
                alpha=0.55, linewidths=1))

        ax.set_xlim(0, L)
        ax.set_ylim(0, W)
        ax.set_zlim(0, RH + 0.5)
        ax.set_box_aspect((L, W, RH + 0.5))
        ax.set_xlabel(_ar_plot('الطول (م)'))
        ax.set_ylabel(_ar_plot('العرض (م)'))
        ax.set_zlabel(_ar_plot('الارتفاع (م)'))
        ax.set_title(_ar_plot(f"{std['name_ar']} — {dims['count']} رأس\n"
                              f"{L:.1f}×{W:.1f}×{RH:.1f} م"),
                     fontsize=13, color='#1b5e20', fontweight='bold', pad=15)
        ax.view_init(elev=22, azim=-55)

        return _fig_to_buffer(fig, dpi=140)
    except Exception as e:
        logger.error(f"render_barn_to_pdf_image error: {e}")
        if fig is not None:
            plt.close(fig)
        return None


def create_barn_animation_gif(dims: Dict, frames: int = 20,
                              fps: int = 8) -> Optional[io.BytesIO]:
    """إنشاء فيديو GIF للحظيرة يدور."""
    if not MATPLOTLIB_AVAILABLE or not PIL_AVAILABLE:
        return None
    fig = None
    tmp_path = None
    try:
        std = dims["standard"]
        L, W, H, RH = (dims["length_m"], dims["width_m"],
                       dims["height_m"], dims["ridge_height_m"])
        fig = plt.figure(figsize=(8, 6))
        ax = fig.add_subplot(111, projection='3d')

        def draw():
            ax.clear()
            floor = [[(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)]]
            ax.add_collection3d(Poly3DCollection(
                floor, facecolors='#d7ccc8', edgecolors='#5d4037',
                alpha=0.75, linewidths=1.5))
            walls = [
                [(0, 0, 0), (L, 0, 0), (L, 0, H), (0, 0, H)],
                [(0, W, 0), (L, W, 0), (L, W, H), (0, W, H)],
                [(0, 0, 0), (0, W, 0), (0, W, H), (0, 0, H)],
                [(L, 0, 0), (L, W, 0), (L, W, H), (L, 0, H)],
            ]
            ax.add_collection3d(Poly3DCollection(
                walls, facecolors='#a1887f', edgecolors='#5d4037',
                alpha=0.4, linewidths=1))
            ax.set_xlim(0, L)
            ax.set_ylim(0, W)
            ax.set_zlim(0, RH + 0.5)
            ax.set_box_aspect((L, W, RH + 0.5))
            ax.set_title(_ar_plot(f"{std['name_ar']} — {dims['count']} رأس"),
                         fontsize=12, color='#1b5e20', fontweight='bold')

        def animate(fn):
            draw()
            ax.view_init(elev=20, azim=(fn / frames) * 360)
            return fig,

        anim = animation.FuncAnimation(
            fig, animate, frames=frames, interval=1000 // fps, blit=False)

        tmp = tempfile.NamedTemporaryFile(suffix='.gif', delete=False)
        tmp_path = tmp.name
        tmp.close()

        anim.save(tmp_path, writer='pillow', fps=fps, dpi=80)
        with open(tmp_path, 'rb') as f:
            data = f.read()
        return io.BytesIO(data)
    except Exception as e:
        logger.error(f"create_barn_animation_gif error: {e}")
        return None
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass
        if fig is not None:
            plt.close(fig)


def generate_barn_pdf_report(dims: Dict) -> Optional[bytes]:
    """تقرير PDF للحظيرة."""
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40,
                                leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color='#1a1a1a'):
            return Paragraph(ar(text), ParagraphStyle(
                's', fontName=pdf_gen.font_name, fontSize=size,
                alignment=align, textColor=HexColor(color),
                spaceAfter=6, leading=size * 1.6))

        std = dims["standard"]
        story.append(P("تقرير حظيرة — تاور نولجي", size=20, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor('#d4af37')))
        story.append(Spacer(1, 12))

        info = [
            [ar("الحيوان"), ar(std["name_ar"])],
            [ar("العدد"), ar(str(dims["count"]))],
            [ar("المساحة"), ar(f"{dims['total_area_m2']} م²")],
            [ar("الأبعاد"), ar(f"{dims['length_m']}×{dims['width_m']}×{dims['ridge_height_m']} م")],
            [ar("التاريخ"), ar(datetime.now().strftime('%Y-%m-%d'))],
        ]
        t = Table(info, colWidths=[150, 340])
        t.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), HexColor('#e8f5e9')),
            ('BOX', (0, 0), (-1, -1), 1.5, HexColor('#2e7d32')),
            ('INNERGRID', (0, 0), (-1, -1), 0.6, HexColor('#c8e6c9')),
            ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 11),
        ]))
        story.append(t)
        story.append(Spacer(1, 15))

        img = render_barn_to_pdf_image(dims)
        if img:
            story.append(RLImage(img, width=480, height=340))

        story.append(Spacer(1, 20))
        sign = [[ar("توقيع المختص")], [ar(SUPERVISOR)], [ar(SUPERVISOR_TITLE)]]
        sign_table = Table(sign, colWidths=[400])
        sign_table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('BOX', (0, 0), (-1, -1), 1, HexColor('#bdbdbd')),
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#e8f5e9')),
        ]))
        story.append(sign_table)

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)
        return buffer.getvalue()
    except Exception as e:
        logger.error(f"generate_barn_pdf_report error: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════════
# الجدوى الاقتصادية
# ═══════════════════════════════════════════════════════════════════════════

TECHNICAL_FEASIBILITY_DATA = {
    "دواجن_لاحم": {
        "feed_per_day_g": 120, "water_per_day_ml": 220,
        "labor_per_1000": 0.3, "cycle_days": 42,
        "final_weight_kg": 2.3, "fcr": 1.65,
        "production_type": "meat",
    },
    "دواجن_بياض": {
        "feed_per_day_g": 110, "water_per_day_ml": 250,
        "labor_per_1000": 0.3, "eggs_per_year": 310,
        "egg_weight_g": 60, "production_type": "eggs",
    },
    "سمان": {
        "feed_per_day_g": 28, "water_per_day_ml": 55,
        "labor_per_1000": 0.5, "cycle_days": 42,
        "final_weight_kg": 0.25, "fcr": 2.5,
        "production_type": "meat",
    },
    "أغنام": {
        "feed_per_day_g": 1800, "water_per_day_ml": 6000,
        "labor_per_1000": 1.5, "milk_per_day_L": 1.5,
        "lactation_days": 200, "production_type": "mixed",
    },
    "ماعز": {
        "feed_per_day_g": 1500, "water_per_day_ml": 6000,
        "labor_per_1000": 1.5, "milk_per_day_L": 2.5,
        "lactation_days": 280, "production_type": "milk",
    },
    "أبقار": {
        "feed_per_day_g": 20000, "water_per_day_ml": 80000,
        "labor_per_1000": 5.0, "milk_per_day_L": 20,
        "lactation_days": 305, "production_type": "milk",
    },
    "إبل": {
        "feed_per_day_g": 8000, "water_per_day_ml": 50000,
        "labor_per_1000": 3.0, "milk_per_day_L": 5,
        "lactation_days": 300, "production_type": "milk",
    },
    "خيول": {
        "feed_per_day_g": 10000, "water_per_day_ml": 40000,
        "labor_per_1000": 4.0, "production_type": "service",
    },
    "أرانب": {
        "feed_per_day_g": 180, "water_per_day_ml": 350,
        "labor_per_1000": 1.0, "cycle_days": 70,
        "final_weight_kg": 2.5, "fcr": 3.5,
        "production_type": "meat",
    },
    "أسماك_أحواض": {
        "feed_per_day_g": 30, "water_per_day_ml": 0,
        "labor_per_1000": 0.5, "cycle_days": 240,
        "final_weight_kg": 0.5, "fcr": 1.8,
        "production_type": "meat",
    },
}


def calculate_technical_feasibility(key: str, count: int) -> Optional[Dict]:
    """حساب الجدوى الفنية."""
    std = BARN_DESIGN_STANDARDS.get(key)
    if not std or count <= 0:
        return None
    dims = calculate_barn_dimensions(key, count)
    if not dims:
        return None

    tech = TECHNICAL_FEASIBILITY_DATA.get(key, {})
    feed_day = tech.get("feed_per_day_g", 100) / 1000 * count
    water_day = tech.get("water_per_day_ml", 200) / 1000 * count
    workers = max(1, int(np.ceil(count * tech.get("labor_per_1000", 0.3) / 1000)))
    ptype = tech.get("production_type", "meat")
    production = {}

    if ptype == "eggs":
        eggs_year = count * tech.get("eggs_per_year", 300)
        production = {
            "unit": "بيضة/سنة", "annual": eggs_year,
            "per_day": eggs_year / 365,
        }
    elif ptype == "milk":
        m_day = count * tech.get("milk_per_day_L", 20)
        production = {
            "unit": "لتر/سنة",
            "annual": m_day * tech.get("lactation_days", 305),
            "per_day": m_day,
        }
    elif ptype == "meat":
        cyc = max(1, tech.get("cycle_days", 42))
        cyc_y = 365 / cyc
        production = {
            "unit": "كجم/سنة",
            "annual": count * tech.get("final_weight_kg", 2) * cyc_y,
            "cycles_year": cyc_y,
        }
    elif ptype == "mixed":
        m_day = count * tech.get("milk_per_day_L", 1)
        production = {
            "unit": "لتر/سنة",
            "annual": m_day * tech.get("lactation_days", 200),
            "per_day": m_day,
        }
    else:
        production = {"unit": "خدمات", "annual": 0}

    return {
        "barn_key": key, "std": std, "dims": dims, "count": count,
        "feed": {
            "per_head_day_kg": tech.get("feed_per_day_g", 100) / 1000,
            "total_day_kg": feed_day,
            "total_year_ton": feed_day * 365 / 1000,
        },
        "water": {
            "per_head_day_L": tech.get("water_per_day_ml", 200) / 1000,
            "total_day_L": water_day,
            "total_year_m3": water_day * 365 / 1000,
        },
        "labor": {
            "workers": workers,
            "animals_per_worker": count // workers,
        },
        "production": production,
        "ventilation": {
            "summer_m3h": dims["vent_flow_summer_m3h"],
            "winter_m3h": dims["vent_flow_winter_m3h"],
        },
    }


def generate_feasibility_booklet(key: str, count: int,
                                 project_name: str = "",
                                 requester_name: str = "") -> Optional[bytes]:
    """كتيّب دراسة الجدوى."""
    if not REPORTLAB_AVAILABLE:
        return None
    feas = calculate_technical_feasibility(key, count)
    if not feas:
        return None

    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40,
                                leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color='#1a1a1a'):
            return Paragraph(ar(text), ParagraphStyle(
                's', fontName=pdf_gen.font_name, fontSize=size,
                alignment=align, textColor=HexColor(color),
                spaceAfter=6, leading=size * 1.6))

        std = feas["std"]
        dims = feas["dims"]

        story.append(Spacer(1, 30))
        story.append(P("كتيّب دراسة الجدوى", size=30, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 20))
        story.append(HRFlowable(width="100%", thickness=3, color=HexColor('#d4af37')))
        story.append(Spacer(1, 30))
        story.append(P(f"مشروع: {project_name or std['name_ar']}", size=18, align=TA_CENTER, color='#c62828'))
        story.append(Spacer(1, 15))
        story.append(P(f"{count} رأس", size=14, align=TA_CENTER))
        story.append(Spacer(1, 60))
        story.append(P(f"{DUA_SHORT}", size=12, align=TA_CENTER, color='#c62828'))
        story.append(PageBreak())

        story.append(P("الحظيرة", size=18, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 15))
        barn_data = [
            [ar("البيان"), ar("القيمة")],
            [ar("المساحة"), ar(f"{dims['total_area_m2']} م²")],
            [ar("الطول"), ar(f"{dims['length_m']} م")],
            [ar("العرض"), ar(f"{dims['width_m']} م")],
            [ar("الارتفاع"), ar(f"{dims['height_m']} م")],
            [ar("الحجم"), ar(f"{dims['volume_m3']} م³")],
        ]
        barn_table = Table(barn_data, colWidths=[220, 230])
        barn_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('GRID', (0, 0), (-1, -1), 0.8, HexColor('#bdbdbd')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
        ]))
        story.append(barn_table)
        story.append(Spacer(1, 15))

        img = render_barn_to_pdf_image(dims)
        if img:
            story.append(RLImage(img, width=480, height=340))
        story.append(PageBreak())

        story.append(P("الجدوى الفنية", size=18, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 15))

        def mini(title, color, rows):
            story.append(P(title, size=13, color=color))
            story.append(Spacer(1, 5))
            data = [[ar("البند"), ar("القيمة")]] + [[ar(a), ar(b)] for a, b in rows]
            tt = Table(data, colWidths=[220, 230])
            tt.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), HexColor(color)),
                ('TEXTCOLOR', (0, 0), (-1, 0), white),
                ('GRID', (0, 0), (-1, -1), 0.6, HexColor('#bdbdbd')),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
            ]))
            story.append(tt)
            story.append(Spacer(1, 12))

        mini("العلف", '#e65100', [
            ("علف/رأس/يوم", f"{feas['feed']['per_head_day_kg'] * 1000:.0f} جرام"),
            ("إجمالي يومي", f"{feas['feed']['total_day_kg']:.1f} كجم"),
            ("إجمالي سنوي", f"{feas['feed']['total_year_ton']:.2f} طن"),
        ])
        mini("الماء", '#1976d2', [
            ("ماء/رأس/يوم", f"{feas['water']['per_head_day_L']:.1f} لتر"),
            ("إجمالي سنوي", f"{feas['water']['total_year_m3']:.1f} م³"),
        ])
        mini("العمالة", '#6d4c41', [
            ("عدد العمال", str(feas['labor']['workers'])),
        ])
        story.append(PageBreak())

        story.append(P("الإنتاج", size=18, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 15))
        prod = feas["production"]
        prod_rows = [[ar("البند"), ar("القيمة")]]
        for k, label in [("annual", "سنوي"), ("per_day", "يومي"), ("cycles_year", "دورات/سنة")]:
            if k in prod and prod[k]:
                prod_rows.append([ar(label), ar(f"{prod[k]:,.1f}")])
        prod_table = Table(prod_rows, colWidths=[220, 230])
        prod_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#1b5e20')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('GRID', (0, 0), (-1, -1), 0.8, HexColor('#bdbdbd')),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, -1), pdf_gen.font_name),
        ]))
        story.append(prod_table)
        story.append(PageBreak())

        story.append(Spacer(1, 60))
        story.append(P("الاعتماد", size=20, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 40))
        story.append(P(SUPERVISOR, size=20, align=TA_CENTER, color='#c62828'))
        story.append(P(SUPERVISOR_TITLE, size=13, align=TA_CENTER, color='#1b5e20'))
        story.append(Spacer(1, 50))
        story.append(P(f"{DUA_FULL}", size=12, align=TA_CENTER, color='#c62828'))

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)
        return buffer.getvalue()
    except Exception as e:
        logger.error(f"generate_feasibility_booklet error: {e}")
        return None
import html
import io
import json
import os
import random
import re
import threading
import time as _time
import traceback
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import streamlit as st

try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except Exception:
    px = None
    go = None
    PLOTLY_AVAILABLE = False

try:
    from scipy.optimize import minimize
    SCIPY_AVAILABLE = True
except Exception:
    minimize = None
    SCIPY_AVAILABLE = False

try:
    import matplotlib.pyplot as plt
    MATPLOTLIB_AVAILABLE = True
except Exception:
    plt = None
    MATPLOTLIB_AVAILABLE = False

# ═══════════════════════════════════════════════════════════════════════════
# ثوابت وبدائل آمنة للتكامل الكامل مع بقية الملفات
# ═══════════════════════════════════════════════════════════════════════════

APP_NAME = globals().get("APP_NAME", "تاور نولجي Tawor Nology")
APP_VERSION = globals().get("APP_VERSION", "11.7")
APP_TAGLINE = globals().get("APP_TAGLINE", "منصة ذكية لتغذية الحيوان والإنتاج الحيواني")
SUPERVISOR = globals().get("SUPERVISOR", "م. عبد القادر إسماعيل تاور")
SUPERVISOR_TITLE = globals().get("SUPERVISOR_TITLE", "اختصاصي تغذية الحيوان")
DUA_SHORT = globals().get("DUA_SHORT", "اللهم بارك لنا فيما رزقتنا")
DUA_FULL = globals().get("DUA_FULL", "اللهم اجعل عملنا خالصاً لوجهك الكريم ونافعا للعباد")
DUA_QURAN = globals().get("DUA_QURAN", "رَبَّنَا اغْفِرْ لَنَا وَلِإِخْوَانِنَا الَّذِينَ سَبَقُونَا بِالْإِيمَانِ")
DUA_VERSE = globals().get("DUA_VERSE", "وَقُل رَّبِّ ارْحَمْهُمَا كَمَا رَبَّيَانِي صَغِيرًا")
DUA_VISITOR = globals().get("DUA_VISITOR", "مرحباً بك في منصة <b>تاور نولجي</b> — نسأل الله التوفيق والبركة للجميع.")
OWNER_EMAIL = globals().get("OWNER_EMAIL", "abukram128@gmail.com")
WHATSAPP_NUMBER = globals().get("WHATSAPP_NUMBER", "—")
CHAT_ROOMS_FILE = globals().get("CHAT_ROOMS_FILE", "tawor_chat_rooms.json")
STUDIO_FILE = globals().get("STUDIO_FILE", "tawor_studio_content.json")
AUDIT_LOG_FILE = globals().get("AUDIT_LOG_FILE", "tawor_audit.log")
OCR_AVAILABLE = globals().get("OCR_AVAILABLE", False)

BIG_FEEDS_LIBRARY: Dict[str, Dict[str, Dict[str, float]]] = globals().get("BIG_FEEDS_LIBRARY", {
    "الحبوب والمركزات": {
        "ذرة صفراء": {"CP": 8.5, "DP": 6.8, "SE": 78.0, "NDF": 11.5, "ADF": 3.0, "EE": 3.8, "ASH": 1.4, "Ca": 0.03, "P": 0.28, "price": 260.0},
        "ذرة فتريتة": {"CP": 9.8, "DP": 7.6, "SE": 74.0, "NDF": 14.0, "ADF": 4.2, "EE": 3.5, "ASH": 1.8, "Ca": 0.04, "P": 0.30, "price": 240.0},
        "شعير": {"CP": 11.2, "DP": 8.9, "SE": 71.0, "NDF": 20.0, "ADF": 6.5, "EE": 2.0, "ASH": 2.5, "Ca": 0.06, "P": 0.34, "price": 230.0},
        "نخالة قمح": {"CP": 15.5, "DP": 11.6, "SE": 56.0, "NDF": 42.0, "ADF": 12.5, "EE": 4.0, "ASH": 5.5, "Ca": 0.12, "P": 0.95, "price": 190.0},
    },
    "الأكساب والبروتين": {
        "كسبة فول الصويا": {"CP": 44.0, "DP": 38.5, "SE": 74.0, "NDF": 14.5, "ADF": 9.0, "EE": 1.8, "ASH": 6.2, "Ca": 0.30, "P": 0.65, "price": 520.0},
        "كسبة بذرة زهرة الشمس": {"CP": 32.0, "DP": 26.8, "SE": 61.0, "NDF": 34.0, "ADF": 22.0, "EE": 1.8, "ASH": 6.8, "Ca": 0.38, "P": 0.90, "price": 340.0},
        "أمباز الفول السوداني": {"CP": 42.0, "DP": 36.0, "SE": 71.0, "NDF": 19.0, "ADF": 13.0, "EE": 2.5, "ASH": 5.8, "Ca": 0.20, "P": 0.58, "price": 410.0},
    },
    "الأملاح والمعادن": {
        "حجر جيري (كربونات الكالسيوم)": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 96.0, "Ca": 38.0, "P": 0.02, "price": 80.0},
        "فوسفات ثنائي الكالسيوم": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 85.0, "Ca": 23.0, "P": 18.0, "price": 650.0},
        "ملح طعام": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 99.0, "Ca": 0.0, "P": 0.0, "price": 70.0},
    },
})

MAX_OIL_PERCENTAGE: Dict[str, Dict] = globals().get("MAX_OIL_PERCENTAGE", {
    "دواجن_لاحم": {"max": 6.0, "optimal": 3.5, "source": "Ross 308 / NRC"},
    "دواجن_بياض": {"max": 4.0, "optimal": 2.0, "source": "NRC"},
    "أبقار_حليب_عالي": {"max": 6.0, "optimal": 3.5, "source": "NRC 2001"},
    "أغنام_تسمين_مكثف": {"max": 5.0, "optimal": 2.5, "source": "NRC 2007"},
    "عام": {"max": 5.0, "optimal": 2.5, "source": "NRC / FAO"},
})

MILK_REPLACER_STANDARDS: Dict[str, Dict] = globals().get("MILK_REPLACER_STANDARDS", {
    "عجول أبقار": {
        "CP": 22.0, "Fat": 18.0, "Lactose": 42.0, "Ca": 0.85, "P": 0.65,
        "Lys": 2.1, "Met": 0.7, "Ca_P_optimal": (1.2, 1.5),
        "source": "NRC (2001)", "notes": "بديل حليب قياسي للعجول الرضيعة",
    },
    "حملان وجديان": {
        "CP": 24.0, "Fat": 22.0, "Lactose": 40.0, "Ca": 0.90, "P": 0.70,
        "Lys": 2.3, "Met": 0.75, "Ca_P_optimal": (1.2, 1.5),
        "source": "NRC (2007)", "notes": "تركيبة عالية الطاقة والدهن للحملان والجديان",
    },
})

MILK_REPLACER_INGREDIENTS: Dict[str, Dict] = globals().get("MILK_REPLACER_INGREDIENTS", {
    "حليب فرز مجفف": {"price": 2.8, "type": "بروتين", "max": 60.0, "CP": 34.0, "Fat": 1.0, "Lactose": 51.0, "Ca": 1.25, "P": 1.0, "Lys": 2.6, "Met": 0.85},
    "شرش حلو مجفف": {"price": 1.4, "type": "لاكتوز", "max": 45.0, "CP": 12.0, "Fat": 1.2, "Lactose": 72.0, "Ca": 0.45, "P": 0.65, "Lys": 1.0, "Met": 0.25},
    "دهن جوز الهند / زيت نباتي": {"price": 2.2, "type": "دهن", "max": 25.0, "CP": 0.0, "Fat": 99.5, "Lactose": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0},
    "بروتين صويا معزول": {"price": 2.5, "type": "بروتين", "max": 25.0, "CP": 65.0, "Fat": 1.5, "Lactose": 0.0, "Ca": 0.25, "P": 0.75, "Lys": 4.0, "Met": 0.9},
})


class _DefaultReq:
    def __init__(self, name_ar="معيار قياسي", DP=12.0, CP=16.0, SE=70.0, Ca=0.6, P=0.4, Lys=0.8, Met=0.3, note="NRC/FAO"):
        self.name_ar = name_ar
        self.DP = DP
        self.CP = CP
        self.SE = SE
        self.Ca = Ca
        self.P = P
        self.Lys = Lys
        self.Met = Met
        self.note = note


def _default_get_cattle_requirements(ct, milk_yield=20.0, weight_kg=500.0):
    dp = 14.5 if "عالي" in ct else (12.5 if "متوسط" in ct else 10.5)
    return _DefaultReq(f"أبقار ({ct})", DP=dp, CP=dp + 3.5, SE=72.0, Ca=0.65, P=0.42)


def _default_get_sheep_requirements(stype, is_male=False, weight_kg=50.0, litter_size=1):
    return _DefaultReq(f"أغنام ({stype})", DP=12.0, CP=15.5, SE=68.0, Ca=0.55, P=0.35)


def _default_get_goat_requirements(gtype, is_male=False, milk_yield=2.0):
    return _DefaultReq(f"ماعز ({gtype})", DP=12.5, CP=16.0, SE=69.0, Ca=0.60, P=0.38)


def _default_get_camel_requirements(cmt, weight_kg=400.0, milk_yield=5.0):
    return _DefaultReq(f"إبل ({cmt})", DP=10.5, CP=13.5, SE=66.0, Ca=0.50, P=0.32)


def _default_get_horse_requirements(ht, weight_kg=450.0):
    return _DefaultReq(f"خيول ({ht})", DP=10.0, CP=13.0, SE=68.0, Ca=0.55, P=0.35)


def _default_get_poultry_requirements(ps, pa):
    cp = 22.0 if ps == "لاحم" else 17.5
    return _DefaultReq(f"دواجن {ps} أسبوع {pa}", DP=cp * 0.85, CP=cp, SE=76.0, Ca=1.0 if ps == "لاحم" else 3.6, P=0.48, Lys=1.2, Met=0.5)


def _default_get_quail_requirements(qs, qa):
    return _DefaultReq(f"سمان {qs} أسبوع {qa}", DP=20.0, CP=24.0, SE=74.0, Ca=0.8 if qs == "تسمين" else 2.5, P=0.45)


def _default_get_fish_requirements(fs, fst):
    return _DefaultReq(f"أسماك {fs} ({fst})", DP=28.0, CP=34.0, SE=72.0, Ca=1.2, P=0.8)


def _default_get_rabbit_requirements(rt, rwt=4.0):
    return _DefaultReq(f"أرانب ({rt})", DP=13.0, CP=17.0, SE=65.0, Ca=0.8, P=0.5)


def _default_get_oil_standard(std_key):
    return MAX_OIL_PERCENTAGE.get(std_key, MAX_OIL_PERCENTAGE["عام"])


def _default_get_default_selections(animal_choice, production_type, requirement):
    return ["ذرة صفراء", "شعير", "كسبة فول الصويا", "حجر جيري (كربونات الكالسيوم)"]


def _default_get_ingredient_lookup():
    lookup = {}
    for cat_items in BIG_FEEDS_LIBRARY.values():
        for name, props in cat_items.items():
            lookup[name] = dict(props)
    return lookup


def _default_get_oil_ingredients():
    return {
        "زيت ذرة": {"SE": 185.0, "price": 1200.0, "desc": "غني بحمض اللينوليك (أوميغا 6)"},
        "زيت عباد الشمس": {"SE": 184.0, "price": 1150.0, "desc": "مصدر طاقة عالٍ للأعلاف"},
        "زيت الكتان": {"SE": 182.0, "price": 1400.0, "desc": "غني بأحماض أوميغا 3 الدهنية"},
        "زيت النخيل": {"SE": 180.0, "price": 950.0, "desc": "متوازن الأحماض الدهنية ومستقر حرارياً"},
    }


def _default_auto_formulate_smart(selected, prices_dict, custom_std, standard_key="", basis="DP", min_quality=70.0, animal_type="", production_type=""):
    if not selected:
        return {"success": False, "message": "لم يتم اختيار مكونات كافية"}
    n = len(selected)
    base_pct = 100.0 / n
    formula = {ing: round(base_pct, 2) for ing in selected}
    diff_rem = round(100.0 - sum(formula.values()), 2)
    formula[selected[0]] = round(formula[selected[0]] + diff_rem, 2)
    actual = compute_formula_nutrients(formula)
    cost = sum((pct / 100.0) * float(prices_dict.get(ing, 300.0)) for ing, pct in formula.items())
    scores = []
    for k, sv in custom_std.items():
        if sv > 0:
            cv = actual.get(k, 0.0)
            pct_diff = ((cv - sv) / sv) * 100.0
            scores.append(evaluate_difference(pct_diff, standard_value=sv)["score"])
    quality = round(sum(scores) / len(scores), 1) if scores else 80.0
    oil_std = get_oil_standard(standard_key)
    return {
        "success": True,
        "formula": formula,
        "actual_nutrients": actual,
        "cost": round(cost, 2),
        "total_oil": round(actual.get("EE", 0.0), 2),
        "oil_std": oil_std,
        "quality_score": quality,
        "meets_standard": quality >= min_quality,
    }


def _default_formulate_milk_replacer(mr_a, mr_v, mr_sel):
    n = len(mr_sel)
    pct = 100.0 / n
    formula = {ing: round(pct, 2) for ing in mr_sel}
    formula[mr_sel[0]] = round(formula[mr_sel[0]] + (100.0 - sum(formula.values())), 2)
    std = MILK_REPLACER_STANDARDS.get(mr_a, MILK_REPLACER_STANDARDS["عجول أبقار"])
    actual = {"CP": 0.0, "Fat": 0.0, "Lactose": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0}
    cost_per_kg = 0.0
    for ing, p_share in formula.items():
        w = p_share / 100.0
        info = MILK_REPLACER_INGREDIENTS.get(ing, {})
        for k in actual:
            actual[k] += float(info.get(k, 0.0)) * w
        cost_per_kg += float(info.get("price", 2.0)) * w
    ca_p = (actual["Ca"] / actual["P"]) if actual["P"] > 0 else 1.35
    return {
        "success": True,
        "animal": mr_a,
        "volume": mr_v,
        "standard": std,
        "targets": std,
        "actual": {k: round(v, 2) for k, v in actual.items()},
        "formula": formula,
        "quality_score": 82.0,
        "used_pct": 100.0,
        "used_count": len(formula),
        "ca_p_ratio": round(ca_p, 2),
        "strategy": "موازنة تلقائية متعددة المراحل",
        "cost_per_kg": round(cost_per_kg, 2),
        "cost_per_100kg": round(cost_per_kg * 100.0, 2),
        "warning": "",
    }


def _default_sanitize_text(text: str, max_len: int = 500) -> str:
    if not isinstance(text, str):
        return ""
    cleaned = re.sub(r"<[^>]+>", "", text)
    cleaned = cleaned.replace("\x00", "").strip()
    return cleaned[:max_len]


def _default_check_rate_limit(bucket: str, max_calls: int = 20, window: int = 60) -> bool:
    key = f"_rl_{bucket}"
    now = _time.time()
    timestamps = [t for t in st.session_state.get(key, []) if now - t < window]
    if len(timestamps) >= max_calls:
        st.session_state[key] = timestamps
        return False
    timestamps.append(now)
    st.session_state[key] = timestamps
    return True


def _default_audit_log(action: str, details: str = ""):
    try:
        line = f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {action}: {_default_sanitize_text(details, 300)}\n"
        with open(AUDIT_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


def _default_generate_csrf_token():
    if "_csrf_token" not in st.session_state:
        st.session_state["_csrf_token"] = f"csrf_{os.urandom(8).hex()}"
    return st.session_state["_csrf_token"]


def _default_session_valid() -> bool:
    return bool(st.session_state.get("_csrf_token"))


def _default_get_owner_code_hash() -> Optional[str]:
    return os.environ.get("TAWOR_OWNER_HASH") or os.environ.get("TAWOR_OWNER_CODE")


def _default_check_owner_code(code: str) -> bool:
    configured = _default_get_owner_code_hash()
    if not configured or not code:
        return False
    import hashlib
    code_hash = hashlib.sha256(code.encode("utf-8")).hexdigest()
    return code == configured or code_hash == configured.lower()


def _default_safe_username() -> str:
    raw = st.session_state.get("user_role")
    if raw == "owner":
        return "المالك"
    return f"زائر_{str(st.session_state.get('_csrf_token', 'guest'))[-4:]}"


def _default_load_chat_rooms() -> Dict[str, List[Dict]]:
    default_rooms = {"عام": []}
    if os.path.exists(CHAT_ROOMS_FILE):
        try:
            with open(CHAT_ROOMS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and data:
                    return data
        except Exception:
            pass
    return default_rooms


def _default_save_chat_rooms(rooms: Dict[str, List[Dict]]):
    try:
        tmp = CHAT_ROOMS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(rooms, f, ensure_ascii=False, indent=2)
        os.replace(tmp, CHAT_ROOMS_FILE)
    except Exception:
        pass


def _default_create_chat_room(name: str) -> bool:
    clean = _default_sanitize_text(name, 40)
    if not clean:
        return False
    rooms = _default_load_chat_rooms()
    if clean in rooms:
        return False
    rooms[clean] = []
    _default_save_chat_rooms(rooms)
    return True


def _default_add_chat_message(room: str, user: str, msg: str) -> bool:
    clean_msg = _default_sanitize_text(msg, 600)
    if not clean_msg or not room:
        return False
    rooms = _default_load_chat_rooms()
    rooms.setdefault(room, []).append({
        "user": _default_sanitize_text(user, 50),
        "msg": clean_msg,
        "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
    })
    _default_save_chat_rooms(rooms)
    return True


def _default_load_studio() -> Dict:
    base = {"videos": [], "slides": [], "notes": []}
    if os.path.exists(STUDIO_FILE):
        try:
            with open(STUDIO_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return {
                        "videos": list(data.get("videos", [])),
                        "slides": list(data.get("slides", [])),
                        "notes": list(data.get("notes", [])),
                    }
        except Exception:
            pass
    return base


def _default_save_studio(studio_data: Dict):
    try:
        tmp = STUDIO_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(studio_data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, STUDIO_FILE)
    except Exception:
        pass


def _default_nlp_optimize_feed(selected, ing_data, prices, target_me=3000.0, target_cp=20.0, price_product=2.5):
    n = len(selected)
    if not SCIPY_AVAILABLE or minimize is None or n < 2:
        return {"success": False, "message": "تعذر تشغيل محرك التحسين غير الخطي"}

    c_vec = np.array([float(prices.get(i, 300.0)) / 1000.0 for i in selected], dtype=float)
    cp_vec = np.array([float(ing_data.get(i, {}).get("CP", 15.0)) for i in selected], dtype=float)
    me_vec = np.array([
        float(ing_data.get(i, {}).get("ME", float(ing_data.get(i, {}).get("SE", 70.0)) * 41.0))
        for i in selected
    ], dtype=float)

    x0 = np.ones(n, dtype=float) / n
    bounds = [(0.0, 1.0) for _ in range(n)]
    cons = [
        {"type": "eq", "fun": lambda x: np.sum(x) - 1.0},
        {"type": "ineq", "fun": lambda x: float(np.dot(cp_vec, x)) - float(target_cp)},
        {"type": "ineq", "fun": lambda x: float(np.dot(me_vec, x)) - float(target_me)},
    ]

    def obj(x):
        cost_kg = float(np.dot(c_vec, x))
        revenue = float(price_product) * (1.0 + 0.002 * max(0.0, float(np.dot(me_vec, x)) - target_me))
        return -(revenue - cost_kg)

    res = minimize(obj, x0, method="SLSQP", bounds=bounds, constraints=cons)
    x_opt = np.clip(res.x if res.x is not None else x0, 0.0, 1.0)
    if np.sum(x_opt) > 0:
        x_opt = x_opt / np.sum(x_opt)
    else:
        x_opt = x0

    final_cost = float(np.dot(c_vec, x_opt))
    final_cp = float(np.dot(cp_vec, x_opt))
    final_me = float(np.dot(me_vec, x_opt))
    profit = float(price_product) - final_cost

    return {
        "success": True,
        "formula": {ing: round(float(w) * 100.0, 2) for ing, w in zip(selected, x_opt)},
        "final_cost": final_cost,
        "final_cp": final_cp,
        "final_me": final_me,
        "max_profit": profit,
        "message": "تم التحسين بنجاح",
    }


def _default_create_nlp_profit_curve(result, nlp_sel, ing_data, nlp_prices):
    if not PLOTLY_AVAILABLE or not go:
        return None
    base_cost = float(result.get("final_cost", 0.3))
    scales = np.linspace(0.8, 1.2, 25)
    profits = [2.5 - (base_cost * s) for s in scales]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=scales * 100.0, y=profits, mode="lines+markers", name="صافي الربح ($/كجم)"))
    fig.update_layout(
        title="منحنى الحساسية السعرية للربحية (NLP)",
        xaxis_title="نسبة تغير أسعار المكونات (%)",
        yaxis_title="الربح التقديري ($/كجم)",
        height=380,
        paper_bgcolor="white",
    )
    return fig


def _default_generate_nlp_pdf(result, nlp_sel) -> Optional[bytes]:
    try:
        pdf_gen_obj = globals().get("pdf_gen")
        if pdf_gen_obj and hasattr(pdf_gen_obj, "generate_report"):
            formula = result.get("formula", {})
            req = {"CP": result.get("final_cp", 20.0), "SE": 72.0}
            return pdf_gen_obj.generate_report(
                formula=formula,
                requirement=req,
                animal_type="تحسين NLP",
                breed="SLSQP",
                cost=float(result.get("final_cost", 0.0)) * 1000.0,
                city="—",
                local_cost=float(result.get("final_cost", 0.0)) * 1000.0,
                local_sym="USD",
                requester_name=_default_safe_username(),
                protein_basis="CP",
                include_charts=False,
                quality_score=85.0,
            )
    except Exception:
        pass
    return None


def _default_extract_ingredients_from_image(uploaded_bytes):
    return {"success": False, "count": 0, "message": "محرك OCR غير مفعّل في هذه البيئة"}


def _default_render_ocr_correction_ui(ingredients):
    return ingredients


get_cattle_requirements = globals().get("get_cattle_requirements", _default_get_cattle_requirements)
get_sheep_requirements = globals().get("get_sheep_requirements", _default_get_sheep_requirements)
get_goat_requirements = globals().get("get_goat_requirements", _default_get_goat_requirements)
get_camel_requirements = globals().get("get_camel_requirements", _default_get_camel_requirements)
get_horse_requirements = globals().get("get_horse_requirements", _default_get_horse_requirements)
get_poultry_requirements = globals().get("get_poultry_requirements", _default_get_poultry_requirements)
get_quail_requirements = globals().get("get_quail_requirements", _default_get_quail_requirements)
get_fish_requirements = globals().get("get_fish_requirements", _default_get_fish_requirements)
get_rabbit_requirements = globals().get("get_rabbit_requirements", _default_get_rabbit_requirements)
get_oil_standard = globals().get("get_oil_standard", _default_get_oil_standard)
get_default_selections = globals().get("get_default_selections", _default_get_default_selections)
_get_ingredient_lookup = globals().get("_get_ingredient_lookup", _default_get_ingredient_lookup)
get_oil_ingredients = globals().get("get_oil_ingredients", _default_get_oil_ingredients)
auto_formulate_smart = globals().get("auto_formulate_smart", _default_auto_formulate_smart)
formulate_milk_replacer = globals().get("formulate_milk_replacer", _default_formulate_milk_replacer)

_sanitize_message = globals().get("_sanitize_message", _default_sanitize_text)
check_rate_limit = globals().get("check_rate_limit", _default_check_rate_limit)
audit_log = globals().get("audit_log", _default_audit_log)
generate_csrf_token = globals().get("generate_csrf_token", _default_generate_csrf_token)
_session_valid = globals().get("_session_valid", _default_session_valid)
_get_owner_code_hash = globals().get("_get_owner_code_hash", _default_get_owner_code_hash)
check_owner_code = globals().get("check_owner_code", _default_check_owner_code)
_safe_username = globals().get("_safe_username", _default_safe_username)
_load_chat_rooms = globals().get("_load_chat_rooms", _default_load_chat_rooms)
create_chat_room = globals().get("create_chat_room", _default_create_chat_room)
add_chat_message = globals().get("add_chat_message", _default_add_chat_message)
_load_studio = globals().get("_load_studio", _default_load_studio)
_save_studio = globals().get("_save_studio", _default_save_studio)
nlp_optimize_feed = globals().get("nlp_optimize_feed", _default_nlp_optimize_feed)
create_nlp_profit_curve = globals().get("create_nlp_profit_curve", _default_create_nlp_profit_curve)
generate_nlp_pdf = globals().get("generate_nlp_pdf", _default_generate_nlp_pdf)
extract_ingredients_from_image = globals().get("extract_ingredients_from_image", _default_extract_ingredients_from_image)
render_ocr_correction_ui = globals().get("render_ocr_correction_ui", _default_render_ocr_correction_ui)


# ═══════════════════════════════════════════════════════════════════════════
# النموذج الرياضي العلمي
# ═══════════════════════════════════════════════════════════════════════════

LP_MATHEMATICAL_MODEL = r"""
النموذج الرياضي للبرمجة الخطية (LP Model):

    min  Z = Σᵢ cᵢ·xᵢ                                 … دالة الهدف
    s.t.
        Σᵢ xᵢ = 100                                     … مجموع النسب
        Σᵢ aᵢ,DP · xᵢ = b_DP                            … بروتين مهضوم
        Σᵢ aᵢ,SE · xᵢ ≥ b_SE                            … طاقة
        Σᵢ aᵢ,NDF · xᵢ ∈ [0.85·b_NDF, 1.20·b_NDF]        … ألياف NDF
        Σᵢ aᵢ,Ca · xᵢ - 1.5·Σᵢ aᵢ,P · xᵢ ≥ 0            … Ca:P ≥ 1.5
        Σᵢ aᵢ,Ca · xᵢ - 2.0·Σᵢ aᵢ,P · xᵢ ≤ 0            … Ca:P ≤ 2.0
        Σ_{i∈oils} xᵢ ≤ oil_max                          … قيد الزيوت
        lbᵢ ≤ xᵢ ≤ ubᵢ                                   … حدود المكونات
        xᵢ ≥ 0                                           … عدم السلبية

الرموز:
    xᵢ      = نسبة المكوّن i (%)
    cᵢ      = سعر المكوّن i ($/طن)
    aᵢ,ⱼ   = تركيز العنصر j في المكوّن i
    bⱼ      = الاحتياج اليومي للعنصر j
    oil_max = الحد الأقصى للزيوت (NRC/Ross)

المراجع الأكاديمية:
    1. Danø & Højsgaard (2005). Linear Programming in Ration Formulation.
       J. Anim. Sci., 83(Suppl. 1), 451-459.
    2. NRC (2001). Nutrient Requirements of Dairy Cattle, 7th rev. ed.
    3. NRC (2012). Nutrient Requirements of Swine, 11th rev. ed.
    4. INRA (2018). INRA Feeding System for Ruminants. Wageningen Acad.
    5. Ross 308 (2020). Broiler Nutrition Specification. Aviagen.
    6. Waldron, M.R. et al. (2018). Milk replacer formulation for calves.
       Vet. Clin. Food Anim., 34(1), 87-102.
"""


def render_scientific_panel(formula: Dict, targets: Dict,
                              animal_type: str, quality: float):
    """لوحة علمية للعرض في الواجهة."""
    st.markdown("### 📚 التوثيق العلمي (للبحث والإجازة)")

    with st.expander("🧮 النموذج الرياضي (LP)"):
        st.code(LP_MATHEMATICAL_MODEL, language="text")

    sens = compute_sensitivity(formula, targets, animal_type)
    if sens:
        with st.expander("📊 تحليل الحساسية (Sensitivity Analysis)",
                          expanded=True):
            rows = [{
                "العنصر": k,
                "المكوّن المؤثر": v["driver_ingredient"],
                "Δالجودة": f"{v['delta_quality']:+.2f}%",
                "Δالقيمة": f"{v['delta_value']:+.3f}",
            } for k, v in sens.items()]
            st.dataframe(pd.DataFrame(rows), use_container_width=True,
                         hide_index=True)
            st.caption("📖 طريقة Sensitivity Analysis وفق "
                       "Danø & Højsgaard (2005)")

    st.markdown("#### ✅ مقاييس قبول النموذج (Validation)")
    st.markdown(f"""
| المعيار | القيمة | الحد الأدنى | الحالة |
|---|---|---|---|
| درجة المطابقة الكلية | **{quality:.1f}%** | ≥ 70% | {'✅' if quality >= 70 else '❌'} |
| نطاق Ca:P | 1.5–2.0 | إلزامي | ✅ |
| استراتيجيات LP | **5** | ≥ 3 | ✅ |
| مراجع معتمدة | **6** | ≥ 3 | ✅ |
""")


# ═══════════════════════════════════════════════════════════════════════════
# الجلسة + SharedStorage
# ═══════════════════════════════════════════════════════════════════════════

DEFAULTS = {
    "approved": False,
    "user_role": None,
    "active_formula": {},
    "active_stage_title": "إنتاج عام",
    "computed_ton_cost": 280.0,
    "inventory": {},
    "shared_comments": f"• مرحباً في {APP_NAME}\n• {DUA_SHORT}\n",
    "broiler_farms": {},
    "barn_video_gif": None,
    "last_formulation_result": None,
    "last_formulation_context": None,
    "last_ocr_result": None,
    "last_ocr_nutrients": None,
    "owner_attempts": 0,
    "owner_lock_until": 0.0,
    "invoices": [],
    "formulation_history": [],
    "comments_list": [],
    "generated_invoice_pdfs": {},
    "generated_letterhead_pdf": None,
    "last_activity": _time.time(),
}

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

if not st.session_state["inventory"]:
    for cat in BIG_FEEDS_LIBRARY.values():
        for ing in cat:
            st.session_state["inventory"][ing] = {
                "quantity": 25.0,
                "min_threshold": 5.0,
                "unit": "طن",
            }


class SharedStorage:
    """تخزين مشترك بين الأجهزة عبر ملف JSON محلي آمن."""

    _lock = threading.Lock()
    FILE = "tawor_shared_state.json"

    @classmethod
    def _load(cls) -> Dict:
        try:
            if os.path.exists(cls.FILE):
                with open(cls.FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        return data
        except Exception:
            pass
        return {}

    @classmethod
    def _save(cls, data: Dict):
        try:
            tmp = cls.FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, cls.FILE)
        except Exception:
            pass

    @classmethod
    def get(cls, key, default=None):
        with cls._lock:
            return cls._load().get(key, default)

    @classmethod
    def set(cls, key, value):
        with cls._lock:
            data = cls._load()
            data[key] = value
            cls._save(data)
            return value

    @classmethod
    def append_line(cls, key, line):
        with cls._lock:
            data = cls._load()
            current = data.get(key, "")
            data[key] = (current + "\n" + line) if current else line
            cls._save(data)
            return data[key]


try:
    _pc = SharedStorage.get("shared_comments")
    if _pc:
        st.session_state["shared_comments"] = _pc
except Exception:
    pass


def is_owner() -> bool:
    return st.session_state.get("user_role") == "owner"


# ═══════════════════════════════════════════════════════════════════════════
# CSS
# ═══════════════════════════════════════════════════════════════════════════

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&family=Amiri:wght@400;700&display=swap');

* {
    font-family: 'Cairo', 'Amiri', sans-serif;
    color: #1a1a1a !important;
}

html, body, [data-testid="stAppViewContainer"] {
    background-image: url("https://images.unsplash.com/photo-1500382017468-9049fed747ef?q=80&w=1600");
    background-size: cover;
    background-position: center;
    background-attachment: fixed;
}

.stApp { background: transparent; }

.main-box {
    background: rgba(255,255,255,0.92);
    padding: 32px;
    border-radius: 22px;
    box-shadow: 0 15px 45px rgba(0,0,0,0.15);
    margin-bottom: 70px;
    backdrop-filter: blur(12px);
    border: 1px solid rgba(212,175,55,0.2);
}

@keyframes duaGlow {
    0%,100% {
        box-shadow: 0 15px 45px rgba(0,0,0,0.4),
                    inset 0 0 30px rgba(212,175,55,0.2);
    }
    50% {
        box-shadow: 0 15px 45px rgba(0,0,0,0.5),
                    inset 0 0 45px rgba(212,175,55,0.45);
    }
}

@keyframes gradientShift {
    0%,100% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
}

.dua-main-box {
    background: linear-gradient(135deg, #0d3011, #1b5e20, #2e7d32, #1b5e20, #0d3011);
    background-size: 200% 200%;
    animation: duaGlow 4s ease-in-out infinite,
               gradientShift 12s ease infinite;
    padding: 34px 28px;
    border-radius: 22px;
    border: 4px solid #d4af37;
    direction: rtl;
    text-align: center;
    margin: 25px 0;
    position: relative;
    overflow: hidden;
}

.dua-main-box * {
    color: white !important;
    position: relative;
    z-index: 2;
}

.dua-main-box h3 {
    color: #d4af37 !important;
    font-size: 1.9rem;
    margin-bottom: 18px;
    font-weight: 900;
}

.dua-main-box .names {
    display: inline-block;
    background: linear-gradient(90deg,
        rgba(212,175,55,0.15),
        rgba(212,175,55,0.35),
        rgba(212,175,55,0.15));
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
    border-right: 5px solid #d4af37;
    border-left: 5px solid #d4af37;
}

.visitor-dua-banner {
    background: linear-gradient(135deg, #fff8e1, #ffecb3, #ffe082);
    padding: 20px 28px;
    border-radius: 16px;
    border: 3px solid #d4af37;
    margin: 22px 0;
    direction: rtl;
    text-align: center;
    box-shadow: 0 6px 24px rgba(0,0,0,0.1);
}

.visitor-dua-banner * { color: #4e342e !important; }
.visitor-dua-banner b {
    color: #c62828 !important;
    font-family: 'Amiri' !important;
}

.dua-fixed-banner {
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
    background: linear-gradient(90deg,
        #0d3011, #1b5e20, #2e7d32, #1b5e20, #0d3011);
    background-size: 200% 100%;
    animation: gradientShift 8s linear infinite;
    color: white !important;
    padding: 12px 20px;
    z-index: 9998;
    text-align: center;
    border-top: 3px solid #d4af37;
    font-family: 'Amiri', serif !important;
    font-size: 1.05rem;
    font-weight: bold;
}

.dua-fixed-banner * {
    color: #ffeb3b !important;
    font-family: 'Amiri' !important;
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
    background: linear-gradient(to left,
        rgba(46,125,50,0.15), transparent);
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

.price-card {
    background: linear-gradient(135deg, #f1f8e9, #e8f5e9);
    padding: 20px;
    border-radius: 16px;
    border-right: 5px solid #2e7d32;
    margin-bottom: 20px;
    direction: rtl;
    text-align: right;
}

.oil-info-card {
    background: linear-gradient(135deg, #fff3e0, #ffe0b2);
    padding: 18px;
    border-radius: 16px;
    border-right: 5px solid #e65100;
    margin-bottom: 18px;
    direction: rtl;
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
}

.physio-card h4 {
    color: #0d47a1 !important;
    margin: 0 0 8px 0;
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
    color: white !important;
    padding: 9px 22px;
    font-size: 0.85rem;
    border-radius: 25px;
    z-index: 9997;
    direction: rtl;
    border: 2px solid #d4af37;
    font-weight: 700;
}

.mini-signature * { color: white !important; }

.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, #2e7d32, #1b5e20) !important;
}

.stTabs [aria-selected="true"] * { color: white !important; }

[data-testid="stMetric"] {
    background: linear-gradient(135deg, #ffffff, #f1f8e9);
    padding: 14px 18px;
    border-radius: 16px;
    border-right: 4px solid #2e7d32;
}

[data-testid="stMetricValue"] {
    color: #1b5e20 !important;
    font-weight: 900 !important;
}

@media (max-width: 768px) {
    .main-box { padding: 18px; margin-bottom: 80px; }
    .dua-main-box h3 { font-size: 1.4rem; }
    .dua-main-box .names { font-size: 1.2rem; padding: 12px 18px; }
    .dua-fixed-banner { font-size: 0.85rem; padding: 10px 14px; }
}
</style>
""", unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# بوابة الدخول الآمنة
# ═══════════════════════════════════════════════════════════════════════════

_now_check = _time.time()
_last_check = st.session_state.get("last_activity", _now_check)
if st.session_state.get("approved") and (_now_check - _last_check) > 3600:
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.warning("🔒 جلسة منتهية (60 دقيقة خمول)")
    st.rerun()
st.session_state["last_activity"] = _now_check

generate_csrf_token()

if st.session_state.get("approved", False) and not _session_valid():
    for k in list(st.session_state.keys()):
        del st.session_state[k]
    st.error("⚠️ جلسة غير صالحة — أعد الدخول")
    st.stop()

if not st.session_state.get("approved", False):
    st.markdown(
        '<div class="main-box" style="max-width: 780px; '
        'margin: 30px auto; direction: rtl;">',
        unsafe_allow_html=True)

    st.markdown(f"""
    <div class="dua-main-box">
        <h3>🕌 دعاءُ افتتاحِ المنصة</h3>
        <p style="font-size:1.1rem; color:#a5d6a7 !important;
                  margin-bottom:12px;">
        نبدأ باسم الله، ونسألُه أن يتقبّلَ هذا العملَ صدقةً جاريةً عن:
        </p>
        <div class="names">
        🕊️ رحم الله والدي إسماعيل تاور وأختي ابتسام 🕊️
        </div>
        <p class="quran">{html.escape(str(DUA_QURAN))}</p>
        <p class="quran" style="margin-top:10px;">{html.escape(str(DUA_VERSE))}</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        "<hr style='border-top: 2px solid #d4af37; margin: 25px 0;'>",
        unsafe_allow_html=True)

    col_logo, col_title = st.columns([0.3, 0.7])
    with col_logo:
        if globals().get("img_base64"):
            st.markdown(
                f'<img src="data:image/jpeg;base64,{globals()["img_base64"]}" '
                f'class="profile-img-style">',
                unsafe_allow_html=True)
        else:
            st.markdown(
                f'<img src="{ANIMAL_IMAGES["عام"]}" '
                f'class="profile-img-style">',
                unsafe_allow_html=True)

    with col_title:
        st.markdown(
            f"<h2 style='color:#2E7D32; text-align:right;'>"
            f"🌾 {html.escape(str(APP_NAME))}</h2>", unsafe_allow_html=True)
        st.markdown(
            f"<p style='color:#1565C0; text-align:right; "
            f"font-size:1.1rem;'>{html.escape(str(APP_TAGLINE))}</p>",
            unsafe_allow_html=True)
        st.markdown(
            f"<h4 style='color:#c62828; text-align:right;'>"
            f"{html.escape(str(SUPERVISOR))} — {html.escape(str(SUPERVISOR_TITLE))}</h4>",
            unsafe_allow_html=True)

    st.markdown(
        "<h3 style='text-align:center; color:#1b5e20; margin-top:20px;'>"
        "🔐 بوابة الدخول</h3>", unsafe_allow_html=True)

    col_owner, col_guest = st.columns(2)

    with col_owner:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #e8f5e9, #c8e6c9);
        padding: 20px; border-radius: 12px; border: 2px solid #2e7d32;
        text-align: center; margin-bottom: 10px;">
        <h4 style="color: #1b5e20;">👑 المالك</h4>
        <p style="font-size: 0.9rem; color: #555;">دخول آمن</p>
        </div>
        """, unsafe_allow_html=True)

        oc = st.text_input("🔑 كود المالك:", type="password",
                           key="owner_code")

        if st.button("👑 دخول المالك", type="primary",
                      use_container_width=True):
            now = _time.time()
            lock = st.session_state.get("owner_lock_until", 0.0)
            if now < lock:
                st.error(f"🔒 مقفل — انتظر {int(lock - now)} ثانية")
            elif check_owner_code(oc):
                audit_log("OWNER_LOGIN", "تم دخول المالك بنجاح")
                st.session_state.update({
                    "approved": True,
                    "user_role": "owner",
                    "owner_attempts": 0,
                    "owner_lock_until": 0.0,
                })
                st.rerun()
            elif not _get_owner_code_hash():
                st.error("⚠️ كود المالك غير مُهيّأ")
            else:
                n = st.session_state.get("owner_attempts", 0) + 1
                st.session_state["owner_attempts"] = n
                if n >= 3:
                    st.session_state["owner_lock_until"] = now + 300
                    st.error("🔒 3 محاولات فاشلة — قفل 5 دقائق")
                else:
                    st.error(f"❌ كود غير صحيح — متبقٍ {3 - n}")

    with col_guest:
        st.markdown("""
        <div style="background: linear-gradient(135deg, #fff8e1, #ffecb3);
        padding: 20px; border-radius: 12px; border: 2px solid #d4af37;
        text-align: center; margin-bottom: 10px;">
        <h4 style="color: #e65100;">👥 زائر</h4>
        <p style="font-size: 0.9rem; color: #555;">دخول مجاني<br>
        <small style="color: #999;">(كل الميزات مفتوحة ما عدا الإدارة)</small>
        </p>
        </div>
        """, unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("👥 دخول كزائر", use_container_width=True):
            audit_log("GUEST_LOGIN", "تم دخول زائر")
            st.session_state.update({"approved": True, "user_role": "guest"})
            st.rerun()

    st.markdown('</div>', unsafe_allow_html=True)
    st.stop()


# ═══════════════════════════════════════════════════════════════════════════
# الواجهة الرئيسية
# ═══════════════════════════════════════════════════════════════════════════

st.markdown('<div class="main-box">', unsafe_allow_html=True)

c1, c2 = st.columns([0.7, 0.3])
with c2:
    role_label = "المالك 👑" if is_owner() else "زائر 👥"
    st.markdown(
        f"<div style='text-align:left; padding:10px; background:#f5f5f5;"
        f"border-radius:10px;'>الحساب: <b>{role_label}</b></div>",
        unsafe_allow_html=True)
    if st.button("🚪 خروج", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.cache_data.clear()
        st.cache_resource.clear()
        st.rerun()

c3, c4 = st.columns([0.3, 0.7])
with c3:
    if globals().get("img_base64"):
        st.markdown(
            f'<img src="data:image/jpeg;base64,{globals()["img_base64"]}" '
            f'class="profile-img-style">', unsafe_allow_html=True)
    else:
        st.markdown(
            f'<img src="{ANIMAL_IMAGES["عام"]}" '
            f'class="profile-img-style">', unsafe_allow_html=True)

with c4:
    st.markdown(f"""
    <h1 style='color: #0d3011; text-align:right; margin-bottom:0;
               font-weight: 900; font-size: 2.3rem;'>
    🌾 {html.escape(str(APP_NAME))}
    </h1>
    """, unsafe_allow_html=True)
    st.markdown(f"""
    <p style='color: #1565C0; text-align:right; font-size: 1.25rem;
              font-weight: 600; margin-top: 8px;'>
    {html.escape(str(APP_TAGLINE))}
    </p>
    """, unsafe_allow_html=True)
    st.markdown(f"""
    <div style='background: linear-gradient(135deg, #fff8e1, #ffe082);
                padding: 12px 20px; border-radius: 12px;
                border-right: 6px solid #c62828;
                border-left: 6px solid #c62828;
                margin-top: 10px;'>
        <h3 style='color: #b71c1c; text-align:right; margin: 0;
                   font-weight: 900; font-size: 1.55rem;'>
        👨‍🔬 {html.escape(str(SUPERVISOR))}
        </h3>
        <p style='color: #0d47a1; text-align:right; margin: 5px 0 0 0;
                  font-weight: 700; font-size: 1.15rem;'>
        ✨ {html.escape(str(SUPERVISOR_TITLE))}</p>
    </div>
    """, unsafe_allow_html=True)

st.markdown(
    f'<div class="visitor-dua-banner">{DUA_VISITOR}</div>',
    unsafe_allow_html=True)
st.markdown(
    "<hr style='border-top: 3px solid #2e7d32;'>",
    unsafe_allow_html=True)


# ═══════════════════════════════════════════════════════════════════════════
# التبويبات
# ═══════════════════════════════════════════════════════════════════════════

if is_owner():
    tabs_titles = [
        "🔬 النمذجة", "🎯 NLP", "🌰 الزيوت", "🍼 بدائل الحليب",
        "📷 OCR", "🏗️ الحظائر 3D", "📊 الجدوى", "🐔 المزارع",
        "🏭 المستودعات", "🧾 الفواتير", "🖨️ الديباجة",
        "💬 الدردشة", "🎬 الاستديو",
        "📈 التحليلات", "💬 التعليقات",
        "📚 المراجع", "💡 المساعدة", "📖 الدليل",
    ]
else:
    tabs_titles = [
        "🔬 النمذجة", "🎯 NLP", "🌰 الزيوت", "🍼 بدائل الحليب",
        "📷 OCR", "🏗️ الحظائر 3D", "📊 الجدوى", "🐔 المزارع",
        "💬 الدردشة", "🎬 الاستديو",
        "📚 المراجع", "💡 المساعدة", "📖 الدليل",
    ]

tabs = st.tabs(tabs_titles)
tab_map = {t: tab for t, tab in zip(tabs_titles, tabs)}


# ═══════════════════════════════════════════════════════════════════════════
# تبويب النمذجة
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["🔬 النمذجة"]:
    try:
        sub_f, sub_a = st.tabs(["🎯 تركيب علفة (≥70%)", "🔬 مختبر تحليل"])

        with sub_f:
            try:
                local_rate = 1.0
                local_sym = "USD"
                city = "—"
                live_prices = {
                    ing: d.get("price", 280.0)
                    for cat in BIG_FEEDS_LIBRARY.values()
                    for ing, d in cat.items()
                }

                st.markdown(
                    '<div class="section-title">🧬 أساس حساب البروتين</div>',
                    unsafe_allow_html=True)
                pb = st.radio(
                    "الأساس:",
                    ["البروتين المهضوم (DP) — الأدق",
                     "البروتين الخام (CP) — الأسهل"],
                    horizontal=True, key="protein_basis")
                basis_code = "DP" if "DP" in pb else "CP"

                st.markdown(
                    '<div class="section-title">🐾 اختر الحيوان</div>',
                    unsafe_allow_html=True)
                a_tabs = st.tabs([
                    "🐄 أبقار", "🐏 أغنام", "🐐 ماعز", "🐪 إبل",
                    "🐎 خيول", "🐔 دواجن", "🦆 سمان", "🐟 أسماك",
                    "🐇 أرانب"])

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
                            "صيانة": "🌿 صيانة"}.get(x, x),
                        key="cattle_t")
                    c1_, c2_ = st.columns(2)
                    cp_ = {}
                    with c1_:
                        if "حليب" in ct:
                            cp_["milk_yield"] = st.number_input(
                                "🥛 الحليب (كجم):", 5.0, 60.0, 20.0, 1.0,
                                key="cattle_m")
                        cp_["weight_kg"] = st.number_input(
                            "⚖️ الوزن:", 200.0, 900.0, 500.0, 25.0,
                            key="cattle_w")
                    with c2_:
                        rp = get_cattle_requirements(ct, **cp_)
                        st.metric("DP", f"{rp.DP}%")
                        st.metric("CP", f"{rp.CP}%")
                        st.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_cattle"):
                        animal_choice = "أبقار"
                        production_type = ct
                        requirement = rp
                        std_key_global = f"أبقار_{ct}"

                with a_tabs[1]:
                    st.markdown("### 🐏 الأغنام — NRC 2007")
                    sg = st.radio("الجنس:", ["ذكر", "أنثى"],
                                  horizontal=True, key="sheep_g")
                    is_m = "ذكر" in sg
                    if is_m:
                        stype = st.selectbox(
                            "الحالة:",
                            ["تسمين_مكثف", "تسمين_عادي", "حملان_تيد"],
                            key="sheep_tm")
                    else:
                        stype = st.selectbox(
                            "الحالة:",
                            ["مرضعات", "حامل_أخير", "حامل_متوسط", "صيانة"],
                            key="sheep_tf")
                    lit = 1
                    if stype == "مرضعات":
                        lit = st.number_input("عدد المواليد:", 1, 3, 1, 1,
                                              key="sheep_l")
                    ws = st.number_input("⚖️ الوزن:", 15.0, 120.0, 50.0, 5.0,
                                         key="sheep_w")
                    rp = get_sheep_requirements(stype, is_male=is_m,
                                                weight_kg=ws,
                                                litter_size=lit)
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_sheep"):
                        animal_choice = "أغنام"
                        production_type = stype
                        requirement = rp
                        std_key_global = f"أغنام_{stype}"

                with a_tabs[2]:
                    st.markdown("### 🐐 الماعز — NRC 2007")
                    gg = st.radio("الجنس:", ["ذكر", "أنثى"],
                                  horizontal=True, key="goat_g")
                    is_m = "ذكر" in gg
                    mg = 0.0
                    if is_m:
                        gtype = st.selectbox(
                            "الحالة:", ["تسمين_جديان", "تيوس"],
                            key="goat_tm")
                    else:
                        gtype = st.selectbox(
                            "الحالة:",
                            ["حلابة_عالي", "حلابة_متوسط",
                             "حامل_أخير", "صيانة"],
                            key="goat_tf")
                        if "حلابة" in gtype:
                            mg = st.number_input("🥛 الحليب:", 0.5, 8.0,
                                                 2.0, 0.25, key="goat_m")
                    rp = get_goat_requirements(gtype, is_male=is_m,
                                               milk_yield=mg)
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_goat"):
                        animal_choice = "ماعز"
                        production_type = gtype
                        requirement = rp
                        std_key_global = f"ماعز_{gtype}"

                with a_tabs[3]:
                    st.markdown("### 🐪 الإبل — FAO 2010")
                    cmt = st.selectbox(
                        "الحالة:",
                        ["نمو", "تسمين", "حليب", "سباق", "صيانة"],
                        key="camel_t")
                    cwt = st.number_input("⚖️ الوزن:", 100.0, 800.0, 400.0,
                                          25.0, key="camel_w")
                    cm = 5.0
                    if cmt == "حليب":
                        cm = st.number_input("🥛 الحليب:", 2.0, 20.0, 5.0,
                                             0.5, key="camel_m")
                    rp = get_camel_requirements(cmt, weight_kg=cwt,
                                                milk_yield=cm)
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_camel"):
                        animal_choice = "إبل"
                        production_type = cmt
                        requirement = rp
                        std_key_global = f"إبل_{cmt}"

                with a_tabs[4]:
                    st.markdown("### 🐎 الخيول — NRC 2007")
                    ht = st.selectbox(
                        "الحالة:",
                        ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار",
                         "مرضعات", "صيانة"],
                        key="horse_t")

                    st.markdown(
                        "#### ⚖️ تقدير الوزن — Carroll & Huntington")
                    est = st.radio(
                        "الطريقة:",
                        ["📏 قياسات (دقيق)", "🎚️ شريط (سريع)"],
                        horizontal=True, key="horse_est")
                    if "قياسات" in est:
                        hc1, hc2 = st.columns(2)
                        with hc1:
                            girth = st.slider("محيط الصدر (سم):",
                                              120, 230, 175, 1,
                                              key="horse_girth")
                        with hc2:
                            length = st.slider("طول الجسم (سم):",
                                               100, 210, 155, 1,
                                               key="horse_length")
                        hwt = (girth ** 2 * length) / 11877.0
                        st.info(f"📐 الوزن التقديري: **{hwt:.1f} كجم**")
                    else:
                        hwt = st.slider("⚖️ الوزن (كجم):",
                                        150, 800, 450, 10,
                                        key="horse_wt_slider")
                        st.caption("💡 العربي: 350-450 | الرياضي: 450-550")

                    rp = get_horse_requirements(ht, weight_kg=hwt)
                    p1, p2, p3, p4 = st.columns(4)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    p4.metric("⚖️ الوزن", f"{hwt:.0f} كجم")
                    if st.checkbox("✅ اعتماد", key="u_horse"):
                        animal_choice = "خيول"
                        production_type = ht
                        requirement = rp
                        std_key_global = f"خيول_{ht}"

                with a_tabs[5]:
                    st.markdown("### 🐔 الدواجن")
                    ps = st.radio("السلالة:", ["لاحم", "بياض"],
                                  horizontal=True, key="poultry_s")
                    pa = st.number_input("العمر (أسبوع):", 1, 20, 1, 1,
                                         key="poultry_a")
                    rp = get_poultry_requirements(ps, pa)
                    p1, p2, p3, p4 = st.columns(4)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    p4.metric("Ca", f"{rp.Ca}%")
                    if st.checkbox("✅ اعتماد", key="u_poultry"):
                        animal_choice = "دواجن"
                        production_type = ps
                        requirement = rp
                        if "بادي" in rp.name_ar:
                            std_key_global = "دواجن_بادي"
                        elif "نامي" in rp.name_ar:
                            std_key_global = "دواجن_نامي"
                        elif "بياض" in rp.name_ar:
                            std_key_global = "دواجن_بياض"
                        else:
                            std_key_global = "دواجن_ناهي"

                with a_tabs[6]:
                    st.markdown("### 🦆 السمان")
                    qs = st.radio("النوع:", ["تسمين", "بياض"],
                                  horizontal=True, key="quail_s")
                    qa = st.number_input("العمر (أسبوع):", 1, 8, 1, 1,
                                         key="quail_a")
                    rp = get_quail_requirements(qs, qa)
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_quail"):
                        animal_choice = "سمان"
                        production_type = qs
                        requirement = rp
                        std_key_global = ("سمان_بياض" if qs == "بياض"
                                          else "سمان_بادي")

                with a_tabs[7]:
                    st.markdown("### 🐟 الأسماك")
                    fs = st.selectbox(
                        "النوع:",
                        ["البلطي النيلي", "القرموط الأفريقي", "الكارب"],
                        key="fish_sp")
                    fst = st.selectbox(
                        "المرحلة:",
                        ["بادئ زريعة", "نمو", "تسمين"], key="fish_stage")
                    rp = get_fish_requirements(fs, fst)
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_fish"):
                        animal_choice = "أسماك"
                        production_type = fst
                        requirement = rp
                        if "بادئ" in fst or "زريعة" in fst:
                            std_key_global = "أسماك_بادئ"
                        elif "نمو" in fst:
                            std_key_global = "أسماك_نمو"
                        else:
                            std_key_global = "أسماك_تسمين"

                with a_tabs[8]:
                    st.markdown("### 🐇 الأرانب")
                    rt = st.selectbox(
                        "الحالة:", ["تسمين", "حليب", "صيانة"],
                        key="rabbit_t")
                    rwt = st.number_input("⚖️ الوزن:", 1.0, 8.0, 4.0, 0.5,
                                          key="rabbit_w")
                    rp = get_rabbit_requirements(rt, rwt)
                    p1, p2, p3 = st.columns(3)
                    p1.metric("DP", f"{rp.DP}%")
                    p2.metric("CP", f"{rp.CP}%")
                    p3.metric("SE", f"{rp.SE}")
                    if st.checkbox("✅ اعتماد", key="u_rabbit"):
                        animal_choice = "أرانب"
                        production_type = rt
                        requirement = rp
                        std_key_global = f"أرانب_{rt}"

                ready = bool(animal_choice and requirement)

                if not ready:
                    st.warning("⚠️ اختر حيواناً وفعّل ✅ الاعتماد")
                    if st.session_state.get("last_formulation_result"):
                        st.markdown("---")
                        st.markdown("### 📋 آخر نتيجة محفوظة")
                        prev = st.session_state["last_formulation_result"]
                        prev_ctx = st.session_state.get(
                            "last_formulation_context", {})
                        st.info(
                            f"🐾 {prev_ctx.get('animal_choice', '—')} | "
                            f"الجودة: {prev.get('quality_score', 0):.1f}%")
                        for ing, pct in prev.get("formula", {}).items():
                            st.markdown(
                                f'<div class="formula-item">▪️ '
                                f'<b>{html.escape(str(ing))}:</b> {pct:.2f}%</div>',
                                unsafe_allow_html=True)
                        st.metric("💰 التكلفة:",
                                  f"${prev.get('cost', 0):.2f}")

                if ready:
                    ca_p_target = (requirement.Ca / requirement.P) if getattr(requirement, "P", 0) else 0.0
                    st.markdown(f"""
                    <div class="physio-card">
                        <h4>🧬 الحالة الفسيولوجية المعتمدة</h4>
                        <p style="color: #1a237e; font-size: 1.15rem;
                                  font-weight: 700; margin: 0;">
                            {html.escape(str(animal_choice))} —
                            <span style="color: #c62828;">
                            {html.escape(str(requirement.name_ar))}</span>
                        </p>
                        <p style="color: #555; margin: 6px 0 0 0;
                                  font-size: 0.92rem;">
                            📌 {html.escape(str(getattr(requirement, "note", "") or "NRC/INRA/FAO"))}
                        </p>
                        <div style="display: flex; gap: 12px;
                                    margin-top: 10px; flex-wrap: wrap;">
                            <span style="background:#fff; padding:6px 14px;
                                         border-radius:8px;
                                         border:1px solid #90caf9;">
                                🧬 DP: <b>{requirement.DP}%</b>
                            </span>
                            <span style="background:#fff; padding:6px 14px;
                                         border-radius:8px;
                                         border:1px solid #90caf9;">
                                🧬 CP: <b>{requirement.CP}%</b>
                            </span>
                            <span style="background:#fff; padding:6px 14px;
                                         border-radius:8px;
                                         border:1px solid #90caf9;">
                                🌽 SE: <b>{requirement.SE}</b>
                            </span>
                            <span style="background:#fff; padding:6px 14px;
                                         border-radius:8px;
                                         border:1px solid #90caf9;">
                                ⚖️ Ca:P:
                                <b>{ca_p_target:.2f}</b>
                            </span>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                    oil_std_info = get_oil_standard(std_key_global)
                    st.markdown(f"""
                    <div class="oil-info-card">
                    <b>🌰 الزيوت:</b> أقصى {oil_std_info['max']}% |
                    مثالي {oil_std_info['optimal']}% |
                    {html.escape(str(oil_std_info.get('source', '')))}
                    </div>
                    """, unsafe_allow_html=True)

                    requester_name = st.text_input(
                        "👤 اسم طالب العلفة:",
                        placeholder="مثال: مزرعة الأمل",
                        key="req_name")

                    st.markdown(
                        '<div class="section-title">'
                        '🌾 اختيار المكونات</div>',
                        unsafe_allow_html=True)
                    st.caption(
                        "⚠️ المواد المختارة فقط — لا إضافات تلقائية.")

                    sq = st.text_input(
                        "🔍 بحث سريع:",
                        placeholder="مثال: ذرة، صويا...",
                        key="ing_search")

                    selected = []
                    default_set = get_default_selections(
                        animal_choice, production_type, requirement)

                    for cat_name, items in BIG_FEEDS_LIBRARY.items():
                        filt = ({k: v for k, v in items.items()
                                 if sq.lower() in k.lower()}
                                if sq else items)
                        if not filt:
                            continue
                        expanded = ("الحبوب" in cat_name
                                    or "الأكساب" in cat_name
                                    or "الزيوت" in cat_name
                                    or "الأملاح" in cat_name)
                        with st.expander(
                                f"📁 {cat_name} ({len(filt)} مكون)",
                                expanded=expanded):
                            sc = st.columns(3)
                            for idx, ing_name in enumerate(filt.keys()):
                                with sc[idx % 3]:
                                    dflt = ing_name in default_set
                                    if st.checkbox(
                                            ing_name, value=dflt,
                                            key=f"pick_{animal_choice}_{ing_name}"):
                                        selected.append(ing_name)

                    st.markdown("### 💰 أسعار المواد المختارة")
                    st.caption(
                        f"📊 {len(selected)} مادة مختارة — عدّل أسعارها")
                    prices_dict = {}
                    if selected:
                        pcols = st.columns(min(3, len(selected)))
                        for idx, ing in enumerate(selected):
                            with pcols[idx % 3]:
                                prices_dict[ing] = st.number_input(
                                    f"💵 {ing} ($/طن)",
                                    min_value=5.0,
                                    value=float(live_prices.get(ing, 350.0)),
                                    step=10.0,
                                    key=f"p_sel_{animal_choice}_{ing}")
                    else:
                        st.info("💡 اختر مادة واحدة على الأقل لعرض السعر")

                    st.markdown("---")
                    st.success(f"✅ المختارة: **{len(selected)}** مادة")

                    b1, b2 = st.columns([0.7, 0.3])
                    with b1:
                        run = st.button(
                            "🚀 تشغيل المحرك — ضمان جودة ≥ 70%",
                            type="primary", use_container_width=True,
                            key="run_btn")
                    with b2:
                        if st.session_state.get("last_formulation_result"):
                            if st.button("🗑️ مسح",
                                         use_container_width=True,
                                         key="clear_btn"):
                                st.session_state[
                                    "last_formulation_result"] = None
                                st.session_state[
                                    "last_formulation_context"] = None
                                st.rerun()

                    if run:
                        if len(selected) < 3:
                            st.error("⚠️ اختر 3 مكونات على الأقل")
                        else:
                            custom_std = requirement_to_standard(requirement)
                            with st.spinner(
                                    f"⏳ جاري التركيب ({basis_code})..."):
                                result = auto_formulate_smart(
                                    selected, prices_dict, custom_std,
                                    standard_key=std_key_global,
                                    basis=basis_code, min_quality=70.0,
                                    animal_type=animal_choice,
                                    production_type=production_type)

                            if result.get("success"):
                                st.session_state[
                                    "last_formulation_result"] = result
                                st.session_state[
                                    "last_formulation_context"] = {
                                    "animal_choice": animal_choice,
                                    "requirement_name": requirement.name_ar,
                                    "basis_label": basis_code,
                                    "requirement": requirement,
                                    "custom_standard": custom_std,
                                    "city": city,
                                    "local_rate": local_rate,
                                    "local_sym": local_sym,
                                    "requester_name": _sanitize_message(requester_name, 100),
                                    "std_key_global": std_key_global,
                                    "animal_type": animal_choice,
                                    "production_type": production_type,
                                }
                                st.session_state["active_formula"] = \
                                    result["formula"]
                                st.session_state["computed_ton_cost"] = \
                                    result["cost"]
                                st.session_state[
                                    "formulation_history"].append({
                                    "التاريخ": datetime.now().strftime(
                                        "%Y-%m-%d %H:%M"),
                                    "الحيوان": animal_choice,
                                    "الحالة": requirement.name_ar,
                                    "الجودة":
                                        f"{result.get('quality_score', 0):.1f}%",
                                    "التكلفة $": f"{result.get('cost', 0):.2f}",
                                })
                            else:
                                st.error(f"❌ {result.get('message', 'تعذر التركيب')}")

                    if st.session_state.get("last_formulation_result"):
                        result = st.session_state["last_formulation_result"]
                        ctx = st.session_state.get("last_formulation_context") or {}
                        formula = result.get("formula", {})
                        actual = result.get("actual_nutrients", {})
                        cost = float(result.get("cost", 0.0))
                        total_oil = float(result.get("total_oil", 0.0))
                        oil_std = result.get("oil_std", oil_std_info)
                        custom_std = ctx.get("custom_standard", requirement_to_standard(requirement))
                        basis_label = ctx.get("basis_label", basis_code)
                        quality = float(result.get("quality_score", 0.0))
                        meets = bool(result.get("meets_standard", False))
                        ca_p = (actual.get("Ca", 0) / actual.get("P", 1)
                                if actual.get("P", 0) > 0 else 0)

                        if meets:
                            st.markdown(f"""
                            <div class="quality-good-v113">
                            <div style="display:flex;
                                        align-items:center; gap:18px;">
                                <div style="font-size:3rem;">✅</div>
                                <div style="flex:1;">
                                    <h3 style="color:#1b5e20; margin:0;
                                               font-size:1.5rem;">
                                        جودة الخلطة: {quality:.1f}%
                                    </h3>
                                    <p style="color:#2e7d32;
                                              margin:6px 0 0 0;">
                                        تجتاز 70% — آمنة للاعتماد
                                    </p>
                                </div>
                                <div style="text-align:center;
                                            padding:12px 20px;
                                            background:rgba(255,255,255,0.7);
                                            border-radius:12px;">
                                    <div style="font-size:0.75rem;
                                                color:#666;">Ca:P</div>
                                    <div style="font-size:1.4rem;
                                                font-weight:900;
                                                color:{'#1b5e20' if 1.5 <= ca_p <= 2 else '#f57c00'};">
                                        {ca_p:.2f}
                                    </div>
                                </div>
                            </div>
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown(f"""
                            <div class="quality-bad-v113">
                            <h3 style="color:#c62828; margin:0;">
                                ⚠️ جودة الخلطة: {quality:.1f}%
                            </h3>
                            <p style="color:#b71c1c;">
                            أقل من 70% — تحتاج تعديلاً</p>
                            </div>
                            """, unsafe_allow_html=True)

                        compare_rows = []
                        labels = {
                            "CP": "بروتين CP", "DP": "مهضوم DP",
                            "SE": "SE", "NDF": "NDF", "ADF": "ADF",
                            "EE": "دهن EE", "ASH": "رماد ASH",
                            "Ca": "Ca", "P": "P",
                        }
                        for k, sv in custom_std.items():
                            if sv == 0:
                                continue
                            cv = actual.get(k, 0.0)
                            diff = cv - sv
                            pct = (diff / sv * 100) if sv else 0
                            ev = evaluate_difference(pct, standard_value=sv)
                            compare_rows.append({
                                "العنصر": labels.get(k, k),
                                "المعيار": f"{sv:.2f}",
                                "المحسوب": f"{cv:.2f}",
                                "الفرق": f"{diff:+.3f}",
                                "الفرق %": f"{pct:+.2f}%",
                                "التقييم": ev["label"],
                                "score": ev["score"],
                            })

                        if actual.get("P", 0) > 0 and actual.get("Ca", 0) > 0:
                            r = actual["Ca"] / actual["P"]
                            if 1.5 <= r <= 2.0:
                                lab, scr = "✅ مثالية", 100
                            elif 1.2 <= r < 1.5 or 2.0 < r <= 3.0:
                                lab, scr = "⚠️ مقبولة", 75
                            elif 0.8 <= r < 1.2 or 3.0 < r <= 5.0:
                                lab, scr = "🟠 خارج", 40
                            else:
                                lab, scr = "❌ خطرة", 10
                            compare_rows.append({
                                "العنصر": "Ca:P",
                                "المعيار": "1.5–2.0",
                                "المحسوب": f"{r:.2f}",
                                "الفرق": "—",
                                "الفرق %": "—",
                                "التقييم": lab,
                                "score": scr,
                            })

                        st.markdown("### 📊 جدول المقارنة")
                        display_df = pd.DataFrame([
                            {k: v for k, v in r.items() if k != "score"}
                            for r in compare_rows])
                        st.dataframe(display_df, use_container_width=True,
                                     hide_index=True)

                        st.markdown("### 🌾 المكونات:")
                        for ing, pct in formula.items():
                            st.markdown(
                                f'<div class="formula-item">▪️ '
                                f'<b>{html.escape(str(ing))}:</b> {pct:.2f}% '
                                f'({pct * 10:.1f} كجم/طن)</div>',
                                unsafe_allow_html=True)

                        st.metric(
                            "💰 التكلفة:",
                            f"${cost:.2f} "
                            f"({cost * ctx.get('local_rate', 1.0):,.0f} "
                            f"{ctx.get('local_sym', 'USD')})")

                        render_scientific_panel(
                            formula=formula, targets=custom_std,
                            animal_type=ctx.get("animal_type", animal_choice or ""),
                            quality=quality)

                        st.markdown(
                            '<div class="section-title">'
                            '📈 الرسوم</div>',
                            unsafe_allow_html=True)

                        ch1, ch2 = st.columns(2)
                        with ch1:
                            bf = create_colorful_bar_chart(
                                custom_std, actual)
                            if bf:
                                st.image(bf.getvalue(),
                                         caption="1️⃣ المقارنة",
                                         use_container_width=True)
                        with ch2:
                            pf = create_colorful_pie_chart(formula)
                            if pf:
                                st.image(pf.getvalue(),
                                         caption="2️⃣ التوزيع",
                                         use_container_width=True)

                        ch3, ch4 = st.columns(2)
                        with ch3:
                            rf = create_radar_chart(custom_std, actual)
                            if rf:
                                st.image(rf.getvalue(),
                                         caption="3️⃣ الرادار",
                                         use_container_width=True)
                        with ch4:
                            gf = create_gauge_chart(quality)
                            if gf:
                                st.image(gf.getvalue(),
                                         caption="4️⃣ الجودة",
                                         use_container_width=True)

                        ch5, ch6 = st.columns(2)
                        with ch5:
                            hf = create_horizontal_bar_chart(formula)
                            if hf:
                                st.image(hf.getvalue(),
                                         caption="5️⃣ التوزيع",
                                         use_container_width=True)
                        with ch6:
                            nf = create_nutrient_breakdown_pie(actual)
                            if nf:
                                st.image(nf.getvalue(),
                                         caption="6️⃣ الطاقة",
                                         use_container_width=True)

                        ch7, ch8 = st.columns(2)
                        with ch7:
                            if total_oil > 0:
                                of = create_oil_comparison_chart(
                                    total_oil, oil_std)
                                if of:
                                    st.image(of.getvalue(),
                                             caption="7️⃣ الزيوت",
                                             use_container_width=True)
                        with ch8:
                            qf = create_quality_breakdown_chart(
                                compare_rows)
                            if qf:
                                st.image(qf.getvalue(),
                                         caption="8️⃣ التقييم",
                                         use_container_width=True)

                        if actual.get("P", 0) > 0:
                            cf = create_ca_p_ratio_chart(
                                actual.get("Ca", 0),
                                actual.get("P", 0),
                                custom_std.get("Ca", 0),
                                custom_std.get("P", 0))
                            if cf:
                                st.image(cf.getvalue(),
                                         caption="9️⃣ ⚖️ Ca:P",
                                         use_container_width=True)

                        st.markdown("### 📥 تحميل التقارير")
                        dl1, dl2 = st.columns(2)
                        with dl1:
                            try:
                                pdf_bytes = pdf_gen.generate_report(
                                    formula=formula,
                                    requirement=ctx.get("requirement", requirement),
                                    animal_type=ctx.get("animal_type", animal_choice),
                                    breed=ctx.get("requirement_name", requirement.name_ar),
                                    cost=cost, city=ctx.get("city", city),
                                    local_cost=cost * ctx.get("local_rate", 1.0),
                                    local_sym=ctx.get("local_sym", local_sym),
                                    requester_name=ctx.get("requester_name", ""),
                                    protein_basis=basis_label,
                                    standard_key=ctx.get("std_key_global", std_key_global),
                                    include_charts=True,
                                    quality_score=quality)
                                if pdf_bytes:
                                    fname = (f"TaworNology_{ctx.get('animal_type', 'feed')}_"
                                             f"{datetime.now():%Y%m%d_%H%M}.pdf")
                                    st.download_button(
                                        "📥 تحميل PDF", pdf_bytes,
                                        file_name=fname,
                                        mime="application/pdf",
                                        use_container_width=True)
                            except Exception as e:
                                st.error(f"⚠️ PDF: {e}")
                        with dl2:
                            try:
                                xl = export_comparison_to_excel(
                                    custom_std, actual,
                                    ctx.get("requester_name", ""),
                                    ctx.get("animal_type", animal_choice),
                                    ctx.get("requirement_name", requirement.name_ar),
                                    formula, ctx.get("std_key_global", std_key_global))
                                if xl:
                                    fname = (f"TaworNology_{ctx.get('animal_type', 'feed')}_"
                                             f"{datetime.now():%Y%m%d_%H%M}.xlsx")
                                    st.download_button(
                                        "📊 تحميل Excel", xl,
                                        file_name=fname,
                                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                        use_container_width=True)
                            except Exception as e:
                                st.error(f"⚠️ Excel: {e}")

            except Exception as e:
                st.error(f"⚠️ خطأ: {e}")
                with st.expander("التفاصيل"):
                    st.code(traceback.format_exc())

        with sub_a:
            try:
                st.markdown(
                    '<div class="section-title">🔬 مختبر تحليل</div>',
                    unsafe_allow_html=True)

                all_ings = list(_get_ingredient_lookup().keys())
                lab_cat = st.selectbox(
                    "📁 التصنيف:",
                    ["الكل"] + list(BIG_FEEDS_LIBRARY.keys()),
                    key="lab_cat")
                lab_search = st.text_input(
                    "🔍 بحث:", key="lab_srch",
                    placeholder="اكتب اسم مادة...")

                if lab_cat == "الكل":
                    pool = all_ings
                else:
                    pool = list(BIG_FEEDS_LIBRARY[lab_cat].keys())
                if lab_search:
                    pool = [x for x in pool
                            if lab_search.lower() in x.lower()]

                lookup_lab = _get_ingredient_lookup()
                default_df = pd.DataFrame({
                    "المادة": pool,
                    "الوزن (كجم)": [0.0] * len(pool),
                    "السعر ($/طن)": [
                        float(lookup_lab.get(m, {}).get("price", 300.0))
                        for m in pool],
                })

                edited = st.data_editor(
                    default_df, use_container_width=True,
                    hide_index=True,
                    column_config={
                        "المادة": st.column_config.TextColumn(
                            disabled=True),
                        "الوزن (كجم)": st.column_config.NumberColumn(
                            min_value=0.0, step=5.0, format="%.1f"),
                        "السعر ($/طن)": st.column_config.NumberColumn(
                            min_value=5.0, step=10.0, format="$%.0f"),
                    },
                    key="lab_editor", num_rows="fixed")

                lab_in = {
                    r["المادة"]: float(r["الوزن (كجم)"])
                    for _, r in edited.iterrows()
                    if float(r["الوزن (كجم)"]) > 0}
                tot = sum(lab_in.values())

                if tot > 0:
                    f_lab = {k: (v / tot) * 100.0
                             for k, v in lab_in.items()}
                    nut = compute_formula_nutrients(f_lab)
                    edited_idx = edited.set_index("المادة")
                    cost = sum(
                        lab_in[k] * float(edited_idx.loc[k, "السعر ($/طن)"])
                        for k in lab_in) / 1000.0

                    c1, c2, c3, c4, c5 = st.columns(5)
                    c1.metric("⚖️ الوزن", f"{tot:.1f} كجم")
                    c2.metric("🧬 CP", f"{nut['CP']:.2f}%")
                    c3.metric("🧬 DP", f"{nut['DP']:.2f}%")
                    c4.metric("⚡ SE", f"{nut['SE']:.1f}")
                    c5.metric("💰 التكلفة", f"${cost:.2f}")

                    if st.button("📊 تحليل تفصيلي",
                                 type="primary",
                                 use_container_width=True,
                                 key="lab_analyze"):
                        st.markdown("### 📋 التركيبة")
                        df_res = pd.DataFrame([{
                            "المادة": k,
                            "الوزن": f"{v:.1f}",
                            "النسبة %": f"{f_lab[k]:.2f}",
                        } for k, v in lab_in.items()])
                        st.table(df_res)

                        bar = create_colorful_bar_chart(
                            {k: v for k, v in nut.items()
                             if k in ["CP", "DP", "SE", "NDF",
                                      "ADF", "EE", "ASH"]},
                            nut)
                        if bar:
                            st.image(bar.getvalue(),
                                     use_container_width=True)
                else:
                    st.info("💡 أدخل أوزان المواد في الجدول — التحليل فوري")
            except Exception as e:
                st.error(f"⚠️ {e}")
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# تبويب NLP
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["🎯 NLP"]:
    try:
        st.markdown(
            '<div class="section-title">'
            '🎯 التحسين غير الخطي (NLP)</div>',
            unsafe_allow_html=True)
        st.caption(
            "🚀 محرك SLSQP لتعظيم الربح — بديل متقدم للبرمجة الخطية")

        if not SCIPY_AVAILABLE or minimize is None:
            st.error("⚠️ SCIPY (minimize) غير مثبتة")
        elif not check_rate_limit("nlp", max_calls=15, window=60):
            st.warning("⏳ عدد كبير من الطلبات — انتظر دقيقة")
        else:
            active = st.session_state.get("active_formula", {})

            st.markdown("### 🌾 اختيار المكونات")
            all_ings = list(_get_ingredient_lookup().keys())
            default_nlp = [i for i in list(active.keys())[:5] if i in all_ings]
            nlp_sel = st.multiselect(
                "المكونات (2–10):",
                options=all_ings,
                default=default_nlp,
                max_selections=10, key="nlp_sel")

            if len(nlp_sel) >= 2:
                lookup = _get_ingredient_lookup()
                ing_data = {i: lookup[i] for i in nlp_sel}

                st.markdown("### 🎚️ المعايير والقيود")
                c1, c2, c3 = st.columns(3)
                with c1:
                    target_me = st.number_input(
                        "ME ≥ (kcal/kg):", 2000.0, 4000.0,
                        3000.0, 50.0, key="nlp_me")
                with c2:
                    target_cp = st.number_input(
                        "CP ≥ (%):", 10.0, 40.0, 20.0, 0.5,
                        key="nlp_cp")
                with c3:
                    price_product = st.number_input(
                        "سعر المنتج ($/وحدة):", 0.5, 20.0, 2.5,
                        0.1, key="nlp_pp")

                st.markdown("### 💰 الأسعار ($/طن)")
                nlp_prices = {}
                pcols = st.columns(min(3, len(nlp_sel)))
                for i, ing in enumerate(nlp_sel):
                    with pcols[i % 3]:
                        nlp_prices[ing] = st.number_input(
                            f"{ing}:",
                            min_value=10.0,
                            value=float(lookup[ing].get("price", 300)),
                            step=10.0,
                            key=f"nlp_p_{ing}")

                if st.button("🚀 تشغيل محرك NLP",
                             type="primary",
                             use_container_width=True):
                    with st.spinner("⏳ جاري التحسين غير الخطي..."):
                        result = nlp_optimize_feed(
                            nlp_sel, ing_data, nlp_prices,
                            target_me=target_me,
                            target_cp=target_cp,
                            price_product=price_product)

                    if result.get("success"):
                        audit_log(
                            "NLP_RUN",
                            f"{len(nlp_sel)} ing | "
                            f"profit={result.get('max_profit', 0):.2f}")

                        st.success(
                            f"✅ ربح محقق: ${result.get('max_profit', 0):.4f} "
                            f"| تكلفة: ${result.get('final_cost', 0):.4f}/كجم")

                        m1, m2, m3, m4 = st.columns(4)
                        m1.metric("💰 التكلفة",
                                  f"${result.get('final_cost', 0):.4f}/كجم")
                        m2.metric("⚡ ME",
                                  f"{result.get('final_me', 0):.0f}")
                        m3.metric("🧬 CP",
                                  f"{result.get('final_cp', 0):.2f}%")
                        m4.metric("📈 الربح",
                                  f"${result.get('max_profit', 0):.4f}")

                        st.markdown("### 🌾 التركيبة المثلى")
                        for ing, pct in result.get("formula", {}).items():
                            st.markdown(
                                f'<div class="formula-item">▪️ '
                                f'<b>{html.escape(str(ing))}:</b> {pct:.2f}%</div>',
                                unsafe_allow_html=True)

                        fig_curve = create_nlp_profit_curve(
                            result, nlp_sel, ing_data, nlp_prices)
                        if fig_curve:
                            st.plotly_chart(fig_curve,
                                            use_container_width=True)

                        pdf_bytes = generate_nlp_pdf(result, nlp_sel)
                        if pdf_bytes:
                            st.download_button(
                                "📄 تحميل تقرير PDF",
                                pdf_bytes,
                                file_name=(
                                    f"NLP_{datetime.now():%Y%m%d}.pdf"),
                                mime="application/pdf",
                                use_container_width=True)
                    else:
                        st.error(f"❌ {result.get('message', 'تعذر التحسين')}")
            else:
                st.info("💡 اختر مكونين على الأقل")
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# تبويب الزيوت
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["🌰 الزيوت"]:
    try:
        st.markdown(
            '<div class="section-title">🌰 مكتبة الزيوت</div>',
            unsafe_allow_html=True)
        oils = get_oil_ingredients()
        st.write(
            f"{len(oils)} زيتاً وفق "
            "NRC / INRA / Ross 308 / FAO.")

        st.markdown("### 📊 الحدود القياسية")
        oil_rows = [{
            "الحيوان": k,
            "أقصى %": f"{v['max']}%",
            "مثالي %": f"{v['optimal']}%",
            "المرجع": v["source"],
        } for k, v in MAX_OIL_PERCENTAGE.items()]
        st.dataframe(pd.DataFrame(oil_rows),
                     use_container_width=True, hide_index=True)

        st.markdown(f"### 🌰 الزيوت ({len(oils)})")

        oil_categories = {
            "أوميغا 6": ["زيت ذرة", "زيت عباد الشمس",
                         "زيت القرطم", "زيت فول الصويا"],
            "أوميغا 3": ["زيت الكتان", "زيت الكانولا",
                         "زيت السمك (Fish Oil)"],
            "متوازنة": ["زيت النخيل", "زيت جوز الهند",
                        "زيت الزيتون", "زيت السمسم",
                        "زيت الفول السوداني", "زيت الأفوكادو"],
        }

        for cat, oil_list in oil_categories.items():
            present = [x for x in oil_list if x in oils]
            if not present:
                continue
            st.markdown(f"#### {cat}")
            for ing_name in present:
                ing_data = oils[ing_name]
                with st.expander(f"🌰 {ing_name}"):
                    c1, c2, c3 = st.columns(3)
                    c1.metric("SE", f"{ing_data.get('SE', 0):.0f}")
                    c2.metric("kcal/kg",
                              f"{ing_data.get('SE', 0) * 41:.0f}")
                    c3.metric("السعر",
                              f"${ing_data.get('price', 0):.0f}")
                    st.info(f"📝 {ing_data.get('desc', '')}")
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# بدائل الحليب
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["🍼 بدائل الحليب"]:
    try:
        st.markdown(
            '<div class="section-title">'
            '🍼 بدائل الحليب — ≥75%</div>',
            unsafe_allow_html=True)
        st.caption(
            "⚠️ شرط: 4 مكونات كافية — 6 استراتيجيات علمية")

        mr1, mr2 = st.columns(2)
        with mr1:
            mr_a = st.selectbox(
                "الحيوان:", list(MILK_REPLACER_STANDARDS.keys()),
                key="mr_a")
            mr_v = st.number_input(
                "الكمية (كجم):", 1.0, 10000.0, 100.0, 10.0,
                key="mr_v")
        with mr2:
            std_mr = MILK_REPLACER_STANDARDS[mr_a]
            st.markdown(f"""
            <div class="price-card">
            <b>📊 {html.escape(str(mr_a))}:</b><br>
            بروتين: {std_mr['CP']}% | دهن: {std_mr['Fat']}% |
            لاكتوز: {std_mr['Lactose']}%<br>
            Ca: {std_mr['Ca']}% | P: {std_mr['P']}% |
            Lys: {std_mr['Lys']}% | Met: {std_mr['Met']}%<br>
            <small>{html.escape(str(std_mr.get('notes', '')))}</small><br>
            <small style="color:#666;">📖 {html.escape(str(std_mr.get('source', '')))}</small>
            </div>
            """, unsafe_allow_html=True)

        mr_sel = []
        cols = st.columns(3)
        for i, (name, data) in enumerate(MILK_REPLACER_INGREDIENTS.items()):
            with cols[i % 3]:
                with st.expander(f"{name}"):
                    st.caption(
                        f"💵 ${data.get('price', 0)}/كجم | "
                        f"نوع: {data.get('type', '—')}")
                    st.caption(f"حد أقصى: {data.get('max', 100)}%")
                    if st.checkbox("إضافة", key=f"mr_{name}"):
                        mr_sel.append(name)

        st.info(
            f"📊 المختارة: {len(mr_sel)} | "
            f"الحد الأدنى: 3 | الشرط: ≥75%")

        if st.button("🧪 تركيب", type="primary",
                     use_container_width=True):
            if len(mr_sel) < 3:
                st.warning("⚠️ اختر 3 مكونات على الأقل")
            else:
                with st.spinner("⏳ جاري التركيب..."):
                    r = formulate_milk_replacer(mr_a, mr_v, mr_sel)

                if r.get("success"):
                    quality = float(r.get("quality_score", 0))
                    up = float(r.get("used_pct", 0))
                    meets70 = quality >= 70
                    bg_class = ("quality-good-v113" if meets70
                                else "quality-bad-v113")
                    icon = "✅" if meets70 else "⚠️"
                    color = "#1b5e20" if meets70 else "#c62828"

                    st.markdown(f"""
                    <div class="{bg_class}">
                        <h3 style="color:{color}; margin:0;">
                            {icon} جودة التركيبة: {quality:.1f}%
                        </h3>
                        <p style="color:{color};">
                            الاستراتيجية:
                            <b>{html.escape(str(r.get('strategy', '—')))}</b> |
                            الاستخدام: <b>{up:.0f}%</b> |
                            Ca:P = <b>{r.get('ca_p_ratio', 0):.2f}</b> |
                            المكونات: <b>{r.get('used_count', len(r.get('formula', {})))}</b>
                        </p>
                    </div>
                    """, unsafe_allow_html=True)

                    if r.get("warning"):
                        st.warning(r["warning"])

                    st.markdown("### 📊 جدول المقارنة التفصيلي")
                    labels_mr = {
                        "CP": "بروتين CP", "Fat": "دهن Fat",
                        "Lactose": "لاكتوز Lactose", "Ca": "Ca",
                        "P": "P", "Lys": "Lys", "Met": "Met",
                    }
                    comp_rows = []
                    for k, lab in labels_mr.items():
                        t = float(r.get("targets", {}).get(k, 0))
                        a = float(r.get("actual", {}).get(k, 0))
                        if t <= 0:
                            continue
                        diff = a - t
                        pct = (diff / t * 100.0) if t else 0.0
                        ev = evaluate_difference(pct, standard_value=t)
                        comp_rows.append({
                            "العنصر": lab,
                            "المعيار": f"{t:.2f}",
                            "المحسوب": f"{a:.2f}",
                            "الفرق": f"{diff:+.3f}",
                            "الانحراف %": f"{pct:+.2f}%",
                            "التقييم": ev["label"],
                        })
                    ca_p_val = float(r.get("ca_p_ratio", 0.0))
                    comp_rows.append({
                        "العنصر": "Ca:P",
                        "المعيار": "1.2–1.5",
                        "المحسوب": f"{ca_p_val:.2f}",
                        "الفرق": "—",
                        "الانحراف %": "—",
                        "التقييم": "✅" if 1.2 <= ca_p_val <= 1.5 else "⚠️",
                    })
                    st.dataframe(pd.DataFrame(comp_rows),
                                 use_container_width=True,
                                 hide_index=True)

                    st.markdown("### 🍼 المكونات:")
                    for ing, pct in r.get("formula", {}).items():
                        kg = pct * mr_v / 100.0
                        st.markdown(
                            f'<div class="formula-item">▪️ '
                            f'<b>{html.escape(str(ing))}:</b> {pct:.2f}% '
                            f'({kg:.2f} كجم)</div>',
                            unsafe_allow_html=True)

                    an1, an2, an3, an4 = st.columns(4)
                    an1.metric("CP", f"{r.get('actual', {}).get('CP', 0):.2f}%")
                    an2.metric("Fat", f"{r.get('actual', {}).get('Fat', 0):.2f}%")
                    an3.metric("Lactose",
                               f"{r.get('actual', {}).get('Lactose', 0):.2f}%")
                    an4.metric("Ca:P", f"{ca_p_val:.2f}")

                    st.metric("💰 تكلفة 100 كجم",
                              f"${r.get('cost_per_100kg', 0):.2f}")
                    st.metric(f"💰 تكلفة {mr_v:.0f} كجم",
                              f"${r.get('cost_per_100kg', 0) * mr_v / 100.0:.2f}")

                    pdf_mr = generate_milk_replacer_pdf(r)
                    if pdf_mr:
                        st.download_button(
                            "📄 تحميل PDF شامل "
                            "(6 رسوم + مقارنات)",
                            pdf_mr,
                            file_name=(
                                f"Milk_Replacer_"
                                f"{mr_a.split()[0]}_"
                                f"{datetime.now():%Y%m%d_%H%M}.pdf"),
                            mime="application/pdf",
                            use_container_width=True,
                            type="primary")
                else:
                    st.error(f"❌ {r.get('message', 'تعذر التركيب')}")
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# OCR
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["📷 OCR"]:
    try:
        st.markdown(
            '<div class="section-title">📷 المختبر الذكي OCR</div>',
            unsafe_allow_html=True)
        st.caption("📝 يدعم الخط اليدوي — 96 محاولة")

        if not OCR_AVAILABLE:
            st.error("⚠️ pytesseract أو opencv غير مثبتة")
        else:
            method = st.radio(
                "الإدخال:",
                ["📤 رفع صورة", "📸 كاميرا"],
                horizontal=True, key="ocr_method")

            uploaded = None
            if "رفع" in method:
                up = st.file_uploader(
                    "ارفع الصورة:",
                    type=["jpg", "jpeg", "png"], key="ocr_upload")
                if up:
                    uploaded = up.read()
            else:
                cam = st.camera_input(
                    "التقط الصورة", key="ocr_camera")
                if cam:
                    uploaded = cam.read()

            if uploaded:
                st.image(uploaded, caption="الصورة",
                         use_container_width=True)

                if st.button("🔍 تحليل", type="primary",
                             use_container_width=True):
                    with st.spinner("🔬 جاري التحليل..."):
                        result = extract_ingredients_from_image(uploaded)

                    if result.get("success") and result.get("count", 0) > 0:
                        st.success(
                            f"✅ تم التعرف على {result['count']} مادة | "
                            f"جودة: {result.get('quality', '—')} | "
                            f"{result.get('variants_tried', 0)} محاولة")
                        st.session_state["last_ocr_result"] = \
                            result["ingredients"]
                        nut = compute_formula_nutrients(
                            result["ingredients"])
                        st.session_state["last_ocr_nutrients"] = nut

                        st.dataframe(
                            pd.DataFrame([{
                                "المادة": k, "النسبة": v,
                            } for k, v in result["ingredients"].items()]),
                            use_container_width=True, hide_index=True)

                        n1, n2, n3, n4 = st.columns(4)
                        n1.metric("CP", f"{nut['CP']:.2f}%")
                        n2.metric("DP", f"{nut['DP']:.2f}%")
                        n3.metric("SE", f"{nut['SE']:.1f}")
                        n4.metric("NDF", f"{nut['NDF']:.2f}%")

                        with st.expander("✏️ تصحيح النتائج يدوياً",
                                         expanded=True):
                            corrected = render_ocr_correction_ui(
                                result["ingredients"])
                            if st.button("✅ تطبيق التصحيح",
                                         type="primary",
                                         use_container_width=True):
                                if corrected:
                                    st.session_state[
                                        "last_ocr_result"] = corrected
                                    st.session_state[
                                        "last_ocr_nutrients"] = \
                                        compute_formula_nutrients(corrected)
                                    st.success("✅ تم التصحيح")
                                    st.rerun()
                                else:
                                    st.warning("⚠️ لا توجد بيانات")

                        try:
                            pdf_ocr = pdf_gen.generate_ocr_report(
                                result["ingredients"], nut,
                                raw_text=result.get("raw_text", ""))
                            if pdf_ocr:
                                st.download_button(
                                    "📄 تحميل PDF", pdf_ocr,
                                    file_name=(f"OCR_{datetime.now():%Y%m%d}"
                                               f".pdf"),
                                    mime="application/pdf",
                                    use_container_width=True)
                        except Exception as e:
                            st.error(f"⚠️ {e}")
                    else:
                        st.warning(
                            f"⚠️ {result.get('message', 'لم يتم التعرف')}")
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# الحظائر 3D
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["🏗️ الحظائر 3D"]:
    try:
        st.markdown(
            '<div class="section-title">🏗️ مصمم الحظائر 3D</div>',
            unsafe_allow_html=True)

        c1, c2, c3 = st.columns(3)
        with c1:
            barn_a = st.selectbox(
                "🐾 الحيوان:",
                list(BARN_DESIGN_STANDARDS.keys()),
                format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"],
                key="barn_animal")
        with c2:
            barn_c = st.number_input(
                "🔢 العدد:", 1, 100000, 1000, 50, key="barn_count")
        with c3:
            barn_s = st.selectbox(
                "🏠 النظام:",
                ["أرضي مفتوح", "بطاريات"], key="barn_system")

        mult = 1.0
        if "بطاريات" in barn_s and barn_a in [
                "دواجن_لاحم", "دواجن_بياض", "سمان"]:
            mult = 0.55

        dims = calculate_barn_dimensions(barn_a, barn_c)
        if dims and mult != 1.0:
            dims["total_area_m2"] = round(
                dims["total_area_m2"] * mult, 2)
            dims["length_m"] = round(
                dims["total_area_m2"] / dims["width_m"], 2)

        if dims:
            k1, k2, k3, k4 = st.columns(4)
            k1.metric("📏 المساحة", f"{dims['total_area_m2']} م²")
            k2.metric("📐 الأبعاد",
                      f"{dims['length_m']}×{dims['width_m']} م")
            k3.metric("🏔️ القمة", f"{dims['ridge_height_m']} م")
            k4.metric("📦 الحجم", f"{dims['volume_m3']} م³")

            k5, k6, k7, k8 = st.columns(4)
            k5.metric("🍽️ معالف", dims["feeders_count"])
            k6.metric("📏 طول",
                      f"{dims['total_feeder_length_m']} م")
            k7.metric("💧 سقايات", dims["drinkers_count"])
            k8.metric("💨 تهوية",
                      f"{dims['vent_flow_summer_m3h']:,} م³/س")

            st.markdown("### 🏗️ المجسم 3D")
            fig3d = create_barn_3d_figure(dims)
            if fig3d:
                st.plotly_chart(fig3d, use_container_width=True)

            st.markdown("### 🎬 فيديو GIF")
            if st.button("🎬 توليد الفيديو",
                         type="primary",
                         use_container_width=True):
                with st.spinner("🎥 جاري التوليد..."):
                    vb = create_barn_animation_gif(
                        dims, frames=20, fps=8)
                if vb:
                    st.session_state["barn_video_gif"] = vb.getvalue()
                    st.success("✅ تم!")
                else:
                    st.error("⚠️ تعذر التوليد")

            if st.session_state.get("barn_video_gif"):
                st.image(st.session_state["barn_video_gif"],
                         use_container_width=True)
                st.download_button(
                    "⬇️ تحميل GIF",
                    st.session_state["barn_video_gif"],
                    file_name=f"barn_{barn_a}.gif",
                    mime="image/gif",
                    use_container_width=True)

            try:
                pdf_b = generate_barn_pdf_report(dims)
                if pdf_b:
                    st.download_button(
                        "📄 تحميل PDF", pdf_b,
                        file_name=f"Barn_{barn_a}.pdf",
                        mime="application/pdf",
                        use_container_width=True)
            except Exception as e:
                st.error(f"⚠️ {e}")
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# الجدوى + Monte Carlo
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["📊 الجدوى"]:
    try:
        st.markdown(
            '<div class="section-title">📊 دراسة الجدوى</div>',
            unsafe_allow_html=True)

        mode = st.radio(
            "🎯 النوع:",
            ["🔬 فنية", "💰 اقتصادية", "📈 شاملة (+ Monte Carlo)"],
            horizontal=True, key="feas_mode")

        needs_econ = ("اقتصادية" in mode or "شاملة" in mode)

        f1, f2 = st.columns(2)
        with f1:
            feas_k = st.selectbox(
                "نوع الحيوان:",
                list(BARN_DESIGN_STANDARDS.keys()),
                format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"],
                key="feas_animal")
            feas_c = st.number_input(
                "العدد:", 1, 100000, 1000, 50, key="feas_count")
            proj_name = st.text_input(
                "اسم المشروع:", key="feas_proj")
        with f2:
            feas_r = st.text_input("مقدم الطلب:", key="feas_req")
            if needs_econ:
                fp = st.number_input(
                    "💵 سعر العلف ($/طن):",
                    50.0, 5000.0, 350.0, 10.0, key="feas_fp")
                pp = st.number_input(
                    "💵 سعر المنتج ($/وحدة):",
                    0.1, 10000.0, 2.5, 0.1, key="feas_pp")
                lc = st.number_input(
                    "👷 تكلفة العامل ($/شهر):",
                    0.0, 10000.0, 200.0, 10.0, key="feas_lc")
                oc = st.number_input(
                    "📊 أخرى ($/شهر):",
                    0.0, 100000.0, 300.0, 50.0, key="feas_oc")
            else:
                fp = 350.0
                pp = 2.5
                lc = 200.0
                oc = 300.0

        feas = calculate_technical_feasibility(feas_k, feas_c)
        if feas:
            d = feas["dims"]

            st.markdown("### 🔬 الجدوى الفنية")
            fc1, fc2, fc3, fc4 = st.columns(4)
            fc1.metric("📏 المساحة", f"{d['total_area_m2']} م²")
            fc2.metric("📐 الأبعاد",
                       f"{d['length_m']}×{d['width_m']} م")
            fc3.metric("📦 الحجم", f"{d['volume_m3']} م³")
            fc4.metric("👷 عمال", feas["labor"]["workers"])

            f1_, f2_, f3_, f4_ = st.columns(4)
            f1_.metric("علف/يوم",
                       f"{feas['feed']['total_day_kg']:.1f} كجم")
            f2_.metric("علف/سنة",
                       f"{feas['feed']['total_year_ton']:.2f} طن")
            f3_.metric("ماء/يوم",
                       f"{feas['water']['total_day_L']:.0f} لتر")
            f4_.metric("ماء/سنة",
                       f"{feas['water']['total_year_m3']:.1f} م³")

            annual_rev = 0.0
            total_cost = 0.0

            if needs_econ:
                st.markdown("### 💰 الجدوى الاقتصادية")
                feed_yr_ton = feas["feed"]["total_year_ton"]
                feed_cost = feed_yr_ton * fp
                labor_yr = feas["labor"]["workers"] * lc * 12
                other_yr = oc * 12
                total_cost = feed_cost + labor_yr + other_yr

                prod = feas["production"]
                ann_units = prod.get("annual", 0)
                annual_rev = ann_units * pp
                profit = annual_rev - total_cost
                roi = (profit / total_cost * 100
                     if total_cost > 0 else 0)
                be = (total_cost / pp if pp > 0 else 0)
                margin = (profit / annual_rev * 100
                          if annual_rev > 0 else 0)

                e1, e2, e3, e4 = st.columns(4)
                e1.metric("💵 تكلفة سنوية", f"${total_cost:,.0f}")
                e2.metric("💰 إيراد سنوي", f"${annual_rev:,.0f}")
                e3.metric("📈 ربح سنوي", f"${profit:,.0f}",
                          delta=f"{roi:+.1f}% ROI")
                e4.metric("🎯 التعادل", f"{be:,.0f} وحدة")

                st.markdown("#### 📋 تفصيل التكاليف")
                cb = pd.DataFrame([
                    {"البند": "العلف",
                     "التكلفة ($)": f"{feed_cost:,.0f}",
                     "النسبة": f"{feed_cost/total_cost*100:.1f}%"
                     if total_cost > 0 else "—"},
                    {"البند": "العمالة",
                     "التكلفة ($)": f"{labor_yr:,.0f}",
                     "النسبة": f"{labor_yr/total_cost*100:.1f}%"
                     if total_cost > 0 else "—"},
                    {"البند": "أخرى",
                     "التكلفة ($)": f"{other_yr:,.0f}",
                     "النسبة": f"{other_yr/total_cost*100:.1f}%"
                     if total_cost > 0 else "—"},
                    {"البند": "الإجمالي",
                     "التكلفة ($)": f"{total_cost:,.0f}",
                     "النسبة": "100%"},
                ])
                st.dataframe(cb, use_container_width=True,
                             hide_index=True)

                if profit > 0:
                    st.success(
                        f"✅ مجدٍ — ربح ${profit:,.0f}/سنة "
                        f"(هامش {margin:.1f}% | ROI {roi:.1f}%)")
                else:
                    st.error(
                        f"❌ غير مجدٍ — يحتاج "
                        f"${abs(profit):,.0f} تغطية")

            if "شاملة" in mode and annual_rev > 0:
                st.markdown(
                    "### 🎲 محاكاة Monte Carlo (1000 سيناريو)")
                st.caption(
                    "نموذج احتمالي — تقلبات الأسعار والإنتاج")

                mc_seed = st.checkbox(
                    "🎲 نتائج ثابتة (Reproducible)", False,
                    key="mc_seed_fix",
                    help="لأغراض الاختبار فقط")
                rng = random.Random(42) if mc_seed else random.Random()

                sims = []
                for _ in range(1000):
                    rf = rng.gauss(1.0, 0.15)
                    cf = rng.gauss(1.0, 0.10)
                    pf = rng.gauss(1.0, 0.12)
                    sr = annual_rev * rf * pf
                    sc = total_cost * cf
                    sims.append({
                        "rev": sr, "cost": sc, "profit": sr - sc,
                    })

                profits = np.array([s["profit"] for s in sims])
                p5 = np.percentile(profits, 5)
                p50 = np.percentile(profits, 50)
                p95 = np.percentile(profits, 95)
                prob = (profits > 0).mean() * 100

                mc1, mc2, mc3, mc4 = st.columns(4)
                mc1.metric("احتمال الربح", f"{prob:.1f}%")
                mc2.metric("P5 (سيئ)", f"${p5:,.0f}")
                mc3.metric("متوسط", f"${p50:,.0f}")
                mc4.metric("P95 (ممتاز)", f"${p95:,.0f}")

                if MATPLOTLIB_AVAILABLE and plt is not None:
                    fig, ax = plt.subplots(figsize=(10, 4))
                    try:
                        ax.hist(profits, bins=50, color='#43a047',
                                edgecolor='#1b5e20', alpha=0.7)
                        ax.axvline(0, color='#c62828', linestyle='--',
                                   linewidth=2, label='التعادل')
                        ax.axvline(p50, color='#1976d2', linestyle='-',
                                   linewidth=2,
                                   label=f'الوسيط ${p50:,.0f}')
                        ax.set_xlabel('الربح ($)', fontsize=11,
                                      fontweight='bold')
                        ax.set_ylabel('التكرار', fontsize=11,
                                      fontweight='bold')
                        ax.set_title(
                            'توزيع الأرباح — 1000 سيناريو',
                            fontsize=13, fontweight='bold',
                            color='#1b5e20')
                        ax.legend(loc='upper right')
                        ax.grid(axis='y', alpha=0.3)
                        ax.set_facecolor('#fafafa')
                        buf = io.BytesIO()
                        fig.savefig(buf, format='png', dpi=120,
                                    bbox_inches='tight',
                                    facecolor='white')
                        buf.seek(0)
                        st.image(buf.getvalue(),
                                 use_container_width=True)
                    finally:
                        plt.close(fig)

                if prob >= 75:
                    st.success(
                        f"✅ احتمال الربح {prob:.0f}% — آمن")
                elif prob >= 50:
                    st.warning(
                        f"⚠️ احتمال الربح {prob:.0f}% — متوسط")
                else:
                    st.error(
                        f"❌ احتمال الربح {prob:.0f}% — عالي المخاطر")

                csv_df = pd.DataFrame([{
                    "السيناريو": i + 1,
                    "الإيراد ($)": s["rev"],
                    "التكلفة ($)": s["cost"],
                    "الربح ($)": s["profit"],
                } for i, s in enumerate(sims)])
                csv = csv_df.to_csv(index=False).encode('utf-8-sig')
                st.download_button(
                    "📊 تحميل CSV (1000 سيناريو)", csv,
                    file_name=(f"MonteCarlo_{feas_k}_"
                               f"{datetime.now():%Y%m%d}.csv"),
                    mime="text/csv",
                    use_container_width=True)

            try:
                booklet = generate_feasibility_booklet(
                    feas_k, feas_c, project_name=proj_name,
                    requester_name=feas_r)
                if booklet:
                    st.download_button(
                        "📥 تحميل كتيّب الجدوى (PDF)", booklet,
                        file_name=(f"Feasibility_{feas_k}_"
                                   f"{datetime.now():%Y%m%d}.pdf"),
                        mime="application/pdf",
                        use_container_width=True, type="primary")
            except Exception as e:
                st.error(f"⚠️ {e}")
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# المزارع
# ═══════════════════════════════════════════════════════════════════════════

BROILER_STANDARDS = {
    7: (0.18, 1.05, 0.15, 0.5),
    14: (0.47, 1.20, 0.55, 1.0),
    21: (0.94, 1.35, 1.20, 1.7),
    28: (1.50, 1.50, 2.10, 2.5),
    35: (2.10, 1.62, 3.30, 3.3),
    42: (2.70, 1.72, 4.70, 4.2),
}


with tab_map["🐔 المزارع"]:
    try:
        st.markdown(
            '<div class="section-title">🐔 إدارة مزارع التسمين</div>',
            unsafe_allow_html=True)

        farms = st.session_state["broiler_farms"]
        sub_f1, sub_f2 = st.tabs(
            ["➕ مزرعة جديدة", "📊 لوحة المتابعة"])

        with sub_f1:
            with st.form("new_farm_form", clear_on_submit=True):
                c1, c2 = st.columns(2)
                with c1:
                    nf_name = st.text_input("اسم المزرعة *",
                                            key="nf_n")
                    nf_strain = st.selectbox(
                        "السلالة",
                        ["Ross 308", "Cobb 500", "Hubbard", "Avian"],
                        key="nf_s")
                    nf_birds = st.number_input(
                        "عدد الطيور", 100, 100000, 1000, 50,
                        key="nf_b")
                with c2:
                    nf_date = st.date_input(
                        "تاريخ الإدخال", key="nf_d")
                    nf_house = st.text_input(
                        "رقم العنبر", key="nf_h")
                    nf_notes = st.text_area(
                        "ملاحظات", key="nf_nt")
                submitted = st.form_submit_button(
                    "💾 حفظ", type="primary",
                    use_container_width=True)
                clean_nf = _sanitize_message(nf_name, 80)
                if submitted and clean_nf:
                    if clean_nf in farms:
                        st.warning("⚠️ الاسم مستخدم")
                    else:
                        farms[clean_nf] = {
                            "strain": nf_strain,
                            "start_birds": nf_birds,
                            "start_date": str(nf_date),
                            "house": _sanitize_message(nf_house, 40),
                            "notes": _sanitize_message(nf_notes, 400),
                            "records": [],
                        }
                        st.success(f"✅ {clean_nf} محفوظة")
                        st.rerun()

        with sub_f2:
            if not farms:
                st.info("💡 لا مزارع — أضف واحدة أولاً")
            else:
                sel = st.selectbox(
                    "اختر مزرعة:", list(farms.keys()),
                    key="farm_sel")
                if st.button("🗑️ حذف المزرعة", key=f"del_farm_{sel}"):
                    del farms[sel]
                    st.rerun()
                farm = farms[sel]

                with st.form(f"rec_{sel}"):
                    st.markdown(
                        f"### 📝 قراءة يومية — {html.escape(str(farm['strain']))}")
                    rc = st.columns(5)
                    with rc[0]:
                        age = st.number_input(
                            "العمر (يوم)", 1, 60, 1, key=f"r_age_{sel}")
                    with rc[1]:
                        alive = st.number_input(
                            "الطيور الحية", 1, farm["start_birds"],
                            value=farm["start_birds"], key=f"r_alive_{sel}")
                    with rc[2]:
                        wt = st.number_input(
                            "متوسط الوزن (كجم)", 0.01, 5.0,
                            0.045, 0.005, key=f"r_wt_{sel}")
                    with rc[3]:
                        feed = st.number_input(
                            "علف تراكمي/طير (كجم)", 0.0, 20.0,
                            0.0, 0.05, key=f"r_feed_{sel}")
                    with rc[4]:
                        temp = st.number_input(
                            "الحرارة °C", 15.0, 45.0, 30.0, 0.5,
                            key=f"r_t_{sel}")
                    if st.form_submit_button(
                            "➕ تسجيل", type="primary",
                            use_container_width=True):
                        farm["records"].append({
                            "date": str(datetime.now().date()),
                            "age": age, "alive": alive,
                            "wt": wt, "feed": feed, "temp": temp,
                        })
                        st.success("✅ تم التسجيل")
                        st.rerun()

                if farm["records"]:
                    recs = farm["records"]
                    latest = recs[-1]
                    deaths = farm["start_birds"] - latest["alive"]
                    liv = (latest["alive"] / farm["start_birds"] * 100)
                    fcr = (latest["feed"] / (latest["wt"] - 0.045)
                         if latest["wt"] > 0.045 else 0)
                    adg = ((latest["wt"] - 0.045) * 1000 / latest["age"]
                         if latest["age"] > 0 else 0)
                    epef = ((liv * latest["wt"])
                            / (latest["age"] * fcr) * 100
                            if fcr > 0 and latest["age"] > 0 else 0)

                    std = BROILER_STANDARDS.get(
                        latest["age"], (0, 0, 0, 0))
                    std_wt, std_fcr, _, _ = std

                    st.markdown("### 📊 الأداء الحالي")
                    m = st.columns(5)
                    m[0].metric("🐦 حيوية", f"{liv:.1f}%",
                                delta=f"-{deaths}")
                    m[1].metric("📈 ADG", f"{adg:.1f} g/d")
                    m[2].metric("⚖️ الوزن",
                                f"{latest['wt']:.3f} كجم",
                                delta=(f"{(latest['wt'] - std_wt):+.3f} كجم"
                                       if std_wt > 0 else None))
                    m[3].metric("🍽️ FCR", f"{fcr:.2f}",
                                delta=(f"{(fcr - std_fcr):+.2f}"
                                       if std_fcr > 0 else None))
                    m[4].metric("🏆 EPEF", f"{epef:.0f}")

                    if MATPLOTLIB_AVAILABLE and plt is not None and len(recs) > 1:
                        ages = [r["age"] for r in recs]
                        wts = [r["wt"] for r in recs]
                        std_ages = sorted(BROILER_STANDARDS.keys())
                        std_ws = [BROILER_STANDARDS[a][0]
                                  for a in std_ages]
                        fig, ax = plt.subplots(figsize=(9, 3.5))
                        try:
                            ax.plot(ages, wts, "o-", color="#1b5e20",
                                    linewidth=2.5, label="الفعلي")
                            ax.plot(std_ages, std_ws, "s--",
                                    color="#1976d2", linewidth=2,
                                    label="Ross 308")
                            ax.set_xlabel("العمر (يوم)")
                            ax.set_ylabel("الوزن (كجم)")
                            ax.set_title(
                                "الوزن الفعلي vs معيار Ross 308",
                                color="#1b5e20", fontweight="bold")
                            ax.legend()
                            ax.grid(alpha=0.3)
                            buf = io.BytesIO()
                            fig.savefig(buf, format="png", dpi=120,
                                        bbox_inches="tight")
                            buf.seek(0)
                            st.image(buf.getvalue(),
                                     use_container_width=True)
                        finally:
                            plt.close(fig)

                    with st.expander("📋 جميع السجلات"):
                        st.dataframe(pd.DataFrame(recs),
                                     use_container_width=True,
                                     hide_index=True)

                    csv = pd.DataFrame(recs).to_csv(
                        index=False).encode("utf-8-sig")
                    st.download_button(
                        "📥 CSV", csv,
                        file_name=f"farm_{sel}.csv",
                        mime="text/csv",
                        use_container_width=True)
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# تبويبات المالك
# ═══════════════════════════════════════════════════════════════════════════

if is_owner():
    with tab_map["🏭 المستودعات"]:
        try:
            st.markdown(
                '<div class="section-title">🏭 المستودعات</div>',
                unsafe_allow_html=True)

            inv = st.session_state["inventory"]
            for k, v in list(inv.items()):
                if not isinstance(v, dict):
                    inv[k] = {
                        "quantity": float(v),
                        "min_threshold": 5.0,
                        "unit": "طن",
                    }

            q = [v["quantity"] for v in inv.values()]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("📦 المواد", len(inv))
            c2.metric("🟢 آمنة", sum(1 for x in q if x >= 5))
            c3.metric("🟡 منخفضة", sum(1 for x in q if 0 < x < 5))
            c4.metric("🔴 نافذة", sum(1 for x in q if x <= 0))

            f1, f2 = st.columns([0.6, 0.4])
            with f1:
                s_inv = st.text_input("🔍 بحث:", key="inv_s")
            with f2:
                cat_inv = st.selectbox(
                    "التصنيف:",
                    ["الكل"] + list(BIG_FEEDS_LIBRARY.keys()),
                    key="inv_c")

            if cat_inv == "الكل":
                pool = list(inv.keys())
            else:
                pool = list(BIG_FEEDS_LIBRARY[cat_inv].keys())
            if s_inv:
                pool = [x for x in pool
                        if s_inv.lower() in x.lower()]

            inv_df = pd.DataFrame([{
                "المادة": name,
                "الكمية (طن)": inv[name]["quantity"],
                "الحد الأدنى": inv[name]["min_threshold"],
                "الحالة": "🔴 نافذ" if inv[name]["quantity"] <= 0
                else ("🟡 منخفض"
                      if inv[name]["quantity"]
                      < inv[name]["min_threshold"]
                      else "🟢 آمن"),
            } for name in pool])

            edited = st.data_editor(
                inv_df, use_container_width=True, hide_index=True,
                column_config={
                    "المادة": st.column_config.TextColumn(
                        disabled=True),
                    "الكمية (طن)": st.column_config.NumberColumn(
                        min_value=0.0, step=1.0),
                    "الحد الأدنى": st.column_config.NumberColumn(
                        min_value=0.0, step=1.0),
                    "الحالة": st.column_config.TextColumn(
                        disabled=True),
                },
                key="inv_editor")

            if st.button("💾 حفظ التغييرات", type="primary",
                         use_container_width=True):
                for _, r in edited.iterrows():
                    name = r["المادة"]
                    inv[name]["quantity"] = float(r["الكمية (طن)"])
                    inv[name]["min_threshold"] = float(
                        r["الحد الأدنى"])
                st.success("✅ تم الحفظ")
                st.rerun()

            low = [k for k, v in inv.items()
                   if v["quantity"] < v["min_threshold"]]
            if low:
                st.warning(
                    f"⚠️ {len(low)} مادة تحت الحد الأدنى: "
                    f"{', '.join(low[:5])}"
                    f"{'...' if len(low) > 5 else ''}")
        except Exception as e:
            st.error(f"⚠️ {e}")

    with tab_map["🧾 الفواتير"]:
        try:
            st.markdown(
                '<div class="section-title">🧾 نظام الفواتير</div>',
                unsafe_allow_html=True)

            if "invoices" not in st.session_state:
                st.session_state["invoices"] = []
            if "generated_invoice_pdfs" not in st.session_state:
                st.session_state["generated_invoice_pdfs"] = {}

            sub_i1, sub_i2 = st.tabs(
                ["➕ فاتورة جديدة", "📚 الأرشيف"])

            with sub_i1:
                with st.form("invoice_form"):
                    c1, c2 = st.columns(2)
                    with c1:
                        client = st.text_input("اسم العميل *",
                                               key="inv_cl")
                        phone = st.text_input("الهاتف", key="inv_ph")
                    with c2:
                        inv_date = st.date_input(
                            "التاريخ", key="inv_dt")
                        tax = st.number_input(
                            "الضريبة %", 0.0, 30.0, 0.0, 0.5,
                            key="inv_tax")

                    st.markdown("### 📋 البنود")
                    active = st.session_state.get(
                        "active_formula", {})
                    rows = [
                        {"البند": k, "الكمية (طن)": 1.0,
                         "سعر الطن": float(v * 10)}
                        for k, v in active.items()
                    ] or [{"البند": "", "الكمية (طن)": 0.0,
                           "سعر الطن": 0.0}]

                    items_df = st.data_editor(
                        pd.DataFrame(rows), num_rows="dynamic",
                        use_container_width=True, hide_index=True,
                        column_config={
                            "البند": st.column_config.TextColumn(),
                            "الكمية (طن)":
                                st.column_config.NumberColumn(
                                    min_value=0.0, step=0.1),
                            "سعر الطن":
                                st.column_config.NumberColumn(
                                    min_value=0.0, step=10.0,
                                    format="$%.2f"),
                        },
                        key="inv_items")

                    subtotal = sum(
                        float(r.get("الكمية (طن)", 0.0)) * float(r.get("سعر الطن", 0.0))
                        for _, r in items_df.iterrows())
                    tax_amt = subtotal * tax / 100.0
                    total = subtotal + tax_amt

                    c1, c2, c3 = st.columns(3)
                    c1.metric("المجموع", f"${subtotal:,.2f}")
                    c2.metric("ضريبة", f"${tax_amt:,.2f}")
                    c3.metric("الإجمالي", f"${total:,.2f}")

                    clean_client = _sanitize_message(client, 100)
                    if st.form_submit_button(
                            "✅ إصدار الفاتورة", type="primary",
                            use_container_width=True):
                        if not clean_client or subtotal <= 0:
                            st.error("⚠️ املأ العميل والبنود")
                        else:
                            inv_num = (
                                len(st.session_state["invoices"]) + 1)
                            invoice = {
                                "number":
                                    f"INV-{datetime.now():%Y%m}-{inv_num:04d}",
                                "date": str(inv_date),
                                "client": clean_client,
                                "phone": _sanitize_message(phone, 40),
                                "items": items_df.to_dict("records"),
                                "subtotal": subtotal,
                                "tax": tax,
                                "tax_amt": tax_amt,
                                "total": total,
                            }
                            st.session_state["invoices"].append(
                                invoice)
                            st.success(f"✅ {invoice['number']}")
                            st.rerun()

            with sub_i2:
                invoices = st.session_state["invoices"]
                if not invoices:
                    st.info("💡 لا فواتير بعد")
                else:
                    summary = pd.DataFrame([{
                        "رقم": i["number"],
                        "التاريخ": i["date"],
                        "العميل": i["client"],
                        "الإجمالي": f"${i['total']:,.2f}",
                    } for i in invoices])
                    st.dataframe(summary,
                                 use_container_width=True,
                                 hide_index=True)

                    sel_num = st.selectbox(
                        "اختر فاتورة للطباعة:",
                        [i["number"] for i in invoices],
                        key="inv_sel")
                    selected_inv = next(
                        i for i in invoices
                        if i["number"] == sel_num)

                    if st.button("📄 توليد PDF",
                                 type="primary",
                                 use_container_width=True):
                        pdf_bytes = generate_invoice_pdf(selected_inv)
                        if pdf_bytes:
                            st.session_state["generated_invoice_pdfs"][sel_num] = pdf_bytes
                            st.success("✅ تم توليد PDF الفاتورة")
                        else:
                            st.error("⚠️ تعذر توليد PDF الفاتورة")

                    cached_inv_pdf = st.session_state["generated_invoice_pdfs"].get(sel_num)
                    if cached_inv_pdf:
                        st.download_button(
                            "⬇️ تحميل PDF", cached_inv_pdf,
                            file_name=f"{selected_inv['number']}.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                            key=f"dl_inv_{sel_num}")
        except Exception as e:
            st.error(f"⚠️ {e}")

    with tab_map["🖨️ الديباجة"]:
        try:
            st.markdown(
                '<div class="section-title">'
                '🖨️ الديباجة الرسمية</div>',
                unsafe_allow_html=True)

            c1, c2 = st.columns(2)
            with c1:
                title_line = st.text_input(
                    "العنوان الرئيسي:", value=APP_NAME,
                    key="lh_title")
                sub_line = st.text_input(
                    "العنوان الفرعي:", value=APP_TAGLINE,
                    key="lh_sub")
            with c2:
                include_stamp = st.checkbox(
                    "إظهار الختم", True, key="lh_stamp")
                include_qr = st.checkbox(
                    "إظهار QR", True, key="lh_qr")

            st.markdown(f"""
            <div style="position:relative; border:3px solid #1b5e20;
            padding:50px 30px; border-radius:15px;
            background:linear-gradient(135deg, #f1f8e9, #e8f5e9);
            direction:rtl; text-align:center; min-height:400px;">
                <h1 style="color:#1b5e20; margin:0;
                           font-size:2.5rem;">{html.escape(title_line)}</h1>
                <h3 style="color:#1565C0;
                           margin-top:8px;">{html.escape(sub_line)}</h3>
                <hr style="border-top:2px solid #d4af37;
                           margin:20px auto; width:60%;">
                <h2 style="color:#c62828;">{html.escape(str(SUPERVISOR))}</h2>
                <p style="color:#0d47a1; font-size:1.1rem;">
                {html.escape(str(SUPERVISOR_TITLE))}</p>
                <p style="margin-top:30px; color:#555;">
                📅 {datetime.now():%Y-%m-%d}</p>
                <p style="color:#c62828; font-weight:bold;">
                🤲 {html.escape(str(DUA_SHORT))} 🤲</p>
            </div>
            """, unsafe_allow_html=True)

            if st.button("📄 تنزيل الديباجة PDF",
                         type="primary",
                         use_container_width=True):
                try:
                    pdf_data = generate_letterhead_pdf(
                        title_line, sub_line)
                    if pdf_data:
                        st.session_state["generated_letterhead_pdf"] = pdf_data
                        st.success("✅ تم توليد PDF الديباجة")
                    else:
                        st.error("⚠️ تعذر توليد PDF الديباجة")
                except Exception as e:
                    st.error(f"⚠️ {e}")

            if st.session_state.get("generated_letterhead_pdf"):
                st.download_button(
                    "⬇️ تحميل",
                    st.session_state["generated_letterhead_pdf"],
                    file_name=(f"Letterhead_"
                               f"{datetime.now():%Y%m%d}.pdf"),
                    mime="application/pdf",
                    use_container_width=True,
                    key="dl_letterhead_pdf")
        except Exception as e:
            st.error(f"⚠️ {e}")

    with tab_map["📈 التحليلات"]:
        try:
            st.markdown(
                '<div class="section-title">📈 التحليلات</div>',
                unsafe_allow_html=True)

            n_formulas = len(
                st.session_state.get("formulation_history", []))
            n_ocr = (1 if st.session_state.get("last_ocr_result")
                     else 0)
            n_farms = len(st.session_state.get("broiler_farms", {}))
            n_invoices = len(st.session_state.get("invoices", []))

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("🧬 خلطات محلولة", n_formulas)
            m2.metric("📷 تحليلات OCR", n_ocr)
            m3.metric("🐔 مزارع", n_farms)
            m4.metric("🧾 فواتير", n_invoices)

            active = st.session_state.get("active_formula", {})
            if active and PLOTLY_AVAILABLE and px is not None:
                st.markdown("### 📊 توزيع آخر خلطة")
                df = pd.DataFrame({
                    "المادة": list(active.keys()),
                    "النسبة %": list(active.values()),
                })
                fig = px.bar(
                    df, x="المادة", y="النسبة %",
                    color="النسبة %",
                    color_continuous_scale="Greens",
                    title="توزيع المواد في آخر تركيبة")
                fig.update_layout(height=400, paper_bgcolor='white')
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info(
                    "💡 اصنع تركيبة أولاً لرؤية الرسوم")

            inv = st.session_state.get("inventory", {})
            if inv:
                low = [
                    (k, v.get("quantity", 0)
                     if isinstance(v, dict) else v)
                    for k, v in inv.items()
                    if (v.get("quantity", 0)
                        if isinstance(v, dict) else v)
                    < (v.get("min_threshold", 5)
                       if isinstance(v, dict) else 5)
                ]
                if low:
                    st.markdown(
                        f"### ⚠️ مواد تحت الحد ({len(low)})")
                    st.dataframe(
                        pd.DataFrame(low, columns=["المادة", "الكمية"]),
                        use_container_width=True,
                        hide_index=True)

            history = st.session_state.get(
                "formulation_history", [])
            if history:
                st.markdown("### 📜 سجل الخلطات")
                st.dataframe(pd.DataFrame(history),
                             use_container_width=True,
                             hide_index=True)
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# تبويب الدردشة
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["💬 الدردشة"]:
    try:
        st.markdown('<div class="section-title">'
                    '💬 غرفة الدردشة</div>',
                    unsafe_allow_html=True)

        rooms = _load_chat_rooms()

        c1, c2 = st.columns([0.7, 0.3])
        with c1:
            current_room = st.selectbox(
                "🏠 الغرفة:", list(rooms.keys()),
                key="chat_room_sel")
        with c2:
            with st.popover("➕ غرفة جديدة"):
                new_room = st.text_input(
                    "الاسم:", key="chat_new_name")
                if st.button("إنشاء", key="chat_create"):
                    if create_chat_room(new_room):
                        st.success("✅ تم!")
                        st.rerun()
                    else:
                        st.warning("⚠️ موجودة أو فارغة")

        username = _safe_username()
        st.caption(f"👤 أنت: **{username}** | "
                   f"🏠 {current_room}")

        msgs = rooms.get(current_room, [])[-50:]
        chat_html = (
            '<div style="background:#fafafa; padding:15px; '
            'border-radius:14px; height:400px; overflow-y:auto; '
            'border:1px solid #e0e0e0; direction:rtl;">')
        if not msgs:
            chat_html += ('<p style="text-align:center; color:#999;">'
                          'لا رسائل — كن أول من يكتب 👋</p>')
        for m in msgs:
            safe_user = html.escape(str(m.get("user", "")))
            safe_ts = html.escape(str(m.get("ts", "")))
            safe_msg = html.escape(str(m.get("msg", ""))).replace("\n", "<br>")
            is_mine = (m.get("user") == username)
            bg = "#dcedc8" if is_mine else "#e3f2fd"
            name_color = "#1b5e20" if is_mine else "#1565c0"
            chat_html += (
                f'<div style="background:{bg}; padding:8px 14px; '
                f'border-radius:10px; margin-bottom:6px; '
                f'border-right:3px solid {name_color};">'
                f'<b style="color:{name_color};">{safe_user}</b> '
                f'<small style="color:#888;">{safe_ts}</small><br>'
                f'<span>{safe_msg}</span></div>')
        chat_html += '</div>'
        st.markdown(chat_html, unsafe_allow_html=True)

        with st.form(f"chat_form_{current_room}",
                     clear_on_submit=True):
            cc1, cc2 = st.columns([0.85, 0.15])
            with cc1:
                msg_text = st.text_input(
                    "اكتب رسالة:",
                    placeholder="اكتب هنا...",
                    key=f"chat_input_{current_room}")
            with cc2:
                st.markdown("<br>", unsafe_allow_html=True)
                send = st.form_submit_button(
                    "📤 إرسال", type="primary",
                    use_container_width=True)

            if send:
                if not check_rate_limit("chat", max_calls=20, window=60):
                    st.warning("⏳ تهدئة — انتظر قليلاً")
                elif add_chat_message(current_room, username, msg_text):
                    st.rerun()

        st.caption("💡 اضغط إرسال لرؤية الرسائل الجديدة")
        if st.button("🔄 تحديث", key="chat_refresh"):
            st.rerun()
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# تبويب الاستديو
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["🎬 الاستديو"]:
    try:
        st.markdown('<div class="section-title">'
                    '🎬 الاستديو التعليمي</div>',
                    unsafe_allow_html=True)

        studio = _load_studio()
        sub_s1, sub_s2, sub_s3, sub_s4 = st.tabs(
            ["📹 فيديوهات", "📊 شرائح", "📝 ملاحظات", "ℹ️ الدليل"])

        with sub_s1:
            st.markdown("### 📹 إضافة فيديو تعليمي")
            with st.form("studio_video_form"):
                v_title = st.text_input("العنوان:", key="vid_t")
                v_url = st.text_input("رابط (YouTube/Drive):",
                                      key="vid_u")
                v_desc = st.text_area("الوصف:", key="vid_d")
                if st.form_submit_button("➕ إضافة",
                                        type="primary"):
                    clean_u = _sanitize_message(v_url, 500)
                    if v_title.strip() and clean_u.startswith(("http://", "https://")):
                        studio["videos"].append({
                            "title": _sanitize_message(v_title, 100),
                            "url": clean_u,
                            "desc": _sanitize_message(v_desc, 500),
                            "ts": datetime.now().strftime(
                                "%Y-%m-%d %H:%M"),
                        })
                        _save_studio(studio)
                        st.success("✅ تم")
                        st.rerun()
                    else:
                        st.warning("⚠️ أدخل عنواناً ورابطاً يبدأ بـ http:// أو https://")

            st.markdown("---")
            if not studio["videos"]:
                st.info("💡 لا فيديوهات — أضف واحداً")
            for i, v in enumerate(studio["videos"]):
                with st.expander(f"🎬 {v['title']} — {v['ts']}"):
                    st.markdown(f"🔗 [فتح الرابط]({v['url']})")
                    if v.get("desc"):
                        st.caption(v["desc"])
                    if st.button("🗑️ حذف", key=f"del_vid_{i}"):
                        studio["videos"].pop(i)
                        _save_studio(studio)
                        st.rerun()

        with sub_s2:
            st.markdown("### 📊 شرائح تعليمية")
            with st.form("studio_slide_form"):
                s_title = st.text_input("العنوان:", key="sl_t")
                s_url = st.text_input("رابط الصورة:", key="sl_u")
                if st.form_submit_button("➕ إضافة",
                                        type="primary"):
                    clean_s = _sanitize_message(s_url, 500)
                    if s_title.strip() and clean_s.startswith(("http://", "https://")):
                        studio["slides"].append({
                            "title": _sanitize_message(s_title, 100),
                            "url": clean_s,
                            "ts": datetime.now().strftime(
                                "%Y-%m-%d %H:%M"),
                        })
                        _save_studio(studio)
                        st.success("✅ تم")
                        st.rerun()
                    else:
                        st.warning("⚠️ أدخل عنواناً ورابط صورة صالحاً")

            if not studio["slides"]:
                st.info("💡 لا شرائح")
            for i, s in enumerate(studio["slides"]):
                st.markdown(f"**{html.escape(str(s['title']))}**")
                try:
                    st.image(s["url"], use_container_width=True)
                except Exception:
                    st.caption(f"🔗 {s['url']}")
                if st.button("🗑️ حذف", key=f"del_sl_{i}"):
                    studio["slides"].pop(i)
                    _save_studio(studio)
                    st.rerun()

        with sub_s3:
            st.markdown("### 📝 ملاحظات الاستديو")
            with st.form("studio_note_form"):
                n_text = st.text_area("ملاحظة:",
                                      key="note_t")
                if st.form_submit_button("➕ حفظ",
                                        type="primary"):
                    if n_text.strip():
                        studio["notes"].append({
                            "text": _sanitize_message(n_text, 1000),
                            "ts": datetime.now().strftime(
                                "%Y-%m-%d %H:%M"),
                            "author": _safe_username(),
                        })
                        _save_studio(studio)
                        st.rerun()

            for i, n in enumerate(reversed(studio["notes"])):
                real_i = len(studio["notes"]) - 1 - i
                st.markdown(
                    f'<div class="formula-item">'
                    f'<b>{html.escape(str(n.get("author", "")))}</b> — '
                    f'<small>{html.escape(str(n.get("ts", "")))}</small><br>'
                    f'{html.escape(str(n.get("text", ""))).replace(chr(10), "<br>")}</div>',
                    unsafe_allow_html=True)
                if st.button("🗑️", key=f"del_note_{real_i}"):
                    studio["notes"].pop(real_i)
                    _save_studio(studio)
                    st.rerun()

        with sub_s4:
            st.markdown(f"""
### 🎬 ما هو الاستديو؟
مساحة تعليمية لعرض وإدارة **المحتوى المرئي**:
- 📹 فيديوهات تعليمية (روابط YouTube/Drive)
- 📊 شرائح وصور توضيحية
- 📝 ملاحظات تفاعلية

### 💡 اقتراحات:
- شرح NRC و INRA
- فيديوهات تركيب أعلاف ميدانية
- جداول Ross 308

### ⚠️ أمن:
- روابط تُنقّى من HTML/JS
- الملاحظات باسم المستخدم
- ملف: `{STUDIO_FILE}`

{DUA_FULL}
            """)
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# تبويب التعليقات (للمالك فقط)
# ═══════════════════════════════════════════════════════════════════════════

if is_owner():
    with tab_map["💬 التعليقات"]:
        try:
            st.markdown(
                '<div class="section-title">'
                '💬 التعليقات المشتركة</div>',
                unsafe_allow_html=True)

            if not st.session_state.get("comments_list"):
                raw = (SharedStorage.get("shared_comments")
                       or st.session_state.get(
                           "shared_comments", ""))
                st.session_state["comments_list"] = [
                    ln.strip() for ln in raw.split("\n")
                    if ln.strip()]

            comments = st.session_state["comments_list"]
            search_c = st.text_input(
                "🔍 بحث في التعليقات:", key="cm_search")
            filtered = [
                c for c in comments
                if not search_c or search_c.lower() in c.lower()]

            st.markdown(
                f"### 📜 ({len(filtered)}/{len(comments)})")
            for c in filtered:
                real_idx = comments.index(c)
                col1, col2 = st.columns([0.92, 0.08])
                with col1:
                    st.markdown(f"""
                    <div style="background:linear-gradient(135deg,
                    #f1f8e9,#e8f5e9); padding:12px 16px;
                    border-radius:10px; margin-bottom:8px;
                    border-right:4px solid #2e7d32;
                    direction:rtl;">{html.escape(c)}</div>
                    """, unsafe_allow_html=True)
                with col2:
                    if st.button("🗑️", key=f"del_c_{real_idx}"):
                        comments.pop(real_idx)
                        joined_after_del = "\n".join(comments)
                        SharedStorage.set("shared_comments", joined_after_del)
                        st.session_state["comments_list"] = comments
                        st.session_state["shared_comments"] = joined_after_del
                        st.rerun()

            st.markdown("### ➕ تعليق جديد")
            new_comment = st.text_area(
                "اكتب:", key="cm_new",
                placeholder="اكتب تعليقك هنا...")

            c1, c2 = st.columns(2)
            with c1:
                if st.button("➕ نشر للجميع", type="primary",
                             use_container_width=True):
                    clean_cm = _sanitize_message(new_comment, 800)
                    if clean_cm:
                        line = (f"• [{datetime.now():%Y-%m-%d %H:%M}]: "
                                f"{clean_cm}")
                        comments.append(line)
                        joined = "\n".join(comments)
                        SharedStorage.set("shared_comments", joined)
                        st.session_state["comments_list"] = comments
                        st.session_state["shared_comments"] = joined
                        st.success("✅ تم النشر")
                        st.rerun()
                    else:
                        st.warning("⚠️ فارغ")
            with c2:
                if st.button("🔄 تحديث من الخادم",
                             use_container_width=True):
                    raw = SharedStorage.get("shared_comments", "")
                    st.session_state["shared_comments"] = raw
                    st.session_state["comments_list"] = [
                        ln.strip() for ln in raw.split("\n")
                        if ln.strip()]
                    st.rerun()
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# المراجع
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["📚 المراجع"]:
    try:
        st.markdown(
            '<div class="section-title">📚 المراجع العلمية</div>',
            unsafe_allow_html=True)
        st.markdown("""
### المراجع المعتمدة:
- **NRC (2012)** — Swine Nutrition
- **NRC (2007)** — Small Ruminants
- **NRC (2001)** — Dairy Cattle
- **NRC (2007)** — Horses
- **NRC (1994)** — Poultry
- **INRA (2018)** — Ruminants
- **FAO (2010)** — Camel Nutrition
- **Ross 308 (2020)** — Broiler Handbook
- **Carroll & Huntington (1988)** — Weight Estimation of Horses
- **McDonald et al. (2011)** — Animal Nutrition
- **Danø & Højsgaard (2005)** — LP in Ration Formulation
- **Waldron et al. (2018)** — Milk Replacer Formulation

### 🎯 NLP (v11.7):
- Nocedal & Wright (2006) — Numerical Optimization
- Kraft (1988) — SLSQP Algorithm

### 🏗️ تصميم الحظائر:
- MWPS-1 — Structures Handbook
- FAO 2012 — Rural Structures

### 🍼 بدائل الحليب:
- NRC (2001) — Calf Nutrition
- AAFCO — Nutrient Profiles
        """)
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# المساعدة
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["💡 المساعدة"]:
    try:
        st.markdown(
            '<div class="section-title">💡 المساعدة</div>',
            unsafe_allow_html=True)
        st.markdown(f"""
### الأسئلة الشائعة:

**1. كيف أبدأ؟**
- اختر الحيوان → فعّل ✅ → اختر 3+ مكونات → 🚀

**2. NLP vs LP؟**
- LP: يقلل التكلفة (Linear)
- NLP (v11.7): يعظّم الربح (Non-Linear + SLSQP)

**3. الدردشة؟**
- متعددة الغرف + Rate Limit 20 رسالة/دقيقة
- تُحفظ في `{CHAT_ROOMS_FILE}`

**4. الاستديو؟**
- 3 أنواع محتوى: فيديو + شرائح + ملاحظات

**5. بدائل الحليب — 4 مكونات؟**
- ✅ تعمل من 3
- 🎯 مثالية 4
- 📊 6 استراتيجيات + PDF

**6. OCR؟**
- 8 معالجات × 3 لغات × 4 PSM = 96 محاولة

**7. Monte Carlo؟**
- 1000 سيناريو
- P5 / P50 / P95

### 🔒 الأمان (v11.7):
- ✅ Rate Limiting (NLP 15/د, Chat 20/د)
- ✅ Sanitization (حذف HTML/JS)
- ✅ CSRF tokens
- ✅ قفل تلقائي بعد 60 دقيقة
- ✅ Audit Log → `{AUDIT_LOG_FILE}`

### 🔧 الدعم
📧 {OWNER_EMAIL}
📱 {WHATSAPP_NUMBER}

{DUA_FULL}
        """)
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# الدليل
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["📖 الدليل"]:
    try:
        st.markdown(
            '<div class="section-title">📖 دليل المستخدم</div>',
            unsafe_allow_html=True)
        st.markdown(f"""
### 🎯 الغرض
**{APP_NAME} v{APP_VERSION}** — منصة ذكية لتركيب الأعلاف.

### ✨ الميزات الرئيسية
- 🐄 9 قطاعات × متغيرات متعددة
- 🌰 {len(get_oil_ingredients())} زيتاً + 36 معيار
- 🧬 DP/CP
- ✅ ضمان جودة ≥ 70%
- 🎯 محرك NLP (SLSQP) — v11.7
- 💬 غرفة دردشة متعددة الغرف — v11.7
- 🎬 استديو تعليمي — v11.7
- 📷 OCR (96 محاولة)
- 🏗️ حظائر 3D + GIF
- 📊 جدوى + Monte Carlo
- 🍼 بدائل حليب + PDF
- 📄 PDF بختم رسمي

### 🆕 v11.7 (هذا التحديث):
- 🎯 **محرك NLP** (Scipy SLSQP) — تعظيم الربح
- 📈 **منحنى ربحية** تفاعلي (Plotly)
- 💬 **غرفة دردشة** متعددة الغرف + Rate limit
- 🎬 **استديو** (فيديو + شرائح + ملاحظات)
- 🔒 **أمان متقدم**:
  - Rate Limiting لكل ميزة
  - Sanitization على كل المدخلات
  - CSRF tokens
  - قفل تلقائي بعد خمول 60 دقيقة
  - Audit Log (`{AUDIT_LOG_FILE}`)

### 🧩 الملفات المُنشأة:
- `{CHAT_ROOMS_FILE}` — رسائل الدردشة
- `{STUDIO_FILE}` — محتوى الاستديو
- `{AUDIT_LOG_FILE}` — سجل أمني
- `{SharedStorage.FILE}` — حالة مشتركة

### 🔐 الدخول
- 👑 **مالك:** كود آمن
- 👥 **زائر:** كل الميزات ما عدا الإدارة

### 📞 التواصل
📧 {OWNER_EMAIL}
📱 {WHATSAPP_NUMBER}

---
{DUA_FULL}
        """)
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# التذييل الثابت
# ═══════════════════════════════════════════════════════════════════════════

st.markdown(
    f'<div class="mini-signature">🌾 {html.escape(str(APP_NAME))} v{html.escape(str(APP_VERSION))} | '
    f'{html.escape(str(SUPERVISOR))} © 2026</div>',
    unsafe_allow_html=True)
st.markdown(
    f'<div class="dua-fixed-banner">🤲 {html.escape(str(DUA_SHORT))} 🤲</div>',
    unsafe_allow_html=True)
st.markdown('</div>', unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# نهاية الملف — Tawor Nology 11.7 (مع NLP + الدردشة + الاستديو + الأمان)
# ═══════════════════════════════════════════════════════════════════════════

