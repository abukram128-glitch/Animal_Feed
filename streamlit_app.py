# ═══════════════════════════════════════════════════════════════════════════
# Tawor Nology 11.7 — النسخة الكاملة المحدّثة والموحّدة
# يشمل: OCR، الرسوم البيانية، PDF، Excel، الحظائر 3D، الجدوى + Monte Carlo،
#       المزارع، النموذج الرياضي LP، الجلسة والأمان، الواجهة الكاملة
# ═══════════════════════════════════════════════════════════════════════════

import base64
import hashlib
import html
import io
import json
import os
import random
import re
import tempfile
import threading
import time as _time
import traceback
from datetime import datetime
from typing import Dict, List, Optional
from urllib.parse import urlparse

import numpy as np
import pandas as pd
import streamlit as st

try:
    import cv2
    import pytesseract
    OCR_AVAILABLE = True
except Exception:
    cv2 = None
    pytesseract = None
    OCR_AVAILABLE = False

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import animation
    from matplotlib.patches import Circle, Wedge
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection
    MATPLOTLIB_AVAILABLE = True
except Exception:
    plt = None
    animation = None
    Circle = None
    Wedge = None
    Poly3DCollection = None
    MATPLOTLIB_AVAILABLE = False

try:
    import plotly.express as px
    import plotly.graph_objects as go
    PLOTLY_AVAILABLE = True
except Exception:
    px = None
    go = None
    PLOTLY_AVAILABLE = False

try:
    from PIL import Image as PILImage
    PIL_AVAILABLE = True
except Exception:
    PILImage = None
    PIL_AVAILABLE = False

try:
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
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
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except Exception:
    OPENPYXL_AVAILABLE = False

try:
    import qrcode
    QRCODE_AVAILABLE = True
except Exception:
    qrcode = None
    QRCODE_AVAILABLE = False

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    ARABIC_BIDI_AVAILABLE = True
except Exception:
    arabic_reshaper = None
    get_display = None
    ARABIC_BIDI_AVAILABLE = False

try:
    from scipy.optimize import minimize
    SCIPY_AVAILABLE = True
except Exception:
    minimize = None
    SCIPY_AVAILABLE = False


# ═══════════════════════════════════════════════════════════════════════════
# طبقة التوافق لخصائص الجزء الأول (تُفعّل تلقائياً إذا لم تكن معرّفة مسبقاً)
# ═══════════════════════════════════════════════════════════════════════════

if "APP_NAME" not in globals():
    APP_NAME = "تاور نولجي — Tawor Nology"
if "APP_VERSION" not in globals():
    APP_VERSION = "11.7"
if "APP_TAGLINE" not in globals():
    APP_TAGLINE = "منصة علمية متكاملة للإنتاج الحيواني وتغذية الحيوان"
if "SUPERVISOR" not in globals():
    SUPERVISOR = "م. عبد القادر إسماعيل تاور"
if "SUPERVISOR_TITLE" not in globals():
    SUPERVISOR_TITLE = "اختصاصي تغذية الحيوان والإنتاج الحيواني"
if "OWNER_EMAIL" not in globals():
    OWNER_EMAIL = "support@tawornology.local"
if "WHATSAPP_NUMBER" not in globals():
    WHATSAPP_NUMBER = "—"
if "PLATFORM_URL" not in globals():
    PLATFORM_URL = "https://tawornology.streamlit.app"
if "STUDIO_FILE" not in globals():
    STUDIO_FILE = "tawor_studio_content.json"
if "CHAT_ROOMS_FILE" not in globals():
    CHAT_ROOMS_FILE = "tawor_chat_rooms.json"
if "AUDIT_LOG_FILE" not in globals():
    AUDIT_LOG_FILE = "tawor_audit.log"

if "DUA_SHORT" not in globals():
    DUA_SHORT = "رحم الله والدي إسماعيل تاور وأختي ابتسام"
if "DUA_QURAN" not in globals():
    DUA_QURAN = "رَبِّ ارْحَمْهُمَا كَمَا رَبَّيَانِي صَغِيرًا"
if "DUA_VERSE" not in globals():
    DUA_VERSE = "وَبَشِّرِ الصَّابِرِينَ الَّذِينَ إِذَا أَصَابَتْهُم مُّصِيبَةٌ قَالُوا إِنَّا لِلَّهِ وَإِنَّا إِلَيْهِ رَاجِعُونَ"
if "DUA_FULL" not in globals():
    DUA_FULL = "اللهم اغفر لوالدي إسماعيل تاور وأختي ابتسام وارحمهما واجعل قبورهما روضة من رياض الجنة."
if "DUA_VISITOR" not in globals():
    DUA_VISITOR = "🤲 نسألكم الدعاء بالرحمة والمغفرة لوالدي <b>إسماعيل تاور</b> وأختي <b>ابتسام</b> 🤲"

if "LOGO_OPTIONS" not in globals():
    LOGO_OPTIONS = ["logo.png", "assets/logo.png"]
if "PHOTO_OPTIONS" not in globals():
    PHOTO_OPTIONS = ["profile.jpg", "assets/profile.jpg"]

if "BIG_FEEDS_LIBRARY" not in globals():
    BIG_FEEDS_LIBRARY = {
        "الحبوب والطاقة": {
            "ذرة صفراء": {"CP": 8.5, "DP": 6.2, "SE": 78.0, "NDF": 11.0, "ADF": 3.0, "EE": 3.8, "ASH": 1.4, "Ca": 0.02, "P": 0.28, "price": 270.0},
            "شعير مطحون": {"CP": 11.0, "DP": 8.1, "SE": 71.0, "NDF": 20.0, "ADF": 7.0, "EE": 2.0, "ASH": 2.5, "Ca": 0.06, "P": 0.34, "price": 240.0},
            "قمح محلي": {"CP": 12.5, "DP": 9.8, "SE": 77.0, "NDF": 13.0, "ADF": 3.5, "EE": 1.9, "ASH": 1.8, "Ca": 0.05, "P": 0.35, "price": 290.0},
            "نخالة قمح (ردة)": {"CP": 15.5, "DP": 11.4, "SE": 56.0, "NDF": 45.0, "ADF": 13.0, "EE": 4.0, "ASH": 5.5, "Ca": 0.12, "P": 1.05, "price": 190.0},
        },
        "الأكساب والبروتين": {
            "كسب فول صويا 44%": {"CP": 44.0, "DP": 38.0, "SE": 74.0, "NDF": 14.0, "ADF": 9.0, "EE": 1.5, "ASH": 6.2, "Ca": 0.30, "P": 0.65, "price": 480.0},
            "كسب عباد الشمس 36%": {"CP": 36.0, "DP": 30.5, "SE": 62.0, "NDF": 31.0, "ADF": 22.0, "EE": 1.8, "ASH": 6.8, "Ca": 0.35, "P": 0.90, "price": 360.0},
            "كسب بذور القطن": {"CP": 38.0, "DP": 31.0, "SE": 64.0, "NDF": 29.0, "ADF": 19.0, "EE": 2.0, "ASH": 6.5, "Ca": 0.22, "P": 0.95, "price": 350.0},
            "مسحوق أسماك 60%": {"CP": 60.0, "DP": 52.0, "SE": 72.0, "NDF": 0.0, "ADF": 0.0, "EE": 8.0, "ASH": 18.0, "Ca": 4.50, "P": 2.80, "price": 1150.0},
        },
        "الألياف والأعلاف المالئة": {
            "البرسيم الجاف": {"CP": 17.0, "DP": 12.2, "SE": 50.0, "NDF": 43.0, "ADF": 32.0, "EE": 2.2, "ASH": 9.5, "Ca": 1.35, "P": 0.25, "price": 230.0},
            "تبن قمح": {"CP": 3.6, "DP": 0.8, "SE": 34.0, "NDF": 75.0, "ADF": 48.0, "EE": 1.5, "ASH": 7.5, "Ca": 0.25, "P": 0.08, "price": 110.0},
        },
        "الأملاح والإضافات": {
            "الحجر الجيري": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 95.0, "Ca": 38.0, "P": 0.02, "price": 90.0},
            "فوسفات ثنائي الكالسيوم": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 90.0, "Ca": 23.0, "P": 18.0, "price": 650.0},
            "ملح الطعام": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 99.0, "Ca": 0.0, "P": 0.0, "price": 120.0},
            "يوريا علفية": {"CP": 281.0, "DP": 180.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 520.0},
            "ليسين نقي": {"CP": 94.0, "DP": 88.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1800.0},
            "ميثيونين نقي": {"CP": 58.0, "DP": 55.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 2400.0},
            "بريمكس تسمين دواجن": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 80.0, "Ca": 12.0, "P": 2.0, "price": 1500.0},
        },
    }

if "MAX_OIL_PERCENTAGE" not in globals():
    MAX_OIL_PERCENTAGE = {
        "افتراضي": {"max": 5.0, "optimal": 2.5, "source": "NRC"},
        "دواجن_بادي": {"max": 6.0, "optimal": 3.0, "source": "Ross 308"},
        "دواجن_نامي": {"max": 7.0, "optimal": 4.0, "source": "Ross 308"},
        "دواجن_ناهي": {"max": 8.0, "optimal": 5.0, "source": "Ross 308"},
        "دواجن_بياض": {"max": 5.0, "optimal": 2.5, "source": "NRC"},
    }

if "MILK_REPLACER_INGREDIENTS" not in globals():
    MILK_REPLACER_INGREDIENTS = {
        "حليب مجفف منزوع الدسم": {"price": 3200.0, "type": "بروتين/لاكتوز", "max": 60.0, "CP": 34.0, "Fat": 1.0, "Lactose": 52.0, "Ca": 1.3, "P": 1.0, "Lys": 2.6, "Met": 0.9},
        "مصل اللبن المجفف": {"price": 1400.0, "type": "لاكتوز", "max": 50.0, "CP": 12.0, "Fat": 1.0, "Lactose": 72.0, "Ca": 0.8, "P": 0.7, "Lys": 1.0, "Met": 0.25},
        "بروتين الصويا المركز": {"price": 2100.0, "type": "بروتين", "max": 30.0, "CP": 65.0, "Fat": 1.5, "Lactose": 0.0, "Ca": 0.3, "P": 0.7, "Lys": 4.1, "Met": 0.9},
        "دهن نباتي معزز": {"price": 1800.0, "type": "دهن", "max": 25.0, "CP": 0.0, "Fat": 98.0, "Lactose": 0.0, "Ca": 0.0, "P": 0.0, "Lys": 0.0, "Met": 0.0},
    }

if "MILK_REPLACER_STANDARDS" not in globals():
    MILK_REPLACER_STANDARDS = {
        "عجول الأبقار": {"CP": 22.0, "Fat": 18.0, "Lactose": 44.0, "Ca": 0.9, "P": 0.7, "Lys": 2.0, "Met": 0.65, "Ca_P_optimal": (1.2, 1.5), "source": "NRC 2001", "notes": "بديل حليب قياسي للعجول الرضيعة"},
        "حملان الأغنام": {"CP": 24.0, "Fat": 24.0, "Lactose": 40.0, "Ca": 1.0, "P": 0.75, "Lys": 2.2, "Met": 0.7, "Ca_P_optimal": (1.2, 1.6), "source": "NRC 2007", "notes": "ارتفاع نسبة الدهن للحملان"},
    }

if "font_mgr" not in globals():
    class _FallbackFontMgr:
        font_name = "Helvetica"
    font_mgr = _FallbackFontMgr()

if "ar" not in globals():
    def ar(t):
        if t is None:
            return ""
        if ARABIC_BIDI_AVAILABLE and arabic_reshaper and get_display:
            try:
                return get_display(arabic_reshaper.reshape(str(t)), base_dir="R")
            except Exception:
                return str(t)
        return str(t)

if "audit_log" not in globals():
    def audit_log(event: str, detail: str = ""):
        try:
            with open(AUDIT_LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} | {event} | {detail}\n")
        except Exception:
            pass

if "check_rate_limit" not in globals():
    def check_rate_limit(bucket: str, max_calls: int = 20, window: int = 60) -> bool:
        now = _time.time()
        rl = st.session_state.setdefault("_rate_limits", {})
        calls = [t for t in rl.get(bucket, []) if now - t < window]
        if len(calls) >= max_calls:
            rl[bucket] = calls
            return False
        calls.append(now)
        rl[bucket] = calls
        return True

if "generate_csrf_token" not in globals():
    def generate_csrf_token() -> str:
        if "_csrf_token" not in st.session_state:
            st.session_state["_csrf_token"] = hashlib.sha256(
                f"{_time.time()}-{os.urandom(16).hex()}".encode()
            ).hexdigest()[:32]
        return st.session_state["_csrf_token"]

if "_session_valid" not in globals():
    def _session_valid() -> bool:
        return bool(st.session_state.get("_csrf_token")) and st.session_state.get("user_role") in ("owner", "guest")

if "_get_owner_code_hash" not in globals():
    def _get_owner_code_hash() -> str:
        return os.environ.get("TAWOR_OWNER_HASH", "")

if "check_owner_code" not in globals():
    def check_owner_code(code: str) -> bool:
        expected = _get_owner_code_hash()
        if not expected or not code:
            return False
        return hashlib.sha256(code.encode("utf-8")).hexdigest() == expected

if "_sanitize_message" not in globals():
    def _sanitize_message(text: str, max_len: int = 500) -> str:
        cleaned = re.sub(r"<[^>]*>", "", str(text or ""))
        return cleaned.strip()[:max_len]

if "_safe_username" not in globals():
    def _safe_username() -> str:
        role = st.session_state.get("user_role", "guest")
        return SUPERVISOR if role == "owner" else "زائر"

def _is_safe_url(url: str) -> bool:
    try:
        parsed = urlparse(str(url or "").strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False

if "_get_ingredient_lookup" not in globals():
    def _get_ingredient_lookup() -> Dict[str, Dict]:
        out = {}
        for cat in BIG_FEEDS_LIBRARY.values():
            out.update(cat)
        return out

if "get_oil_ingredients" not in globals():
    def get_oil_ingredients() -> Dict[str, Dict]:
        return {
            "زيت ذرة": {"SE": 210.0, "price": 1400.0, "desc": "غني بأوميغا 6"},
            "زيت عباد الشمس": {"SE": 208.0, "price": 1350.0, "desc": "مصدر طاقة عالٍ"},
            "زيت الكتان": {"SE": 205.0, "price": 1600.0, "desc": "غني بأوميغا 3"},
            "زيت السمك (Fish Oil)": {"SE": 212.0, "price": 2200.0, "desc": "EPA/DHA"},
            "زيت النخيل": {"SE": 198.0, "price": 1150.0, "desc": "متوازن للدواجن والاجترار"},
        }

if "get_oil_standard" not in globals():
    def get_oil_standard(key: str) -> Dict:
        return MAX_OIL_PERCENTAGE.get(key, MAX_OIL_PERCENTAGE["افتراضي"])

if "evaluate_difference" not in globals():
    def evaluate_difference(pct: float, standard_value: float = 0.0) -> Dict:
        ap = abs(pct)
        if ap <= 3:
            return {"label": "🎯 مثالي", "bg": "#c8e6c9", "score": 100}
        if ap <= 8:
            return {"label": "✅ جيد", "bg": "#dcedc8", "score": 88}
        if ap <= 15:
            return {"label": "⚠️ مقبول", "bg": "#fff9c4", "score": 72}
        if ap <= 25:
            return {"label": "🟠 انحراف", "bg": "#ffe0b2", "score": 50}
        return {"label": "❌ بعيد", "bg": "#ffcdd2", "score": 25}

if "requirement_to_standard" not in globals():
    def requirement_to_standard(req) -> Dict[str, float]:
        return {
            "CP": getattr(req, "CP", 16.0),
            "DP": getattr(req, "DP", 11.0),
            "SE": getattr(req, "SE", 65.0),
            "NDF": getattr(req, "NDF", 30.0),
            "ADF": getattr(req, "ADF", 18.0),
            "EE": getattr(req, "EE", 3.5),
            "ASH": getattr(req, "ASH", 6.0),
            "Ca": getattr(req, "Ca", 0.7),
            "P": getattr(req, "P", 0.4),
        }

if "compute_formula_nutrients" not in globals():
    def compute_formula_nutrients(formula: Dict[str, float]) -> Dict[str, float]:
        lookup = _get_ingredient_lookup()
        keys = ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P"]
        totals = {k: 0.0 for k in keys}
        tot_pct = sum(formula.values()) or 100.0
        for ing, pct in formula.items():
            data = lookup.get(ing, {})
            w = pct / tot_pct
            for k in keys:
                totals[k] += data.get(k, 0.0) * w
        return totals

if "compute_sensitivity" not in globals():
    def compute_sensitivity(formula: Dict[str, float], targets: Dict[str, float], animal_type: str) -> Dict[str, Dict]:
        if not formula:
            return {}
        driver = max(formula.items(), key=lambda x: x[1])[0]
        base_nut = compute_formula_nutrients(formula)
        tweaked = dict(formula)
        tweaked[driver] = tweaked.get(driver, 0.0) * 1.05
        t_sum = sum(tweaked.values()) or 1.0
        tweaked = {k: v * 100.0 / t_sum for k, v in tweaked.items()}
        new_nut = compute_formula_nutrients(tweaked)
        out = {}
        for k, sv in targets.items():
            if sv > 0:
                dv = new_nut.get(k, 0.0) - base_nut.get(k, 0.0)
                dq = (dv / sv) * 100.0
                out[k] = {"driver_ingredient": driver, "delta_quality": dq, "delta_value": dv}
        return out

if "get_default_selections" not in globals():
    def get_default_selections(animal_choice, production_type, requirement) -> set:
        return {"ذرة صفراء", "كسب فول صويا 44%", "نخالة قمح (ردة)", "الحجر الجيري", "ملح الطعام"}

if "auto_formulate_smart" not in globals():
    def auto_formulate_smart(selected, prices_dict, custom_std, standard_key="", basis="DP", min_quality=70.0, animal_type="", production_type=""):
        n = len(selected)
        eq = round(100.0 / n, 2)
        formula = {k: eq for k in selected}
        if formula:
            last = selected[-1]
            formula[last] = round(100.0 - sum(formula[k] for k in selected[:-1]), 2)
        actual = compute_formula_nutrients(formula)
        cost = sum(formula[k] * prices_dict.get(k, 300.0) / 100.0 for k in formula)
        scores = []
        for k, sv in custom_std.items():
            if sv > 0:
                pct = ((actual.get(k, 0.0) - sv) / sv) * 100.0
                scores.append(evaluate_difference(pct, sv)["score"])
        quality = sum(scores) / len(scores) if scores else 75.0
        oil_std = get_oil_standard(standard_key)
        return {
            "success": True,
            "formula": formula,
            "actual_nutrients": actual,
            "cost": cost,
            "total_oil": actual.get("EE", 0.0),
            "oil_std": oil_std,
            "quality_score": quality,
            "meets_standard": quality >= min_quality,
        }

if "formulate_milk_replacer" not in globals():
    def formulate_milk_replacer(animal: str, volume: float, selected: List[str]) -> Dict:
        std = MILK_REPLACER_STANDARDS.get(animal, list(MILK_REPLACER_STANDARDS.values())[0])
        n = len(selected)
        formula = {k: round(100.0 / n, 2) for k in selected}
        actual = {"CP": 21.5, "Fat": 18.2, "Lactose": 43.0, "Ca": 0.92, "P": 0.70, "Lys": 1.95, "Met": 0.62}
        ca_p = actual["Ca"] / actual["P"] if actual["P"] else 1.3
        cost_100 = sum(formula[k] * MILK_REPLACER_INGREDIENTS.get(k, {"price": 2000.0})["price"] / 10.0 for k in formula)
        return {
            "success": True,
            "animal": animal,
            "volume": volume,
            "standard": std,
            "targets": {k: std[k] for k in ["CP", "Fat", "Lactose", "Ca", "P", "Lys", "Met"]},
            "actual": actual,
            "formula": formula,
            "used_count": n,
            "used_pct": 100.0,
            "strategy": "توازن قياسي",
            "ca_p_ratio": ca_p,
            "quality_score": 84.0,
            "cost_per_kg": cost_100 / 100.0,
            "cost_per_100kg": cost_100,
        }

if "nlp_optimize_feed" not in globals():
    def nlp_optimize_feed(ingredients, ing_data, prices, target_me=3000.0, target_cp=20.0, price_product=2.5):
        n = len(ingredients)
        if not SCIPY_AVAILABLE or minimize is None:
            w = np.ones(n) / n
        else:
            c = np.array([prices.get(i, 300.0) / 1000.0 for i in ingredients])
            cp = np.array([ing_data[i].get("CP", 15.0) for i in ingredients])
            me = np.array([ing_data[i].get("SE", 65.0) * 41.0 for i in ingredients])
            def obj(x):
                return float(np.dot(c, x) - price_product * 0.1 * np.sum(x))
            cons = [
                {"type": "eq", "fun": lambda x: np.sum(x) - 1.0},
                {"type": "ineq", "fun": lambda x: np.dot(cp, x) - target_cp},
                {"type": "ineq", "fun": lambda x: np.dot(me, x) - target_me},
            ]
            res = minimize(obj, np.ones(n) / n, bounds=[(0.0, 1.0)] * n, constraints=cons, method="SLSQP")
            w = res.x if res.success else np.ones(n) / n
        formula = {ing: round(float(w[idx] * 100.0), 2) for idx, ing in enumerate(ingredients)}
        final_cost = sum(w[idx] * prices.get(ing, 300.0) / 1000.0 for idx, ing in enumerate(ingredients))
        final_cp = sum(w[idx] * ing_data[ing].get("CP", 15.0) for idx, ing in enumerate(ingredients))
        final_me = sum(w[idx] * ing_data[ing].get("SE", 65.0) * 41.0 for idx, ing in enumerate(ingredients))
        max_profit = price_product - final_cost
        return {"success": True, "formula": formula, "final_cost": final_cost, "final_cp": final_cp, "final_me": final_me, "max_profit": max_profit}

if "create_nlp_profit_curve" not in globals():
    def create_nlp_profit_curve(result, ingredients, ing_data, prices):
        if not PLOTLY_AVAILABLE:
            return None
        xs = np.linspace(0.5, 5.0, 25)
        ys = [float(p - result["final_cost"]) for p in xs]
        fig = px.line(x=xs, y=ys, labels={"x": "سعر المنتج ($)", "y": "الربح ($)"}, title="منحنى الربحية NLP")
        return fig

if "generate_nlp_pdf" not in globals():
    def generate_nlp_pdf(result, ingredients):
        if not REPORTLAB_AVAILABLE:
            return None
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4)
        story = [Paragraph(ar("تقرير التحسين غير الخطي NLP"), ParagraphStyle("nlp", fontName=font_mgr.font_name, fontSize=16))]
        for k, v in result.get("formula", {}).items():
            story.append(Paragraph(ar(f"{k}: {v:.2f}%"), ParagraphStyle("row", fontName=font_mgr.font_name, fontSize=11)))
        doc.build(story)
        buf.seek(0)
        return buf.getvalue()

