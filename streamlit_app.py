# ═══════════════════════════════════════════════════════════════════════
# تاور نولجي TAWOR NOLOGY 11.11.0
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
# 🔤 إدارة الخطوط العربية ومعالجة النص (RTL) لـ PDF و Matplotlib والختم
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


def _shape_single_rtl_line(line: str) -> str:
    """تشكيل وربط سطر عربي واحد وضبط اتجاهه البصري من اليمين إلى اليسار."""
    if not line.strip() or not ARABIC_AVAILABLE:
        return line
    try:
        configuration = {
            "delete_harakat": False,
            "support_ligatures": True,
        }
        reshaper = arabic_reshaper.ArabicReshaper(configuration=configuration)
        reshaped = reshaper.reshape(line)
        return get_display(reshaped, base_dir="R")
    except Exception:
        try:
            return get_display(arabic_reshaper.reshape(line), base_dir="R")
        except Exception:
            return line


@lru_cache(maxsize=2000)
def _ar_cached(text: Optional[str]) -> str:
    if text is None:
        return ""
    s = str(text)
    if not s.strip() or not ARABIC_AVAILABLE:
        return s
    # معالجة كل سطر على حدة لتجنب انقلاب ترتيب الأسطر في النصوص متعددة الأسطر
    if "\n" in s:
        return "\n".join(_shape_single_rtl_line(line) for line in s.split("\n"))
    return _shape_single_rtl_line(s)


def ar(text: Optional[str]) -> str:
    """تشكيل الحروف العربية وربطها وضبط اتجاهها من اليمين إلى اليسار."""
    return _ar_cached(text)


# ═══════════════════════════════════════════════════════════════════════
# 🌿 قواعد قيود الأعلاف والمجترات والمؤشرات المرجعية
# ═══════════════════════════════════════════════════════════════════════


@dataclass
class FeedConstraintRule:
    ingredient_id: str
    arabic_name: str
    local_name: str
    latin_name: str
    category: str  # "forage_plant" | "feed_ingredient" | "microalgae" | "ruminant_guideline"
    species_list: List[str]
    active_compounds: str
    min_pct: Optional[float] = None
    recommended_max_pct: Optional[float] = None
    hard_cap_pct: Optional[float] = None
    max_duration_days: Optional[int] = None
    risk_notes: str = ""
    action_on_violation: str = ""


RUMINANT_BENCHMARKS: Dict[str, Any] = {
    "rumen_temp_c": 39.0,
    "rumen_ph_min": 6.2,
    "rumen_ph_max": 7.0,
    "min_ndf_dm_pct": 28.0,
    "ca_to_p_ratio_min": 1.5,
    "ca_to_p_ratio_max": 2.0,
    "water_l_per_day": {
        "lactating_ewe": (8.0, 10.0),
        "dairy_cow": (60.0, 100.0),
    },
    "dry_period_days": {
        "cattle": 60,
        "sheep": 45,
    },
    "winter_energy_increase_pct": (10.0, 15.0),
    "grass_tetany_mgo_g_per_cow_day": (30.0, 50.0),
}


