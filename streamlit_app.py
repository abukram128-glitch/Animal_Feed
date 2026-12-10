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