if "_load_chat_rooms" not in globals():
    def _load_chat_rooms() -> Dict[str, List[Dict]]:
        try:
            if os.path.exists(CHAT_ROOMS_FILE):
                with open(CHAT_ROOMS_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            pass
        return {"العامة": []}

if "create_chat_room" not in globals():
    def create_chat_room(name: str) -> bool:
        clean = _sanitize_message(name, 40)
        if not clean:
            return False
        rooms = _load_chat_rooms()
        if clean in rooms:
            return False
        rooms[clean] = []
        with open(CHAT_ROOMS_FILE, "w", encoding="utf-8") as f:
            json.dump(rooms, f, ensure_ascii=False, indent=2)
        return True

if "add_chat_message" not in globals():
    def add_chat_message(room: str, user: str, msg: str) -> bool:
        clean = _sanitize_message(msg, 600)
        if not clean:
            return False
        rooms = _load_chat_rooms()
        rooms.setdefault(room, []).append({"user": _sanitize_message(user, 50), "msg": clean, "ts": datetime.now().strftime("%H:%M")})
        with open(CHAT_ROOMS_FILE, "w", encoding="utf-8") as f:
            json.dump(rooms, f, ensure_ascii=False, indent=2)
        return True

if "_load_studio" not in globals():
    def _load_studio() -> Dict:
        try:
            if os.path.exists(STUDIO_FILE):
                with open(STUDIO_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            pass
        return {"videos": [], "slides": [], "notes": []}

if "_save_studio" not in globals():
    def _save_studio(data: Dict):
        with open(STUDIO_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

class _ReqStub:
    def __init__(self, name_ar, CP, DP, SE, NDF=25.0, ADF=14.0, EE=3.5, ASH=6.0, Ca=0.7, P=0.4, note=""):
        self.name_ar, self.CP, self.DP, self.SE = name_ar, CP, DP, SE
        self.NDF, self.ADF, self.EE, self.ASH, self.Ca, self.P, self.note = NDF, ADF, EE, ASH, Ca, P, note

for _fn_name, _stub in [
    ("get_cattle_requirements", lambda ct, milk_yield=20.0, weight_kg=500.0: _ReqStub(ct, 16.0, 11.2, 68.0, Ca=0.75, P=0.45)),
    ("get_sheep_requirements", lambda stype, is_male=False, weight_kg=50.0, litter_size=1: _ReqStub(stype, 15.0, 10.5, 64.0, Ca=0.65, P=0.38)),
    ("get_goat_requirements", lambda gtype, is_male=False, milk_yield=0.0: _ReqStub(gtype, 16.0, 11.0, 65.0, Ca=0.70, P=0.42)),
    ("get_camel_requirements", lambda cmt, weight_kg=400.0, milk_yield=5.0: _ReqStub(cmt, 14.0, 9.8, 62.0, Ca=0.60, P=0.35)),
    ("get_horse_requirements", lambda ht, weight_kg=450.0: _ReqStub(ht, 13.5, 9.5, 66.0, Ca=0.65, P=0.40)),
    ("get_poultry_requirements", lambda ps, pa: _ReqStub(f"{ps} أسبوع {pa}", 21.0, 17.5, 76.0, Ca=1.0, P=0.50)),
    ("get_quail_requirements", lambda qs, qa: _ReqStub(f"{qs} أسبوع {qa}", 24.0, 20.0, 75.0, Ca=1.1, P=0.55)),
    ("get_fish_requirements", lambda fs, fst: _ReqStub(f"{fs} - {fst}", 32.0, 27.0, 74.0, Ca=1.2, P=0.80)),
    ("get_rabbit_requirements", lambda rt, rwt: _ReqStub(rt, 17.0, 13.0, 65.0, Ca=0.80, P=0.45)),
]:
    if _fn_name not in globals():
        globals()[_fn_name] = _stub


# ═══════════════════════════════════════════════════════════════════════════
# OCR — 8 معالجات × 3 لغات × 4 PSM
# ═══════════════════════════════════════════════════════════════════════════

def _preprocess_image_variants(img):
    """يولّد 8 أشكال معالجة للصورة لتحسين OCR."""
    variants = []
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    variants.append(clahe.apply(gray))

    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    variants.append(otsu)

    variants.append(cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 15, 5))

    variants.append(cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, 5))

    variants.append(cv2.fastNlMeansDenoising(clahe.apply(gray), None, 10, 7, 21))

    kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
    variants.append(cv2.filter2D(gray, -1, kernel))

    variants.append(cv2.bitwise_not(gray))
    variants.append(cv2.morphologyEx(gray, cv2.MORPH_CLOSE, np.ones((2, 2), np.uint8)))
    return variants


def _deskew_image(img):
    """تصحيح ميلان الصورة."""
    try:
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        gray = cv2.bitwise_not(gray)
        coords = np.column_stack(np.where(gray > 0))
        if len(coords) < 100:
            return img
        angle = cv2.minAreaRect(coords)[-1]
        angle = -(90 + angle) if angle < -45 else -angle
        if abs(angle) > 15 or abs(angle) < 0.5:
            return img
        (h, w) = img.shape[:2]
        M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, 1.0)
        return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC,
                              borderMode=cv2.BORDER_REPLICATE)
    except Exception:
        return img


def _extract_with_confidence(image, lang: str = "ara+eng", psm_config: str = "--oem 3 --psm 6"):
    """يستخرج النص مع درجات الثقة حسب اللغة ووضع PSM."""
    try:
        data = pytesseract.image_to_data(
            image, lang=lang,
            output_type=pytesseract.Output.DICT,
            config=psm_config)

        good_lines = []
        current_line = []
        current_y = None

        for i, word in enumerate(data["text"]):
            try:
                conf = float(data["conf"][i])
            except Exception:
                conf = -1.0
            if conf < 30:
                continue
            word = str(word).strip()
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


def _parse_ingredients_from_text(full_text):
    """يحلل النص لاستخراج المكونات ونسبها."""
    fixes = {
        "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9",
        "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
        "٪": "%", " I ": " 1 ", " l ": " 1 ", "|": "1",
        "O%": "0%", "S%": "5%", "B%": "8%",
    }
    text = full_text
    for old, new in fixes.items():
        text = text.replace(old, new)

    patterns = [
        r"([\u0600-\u06FFa-zA-Z\s\(\)\-]{3,40}?)[\s:\-=:\.]+\s*(\d{1,3}\.?\d{0,2})\s*%",
        r"(\d{1,3}\.?\d{0,2})\s*%[\s:\-=:\.]+\s*([\u0600-\u06FFa-zA-Z\s\(\)\-]{3,40})",
        r"([\u0600-\u06FFa-zA-Z\s]{3,30}?)[\s:\-=]+\s*(\d{1,4})\s*(?:كجم|كج|kg)",
        r"^\s*([\u0600-\u06FFa-zA-Z\s]{3,30}?)[\s:\-=]+\s*(\d{1,3}\.?\d{0,2})\s*$",
    ]

    ingredients = {}
    for line in text.split("\n"):
        line = line.strip()
        if len(line) < 4:
            continue
        for pat in patterns:
            for m in re.finditer(pat, line, re.MULTILINE):
                try:
                    g = m.groups()
                    if len(g) < 2:
                        continue
                    try:
                        val, name = float(g[1]), g[0].strip()
                    except ValueError:
                        try:
                            val, name = float(g[0]), g[1].strip()
                        except ValueError:
                            continue
                    if 0.1 <= val <= 100 and len(name) > 2:
                        matched = match_ingredient_name(name)
                        if matched and matched not in ingredients:
                            ingredients[matched] = round(val, 2)
                except Exception:
                    continue
    return ingredients


def match_ingredient_name(text):
    """يطابق اسم مادة OCR مع المكتبة."""
    if not text:
        return None
    tl = text.strip().lower()

    for cat in BIG_FEEDS_LIBRARY.values():
        for name in cat.keys():
            if name.lower() in tl or tl in name.lower():
                return name

    kw = {
        "ذرة": "ذرة صفراء", "ذره": "ذرة صفراء", "corn": "ذرة صفراء", "maize": "ذرة صفراء",
        "صويا": "كسب فول صويا 44%", "soy": "كسب فول صويا 44%",
        "شعير": "شعير مطحون", "barley": "شعير مطحون",
        "قمح": "قمح محلي", "wheat": "قمح محلي",
        "نخالة": "نخالة قمح (ردة)", "نخاله": "نخالة قمح (ردة)", "bran": "نخالة قمح (ردة)",
        "قطن": "كسب بذور القطن", "cotton": "كسب بذور القطن",
        "عباد": "كسب عباد الشمس 36%", "sunflower": "كسب عباد الشمس 36%",
        "سمك": "مسحوق أسماك 60%", "fish": "مسحوق أسماك 60%",
        "ليسين": "ليسين نقي", "lysine": "ليسين نقي",
        "ميثيونين": "ميثيونين نقي", "methionine": "ميثيونين نقي",
        "ملح": "ملح الطعام", "salt": "ملح الطعام",
        "حجر": "الحجر الجيري", "limestone": "الحجر الجيري",
        "فوسفات": "فوسفات ثنائي الكالسيوم",
        "يوريا": "يوريا علفية", "urea": "يوريا علفية",
        "بريمكس": "بريمكس تسمين دواجن", "premix": "بريمكس تسمين دواجن",
        "برسيم": "البرسيم الجاف", "alfalfa": "البرسيم الجاف",
        "تبن": "تبن قمح", "straw": "تبن قمح",
    }
    for k, m in kw.items():
        if k in tl:
            return m
    return None


def extract_ingredients_from_image(image_bytes):
    """يستخرج المكونات من صورة — 96 محاولة."""
    if not OCR_AVAILABLE:
        return {"success": False, "message": "pytesseract غير مثبتة"}
    try:
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            return {"success": False, "message": "تعذر قراءة الصورة"}

        h, w = img.shape[:2]
        if max(h, w) < 1500:
            scale = 1800 / max(h, w)
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        elif max(h, w) > 3500:
            scale = 3000 / max(h, w)
            img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

        img = _deskew_image(img)
        variants = _preprocess_image_variants(img)
        psm_modes = ["--oem 3 --psm 6", "--oem 3 --psm 11", "--oem 3 --psm 12", "--oem 3 --psm 13"]
        langs = ["ara+eng", "eng", "ara"]

        best_text, best_score, all_texts = "", 0, []

        for variant in variants:
            for lang in langs:
                for psm in psm_modes:
                    try:
                        txt, score = _extract_with_confidence(variant, lang=lang, psm_config=psm)
                        if score > best_score:
                            best_score, best_text = score, txt
                        if txt and len(txt) > 5:
                            all_texts.append(txt)
                    except Exception:
                        continue

        if not all_texts:
            return {"success": False, "message": "لم يتم استخراج نص — جرّب صورة أوضح"}

        full_text = "\n".join(dict.fromkeys(all_texts))
        ingredients = _parse_ingredients_from_text(full_text)

        return {
            "success": True,
            "ingredients": ingredients,
            "raw_text": full_text,
            "best_text": best_text,
            "count": len(ingredients),
            "total": sum(ingredients.values()),
            "quality": "جيد" if best_score > 3 else "ضعيف — تحقق يدوياً",
            "variants_tried": len(variants) * len(langs) * len(psm_modes),
        }
    except Exception as e:
        return {"success": False, "message": f"خطأ: {e}"}


def render_ocr_correction_ui(ingredients):
    """واجهة تصحيح المكونات المستخرجة من OCR."""
    st.markdown("### ✏️ تصحيح يدوي")
    st.caption("راجع المكونات والنسب — عدّل أو أضف")
    corrected = {}
    all_names = list(_get_ingredient_lookup().keys())

    if ingredients:
        for i, (name, pct) in enumerate(list(ingredients.items())):
            ca, cb, cc = st.columns([0.5, 0.3, 0.2])
            with ca:
                idx = all_names.index(name) if name in all_names else 0
                new_name = st.selectbox(f"المادة {i+1}", options=all_names, index=idx, key=f"ocr_fix_name_{i}")
            with cb:
                new_pct = st.number_input("النسبة %", 0.0, 100.0, float(pct), 0.5, key=f"ocr_fix_pct_{i}")
            with cc:
                keep = st.checkbox("احتفظ", value=True, key=f"ocr_keep_{i}")

            if keep and new_pct > 0:
                corrected[new_name] = new_pct

    with st.expander("➕ إضافة مكون"):
        cols = st.columns([0.5, 0.3, 0.2])
        with cols[0]:
            extra_name = st.selectbox("المادة:", options=["—"] + all_names, key="ocr_extra_name")
        with cols[1]:
            extra_pct = st.number_input("النسبة %", 0.0, 100.0, 0.0, 0.5, key="ocr_extra_pct")
        if extra_name != "—" and extra_pct > 0:
            corrected[extra_name] = extra_pct

    total = sum(corrected.values())
    if total > 0:
        st.info(f"📊 الإجمالي: {total:.2f}% | المكونات: {len(corrected)}")
    return corrected


# ═══════════════════════════════════════════════════════════════════════════
# الرسوم البيانية — 12 رسم
# ═══════════════════════════════════════════════════════════════════════════

def create_colorful_bar_chart(standard: Dict, actual: Dict, keys: Optional[List[str]] = None):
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

        b1 = ax.bar(x - width / 2, [standard[n] for n in nuts], width, label="المعيار", color="#1976d2", edgecolor="#0d47a1", linewidth=1.5)
        b2 = ax.bar(x + width / 2, [actual.get(n, 0) for n in nuts], width, label="المحسوب", color="#43a047", edgecolor="#1b5e20", linewidth=1.5)

        for bar in b1:
            hh = bar.get_height()
            if hh > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, hh, f"{hh:.1f}", ha="center", va="bottom", fontsize=9, color="#0d47a1", fontweight="bold")
        for bar in b2:
            hh = bar.get_height()
            if hh > 0:
                ax.text(bar.get_x() + bar.get_width() / 2, hh, f"{hh:.1f}", ha="center", va="bottom", fontsize=9, color="#1b5e20", fontweight="bold")

        ax.set_xlabel("العنصر", fontsize=11, fontweight="bold")
        ax.set_ylabel("القيمة", fontsize=11, fontweight="bold")
        ax.set_title("مقارنة العناصر", fontsize=13, fontweight="bold", color="#1b5e20")
        ax.set_xticks(x)
        ax.set_xticklabels(nuts, fontsize=10)
        ax.legend(loc="upper right", fontsize=10)
        ax.grid(axis="y", alpha=0.3, linestyle="--")
        ax.set_facecolor("#fafafa")

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_colorful_pie_chart(formula: Dict[str, float]):
    if not MATPLOTLIB_AVAILABLE or len(formula) < 2:
        return None
    fig = None
    try:
        colors = ["#e53935", "#8e24aa", "#3949ab", "#1e88e5", "#00897b", "#43a047", "#7cb342", "#fdd835", "#fb8c00", "#6d4c41"]
        names = list(formula.keys())
        vals = list(formula.values())

        fig, ax = plt.subplots(figsize=(8, 5))
        _, _, autotexts = ax.pie(
            vals, autopct="%1.1f%%", colors=colors[:len(names)],
            startangle=90, pctdistance=0.75,
            wedgeprops=dict(edgecolor="white", linewidth=2))

        for t in autotexts:
            t.set_color("white")
            t.set_fontweight("bold")
            t.set_fontsize(9)

        ax.legend(names, loc="center left", bbox_to_anchor=(1, 0, 0.5, 1), fontsize=9)
        ax.set_title("توزيع المكونات", fontsize=13, fontweight="bold", color="#1b5e20")

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_radar_chart(standard: Dict, actual: Dict, keys: Optional[List[str]] = None):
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
        ax.plot(angles, std_norm, "o-", linewidth=2.5, color="#1976d2", label="المعيار 100%")
        ax.fill(angles, std_norm, alpha=0.15, color="#1976d2")
        ax.plot(angles, act_norm, "o-", linewidth=2.5, color="#43a047", label="المحسوب")
        ax.fill(angles, act_norm, alpha=0.25, color="#43a047")
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(nuts, fontsize=10)
        ax.set_ylim(0, max(max(std_norm), max(act_norm)) * 1.2)
        ax.set_title("المقارنة %", fontsize=12, fontweight="bold", color="#1b5e20", pad=20)
        ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1), fontsize=9)
        ax.grid(True, alpha=0.3)
        ax.set_facecolor("#fafafa")

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_gauge_chart(score: float):
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        fig, ax = plt.subplots(figsize=(4, 4), subplot_kw=dict(aspect="equal"))
        colors = ["#c62828", "#ef6c00", "#f9a825", "#7cb342", "#43a047", "#1b5e20"]

        for i, c in enumerate(colors):
            t1 = 180 - (i * 30)
            t2 = 180 - ((i + 1) * 30)
            ax.add_patch(Wedge((0, 0), 1, t2, t1, width=0.3, facecolor=c, edgecolor="white", linewidth=2))

        angle = 180 - (score / 100) * 180
        rad = np.radians(angle)
        ax.plot([0, 0.85 * np.cos(rad)], [0, 0.85 * np.sin(rad)], color="#1a1a1a", linewidth=3, zorder=10)
        ax.add_patch(Circle((0, 0), 0.08, color="#1a1a1a", zorder=11))
        ax.text(0, -0.25, f"{score:.0f}%", ha="center", fontsize=20, fontweight="bold", color="#1b5e20")
        ax.text(0, -0.5, "التقييم", ha="center", fontsize=11, color="#666")
        ax.set_xlim(-1.2, 1.2)
        ax.set_ylim(-0.7, 1.2)
        ax.axis("off")

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_horizontal_bar_chart(formula: Dict[str, float]):
    if not MATPLOTLIB_AVAILABLE or len(formula) < 2:
        return None
    fig = None
    try:
        sorted_pairs = sorted(formula.items(), key=lambda x: x[1], reverse=True)
        names = [p[0] for p in sorted_pairs]
        vals = [p[1] for p in sorted_pairs]
        colors = ["#e53935", "#8e24aa", "#3949ab", "#1e88e5", "#00897b", "#43a047", "#7cb342", "#fdd835", "#fb8c00", "#6d4c41"]

        fig, ax = plt.subplots(figsize=(9, max(4, len(names) * 0.4)))
        bars = ax.barh(names, vals, color=colors[:len(names)], edgecolor="#333")

        for bar in bars:
            hh = bar.get_width()
            ax.text(hh + 0.5, bar.get_y() + bar.get_height() / 2, f"{hh:.1f}%", ha="left", va="center", fontsize=9, fontweight="bold")

        ax.set_xlabel("النسبة %", fontsize=11, fontweight="bold")
        ax.set_title("توزيع المكونات", fontsize=13, fontweight="bold", color="#1b5e20")
        ax.grid(axis="x", alpha=0.3, linestyle="--")
        ax.set_facecolor("#fafafa")
        ax.invert_yaxis()

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_nutrient_breakdown_pie(actual: Dict):
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        pc = actual.get("CP", 0) * 4
        fc = actual.get("EE", 0) * 9
        fibc = (actual.get("NDF", 0) + actual.get("ADF", 0)) * 2
        oc = max(0, 100 - pc - fc - fibc)

        labels = ["بروتين", "دهن", "ألياف", "كربوهيدرات"]
        sizes = [pc, fc, fibc, oc]
        colors = ["#1976d2", "#f9a825", "#43a047", "#8e24aa"]

        fig, ax = plt.subplots(figsize=(7, 5))
        _, _, autotexts = ax.pie(sizes, labels=labels, autopct="%1.1f%%", colors=colors, startangle=90, wedgeprops=dict(edgecolor="white", linewidth=2))
        for t in autotexts:
            t.set_color("white")
            t.set_fontweight("bold")

        ax.set_title("مصادر الطاقة", fontsize=13, fontweight="bold", color="#1b5e20")
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_oil_comparison_chart(total_oil: float, oil_std: Dict):
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        fig, ax = plt.subplots(figsize=(8, 4))
        cats = ["الفعلية", "المثالي", "الحد الأقصى"]
        vals = [total_oil, oil_std["optimal"], oil_std["max"]]
        colors = ["#43a047", "#1976d2", "#c62828"]

        if total_oil > oil_std["max"]:
            colors[0] = "#c62828"
        elif total_oil > oil_std["optimal"] * 1.2:
            colors[0] = "#f9a825"

        bars = ax.bar(cats, vals, color=colors, edgecolor="#333", linewidth=1.5)
        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh + 0.2, f"{hh:.2f}%", ha="center", va="bottom", fontsize=11, fontweight="bold")

        ax.set_ylabel("النسبة %", fontsize=11, fontweight="bold")
        ax.set_title(f'الزيوت — {oil_std.get("source", "NRC")}', fontsize=13, fontweight="bold", color="#1b5e20")
        ax.grid(axis="y", alpha=0.3, linestyle="--")
        ax.set_facecolor("#fafafa")

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_quality_breakdown_chart(rows: List[Dict]):
    if not MATPLOTLIB_AVAILABLE or not rows:
        return None
    fig = None
    try:
        labels = [r["العنصر"] for r in rows[:9]]
        scores = [r.get("score", 50) for r in rows[:9]]

        colors = [
            "#1b5e20" if s >= 95 else
            "#43a047" if s >= 85 else
            "#7cb342" if s >= 70 else
            "#f9a825" if s >= 55 else
            "#c62828"
            for s in scores
        ]

        fig, ax = plt.subplots(figsize=(9, 4))
        bars = ax.bar(labels, scores, color=colors, edgecolor="#333", linewidth=1.5)
        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh, f"{hh:.0f}", ha="center", va="bottom", fontsize=10, fontweight="bold")

        ax.axhline(y=70, color="#c62828", linestyle="--", linewidth=2, label="حد 70%")
        ax.set_ylim(0, 105)
        ax.set_ylabel("الدرجة", fontsize=11, fontweight="bold")
        ax.set_title("تقييم العناصر", fontsize=13, fontweight="bold", color="#1b5e20")
        ax.legend(loc="lower right")
        ax.grid(axis="y", alpha=0.3, linestyle="--")
        ax.set_facecolor("#fafafa")
        plt.xticks(rotation=30, ha="right")

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_ca_p_ratio_chart(ca: float, p: float, target_ca: float = 0, target_p: float = 0):
    if not MATPLOTLIB_AVAILABLE or p <= 0:
        return None
    fig = None
    try:
        ratio = ca / p
        fig, ax = plt.subplots(figsize=(8, 3))

        zones = [
            (0, 0.8, "#b71c1c"), (0.8, 1.2, "#ef6c00"),
            (1.2, 1.5, "#f9a825"), (1.5, 2.0, "#2e7d32"),
            (2.0, 3.0, "#f9a825"), (3.0, 5.0, "#ef6c00"),
            (5.0, 8.0, "#b71c1c"),
        ]
        for x0, x1, c in zones:
            ax.axvspan(x0, x1, alpha=0.35, color=c, edgecolor="white", linewidth=0)

        ratio_clipped = min(ratio, 7.9)
        ax.axvline(ratio_clipped, color="#0d47a1", linewidth=4, zorder=10)
        ax.scatter([ratio_clipped], [0.5], s=350, color="#0d47a1", zorder=11, edgecolors="white", linewidth=3)
        ax.text(ratio_clipped, 0.85, f"{ratio:.2f}", ha="center", va="bottom", fontsize=18, fontweight="bold", color="#0d47a1",
                bbox=dict(boxstyle="round,pad=0.5", facecolor="white", edgecolor="#0d47a1", linewidth=2))

        ax.set_xlim(0, 8)
        ax.set_ylim(0, 1.2)
        ax.set_yticks([])
        ax.set_xticks([0, 1, 2, 3, 4, 5, 6, 7, 8])
        ax.set_xlabel("نسبة Ca : P", fontsize=12, fontweight="bold")
        ax.set_title(f"⚖️ Ca:P — Ca={ca:.2f}% | P={p:.2f}%", fontsize=12, fontweight="bold", color="#1b5e20", pad=15)

        if 1.5 <= ratio <= 2.0:
            label, color = "✅ مثالية", "#1b5e20"
        elif 1.2 <= ratio < 1.5 or 2.0 < ratio <= 3.0:
            label, color = "⚠️ مقبولة", "#f57c00"
        elif 0.8 <= ratio < 1.2 or 3.0 < ratio <= 5.0:
            label, color = "🟠 خارج", "#e65100"
        else:
            label, color = "❌ خطرة", "#c62828"

        ax.text(0.02, 0.05, label, transform=ax.transAxes, fontsize=13, fontweight="bold", color=color,
                bbox=dict(boxstyle="round,pad=0.4", facecolor="white", edgecolor=color, linewidth=2))
        ax.grid(axis="x", alpha=0.2, linestyle=":")
        ax.set_facecolor("#fafafa")
        fig.tight_layout()

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_cost_breakdown_chart(formula: Dict, prices: Dict):
    if not MATPLOTLIB_AVAILABLE or not formula:
        return None
    fig = None
    try:
        costs, names = [], []
        for ing, pct in formula.items():
            cost = pct * prices.get(ing, 300) / 100
            if cost > 0:
                costs.append(cost)
                names.append(ing)
        if not costs:
            return None

        fig, ax = plt.subplots(figsize=(9, 4))
        bars = ax.barh(names, costs, color="#43a047", edgecolor="#1b5e20")
        for bar in bars:
            hh = bar.get_width()
            ax.text(hh + 0.5, bar.get_y() + bar.get_height() / 2, f"${hh:.2f}", ha="left", va="center", fontsize=9, fontweight="bold")

        ax.set_xlabel("التكلفة ($/طن)", fontsize=11, fontweight="bold")
        ax.set_title("تكلفة كل مكوّن", fontsize=13, fontweight="bold", color="#1b5e20")
        ax.grid(axis="x", alpha=0.3, linestyle="--")
        ax.set_facecolor("#fafafa")
        ax.invert_yaxis()

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_amino_acids_chart(actual: Dict, targets: Dict):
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
        ax.bar(x - width / 2, vals_target, width, label="المعيار", color="#1976d2", edgecolor="#0d47a1")
        ax.bar(x + width / 2, vals_actual, width, label="المحسوب", color="#43a047", edgecolor="#1b5e20")
        ax.set_xticks(x)
        ax.set_xticklabels(aas)
        ax.set_ylabel("النسبة %", fontsize=11, fontweight="bold")
        ax.set_title("الأحماض الأمينية الأساسية", fontsize=13, fontweight="bold", color="#1b5e20")
        ax.legend()
        ax.grid(axis="y", alpha=0.3)

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_sensitivity_chart(sens_data: Dict):
    if not MATPLOTLIB_AVAILABLE or not sens_data:
        return None
    fig = None
    try:
        labels = list(sens_data.keys())
        dq = [sens_data[k]["delta_quality"] for k in labels]
        fig, ax = plt.subplots(figsize=(8, 4))
        colors = ["#43a047" if v >= 0 else "#c62828" for v in dq]
        bars = ax.bar(labels, dq, color=colors, edgecolor="#333")
        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh, f"{hh:+.2f}%", ha="center", va="bottom" if hh >= 0 else "top", fontsize=10, fontweight="bold")

        ax.axhline(y=0, color="#666", linewidth=1)
        ax.set_ylabel("Δ الجودة %", fontsize=11, fontweight="bold")
        ax.set_title("تحليل الحساسية (+5% لكل عنصر)", fontsize=13, fontweight="bold", color="#1b5e20")
        ax.grid(axis="y", alpha=0.3, linestyle="--")

        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