RULES: List[FeedConstraintRule] = [
    FeedConstraintRule(
        ingredient_id="alfalfa_hay_fresh",
        arabic_name="البرسيم الحجازي",
        local_name="البرسيم / برسيم الجزيرة",
        latin_name="Medicago sativa",
        category="forage_plant",
        species_list=["sheep", "goat", "cattle", "camel", "horse"],
        active_compounds="Coumestrol (فيتواستروجين)",
        min_pct=0.0,
        recommended_max_pct=25.0,
        hard_cap_pct=40.0,
        max_duration_days=60,
        risk_notes="زيادة النسبة عن 40% أو الرعي لأكثر من شهرين ترتبط باضطرابات تناسلية وتكيس المبايض أو الإجهاض.",
        action_on_violation="تقليل النسبة، خلطه مع القش أو تجفيفه، ومراقبة الأداء التناسلي.",
    ),
    FeedConstraintRule(
        ingredient_id="berseem_clover",
        arabic_name="البرسيم البلدي / النفل",
        local_name="النفل / برسيم بلدي",
        latin_name="Trifolium alexandrinum",
        category="forage_plant",
        species_list=["sheep", "goat", "cattle"],
        active_compounds="Formononetin, Biochanin A",
        min_pct=0.0,
        recommended_max_pct=25.0,
        hard_cap_pct=None,
        max_duration_days=60,
        risk_notes="الرعي الطويل (أكثر من شهرين) يرتبط باضطرابات الشياع والخصوبة؛ وفي موسم البرسيم الأخضر يُنتبه لتوازن المغنيسيوم.",
        action_on_violation="تحديد مدة الرعي وتنويع المرعى ومراقبة المغنيسيوم والألياف.",
    ),
    FeedConstraintRule(
        ingredient_id="fenugreek",
        arabic_name="الحلبة",
        local_name="الحلبة / حلبة بلدية",
        latin_name="Trigonella foenum-graecum",
        category="forage_plant",
        species_list=["cattle", "sheep", "goat", "camel"],
        active_compounds="Diosgenin",
        min_pct=0.0,
        recommended_max_pct=3.0,
        hard_cap_pct=None,
        risk_notes="الجرعات العالية قد تسبب اضطراباً هضمياً (إسهال) أو مخاطر أثناء الحمل.",
        action_on_violation="الالتزام بالنطاق المنخفض (2-3% حسب النص) ومراقبة الحالة الهضمية والحمل.",
    ),
    FeedConstraintRule(
        ingredient_id="colocynth",
        arabic_name="الحنظل",
        local_name="الحنظل / حنضل",
        latin_name="Citrullus colocynthis",
        category="forage_plant",
        species_list=["sheep", "goat", "cattle", "camel", "horse"],
        active_compounds="Cucurbitacin",
        min_pct=0.0,
        recommended_max_pct=0.0,
        hard_cap_pct=0.0,
        risk_notes="خطر سمية عالية وإجهاض أو نفوق؛ يُمنع رعي الحيوانات عليه خاصة الحوامل.",
        action_on_violation="استبعاد فوري من العليقة والمرعى وتقييم بيطري عاجل.",
    ),
    FeedConstraintRule(
        ingredient_id="calotropis",
        arabic_name="العشر",
        local_name="العشر",
        latin_name="Calotropis procera",
        category="forage_plant",
        species_list=["sheep", "goat", "cattle", "camel", "horse"],
        active_compounds="Calotropin",
        min_pct=0.0,
        recommended_max_pct=0.0,
        hard_cap_pct=0.0,
        risk_notes="مركبات سامة ترتبط بالتسمم والإجهاض والنفوق.",
        action_on_violation="منع الرعي أو الإدخال في العليقة ومراقبة الحيوانات المعرضة.",
    ),
    FeedConstraintRule(
        ingredient_id="soybean_meal",
        arabic_name="كسب فول الصويا",
        local_name="كسب فول الصويا",
        latin_name="Glycine max",
        category="feed_ingredient",
        species_list=["broiler", "layer", "sheep", "goat", "cattle"],
        active_compounds="Genistein, Daidzein",
        min_pct=0.0,
        recommended_max_pct=25.0,
        hard_cap_pct=30.0,
        risk_notes="تجاوز 30% في العلف قد يرتبط باضطرابات مبيضية أو تناسلية في النعاج حسب النص.",
        action_on_violation="مراجعة توازن الأحماض الأمينية وتخفيض النسبة ضمن الحدود المصممة.",
    ),
    FeedConstraintRule(
        ingredient_id="cottonseed_cake",
        arabic_name="كسب القطن",
        local_name="كسب القطن / أمباز",
        latin_name="Gossypium hirsutum",
        category="feed_ingredient",
        species_list=["broiler", "layer", "sheep", "goat", "cattle", "horse"],
        active_compounds="Gossypol",
        min_pct=0.0,
        recommended_max_pct=10.0,
        hard_cap_pct=15.0,
        risk_notes="الجوسيبول يرتبط بانخفاض الخصوبة في الذكور وتأثر الأداء في الإناث والدواجن؛ الحد المذكور <10% للذكور و<15% للإناث.",
        action_on_violation="خفض النسبة فوراً، مراجعة عمر وجنس الحيوان، وتقييم الدعم الغذائي والبيطري.",
    ),
    FeedConstraintRule(
        ingredient_id="wheat_bran",
        arabic_name="الردة / النخالة",
        local_name="الردة / النخالة",
        latin_name="Triticum aestivum",
        category="feed_ingredient",
        species_list=["broiler", "layer", "sheep", "goat", "cattle", "camel", "horse"],
        active_compounds="Weak phytoestrogens / Phytate phosphorus",
        min_pct=0.0,
        recommended_max_pct=20.0,
        hard_cap_pct=None,
        risk_notes="الإفراط قد يخل بتوازن الكالسيوم والفوسفور ويؤثر على الأداء والخصوبة.",
        action_on_violation="ضبط نسبة الكالسيوم المتاح في الخلطة وتقليل النخالة.",
    ),
    FeedConstraintRule(
        ingredient_id="spirulina_powder",
        arabic_name="السبيرولينا",
        local_name="سبيرولينا",
        latin_name="Arthrospira platensis / Spirulina platensis",
        category="microalgae",
        species_list=["broiler", "layer"],
        active_compounds="Phycocyanin, Carotenoids, Protein",
        min_pct=0.5,
        recommended_max_pct=1.5,
        hard_cap_pct=3.0,
        risk_notes="زيادة الجرعة قد تسبب إسهالاً، تغير لون الزرق، ضعف الاستساغة، أو ارتفاع التكلفة.",
        action_on_violation="البدء تدريجياً (0.5% لمدة 7 أيام) والالتزام بالحد الموصى به (وبحد أقصى 3% مطلقاً).",
    ),
    FeedConstraintRule(
        ingredient_id="chlorella_powder",
        arabic_name="الكلوريلا",
        local_name="كلوريلا",
        latin_name="Chlorella vulgaris",
        category="microalgae",
        species_list=["broiler", "layer"],
        active_compounds="Chlorophyll, Carotenoids, Polysaccharides",
        min_pct=0.5,
        recommended_max_pct=1.0,
        hard_cap_pct=3.0,
        risk_notes="الجرعات المرتفعة ترفع التكلفة وقد تؤثر على الاستساغة أو القوام الهضمي.",
        action_on_violation="ضبط النسبة بين 0.5 و1% وعدم تجاوز السقف الأقصى.",
    ),
    FeedConstraintRule(
        ingredient_id="schizochytrium_powder",
        arabic_name="الشيزوكيتريوم",
        local_name="شيزوكيتريوم",
        latin_name="Schizochytrium sp.",
        category="microalgae",
        species_list=["broiler", "layer"],
        active_compounds="DHA (Omega-3)",
        min_pct=0.5,
        recommended_max_pct=2.0,
        hard_cap_pct=3.0,
        risk_notes="الإفراط يرفع كلفة العليقة وقد يؤثر على الاستساغة أو ثبات الدهون عند سوء التخزين.",
        action_on_violation="الالتزام بالنطاق الموصى به وتخزين المنتج في مكان بارد ومظلم وجاف.",
    ),
    FeedConstraintRule(
        ingredient_id="haematococcus_powder",
        arabic_name="الهيماتوكوكوس",
        local_name="هيماتوكوكوس",
        latin_name="Haematococcus pluvialis",
        category="microalgae",
        species_list=["broiler", "layer"],
        active_compounds="Astaxanthin",
        min_pct=0.1,
        recommended_max_pct=0.3,
        hard_cap_pct=3.0,
        risk_notes="مادة مركزة للصبغة ومضادات الأكسدة؛ زيادتها غير مبررة اقتصادياً.",
        action_on_violation="الالتزام بالجرعة المنخفضة الموصى بها والتحقق من ثبات الصبغة.",
    ),
    FeedConstraintRule(
        ingredient_id="microalgae_blend",
        arabic_name="خليط طحالب دقيقة",
        local_name="خليط طحالب",
        latin_name="Microalgae blend",
        category="microalgae",
        species_list=["broiler", "layer"],
        active_compounds="Carotenoids, Omega-3, Bioactive compounds",
        min_pct=1.0,
        recommended_max_pct=2.0,
        hard_cap_pct=3.0,
        risk_notes="تجاوز الحدود يرفع التكلفة وقد يسبب اضطرابات هضمية أو نقص استهلاك العلف.",
        action_on_violation="تخفيض النسبة إلى الحد الموصى به ومراقبة استهلاك العلف والنفوق.",
    ),
]


def rules_to_dataframe(rules: List[FeedConstraintRule] = RULES) -> pd.DataFrame:
    return pd.DataFrame([r.__dict__ for r in rules])


def validate_ration(
    ration_pct: Dict[str, float],
    species: str,
    sex: str = "mixed",  # "male" | "female" | "mixed" | "pregnant" | "lactating"
    heat_stress: bool = False,
    exposure_days: Optional[int] = None,
    ndf_dm_pct: Optional[float] = None,
    ca_pct: Optional[float] = None,
    p_pct: Optional[float] = None,
    rules: List[FeedConstraintRule] = RULES,
) -> List[dict]:
    """
    يتحقق من نسب المكونات (%) وبعض المؤشرات التغذوية الأساسية للمجترات والدواجن.
    """
    rule_map = {r.ingredient_id: r for r in rules}
    alerts = []

    if ndf_dm_pct is not None and species in ("sheep", "goat", "cattle", "camel"):
        min_ndf = RUMINANT_BENCHMARKS["min_ndf_dm_pct"]
        if ndf_dm_pct < min_ndf:
            alerts.append({
                "ingredient_id": "rumen_ndf",
                "arabic_name": "ألياف المادة الجافة (NDF)",
                "level": "critical",
                "message": f"ألياف NDF ({ndf_dm_pct}%) أقل من الحد المذكور ({min_ndf}%)؛ خطر انخفاض pH الكرش والحموضة تحت السريرية.",
            })

    if ca_pct is not None and p_pct is not None and p_pct > 0:
        ratio = ca_pct / p_pct
        low, high = RUMINANT_BENCHMARKS["ca_to_p_ratio_min"], RUMINANT_BENCHMARKS["ca_to_p_ratio_max"]
        if ratio < low or ratio > high:
            alerts.append({
                "ingredient_id": "ca_p_ratio",
                "arabic_name": "نسبة الكالسيوم إلى الفوسفور",
                "level": "warning",
                "message": f"نسبة الكالسيوم للفوسفور ({ratio:.2f}:1) خارج النطاق القياسي المذكور ({low} إلى {high}:1).",
            })

    for ing_id, pct in ration_pct.items():
        if ing_id not in rule_map:
            alerts.append({
                "ingredient_id": ing_id,
                "level": "info",
                "message": "المكون غير مسجل ضمن جدول القيود الحالي.",
            })
            continue

        rule = rule_map[ing_id]
        effective_rec_max = rule.recommended_max_pct

        if ing_id == "cottonseed_cake" and sex == "male":
            effective_rec_max = 10.0
        elif ing_id == "cottonseed_cake" and sex in ("female", "pregnant", "lactating"):
            effective_rec_max = 15.0

        if rule.category == "microalgae" and heat_stress and effective_rec_max is not None:
            effective_rec_max = round(effective_rec_max * 0.8, 3)

        if species not in rule.species_list:
            alerts.append({
                "ingredient_id": ing_id,
                "arabic_name": rule.arabic_name,
                "level": "warning",
                "message": f"النوع الحيواني ({species}) غير مدرج صراحة في قاعدة هذا المكون.",
            })

        if rule.hard_cap_pct is not None and pct > rule.hard_cap_pct:
            alerts.append({
                "ingredient_id": ing_id,
                "arabic_name": rule.arabic_name,
                "level": "critical",
                "message": f"تجاوز السقف الأقصى ({pct}% > {rule.hard_cap_pct}%). {rule.risk_notes} | الإجراء: {rule.action_on_violation}",
            })
        elif effective_rec_max is not None and pct > effective_rec_max:
            alerts.append({
                "ingredient_id": ing_id,
                "arabic_name": rule.arabic_name,
                "level": "warning",
                "message": f"تجاوز النسبة الموصى بها ({pct}% > {effective_rec_max}%). {rule.risk_notes} | الإجراء: {rule.action_on_violation}",
            })

        if rule.max_duration_days is not None and exposure_days is not None and exposure_days > rule.max_duration_days:
            alerts.append({
                "ingredient_id": ing_id,
                "arabic_name": rule.arabic_name,
                "level": "warning",
                "message": f"تجاوز المدة الموصى بها ({exposure_days} يوم > {rule.max_duration_days} يوم). {rule.risk_notes}",
            })

    return alerts