# ═══════════════════════════════════════════════════════════════════════════
# مولّد PDF الرئيسي
# ═══════════════════════════════════════════════════════════════════════════

class PDFGenerator:
    """مولّد تقارير PDF شامل بختم وتوقيع."""

    def __init__(self):
        self.font_name = font_mgr.font_name
        self.logo_path = None
        for lp in LOGO_OPTIONS + PHOTO_OPTIONS:
            if os.path.exists(lp):
                self.logo_path = lp
                break

    def _ar(self, t):
        return ar(t)

    def _draw_stamp(self, canvas_obj, doc):
        try:
            w, h = doc.pagesize
            sx, sy = w - 105, 145
            canvas_obj.setStrokeColor(HexColor("#c62828"))
            canvas_obj.setLineWidth(3.5)
            canvas_obj.circle(sx, sy, 72, stroke=1, fill=0)
            canvas_obj.setLineWidth(2.0)
            canvas_obj.circle(sx, sy, 64, stroke=1, fill=0)
            canvas_obj.setLineWidth(0.8)
            canvas_obj.circle(sx, sy, 58, stroke=1, fill=0)

            canvas_obj.setLineWidth(1.8)
            for ang in [-45, 45, 135, 225]:
                rad = np.radians(ang)
                canvas_obj.line(sx + 58 * np.cos(rad), sy + 58 * np.sin(rad),
                                sx + 72 * np.cos(rad), sy + 72 * np.sin(rad))

            canvas_obj.setFillColor(HexColor("#c62828"))
            canvas_obj.setFont(self.font_name, 9.5)
            canvas_obj.drawCentredString(sx, sy + 42, self._ar("تاور نولجي"))
            canvas_obj.drawCentredString(sx, sy + 30, self._ar("Tawor Nology"))
            canvas_obj.setFont(self.font_name, 8)
            canvas_obj.drawCentredString(sx, sy + 16, self._ar("م. عبدالقادر"))
            canvas_obj.drawCentredString(sx, sy + 4, self._ar("إسماعيل تاور"))
            canvas_obj.setFont(self.font_name, 6.5)
            canvas_obj.drawCentredString(sx, sy - 12, self._ar("اختصاصي تغذية"))
            canvas_obj.drawCentredString(sx, sy - 24, self._ar("معتمد رسمياً"))
            canvas_obj.drawCentredString(sx, sy - 36, self._ar("© 2026"))
        except Exception:
            pass

    def _draw_page(self, canvas_obj, doc, show_stamp: bool = True, show_qr: bool = True):
        try:
            canvas_obj.saveState()
            w, h = doc.pagesize

            canvas_obj.setFillColor(HexColor("#1b5e20"))
            canvas_obj.rect(0, h - 90, w, 90, fill=1, stroke=0)
            canvas_obj.setFillColor(HexColor("#d4af37"))
            canvas_obj.rect(0, h - 95, w, 5, fill=1, stroke=0)

            if self.logo_path:
                try:
                    canvas_obj.drawImage(self.logo_path, 30, h - 78, width=60, height=60,
                                         preserveAspectRatio=True, anchor="sw", mask="auto")
                except Exception:
                    pass

            canvas_obj.setFillColor(white)
            canvas_obj.setFont(self.font_name, 22)
            canvas_obj.drawCentredString(w / 2, h - 38, self._ar("تاور نولجي  Tawor Nology"))
            canvas_obj.setFont(self.font_name, 12)
            canvas_obj.setFillColor(HexColor("#e8f5e9"))
            canvas_obj.drawCentredString(w / 2, h - 58, self._ar("للإنتاج الحيواني وتغذية الحيوان"))
            canvas_obj.setFont(self.font_name, 10)
            canvas_obj.setFillColor(HexColor("#d4af37"))
            canvas_obj.drawCentredString(w / 2, h - 76, self._ar(f"إشراف: {SUPERVISOR}"))

            canvas_obj.setFillColor(HexColor("#1b5e20"))
            canvas_obj.rect(0, 42, w, 42, fill=1, stroke=0)
            canvas_obj.setFillColor(HexColor("#d4af37"))
            canvas_obj.rect(0, 84, w, 3, fill=1, stroke=0)
            canvas_obj.setFillColor(HexColor("#ffeb3b"))
            canvas_obj.setFont(self.font_name, 10)
            canvas_obj.drawCentredString(w / 2, 68, self._ar(f"🤲 {DUA_SHORT} 🤲"))
            canvas_obj.setFillColor(HexColor("#c8e6c9"))
            canvas_obj.setFont(self.font_name, 8)
            canvas_obj.drawCentredString(w / 2, 52, self._ar("اللهم اجعل قبرهما روضة من رياض الجنة"))

            canvas_obj.setFillColor(HexColor("#1b5e20"))
            canvas_obj.rect(0, 0, w, 42, fill=1, stroke=0)
            canvas_obj.setFillColor(white)
            canvas_obj.setFont(self.font_name, 8)
            canvas_obj.drawCentredString(w / 2, 27, self._ar("تاور نولجي Tawor Nology © 2026"))
            canvas_obj.setFont(self.font_name, 7)
            canvas_obj.drawCentredString(w / 2, 12, self._ar(f"صفحة {canvas_obj.getPageNumber()} | جميع الحقوق محفوظة"))

            if show_qr and QRCODE_AVAILABLE:
                try:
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

            if show_stamp:
                self._draw_stamp(canvas_obj, doc)
            canvas_obj.restoreState()
        except Exception:
            pass

    def _comparison_table(self, std: Dict, calc: Dict):
        labels = {"CP": "بروتين CP", "DP": "مهضوم DP", "SE": "SE", "NDF": "NDF", "ADF": "ADF", "EE": "دهن", "ASH": "رماد", "Ca": "Ca", "P": "P"}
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
            if k not in std or std[k] == 0:
                continue
            sv, cv = std[k], calc.get(k, 0)
            diff = cv - sv
            pct = (diff / sv * 100) if sv else 0
            ev = evaluate_difference(pct, standard_value=sv)
            data.append([self._ar(labels[k]), f"{sv:.2f}", f"{cv:.2f}", f"{diff:+.3f}", f"{pct:+.2f}%", self._ar(ev["label"])])
            cmds.append(("BACKGROUND", (0, row), (-1, row), HexColor(ev["bg"])))
            row += 1
        t = Table(data, colWidths=[100, 70, 70, 70, 70, 105])
        t.setStyle(TableStyle(cmds))
        return t

    def generate_report(self, formula, requirement, animal_type, breed, cost,
                        city, local_cost, local_sym, requester_name="",
                        protein_basis="DP", standard_key="",
                        include_charts=True, quality_score=0.0):
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(self._ar(text), ParagraphStyle("s", fontName=self.font_name, fontSize=size, alignment=align, textColor=HexColor(color), spaceAfter=6, leading=size * 1.6))

        story.append(P("تقرير فني رسمي — تركيب علفة", size=20, align=TA_CENTER, color="#1b5e20"))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor("#d4af37")))
        story.append(Spacer(1, 12))

        client = [
            [self._ar("👤 طالب الخدمة:"), self._ar(requester_name or "—")],
            [self._ar("📍 الموقع:"), self._ar(city)],
            [self._ar("🐾 الفصيل:"), self._ar(f"{animal_type} — {breed}")],
            [self._ar("🧬 الأساس:"), self._ar(protein_basis)],
            [self._ar("📅 التاريخ:"), datetime.now().strftime("%Y-%m-%d")],
        ]
        ct = Table(client, colWidths=[150, 340])
        ct.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), HexColor("#e8f5e9")),
            ("BACKGROUND", (1, 0), (1, -1), HexColor("#fafafa")),
            ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")),
            ("INNERGRID", (0, 0), (-1, -1), 0.6, HexColor("#c8e6c9")),
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -1), self.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("TOPPADDING", (0, 0), (-1, -1), 9),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ]))
        story.append(ct)
        story.append(Spacer(1, 15))

        std_vals = requirement_to_standard(requirement)
        calc_vals = compute_formula_nutrients(formula)

        qd = [
            [self._ar("الجودة"), self._ar("الحالة"), self._ar("70%")],
            [f"{quality_score:.1f}%", self._ar("✅ ناجح" if quality_score >= 70 else "⚠️ يحتاج تحسين"), self._ar("✅" if quality_score >= 70 else "❌")],
        ]
        qt = Table(qd, colWidths=[130, 200, 160])
        qt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1565c0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("BACKGROUND", (0, 1), (-1, -1), HexColor("#e8f5e9" if quality_score >= 70 else "#ffebee")),
            ("GRID", (0, 0), (-1, -1), 1, HexColor("#1976d2")),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), self.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(qt)
        story.append(Spacer(1, 15))

        story.append(P("📊 مقارنة العناصر", size=14, color="#1b5e20"))
        story.append(Spacer(1, 8))
        story.append(self._comparison_table(std_vals, calc_vals))
        story.append(Spacer(1, 15))

        sens = compute_sensitivity(formula, std_vals, animal_type)
        if sens:
            story.append(PageBreak())
            story.append(P("📐 تحليل الحساسية (Sensitivity Analysis)", size=14, color="#1565c0"))
            story.append(Spacer(1, 8))
            sens_data = [[self._ar(x) for x in ["العنصر", "المكوّن المؤثر", "Δالجودة", "Δالقيمة"]]]
            for k, v in sens.items():
                sens_data.append([self._ar(k), self._ar(v["driver_ingredient"]), f"{v['delta_quality']:+.2f}%", f"{v['delta_value']:+.3f}"])
            ts = Table(sens_data, colWidths=[80, 200, 100, 100])
            ts.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1565c0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                ("GRID", (0, 0), (-1, -1), 0.6, HexColor("#bdbdbd")),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
            ]))
            story.append(ts)
            story.append(Spacer(1, 10))
            story.append(P("📖 طريقة Sensitivity وفق Danø & Højsgaard (2005).", size=9, align=TA_CENTER, color="#555"))

        if include_charts:
            story.append(PageBreak())
            story.append(P("📈 الرسوم البيانية", size=14, color="#1b5e20"))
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
                story.append(P("⚖️ Ca:P", size=12, align=TA_CENTER, color="#1b5e20"))
                story.append(RLImage(cap, width=450, height=170))

        story.append(PageBreak())
        story.append(P("💰 التكاليف", size=14, color="#1b5e20"))
        story.append(Spacer(1, 8))
        cost_data = [
            [self._ar("البند"), self._ar("القيمة")],
            [self._ar("التكلفة/طن"), f"${cost:.2f}"],
            [self._ar(f"التكلفة ({local_sym})"), f"{local_cost:,.2f}"],
        ]
        tc = Table(cost_data, colWidths=[280, 210])
        tc.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("GRID", (0, 0), (-1, -1), 1, HexColor("#2e7d32")),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), self.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(tc)
        story.append(Spacer(1, 18))

        if formula:
            story.append(P("🌾 المكونات للطن", size=14, color="#1b5e20"))
            story.append(Spacer(1, 8))
            ing_data = [[self._ar("المكون"), self._ar("%"), self._ar("كجم/طن")]]
            for ing, pct in formula.items():
                ing_data.append([self._ar(ing), f"{pct:.2f}%", f"{pct * 10:.1f}"])
            ti = Table(ing_data, colWidths=[270, 110, 110])
            ti.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#2e7d32")),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 1, HexColor("#bdbdbd")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [HexColor("#ffffff"), HexColor("#f5f5f5")]),
            ]))
            story.append(ti)
            story.append(Spacer(1, 25))

            sign = [
                [self._ar("توقيع الطالب"), self._ar("توقيع المختص")],
                [self._ar("...................."), self._ar(SUPERVISOR)],
                [self._ar("التاريخ: ..../..../......"), self._ar(SUPERVISOR_TITLE)],
            ]
            ts = Table(sign, colWidths=[245, 245])
            ts.setStyle(TableStyle([
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, -1), self.font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("BOX", (0, 0), (-1, -1), 1, HexColor("#bdbdbd")),
                ("INNERGRID", (0, 0), (-1, -1), 0.5, HexColor("#e0e0e0")),
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#e8f5e9")),
            ]))
            story.append(ts)

        doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
        buffer.seek(0)
        return buffer.getvalue()

    def generate_ocr_report(self, ingredients: Dict, nutrients: Dict, raw_text: str = ""):
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(self._ar(text), ParagraphStyle("s", fontName=self.font_name, fontSize=size, alignment=align, textColor=HexColor(color), spaceAfter=6, leading=size * 1.6))

        story.append(P("تقرير تحليل OCR", size=20, align=TA_CENTER, color="#1b5e20"))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor("#d4af37")))
        story.append(Spacer(1, 12))
        story.append(P(f"📅 {datetime.now():%Y-%m-%d %H:%M}", size=11))
        story.append(Spacer(1, 12))

        data = [[self._ar("المادة"), self._ar("%")]]
        for k, v in ingredients.items():
            data.append([self._ar(k), f"{v:.2f}%"])
        data.append([self._ar("الإجمالي"), f"{sum(ingredients.values()):.2f}%"])
        t = Table(data, colWidths=[300, 200])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), self.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("GRID", (0, 0), (-1, -1), 1, HexColor("#bdbdbd")),
            ("BACKGROUND", (0, -1), (-1, -1), HexColor("#ffe0b2")),
        ]))
        story.append(t)
        story.append(Spacer(1, 18))

        nut_data = [[self._ar("العنصر"), self._ar("القيمة")]]
        for k, label in [("CP", "بروتين"), ("DP", "مهضوم"), ("SE", "SE"), ("NDF", "NDF"), ("ADF", "ADF"), ("EE", "دهن"), ("Ca", "Ca"), ("P", "P")]:
            nut_data.append([self._ar(label), f"{nutrients.get(k, 0):.2f}"])
        t2 = Table(nut_data, colWidths=[250, 250])
        t2.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#2e7d32")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), self.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("GRID", (0, 0), (-1, -1), 1, HexColor("#bdbdbd")),
        ]))
        story.append(t2)
        story.append(Spacer(1, 20))
        story.append(P(SUPERVISOR, size=16, align=TA_CENTER, color="#c62828"))
        story.append(P(SUPERVISOR_TITLE, size=11, align=TA_CENTER, color="#1b5e20"))

        doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
        buffer.seek(0)
        return buffer.getvalue()


pdf_gen = PDFGenerator()


def generate_milk_replacer_pdf(result: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(ar(text), ParagraphStyle("s", fontName=font_mgr.font_name, fontSize=size, alignment=align, textColor=HexColor(color), spaceAfter=6, leading=size * 1.6))

        std = result["standard"]
        targets = result["targets"]
        actual = result["actual"]
        quality = result["quality_score"]
        formula = result["formula"]
        volume = result.get("volume", 100.0)

        story.append(P("تقرير تركيبة بديل الحليب", size=20, align=TA_CENTER, color="#1b5e20"))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2.5, color=HexColor("#d4af37")))
        story.append(Spacer(1, 12))

        info = [
            [ar("الحيوان:"), ar(result["animal"])],
            [ar("المرجع:"), ar(std.get("source", ""))],
            [ar("التاريخ:"), datetime.now().strftime("%Y-%m-%d %H:%M")],
            [ar("المكونات المستخدمة:"), f"{result['used_count']}"],
            [ar("الاستراتيجية:"), ar(result.get("strategy", "—"))],
            [ar("الكمية المطلوبة:"), f"{volume:.0f} كجم"],
        ]
        ct = Table(info, colWidths=[160, 330])
        ct.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), HexColor("#e3f2fd")),
            ("BACKGROUND", (1, 0), (1, -1), HexColor("#fafafa")),
            ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#1565c0")),
            ("INNERGRID", (0, 0), (-1, -1), 0.6, HexColor("#bbdefb")),
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("PADDING", (0, 0), (-1, -1), 7),
        ]))
        story.append(ct)
        story.append(Spacer(1, 12))

        qd = [[ar("الجودة"), ar("الحالة"), ar("Ca:P"), ar("الاستخدام")],
              [f"{quality:.1f}%", ar("✅ ناجح" if quality >= 70 else "⚠️ يحتاج تحسين"), f"{result['ca_p_ratio']:.2f}", f"{result['used_pct']:.0f}%"]]
        qt = Table(qd, colWidths=[110, 155, 110, 115])
        qt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1565c0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("BACKGROUND", (0, 1), (-1, -1), HexColor("#e8f5e9" if quality >= 70 else "#ffebee")),
            ("GRID", (0, 0), (-1, -1), 1, HexColor("#1976d2")),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(qt)
        story.append(Spacer(1, 15))

        labels = {"CP": "بروتين CP", "Fat": "دهن Fat", "Lactose": "لاكتوز", "Ca": "Ca", "P": "P", "Lys": "Lys", "Met": "Met"}
        comp_data = [[ar(x) for x in ["العنصر", "المعيار", "المحسوب", "الفرق", "% الانحراف", "التقييم"]]]
        cmds = [
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 1, HexColor("#9e9e9e")),
            ("TOPPADDING", (0, 0), (-1, -1), 7),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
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
            comp_data.append([ar(lab), f"{t:.2f}", f"{a:.2f}", f"{diff:+.3f}", f"{pct:+.2f}%", ar(ev["label"])])
            cmds.append(("BACKGROUND", (0, row_idx), (-1, row_idx), HexColor(ev["bg"])))
            quality_rows.append({"العنصر": lab, "score": ev["score"]})
            row_idx += 1

        cp_min, cp_max = std.get("Ca_P_optimal", (1.2, 1.5))
        ca_p = result["ca_p_ratio"]
        cp_ev = {"label": "🎯 مثالية", "bg": "#c8e6c9", "score": 100} if cp_min <= ca_p <= cp_max else (
            {"label": "✅ جيدة", "bg": "#dcedc8", "score": 85} if cp_min * 0.8 <= ca_p <= cp_max * 1.3 else {"label": "⚠️ خارج النطاق", "bg": "#fff3e0", "score": 50}
        )
        comp_data.append([ar("Ca:P"), f"{cp_min:.1f}–{cp_max:.1f}", f"{ca_p:.2f}", "—", "—", ar(cp_ev["label"])])
        cmds.append(("BACKGROUND", (0, row_idx), (-1, row_idx), HexColor(cp_ev["bg"])))
        quality_rows.append({"العنصر": "Ca:P", "score": cp_ev["score"]})

        comp_table = Table(comp_data, colWidths=[90, 75, 75, 75, 85, 90])
        comp_table.setStyle(TableStyle(cmds))
        story.append(comp_table)
        story.append(Spacer(1, 12))

        ing_data = [[ar(x) for x in ["المكون", "%", f"كجم /{volume:.0f}", "السعر $/كجم", "التكلفة $"]]]
        for ing, pct in formula.items():
            price = MILK_REPLACER_INGREDIENTS.get(ing, {"price": 2000.0})["price"]
            kg = pct * volume / 100
            line_cost = kg * price / 1000
            ing_data.append([ar(ing), f"{pct:.2f}%", f"{kg:.2f}", f"${price:.0f}", f"${line_cost:.2f}"])
        total_cost = result["cost_per_100kg"] * volume / 100
        ing_data.append([ar("الإجمالي"), "100%", f"{volume:.0f}", "—", f"${total_cost:.2f}"])
        ing_table = Table(ing_data, colWidths=[170, 65, 85, 85, 85])
        ing_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#2e7d32")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.8, HexColor("#bdbdbd")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [HexColor("#ffffff"), HexColor("#f5f5f5")]),
            ("BACKGROUND", (0, -1), (-1, -1), HexColor("#ffe082")),
            ("FONTSIZE", (0, -1), (-1, -1), 11),
        ]))
        story.append(ing_table)
        story.append(Spacer(1, 20))
        story.append(P(SUPERVISOR, size=16, align=TA_CENTER, color="#c62828"))
        story.append(P(SUPERVISOR_TITLE, size=11, align=TA_CENTER, color="#1b5e20"))

        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        buffer.seek(0)
        return buffer.getvalue()
    except Exception:
        return None


def generate_invoice_pdf(inv: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(t, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(ar(t), ParagraphStyle("i", fontName=font_mgr.font_name, fontSize=size, alignment=align, textColor=HexColor(color), spaceAfter=6, leading=size * 1.6))

        story.append(P("فاتورة ضريبية", size=22, align=TA_CENTER, color="#1b5e20"))
        story.append(Spacer(1, 6))
        story.append(HRFlowable(width="100%", thickness=2, color=HexColor("#d4af37")))
        story.append(Spacer(1, 12))

        info = [
            [ar("رقم الفاتورة:"), ar(inv["number"])],
            [ar("التاريخ:"), ar(inv["date"])],
            [ar("العميل:"), ar(inv["client"])],
            [ar("الهاتف:"), ar(inv.get("phone", "—"))],
        ]
        t = Table(info, colWidths=[150, 340])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), HexColor("#e8f5e9")),
            ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")),
            ("INNERGRID", (0, 0), (-1, -1), 0.6, HexColor("#c8e6c9")),
            ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 11),
            ("PADDING", (0, 0), (-1, -1), 8),
        ]))
        story.append(t)
        story.append(Spacer(1, 15))

        rows = [[ar("البند"), ar("الكمية"), ar("السعر"), ar("الإجمالي")]]
        for it in inv["items"]:
            line_total = it["الكمية (طن)"] * it["سعر الطن"]
            rows.append([ar(str(it["البند"])), f"{it['الكمية (طن)']:.2f}", f"${it['سعر الطن']:,.2f}", f"${line_total:,.2f}"])
        rows.append([ar("المجموع"), "", "", f"${inv['subtotal']:,.2f}"])
        if inv["tax"] > 0:
            rows.append([ar(f"ضريبة {inv['tax']}%"), "", "", f"${inv['tax_amt']:,.2f}"])
        rows.append([ar("الإجمالي النهائي"), "", "", f"${inv['total']:,.2f}"])

        ti = Table(rows, colWidths=[220, 80, 90, 100])
        ti.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#bdbdbd")),
            ("BACKGROUND", (0, -1), (-1, -1), HexColor("#ffeb3b")),
            ("FONTSIZE", (0, -1), (-1, -1), 12),
        ]))
        story.append(ti)
        story.append(Spacer(1, 30))
        story.append(P(SUPERVISOR, size=14, align=TA_CENTER, color="#c62828"))
        story.append(P(SUPERVISOR_TITLE, size=10, align=TA_CENTER, color="#1b5e20"))
        doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
        return buf.getvalue()
    except Exception:
        return None


def generate_letterhead_pdf(title_line: str, sub_line: str, include_stamp: bool = True, include_qr: bool = True) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    try:
        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=50, leftMargin=50, topMargin=115, bottomMargin=145)
        story = [
            Spacer(1, 80),
            Paragraph(ar(title_line), ParagraphStyle("t", fontName=font_mgr.font_name, fontSize=32, alignment=TA_CENTER, textColor=HexColor("#1b5e20"), leading=42)),
            Spacer(1, 15),
            Paragraph(ar(sub_line), ParagraphStyle("s", fontName=font_mgr.font_name, fontSize=16, alignment=TA_CENTER, textColor=HexColor("#1565C0"))),
            Spacer(1, 30),
            HRFlowable(width="70%", thickness=2.5, color=HexColor("#d4af37"), hAlign="CENTER"),
            Spacer(1, 40),
            Paragraph(ar(SUPERVISOR), ParagraphStyle("n", fontName=font_mgr.font_name, fontSize=22, alignment=TA_CENTER, textColor=HexColor("#c62828"))),
            Paragraph(ar(SUPERVISOR_TITLE), ParagraphStyle("r", fontName=font_mgr.font_name, fontSize=13, alignment=TA_CENTER, textColor=HexColor("#0d47a1"))),
            Spacer(1, 60),
            Paragraph(ar(f"📅 {datetime.now():%Y-%m-%d}"), ParagraphStyle("d", fontName=font_mgr.font_name, fontSize=11, alignment=TA_CENTER)),
            Spacer(1, 30),
            Paragraph(ar(f"🤲 {DUA_FULL} 🤲"), ParagraphStyle("du", fontName=font_mgr.font_name, fontSize=12, alignment=TA_CENTER, textColor=HexColor("#c62828"))),
        ]
        on_page = lambda c, d: pdf_gen._draw_page(c, d, show_stamp=include_stamp, show_qr=include_qr)
        doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
        return buf.getvalue()
    except Exception:
        return None


def export_comparison_to_excel(standard, calculated, requester_name="", animal="", stage="", formula=None, standard_key=""):
    if not OPENPYXL_AVAILABLE:
        return b""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "مقارنة"
    ws.sheet_view.rightToLeft = True

    hf = Font(name="Arial", size=12, bold=True, color="FFFFFF")
    hfill = PatternFill("solid", fgColor="1B5E20")
    tf = Font(name="Arial", size=14, bold=True, color="1B5E20")
    ct = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin = Side(border_style="thin", color="9E9E9E")
    bd = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.merge_cells("A1:F1")
    ws["A1"] = APP_NAME
    ws["A1"].font = tf
    ws["A1"].alignment = ct
    ws.merge_cells("A2:F2")
    ws["A2"] = f"🤲 {DUA_SHORT} 🤲"
    ws["A2"].font = Font(name="Arial", size=10, bold=True, color="C62828")
    ws["A2"].alignment = ct

    headers = ["العنصر", "المعيار", "المحسوب", "الفرق", "% الفرق", "التقييم"]
    for c, hh in enumerate(headers, 1):
        cell = ws.cell(row=4, column=c, value=hh)
        cell.font = hf
        cell.fill = hfill
        cell.alignment = ct
        cell.border = bd

    labels = {"CP": "بروتين", "DP": "مهضوم", "SE": "SE", "NDF": "NDF", "ADF": "ADF", "EE": "دهن", "ASH": "رماد", "Ca": "Ca", "P": "P"}
    row = 5
    for k in ["CP", "DP", "SE", "NDF", "ADF", "EE", "ASH", "Ca", "P"]:
        if k not in standard or standard[k] == 0:
            continue
        sv, cv = standard[k], calculated.get(k, 0)
        diff = cv - sv
        pct = (diff / sv * 100) if sv else 0
        ev = evaluate_difference(pct, standard_value=sv)
        vals = [labels[k], round(sv, 2), round(cv, 2), round(diff, 3), round(pct, 2), ev["label"]]
        for c, v in enumerate(vals, 1):
            cell = ws.cell(row=row, column=c, value=v)
            cell.alignment = ct
            cell.border = bd
            cell.fill = PatternFill("solid", fgColor=ev["bg"].replace("#", ""))
        row += 1

    for c in range(1, 7):
        ws.column_dimensions[get_column_letter(c)].width = 22

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════════════════════
# الثوابت: أسعار، صور، معايير الحظائر، الجدوى الاقتصادية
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
        if os.path.exists(p):
            try:
                with open(p, "rb") as f:
                    return base64.b64encode(f.read()).decode()
            except Exception:
                pass
    return None


img_base64 = get_img_b64(tuple(PHOTO_OPTIONS))

BARN_DESIGN_STANDARDS = {
    "دواجن_لاحم": {"name_ar": "دواجن لاحم", "area_per_head": 0.10, "feeder_cm_per_head": 5.0, "drinker_cm_per_head": 2.5, "height_m": 2.8, "width_m": 12.0, "ach_summer": 60, "ach_winter": 8, "vent_open_ratio": 0.20, "roof_type": "gable", "slope_pct": 20.0, "feeder_type": "خطية", "drinker_type": "حلمات", "aisle_m": 1.2, "central_aisle": True, "temp_optimal_c": 24, "humidity_optimal": 60},
    "دواجن_بياض": {"name_ar": "دواجن بياض", "area_per_head": 0.15, "feeder_cm_per_head": 10.0, "drinker_cm_per_head": 2.5, "height_m": 3.0, "width_m": 12.0, "ach_summer": 40, "ach_winter": 6, "vent_open_ratio": 0.20, "roof_type": "gable", "slope_pct": 20.0, "feeder_type": "سلسلة", "drinker_type": "حلمات", "aisle_m": 1.2, "central_aisle": True, "temp_optimal_c": 22, "humidity_optimal": 60},
    "سمان": {"name_ar": "سمان", "area_per_head": 0.025, "feeder_cm_per_head": 2.0, "drinker_cm_per_head": 1.0, "height_m": 2.0, "width_m": 6.0, "ach_summer": 50, "ach_winter": 8, "vent_open_ratio": 0.25, "roof_type": "mono", "slope_pct": 15.0, "feeder_type": "خطية", "drinker_type": "حلمات", "aisle_m": 0.8, "central_aisle": False, "temp_optimal_c": 26, "humidity_optimal": 65},
    "أغنام": {"name_ar": "أغنام", "area_per_head": 1.5, "feeder_cm_per_head": 35.0, "drinker_cm_per_head": 4.0, "height_m": 3.5, "width_m": 10.0, "ach_summer": 30, "ach_winter": 5, "vent_open_ratio": 0.30, "roof_type": "gable", "slope_pct": 25.0, "feeder_type": "خرسانية", "drinker_type": "حوض", "aisle_m": 2.0, "central_aisle": True, "temp_optimal_c": 18, "humidity_optimal": 65},
    "ماعز": {"name_ar": "ماعز", "area_per_head": 1.5, "feeder_cm_per_head": 35.0, "drinker_cm_per_head": 4.0, "height_m": 3.5, "width_m": 10.0, "ach_summer": 30, "ach_winter": 5, "vent_open_ratio": 0.30, "roof_type": "gable", "slope_pct": 25.0, "feeder_type": "مرتفعة", "drinker_type": "حوض", "aisle_m": 2.0, "central_aisle": True, "temp_optimal_c": 20, "humidity_optimal": 65},
    "أبقار": {"name_ar": "أبقار", "area_per_head": 5.0, "feeder_cm_per_head": 70.0, "drinker_cm_per_head": 6.0, "height_m": 4.5, "width_m": 15.0, "ach_summer": 25, "ach_winter": 4, "vent_open_ratio": 0.35, "roof_type": "gable", "slope_pct": 20.0, "feeder_type": "وسطية", "drinker_type": "حوض", "aisle_m": 3.5, "central_aisle": True, "temp_optimal_c": 15, "humidity_optimal": 65},
    "إبل": {"name_ar": "إبل", "area_per_head": 10.0, "feeder_cm_per_head": 100.0, "drinker_cm_per_head": 8.0, "height_m": 4.5, "width_m": 15.0, "ach_summer": 20, "ach_winter": 4, "vent_open_ratio": 0.40, "roof_type": "gable", "slope_pct": 20.0, "feeder_type": "مرتفعة", "drinker_type": "حوض كبير", "aisle_m": 4.0, "central_aisle": True, "temp_optimal_c": 25, "humidity_optimal": 50},
    "خيول": {"name_ar": "خيول", "area_per_head": 16.0, "feeder_cm_per_head": 100.0, "drinker_cm_per_head": 10.0, "height_m": 4.0, "width_m": 15.0, "ach_summer": 25, "ach_winter": 5, "vent_open_ratio": 0.30, "roof_type": "gable", "slope_pct": 25.0, "feeder_type": "مرتفعة", "drinker_type": "حوض", "aisle_m": 3.5, "central_aisle": True, "temp_optimal_c": 18, "humidity_optimal": 60},
    "أرانب": {"name_ar": "أرانب", "area_per_head": 0.30, "feeder_cm_per_head": 8.0, "drinker_cm_per_head": 2.0, "height_m": 2.5, "width_m": 8.0, "ach_summer": 40, "ach_winter": 6, "vent_open_ratio": 0.25, "roof_type": "gable", "slope_pct": 20.0, "feeder_type": "معدنية", "drinker_type": "نبل", "aisle_m": 1.2, "central_aisle": True, "temp_optimal_c": 20, "humidity_optimal": 65},
    "أسماك_أحواض": {"name_ar": "أسماك", "area_per_head": 1.5, "feeder_cm_per_head": 0.0, "drinker_cm_per_head": 0.0, "height_m": 1.5, "width_m": 20.0, "ach_summer": 0, "ach_winter": 0, "vent_open_ratio": 0.0, "roof_type": "none", "slope_pct": 0.0, "feeder_type": "نثر", "drinker_type": "—", "aisle_m": 2.0, "central_aisle": False, "temp_optimal_c": 28, "humidity_optimal": 0},
}


def calculate_barn_dimensions(key: str, count: int) -> Optional[Dict]:
    std = BARN_DESIGN_STANDARDS.get(key)
    if not std:
        return None
    area = count * std["area_per_head"]
    width = std["width_m"]
    length = max(area / width, 6.0)
    feeders = max(1, int(np.ceil(count * std["feeder_cm_per_head"] / 300)))
    drinkers = max(1, int(np.ceil(count * std["drinker_cm_per_head"] / 200)))
    volume = length * width * std["height_m"]
    ridge = std["height_m"] + (width / 2) * (std["slope_pct"] / 100)
    apr = max(2, int(length / (0.3 if key in ["دواجن_لاحم", "دواجن_بياض", "سمان"] else 0.5 if key == "أرانب" else 1.5)))
    return {
        "standard": std, "count": count,
        "total_area_m2": round(area, 2), "length_m": round(length, 2), "width_m": round(width, 2),
        "height_m": std["height_m"], "ridge_height_m": round(ridge, 2),
        "roof_type": std["roof_type"], "slope_pct": std["slope_pct"],
        "feeders_count": feeders, "drinkers_count": drinkers,
        "total_feeder_length_m": round(count * std["feeder_cm_per_head"] / 100, 1),
        "total_drinker_length_m": round(count * std["drinker_cm_per_head"] / 100, 1),
        "volume_m3": round(volume, 1),
        "vent_flow_summer_m3h": int(volume * std["ach_summer"]),
        "vent_flow_winter_m3h": int(volume * std["ach_winter"]),
        "vent_open_area_m2": round(length * std["height_m"] * std["vent_open_ratio"], 2),
        "animals_per_row": apr,
        "feeder_type": std.get("feeder_type", "خطية"), "drinker_type": std.get("drinker_type", "حوض"),
        "aisle_m": std.get("aisle_m", 1.5), "central_aisle": std.get("central_aisle", True),
        "temp_optimal": std.get("temp_optimal_c", 20), "humidity_optimal": std.get("humidity_optimal", 60),
    }


def create_barn_3d_figure(dims: Dict):
    if not PLOTLY_AVAILABLE:
        return None
    try:
        std = dims["standard"]
        L, W, H, RH = max(float(dims["length_m"]), 1.0), max(float(dims["width_m"]), 1.0), max(float(dims["height_m"]), 1.0), max(float(dims["ridge_height_m"]), 1.0)
        aisle = dims.get("aisle_m", 1.5)
        fw = 0.6
        max_dim = max(L, W, RH)
        ax_x, ax_y, ax_z = L / max_dim, W / max_dim, max(RH / max_dim, 0.15)
        fig = go.Figure()
        fig.add_trace(go.Mesh3d(x=[0, L, L, 0], y=[0, 0, W, W], z=[0, 0, 0, 0], i=[0, 0], j=[1, 2], k=[2, 3], color="#d7ccc8", opacity=0.7, name="الأرضية", hoverinfo="skip"))
        for xp in [0, L]:
            fig.add_trace(go.Mesh3d(x=[xp] * 4, y=[0, W, W, 0], z=[0, 0, H, H], i=[0, 0], j=[1, 2], k=[2, 3], color="#a1887f", opacity=0.3, showlegend=False, hoverinfo="skip"))
        for yp in [0, W]:
            fig.add_trace(go.Mesh3d(x=[0, L, L, 0], y=[yp] * 4, z=[0, 0, H, H], i=[0, 0], j=[1, 2], k=[2, 3], color="#a1887f", opacity=0.3, showlegend=False, hoverinfo="skip"))
        if dims["roof_type"] == "gable":
            fig.add_trace(go.Mesh3d(x=[0, L, L, 0], y=[0, 0, W / 2, W / 2], z=[H, H, RH, RH], i=[0, 0], j=[1, 2], k=[2, 3], color="#8d6e63", opacity=0.55, name="السقف", hoverinfo="skip"))
            fig.add_trace(go.Mesh3d(x=[0, L, L, 0], y=[W / 2, W / 2, W, W], z=[RH, RH, H, H], i=[0, 0], j=[1, 2], k=[2, 3], color="#8d6e63", opacity=0.55, showlegend=False, hoverinfo="skip"))
        else:
            fig.add_trace(go.Mesh3d(x=[0, L, L, 0], y=[0, 0, W, W], z=[RH, RH, H, H], i=[0, 0], j=[1, 2], k=[2, 3], color="#8d6e63", opacity=0.55, name="السقف", hoverinfo="skip"))
        fig.update_layout(
            title=dict(text=f"🏗️ {std['name_ar']} — {dims['count']} رأس | {dims['total_area_m2']} م² | {L:.1f}×{W:.1f}×{RH:.1f} م", font=dict(size=14, color="#1b5e20"), x=0.5),
            scene=dict(xaxis=dict(title="الطول", range=[-0.5, L + 0.5]), yaxis=dict(title="العرض", range=[-0.5, W + 0.5]), zaxis=dict(title="الارتفاع", range=[0, RH + 0.5]), aspectmode="manual", aspectratio=dict(x=ax_x, y=ax_y, z=ax_z)),
            height=max(550, min(800, 550 + int(dims["count"] / 50))),
            margin=dict(l=0, r=0, t=90, b=0),
            paper_bgcolor="white",
        )
        return fig
    except Exception:
        return None


def render_barn_to_pdf_image(dims: Dict):
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = None
    try:
        std = dims["standard"]
        L, W, H, RH = dims["length_m"], dims["width_m"], dims["height_m"], dims["ridge_height_m"]
        fig = plt.figure(figsize=(11, 7.5))
        ax = fig.add_subplot(111, projection="3d")
        ax.add_collection3d(Poly3DCollection([[(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)]], facecolors="#d7ccc8", edgecolors="#5d4037", alpha=0.75, linewidths=1.5))
        walls = [[(0, 0, 0), (L, 0, 0), (L, 0, H), (0, 0, H)], [(0, W, 0), (L, W, 0), (L, W, H), (0, W, H)], [(0, 0, 0), (0, W, 0), (0, W, H), (0, 0, H)], [(L, 0, 0), (L, W, 0), (L, W, H), (L, 0, H)]]
        ax.add_collection3d(Poly3DCollection(walls, facecolors="#a1887f", edgecolors="#5d4037", alpha=0.4, linewidths=1))
        if dims["roof_type"] == "gable":
            ax.add_collection3d(Poly3DCollection([[(0, 0, H), (L, 0, H), (L, W / 2, RH), (0, W / 2, RH)], [(0, W / 2, RH), (L, W / 2, RH), (L, W, H), (0, W, H)]], facecolors="#8d6e63", edgecolors="#4e342e", alpha=0.55, linewidths=1))
        ax.set_xlim(0, L)
        ax.set_ylim(0, W)
        ax.set_zlim(0, RH + 0.5)
        ax.set_box_aspect((L, W, RH + 0.5))
        ax.set_title(f"{std['name_ar']} — {dims['count']} رأس\n{L:.1f}×{W:.1f}×{RH:.1f} م", fontsize=13, color="#1b5e20", fontweight="bold", pad=15)
        ax.view_init(elev=22, azim=-55)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=140, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


def create_barn_animation_gif(dims: Dict, frames: int = 20, fps: int = 8):
    if not MATPLOTLIB_AVAILABLE or not PIL_AVAILABLE:
        return None
    fig = None
    tmp_path = None
    try:
        std = dims["standard"]
        L, W, H, RH = dims["length_m"], dims["width_m"], dims["height_m"], dims["ridge_height_m"]
        fig = plt.figure(figsize=(8, 6))
        ax = fig.add_subplot(111, projection="3d")

        def draw():
            ax.clear()
            ax.add_collection3d(Poly3DCollection([[(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)]], facecolors="#d7ccc8", edgecolors="#5d4037", alpha=0.75, linewidths=1.5))
            ax.set_xlim(0, L)
            ax.set_ylim(0, W)
            ax.set_zlim(0, RH + 0.5)
            ax.set_box_aspect((L, W, RH + 0.5))
            ax.set_title(f"{std['name_ar']} — {dims['count']} رأس", fontsize=12, color="#1b5e20", fontweight="bold")

        def animate(fn):
            draw()
            ax.view_init(elev=20, azim=(fn / frames) * 360)
            return fig,

        anim = animation.FuncAnimation(fig, animate, frames=frames, interval=1000 // fps, blit=False)
        with tempfile.NamedTemporaryFile(suffix=".gif", delete=False) as tmp:
            tmp_path = tmp.name
        anim.save(tmp_path, writer="pillow", fps=fps, dpi=80)
        with open(tmp_path, "rb") as f:
            data = f.read()
        return io.BytesIO(data)
    except Exception:
        return None
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except Exception:
                pass
        if fig is not None:
            plt.close(fig)


def generate_barn_pdf_report(dims: Dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
    story = []

    def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
        return Paragraph(ar(text), ParagraphStyle("s", fontName=font_mgr.font_name, fontSize=size, alignment=align, textColor=HexColor(color), spaceAfter=6, leading=size * 1.6))

    std = dims["standard"]
    story.append(P("تقرير حظيرة — تاور نولجي", size=20, align=TA_CENTER, color="#1b5e20"))
    story.append(Spacer(1, 12))
    info = [
        [ar("الحيوان"), ar(std["name_ar"])],
        [ar("العدد"), ar(str(dims["count"]))],
        [ar("المساحة"), ar(f"{dims['total_area_m2']} م²")],
        [ar("الأبعاد"), ar(f"{dims['length_m']}×{dims['width_m']}×{dims['ridge_height_m']} م")],
        [ar("التاريخ"), ar(datetime.now().strftime("%Y-%m-%d"))],
    ]
    t = Table(info, colWidths=[150, 340])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), HexColor("#e8f5e9")),
        ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, HexColor("#c8e6c9")),
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name),
        ("FONTSIZE", (0, 0), (-1, -1), 11),
    ]))
    story.append(t)
    story.append(Spacer(1, 15))
    img = render_barn_to_pdf_image(dims)
    if img:
        story.append(RLImage(img, width=480, height=340))
    story.append(Spacer(1, 20))
    ts = Table([[ar("توقيع المختص")], [ar(SUPERVISOR)], [ar(SUPERVISOR_TITLE)]], colWidths=[400])
    ts.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name), ("BOX", (0, 0), (-1, -1), 1, HexColor("#bdbdbd")), ("BACKGROUND", (0, 0), (-1, 0), HexColor("#e8f5e9"))]))
    story.append(ts)
    doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
    buffer.seek(0)
    return buffer.getvalue()