def _map_species_to_rule_key(animal_type: str, production_type: str = "") -> str:
    mapping = {
        "أغنام": "sheep",
        "ماعز": "goat",
        "أبقار": "cattle",
        "إبل": "camel",
        "خيول": "horse",
    }
    if animal_type in mapping:
        return mapping[animal_type]
    if animal_type == "دواجن":
        return "layer" if "بياض" in production_type else "broiler"
    return animal_type.strip().lower()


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
    SE: float = 65.0
    CP: float = 16.0
    DP: float = 12.0


def _fallback_animal_limits(animal_type: str) -> Dict[str, Tuple[float, float]]:
    return {}


def _fallback_oil_ingredients() -> Set[str]:
    return {"زيت صويا", "زيت ذرة", "زيت نباتي", "دهن حيواني"}


def _fallback_oil_standard(key: str) -> Dict[str, float]:
    return {"min": 0.0, "max": 5.0}


def _get_requirement_for_nlp(animal_type: str, production_type: str) -> Dict[str, float]:
    try:
        req = None
        if animal_type == "أبقار" and "get_cattle_requirements" in globals():
            req = globals()["get_cattle_requirements"](production_type)
        elif animal_type == "أغنام" and "get_sheep_requirements" in globals():
            req = globals()["get_sheep_requirements"](production_type, is_male=True)
        elif animal_type == "ماعز" and "get_goat_requirements" in globals():
            req = globals()["get_goat_requirements"](production_type, is_male=False)
        elif animal_type == "إبل" and "get_camel_requirements" in globals():
            req = globals()["get_camel_requirements"](production_type)
        elif animal_type == "خيول" and "get_horse_requirements" in globals():
            req = globals()["get_horse_requirements"](production_type)
        elif animal_type == "دواجن" and "get_poultry_requirements" in globals():
            req = globals()["get_poultry_requirements"](
                "بياض" if "بياض" in production_type else "لاحم"
            )
        elif animal_type == "سمان" and "get_quail_requirements" in globals():
            req = globals()["get_quail_requirements"](
                "بياض" if "بياض" in production_type else "لاحم"
            )
        elif animal_type == "أسماك" and "get_fish_requirements" in globals():
            req = globals()["get_fish_requirements"]("البلطي النيلي", production_type)
        elif animal_type == "أرانب" and "get_rabbit_requirements" in globals():
            req = globals()["get_rabbit_requirements"](production_type)
        if req is None:
            req = _FallbackReq()
        return {
            "ME": float(getattr(req, "SE", 65.0)) * 41.0,
            "CP": float(getattr(req, "CP", 16.0)),
            "DP": float(getattr(req, "DP", 12.0)),
        }
    except Exception:
        return {"ME": 3000.0, "CP": 18.0, "DP": 14.0}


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
# NLP محسّن (مع إصلاح تجميع التحذيرات والحدود ودمج فحص قيود الأعلاف)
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
    sex: str = "mixed",
    heat_stress: bool = False,
    exposure_days: Optional[int] = None,
    ndf_dm_pct: Optional[float] = None,
    ca_pct: Optional[float] = None,
    p_pct: Optional[float] = None,
) -> Dict[str, Any]:
    n = len(ingredient_names)
    if n < 2:
        return {"success": False, "message": "يلزم مكونان على الأقل"}
    if not SCIPY_AVAILABLE or minimize is None:
        return {"success": False, "message": "مكتبة SciPy غير متوفرة"}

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

    MIN_USE = 0.005
    limits_fn = globals().get("get_animal_limits", _fallback_animal_limits)
    oil_ings_fn = globals().get("get_oil_ingredients", _fallback_oil_ingredients)
    oil_std_fn = globals().get("get_oil_standard", _fallback_oil_standard)

    animal_limits = limits_fn(animal_type)
    bounds: List[Tuple[float, float]] = []
    for ing in ingredient_names:
        lim = animal_limits.get(ing)
        if lim:
            lb = max(MIN_USE, float(lim[0]) / 100.0)
            ub = min(float(max_per_ing), float(lim[1]) / 100.0)
        else:
            lb, ub = MIN_USE, float(max_per_ing)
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

    lp_warm = None
    if linprog is not None:
        try:
            A_ub = [list(-me_vals), list(-cp_vals)]
            b_ub = [-target_me * 0.90, -target_cp * 0.95]
            if oils_idx:
                oil_row = [1.0 if i in oils_idx else 0.0 for i in range(n)]
                A_ub.append(oil_row)
                b_ub.append(oil_max)
            if energy_idx and protein_idx:
                bal_row = [0.0] * n
                for i in energy_idx:
                    bal_row[i] = -1.0
                for i in protein_idx:
                    bal_row[i] = 1.0
                A_ub.append(bal_row)
                b_ub.append(-0.10)
            lp_res = linprog(
                np.zeros(n),
                A_ub=A_ub,
                b_ub=b_ub,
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
        except Exception:
            lp_warm = None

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
            mix1[e] = 0.60
            mix1[p] = 0.30
            others = [i for i in range(n) if i not in (e, p)]
            if others:
                for i in others:
                    mix1[i] = 0.10 / len(others)
            else:
                mix1[e] = 0.65
                mix1[p] = 0.35
            pts.append(mix1)
        rng = np.random.RandomState(42)
        for _ in range(3):
            p_ = rng.rand(n)
            p_ /= float(p_.sum())
            pts.append(p_)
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
    attempts_log = []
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
                best = (
                    res,
                    x_norm,
                    "عقوبات Penalty",
                    1.0,
                    float(np.dot(me_vals, x_norm)),
                    float(np.dot(cp_vals, x_norm)),
                )
                break
            except Exception:
                continue

    if not best:
        diag = _diagnose_nlp_failure(me_vals, cp_vals, bounds, target_me, target_cp)
        return {
            "success": False,
            "message": "لا يوجد حل",
            "diagnosis": diag,
            "attempts_log": attempts_log[-20:],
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

    e_share = sum(
        float(formula.get(ing, 0.0))
        for i, ing in enumerate(ingredient_names)
        if i in energy_idx
    )
    p_share = sum(
        float(formula.get(ing, 0.0))
        for i, ing in enumerate(ingredient_names)
        if i in protein_idx
    )
    if p_share > e_share:
        warnings_list.append(f"⚠️ بروتين ({p_share:.1f}%) > طاقة ({e_share:.1f}%)")

    rule_alerts = validate_ration(
        ration_pct=formula,
        species=_map_species_to_rule_key(animal_type, production_type),
        sex=sex,
        heat_stress=heat_stress,
        exposure_days=exposure_days,
        ndf_dm_pct=ndf_dm_pct,
        ca_pct=ca_pct,
        p_pct=p_pct,
    )
    for al in rule_alerts:
        if al.get("level") in ("critical", "warning"):
            warnings_list.append(f"🌿 {al.get('message', '')}")

    final_warning = "\n".join(warnings_list) if warnings_list else None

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
        "rule_alerts": rule_alerts,
        "animal_type": animal_type,
        "production_type": production_type,
        "attempts_log": attempts_log,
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
# ✅ v11.11.0 — شريط القياس بصورة حقيقية للحيوان وأسهم قياس دقيقة
# ═══════════════════════════════════════════════════════════════════════

WEIGHT_TAPE_CONFIG = {
    "أبقار": {
        "hg_min": 100.0,
        "hg_max": 260.0,
        "hg_default": 180.0,
        "bl_min": 100.0,
        "bl_max": 220.0,
        "bl_default": 150.0,
        "hg_label": "محيط الصدر (سم)",
        "bl_label": "طول الجسم (سم)",
        "hg_tip": "خلف الأرجل الأمامية مباشرة",
        "bl_tip": "من مقدمة الكتف إلى عظم الحوض",
        "source": "Schaeffer (1978)",
        "accuracy": "±5%",
        "calc": lambda hg, bl: (hg**2 * bl) / 10840.0,
    },
    "أغنام": {
        "hg_min": 40.0,
        "hg_max": 120.0,
        "hg_default": 75.0,
        "bl_min": 40.0,
        "bl_max": 100.0,
        "bl_default": 65.0,
        "hg_label": "محيط الصدر (سم)",
        "bl_label": "طول الجسم (سم)",
        "hg_tip": "خلف الأرجل الأمامية",
        "bl_tip": "من الكتف للحوض",
        "source": "Schaeffer (1978)",
        "accuracy": "±7%",
        "calc": lambda hg, bl: (hg**2 * bl) / 10840.0,
    },
    "ماعز": {
        "hg_min": 35.0,
        "hg_max": 110.0,
        "hg_default": 70.0,
        "bl_min": 35.0,
        "bl_max": 95.0,
        "bl_default": 62.0,
        "hg_label": "محيط الصدر (سم)",
        "bl_label": "طول الجسم (سم)",
        "hg_tip": "خلف الأرجل الأمامية",
        "bl_tip": "من الكتف للحوض",
        "source": "Schaeffer (1978)",
        "accuracy": "±7%",
        "calc": lambda hg, bl: (hg**2 * bl) / 10840.0,
    },
    "إبل": {
        "hg_min": 130.0,
        "hg_max": 280.0,
        "hg_default": 210.0,
        "bl_min": 100.0,
        "bl_max": 220.0,
        "bl_default": 155.0,
        "hg_label": "محيط الصدر (سم)",
        "bl_label": "طول الجسم (سم)",
        "hg_tip": "خلف السنام",
        "bl_tip": "من الصدر للذيل",
        "source": "FAO Camel (2010)",
        "accuracy": "±10%",
        "calc": lambda hg, bl: (hg**2 * bl) / 11880.0,
    },
    "خيول": {
        "hg_min": 120.0,
        "hg_max": 240.0,
        "hg_default": 175.0,
        "bl_min": 100.0,
        "bl_max": 210.0,
        "bl_default": 155.0,
        "hg_label": "محيط الصدر (سم)",
        "bl_label": "طول الجسم (سم)",
        "hg_tip": "خلف الكتف",
        "bl_tip": "من الكتف للمؤخرة",
        "source": "Carroll & Huntington (1988)",
        "accuracy": "±5%",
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
    return None


def draw_tape_guide(animal_type: str) -> Optional[io.BytesIO]:
    """رسم دليل شريط القياس بأسهم دقيقة فوق صورة فوتوغرافية حقيقية للحيوان."""
    if not MATPLOTLIB_AVAILABLE:
        return None
    try:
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
                    Rectangle(
                        (0, 0),
                        1,
                        1,
                        facecolor="black",
                        alpha=0.10,
                        transform=ax.transAxes,
                        zorder=2,
                    )
                )
                img_loaded = True
            except Exception:
                img_loaded = False

        if not img_loaded:
            ax.set_facecolor("#f4f6f4")
            ax.text(
                0.5,
                0.52,
                ar(f"تعذّر تحميل الصورة الحقيقية لـ ({animal_type}) — تأكد من الاتصال بالإنترنت"),
                ha="center",
                va="center",
                fontsize=18,
                transform=ax.transAxes,
                color="#b71c1c",
                fontweight="bold",
                fontproperties=fp,
            )

        TAPE_POSITIONS = {
            "أبقار": {
                "girth_x": 0.43,
                "girth_y_top": 0.62,
                "girth_y_bot": 0.24,
                "length_left": 0.24,
                "length_right": 0.83,
                "length_y": 0.68,
            },
            "أغنام": {
                "girth_x": 0.42,
                "girth_y_top": 0.64,
                "girth_y_bot": 0.26,
                "length_left": 0.25,
                "length_right": 0.80,
                "length_y": 0.70,
            },
            "ماعز": {
                "girth_x": 0.44,
                "girth_y_top": 0.64,
                "girth_y_bot": 0.26,
                "length_left": 0.26,
                "length_right": 0.80,
                "length_y": 0.70,
            },
            "إبل": {
                "girth_x": 0.41,
                "girth_y_top": 0.60,
                "girth_y_bot": 0.24,
                "length_left": 0.22,
                "length_right": 0.82,
                "length_y": 0.66,
            },
            "خيول": {
                "girth_x": 0.43,
                "girth_y_top": 0.63,
                "girth_y_bot": 0.25,
                "length_left": 0.23,
                "length_right": 0.84,
                "length_y": 0.69,
            },
        }

        pos = TAPE_POSITIONS.get(animal_type, TAPE_POSITIONS["أبقار"])

        ax.annotate(
            "",
            xy=(pos["girth_x"], pos["girth_y_top"]),
            xytext=(pos["girth_x"], pos["girth_y_bot"]),
            xycoords="axes fraction",
            textcoords="axes fraction",
            arrowprops=dict(
                arrowstyle="<->,head_width=0.55,head_length=0.65",
                color="#ff1744",
                lw=4.5,
            ),
            zorder=10,
        )
        ax.text(
            pos["girth_x"] + 0.03,
            (pos["girth_y_top"] + pos["girth_y_bot"]) / 2.0,
            ar("1. محيط الصدر"),
            color="#b71c1c",
            fontweight="bold",
            fontsize=13,
            ha="left",
            va="center",
            transform=ax.transAxes,
            fontproperties=fp,
            bbox=dict(
                boxstyle="round,pad=0.4",
                facecolor="white",
                alpha=0.94,
                edgecolor="#d32f2f",
                linewidth=2.2,
            ),
            zorder=12,
        )

        ax.annotate(
            "",
            xy=(pos["length_left"], pos["length_y"]),
            xytext=(pos["length_right"], pos["length_y"]),
            xycoords="axes fraction",
            textcoords="axes fraction",
            arrowprops=dict(
                arrowstyle="<->,head_width=0.55,head_length=0.65",
                color="#00b0ff",
                lw=4.5,
            ),
            zorder=10,
        )
        mid_length = (pos["length_left"] + pos["length_right"]) / 2.0
        ax.text(
            mid_length,
            pos["length_y"] + 0.06,
            ar("2. طول الجسم"),
            color="#0d47a1",
            fontweight="bold",
            fontsize=13,
            ha="center",
            va="bottom",
            transform=ax.transAxes,
            fontproperties=fp,
            bbox=dict(
                boxstyle="round,pad=0.4",
                facecolor="white",
                alpha=0.94,
                edgecolor="#1565c0",
                linewidth=2.2,
            ),
            zorder=12,
        )

        cfg = WEIGHT_TAPE_CONFIG.get(animal_type, {})
        ax.text(
            0.5,
            0.035,
            ar(f"1. محيط الصدر: {cfg.get('hg_tip', '')}   |   2. طول الجسم: {cfg.get('bl_tip', '')}"),
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=11.5,
            color="#1a1a1a",
            fontweight="bold",
            fontproperties=fp,
            bbox=dict(
                boxstyle="round,pad=0.5",
                facecolor="#fffde7",
                alpha=0.95,
                edgecolor="#d4af37",
                linewidth=2.2,
            ),
            zorder=13,
        )

        ax.set_title(
            ar(
                f"دليل القياس الفعلي — {animal_type} | "
                f"المرجع: {cfg.get('source', '')} | الدقة: {cfg.get('accuracy', '')}"
            ),
            fontsize=15,
            fontweight="bold",
            color="#1b5e20",
            pad=14,
            fontproperties=fp,
        )

        ax.set_xticks([])
        ax.set_yticks([])
        ax.axis("off")

        buf = io.BytesIO()
        plt.savefig(
            buf,
            format="png",
            dpi=140,
            bbox_inches="tight",
            facecolor="white",
            pad_inches=0.15,
        )
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
        return None


def weight_tape_widget(
    animal_type: str, key_prefix: str, default_weight: Optional[float] = None
) -> float:
    cfg = WEIGHT_TAPE_CONFIG.get(animal_type)
    if cfg is None:
        return float(
            st.number_input(
                "⚖️ الوزن (كجم):",
                0.05,
                50.0,
                float(default_weight) if default_weight is not None else 2.0,
                0.1,
                key=f"{key_prefix}_manual",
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
            horizontal=True,
            key=mode_key,
        )

    if mode == "📏 شريط القياس":
        img = draw_tape_guide(animal_type)
        if img:
            _img_stretch(img.getvalue())
        c1, c2 = st.columns(2)
        with c1:
            hg = st.slider(
                f"① {cfg['hg_label']}",
                cfg["hg_min"],
                cfg["hg_max"],
                cfg["hg_default"],
                0.5,
                key=f"{key_prefix}_hg",
            )
        with c2:
            bl = st.slider(
                f"② {cfg['bl_label']}",
                cfg["bl_min"],
                cfg["bl_max"],
                cfg["bl_default"],
                0.5,
                key=f"{key_prefix}_bl",
            )
        weight = float(cfg["calc"](hg, bl))
        st.success(f"⚖️ الوزن التقديري = **{weight:.1f} كجم**")
        return weight
    else:
        lo = float(cfg["calc"](cfg["hg_min"], cfg["bl_min"]))
        hi = float(cfg["calc"](cfg["hg_max"], cfg["bl_max"]))
        fallback_val = (
            float(default_weight)
            if default_weight is not None
            else float(cfg["calc"](cfg["hg_default"], cfg["bl_default"]))
        )
        return float(
            st.number_input(
                "⚖️ الوزن (كجم):",
                float(lo * 0.5),
                float(hi * 1.5),
                fallback_val,
                5.0,
                key=f"{key_prefix}_manual",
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
            "user": usr,
            "msg": msg,
            "ts": datetime.now().strftime("%H:%M:%S"),
            "date": datetime.now().strftime("%Y-%m-%d"),
            "role": st.session_state.get("user_role", "guest"),
        }
    )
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
APP_VERSION = "11.11.0"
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
        img_sq = ImageOps.fit(img, (size, size), method=PILImage.Resampling.LANCZOS)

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
        return None
    try:
        dt_label = date_str or datetime.now().strftime("%Y-%m-%d")
        fp = font_mgr.mpl_font_prop

        fig, ax = plt.subplots(figsize=(4.4, 4.4), dpi=240)
        ax.set_xlim(-1.25, 1.25)
        ax.set_ylim(-1.25, 1.25)
        ax.set_aspect("equal")
        ax.axis("off")

        bg_disk = Circle((0, 0), 1.12, facecolor="#f9fbf9", edgecolor="none", alpha=0.92)
        ax.add_patch(bg_disk)

        outer_ring = Circle((0, 0), 1.12, fill=False, edgecolor="#145219", linewidth=4.5)
        gold_ring = Circle(
            (0, 0),
            1.02,
            fill=False,
            edgecolor="#c59b27",
            linewidth=2.0,
            linestyle=(0, (4, 2)),
        )
        inner_ring = Circle((0, 0), 0.90, fill=False, edgecolor="#1b5e20", linewidth=2.2)
        ax.add_patch(outer_ring)
        ax.add_patch(gold_ring)
        ax.add_patch(inner_ring)

        for angle_deg in (0, 45, 90, 135, 180, 225, 270, 315):
            rad = np.deg2rad(angle_deg)
            r_mark = 0.96
            marker_style = "*" if angle_deg % 90 == 0 else "o"
            m_size = 7.5 if angle_deg % 90 == 0 else 3.2
            ax.plot(
                np.cos(rad) * r_mark,
                np.sin(rad) * r_mark,
                marker=marker_style,
                markersize=m_size,
                color="#c59b27",
            )

        ax.text(
            0,
            0.56,
            ar("منصة تاور نولجي العلمية"),
            ha="center",
            va="center",
            fontsize=11.0,
            fontweight="bold",
            color="#145219",
            fontproperties=fp,
        )

        ax.text(
            0,
            0.16,
            ar(title),
            ha="center",
            va="center",
            fontsize=10.2,
            fontweight="bold",
            color="#8e1b1b",
            fontproperties=fp,
            bbox=dict(
                boxstyle="round,pad=0.36",
                facecolor="#fffdf5",
                edgecolor="#c59b27",
                linewidth=1.6,
            ),
        )

        ax.plot([-0.62, 0.62], [-0.10, -0.10], color="#c59b27", linewidth=1.2, alpha=0.85)

        ax.text(
            0,
            -0.30,
            ar(subtitle),
            ha="center",
            va="center",
            fontsize=10.0,
            fontweight="bold",
            color="#1a1a1a",
            fontproperties=fp,
        )

        ax.text(
            0,
            -0.54,
            ar("الإنتاج الحيواني وتغذية الحيوان"),
            ha="center",
            va="center",
            fontsize=8.2,
            color="#2e5932",
            fontproperties=fp,
        )
        ax.text(
            0,
            -0.72,
            ar(f"التاريخ {dt_label}"),
            ha="center",
            va="center",
            fontsize=8.2,
            fontweight="bold",
            color="#37474f",
            fontproperties=fp,
        )

        buf = io.BytesIO()
        plt.savefig(
            buf,
            format="png",
            transparent=True,
            bbox_inches="tight",
            pad_inches=0.05,
        )
        plt.close(fig)
        buf.seek(0)
        return buf
    except Exception:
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
            if any(getattr(tr, "name", None) for tr in getattr(fig, "data", [])):
                ax.legend(prop=fp)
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
    try:
        slides_data = [
            (
                "تاور نولجي Tawor Nology",
                "منصة متكاملة للإنتاج الحيواني وتغذية الحيوان — الإصدار 11.11.0",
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

        def _render_frame(frame_idx: int):
            ax.clear()
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis("off")

            slide_idx = min(frame_idx // 25, len(slides_data) - 1)
            title_s, body_s, foot_s = slides_data[slide_idx]

            bg = Rectangle(
                (0.02, 0.03),
                0.96,
                0.94,
                facecolor="#f4f8f4",
                edgecolor="#1b5e20",
                linewidth=3,
            )
            ax.add_patch(bg)

            header_bar = Rectangle(
                (0.02, 0.80),
                0.96,
                0.17,
                facecolor="#1b5e20",
                edgecolor="#d4af37",
                linewidth=2,
            )
            ax.add_patch(header_bar)

            ax.text(
                0.5,
                0.885,
                ar(title_s),
                ha="center",
                va="center",
                fontsize=18,
                fontweight="bold",
                color="white",
                fontproperties=fp,
            )
            ax.text(
                0.5,
                0.56,
                ar(body_s),
                ha="center",
                va="center",
                fontsize=13.5,
                fontweight="bold",
                color="#1a237e",
                fontproperties=fp,
            )
            ax.text(
                0.5,
                0.35,
                ar(foot_s),
                ha="center",
                va="center",
                fontsize=11,
                color="#333333",
                fontproperties=fp,
            )

            progress = ((frame_idx % 25) + 1) / 25.0
            ax.add_patch(
                Rectangle((0.15, 0.16), 0.70, 0.035, facecolor="#e0e0e0", edgecolor="none")
            )
            ax.add_patch(
                Rectangle(
                    (0.15, 0.16),
                    0.70 * progress,
                    0.035,
                    facecolor="#2e7d32",
                    edgecolor="none",
                )
            )

            img_p = photo_path or ensure_owner_photo_saved()
            if img_p and os.path.exists(img_p) and PIL_AVAILABLE:
                try:
                    p_img = PILImage.open(img_p)
                    ax.imshow(p_img, extent=[0.05, 0.19, 0.05, 0.27], aspect="auto", zorder=5)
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
        return saved_path
    except Exception:
        return None