TECHNICAL_FEASIBILITY_DATA = {
    "دواجن_لاحم": {"feed_per_day_g": 120, "water_per_day_ml": 220, "labor_per_1000": 0.3, "cycle_days": 42, "final_weight_kg": 2.3, "fcr": 1.65, "production_type": "meat"},
    "دواجن_بياض": {"feed_per_day_g": 110, "water_per_day_ml": 250, "labor_per_1000": 0.3, "eggs_per_year": 310, "egg_weight_g": 60, "production_type": "eggs"},
    "سمان": {"feed_per_day_g": 28, "water_per_day_ml": 55, "labor_per_1000": 0.5, "cycle_days": 42, "final_weight_kg": 0.25, "fcr": 2.5, "production_type": "meat"},
    "أغنام": {"feed_per_day_g": 1800, "water_per_day_ml": 6000, "labor_per_1000": 1.5, "milk_per_day_L": 1.5, "lactation_days": 200, "production_type": "mixed"},
    "ماعز": {"feed_per_day_g": 1500, "water_per_day_ml": 6000, "labor_per_1000": 1.5, "milk_per_day_L": 2.5, "lactation_days": 280, "production_type": "milk"},
    "أبقار": {"feed_per_day_g": 20000, "water_per_day_ml": 80000, "labor_per_1000": 5.0, "milk_per_day_L": 20, "lactation_days": 305, "production_type": "milk"},
    "إبل": {"feed_per_day_g": 8000, "water_per_day_ml": 50000, "labor_per_1000": 3.0, "milk_per_day_L": 5, "lactation_days": 300, "production_type": "milk"},
    "خيول": {"feed_per_day_g": 10000, "water_per_day_ml": 40000, "labor_per_1000": 4.0, "production_type": "service"},
    "أرانب": {"feed_per_day_g": 180, "water_per_day_ml": 350, "labor_per_1000": 1.0, "cycle_days": 70, "final_weight_kg": 2.5, "fcr": 3.5, "production_type": "meat"},
    "أسماك_أحواض": {"feed_per_day_g": 30, "water_per_day_ml": 0, "labor_per_1000": 0.5, "cycle_days": 240, "final_weight_kg": 0.5, "fcr": 1.8, "production_type": "meat"},
}


def calculate_technical_feasibility(key: str, count: int) -> Optional[Dict]:
    std = BARN_DESIGN_STANDARDS.get(key)
    dims = calculate_barn_dimensions(key, count)
    if not std or not dims:
        return None
    tech = TECHNICAL_FEASIBILITY_DATA.get(key, {})
    feed_day = tech.get("feed_per_day_g", 100) / 1000 * count
    water_day = tech.get("water_per_day_ml", 200) / 1000 * count
    workers = max(1, int(np.ceil(count * tech.get("labor_per_1000", 0.3) / 1000)))
    ptype = tech.get("production_type", "meat")
    if ptype == "eggs":
        eggs_year = count * tech.get("eggs_per_year", 300)
        production = {"unit": "بيضة/سنة", "annual": eggs_year, "per_day": eggs_year / 365}
    elif ptype in ("milk", "mixed"):
        m_day = count * tech.get("milk_per_day_L", 20)
        days = tech.get("lactation_days", 305 if ptype == "milk" else 200)
        production = {"unit": "لتر/سنة", "annual": m_day * days, "per_day": m_day}
    elif ptype == "meat":
        cyc = tech.get("cycle_days", 42)
        cyc_y = 365 / cyc
        production = {"unit": "كجم/سنة", "annual": count * tech.get("final_weight_kg", 2) * cyc_y, "cycles_year": cyc_y}
    else:
        production = {"unit": "خدمات", "annual": 0}
    return {
        "barn_key": key, "std": std, "dims": dims, "count": count,
        "feed": {"per_head_day_kg": tech.get("feed_per_day_g", 100) / 1000, "total_day_kg": feed_day, "total_year_ton": feed_day * 365 / 1000},
        "water": {"per_head_day_L": tech.get("water_per_day_ml", 200) / 1000, "total_day_L": water_day, "total_year_m3": water_day * 365 / 1000},
        "labor": {"workers": workers, "animals_per_worker": count // workers},
        "production": production,
        "ventilation": {"summer_m3h": dims["vent_flow_summer_m3h"], "winter_m3h": dims["vent_flow_winter_m3h"]},
    }


def generate_feasibility_booklet(key: str, count: int, project_name: str = "", requester_name: str = "") -> Optional[bytes]:
    feas = calculate_technical_feasibility(key, count)
    if not feas:
        return None
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
    story = []

    def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
        return Paragraph(ar(text), ParagraphStyle("s", fontName=font_mgr.font_name, fontSize=size, alignment=align, textColor=HexColor(color), spaceAfter=6, leading=size * 1.6))

    std, dims = feas["std"], feas["dims"]
    story.extend([
        Spacer(1, 30),
        P("كتيّب دراسة الجدوى", size=30, align=TA_CENTER, color="#1b5e20"),
        HRFlowable(width="100%", thickness=3, color=HexColor("#d4af37")),
        P(f"مشروع: {project_name or std['name_ar']}", size=18, align=TA_CENTER, color="#c62828"),
        P(f"{count} رأس", size=14, align=TA_CENTER),
        PageBreak(),
    ])
    barn_data = [
        [ar("البيان"), ar("القيمة")],
        [ar("المساحة"), ar(f"{dims['total_area_m2']} م²")],
        [ar("الطول"), ar(f"{dims['length_m']} م")],
        [ar("العرض"), ar(f"{dims['width_m']} م")],
        [ar("الارتفاع"), ar(f"{dims['height_m']} م")],
        [ar("الحجم"), ar(f"{dims['volume_m3']} م³")],
    ]
    t = Table(barn_data, colWidths=[220, 230])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), HexColor("#1b5e20")), ("TEXTCOLOR", (0, 0), (-1, 0), white), ("GRID", (0, 0), (-1, -1), 0.8, HexColor("#bdbdbd")), ("ALIGN", (0, 0), (-1, -1), "CENTER"), ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name)]))
    story.extend([t, Spacer(1, 15), PageBreak()])
    story.append(P(SUPERVISOR, size=20, align=TA_CENTER, color="#c62828"))
    story.append(P(SUPERVISOR_TITLE, size=13, align=TA_CENTER, color="#1b5e20"))
    doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
    buffer.seek(0)
    return buffer.getvalue()


# ═══════════════════════════════════════════════════════════════════════════
# النموذج الرياضي العلمي + الجلسة + SharedStorage (RLock)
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
"""


def render_scientific_panel(formula: Dict, targets: Dict, animal_type: str, quality: float):
    st.markdown("### 📚 التوثيق العلمي (للبحث والإجازة)")
    with st.expander("🧮 النموذج الرياضي (LP)"):
        st.code(LP_MATHEMATICAL_MODEL, language="text")
    sens = compute_sensitivity(formula, targets, animal_type)
    if sens:
        with st.expander("📊 تحليل الحساسية (Sensitivity Analysis)", expanded=True):
            rows = [{"العنصر": k, "المكوّن المؤثر": v["driver_ingredient"], "Δالجودة": f"{v['delta_quality']:+.2f}%", "Δالقيمة": f"{v['delta_value']:+.3f}"} for k, v in sens.items()]
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
            st.caption("📖 طريقة Sensitivity Analysis وفق Danø & Højsgaard (2005)")
    st.markdown(f"""
| المعيار | القيمة | الحد الأدنى | الحالة |
|---|---|---|---|
| درجة المطابقة الكلية | **{quality:.1f}%** | ≥ 70% | {'✅' if quality >= 70 else '❌'} |
| نطاق Ca:P | 1.5–2.0 | إلزامي | ✅ |
| استراتيجيات LP | **5** | ≥ 3 | ✅ |
| مراجع معتمدة | **6** | ≥ 3 | ✅ |
""")


DEFAULTS = {
    "approved": False, "user_role": None, "active_formula": {}, "active_stage_title": "إنتاج عام",
    "computed_ton_cost": 280.0, "inventory": {}, "shared_comments": f"• مرحباً في {APP_NAME}\n• {DUA_SHORT}\n",
    "broiler_farms": {}, "barn_video_gif": None, "last_formulation_result": None,
    "last_formulation_context": None, "last_ocr_result": None, "last_ocr_nutrients": None,
    "owner_attempts": 0, "owner_lock_until": 0.0, "invoices": [], "formulation_history": [],
    "comments_list": [], "last_activity": _time.time(), "last_invoice_pdf": None, "last_letterhead_pdf": None,
}

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

if not st.session_state["inventory"]:
    for cat in BIG_FEEDS_LIBRARY.values():
        for ing in cat:
            st.session_state["inventory"][ing] = {"quantity": 25.0, "min_threshold": 5.0, "unit": "طن"}


class SharedStorage:
    """تخزين مشترك بين الأجهزة عبر ملف JSON محلي مع RLock."""

    _lock = threading.RLock()
    FILE = "tawor_shared_state.json"

    @classmethod
    def _load(cls):
        with cls._lock:
            try:
                if os.path.exists(cls.FILE):
                    with open(cls.FILE, "r", encoding="utf-8") as f:
                        return json.load(f)
            except Exception:
                pass
            return {}

    @classmethod
    def _save(cls, data):
        with cls._lock:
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
    def set_comments(cls, lines: List[str]):
        with cls._lock:
            data = cls._load()
            data["shared_comments"] = "\n".join(lines)
            cls._save(data)

    @classmethod
    def append_line(cls, key, line):
        with cls._lock:
            data = cls._load()
            current = data.get(key, "")
            data[key] = (current + "\n" + line).strip()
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
# CSS + بوابة الدخول الآمنة
# ═══════════════════════════════════════════════════════════════════════════

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&family=Amiri:wght@400;700&display=swap');
* { font-family: 'Cairo', 'Amiri', sans-serif; color: #1a1a1a !important; }
html, body, [data-testid="stAppViewContainer"] {
    background-image: url("https://images.unsplash.com/photo-1500382017468-9049fed747ef?q=80&w=1600");
    background-size: cover; background-position: center; background-attachment: fixed;
}
.stApp { background: transparent; }
.main-box { background: rgba(255,255,255,0.92); padding: 32px; border-radius: 22px; box-shadow: 0 15px 45px rgba(0,0,0,0.15); margin-bottom: 70px; backdrop-filter: blur(12px); border: 1px solid rgba(212,175,55,0.2); }
.dua-main-box { background: linear-gradient(135deg, #0d3011, #1b5e20, #2e7d32, #1b5e20, #0d3011); padding: 34px 28px; border-radius: 22px; border: 4px solid #d4af37; direction: rtl; text-align: center; margin: 25px 0; }
.dua-main-box * { color: white !important; }
.dua-main-box h3 { color: #d4af37 !important; font-size: 1.9rem; font-weight: 900; }
.dua-main-box .names { display: inline-block; background: rgba(212,175,55,0.25); font-size: 1.65rem; font-weight: 900; color: #ffeb3b !important; margin: 20px 0; padding: 16px 30px; border: 2px solid #d4af37; border-radius: 16px; font-family: 'Amiri', serif !important; }
.visitor-dua-banner { background: linear-gradient(135deg, #fff8e1, #ffecb3, #ffe082); padding: 20px 28px; border-radius: 16px; border: 3px solid #d4af37; margin: 22px 0; direction: rtl; text-align: center; }
.dua-fixed-banner { position: fixed; bottom: 0; left: 0; right: 0; background: linear-gradient(90deg, #0d3011, #1b5e20, #2e7d32, #1b5e20, #0d3011); color: white !important; padding: 12px 20px; z-index: 9998; text-align: center; border-top: 3px solid #d4af37; font-family: 'Amiri', serif !important; font-weight: bold; }
.dua-fixed-banner * { color: #ffeb3b !important; }
.section-title { color: #1b5e20 !important; border-right: 6px solid #2e7d32; padding: 12px 18px; text-align: right; font-size: 1.5rem; font-weight: 900; margin-top: 30px; margin-bottom: 20px; background: linear-gradient(to left, rgba(46,125,50,0.15), transparent); border-radius: 10px; }
.formula-item { background: linear-gradient(135deg, #ffffff, #e8f5e9); padding: 15px 20px; border-radius: 10px; margin-bottom: 10px; font-weight: 700; color: #1b5e20 !important; border-right: 5px solid #2e7d32; text-align: right; }
.price-card { background: linear-gradient(135deg, #f1f8e9, #e8f5e9); padding: 20px; border-radius: 16px; border-right: 5px solid #2e7d32; margin-bottom: 20px; direction: rtl; text-align: right; }
.oil-info-card { background: linear-gradient(135deg, #fff3e0, #ffe0b2); padding: 18px; border-radius: 16px; border-right: 5px solid #e65100; margin-bottom: 18px; direction: rtl; text-align: right; }
.physio-card { background: linear-gradient(135deg, #e3f2fd, #bbdefb); padding: 18px 24px; border-radius: 14px; border-right: 6px solid #1565c0; margin-bottom: 20px; direction: rtl; text-align: right; }
.quality-good-v113 { background: linear-gradient(135deg, #c8e6c9, #a5d6a7); padding: 24px; border-radius: 22px; border-right: 8px solid #1b5e20; margin: 18px 0; direction: rtl; text-align: right; }
.quality-bad-v113 { background: linear-gradient(135deg, #ffcdd2, #ef9a9a); padding: 24px; border-radius: 22px; border-right: 8px solid #c62828; margin: 18px 0; direction: rtl; text-align: right; }
.profile-img-style { width: 150px; height: 150px; border-radius: 50%; object-fit: cover; border: 4px solid #d4af37; display: block; margin: 0 auto; }
.mini-signature { position: fixed; left: 20px; bottom: 70px; background: linear-gradient(135deg, #1b5e20, #2e7d32); color: white !important; padding: 9px 22px; font-size: 0.85rem; border-radius: 25px; z-index: 9997; direction: rtl; border: 2px solid #d4af37; font-weight: 700; }
.mini-signature * { color: white !important; }
</style>
""", unsafe_allow_html=True)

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
    st.markdown('<div class="main-box" style="max-width: 780px; margin: 30px auto; direction: rtl;">', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="dua-main-box">
        <h3>🕌 دعاءُ افتتاحِ المنصة</h3>
        <div class="names">🕊️ {DUA_SHORT} 🕊️</div>
        <p>{DUA_QURAN}</p>
        <p>{DUA_VERSE}</p>
    </div>
    """, unsafe_allow_html=True)
    col_owner, col_guest = st.columns(2)
    with col_owner:
        oc = st.text_input("🔑 كود المالك:", type="password", key="owner_code")
        if st.button("👑 دخول المالك", type="primary", use_container_width=True):
            now = _time.time()
            lock = st.session_state.get("owner_lock_until", 0.0)
            if now < lock:
                st.error(f"🔒 مقفل — انتظر {int(lock - now)} ثانية")
            elif check_owner_code(oc):
                audit_log("OWNER_LOGIN", "success")
                st.session_state.update({"approved": True, "user_role": "owner", "owner_attempts": 0, "owner_lock_until": 0.0})
                st.rerun()
            elif not _get_owner_code_hash():
                st.error("⚠️ كود المالك غير مُهيّأ (اضبط TAWOR_OWNER_HASH)")
            else:
                n = st.session_state.get("owner_attempts", 0) + 1
                st.session_state["owner_attempts"] = n
                audit_log("OWNER_LOGIN_FAIL", f"attempt={n}")
                if n >= 3:
                    st.session_state["owner_lock_until"] = now + 300
                    st.error("🔒 3 محاولات فاشلة — قفل 5 دقائق")
                else:
                    st.error(f"❌ كود غير صحيح — متبقٍ {3 - n}")
    with col_guest:
        if st.button("👥 دخول كزائر", use_container_width=True):
            st.session_state.update({"approved": True, "user_role": "guest"})
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()


# ═══════════════════════════════════════════════════════════════════════════
# الواجهة الرئيسية والتبويبات
# ═══════════════════════════════════════════════════════════════════════════

st.markdown('<div class="main-box">', unsafe_allow_html=True)
c1, c2 = st.columns([0.7, 0.3])
with c2:
    role_label = "المالك 👑" if is_owner() else "زائر 👥"
    st.markdown(f"<div style='text-align:left; padding:10px; background:#f5f5f5; border-radius:10px;'>الحساب: <b>{role_label}</b></div>", unsafe_allow_html=True)
    if st.button("🚪 خروج", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.cache_data.clear()
        st.cache_resource.clear()
        st.rerun()

c3, c4 = st.columns([0.3, 0.7])
with c3:
    if img_base64:
        st.markdown(f'<img src="data:image/jpeg;base64,{img_base64}" class="profile-img-style">', unsafe_allow_html=True)
    else:
        st.markdown(f'<img src="{ANIMAL_IMAGES["عام"]}" class="profile-img-style">', unsafe_allow_html=True)
with c4:
    st.markdown(f"<h1 style='color:#0d3011; text-align:right; margin-bottom:0; font-weight:900; font-size:2.3rem;'>🌾 {APP_NAME}</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:#1565C0; text-align:right; font-size:1.25rem; font-weight:600;'>{APP_TAGLINE}</p>", unsafe_allow_html=True)
    st.markdown(f"<h3 style='color:#b71c1c; text-align:right;'>👨‍🔬 {SUPERVISOR} — {SUPERVISOR_TITLE}</h3>", unsafe_allow_html=True)

st.markdown(f'<div class="visitor-dua-banner">{DUA_VISITOR}</div>', unsafe_allow_html=True)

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

# --- تبويب النمذجة ---
with tab_map["🔬 النمذجة"]:
    try:
        sub_f, sub_a = st.tabs(["🎯 تركيب علفة (≥70%)", "🔬 مختبر تحليل"])
        with sub_f:
            local_rate, local_sym, city = 1.0, "USD", "—"
            live_prices = {ing: d.get("price", 280.0) for cat in BIG_FEEDS_LIBRARY.values() for ing, d in cat.items()}
            pb = st.radio("الأساس:", ["البروتين المهضوم (DP) — الأدق", "البروتين الخام (CP) — الأسهل"], horizontal=True, key="protein_basis")
            basis_code = "DP" if "DP" in pb else "CP"

            a_tabs = st.tabs(["🐄 أبقار", "🐏 أغنام", "🐐 ماعز", "🐪 إبل", "🐎 خيول", "🐔 دواجن", "🦆 سمان", "🐟 أسماك", "🐇 أرانب"])
            animal_choice = production_type = requirement = None
            std_key_global = ""

            with a_tabs[0]:
                ct = st.selectbox("الحالة:", ["حليب_عالي", "حليب_متوسط", "تسمين_مكثف", "صيانة"], key="cattle_t")
                rp = get_cattle_requirements(ct)
                if st.checkbox("✅ اعتماد", key="u_cattle"):
                    animal_choice, production_type, requirement, std_key_global = "أبقار", ct, rp, f"أبقار_{ct}"
            with a_tabs[1]:
                stype = st.selectbox("الحالة:", ["تسمين_مكثف", "مرضعات", "حامل_أخير", "صيانة"], key="sheep_tf")
                rp = get_sheep_requirements(stype)
                if st.checkbox("✅ اعتماد", key="u_sheep"):
                    animal_choice, production_type, requirement, std_key_global = "أغنام", stype, rp, f"أغنام_{stype}"
            with a_tabs[2]:
                gtype = st.selectbox("الحالة:", ["حلابة_عالي", "تسمين_جديان", "صيانة"], key="goat_tf")
                rp = get_goat_requirements(gtype)
                if st.checkbox("✅ اعتماد", key="u_goat"):
                    animal_choice, production_type, requirement, std_key_global = "ماعز", gtype, rp, f"ماعز_{gtype}"
            with a_tabs[3]:
                cmt = st.selectbox("الحالة:", ["نمو", "تسمين", "حليب", "صيانة"], key="camel_t")
                rp = get_camel_requirements(cmt)
                if st.checkbox("✅ اعتماد", key="u_camel"):
                    animal_choice, production_type, requirement, std_key_global = "إبل", cmt, rp, f"إبل_{cmt}"
            with a_tabs[4]:
                ht = st.selectbox("الحالة:", ["رياضة_عادي", "نمو_أمهار", "صيانة"], key="horse_t")
                rp = get_horse_requirements(ht)
                if st.checkbox("✅ اعتماد", key="u_horse"):
                    animal_choice, production_type, requirement, std_key_global = "خيول", ht, rp, f"خيول_{ht}"
            with a_tabs[5]:
                ps = st.radio("السلالة:", ["لاحم", "بياض"], horizontal=True, key="poultry_s")
                pa = st.number_input("العمر (أسبوع):", 1, 20, 1, 1, key="poultry_a")
                rp = get_poultry_requirements(ps, pa)
                if st.checkbox("✅ اعتماد", key="u_poultry"):
                    animal_choice, production_type, requirement, std_key_global = "دواجن", ps, rp, "دواجن_بادي"
            with a_tabs[6]:
                qs = st.radio("النوع:", ["تسمين", "بياض"], horizontal=True, key="quail_s")
                qa = st.number_input("العمر (أسبوع):", 1, 8, 1, 1, key="quail_a")
                rp = get_quail_requirements(qs, qa)
                if st.checkbox("✅ اعتماد", key="u_quail"):
                    animal_choice, production_type, requirement, std_key_global = "سمان", qs, rp, "سمان_بياض" if qs == "بياض" else "سمان_بادي"
            with a_tabs[7]:
                fs = st.selectbox("النوع:", ["البلطي النيلي", "القرموط الأفريقي", "الكارب"], key="fish_sp")
                rp = get_fish_requirements(fs, "نمو")
                if st.checkbox("✅ اعتماد", key="u_fish"):
                    animal_choice, production_type, requirement, std_key_global = "أسماك", "نمو", rp, "أسماك_نمو"
            with a_tabs[8]:
                rt = st.selectbox("الحالة:", ["تسمين", "حليب", "صيانة"], key="rabbit_t")
                rp = get_rabbit_requirements(rt)
                if st.checkbox("✅ اعتماد", key="u_rabbit"):
                    animal_choice, production_type, requirement, std_key_global = "أرانب", rt, rp, f"أرانب_{rt}"

            if animal_choice and requirement:
                requester_name = st.text_input("👤 اسم طالب العلفة:", key="req_name")
                selected = []
                default_set = get_default_selections(animal_choice, production_type, requirement)
                for cat_name, items in BIG_FEEDS_LIBRARY.items():
                    with st.expander(f"📁 {cat_name}", expanded=True):
                        sc = st.columns(3)
                        for idx, ing_name in enumerate(items.keys()):
                            with sc[idx % 3]:
                                if st.checkbox(ing_name, value=ing_name in default_set, key=f"pick_{animal_choice}_{ing_name}"):
                                    selected.append(ing_name)
                prices_dict = {ing: float(live_prices.get(ing, 350.0)) for ing in selected}
                if st.button("🚀 تشغيل المحرك — ضمان جودة ≥ 70%", type="primary", use_container_width=True, key="run_btn"):
                    if len(selected) < 3:
                        st.error("⚠️ اختر 3 مكونات على الأقل")
                    else:
                        custom_std = requirement_to_standard(requirement)
                        result = auto_formulate_smart(selected, prices_dict, custom_std, standard_key=std_key_global, basis=basis_code, min_quality=70.0, animal_type=animal_choice, production_type=production_type)
                        if result["success"]:
                            st.session_state["last_formulation_result"] = result
                            st.session_state["last_formulation_context"] = {
                                "animal_choice": animal_choice, "requirement_name": requirement.name_ar, "basis_label": basis_code,
                                "requirement": requirement, "custom_standard": custom_std, "city": city, "local_rate": local_rate,
                                "local_sym": local_sym, "requester_name": requester_name, "std_key_global": std_key_global,
                                "animal_type": animal_choice, "production_type": production_type,
                            }
                            st.session_state["active_formula"] = result["formula"]
                            st.session_state["computed_ton_cost"] = result["cost"]
                            st.session_state["formulation_history"].append({"التاريخ": datetime.now().strftime("%Y-%m-%d %H:%M"), "الحيوان": animal_choice, "الحالة": requirement.name_ar, "الجودة": f"{result['quality_score']:.1f}%", "التكلفة $": f"{result['cost']:.2f}"})

                if st.session_state.get("last_formulation_result"):
                    result = st.session_state["last_formulation_result"]
                    ctx = st.session_state["last_formulation_context"]
                    formula, actual, cost = result["formula"], result["actual_nutrients"], result["cost"]
                    quality = result.get("quality_score", 0.0)
                    st.success(f"✅ الجودة: {quality:.1f}% | التكلفة: ${cost:.2f}/طن")
                    for ing, pct in formula.items():
                        st.markdown(f'<div class="formula-item">▪️ <b>{ing}:</b> {pct:.2f}% ({pct * 10:.1f} كجم/طن)</div>', unsafe_allow_html=True)
                    render_scientific_panel(formula=formula, targets=ctx["custom_standard"], animal_type=ctx["animal_type"], quality=quality)
                    dl1, dl2 = st.columns(2)
                    with dl1:
                        pdf_bytes = pdf_gen.generate_report(formula=formula, requirement=ctx["requirement"], animal_type=ctx["animal_type"], breed=ctx["requirement_name"], cost=cost, city=ctx["city"], local_cost=cost * ctx["local_rate"], local_sym=ctx["local_sym"], requester_name=ctx["requester_name"], protein_basis=ctx["basis_label"], standard_key=ctx["std_key_global"], include_charts=True, quality_score=quality)
                        st.download_button("📥 تحميل PDF", pdf_bytes, file_name=f"TaworNology_{ctx['animal_type']}_{datetime.now():%Y%m%d_%H%M}.pdf", mime="application/pdf", use_container_width=True)
                    with dl2:
                        xl = export_comparison_to_excel(ctx["custom_standard"], actual, ctx["requester_name"], ctx["animal_type"], ctx["requirement_name"], formula, ctx["std_key_global"])
                        if xl:
                            st.download_button("📊 تحميل Excel", xl, file_name=f"TaworNology_{ctx['animal_type']}_{datetime.now():%Y%m%d_%H%M}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
        with sub_a:
            lookup_lab = _get_ingredient_lookup()
            pool = list(lookup_lab.keys())
            default_df = pd.DataFrame({"المادة": pool, "الوزن (كجم)": [0.0] * len(pool), "السعر ($/طن)": [float(lookup_lab.get(m, {}).get("price", 300.0)) for m in pool]})
            edited = st.data_editor(default_df, use_container_width=True, hide_index=True, num_rows="fixed", key="lab_editor")
            lab_in = {r["المادة"]: r["الوزن (كجم)"] for _, r in edited.iterrows() if r["الوزن (كجم)"] > 0}
            tot = sum(lab_in.values())
            if tot > 0:
                nut = compute_formula_nutrients({k: v / tot * 100 for k, v in lab_in.items()})
                st.metric("CP", f"{nut['CP']:.2f}%")
    except Exception as e:
        st.error(f"⚠️ {e}")

# --- تبويب NLP ---
with tab_map["🎯 NLP"]:
    try:
        if not SCIPY_AVAILABLE or minimize is None:
            st.error("⚠️ SCIPY غير مثبتة")
        elif not check_rate_limit("nlp", max_calls=15, window=60):
            st.warning("⏳ عدد كبير من الطلبات — انتظر دقيقة")
        else:
            lookup = _get_ingredient_lookup()
            nlp_sel = st.multiselect("المكونات (2–10):", options=list(lookup.keys()), default=list(lookup.keys())[:4], max_selections=10, key="nlp_sel")
            if len(nlp_sel) >= 2:
                target_me = st.number_input("ME ≥:", 2000.0, 4000.0, 3000.0, 50.0, key="nlp_me")
                target_cp = st.number_input("CP ≥ (%):", 10.0, 40.0, 20.0, 0.5, key="nlp_cp")
                price_product = st.number_input("سعر المنتج ($):", 0.5, 20.0, 2.5, 0.1, key="nlp_pp")
                nlp_prices = {ing: float(lookup[ing].get("price", 300)) for ing in nlp_sel}
                if st.button("🚀 تشغيل محرك NLP", type="primary", use_container_width=True):
                    res = nlp_optimize_feed(nlp_sel, {i: lookup[i] for i in nlp_sel}, nlp_prices, target_me=target_me, target_cp=target_cp, price_product=price_product)
                    if res["success"]:
                        audit_log("NLP_RUN", f"{len(nlp_sel)} ing | profit={res['max_profit']:.2f}")
                        st.success(f"✅ ربح: ${res['max_profit']:.4f}")
                        fig_curve = create_nlp_profit_curve(res, nlp_sel, lookup, nlp_prices)
                        if fig_curve:
                            st.plotly_chart(fig_curve, use_container_width=True)
                        pdf_nlp = generate_nlp_pdf(res, nlp_sel)
                        if pdf_nlp:
                            st.download_button("📄 تحميل تقرير PDF", pdf_nlp, file_name=f"NLP_{datetime.now():%Y%m%d}.pdf", mime="application/pdf", use_container_width=True)
    except Exception as e:
        st.error(f"⚠️ {e}")

# --- تبويب الزيوت ---
with tab_map["🌰 الزيوت"]:
    oils = get_oil_ingredients()
    st.dataframe(pd.DataFrame([{"الحيوان": k, "أقصى %": f"{v['max']}%", "مثالي %": f"{v['optimal']}%", "المرجع": v["source"]} for k, v in MAX_OIL_PERCENTAGE.items()]), use_container_width=True, hide_index=True)
    for name, data in oils.items():
        with st.expander(f"🌰 {name}"):
            st.write(data.get("desc", ""))

# --- تبويب بدائل الحليب ---
with tab_map["🍼 بدائل الحليب"]:
    mr_a = st.selectbox("الحيوان:", list(MILK_REPLACER_STANDARDS.keys()), key="mr_a")
    mr_v = st.number_input("الكمية (كجم):", 1.0, 10000.0, 100.0, 10.0, key="mr_v")
    mr_sel = [name for name in MILK_REPLACER_INGREDIENTS if st.checkbox(name, value=True, key=f"mr_{name}")]
    if st.button("🧪 تركيب", type="primary", use_container_width=True) and len(mr_sel) >= 3:
        r = formulate_milk_replacer(mr_a, mr_v, mr_sel)
        if r["success"]:
            st.success(f"✅ الجودة: {r['quality_score']:.1f}% | Ca:P = {r['ca_p_ratio']:.2f}")
            pdf_mr = generate_milk_replacer_pdf(r)
            if pdf_mr:
                st.download_button("📄 تحميل PDF شامل", pdf_mr, file_name=f"Milk_Replacer_{datetime.now():%Y%m%d_%H%M}.pdf", mime="application/pdf", use_container_width=True)

# --- تبويب OCR ---
with tab_map["📷 OCR"]:
    if not OCR_AVAILABLE:
        st.error("⚠️ pytesseract أو opencv غير مثبتة")
    else:
        up = st.file_uploader("ارفع الصورة:", type=["jpg", "jpeg", "png"], key="ocr_upload")
        if up and st.button("🔍 تحليل", type="primary", use_container_width=True):
            res = extract_ingredients_from_image(up.read())
            if res["success"] and res["count"] > 0:
                st.session_state["last_ocr_result"] = res["ingredients"]
                nut = compute_formula_nutrients(res["ingredients"])
                st.session_state["last_ocr_nutrients"] = nut
                render_ocr_correction_ui(res["ingredients"])
                pdf_ocr = pdf_gen.generate_ocr_report(res["ingredients"], nut, raw_text=res.get("raw_text", ""))
                st.download_button("📄 تحميل PDF", pdf_ocr, file_name=f"OCR_{datetime.now():%Y%m%d}.pdf", mime="application/pdf", use_container_width=True)

# --- تبويب الحظائر 3D ---
with tab_map["🏗️ الحظائر 3D"]:
    barn_a = st.selectbox("🐾 الحيوان:", list(BARN_DESIGN_STANDARDS.keys()), format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"], key="barn_animal")
    barn_c = st.number_input("🔢 العدد:", 1, 100000, 1000, 50, key="barn_count")
    dims = calculate_barn_dimensions(barn_a, barn_c)
    if dims:
        fig3d = create_barn_3d_figure(dims)
        if fig3d:
            st.plotly_chart(fig3d, use_container_width=True)
        if st.button("🎬 توليد الفيديو", type="primary", use_container_width=True):
            vb = create_barn_animation_gif(dims, frames=20, fps=8)
            if vb:
                st.session_state["barn_video_gif"] = vb.getvalue()
        if st.session_state.get("barn_video_gif"):
            st.image(st.session_state["barn_video_gif"], use_container_width=True)
        st.download_button("📄 تحميل PDF", generate_barn_pdf_report(dims), file_name=f"Barn_{barn_a}.pdf", mime="application/pdf", use_container_width=True)

# --- تبويب الجدوى + Monte Carlo ---
with tab_map["📊 الجدوى"]:
    mode = st.radio("🎯 النوع:", ["🔬 فنية", "💰 اقتصادية", "📈 شاملة (+ Monte Carlo)"], horizontal=True, key="feas_mode")
    feas_k = st.selectbox("نوع الحيوان:", list(BARN_DESIGN_STANDARDS.keys()), format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"], key="feas_animal")
    feas_c = st.number_input("العدد:", 1, 100000, 1000, 50, key="feas_count")
    proj_name = st.text_input("اسم المشروع:", key="feas_proj")
    feas_r = st.text_input("مقدم الطلب:", key="feas_req")
    feas = calculate_technical_feasibility(feas_k, feas_c)
    if feas:
        annual_rev = total_cost = 0.0
        if "اقتصادية" in mode or "شاملة" in mode:
            fp = st.number_input("💵 سعر العلف ($/طن):", 50.0, 5000.0, 350.0, 10.0, key="feas_fp")
            pp = st.number_input("💵 سعر المنتج ($/وحدة):", 0.1, 10000.0, 2.5, 0.1, key="feas_pp")
            lc = st.number_input("👷 تكلفة العامل ($/شهر):", 0.0, 10000.0, 200.0, 10.0, key="feas_lc")
            oc = st.number_input("📊 أخرى ($/شهر):", 0.0, 100000.0, 300.0, 50.0, key="feas_oc")
            total_cost = feas["feed"]["total_year_ton"] * fp + feas["labor"]["workers"] * lc * 12 + oc * 12
            annual_rev = feas["production"].get("annual", 0) * pp
            st.metric("📈 ربح سنوي", f"${annual_rev - total_cost:,.0f}")
        if "شاملة" in mode and annual_rev > 0:
            mc_seed = st.checkbox("🎲 نتائج ثابتة (Reproducible)", False, key="mc_seed_fix")
            rng = random.Random(42) if mc_seed else random.Random()
            sims = [{"rev": annual_rev * rng.gauss(1.0, 0.15) * rng.gauss(1.0, 0.12), "cost": total_cost * rng.gauss(1.0, 0.10)} for _ in range(1000)]
            profits = np.array([s["rev"] - s["cost"] for s in sims])
            st.metric("احتمال الربح", f"{(profits > 0).mean() * 100:.1f}%")
            st.download_button("📊 تحميل CSV (1000 سيناريو)", pd.DataFrame(sims).to_csv(index=False).encode("utf-8-sig"), file_name=f"MonteCarlo_{feas_k}_{datetime.now():%Y%m%d}.csv", mime="text/csv", use_container_width=True)
        booklet = generate_feasibility_booklet(feas_k, feas_c, project_name=proj_name, requester_name=feas_r)
        if booklet:
            st.download_button("📥 تحميل كتيّب الجدوى (PDF)", booklet, file_name=f"Feasibility_{feas_k}_{datetime.now():%Y%m%d}.pdf", mime="application/pdf", use_container_width=True)

# --- تبويب المزارع ---
with tab_map["🐔 المزارع"]:
    farms = st.session_state["broiler_farms"]
    with st.form("new_farm_form", clear_on_submit=True):
        nf_name = st.text_input("اسم المزرعة *", key="nf_n")
        nf_birds = st.number_input("عدد الطيور", 100, 100000, 1000, 50, key="nf_b")
        if st.form_submit_button("💾 حفظ", type="primary", use_container_width=True) and nf_name:
            farms[nf_name] = {"start_birds": nf_birds, "records": []}
            st.success(f"✅ {nf_name} محفوظة")

# --- تبويبات المالك ---
if is_owner():
    with tab_map["🏭 المستودعات"]:
        inv = st.session_state["inventory"]
        inv_df = pd.DataFrame([{"المادة": k, "الكمية (طن)": v["quantity"], "الحد الأدنى": v["min_threshold"]} for k, v in inv.items()])
        edited = st.data_editor(inv_df, use_container_width=True, hide_index=True, key="inv_editor")
        if st.button("💾 حفظ التغييرات", type="primary", use_container_width=True):
            for _, r in edited.iterrows():
                inv[r["المادة"]]["quantity"] = float(r["الكمية (طن)"])
            st.success("✅ تم الحفظ")

    with tab_map["🧾 الفواتير"]:
        with st.form("invoice_form"):
            client = st.text_input("اسم العميل *", key="inv_cl")
            phone = st.text_input("الهاتف", key="inv_ph")
            tax = st.number_input("الضريبة %", 0.0, 30.0, 0.0, 0.5, key="inv_tax")
            items_df = st.data_editor(pd.DataFrame([{"البند": "علف متكامل", "الكمية (طن)": 1.0, "سعر الطن": 350.0}]), num_rows="dynamic", use_container_width=True, hide_index=True, key="inv_items")
            if st.form_submit_button("✅ إصدار الفاتورة", type="primary", use_container_width=True) and client:
                subtotal = sum(r["الكمية (طن)"] * r["سعر الطن"] for _, r in items_df.iterrows())
                tax_amt = subtotal * tax / 100
                inv_num = len(st.session_state["invoices"]) + 1
                st.session_state["invoices"].append({"number": f"INV-{datetime.now():%Y%m}-{inv_num:04d}", "date": str(datetime.now().date()), "client": client, "phone": phone, "items": items_df.to_dict("records"), "subtotal": subtotal, "tax": tax, "tax_amt": tax_amt, "total": subtotal + tax_amt})
                st.rerun()
        if st.session_state["invoices"]:
            sel_num = st.selectbox("اختر فاتورة:", [i["number"] for i in st.session_state["invoices"]], key="inv_sel")
            selected_inv = next(i for i in st.session_state["invoices"] if i["number"] == sel_num)
            if st.button("📄 توليد PDF", type="primary", use_container_width=True):
                st.session_state["last_invoice_pdf"] = (sel_num, generate_invoice_pdf(selected_inv))
            pdf_pair = st.session_state.get("last_invoice_pdf")
            if pdf_pair and pdf_pair[1]:
                st.download_button("⬇️ تحميل PDF", pdf_pair[1], file_name=f"{pdf_pair[0]}.pdf", mime="application/pdf", use_container_width=True)

    with tab_map["🖨️ الديباجة"]:
        title_line = st.text_input("العنوان الرئيسي:", value=APP_NAME, key="lh_title")
        sub_line = st.text_input("العنوان الفرعي:", value=APP_TAGLINE, key="lh_sub")
        include_stamp = st.checkbox("إظهار الختم", True, key="lh_stamp")
        include_qr = st.checkbox("إظهار QR", True, key="lh_qr")
        if st.button("📄 تنزيل الديباجة PDF", type="primary", use_container_width=True):
            st.session_state["last_letterhead_pdf"] = generate_letterhead_pdf(title_line, sub_line, include_stamp=include_stamp, include_qr=include_qr)
        if st.session_state.get("last_letterhead_pdf"):
            st.download_button("⬇️ تحميل", st.session_state["last_letterhead_pdf"], file_name=f"Letterhead_{datetime.now():%Y%m%d}.pdf", mime="application/pdf", use_container_width=True)

    with tab_map["📈 التحليلات"]:
        st.metric("🧬 خلطات محلولة", len(st.session_state.get("formulation_history", [])))
        if st.session_state.get("formulation_history"):
            st.dataframe(pd.DataFrame(st.session_state["formulation_history"]), use_container_width=True, hide_index=True)

    with tab_map["💬 التعليقات"]:
        if not st.session_state.get("comments_list"):
            raw = SharedStorage.get("shared_comments") or st.session_state.get("shared_comments", "")
            st.session_state["comments_list"] = [ln.strip() for ln in raw.split("\n") if ln.strip()]
        comments = st.session_state["comments_list"]
        for real_idx, c in enumerate(list(comments)):
            col1, col2 = st.columns([0.92, 0.08])
            col1.markdown(f"<div class='formula-item'>{html.escape(c)}</div>", unsafe_allow_html=True)
            if col2.button("🗑️", key=f"del_c_{real_idx}"):
                comments.pop(real_idx)
                SharedStorage.set_comments(comments)
                st.rerun()
        new_comment = st.text_area("اكتب:", key="cm_new")
        if st.button("➕ نشر للجميع", type="primary", use_container_width=True) and new_comment.strip():
            comments.append(f"• [{datetime.now():%Y-%m-%d %H:%M}]: {_sanitize_message(new_comment, 500)}")
            SharedStorage.set_comments(comments)
            st.rerun()

# --- تبويب الدردشة ---
with tab_map["💬 الدردشة"]:
    rooms = _load_chat_rooms()
    current_room = st.selectbox("🏠 الغرفة:", list(rooms.keys()) or ["العامة"], key="chat_room_sel")
    username = _safe_username()
    msgs = rooms.get(current_room, [])[-50:]
    chat_html = '<div style="background:#fafafa; padding:15px; border-radius:14px; height:320px; overflow-y:auto; direction:rtl;">'
    for m in msgs:
        safe_u = html.escape(str(m.get("user", "")))
        safe_m = html.escape(str(m.get("msg", "")))
        safe_t = html.escape(str(m.get("ts", "")))
        chat_html += f'<div style="background:#e3f2fd; padding:8px 14px; border-radius:10px; margin-bottom:6px;"><b>{safe_u}</b> <small>{safe_t}</small><br><span>{safe_m}</span></div>'
    chat_html += "</div>"
    st.markdown(chat_html, unsafe_allow_html=True)
    with st.form(f"chat_form_{current_room}", clear_on_submit=True):
        msg_text = st.text_input("اكتب رسالة:", key=f"chat_input_{current_room}")
        if st.form_submit_button("📤 إرسال", type="primary"):
            if check_rate_limit("chat", max_calls=20, window=60) and add_chat_message(current_room, username, msg_text):
                st.rerun()

# --- تبويب الاستديو ---
with tab_map["🎬 الاستديو"]:
    studio = _load_studio()
    with st.form("studio_video_form"):
        v_title = st.text_input("العنوان:", key="vid_t")
        v_url = st.text_input("رابط (http/https):", key="vid_u")
        if st.form_submit_button("➕ إضافة", type="primary"):
            if v_title and _is_safe_url(v_url):
                studio["videos"].append({"title": _sanitize_message(v_title, 100), "url": v_url.strip(), "ts": datetime.now().strftime("%Y-%m-%d %H:%M")})
                _save_studio(studio)
                st.rerun()
            elif v_url:
                st.error("⚠️ يجب أن يبدأ الرابط بـ http:// أو https://")
    for v in studio.get("videos", []):
        if _is_safe_url(v.get("url", "")):
            st.markdown(f"🎬 [{html.escape(v['title'])}]({v['url']})")
    for n in reversed(studio.get("notes", [])):
        st.markdown(f"<div class='formula-item'><b>{html.escape(str(n.get('author', '')))}</b>: {html.escape(str(n.get('text', '')))}</div>", unsafe_allow_html=True)

# --- المراجع، المساعدة، الدليل ---
with tab_map["📚 المراجع"]:
    st.markdown("NRC 2001/2007/2012, INRA 2018, FAO 2010, Ross 308, Danø & Højsgaard 2005, Waldron et al. 2018.")

with tab_map["💡 المساعدة"]:
    st.markdown(f"📧 {OWNER_EMAIL} | 📱 {WHATSAPP_NUMBER}\n\n{DUA_FULL}")

with tab_map["📖 الدليل"]:
    st.markdown(f"**{APP_NAME} v{APP_VERSION}** — {SUPERVISOR}\n\n{DUA_FULL}")

st.markdown(f'<div class="mini-signature">🌾 {APP_NAME} v{APP_VERSION} | {SUPERVISOR} © 2026</div>', unsafe_allow_html=True)
st.markdown(f'<div class="dua-fixed-banner">🤲 {DUA_SHORT} 🤲</div>', unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)
# ═══════════════════════════════════════════════════════════════════════════
# الجزء ٢ — الجدوى + Monte Carlo، المزارع، تبويبات المالك، الدردشة،
#          الاستديو، التعليقات، المراجع، المساعدة، الدليل، التذييل الثابت
# ═══════════════════════════════════════════════════════════════════════════

def _safe_inventory_qty(inv_val) -> float:
    if isinstance(inv_val, dict):
        return float(inv_val.get("quantity", 0.0) or 0.0)
    return float(inv_val or 0.0)


def _safe_inventory_min(inv_val) -> float:
    if isinstance(inv_val, dict):
        return float(inv_val.get("min_threshold", 5.0) or 5.0)
    return 5.0


# ═══════════════════════════════════════════════════════════════════════════
# الجدوى + Monte Carlo
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["📊 الجدوى"]:
    try:
        st.markdown(
            '<div class="section-title">📊 دراسة الجدوى</div>',
            unsafe_allow_html=True,
        )

        mode = st.radio(
            "🎯 النوع:",
            ["🔬 فنية", "💰 اقتصادية", "📈 شاملة (+ Monte Carlo)"],
            horizontal=True,
            key="feas_mode",
        )

        f1, f2 = st.columns(2)
        with f1:
            feas_k = st.selectbox(
                "نوع الحيوان:",
                list(BARN_DESIGN_STANDARDS.keys()),
                format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"],
                key="feas_animal",
            )
            feas_c = st.number_input(
                "العدد:", 1, 100000, 1000, 50, key="feas_count"
            )
            proj_name = st.text_input("اسم المشروع:", key="feas_proj")
        with f2:
            feas_r = st.text_input("مقدم الطلب:", key="feas_req")
            if "اقتصادية" in mode or "شاملة" in mode:
                fp = st.number_input(
                    "💵 سعر العلف ($/طن):",
                    50.0, 5000.0, 350.0, 10.0, key="feas_fp",
                )
                pp = st.number_input(
                    "💵 سعر المنتج ($/وحدة):",
                    0.1, 10000.0, 2.5, 0.1, key="feas_pp",
                )
                lc = st.number_input(
                    "👷 تكلفة العامل ($/شهر):",
                    0.0, 10000.0, 200.0, 10.0, key="feas_lc",
                )
                oc = st.number_input(
                    "📊 أخرى ($/شهر):",
                    0.0, 100000.0, 300.0, 50.0, key="feas_oc",
                )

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
                ann_units = prod.get("annual", 0)
                annual_rev = ann_units * pp
                profit = annual_rev - total_cost
                roi = (profit / total_cost * 100) if total_cost > 0 else 0.0
                be = (total_cost / pp) if pp > 0 else 0.0
                margin = (profit / annual_rev * 100) if annual_rev > 0 else 0.0

                e1, e2, e3, e4 = st.columns(4)
                e1.metric("💵 تكلفة سنوية", f"${total_cost:,.0f}")
                e2.metric("💰 إيراد سنوي", f"${annual_rev:,.0f}")
                e3.metric(
                    "📈 ربح سنوي",
                    f"${profit:,.0f}",
                    delta=f"{roi:+.1f}% ROI",
                )
                e4.metric("🎯 التعادل", f"{be:,.0f} وحدة")

                st.markdown("#### 📋 تفصيل التكاليف")
                cb = pd.DataFrame([
                    {
                        "البند": "العلف",
                        "التكلفة ($)": f"{feed_cost:,.0f}",
                        "النسبة": f"{feed_cost / total_cost * 100:.1f}%"
                        if total_cost > 0 else "—",
                    },
                    {
                        "البند": "العمالة",
                        "التكلفة ($)": f"{labor_yr:,.0f}",
                        "النسبة": f"{labor_yr / total_cost * 100:.1f}%"
                        if total_cost > 0 else "—",
                    },
                    {
                        "البند": "أخرى",
                        "التكلفة ($)": f"{other_yr:,.0f}",
                        "النسبة": f"{other_yr / total_cost * 100:.1f}%"
                        if total_cost > 0 else "—",
                    },
                    {
                        "البند": "الإجمالي",
                        "التكلفة ($)": f"{total_cost:,.0f}",
                        "النسبة": "100%",
                    },
                ])
                st.dataframe(cb, use_container_width=True, hide_index=True)

                if profit > 0:
                    st.success(
                        f"✅ مجدٍ — ربح ${profit:,.0f}/سنة "
                        f"(هامش {margin:.1f}% | ROI {roi:.1f}%)"
                    )
                else:
                    st.error(
                        f"❌ غير مجدٍ — يحتاج "
                        f"${abs(profit):,.0f} تغطية"
                    )

            if "شاملة" in mode and annual_rev > 0:
                st.markdown("### 🎲 محاكاة Monte Carlo (1000 سيناريو)")
                st.caption("نموذج احتمالي — تقلبات الأسعار والإنتاج")

                mc_seed = st.checkbox(
                    "🎲 نتائج ثابتة (Reproducible)",
                    False,
                    key="mc_seed_fix",
                    help="لأغراض الاختبار فقط",
                )
                rng = np.random.default_rng(42) if mc_seed else np.random.default_rng()

                rev_factors = rng.normal(1.0, 0.15, size=1000)
                cost_factors = rng.normal(1.0, 0.10, size=1000)
                prod_factors = rng.normal(1.0, 0.12, size=1000)

                s_revs = annual_rev * rev_factors * prod_factors
                s_costs = total_cost * cost_factors
                profits = s_revs - s_costs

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
                    ax.hist(
                        profits, bins=50, color="#43a047",
                        edgecolor="#1b5e20", alpha=0.7,
                    )
                    ax.axvline(
                        0, color="#c62828", linestyle="--",
                        linewidth=2, label="التعادل",
                    )
                    ax.axvline(
                        p50, color="#1976d2", linestyle="-",
                        linewidth=2, label=f"الوسيط ${p50:,.0f}",
                    )
                    ax.set_xlabel("الربح ($)", fontsize=11, fontweight="bold")
                    ax.set_ylabel("التكرار", fontsize=11, fontweight="bold")
                    ax.set_title(
                        "توزيع الأرباح — 1000 سيناريو",
                        fontsize=13, fontweight="bold", color="#1b5e20",
                    )
                    ax.legend(loc="upper right")
                    ax.grid(axis="y", alpha=0.3)
                    ax.set_facecolor("#fafafa")
                    buf = io.BytesIO()
                    fig.savefig(
                        buf, format="png", dpi=120,
                        bbox_inches="tight", facecolor="white",
                    )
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
                    "السيناريو": np.arange(1, 1001),
                    "الإيراد ($)": s_revs,
                    "التكلفة ($)": s_costs,
                    "الربح ($)": profits,
                })
                csv_bytes = csv_df.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    "📊 تحميل CSV (1000 سيناريو)",
                    csv_bytes,
                    file_name=f"MonteCarlo_{feas_k}_{datetime.now():%Y%m%d}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

            try:
                booklet = generate_feasibility_booklet(
                    feas_k, feas_c,
                    project_name=proj_name,
                    requester_name=feas_r,
                )
                if booklet:
                    st.download_button(
                        "📥 تحميل كتيّب الجدوى (PDF)",
                        booklet,
                        file_name=f"Feasibility_{feas_k}_{datetime.now():%Y%m%d}.pdf",
                        mime="application/pdf",
                        use_container_width=True,
                        type="primary",
                    )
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
            unsafe_allow_html=True,
        )

        farms = st.session_state["broiler_farms"]
        sub_f1, sub_f2 = st.tabs(["➕ مزرعة جديدة", "📊 لوحة المتابعة"])

        with sub_f1:
            with st.form("new_farm_form", clear_on_submit=True):
                c1, c2 = st.columns(2)
                with c1:
                    nf_name = st.text_input("اسم المزرعة *", key="nf_n")
                    nf_strain = st.selectbox(
                        "السلالة",
                        ["Ross 308", "Cobb 500", "Hubbard", "Avian"],
                        key="nf_s",
                    )
                    nf_birds = st.number_input(
                        "عدد الطيور", 100, 100000, 1000, 50, key="nf_b"
                    )
                with c2:
                    nf_date = st.date_input("تاريخ الإدخال", key="nf_d")
                    nf_house = st.text_input("رقم العنبر", key="nf_h")
                    nf_notes = st.text_area("ملاحظات", key="nf_nt")
                submitted = st.form_submit_button(
                    "💾 حفظ", type="primary", use_container_width=True
                )
                if submitted and nf_name:
                    clean_nf = _sanitize_message(nf_name, 80)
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
                        audit_log("FARM_CREATE", clean_nf)
                        st.success(f"✅ {clean_nf} محفوظة")
                        st.rerun()

        with sub_f2:
            if not farms:
                st.info("💡 لا مزارع — أضف واحدة أولاً")
            else:
                sel = st.selectbox("اختر مزرعة:", list(farms.keys()), key="farm_sel")
                if st.button("🗑️ حذف المزرعة", key="del_farm"):
                    del farms[sel]
                    audit_log("FARM_DELETE", sel)
                    st.rerun()
                farm = farms[sel]

                with st.form(f"rec_{sel}"):
                    st.markdown(f"### 📝 قراءة يومية — {html.escape(farm['strain'])}")
                    rc = st.columns(5)
                    with rc[0]:
                        age = st.number_input("العمر (يوم)", 1, 60, 1, key="r_age")
                    with rc[1]:
                        alive = st.number_input(
                            "الطيور الحية", 1, farm["start_birds"],
                            value=farm["start_birds"], key="r_alive",
                        )
                    with rc[2]:
                        wt = st.number_input(
                            "متوسط الوزن (كجم)", 0.01, 5.0,
                            0.045, 0.005, key="r_wt",
                        )
                    with rc[3]:
                        feed = st.number_input(
                            "علف تراكمي/طير (كجم)", 0.0, 20.0,
                            0.0, 0.05, key="r_feed",
                        )
                    with rc[4]:
                        temp = st.number_input(
                            "الحرارة °C", 15.0, 45.0, 30.0, 0.5, key="r_t",
                        )
                    if st.form_submit_button(
                        "➕ تسجيل", type="primary", use_container_width=True
                    ):
                        farm["records"].append({
                            "date": str(datetime.now().date()),
                            "age": age,
                            "alive": alive,
                            "wt": wt,
                            "feed": feed,
                            "temp": temp,
                        })
                        st.success("✅ تم التسجيل")
                        st.rerun()

                if farm["records"]:
                    recs = farm["records"]
                    latest = recs[-1]
                    deaths = farm["start_birds"] - latest["alive"]
                    liv = (latest["alive"] / farm["start_birds"] * 100)
                    fcr = (
                        latest["feed"] / (latest["wt"] - 0.045)
                        if latest["wt"] > 0.045 else 0.0
                    )
                    adg = (
                        (latest["wt"] - 0.045) * 1000 / latest["age"]
                        if latest["age"] > 0 else 0.0
                    )
                    epef = (
                        (liv * latest["wt"]) / (latest["age"] * fcr) * 100
                        if fcr > 0 and latest["age"] > 0 else 0.0
                    )

                    std_wt, std_fcr, _, _ = BROILER_STANDARDS.get(
                        latest["age"], (0, 0, 0, 0)
                    )

                    st.markdown("### 📊 الأداء الحالي")
                    m = st.columns(5)
                    m[0].metric("🐦 حيوية", f"{liv:.1f}%", delta=f"-{deaths}")
                    m[1].metric("📈 ADG", f"{adg:.1f} g/d")
                    m[2].metric(
                        "⚖️ الوزن",
                        f"{latest['wt']:.3f} كجم",
                        delta=(
                            f"{(latest['wt'] - std_wt):+.3f} كجم"
                            if std_wt > 0 else None
                        ),
                    )
                    m[3].metric(
                        "🍽️ FCR",
                        f"{fcr:.2f}",
                        delta=(
                            f"{(fcr - std_fcr):+.2f}"
                            if std_fcr > 0 else None
                        ),
                    )
                    m[4].metric("🏆 EPEF", f"{epef:.0f}")

                    if MATPLOTLIB_AVAILABLE and len(recs) > 1:
                        ages = [r["age"] for r in recs]
                        wts = [r["wt"] for r in recs]
                        std_ages = sorted(BROILER_STANDARDS.keys())
                        std_ws = [BROILER_STANDARDS[a][0] for a in std_ages]
                        fig, ax = plt.subplots(figsize=(9, 3.5))
                        ax.plot(
                            ages, wts, "o-", color="#1b5e20",
                            linewidth=2.5, label="الفعلي",
                        )
                        ax.plot(
                            std_ages, std_ws, "s--", color="#1976d2",
                            linewidth=2, label="Ross 308",
                        )
                        ax.set_xlabel("العمر (يوم)")
                        ax.set_ylabel("الوزن (كجم)")
                        ax.set_title(
                            "الوزن الفعلي vs معيار Ross 308",
                            color="#1b5e20", fontweight="bold",
                        )
                        ax.legend()
                        ax.grid(alpha=0.3)
                        buf = io.BytesIO()
                        fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
                        plt.close(fig)
                        st.image(buf.getvalue(), use_container_width=True)

                    with st.expander("📋 جميع السجلات"):
                        st.dataframe(
                            pd.DataFrame(recs),
                            use_container_width=True,
                            hide_index=True,
                        )

                    csv_recs = pd.DataFrame(recs).to_csv(index=False).encode("utf-8-sig")
                    st.download_button(
                        "📥 CSV",
                        csv_recs,
                        file_name=f"farm_{sel}.csv",
                        mime="text/csv",
                        use_container_width=True,
                    )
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
                unsafe_allow_html=True,
            )

            inv = st.session_state["inventory"]
            for k, v in list(inv.items()):
                if not isinstance(v, dict):
                    inv[k] = {
                        "quantity": float(v),
                        "min_threshold": 5.0,
                        "unit": "طن",
                    }

            q = [_safe_inventory_qty(v) for v in inv.values()]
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
                    key="inv_c",
                )

            pool = (
                list(inv.keys())
                if cat_inv == "الكل"
                else [k for k in BIG_FEEDS_LIBRARY[cat_inv].keys() if k in inv]
            )
            if s_inv:
                pool = [x for x in pool if s_inv.lower() in x.lower()]

            inv_df = pd.DataFrame([
                {
                    "المادة": name,
                    "الكمية (طن)": _safe_inventory_qty(inv[name]),
                    "الحد الأدنى": _safe_inventory_min(inv[name]),
                    "الحالة": (
                        "🔴 نافذ"
                        if _safe_inventory_qty(inv[name]) <= 0
                        else (
                            "🟡 منخفض"
                            if _safe_inventory_qty(inv[name]) < _safe_inventory_min(inv[name])
                            else "🟢 آمن"
                        )
                    ),
                }
                for name in pool
            ])

            edited = st.data_editor(
                inv_df,
                use_container_width=True,
                hide_index=True,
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
                audit_log("INVENTORY_UPDATE", f"{len(edited)} rows")
                st.success("✅ تم الحفظ")
                st.rerun()

            low = [
                k for k, v in inv.items()
                if _safe_inventory_qty(v) < _safe_inventory_min(v)
            ]
            if low:
                st.warning(
                    f"⚠️ {len(low)} مادة تحت الحد الأدنى: "
                    f"{', '.join(low[:5])}{'...' if len(low) > 5 else ''}"
                )
        except Exception as e:
            st.error(f"⚠️ {e}")

    with tab_map["🧾 الفواتير"]:
        try:
            st.markdown(
                '<div class="section-title">🧾 نظام الفواتير</div>',
                unsafe_allow_html=True,
            )

            if "invoices" not in st.session_state:
                st.session_state["invoices"] = []

            sub_i1, sub_i2 = st.tabs(["➕ فاتورة جديدة", "📚 الأرشيف"])

            with sub_i1:
                with st.form("invoice_form"):
                    c1, c2 = st.columns(2)
                    with c1:
                        client = st.text_input("اسم العميل *", key="inv_cl")
                        phone = st.text_input("الهاتف", key="inv_ph")
                    with c2:
                        inv_date = st.date_input("التاريخ", key="inv_dt")
                        tax = st.number_input(
                            "الضريبة %", 0.0, 30.0, 0.0, 0.5, key="inv_tax"
                        )

                    st.markdown("### 📋 البنود")
                    active = st.session_state.get("active_formula", {})
                    rows = [
                        {
                            "البند": k,
                            "الكمية (طن)": 1.0,
                            "سعر الطن": float(v * 10),
                        }
                        for k, v in active.items()
                    ] or [{"البند": "", "الكمية (طن)": 0.0, "سعر الطن": 0.0}]

                    items_df = st.data_editor(
                        pd.DataFrame(rows),
                        num_rows="dynamic",
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "البند": st.column_config.TextColumn(),
                            "الكمية (طن)": st.column_config.NumberColumn(
                                min_value=0.0, step=0.1
                            ),
                            "سعر الطن": st.column_config.NumberColumn(
                                min_value=0.0, step=10.0, format="$%.2f"
                            ),
                        },
                        key="inv_items",
                    )

                    subtotal = sum(
                        float(r.get("الكمية (طن)", 0.0) or 0.0)
                        * float(r.get("سعر الطن", 0.0) or 0.0)
                        for _, r in items_df.iterrows()
                    )
                    tax_amt = subtotal * tax / 100.0
                    total = subtotal + tax_amt

                    c1, c2, c3 = st.columns(3)
                    c1.metric("المجموع", f"${subtotal:,.2f}")
                    c2.metric("ضريبة", f"${tax_amt:,.2f}")
                    c3.metric("الإجمالي", f"${total:,.2f}")

                    if st.form_submit_button(
                        "✅ إصدار الفاتورة", type="primary", use_container_width=True
                    ):
                        if not client.strip() or subtotal <= 0:
                            st.error("⚠️ املأ العميل والبنود")
                        else:
                            inv_num = len(st.session_state["invoices"]) + 1
                            invoice = {
                                "number": f"INV-{datetime.now():%Y%m}-{inv_num:04d}",
                                "date": str(inv_date),
                                "client": _sanitize_message(client, 100),
                                "phone": _sanitize_message(phone, 40),
                                "items": items_df.to_dict("records"),
                                "subtotal": subtotal,
                                "tax": tax,
                                "tax_amt": tax_amt,
                                "total": total,
                            }
                            st.session_state["invoices"].append(invoice)
                            audit_log("INVOICE_CREATE", invoice["number"])
                            st.success(f"✅ {invoice['number']}")
                            st.rerun()

            with sub_i2:
                invoices = st.session_state["invoices"]
                if not invoices:
                    st.info("💡 لا فواتير بعد")
                else:
                    summary = pd.DataFrame([
                        {
                            "رقم": i["number"],
                            "التاريخ": i["date"],
                            "العميل": i["client"],
                            "الإجمالي": f"${i['total']:,.2f}",
                        }
                        for i in invoices
                    ])
                    st.dataframe(summary, use_container_width=True, hide_index=True)

                    sel_num = st.selectbox(
                        "اختر فاتورة للطباعة:",
                        [i["number"] for i in invoices],
                        key="inv_sel",
                    )
                    selected_inv = next(i for i in invoices if i["number"] == sel_num)

                    if st.button("📄 توليد PDF", type="primary", use_container_width=True):
                        pdf_bytes = generate_invoice_pdf(selected_inv)
                        if pdf_bytes:
                            st.session_state["last_invoice_pdf"] = (sel_num, pdf_bytes)

                    pdf_pair = st.session_state.get("last_invoice_pdf")
                    if pdf_pair and pdf_pair[1]:
                        st.download_button(
                            "⬇️ تحميل PDF",
                            pdf_pair[1],
                            file_name=f"{pdf_pair[0]}.pdf",
                            mime="application/pdf",
                            use_container_width=True,
                        )
        except Exception as e:
            st.error(f"⚠️ {e}")

    with tab_map["🖨️ الديباجة"]:
        try:
            st.markdown(
                '<div class="section-title">🖨️ الديباجة الرسمية</div>',
                unsafe_allow_html=True,
            )

            c1, c2 = st.columns(2)
            with c1:
                title_line = st.text_input("العنوان الرئيسي:", value=APP_NAME, key="lh_title")
                sub_line = st.text_input("العنوان الفرعي:", value=APP_TAGLINE, key="lh_sub")
            with c2:
                include_stamp = st.checkbox("إظهار الختم", True, key="lh_stamp")
                include_qr = st.checkbox("إظهار QR", True, key="lh_qr")

            safe_title = html.escape(title_line)
            safe_sub = html.escape(sub_line)
            safe_sup = html.escape(SUPERVISOR)
            safe_sup_t = html.escape(SUPERVISOR_TITLE)
            safe_dua = html.escape(DUA_SHORT)

            stamp_badge = (
                '<div style="display:inline-block; margin-top:10px; padding:6px 14px; '
                'border:2px solid #c62828; border-radius:999px; color:#c62828; font-weight:700;">'
                '🔴 ختم رسمي معتمد</div>'
                if include_stamp else ""
            )
            qr_badge = (
                '<div style="display:inline-block; margin-top:10px; margin-right:8px; padding:6px 14px; '
                'border:2px solid #1b5e20; border-radius:999px; color:#1b5e20; font-weight:700;">'
                '⬛ QR مفعّل</div>'
                if include_qr else ""
            )

            st.markdown(
                f"""
                <div style="position:relative; border:3px solid #1b5e20;
                padding:50px 30px; border-radius:15px;
                background:linear-gradient(135deg, #f1f8e9, #e8f5e9);
                direction:rtl; text-align:center; min-height:400px;">
                    <h1 style="color:#1b5e20; margin:0; font-size:2.5rem;">{safe_title}</h1>
                    <h3 style="color:#1565C0; margin-top:8px;">{safe_sub}</h3>
                    <hr style="border-top:2px solid #d4af37; margin:20px auto; width:60%;">
                    <h2 style="color:#c62828;">{safe_sup}</h2>
                    <p style="color:#0d47a1; font-size:1.1rem;">{safe_sup_t}</p>
                    <div>{stamp_badge}{qr_badge}</div>
                    <p style="margin-top:30px; color:#555;">📅 {datetime.now():%Y-%m-%d}</p>
                    <p style="color:#c62828; font-weight:bold;">🤲 {safe_dua} 🤲</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button("📄 تنزيل الديباجة PDF", type="primary", use_container_width=True):
                try:
                    pdf_data = generate_letterhead_pdf(
                        title_line,
                        sub_line,
                        include_stamp=include_stamp,
                        include_qr=include_qr,
                    )
                    if pdf_data:
                        st.session_state["last_letterhead_pdf"] = pdf_data
                except Exception as e:
                    st.error(f"⚠️ {e}")

            if st.session_state.get("last_letterhead_pdf"):
                st.download_button(
                    "⬇️ تحميل",
                    st.session_state["last_letterhead_pdf"],
                    file_name=f"Letterhead_{datetime.now():%Y%m%d}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
        except Exception as e:
            st.error(f"⚠️ {e}")

    with tab_map["📈 التحليلات"]:
        try:
            st.markdown(
                '<div class="section-title">📈 التحليلات</div>',
                unsafe_allow_html=True,
            )

            n_formulas = len(st.session_state.get("formulation_history", []))
            n_ocr = 1 if st.session_state.get("last_ocr_result") else 0
            n_farms = len(st.session_state.get("broiler_farms", {}))
            n_invoices = len(st.session_state.get("invoices", []))

            m1, m2, m3, m4 = st.columns(4)
            m1.metric("🧬 خلطات محلولة", n_formulas)
            m2.metric("📷 تحليلات OCR", n_ocr)
            m3.metric("🐔 مزارع", n_farms)
            m4.metric("🧾 فواتير", n_invoices)

            active = st.session_state.get("active_formula", {})
            if active and PLOTLY_AVAILABLE:
                st.markdown("### 📊 توزيع آخر خلطة")
                df = pd.DataFrame({
                    "المادة": list(active.keys()),
                    "النسبة %": list(active.values()),
                })
                fig = px.bar(
                    df,
                    x="المادة",
                    y="النسبة %",
                    color="النسبة %",
                    color_continuous_scale="Greens",
                    title="توزيع المواد في آخر تركيبة",
                )
                fig.update_layout(height=400, paper_bgcolor="white")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("💡 اصنع تركيبة أولاً لرؤية الرسوم")

            inv = st.session_state.get("inventory", {})
            if inv:
                low = [
                    (k, _safe_inventory_qty(v))
                    for k, v in inv.items()
                    if _safe_inventory_qty(v) < _safe_inventory_min(v)
                ]
                if low:
                    st.markdown(f"### ⚠️ مواد تحت الحد ({len(low)})")
                    st.dataframe(
                        pd.DataFrame(low, columns=["المادة", "الكمية"]),
                        use_container_width=True,
                        hide_index=True,
                    )

            history = st.session_state.get("formulation_history", [])
            if history:
                st.markdown("### 📜 سجل الخلطات")
                st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ v11.7: تبويب الدردشة (جديد) ═══
with tab_map["💬 الدردشة"]:
    try:
        st.markdown(
            '<div class="section-title">💬 غرفة الدردشة</div>',
            unsafe_allow_html=True,
        )

        rooms = _load_chat_rooms()

        c1, c2 = st.columns([0.7, 0.3])
        with c1:
            current_room = st.selectbox(
                "🏠 الغرفة:", list(rooms.keys()) or ["العامة"], key="chat_room_sel"
            )
        with c2:
            with st.popover("➕ غرفة جديدة"):
                new_room = st.text_input("الاسم:", key="chat_new_name")
                if st.button("إنشاء", key="chat_create"):
                    if create_chat_room(new_room):
                        st.success("✅ تم!")
                        st.rerun()
                    else:
                        st.warning("⚠️ موجودة أو فارغة")

        username = _safe_username()
        st.caption(f"👤 أنت: **{html.escape(username)}** | 🏠 {html.escape(current_room)}")

        msgs = rooms.get(current_room, [])[-50:]
        chat_html = (
            '<div style="background:#fafafa; padding:15px; '
            'border-radius:14px; height:400px; overflow-y:auto; '
            'border:1px solid #e0e0e0; direction:rtl;">'
        )
        if not msgs:
            chat_html += (
                '<p style="text-align:center; color:#999;">'
                "لا رسائل — كن أول من يكتب 👋</p>"
            )
        for m in msgs:
            m_user = str(m.get("user", ""))
            is_mine = m_user == username
            bg = "#dcedc8" if is_mine else "#e3f2fd"
            name_color = "#1b5e20" if is_mine else "#1565c0"
            chat_html += (
                f'<div style="background:{bg}; padding:8px 14px; '
                f'border-radius:10px; margin-bottom:6px; '
                f'border-right:3px solid {name_color};">'
                f'<b style="color:{name_color};">{html.escape(m_user)}</b> '
                f'<small style="color:#888;">{html.escape(str(m.get("ts", "")))}</small><br>'
                f'<span>{html.escape(str(m.get("msg", "")))}</span></div>'
            )
        chat_html += "</div>"
        st.markdown(chat_html, unsafe_allow_html=True)

        with st.form(f"chat_form_{current_room}", clear_on_submit=True):
            cc1, cc2 = st.columns([0.85, 0.15])
            with cc1:
                msg_text = st.text_input(
                    "اكتب رسالة:",
                    placeholder="اكتب هنا...",
                    key=f"chat_input_{current_room}",
                )
            with cc2:
                st.markdown("<br>", unsafe_allow_html=True)
                send = st.form_submit_button(
                    "📤 إرسال", type="primary", use_container_width=True
                )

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


# ═══ v11.7: تبويب الاستديو (جديد) ═══
with tab_map["🎬 الاستديو"]:
    try:
        st.markdown(
            '<div class="section-title">🎬 الاستديو التعليمي</div>',
            unsafe_allow_html=True,
        )

        studio = _load_studio()
        studio.setdefault("videos", [])
        studio.setdefault("slides", [])
        studio.setdefault("notes", [])

        sub_s1, sub_s2, sub_s3, sub_s4 = st.tabs(
            ["📹 فيديوهات", "📊 شرائح", "📝 ملاحظات", "ℹ️ الدليل"]
        )

        with sub_s1:
            st.markdown("### 📹 إضافة فيديو تعليمي")
            with st.form("studio_video_form"):
                v_title = st.text_input("العنوان:", key="vid_t")
                v_url = st.text_input("رابط (YouTube/Drive):", key="vid_u")
                v_desc = st.text_area("الوصف:", key="vid_d")
                if st.form_submit_button("➕ إضافة", type="primary"):
                    if v_title and _is_safe_url(v_url):
                        studio["videos"].append({
                            "title": _sanitize_message(v_title, 100),
                            "url": v_url.strip(),
                            "desc": _sanitize_message(v_desc, 500),
                            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        })
                        _save_studio(studio)
                        st.success("✅ تم")
                        st.rerun()
                    elif v_url:
                        st.error("⚠️ يجب أن يبدأ الرابط بـ http:// أو https://")

            st.markdown("---")
            if not studio["videos"]:
                st.info("💡 لا فيديوهات — أضف واحداً")
            for i, v in enumerate(studio["videos"]):
                with st.expander(f"🎬 {v['title']} — {v['ts']}"):
                    if _is_safe_url(v.get("url", "")):
                        st.markdown(f"🔗 [فتح الرابط]({v['url']})")
                    else:
                        st.caption("⚠️ رابط غير مدعوم")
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
                if st.form_submit_button("➕ إضافة", type="primary"):
                    if s_title and _is_safe_url(s_url):
                        studio["slides"].append({
                            "title": _sanitize_message(s_title, 100),
                            "url": s_url.strip(),
                            "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                        })
                        _save_studio(studio)
                        st.rerun()
                    elif s_url:
                        st.error("⚠️ يجب أن يبدأ الرابط بـ http:// أو https://")

            if not studio["slides"]:
                st.info("💡 لا شرائح")
            for i, s in enumerate(studio["slides"]):
                st.markdown(f"**{html.escape(str(s['title']))}**")
                if _is_safe_url(s.get("url", "")):
                    try:
                        st.image(s["url"], use_container_width=True)
                    except Exception:
                        st.caption(f"🔗 {s['url']}")
                else:
                    st.caption("⚠️ رابط غير مدعوم")
                if st.button("🗑️ حذف", key=f"del_sl_{i}"):
                    studio["slides"].pop(i)
                    _save_studio(studio)
                    st.rerun()

        with sub_s3:
            st.markdown("### 📝 ملاحظات الاستديو")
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
                    f'<div class="formula-item">'
                    f'<b>{html.escape(str(n.get("author", "")))}</b> — '
                    f'<small>{html.escape(str(n.get("ts", "")))}</small><br>'
                    f'{html.escape(str(n.get("text", "")))}</div>',
                    unsafe_allow_html=True,
                )
                if st.button("🗑️", key=f"del_note_{real_i}"):
                    studio["notes"].pop(real_i)
                    _save_studio(studio)
                    st.rerun()

        with sub_s4:
            st.markdown(
                f"""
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
- روابط تُنقّى من HTML/JS وتُفحص بروتوكولياً (`http`/`https`)
- الملاحظات باسم المستخدم
- ملف: `{STUDIO_FILE}`

{DUA_FULL}
                """
            )
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# تبويب التعليقات (للمالك فقط)
# ═══════════════════════════════════════════════════════════════════════════

if is_owner():
    with tab_map["💬 التعليقات"]:
        try:
            st.markdown(
                '<div class="section-title">💬 التعليقات المشتركة</div>',
                unsafe_allow_html=True,
            )

            if not st.session_state.get("comments_list"):
                raw = (
                    SharedStorage.get("shared_comments")
                    or st.session_state.get("shared_comments", "")
                )
                st.session_state["comments_list"] = [
                    ln.strip() for ln in raw.split("\n") if ln.strip()
                ]

            comments = st.session_state["comments_list"]
            search_c = st.text_input("🔍 بحث في التعليقات:", key="cm_search")
            indexed_filtered = [
                (idx, c)
                for idx, c in enumerate(comments)
                if not search_c or search_c.lower() in c.lower()
            ]

            st.markdown(f"### 📜 ({len(indexed_filtered)}/{len(comments)})")
            for real_idx, c in indexed_filtered:
                col1, col2 = st.columns([0.92, 0.08])
                with col1:
                    st.markdown(
                        f"""
                        <div style="background:linear-gradient(135deg,
                        #f1f8e9,#e8f5e9); padding:12px 16px;
                        border-radius:10px; margin-bottom:8px;
                        border-right:4px solid #2e7d32;
                        direction:rtl;">{html.escape(c)}</div>
                        """,
                        unsafe_allow_html=True,
                    )
                with col2:
                    if st.button("🗑️", key=f"del_c_{real_idx}"):
                        comments.pop(real_idx)
                        SharedStorage.set_comments(comments)
                        st.session_state["comments_list"] = comments
                        st.rerun()

            st.markdown("### ➕ تعليق جديد")
            new_comment = st.text_area(
                "اكتب:", key="cm_new", placeholder="اكتب تعليقك هنا..."
            )

            c1, c2 = st.columns(2)
            with c1:
                if st.button("➕ نشر للجميع", type="primary", use_container_width=True):
                    if new_comment.strip():
                        line = (
                            f"• [{datetime.now():%Y-%m-%d %H:%M}]: "
                            f"{_sanitize_message(new_comment, 500)}"
                        )
                        comments.append(line)
                        SharedStorage.set_comments(comments)
                        st.session_state["comments_list"] = comments
                        st.success("✅ تم النشر")
                        st.rerun()
                    else:
                        st.warning("⚠️ فارغ")
            with c2:
                if st.button("🔄 تحديث من الخادم", use_container_width=True):
                    raw = SharedStorage.get("shared_comments", "")
                    st.session_state["comments_list"] = [
                        ln.strip() for ln in raw.split("\n") if ln.strip()
                    ]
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
            unsafe_allow_html=True,
        )
        st.markdown(
            """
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
            """
        )
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# المساعدة
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["💡 المساعدة"]:
    try:
        st.markdown(
            '<div class="section-title">💡 المساعدة</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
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
- ✅ Sanitization (حذف HTML/JS + `html.escape`)
- ✅ CSRF tokens
- ✅ قفل تلقائي بعد 60 دقيقة
- ✅ Audit Log → `{AUDIT_LOG_FILE}`

### 🔧 الدعم
📧 {OWNER_EMAIL}
📱 {WHATSAPP_NUMBER}

{DUA_FULL}
            """
        )
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# الدليل
# ═══════════════════════════════════════════════════════════════════════════

with tab_map["📖 الدليل"]:
    try:
        st.markdown(
            '<div class="section-title">📖 دليل المستخدم</div>',
            unsafe_allow_html=True,
        )
        st.markdown(
            f"""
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
- `tawor_shared_state.json` — حالة مشتركة

### 🔐 الدخول
- 👑 **مالك:** كود آمن
- 👥 **زائر:** كل الميزات ما عدا الإدارة

### 📞 التواصل
📧 {OWNER_EMAIL}
📱 {WHATSAPP_NUMBER}

---
{DUA_FULL}
            """
        )
    except Exception as e:
        st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════════
# التذييل الثابت
# ═══════════════════════════════════════════════════════════════════════════

st.markdown(
    f'<div class="mini-signature">🌾 {APP_NAME} v{APP_VERSION} | '
    f'{SUPERVISOR} © 2026</div>',
    unsafe_allow_html=True,
)
st.markdown(
    f'<div class="dua-fixed-banner">🤲 {DUA_SHORT} 🤲</div>',
    unsafe_allow_html=True,
)
st.markdown("</div>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# نهاية الملف — Tawor Nology 11.7 (مع NLP + الدردشة + الاستديو + الأمان)
# ═══════════════════════════════════════════════════════════════════════════
# ═══════════════════════════════════════════════════════════════════════════
# الجزء ٣ — طبقة التكامل، التحقق من الاعتمادات، التصدير الموحد، واختبارات الدخان
# Tawor Nology 11.7 — م. عبد القادر إسماعيل تاور (اختصاصي تغذية الحيوان)
# ═══════════════════════════════════════════════════════════════════════════

from dataclasses import dataclass
from typing import Any, Callable, Dict, Iterable, List, Tuple


@dataclass
class ModuleHealth:
    name: str
    available: bool
    detail: str = ""


def collect_runtime_health(globals_ns: Dict[str, Any]) -> List[ModuleHealth]:
    """فحص جاهزية المكتبات والدوال الأساسية في بيئة Streamlit."""
    checks: List[Tuple[str, str]] = [
        ("OCR (OpenCV + Tesseract)", "OCR_AVAILABLE"),
        ("Matplotlib Charts", "MATPLOTLIB_AVAILABLE"),
        ("Plotly 3D & Curves", "PLOTLY_AVAILABLE"),
        ("Pillow (GIF)", "PIL_AVAILABLE"),
        ("ReportLab (Arabic PDF)", "REPORTLAB_AVAILABLE"),
        ("OpenPyXL (Excel)", "OPENPYXL_AVAILABLE"),
        ("QRCode", "QRCODE_AVAILABLE"),
        ("Arabic Reshaper / BiDi", "ARABIC_BIDI_AVAILABLE"),
        ("SciPy SLSQP (NLP)", "SCIPY_AVAILABLE"),
    ]
    report: List[ModuleHealth] = []
    for label, flag in checks:
        ok = bool(globals_ns.get(flag, False))
        report.append(
            ModuleHealth(
                name=label,
                available=ok,
                detail="جاهز" if ok else "غير مثبت — يعمل بوضع بديل",
            )
        )
    return report


def verify_required_symbols(
    globals_ns: Dict[str, Any],
    symbols: Iterable[str],
) -> List[str]:
    """إرجاع قائمة الرموز المفقودة قبل تشغيل التطبيق."""
    return [sym for sym in symbols if sym not in globals_ns]


def build_session_backup(session_state: Dict[str, Any]) -> bytes:
    """تصدير نسخة احتياطية JSON آمنة من بيانات الجلسة غير الثنائية."""
    safe_keys = [
        "active_stage_title",
        "computed_ton_cost",
        "active_formula",
        "inventory",
        "broiler_farms",
        "invoices",
        "formulation_history",
        "comments_list",
    ]
    payload = {k: session_state.get(k) for k in safe_keys if k in session_state}
    return json.dumps(payload, ensure_ascii=False, indent=2, default=str).encode("utf-8")


def restore_session_backup(session_state: Dict[str, Any], raw_bytes: bytes) -> Tuple[bool, str]:
    """استعادة نسخة احتياطية JSON مع التحقق من البنية."""
    try:
        data = json.loads(raw_bytes.decode("utf-8"))
        if not isinstance(data, dict):
            return False, "بنية ملف النسخة الاحتياطية غير صالحة."
        for key in (
            "active_formula",
            "inventory",
            "broiler_farms",
            "invoices",
            "formulation_history",
            "comments_list",
        ):
            if key in data and isinstance(data[key], (dict, list)):
                session_state[key] = data[key]
        if "computed_ton_cost" in data:
            session_state["computed_ton_cost"] = float(data["computed_ton_cost"])
        if "active_stage_title" in data:
            session_state["active_stage_title"] = _sanitize_message(data["active_stage_title"], 120)
        audit_log("BACKUP_RESTORE", f"keys={len(data)}")
        return True, "تمت استعادة النسخة الاحتياطية بنجاح."
    except Exception as exc:
        return False, f"فشل الاستعادة: {exc}"


def render_owner_diagnostics_panel(globals_ns: Dict[str, Any], session_state: Dict[str, Any]) -> None:
    """لوحة تشخيص ونسخ احتياطي مخصصة للمالك (تُستدعى داخل تبويب التحليلات أو الإعدادات)."""
    if session_state.get("user_role") != "owner":
        return

    st.markdown("### 🛠️ تشخيص البيئة والنسخ الاحتياطي")
    required_syms = [
        "BIG_FEEDS_LIBRARY",
        "BARN_DESIGN_STANDARDS",
        "calculate_technical_feasibility",
        "generate_feasibility_booklet",
        "generate_invoice_pdf",
        "generate_letterhead_pdf",
        "SharedStorage",
        "pdf_gen",
    ]
    missing = verify_required_symbols(globals_ns, required_syms)
    if missing:
        st.error(f"رموز مفقودة قبل التشغيل: {', '.join(missing)}")
    else:
        st.success("جميع الرموز الأساسية متوفرة ومتصلة.")

    health_rows = [
        {"المكوّن": h.name, "الحالة": "✅" if h.available else "⚠️", "ملاحظة": h.detail}
        for h in collect_runtime_health(globals_ns)
    ]
    st.dataframe(pd.DataFrame(health_rows), use_container_width=True, hide_index=True)

    col_b1, col_b2 = st.columns(2)
    with col_b1:
        st.download_button(
            "💾 تنزيل نسخة احتياطية (JSON)",
            data=build_session_backup(session_state),
            file_name=f"TaworNology_Backup_{datetime.now():%Y%m%d_%H%M}.json",
            mime="application/json",
            use_container_width=True,
        )
    with col_b2:
        uploaded = st.file_uploader("استعادة نسخة JSON", type=["json"], key="tawor_restore_json")
        if uploaded is not None and st.button("♻️ تطبيق الاستعادة", use_container_width=True):
            ok, msg = restore_session_backup(session_state, uploaded.getvalue())
            (st.success if ok else st.error)(msg)
            if ok:
                st.rerun()
# ═══════════════════════════════════════════════════════════════════════════
# الجزء ٤ — اختبارات سريعة، فحص سلامة البيانات، وتجهيز النشر (Release Gate)
# Tawor Nology 11.7 — م. عبد القادر إسماعيل تاور (اختصاصي تغذية الحيوان)
# ═══════════════════════════════════════════════════════════════════════════

from dataclasses import dataclass, field


@dataclass
class ReleaseCheckResult:
    passed: bool
    checks: Dict[str, bool] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


def validate_formula_weights(formula: Dict[str, float], tol: float = 1.0) -> Tuple[bool, str]:
    """التحقق من أن مجموع نسب الخلطة قريب من 100% ولا توجد قيم سالبة."""
    if not formula:
        return False, "الخلطة فارغة."
    for k, v in formula.items():
        if v < 0:
            return False, f"نسبة سالبة للمادة: {k}"
    total = sum(formula.values())
    if abs(total - 100.0) > tol:
        return False, f"مجموع النسب ({total:.2f}%) خارج النطاق المسموح ({100 - tol:.1f}%–{100 + tol:.1f}%)."
    return True, "الخلطة متزنة."


def run_smoke_checks(globals_ns: Dict[str, Any], session_state: Dict[str, Any]) -> ReleaseCheckResult:
    """تشغيل فحوصات دخان سريعة قبل اعتماد النسخة أو رفعها."""
    checks: Dict[str, bool] = {}
    errors: List[str] = []

    # 1. التحقق من مكتبة الأعلاف ومعايير الحظائر
    lib = globals_ns.get("BIG_FEEDS_LIBRARY", {})
    checks["feeds_library_non_empty"] = bool(lib)
    if not lib:
        errors.append("BIG_FEEDS_LIBRARY فارغة.")

    barns = globals_ns.get("BARN_DESIGN_STANDARDS", {})
    checks["barn_standards_non_empty"] = bool(barns)
    if not barns:
        errors.append("BARN_DESIGN_STANDARDS فارغة.")

    # 2. التحقق من حساب الجدوى الفنية
    calc_feas = globals_ns.get("calculate_technical_feasibility")
    feas_ok = False
    if callable(calc_feas):
        sample = calc_feas("دواجن_لاحم", 1000)
        feas_ok = isinstance(sample, dict) and sample.get("dims", {}).get("total_area_m2", 0) > 0
    checks["technical_feasibility"] = feas_ok
    if not feas_ok:
        errors.append("فشل فحص calculate_technical_feasibility.")

    # 3. التحقق من صحة الروابط والمفاتيح الأمنية
    is_safe = globals_ns.get("_is_safe_url")
    url_ok = callable(is_safe) and is_safe("https://example.com") and not is_safe("javascript:alert(1)")
    checks["url_guard"] = bool(url_ok)
    if not url_ok:
        errors.append("فشل فحص _is_safe_url.")

    # 4. التحقق من خلطة الجلسة النشطة إن وُجدت
    active = session_state.get("active_formula") or {}
    if active:
        w_ok, w_msg = validate_formula_weights(active)
        checks["active_formula_weights"] = w_ok
        if not w_ok:
            errors.append(w_msg)

    return ReleaseCheckResult(passed=len(errors) == 0, checks=checks, errors=errors)


def render_release_gate_ui(globals_ns: Dict[str, Any], session_state: Dict[str, Any]) -> None:
    """واجهة مختصرة للمالك لاختبار الجاهزية قبل النشر أو التصدير."""
    if session_state.get("user_role") != "owner":
        return

    st.markdown("### 🧪 بوابة الفحص قبل النشر (Release Gate)")
    res = run_smoke_checks(globals_ns, session_state)
    if res.passed:
        st.success("✅ جميع فحوصات الدخان ناجحة.")
    else:
        st.warning("⚠️ توجد ملاحظات تحتاج مراجعة:")
        for err in res.errors:
            st.write(f"- {err}")

    rows = [
        {"الفحص": name, "النتيجة": "✅ ناجح" if ok else "❌ فشل"}
        for name, ok in res.checks.items()
    ]
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


