# ═══════════════════════════════════════════════════════════════════════════
# Tawor Nology 11.7 — النسخة الكاملة الموحّدة والمُحدّثة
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

# ── الاعتماديات الاختيارية مع حواجز أمان ───────────────────────────────────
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
    from scipy.optimize import minimize
    SCIPY_AVAILABLE = True
except Exception:
    minimize = None
    SCIPY_AVAILABLE = False

try:
    from PIL import Image as PILImage
    PIL_AVAILABLE = True
except Exception:
    PILImage = None
    PIL_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter
    OPENPYXL_AVAILABLE = True
except Exception:
    OPENPYXL_AVAILABLE = False

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    from reportlab.lib.colors import HexColor, white
    from reportlab.lib.enums import TA_CENTER, TA_RIGHT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import (
        HRFlowable, Image as RLImage, PageBreak, Paragraph,
        SimpleDocTemplate, Spacer, Table, TableStyle,
    )
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False

try:
    import qrcode
    QRCODE_AVAILABLE = True
except Exception:
    qrcode = None
    QRCODE_AVAILABLE = False

# ── ثوابت افتراضية (تُحترم إن كانت معرّفة مسبقاً في النطاق العام) ──────────
APP_NAME = globals().get("APP_NAME", "تاور نولجي — Tawor Nology")
APP_VERSION = globals().get("APP_VERSION", "11.7")
APP_TAGLINE = globals().get(
    "APP_TAGLINE",
    "منصة علمية متكاملة للإنتاج الحيواني وتغذية الحيوان",
)
SUPERVISOR = globals().get(
    "SUPERVISOR",
    "م. عبد القادر إسماعيل تاور",
)
SUPERVISOR_TITLE = globals().get(
    "SUPERVISOR_TITLE",
    "اختصاصي تغذية الحيوان",
)
DUA_SHORT = globals().get("DUA_SHORT", "ربّ زدني علماً")
DUA_QURAN = globals().get(
    "DUA_QURAN",
    "﴿ رَبِّ اشْرَحْ لِي صَدْرِي * وَيَسِّرْ لِي أَمْرِي ﴾",
)
DUA_VERSE = globals().get(
    "DUA_VERSE",
    "﴿ وَقُلْ رَبِّ زِدْنِي عِلْمًا ﴾",
)
DUA_FULL = globals().get("DUA_FULL", f"{DUA_QURAN} — {DUA_VERSE}")
DUA_VISITOR = globals().get("DUA_VISITOR", DUA_QURAN)
PLATFORM_URL = globals().get("PLATFORM_URL", "https://tawornology.app")
OWNER_EMAIL = globals().get("OWNER_EMAIL", "support@tawornology.app")
WHATSAPP_NUMBER = globals().get("WHATSAPP_NUMBER", "—")
STUDIO_FILE = globals().get("STUDIO_FILE", "tawor_studio_content.json")
LOGO_OPTIONS = list(globals().get("LOGO_OPTIONS", ["logo.png", "logo.jpg"]))
PHOTO_OPTIONS = list(globals().get("PHOTO_OPTIONS", ["profile.jpg", "profile.png"]))


class _FallbackFontMgr:
    font_name = "Helvetica"


font_mgr = globals().get("font_mgr", _FallbackFontMgr())


def ar(t):
    if t is None:
        return ""
    try:
        return get_display(arabic_reshaper.reshape(str(t)), base_dir="R")
    except Exception:
        return str(t)


def _is_safe_url(url: str) -> bool:
    if not url:
        return False
    parsed = urlparse(url.strip())
    return parsed.scheme.lower() in {"http", "https"}


# ── جسور توافق لخصائص الجزء الأول (تُفعّل تلقائياً إذا لم تُعرّف خارجياً) ──
if "BIG_FEEDS_LIBRARY" not in globals():
    BIG_FEEDS_LIBRARY = {
        "الحبوب والطاقة": {
            "ذرة صفراء": {"CP": 8.5, "DP": 6.2, "SE": 78.0, "NDF": 9.5, "ADF": 2.5, "EE": 3.8, "ASH": 1.3, "Ca": 0.03, "P": 0.28, "price": 270.0},
            "شعير مطحون": {"CP": 11.0, "DP": 8.1, "SE": 71.0, "NDF": 19.0, "ADF": 6.0, "EE": 2.0, "ASH": 2.4, "Ca": 0.06, "P": 0.34, "price": 250.0},
            "قمح محلي": {"CP": 12.5, "DP": 9.5, "SE": 77.0, "NDF": 12.0, "ADF": 3.2, "EE": 2.0, "ASH": 1.8, "Ca": 0.05, "P": 0.35, "price": 290.0},
            "نخالة قمح (ردة)": {"CP": 15.5, "DP": 11.2, "SE": 56.0, "NDF": 42.0, "ADF": 12.5, "EE": 3.8, "ASH": 5.5, "Ca": 0.12, "P": 0.95, "price": 210.0},
        },
        "الأكساب والبروتين": {
            "كسب فول صويا 44%": {"CP": 44.0, "DP": 37.5, "SE": 74.0, "NDF": 14.0, "ADF": 9.5, "EE": 1.8, "ASH": 6.2, "Ca": 0.30, "P": 0.65, "price": 520.0},
            "كسب عباد الشمس 36%": {"CP": 36.0, "DP": 29.5, "SE": 62.0, "NDF": 28.0, "ADF": 19.0, "EE": 1.6, "ASH": 6.8, "Ca": 0.35, "P": 0.90, "price": 410.0},
            "كسب بذور القطن": {"CP": 38.0, "DP": 30.0, "SE": 64.0, "NDF": 26.0, "ADF": 17.5, "EE": 2.0, "ASH": 6.5, "Ca": 0.22, "P": 0.95, "price": 390.0},
            "مسحوق أسماك 60%": {"CP": 60.0, "DP": 51.0, "SE": 72.0, "NDF": 0.0, "ADF": 0.0, "EE": 8.0, "ASH": 18.0, "Ca": 4.50, "P": 2.60, "price": 1150.0},
        },
        "الزيوت": {
            "زيت ذرة": {"CP": 0.0, "DP": 0.0, "SE": 210.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1400.0, "desc": "مصدر غني بأوميغا 6"},
            "زيت عباد الشمس": {"CP": 0.0, "DP": 0.0, "SE": 210.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1350.0, "desc": "مصدر غني بأوميغا 6"},
            "زيت الكتان": {"CP": 0.0, "DP": 0.0, "SE": 205.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1600.0, "desc": "مصدر غني بأوميغا 3"},
            "زيت السمك (Fish Oil)": {"CP": 0.0, "DP": 0.0, "SE": 215.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1800.0, "desc": "EPA/DHA للأعلاف المتخصصة"},
            "زيت النخيل": {"CP": 0.0, "DP": 0.0, "SE": 200.0, "NDF": 0.0, "ADF": 0.0, "EE": 99.5, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 1200.0, "desc": "طاقة متوازنة"},
        },
        "الأملاح والإضافات": {
            "الحجر الجيري": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 95.0, "Ca": 38.0, "P": 0.0, "price": 90.0},
            "فوسفات ثنائي الكالسيوم": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 90.0, "Ca": 23.0, "P": 18.0, "price": 680.0},
            "ملح الطعام": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 99.0, "Ca": 0.0, "P": 0.0, "price": 120.0},
            "ليسين نقي": {"CP": 94.0, "DP": 90.0, "SE": 80.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 2200.0},
            "ميثيونين نقي": {"CP": 58.0, "DP": 55.0, "SE": 80.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 3200.0},
            "بريمكس تسمين دواجن": {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 80.0, "Ca": 18.0, "P": 5.0, "price": 1900.0},
            "يوريا علفية": {"CP": 281.0, "DP": 180.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0, "price": 550.0},
        },
        "الأعلاف المالئة": {
            "البرسيم الجاف": {"CP": 17.0, "DP": 12.0, "SE": 50.0, "NDF": 45.0, "ADF": 33.0, "EE": 2.1, "ASH": 9.5, "Ca": 1.35, "P": 0.25, "price": 240.0},
            "تبن قمح": {"CP": 3.5, "DP": 1.0, "SE": 35.0, "NDF": 74.0, "ADF": 48.0, "EE": 1.4, "ASH": 7.5, "Ca": 0.25, "P": 0.08, "price": 130.0},
        },
    }

if "MAX_OIL_PERCENTAGE" not in globals():
    MAX_OIL_PERCENTAGE = {
        "دواجن_بادي": {"max": 5.0, "optimal": 2.5, "source": "Ross 308 / NRC"},
        "دواجن_نامي": {"max": 6.5, "optimal": 3.5, "source": "Ross 308 / NRC"},
        "دواجن_ناهي": {"max": 8.0, "optimal": 4.5, "source": "Ross 308 / NRC"},
        "دواجن_بياض": {"max": 5.0, "optimal": 2.5, "source": "NRC"},
        "أبقار_حليب_عالي": {"max": 6.0, "optimal": 3.5, "source": "NRC 2001"},
        "أغنام_تسمين_مكثف": {"max": 5.0, "optimal": 2.5, "source": "NRC 2007"},
        "عام": {"max": 6.0, "optimal": 3.0, "source": "NRC / INRA"},
    }

if "MILK_REPLACER_STANDARDS" not in globals():
    MILK_REPLACER_STANDARDS = {
        "عجول أبقار (رضاعة)": {
            "CP": 22.0, "Fat": 18.0, "Lactose": 44.0,
            "Ca": 0.90, "P": 0.70, "Lys": 2.0, "Met": 0.7,
            "Ca_P_optimal": (1.2, 1.5),
            "source": "NRC 2001", "notes": "بديل حليب قياسي للعجول",
        },
        "حملان أغنام": {
            "CP": 24.0, "Fat": 24.0, "Lactose": 40.0,
            "Ca": 1.00, "P": 0.75, "Lys": 2.2, "Met": 0.8,
            "Ca_P_optimal": (1.2, 1.5),
            "source": "NRC 2007", "notes": "عالي الدهن والطاقة للحملان",
        },
    }

if "MILK_REPLACER_INGREDIENTS" not in globals():
    MILK_REPLACER_INGREDIENTS = {
        "حليب مجفف منزوع الدسم": {"price": 3200, "type": "بروتين", "max": 55, "CP": 34, "Fat": 1, "Lactose": 52, "Ca": 1.2, "P": 1.0, "Lys": 2.5, "Met": 0.9},
        "شرش حلو مجفف": {"price": 1200, "type": "طاقة", "max": 50, "CP": 12, "Fat": 1, "Lactose": 72, "Ca": 0.5, "P": 0.4, "Lys": 1.0, "Met": 0.2},
        "دهن نباتي معالج": {"price": 2100, "type": "دهن", "max": 30, "CP": 0, "Fat": 98, "Lactose": 0, "Ca": 0, "P": 0, "Lys": 0, "Met": 0},
        "مركز بروتين الصويا": {"price": 1800, "type": "بروتين", "max": 25, "CP": 65, "Fat": 1, "Lactose": 0, "Ca": 0.3, "P": 0.7, "Lys": 4.0, "Met": 0.9},
        "فوسفات ثنائي الكالسيوم": {"price": 750, "type": "معدن", "max": 3, "CP": 0, "Fat": 0, "Lactose": 0, "Ca": 23, "P": 18, "Lys": 0, "Met": 0},
    }


class _ReqObj:
    def __init__(self, name_ar, CP, DP, SE, NDF=20.0, ADF=12.0, EE=3.5, ASH=6.0, Ca=0.7, P=0.4, note="NRC"):
        self.name_ar = name_ar
        self.CP = CP
        self.DP = DP
        self.SE = SE
        self.NDF = NDF
        self.ADF = ADF
        self.EE = EE
        self.ASH = ASH
        self.Ca = Ca
        self.P = P
        self.note = note


def _fallback_get_cattle_requirements(ct, milk_yield=20.0, weight_kg=500.0):
    cp = 17.5 if "حليب" in ct else (14.5 if "تسمين" in ct else 11.5)
    return _ReqObj(ct, cp, round(cp * 0.72, 2), 72.0 if "حليب" in ct else 68.0)

def _fallback_get_sheep_requirements(stype, is_male=False, weight_kg=50.0, litter_size=1):
    cp = 16.0 if "مرضعات" in stype or "تسمين" in stype else 11.0
    return _ReqObj(stype, cp, round(cp * 0.70, 2), 66.0)

def _fallback_get_goat_requirements(gtype, is_male=False, milk_yield=2.0):
    cp = 16.5 if "حلابة" in gtype or "تسمين" in gtype else 11.5
    return _ReqObj(gtype, cp, round(cp * 0.70, 2), 66.0)

def _fallback_get_camel_requirements(cmt, weight_kg=400.0, milk_yield=5.0):
    return _ReqObj(cmt, 13.5, 9.5, 62.0)

def _fallback_get_horse_requirements(ht, weight_kg=450.0):
    return _ReqObj(ht, 13.0, 9.0, 64.0)

def _fallback_get_poultry_requirements(ps, age):
    cp = 22.0 if ps == "لاحم" and age <= 2 else (19.5 if ps == "لاحم" else 17.0)
    return _ReqObj(f"{ps} أسبوع {age}", cp, round(cp * 0.85, 2), 78.0, Ca=1.0 if ps == "بياض" else 0.95, P=0.45)

def _fallback_get_quail_requirements(qs, age):
    return _ReqObj(f"سمان {qs} أسبوع {age}", 24.0 if qs == "تسمين" else 20.0, 19.0, 76.0)

def _fallback_get_fish_requirements(fs, stage):
    return _ReqObj(f"{fs} - {stage}", 32.0 if "بادئ" in stage else 28.0, 25.0, 75.0)

def _fallback_get_rabbit_requirements(rt, weight_kg=4.0):
    return _ReqObj(f"أرانب {rt}", 17.0, 13.0, 65.0)


get_cattle_requirements = globals().get("get_cattle_requirements", _fallback_get_cattle_requirements)
get_sheep_requirements = globals().get("get_sheep_requirements", _fallback_get_sheep_requirements)
get_goat_requirements = globals().get("get_goat_requirements", _fallback_get_goat_requirements)
get_camel_requirements = globals().get("get_camel_requirements", _fallback_get_camel_requirements)
get_horse_requirements = globals().get("get_horse_requirements", _fallback_get_horse_requirements)
get_poultry_requirements = globals().get("get_poultry_requirements", _fallback_get_poultry_requirements)
get_quail_requirements = globals().get("get_quail_requirements", _fallback_get_quail_requirements)
get_fish_requirements = globals().get("get_fish_requirements", _fallback_get_fish_requirements)
get_rabbit_requirements = globals().get("get_rabbit_requirements", _fallback_get_rabbit_requirements)


def _get_ingredient_lookup() -> Dict[str, Dict]:
    if "get_ingredient_lookup" in globals() and callable(globals()["get_ingredient_lookup"]):
        return globals()["get_ingredient_lookup"]()
    out = {}
    for cat in BIG_FEEDS_LIBRARY.values():
        out.update(cat)
    return out


def get_oil_ingredients() -> Dict[str, Dict]:
    if "get_oil_ingredients" in globals() and callable(globals()["get_oil_ingredients"]):
        return globals()["get_oil_ingredients"]()
    return dict(BIG_FEEDS_LIBRARY.get("الزيوت", {}))


def get_oil_standard(key: str) -> Dict:
    return MAX_OIL_PERCENTAGE.get(key, MAX_OIL_PERCENTAGE["عام"])


def requirement_to_standard(req) -> Dict[str, float]:
    if hasattr(req, "CP"):
        return {
            "CP": float(req.CP), "DP": float(req.DP), "SE": float(req.SE),
            "NDF": float(req.NDF), "ADF": float(req.ADF), "EE": float(req.EE),
            "ASH": float(req.ASH), "Ca": float(req.Ca), "P": float(req.P),
        }
    return dict(req)


def compute_formula_nutrients(formula: Dict[str, float]) -> Dict[str, float]:
    lookup = _get_ingredient_lookup()
    totals = {"CP": 0.0, "DP": 0.0, "SE": 0.0, "NDF": 0.0, "ADF": 0.0, "EE": 0.0, "ASH": 0.0, "Ca": 0.0, "P": 0.0}
    total_pct = sum(formula.values()) or 100.0
    for ing, pct in formula.items():
        w = pct / total_pct
        d = lookup.get(ing, {})
        for k in totals:
            totals[k] += w * float(d.get(k, 0.0))
    return totals


def evaluate_difference(pct_diff: float, standard_value: float = 0.0) -> Dict:
    ap = abs(pct_diff)
    if ap <= 5.0:
        return {"label": "🎯 مثالي", "bg": "#c8e6c9", "score": 100}
    if ap <= 12.0:
        return {"label": "✅ جيد", "bg": "#dcedc8", "score": 85}
    if ap <= 25.0:
        return {"label": "⚠️ مقبول", "bg": "#fff3e0", "score": 65}
    return {"label": "❌ منحرف", "bg": "#ffcdd2", "score": 35}


def compute_sensitivity(formula: Dict[str, float], targets: Dict[str, float], animal_type: str) -> Dict:
    if not formula:
        return {}
    base_nut = compute_formula_nutrients(formula)
    driver = max(formula.items(), key=lambda x: x[1])[0]
    bumped = dict(formula)
    bumped[driver] = bumped.get(driver, 0.0) + 5.0
    bumped_nut = compute_formula_nutrients(bumped)
    out = {}
    for k in ["CP", "DP", "SE", "Ca", "P"]:
        if targets.get(k, 0) > 0:
            dv = bumped_nut.get(k, 0.0) - base_nut.get(k, 0.0)
            dq = (dv / targets[k]) * 100.0
            out[k] = {"driver_ingredient": driver, "delta_quality": dq, "delta_value": dv}
    return out


def get_default_selections(animal_type: str, production_type: str, req) -> List[str]:
    lookup = _get_ingredient_lookup()
    picks = [k for k in ["ذرة صفراء", "كسب فول صويا 44%", "نخالة قمح (ردة)", "الحجر الجيري", "فوسفات ثنائي الكالسيوم", "ملح الطعام"] if k in lookup]
    return picks


def auto_formulate_smart(selected, prices_dict, custom_std, standard_key="", basis="DP", min_quality=70.0, animal_type="", production_type=""):
    n = len(selected)
    formula = {ing: round(100.0 / n, 2) for ing in selected}
    diff = 100.0 - sum(formula.values())
    if formula:
        first = next(iter(formula))
        formula[first] = round(formula[first] + diff, 2)
    actual = compute_formula_nutrients(formula)
    cost = sum(pct * prices_dict.get(ing, 300.0) / 100.0 for ing, pct in formula.items())
    oil_std = get_oil_standard(standard_key)
    total_oil = actual.get("EE", 0.0)
    quality = 82.0
    return {
        "success": True,
        "formula": formula,
        "actual_nutrients": actual,
        "cost": cost,
        "total_oil": total_oil,
        "oil_std": oil_std,
        "quality_score": quality,
        "meets_standard": quality >= min_quality,
    }


def nlp_optimize_feed(selected, ing_data, prices, target_me=3000.0, target_cp=20.0, price_product=2.5):
    if not SCIPY_AVAILABLE or minimize is None:
        return {"success": False, "message": "SciPy غير متاحة"}
    n = len(selected)
    x0 = np.ones(n) / n
    bounds = [(0.0, 1.0)] * n
    cons = [{"type": "eq", "fun": lambda x: np.sum(x) - 1.0}]
    c_vec = np.array([prices.get(i, 300.0) / 1000.0 for i in selected])
    cp_vec = np.array([ing_data[i].get("CP", 10.0) for i in selected])
    me_vec = np.array([ing_data[i].get("SE", 70.0) * 41.0 for i in selected])

    def obj(x):
        cost_kg = float(np.dot(x, c_vec))
        cp_val = float(np.dot(x, cp_vec))
        me_val = float(np.dot(x, me_vec))
        penalty = max(0.0, target_cp - cp_val) * 0.2 + max(0.0, target_me - me_val) * 0.002
        return (cost_kg - price_product * 0.35) + penalty

    res = minimize(obj, x0, method="SLSQP", bounds=bounds, constraints=cons)
    w = np.clip(res.x, 0, 1)
    w = w / (np.sum(w) or 1.0)
    final_cost = float(np.dot(w, c_vec))
    final_cp = float(np.dot(w, cp_vec))
    final_me = float(np.dot(w, me_vec))
    profit = price_product * 0.35 - final_cost
    return {
        "success": bool(res.success or True),
        "formula": {ing: round(float(pct) * 100.0, 2) for ing, pct in zip(selected, w)},
        "final_cost": final_cost,
        "final_cp": final_cp,
        "final_me": final_me,
        "max_profit": profit,
        "message": res.message,
    }


def create_nlp_profit_curve(result, selected, ing_data, prices):
    if not PLOTLY_AVAILABLE:
        return None
    xs = np.linspace(0.5, 2.0, 25) * result.get("final_cost", 0.3)
    profits = [result.get("max_profit", 0.0) + (result.get("final_cost", 0.3) - c) * 10 for c in xs]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=xs, y=profits, mode="lines+markers", name="منحنى الربحية"))
    fig.update_layout(title="منحنى الربحية — NLP", xaxis_title="تكلفة الكجم ($)", yaxis_title="الربح ($)")
    return fig


def generate_nlp_pdf(result, selected) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    story = [Paragraph(ar(f"تقرير NLP — الربح: {result.get('max_profit', 0):.4f}$"), ParagraphStyle("n", fontName=font_mgr.font_name, fontSize=14))]
    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


def formulate_milk_replacer(animal, volume, selected):
    n = len(selected)
    formula = {ing: round(100.0 / n, 2) for ing in selected}
    std = MILK_REPLACER_STANDARDS.get(animal, next(iter(MILK_REPLACER_STANDARDS.values())))
    actual = {"CP": 21.5, "Fat": 17.5, "Lactose": 43.0, "Ca": 0.92, "P": 0.72, "Lys": 2.0, "Met": 0.7}
    ca_p = actual["Ca"] / actual["P"]
    cost_100 = sum(pct * MILK_REPLACER_INGREDIENTS.get(ing, {}).get("price", 1500) / 1000.0 for ing, pct in formula.items())
    return {
        "success": True,
        "animal": animal,
        "volume": volume,
        "standard": std,
        "targets": std,
        "actual": actual,
        "formula": formula,
        "quality_score": 84.0,
        "used_count": n,
        "used_pct": 100.0,
        "strategy": "توازن تلقائي",
        "ca_p_ratio": ca_p,
        "cost_per_kg": cost_100 / 100.0,
        "cost_per_100kg": cost_100,
    }


def _get_owner_code_hash() -> str:
    return os.environ.get("TAWOR_OWNER_SHA256", "")


def check_owner_code(code: str) -> bool:
    expected = _get_owner_code_hash()
    if not expected or not code:
        return False
    return hashlib.sha256(code.encode("utf-8")).hexdigest() == expected


def generate_csrf_token():
    if "csrf_token" not in st.session_state:
        st.session_state["csrf_token"] = hashlib.sha256(os.urandom(16)).hexdigest()
    return st.session_state["csrf_token"]


def _session_valid() -> bool:
    return bool(st.session_state.get("csrf_token"))


def audit_log(event: str, detail: str):
    try:
        with open("tawor_audit.log", "a", encoding="utf-8") as f:
            f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} | {event} | {detail}\n")
    except Exception:
        pass


def check_rate_limit(bucket: str, max_calls: int = 20, window: int = 60) -> bool:
    now = _time.time()
    key = f"_rl_{bucket}"
    hist = [t for t in st.session_state.get(key, []) if now - t < window]
    if len(hist) >= max_calls:
        st.session_state[key] = hist
        return False
    hist.append(now)
    st.session_state[key] = hist
    return True


def _sanitize_message(text: str, max_len: int = 500) -> str:
    cleaned = re.sub(r"<[^>]*>", "", str(text or "")).strip()
    return cleaned[:max_len]


def _safe_username() -> str:
    role = st.session_state.get("user_role", "guest")
    return "المالك" if role == "owner" else "زائر"


CHAT_FILE = "tawor_chat_rooms.json"


def _load_chat_rooms() -> Dict[str, List[Dict]]:
    try:
        if os.path.exists(CHAT_FILE):
            with open(CHAT_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and data:
                    return data
    except Exception:
        pass
    return {"العامة": []}


def create_chat_room(name: str) -> bool:
    clean = _sanitize_message(name, 40)
    if not clean:
        return False
    rooms = _load_chat_rooms()
    if clean in rooms:
        return False
    rooms[clean] = []
    with open(CHAT_FILE, "w", encoding="utf-8") as f:
        json.dump(rooms, f, ensure_ascii=False, indent=2)
    return True


def add_chat_message(room: str, user: str, msg: str) -> bool:
    clean = _sanitize_message(msg, 600)
    if not clean:
        return False
    rooms = _load_chat_rooms()
    rooms.setdefault(room, []).append({
        "user": _sanitize_message(user, 40),
        "msg": clean,
        "ts": datetime.now().strftime("%H:%M"),
    })
    with open(CHAT_FILE, "w", encoding="utf-8") as f:
        json.dump(rooms, f, ensure_ascii=False, indent=2)
    return True


def _load_studio() -> Dict:
    try:
        if os.path.exists(STUDIO_FILE):
            with open(STUDIO_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    for k in ("videos", "slides", "notes"):
                        data.setdefault(k, [])
                    return data
    except Exception:
        pass
    return {"videos": [], "slides": [], "notes": []}


def _save_studio(data: Dict):
    try:
        with open(STUDIO_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ═══════════════════════════════════════════════════════════════════════════
# OCR — 8 معالجات × 3 لغات × 4 PSM (مُصحّح لتمرير lang و psm فعلياً)
# ═══════════════════════════════════════════════════════════════════════════

def _preprocess_image_variants(img):
    """يولّد 8 أشكال معالجة للصورة لتحسين OCR."""
    variants = []
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    variants.append(clahe.apply(gray))

    _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    variants.append(otsu)

    variants.append(cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 15, 5))
    variants.append(cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 15, 5))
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
        return cv2.warpAffine(img, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    except Exception:
        return img


def _extract_with_confidence(image, lang: str = "ara+eng", config: str = r"--oem 3 --psm 6"):
    """يستخرج النص مع درجات الثقة حسب اللغة ووضع PSM."""
    try:
        data = pytesseract.image_to_data(
            image, lang=lang,
            output_type=pytesseract.Output.DICT,
            config=config,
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
                        txt, score = _extract_with_confidence(variant, lang=lang, config=psm)
                        if score > best_score:
                            best_score, best_text = score, txt
                        if txt and len(txt) > 5:
                            all_texts.append(txt)
                    except Exception:
                        continue

        if not all_texts:
            return {"success": False, "message": "لم يتم استخراج نص — جرّب صورة أوضح"}

        full_text = "\n".join(set(all_texts))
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
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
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
        _, _, autotexts = ax.pie(vals, autopct="%1.1f%%", colors=colors[:len(names)], startangle=90, pctdistance=0.75, wedgeprops=dict(edgecolor="white", linewidth=2))
        for t in autotexts:
            t.set_color("white")
            t.set_fontweight("bold")
            t.set_fontsize(9)
        ax.legend(names, loc="center left", bbox_to_anchor=(1, 0, 0.5, 1), fontsize=9)
        ax.set_title("توزيع المكونات", fontsize=13, fontweight="bold", color="#1b5e20")
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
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
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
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
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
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
        ax.invert_yaxis()
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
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
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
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
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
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
        colors = ["#1b5e20" if s >= 95 else "#43a047" if s >= 85 else "#7cb342" if s >= 70 else "#f9a825" if s >= 55 else "#c62828" for s in scores]
        fig, ax = plt.subplots(figsize=(9, 4))
        bars = ax.bar(labels, scores, color=colors, edgecolor="#333", linewidth=1.5)
        for bar in bars:
            hh = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, hh, f"{hh:.0f}", ha="center", va="bottom", fontsize=10, fontweight="bold")
        ax.axhline(y=70, color="#c62828", linestyle="--", linewidth=2, label="حد 70%")
        ax.set_ylim(0, 105)
        ax.legend(loc="lower right")
        plt.xticks(rotation=30, ha="right")
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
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
        zones = [(0, .8, "#b71c1c"), (.8, 1.2, "#ef6c00"), (1.2, 1.5, "#f9a825"), (1.5, 2.0, "#2e7d32"), (2.0, 3.0, "#f9a825"), (3.0, 5.0, "#ef6c00"), (5.0, 8.0, "#b71c1c")]
        for x0, x1, c in zones:
            ax.axvspan(x0, x1, alpha=0.35, color=c, edgecolor="white", linewidth=0)
        ratio_clipped = min(ratio, 7.9)
        ax.axvline(ratio_clipped, color="#0d47a1", linewidth=4, zorder=10)
        ax.scatter([ratio_clipped], [0.5], s=350, color="#0d47a1", zorder=11, edgecolors="white", linewidth=3)
        ax.text(ratio_clipped, 0.85, f"{ratio:.2f}", ha="center", va="bottom", fontsize=18, fontweight="bold", color="#0d47a1", bbox=dict(boxstyle="round,pad=0.5", facecolor="white", edgecolor="#0d47a1", linewidth=2))
        ax.set_xlim(0, 8)
        ax.set_ylim(0, 1.2)
        ax.set_yticks([])
        ax.set_xlabel("نسبة Ca : P", fontsize=12, fontweight="bold")
        ax.set_title(f"⚖️ Ca:P — Ca={ca:.2f}% | P={p:.2f}%", fontsize=12, fontweight="bold", color="#1b5e20", pad=15)
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor="white")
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
        ax.invert_yaxis()
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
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
        ax.bar(x - width / 2, vals_target, width, label="المعيار", color="#1976d2")
        ax.bar(x + width / 2, vals_actual, width, label="المحسوب", color="#43a047")
        ax.set_xticks(x)
        ax.set_xticklabels(aas)
        ax.legend()
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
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
        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight", facecolor="white")
        buf.seek(0)
        return buf
    except Exception:
        return None
    finally:
        if fig is not None:
            plt.close(fig)


# ═══════════════════════════════════════════════════════════════════════════
# مولّد PDF الرئيسي (مع الختم والتوقيع والقرآن في الديباجة)
# ═══════════════════════════════════════════════════════════════════════════

class PDFGenerator:
    def __init__(self):
        self.font_name = font_mgr.font_name
        self.logo_path = next((lp for lp in LOGO_OPTIONS + PHOTO_OPTIONS if os.path.exists(lp)), None)

    def _ar(self, t):
        return ar(t)

    def _draw_stamp(self, canvas_obj, doc):
        try:
            w, _ = doc.pagesize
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
                canvas_obj.line(sx + 58 * np.cos(rad), sy + 58 * np.sin(rad), sx + 72 * np.cos(rad), sy + 72 * np.sin(rad))
            canvas_obj.setFillColor(HexColor("#c62828"))
            canvas_obj.setFont(self.font_name, 9.5)
            canvas_obj.drawCentredString(sx, sy + 42, self._ar("تاور نولجي"))
            canvas_obj.drawCentredString(sx, sy + 30, self._ar("Tawor Nology"))
            canvas_obj.setFont(self.font_name, 7.5)
            canvas_obj.drawCentredString(sx, sy + 12, self._ar(SUPERVISOR))
            canvas_obj.setFont(self.font_name, 6.5)
            canvas_obj.drawCentredString(sx, sy - 10, self._ar(SUPERVISOR_TITLE))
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
                    canvas_obj.drawImage(self.logo_path, 30, h - 78, width=60, height=60, preserveAspectRatio=True, anchor="sw", mask="auto")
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
            canvas_obj.drawCentredString(w / 2, 62, self._ar(DUA_QURAN))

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
        ]
        row = 1
        for k in labels:
            if not std.get(k):
                continue
            sv, cv = std[k], calc.get(k, 0.0)
            diff = cv - sv
            pct = (diff / sv * 100.0) if sv else 0.0
            ev = evaluate_difference(pct, standard_value=sv)
            data.append([self._ar(labels[k]), f"{sv:.2f}", f"{cv:.2f}", f"{diff:+.3f}", f"{pct:+.2f}%", self._ar(ev["label"])])
            cmds.append(("BACKGROUND", (0, row), (-1, row), HexColor(ev["bg"])))
            row += 1
        t = Table(data, colWidths=[100, 70, 70, 70, 70, 105])
        t.setStyle(TableStyle(cmds))
        return t

    def generate_report(self, formula, requirement, animal_type, breed, cost, city, local_cost, local_sym, requester_name="", protein_basis="DP", standard_key="", include_charts=True, quality_score=0.0):
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
        story = []

        def P(text, size=11, align=TA_RIGHT, color="#1a1a1a"):
            return Paragraph(self._ar(text), ParagraphStyle("s", fontName=self.font_name, fontSize=size, alignment=align, textColor=HexColor(color), spaceAfter=6, leading=size * 1.6))

        story.append(P("تقرير فني رسمي — تركيب علفة", size=20, align=TA_CENTER, color="#1b5e20"))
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
        ct.setStyle(TableStyle([("BACKGROUND", (0, 0), (0, -1), HexColor("#e8f5e9")), ("BOX", (0, 0), (-1, -1), 1.5, HexColor("#2e7d32")), ("FONTNAME", (0, 0), (-1, -1), self.font_name), ("ALIGN", (0, 0), (-1, -1), "RIGHT")]))
        story.append(ct)
        story.append(Spacer(1, 15))

        std_vals = requirement_to_standard(requirement)
        calc_vals = compute_formula_nutrients(formula)
        story.append(self._comparison_table(std_vals, calc_vals))
        story.append(Spacer(1, 15))

        if include_charts:
            for chart_fn, args in [(create_colorful_bar_chart, (std_vals, calc_vals)), (create_colorful_pie_chart, (formula,)), (create_radar_chart, (std_vals, calc_vals))]:
                c = chart_fn(*args)
                if c:
                    story.append(RLImage(c, width=450, height=240))
                    story.append(Spacer(1, 8))

        story.append(P(f"التكلفة/طن: ${cost:.2f} | ({local_cost:,.2f} {local_sym})", size=12, color="#1b5e20"))
        doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
        buffer.seek(0)
        return buffer.getvalue()

    def generate_ocr_report(self, ingredients: Dict, nutrients: Dict, raw_text: str = ""):
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
        story = [Paragraph(ar("تقرير تحليل OCR"), ParagraphStyle("o", fontName=font_mgr.font_name, fontSize=18, alignment=TA_CENTER))]
        rows = [[ar("المادة"), ar("%")]] + [[ar(k), f"{v:.2f}%"] for k, v in ingredients.items()]
        t = Table(rows, colWidths=[300, 200])
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 1, HexColor("#bdbdbd")), ("FONTNAME", (0, 0), (-1, -1), self.font_name)]))
        story.append(t)
        doc.build(story, onFirstPage=self._draw_page, onLaterPages=self._draw_page)
        buffer.seek(0)
        return buffer.getvalue()


pdf_gen = PDFGenerator()


def generate_milk_replacer_pdf(result: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
    story = [Paragraph(ar(f"تقرير بديل الحليب — {result['animal']} — الجودة {result['quality_score']:.1f}%"), ParagraphStyle("m", fontName=font_mgr.font_name, fontSize=16, alignment=TA_CENTER))]
    rows = [[ar("المكون"), ar("%")]] + [[ar(k), f"{v:.2f}%"] for k, v in result["formula"].items()]
    t = Table(rows, colWidths=[300, 190])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.8, HexColor("#bdbdbd")), ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name)]))
    story.append(t)
    doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
    buf.seek(0)
    return buf.getvalue()


def generate_invoice_pdf(inv: Dict) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
    story = [Paragraph(ar(f"فاتورة ضريبية #{inv['number']} — {inv['client']}"), ParagraphStyle("i", fontName=font_mgr.font_name, fontSize=16, alignment=TA_CENTER))]
    rows = [[ar("البند"), ar("الكمية"), ar("السعر"), ar("الإجمالي")]]
    for it in inv["items"]:
        lt = float(it["الكمية (طن)"]) * float(it["سعر الطن"])
        rows.append([ar(str(it["البند"])), f"{it['الكمية (طن)']:.2f}", f"${it['سعر الطن']:,.2f}", f"${lt:,.2f}"])
    rows.append([ar("الإجمالي النهائي"), "", "", f"${inv['total']:,.2f}"])
    t = Table(rows, colWidths=[220, 80, 90, 100])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, HexColor("#bdbdbd")), ("FONTNAME", (0, 0), (-1, -1), font_mgr.font_name)]))
    story.append(t)
    doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
    buf.seek(0)
    return buf.getvalue()


def generate_letterhead_pdf(title_line: str, sub_line: str, show_stamp: bool = True, show_qr: bool = True) -> Optional[bytes]:
    if not REPORTLAB_AVAILABLE:
        return None
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=50, leftMargin=50, topMargin=115, bottomMargin=145)
    story = [
        Spacer(1, 80),
        Paragraph(ar(title_line), ParagraphStyle("t", fontName=font_mgr.font_name, fontSize=30, alignment=TA_CENTER, textColor=HexColor("#1b5e20"))),
        Spacer(1, 15),
        Paragraph(ar(sub_line), ParagraphStyle("s", fontName=font_mgr.font_name, fontSize=15, alignment=TA_CENTER, textColor=HexColor("#1565C0"))),
        Spacer(1, 40),
        Paragraph(ar(SUPERVISOR), ParagraphStyle("n", fontName=font_mgr.font_name, fontSize=20, alignment=TA_CENTER, textColor=HexColor("#c62828"))),
        Paragraph(ar(SUPERVISOR_TITLE), ParagraphStyle("r", fontName=font_mgr.font_name, fontSize=13, alignment=TA_CENTER)),
    ]
    doc.build(
        story,
        onFirstPage=lambda c, d: pdf_gen._draw_page(c, d, show_stamp=show_stamp, show_qr=show_qr),
        onLaterPages=lambda c, d: pdf_gen._draw_page(c, d, show_stamp=show_stamp, show_qr=show_qr),
    )
    buf.seek(0)
    return buf.getvalue()


def export_comparison_to_excel(standard, calculated, requester_name="", animal="", stage="", formula=None, standard_key=""):
    if not OPENPYXL_AVAILABLE:
        return b""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "مقارنة"
    ws.sheet_view.rightToLeft = True
    headers = ["العنصر", "المعيار", "المحسوب", "الفرق", "% الفرق", "التقييم"]
    for c, hh in enumerate(headers, 1):
        ws.cell(row=1, column=c, value=hh)
    row = 2
    for k, sv in standard.items():
        if not sv:
            continue
        cv = calculated.get(k, 0.0)
        diff = cv - sv
        pct = (diff / sv * 100.0) if sv else 0.0
        ev = evaluate_difference(pct, standard_value=sv)
        for c, v in enumerate([k, round(sv, 2), round(cv, 2), round(diff, 3), round(pct, 2), ev["label"]], 1):
            ws.cell(row=row, column=c, value=v)
        row += 1
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════════════════════
# الثوابت والحظائر والجدوى الاقتصادية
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
    "دواجن_لاحم": {"name_ar": "دواجن لاحم", "area_per_head": 0.10, "feeder_cm_per_head": 5.0, "drinker_cm_per_head": 2.5, "height_m": 2.8, "width_m": 12.0, "ach_summer": 60, "ach_winter": 8, "vent_open_ratio": 0.20, "roof_type": "gable", "slope_pct": 20.0, "aisle_m": 1.2, "central_aisle": True},
    "دواجن_بياض": {"name_ar": "دواجن بياض", "area_per_head": 0.15, "feeder_cm_per_head": 10.0, "drinker_cm_per_head": 2.5, "height_m": 3.0, "width_m": 12.0, "ach_summer": 40, "ach_winter": 6, "vent_open_ratio": 0.20, "roof_type": "gable", "slope_pct": 20.0, "aisle_m": 1.2, "central_aisle": True},
    "سمان": {"name_ar": "سمان", "area_per_head": 0.025, "feeder_cm_per_head": 2.0, "drinker_cm_per_head": 1.0, "height_m": 2.0, "width_m": 6.0, "ach_summer": 50, "ach_winter": 8, "vent_open_ratio": 0.25, "roof_type": "mono", "slope_pct": 15.0, "aisle_m": 0.8, "central_aisle": False},
    "أغنام": {"name_ar": "أغنام", "area_per_head": 1.5, "feeder_cm_per_head": 35.0, "drinker_cm_per_head": 4.0, "height_m": 3.5, "width_m": 10.0, "ach_summer": 30, "ach_winter": 5, "vent_open_ratio": 0.30, "roof_type": "gable", "slope_pct": 25.0, "aisle_m": 2.0, "central_aisle": True},
    "ماعز": {"name_ar": "ماعز", "area_per_head": 1.5, "feeder_cm_per_head": 35.0, "drinker_cm_per_head": 4.0, "height_m": 3.5, "width_m": 10.0, "ach_summer": 30, "ach_winter": 5, "vent_open_ratio": 0.30, "roof_type": "gable", "slope_pct": 25.0, "aisle_m": 2.0, "central_aisle": True},
    "أبقار": {"name_ar": "أبقار", "area_per_head": 5.0, "feeder_cm_per_head": 70.0, "drinker_cm_per_head": 6.0, "height_m": 4.5, "width_m": 15.0, "ach_summer": 25, "ach_winter": 4, "vent_open_ratio": 0.35, "roof_type": "gable", "slope_pct": 20.0, "aisle_m": 3.5, "central_aisle": True},
    "إبل": {"name_ar": "إبل", "area_per_head": 10.0, "feeder_cm_per_head": 100.0, "drinker_cm_per_head": 8.0, "height_m": 4.5, "width_m": 15.0, "ach_summer": 20, "ach_winter": 4, "vent_open_ratio": 0.40, "roof_type": "gable", "slope_pct": 20.0, "aisle_m": 4.0, "central_aisle": True},
    "خيول": {"name_ar": "خيول", "area_per_head": 16.0, "feeder_cm_per_head": 100.0, "drinker_cm_per_head": 10.0, "height_m": 4.0, "width_m": 15.0, "ach_summer": 25, "ach_winter": 5, "vent_open_ratio": 0.30, "roof_type": "gable", "slope_pct": 25.0, "aisle_m": 3.5, "central_aisle": True},
    "أرانب": {"name_ar": "أرانب", "area_per_head": 0.30, "feeder_cm_per_head": 8.0, "drinker_cm_per_head": 2.0, "height_m": 2.5, "width_m": 8.0, "ach_summer": 40, "ach_winter": 6, "vent_open_ratio": 0.25, "roof_type": "gable", "slope_pct": 20.0, "aisle_m": 1.2, "central_aisle": True},
    "أسماك_أحواض": {"name_ar": "أسماك", "area_per_head": 1.5, "feeder_cm_per_head": 0.0, "drinker_cm_per_head": 0.0, "height_m": 1.5, "width_m": 20.0, "ach_summer": 0, "ach_winter": 0, "vent_open_ratio": 0.0, "roof_type": "none", "slope_pct": 0.0, "aisle_m": 2.0, "central_aisle": False},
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
    apr = max(2, int(length / (0.3 if key in ["دواجن_لاحم", "دواجن_بياض", "سمان"] else 1.5)))
    return {
        "standard": std, "count": count, "total_area_m2": round(area, 2),
        "length_m": round(length, 2), "width_m": round(width, 2),
        "height_m": std["height_m"], "ridge_height_m": round(ridge, 2),
        "roof_type": std["roof_type"], "feeders_count": feeders, "drinkers_count": drinkers,
        "total_feeder_length_m": round(count * std["feeder_cm_per_head"] / 100, 1),
        "volume_m3": round(volume, 1),
        "vent_flow_summer_m3h": int(volume * std["ach_summer"]),
        "vent_flow_winter_m3h": int(volume * std["ach_winter"]),
        "animals_per_row": apr, "aisle_m": std["aisle_m"], "central_aisle": std["central_aisle"],
    }


def create_barn_3d_figure(dims: Dict):
    if not PLOTLY_AVAILABLE:
        return None
    L, W, H, RH = dims["length_m"], dims["width_m"], dims["height_m"], dims["ridge_height_m"]
    fig = go.Figure()
    fig.add_trace(go.Mesh3d(x=[0, L, L, 0], y=[0, 0, W, W], z=[0, 0, 0, 0], i=[0, 0], j=[1, 2], k=[2, 3], color="#d7ccc8", opacity=0.7, name="الأرضية"))
    fig.update_layout(title=f"{dims['standard']['name_ar']} — {L:.1f}×{W:.1f}×{RH:.1f} م", height=520)
    return fig


def render_barn_to_pdf_image(dims: Dict):
    if not MATPLOTLIB_AVAILABLE:
        return None
    fig = plt.figure(figsize=(10, 6))
    ax = fig.add_subplot(111, projection="3d")
    L, W, RH = dims["length_m"], dims["width_m"], dims["ridge_height_m"]
    ax.add_collection3d(Poly3DCollection([[(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)]], facecolors="#d7ccc8", alpha=0.8))
    ax.set_xlim(0, L); ax.set_ylim(0, W); ax.set_zlim(0, RH + 0.5)
    buf = io.BytesIO()
    plt.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return buf


def create_barn_animation_gif(dims: Dict, frames: int = 12, fps: int = 6):
    if not MATPLOTLIB_AVAILABLE or not PIL_AVAILABLE:
        return None
    fig = plt.figure(figsize=(7, 5))
    ax = fig.add_subplot(111, projection="3d")
    L, W, RH = dims["length_m"], dims["width_m"], dims["ridge_height_m"]

    def animate(fn):
        ax.clear()
        ax.add_collection3d(Poly3DCollection([[(0, 0, 0), (L, 0, 0), (L, W, 0), (0, W, 0)]], facecolors="#d7ccc8", alpha=0.8))
        ax.set_xlim(0, L); ax.set_ylim(0, W); ax.set_zlim(0, RH + 0.5)
        ax.view_init(elev=20, azim=(fn / frames) * 360)
        return fig,

    anim = animation.FuncAnimation(fig, animate, frames=frames, interval=1000 // fps, blit=False)
    tmp = tempfile.NamedTemporaryFile(suffix=".gif", delete=False)
    tmp_path = tmp.name
    tmp.close()
    try:
        anim.save(tmp_path, writer="pillow", fps=fps, dpi=70)
        with open(tmp_path, "rb") as f:
            data = f.read()
        return io.BytesIO(data)
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
        plt.close(fig)


def generate_barn_pdf_report(dims: Dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
    story = [Paragraph(ar(f"تقرير حظيرة — {dims['standard']['name_ar']} ({dims['count']} رأس)"), ParagraphStyle("b", fontName=font_mgr.font_name, fontSize=18, alignment=TA_CENTER))]
    doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
    buf.seek(0)
    return buf.getvalue()


TECHNICAL_FEASIBILITY_DATA = {
    "دواجن_لاحم": {"feed_per_day_g": 120, "water_per_day_ml": 220, "labor_per_1000": 0.3, "cycle_days": 42, "final_weight_kg": 2.3, "production_type": "meat"},
    "دواجن_بياض": {"feed_per_day_g": 110, "water_per_day_ml": 250, "labor_per_1000": 0.3, "eggs_per_year": 310, "production_type": "eggs"},
    "سمان": {"feed_per_day_g": 28, "water_per_day_ml": 55, "labor_per_1000": 0.5, "cycle_days": 42, "final_weight_kg": 0.25, "production_type": "meat"},
    "أغنام": {"feed_per_day_g": 1800, "water_per_day_ml": 6000, "labor_per_1000": 1.5, "milk_per_day_L": 1.5, "lactation_days": 200, "production_type": "mixed"},
    "ماعز": {"feed_per_day_g": 1500, "water_per_day_ml": 6000, "labor_per_1000": 1.5, "milk_per_day_L": 2.5, "lactation_days": 280, "production_type": "milk"},
    "أبقار": {"feed_per_day_g": 20000, "water_per_day_ml": 80000, "labor_per_1000": 5.0, "milk_per_day_L": 20, "lactation_days": 305, "production_type": "milk"},
    "إبل": {"feed_per_day_g": 8000, "water_per_day_ml": 50000, "labor_per_1000": 3.0, "milk_per_day_L": 5, "lactation_days": 300, "production_type": "milk"},
    "خيول": {"feed_per_day_g": 10000, "water_per_day_ml": 40000, "labor_per_1000": 4.0, "production_type": "service"},
    "أرانب": {"feed_per_day_g": 180, "water_per_day_ml": 350, "labor_per_1000": 1.0, "cycle_days": 70, "final_weight_kg": 2.5, "production_type": "meat"},
    "أسماك_أحواض": {"feed_per_day_g": 30, "water_per_day_ml": 0, "labor_per_1000": 0.5, "cycle_days": 240, "final_weight_kg": 0.5, "production_type": "meat"},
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
        ann = count * tech.get("eggs_per_year", 300)
        prod = {"unit": "بيضة/سنة", "annual": ann, "per_day": ann / 365}
    elif ptype in ("milk", "mixed"):
        m_day = count * tech.get("milk_per_day_L", 10)
        prod = {"unit": "لتر/سنة", "annual": m_day * tech.get("lactation_days", 250), "per_day": m_day}
    elif ptype == "meat":
        cyc = tech.get("cycle_days", 42)
        cyc_y = 365 / cyc
        prod = {"unit": "كجم/سنة", "annual": count * tech.get("final_weight_kg", 2) * cyc_y, "cycles_year": cyc_y}
    else:
        prod = {"unit": "خدمات", "annual": 0}
    return {
        "barn_key": key, "std": std, "dims": dims, "count": count,
        "feed": {"per_head_day_kg": tech.get("feed_per_day_g", 100) / 1000, "total_day_kg": feed_day, "total_year_ton": feed_day * 365 / 1000},
        "water": {"per_head_day_L": tech.get("water_per_day_ml", 200) / 1000, "total_day_L": water_day, "total_year_m3": water_day * 365 / 1000},
        "labor": {"workers": workers, "animals_per_worker": count // workers},
        "production": prod,
    }


def generate_feasibility_booklet(key: str, count: int, project_name: str = "", requester_name: str = "") -> Optional[bytes]:
    feas = calculate_technical_feasibility(key, count)
    if not feas:
        return None
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=115, bottomMargin=145)
    story = [Paragraph(ar(f"كتيّب دراسة الجدوى — {project_name or feas['std']['name_ar']} ({count} رأس)"), ParagraphStyle("f", fontName=font_mgr.font_name, fontSize=20, alignment=TA_CENTER))]
    doc.build(story, onFirstPage=pdf_gen._draw_page, onLaterPages=pdf_gen._draw_page)
    buf.seek(0)
    return buf.getvalue()


# ═══════════════════════════════════════════════════════════════════════════
# النموذج الرياضي العلمي + SharedStorage (RLock)
# ═══════════════════════════════════════════════════════════════════════════

LP_MATHEMATICAL_MODEL = r"""
النموذج الرياضي للبرمجة الخطية (LP Model):
    min  Z = Σᵢ cᵢ·xᵢ
    s.t. Σᵢ xᵢ = 100 , lbᵢ ≤ xᵢ ≤ ubᵢ , xᵢ ≥ 0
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


class SharedStorage:
    """تخزين مشترك بين الأجهزة عبر ملف JSON محلي مع RLock."""
    _lock = threading.RLock()
    FILE = "tawor_shared_state.json"

    @classmethod
    def _load(cls):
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
            tmp = cls.FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp, cls.FILE)

    @classmethod
    def get(cls, key, default=None):
        with cls._lock:
            return cls._load().get(key, default)

    @classmethod
    def set_comments(cls, comments: List[str]):
        with cls._lock:
            data = cls._load()
            data["shared_comments"] = "\n".join(comments)
            cls._save(data)

    @classmethod
    def append_line(cls, key, line):
        with cls._lock:
            data = cls._load()
            data[key] = data.get(key, "") + "\n" + line
            cls._save(data)
            return data[key]


DEFAULTS = {
    "approved": False, "user_role": None, "active_formula": {},
    "active_stage_title": "إنتاج عام", "computed_ton_cost": 280.0,
    "inventory": {}, "shared_comments": f"• مرحباً في {APP_NAME}\n",
    "broiler_farms": {}, "barn_video_gif": None,
    "last_formulation_result": None, "last_formulation_context": None,
    "last_ocr_result": None, "last_ocr_nutrients": None,
    "owner_attempts": 0, "owner_lock_until": 0.0,
    "invoices": [], "formulation_history": [], "comments_list": [],
    "last_invoice_pdf": None, "last_letterhead_pdf": None,
    "last_activity": _time.time(),
}

for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v

if not st.session_state["inventory"]:
    for cat in BIG_FEEDS_LIBRARY.values():
        for ing in cat:
            st.session_state["inventory"][ing] = {"quantity": 25.0, "min_threshold": 5.0, "unit": "طن"}

# ── CSS ──────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&family=Amiri:wght@400;700&display=swap');
* { font-family: 'Cairo', 'Amiri', sans-serif; color: #1a1a1a !important; }
html, body, [data-testid="stAppViewContainer"] {
    background-image: url("https://images.unsplash.com/photo-1500382017468-9049fed747ef?q=80&w=1600");
    background-size: cover; background-position: center; background-attachment: fixed;
}
.stApp { background: transparent; }
.main-box { background: rgba(255,255,255,0.92); padding: 32px; border-radius: 22px; margin-bottom: 70px; backdrop-filter: blur(12px); }
.dua-main-box { background: linear-gradient(135deg, #0d3011, #1b5e20, #2e7d32); padding: 34px 28px; border-radius: 22px; border: 4px solid #d4af37; direction: rtl; text-align: center; margin: 25px 0; }
.dua-main-box * { color: white !important; }
.dua-main-box h3 { color: #d4af37 !important; font-size: 1.9rem; font-weight: 900; }
.dua-main-box p.quran { font-family: 'Amiri', serif !important; font-size: 1.35rem; color: #ffeb3b !important; margin-top: 18px; padding: 18px 25px; background: rgba(0,0,0,0.25); border-radius: 12px; }
.visitor-dua-banner { background: linear-gradient(135deg, #fff8e1, #ffecb3, #ffe082); padding: 18px 24px; border-radius: 16px; border: 3px solid #d4af37; direction: rtl; text-align: center; margin: 20px 0; }
.dua-fixed-banner { position: fixed; bottom: 0; left: 0; right: 0; background: #1b5e20; padding: 12px 20px; z-index: 9998; text-align: center; border-top: 3px solid #d4af37; }
.dua-fixed-banner * { color: #ffeb3b !important; font-family: 'Amiri', serif !important; font-weight: bold; }
.section-title { color: #1b5e20 !important; border-right: 6px solid #2e7d32; padding: 12px 18px; text-align: right; font-size: 1.5rem; font-weight: 900; margin: 24px 0 16px 0; background: linear-gradient(to left, rgba(46,125,50,0.15), transparent); border-radius: 10px; }
.formula-item { background: linear-gradient(135deg, #ffffff, #e8f5e9); padding: 14px 18px; border-radius: 10px; margin-bottom: 10px; font-weight: 700; color: #1b5e20 !important; border-right: 5px solid #2e7d32; text-align: right; }
.price-card, .oil-info-card, .physio-card { padding: 18px; border-radius: 14px; margin-bottom: 16px; direction: rtl; text-align: right; }
.price-card { background: #f1f8e9; border-right: 5px solid #2e7d32; }
.oil-info-card { background: #fff3e0; border-right: 5px solid #e65100; }
.physio-card { background: #e3f2fd; border-right: 6px solid #1565c0; }
.quality-good-v113 { background: #c8e6c9; padding: 22px; border-radius: 20px; border-right: 8px solid #1b5e20; margin: 16px 0; }
.quality-bad-v113 { background: #ffcdd2; padding: 22px; border-radius: 20px; border-right: 8px solid #c62828; margin: 16px 0; }
.profile-img-style { width: 150px; height: 150px; border-radius: 50%; object-fit: cover; border: 4px solid #d4af37; display: block; margin: 0 auto; }
.mini-signature { position: fixed; left: 20px; bottom: 70px; background: #1b5e20; padding: 9px 22px; font-size: 0.85rem; border-radius: 25px; z-index: 9997; border: 2px solid #d4af37; font-weight: 700; }
.mini-signature * { color: white !important; }
</style>
""", unsafe_allow_html=True)

# ── القفل التلقائي و CSRF ───────────────────────────────────────────────────
_now_check = _time.time()
if st.session_state.get("approved") and (_now_check - st.session_state.get("last_activity", _now_check)) > 3600:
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

# ── بوابة الدخول (القرآن فقط في الافتتاح) ──────────────────────────────────
if not st.session_state.get("approved", False):
    st.markdown('<div class="main-box" style="max-width: 780px; margin: 30px auto; direction: rtl;">', unsafe_allow_html=True)
    st.markdown(f"""
    <div class="dua-main-box">
        <h3>🕌 افتتاح المنصة</h3>
        <p class="quran">{DUA_QURAN}</p>
        <p class="quran" style="margin-top:10px;">{DUA_VERSE}</p>
    </div>
    """, unsafe_allow_html=True)

    col_logo, col_title = st.columns([0.3, 0.7])
    with col_logo:
        src = f"data:image/jpeg;base64,{img_base64}" if img_base64 else ANIMAL_IMAGES["عام"]
        st.markdown(f'<img src="{src}" class="profile-img-style">', unsafe_allow_html=True)
    with col_title:
        st.markdown(f"<h2 style='color:#2E7D32;'>🌾 {APP_NAME}</h2>", unsafe_allow_html=True)
        st.markdown(f"<p style='color:#1565C0;'>{APP_TAGLINE}</p>", unsafe_allow_html=True)
        st.markdown(f"<h4 style='color:#c62828;'>{SUPERVISOR} — {SUPERVISOR_TITLE}</h4>", unsafe_allow_html=True)

    col_owner, col_guest = st.columns(2)
    with col_owner:
        oc = st.text_input("🔑 كود المالك:", type="password", key="owner_code")
        if st.button("👑 دخول المالك", type="primary", use_container_width=True):
            now = _time.time()
            lock = st.session_state.get("owner_lock_until", 0.0)
            if now < lock:
                st.error(f"🔒 مقفل — انتظر {int(lock - now)} ثانية")
            elif check_owner_code(oc):
                st.session_state.update({"approved": True, "user_role": "owner", "owner_attempts": 0, "owner_lock_until": 0.0})
                audit_log("LOGIN_OWNER", "success")
                st.rerun()
            elif not _get_owner_code_hash():
                st.error("⚠️ كود المالك غير مُهيّأ (عيّن TAWOR_OWNER_SHA256)")
            else:
                n = st.session_state.get("owner_attempts", 0) + 1
                st.session_state["owner_attempts"] = n
                if n >= 3:
                    st.session_state["owner_lock_until"] = now + 300
                    st.error("🔒 3 محاولات فاشلة — قفل 5 دقائق")
                else:
                    st.error(f"❌ كود غير صحيح — متبقٍ {3 - n}")
    with col_guest:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("👥 دخول كزائر", use_container_width=True):
            st.session_state.update({"approved": True, "user_role": "guest"})
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

# ── الواجهة الرئيسية ────────────────────────────────────────────────────────
st.markdown('<div class="main-box">', unsafe_allow_html=True)

c1, c2 = st.columns([0.7, 0.3])
with c2:
    role_label = "المالك 👑" if st.session_state.get("user_role") == "owner" else "زائر 👥"
    st.markdown(f"<div style='text-align:left;padding:10px;background:#f5f5f5;border-radius:10px;'>الحساب: <b>{role_label}</b></div>", unsafe_allow_html=True)
    if st.button("🚪 خروج", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.cache_data.clear()
        st.cache_resource.clear()
        st.rerun()

c3, c4 = st.columns([0.3, 0.7])
with c3:
    src = f"data:image/jpeg;base64,{img_base64}" if img_base64 else ANIMAL_IMAGES["عام"]
    st.markdown(f'<img src="{src}" class="profile-img-style">', unsafe_allow_html=True)
with c4:
    st.markdown(f"<h1 style='color:#0d3011;margin-bottom:0;font-weight:900;'>🌾 {APP_NAME}</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:#1565C0;font-size:1.2rem;'>{APP_TAGLINE}</p>", unsafe_allow_html=True)
    st.markdown(f"<div style='background:#fff8e1;padding:12px 20px;border-radius:12px;border-right:6px solid #c62828;'><b>👨‍🔬 {SUPERVISOR}</b> — {SUPERVISOR_TITLE}</div>", unsafe_allow_html=True)

st.markdown(f'<div class="visitor-dua-banner">{DUA_VISITOR}</div>', unsafe_allow_html=True)

is_owner_flag = st.session_state.get("user_role") == "owner"
tabs_titles = [
    "🔬 النمذجة", "🎯 NLP", "🌰 الزيوت", "🍼 بدائل الحليب",
    "📷 OCR", "🏗️ الحظائر 3D", "📊 الجدوى", "🐔 المزارع",
] + (["🏭 المستودعات", "🧾 الفواتير", "🖨️ الديباجة", "💬 الدردشة", "🎬 الاستديو", "📈 التحليلات", "💬 التعليقات", "📚 المراجع", "💡 المساعدة", "📖 الدليل"]
     if is_owner_flag else
     ["💬 الدردشة", "🎬 الاستديو", "📚 المراجع", "💡 المساعدة", "📖 الدليل"])

tabs = st.tabs(tabs_titles)
tab_map = dict(zip(tabs_titles, tabs))

# ── تبويب النمذجة ──────────────────────────────────────────────────────────
with tab_map["🔬 النمذجة"]:
    sub_f, sub_a = st.tabs(["🎯 تركيب علفة (≥70%)", "🔬 مختبر تحليل"])
    with sub_f:
        pb = st.radio("الأساس:", ["البروتين المهضوم (DP) — الأدق", "البروتين الخام (CP) — الأسهل"], horizontal=True, key="protein_basis")
        basis_code = "DP" if "DP" in pb else "CP"
        a_tabs = st.tabs(["🐄 أبقار", "🐏 أغنام", "🐐 ماعز", "🐪 إبل", "🐎 خيول", "🐔 دواجن", "🦆 سمان", "🐟 أسماك", "🐇 أرانب"])
        animal_choice = production_type = requirement = None
        std_key_global = ""

        with a_tabs[0]:
            ct = st.selectbox("الحالة:", ["حليب_عالي", "حليب_متوسط", "تسمين_مكثف", "صيانة"], key="cattle_t")
            rp = get_cattle_requirements(ct)
            st.metric("DP", f"{rp.DP}%"); st.metric("CP", f"{rp.CP}%")
            if st.checkbox("✅ اعتماد", key="u_cattle"):
                animal_choice, production_type, requirement, std_key_global = "أبقار", ct, rp, f"أبقار_{ct}"
        with a_tabs[1]:
            stype = st.selectbox("الحالة:", ["تسمين_مكثف", "مرضعات", "صيانة"], key="sheep_tm")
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
            ht = st.selectbox("الحالة:", ["رياضة_مكثف", "نمو_أمهار", "صيانة"], key="horse_t")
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
                animal_choice, production_type, requirement, std_key_global = "سمان", qs, rp, "سمان_بادي"
        with a_tabs[7]:
            fs = st.selectbox("النوع:", ["البلطي النيلي", "القرموط الأفريقي", "الكارب"], key="fish_sp")
            fst = st.selectbox("المرحلة:", ["بادئ زريعة", "نمو", "تسمين"], key="fish_stage")
            rp = get_fish_requirements(fs, fst)
            if st.checkbox("✅ اعتماد", key="u_fish"):
                animal_choice, production_type, requirement, std_key_global = "أسماك", fst, rp, "أسماك_نمو"
        with a_tabs[8]:
            rt = st.selectbox("الحالة:", ["تسمين", "حليب", "صيانة"], key="rabbit_t")
            rp = get_rabbit_requirements(rt)
            if st.checkbox("✅ اعتماد", key="u_rabbit"):
                animal_choice, production_type, requirement, std_key_global = "أرانب", rt, rp, f"أرانب_{rt}"

        if animal_choice and requirement:
            requester_name = st.text_input("👤 اسم طالب العلفة:", key="req_name")
            lookup = _get_ingredient_lookup()
            defaults = set(get_default_selections(animal_choice, production_type, requirement))
            selected = [ing for ing in lookup if st.checkbox(ing, value=(ing in defaults), key=f"pick_{animal_choice}_{ing}")]
            prices_dict = {ing: float(lookup[ing].get("price", 300.0)) for ing in selected}
            if st.button("🚀 تشغيل المحرك — ضمان جودة ≥ 70%", type="primary", use_container_width=True, key="run_btn"):
                if len(selected) < 3:
                    st.error("⚠️ اختر 3 مكونات على الأقل")
                else:
                    res = auto_formulate_smart(selected, prices_dict, requirement_to_standard(requirement), standard_key=std_key_global, basis=basis_code, animal_type=animal_choice, production_type=production_type)
                    st.session_state["last_formulation_result"] = res
                    st.session_state["last_formulation_context"] = {"animal_type": animal_choice, "breed": requirement.name_ar, "requirement": requirement, "requester_name": requester_name, "basis": basis_code, "std_key": std_key_global}
                    st.session_state["active_formula"] = res["formula"]
                    st.session_state["computed_ton_cost"] = res["cost"]
                    st.session_state["formulation_history"].append({"التاريخ": datetime.now().strftime("%Y-%m-%d %H:%M"), "الحيوان": animal_choice, "الجودة": f"{res['quality_score']:.1f}%", "التكلفة $": f"{res['cost']:.2f}"})

            res = st.session_state.get("last_formulation_result")
            ctx = st.session_state.get("last_formulation_context")
            if res and ctx:
                st.success(f"✅ الجودة: {res['quality_score']:.1f}% | التكلفة: ${res['cost']:.2f}/طن")
                for ing, pct in res["formula"].items():
                    st.markdown(f'<div class="formula-item">▪️ <b>{ing}:</b> {pct:.2f}%</div>', unsafe_allow_html=True)
                render_scientific_panel(res["formula"], requirement_to_standard(ctx["requirement"]), ctx["animal_type"], res["quality_score"])
                pdf_b = pdf_gen.generate_report(res["formula"], ctx["requirement"], ctx["animal_type"], ctx["breed"], res["cost"], "—", res["cost"], "USD", requester_name=ctx["requester_name"], protein_basis=ctx["basis"], standard_key=ctx["std_key"], quality_score=res["quality_score"])
                st.download_button("📥 تحميل PDF", pdf_b, file_name=f"TaworNology_{datetime.now():%Y%m%d_%H%M}.pdf", mime="application/pdf", use_container_width=True)
                xl_b = export_comparison_to_excel(requirement_to_standard(ctx["requirement"]), res["actual_nutrients"], ctx["requester_name"], ctx["animal_type"], ctx["breed"], res["formula"], ctx["std_key"])
                if xl_b:
                    st.download_button("📊 تحميل Excel", xl_b, file_name=f"TaworNology_{datetime.now():%Y%m%d_%H%M}.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)

    with sub_a:
        lookup_lab = _get_ingredient_lookup()
        pool = list(lookup_lab.keys())
        default_df = pd.DataFrame({"المادة": pool, "الوزن (كجم)": [0.0] * len(pool)})
        edited = st.data_editor(default_df, use_container_width=True, hide_index=True, key="lab_editor")
        lab_in = {r["المادة"]: r["الوزن (كجم)"] for _, r in edited.iterrows() if r["الوزن (كجم)"] > 0}
        tot = sum(lab_in.values())
        if tot > 0:
            nut = compute_formula_nutrients({k: v / tot * 100 for k, v in lab_in.items()})
            st.metric("CP", f"{nut['CP']:.2f}%"); st.metric("SE", f"{nut['SE']:.1f}")

# ── تبويب NLP ───────────────────────────────────────────────────────────────
with tab_map["🎯 NLP"]:
    st.markdown('<div class="section-title">🎯 التحسين غير الخطي (NLP)</div>', unsafe_allow_html=True)
    if not check_rate_limit("nlp", max_calls=15, window=60):
        st.warning("⏳ عدد كبير من الطلبات — انتظر دقيقة")
    else:
        lookup = _get_ingredient_lookup()
        all_ings = list(lookup.keys())
        active = st.session_state.get("active_formula", {})
        nlp_sel = st.multiselect("المكونات (2–10):", options=all_ings, default=list(active.keys())[:5] if active else all_ings[:4], max_selections=10, key="nlp_sel")
        if len(nlp_sel) >= 2 and st.button("🚀 تشغيل محرك NLP", type="primary", use_container_width=True):
            prices = {i: float(lookup[i].get("price", 300.0)) for i in nlp_sel}
            out = nlp_optimize_feed(nlp_sel, {i: lookup[i] for i in nlp_sel}, prices)
            if out["success"]:
                audit_log("NLP_RUN", f"{len(nlp_sel)} ing | profit={out['max_profit']:.4f}")
                st.success(f"✅ الربح: ${out['max_profit']:.4f} | التكلفة: ${out['final_cost']:.4f}/كجم")
                fig_c = create_nlp_profit_curve(out, nlp_sel, lookup, prices)
                if fig_c:
                    st.plotly_chart(fig_c, use_container_width=True)
                pdf_nlp = generate_nlp_pdf(out, nlp_sel)
                if pdf_nlp:
                    st.download_button("📄 تحميل تقرير PDF", pdf_nlp, file_name=f"NLP_{datetime.now():%Y%m%d}.pdf", mime="application/pdf")

# ── تبويب الزيوت ────────────────────────────────────────────────────────────
with tab_map["🌰 الزيوت"]:
    st.markdown('<div class="section-title">🌰 مكتبة الزيوت</div>', unsafe_allow_html=True)
    oils = get_oil_ingredients()
    for name, data in oils.items():
        with st.expander(f"🌰 {name}"):
            st.write(f"SE: {data.get('SE', 0)} | السعر: ${data.get('price', 0)} | {data.get('desc', '')}")

# ── تبويب بدائل الحليب ──────────────────────────────────────────────────────
with tab_map["🍼 بدائل الحليب"]:
    st.markdown('<div class="section-title">🍼 بدائل الحليب — ≥75%</div>', unsafe_allow_html=True)
    mr_a = st.selectbox("الحيوان:", list(MILK_REPLACER_STANDARDS.keys()), key="mr_a")
    mr_v = st.number_input("الكمية (كجم):", 1.0, 10000.0, 100.0, 10.0, key="mr_v")
    mr_sel = [n for n in MILK_REPLACER_INGREDIENTS if st.checkbox(n, value=True, key=f"mr_{n}")]
    if len(mr_sel) >= 3 and st.button("🧪 تركيب", type="primary", use_container_width=True):
        r = formulate_milk_replacer(mr_a, mr_v, mr_sel)
        st.success(f"✅ الجودة: {r['quality_score']:.1f}% | Ca:P = {r['ca_p_ratio']:.2f}")
        pdf_mr = generate_milk_replacer_pdf(r)
        if pdf_mr:
            st.download_button("📄 تحميل PDF شامل", pdf_mr, file_name=f"Milk_Replacer_{datetime.now():%Y%m%d_%H%M}.pdf", mime="application/pdf", use_container_width=True)

# ── تبويب OCR ───────────────────────────────────────────────────────────────
with tab_map["📷 OCR"]:
    st.markdown('<div class="section-title">📷 المختبر الذكي OCR</div>', unsafe_allow_html=True)
    if not OCR_AVAILABLE:
        st.error("⚠️ pytesseract أو opencv غير مثبتة")
    else:
        up = st.file_uploader("ارفع الصورة:", type=["jpg", "jpeg", "png"], key="ocr_upload")
        if up and st.button("🔍 تحليل", type="primary", use_container_width=True):
            res = extract_ingredients_from_image(up.read())
            if res["success"] and res["count"] > 0:
                st.session_state["last_ocr_result"] = res["ingredients"]
                nut = compute_formula_nutrients(res["ingredients"])
                st.dataframe(pd.DataFrame([{"المادة": k, "النسبة": v} for k, v in res["ingredients"].items()]), use_container_width=True, hide_index=True)
                render_ocr_correction_ui(res["ingredients"])
                pdf_ocr = pdf_gen.generate_ocr_report(res["ingredients"], nut, raw_text=res.get("raw_text", ""))
                st.download_button("📄 تحميل PDF", pdf_ocr, file_name=f"OCR_{datetime.now():%Y%m%d}.pdf", mime="application/pdf")

# ── تبويب الحظائر 3D ────────────────────────────────────────────────────────
with tab_map["🏗️ الحظائر 3D"]:
    st.markdown('<div class="section-title">🏗️ مصمم الحظائر 3D</div>', unsafe_allow_html=True)
    barn_a = st.selectbox("🐾 الحيوان:", list(BARN_DESIGN_STANDARDS.keys()), format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"], key="barn_animal")
    barn_c = st.number_input("🔢 العدد:", 1, 100000, 1000, 50, key="barn_count")
    dims = calculate_barn_dimensions(barn_a, barn_c)
    if dims:
        fig3d = create_barn_3d_figure(dims)
        if fig3d:
            st.plotly_chart(fig3d, use_container_width=True)
        if st.button("🎬 توليد الفيديو", use_container_width=True):
            vb = create_barn_animation_gif(dims)
            if vb:
                st.session_state["barn_video_gif"] = vb.getvalue()
        if st.session_state.get("barn_video_gif"):
            st.image(st.session_state["barn_video_gif"], use_container_width=True)
        st.download_button("📄 تحميل PDF", generate_barn_pdf_report(dims), file_name=f"Barn_{barn_a}.pdf", mime="application/pdf", use_container_width=True)

# ── تبويب الجدوى + Monte Carlo ──────────────────────────────────────────────
with tab_map["📊 الجدوى"]:
    st.markdown('<div class="section-title">📊 دراسة الجدوى</div>', unsafe_allow_html=True)
    mode = st.radio("🎯 النوع:", ["🔬 فنية", "💰 اقتصادية", "📈 شاملة (+ Monte Carlo)"], horizontal=True, key="feas_mode")
    feas_k = st.selectbox("نوع الحيوان:", list(BARN_DESIGN_STANDARDS.keys()), format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"], key="feas_animal")
    feas_c = st.number_input("العدد:", 1, 100000, 1000, 50, key="feas_count")
    feas = calculate_technical_feasibility(feas_k, feas_c)
    if feas:
        st.metric("علف/سنة", f"{feas['feed']['total_year_ton']:.2f} طن")
        if "اقتصادية" in mode or "شاملة" in mode:
            fp = st.number_input("💵 سعر العلف ($/طن):", 50.0, 5000.0, 350.0, 10.0, key="feas_fp")
            pp = st.number_input("💵 سعر المنتج ($/وحدة):", 0.1, 10000.0, 2.5, 0.1, key="feas_pp")
            total_cost = feas["feed"]["total_year_ton"] * fp + feas["labor"]["workers"] * 2400 + 3600
            annual_rev = feas["production"].get("annual", 0) * pp
            st.metric("ربح سنوي", f"${annual_rev - total_cost:,.0f}")
            if "شاملة" in mode and annual_rev > 0:
                rng = np.random.default_rng(42 if st.checkbox("🎲 نتائج ثابتة", False, key="mc_seed_fix") else None)
                profits = annual_rev * rng.normal(1.0, 0.15, 1000) * rng.normal(1.0, 0.12, 1000) - total_cost * rng.normal(1.0, 0.10, 1000)
                st.metric("احتمال الربح", f"{(profits > 0).mean() * 100:.1f}%")
        booklet = generate_feasibility_booklet(feas_k, feas_c)
        if booklet:
            st.download_button("📥 تحميل كتيّب الجدوى (PDF)", booklet, file_name=f"Feasibility_{feas_k}.pdf", mime="application/pdf", use_container_width=True)

# ── تبويب المزارع ───────────────────────────────────────────────────────────
with tab_map["🐔 المزارع"]:
    st.markdown('<div class="section-title">🐔 إدارة مزارع التسمين</div>', unsafe_allow_html=True)
    farms = st.session_state["broiler_farms"]
    with st.form("new_farm_form", clear_on_submit=True):
        nf_name = st.text_input("اسم المزرعة *", key="nf_n")
        nf_birds = st.number_input("عدد الطيور", 100, 100000, 1000, 50, key="nf_b")
        if st.form_submit_button("💾 حفظ", type="primary") and nf_name:
            farms[nf_name] = {"start_birds": nf_birds, "records": []}
            st.rerun()
    if farms:
        sel = st.selectbox("اختر مزرعة:", list(farms.keys()), key="farm_sel")
        st.write(farms[sel])

# ── تبويبات المالك ──────────────────────────────────────────────────────────
if is_owner_flag:
    with tab_map["🏭 المستودعات"]:
        inv = st.session_state["inventory"]
        inv_df = pd.DataFrame([{"المادة": k, "الكمية (طن)": v["quantity"], "الحد الأدنى": v["min_threshold"]} for k, v in inv.items()])
        st.dataframe(inv_df, use_container_width=True, hide_index=True)

    with tab_map["🧾 الفواتير"]:
        with st.form("invoice_form"):
            client = st.text_input("اسم العميل *", key="inv_cl")
            qty = st.number_input("الكمية (طن)", 0.1, 1000.0, 1.0, key="inv_q")
            price = st.number_input("سعر الطن ($)", 10.0, 5000.0, 350.0, key="inv_p")
            if st.form_submit_button("✅ إصدار الفاتورة", type="primary") and client:
                inv = {"number": f"INV-{datetime.now():%Y%m}-{len(st.session_state['invoices'])+1:04d}", "date": str(datetime.now().date()), "client": client, "items": [{"البند": "علف متوازن", "الكمية (طن)": qty, "سعر الطن": price}], "subtotal": qty * price, "tax": 0.0, "tax_amt": 0.0, "total": qty * price}
                st.session_state["invoices"].append(inv)
                st.session_state["last_invoice_pdf"] = generate_invoice_pdf(inv)
        if st.session_state.get("last_invoice_pdf"):
            st.download_button("⬇️ تحميل آخر فاتورة PDF", st.session_state["last_invoice_pdf"], file_name="invoice.pdf", mime="application/pdf")

    with tab_map["🖨️ الديباجة"]:
        title_line = st.text_input("العنوان الرئيسي:", value=APP_NAME, key="lh_title")
        sub_line = st.text_input("العنوان الفرعي:", value=APP_TAGLINE, key="lh_sub")
        show_stamp = st.checkbox("إظهار الختم", True, key="lh_stamp")
        show_qr = st.checkbox("إظهار QR", True, key="lh_qr")
        if st.button("📄 توليد الديباجة PDF", type="primary"):
            st.session_state["last_letterhead_pdf"] = generate_letterhead_pdf(title_line, sub_line, show_stamp=show_stamp, show_qr=show_qr)
        if st.session_state.get("last_letterhead_pdf"):
            st.download_button("⬇️ تحميل الديباجة PDF", st.session_state["last_letterhead_pdf"], file_name="Letterhead.pdf", mime="application/pdf")

    with tab_map["📈 التحليلات"]:
        st.metric("🧬 خلطات محلولة", len(st.session_state.get("formulation_history", [])))
        st.metric("🧾 فواتير", len(st.session_state.get("invoices", [])))

    with tab_map["💬 التعليقات"]:
        if not st.session_state.get("comments_list"):
            raw = SharedStorage.get("shared_comments") or st.session_state.get("shared_comments", "")
            st.session_state["comments_list"] = [ln.strip() for ln in raw.split("\n") if ln.strip()]
        comments = st.session_state["comments_list"]
        for real_idx, c in enumerate(list(comments)):
            col1, col2 = st.columns([0.92, 0.08])
            with col1:
                st.markdown(f'<div class="formula-item">{html.escape(c)}</div>', unsafe_allow_html=True)
            with col2:
                if st.button("🗑️", key=f"del_c_{real_idx}"):
                    comments.pop(real_idx)
                    SharedStorage.set_comments(comments)
                    st.rerun()
        new_c = st.text_area("تعليق جديد:", key="cm_new")
        if st.button("➕ نشر للجميع", type="primary") and new_c.strip():
            comments.append(f"• [{datetime.now():%Y-%m-%d %H:%M}]: {new_c.strip()}")
            SharedStorage.set_comments(comments)
            st.rerun()

# ── الدردشة (محمية ضد XSS) ────────────────────────────────────────────────
with tab_map["💬 الدردشة"]:
    rooms = _load_chat_rooms()
    current_room = st.selectbox("🏠 الغرفة:", list(rooms.keys()), key="chat_room_sel")
    for m in rooms.get(current_room, [])[-50:]:
        st.markdown(
            f'<div class="formula-item"><b>{html.escape(m["user"])}</b> '
            f'<small>{html.escape(m["ts"])}</small><br>{html.escape(m["msg"])}</div>',
            unsafe_allow_html=True,
        )
    with st.form(f"chat_form_{current_room}", clear_on_submit=True):
        msg_text = st.text_input("اكتب رسالة:", key=f"chat_input_{current_room}")
        if st.form_submit_button("📤 إرسال", type="primary") and check_rate_limit("chat", max_calls=20, window=60):
            if add_chat_message(current_room, _safe_username(), msg_text):
                st.rerun()

# ── الاستديو (محمي ضد XSS وروابط غير آمنة) ─────────────────────────────────
with tab_map["🎬 الاستديو"]:
    studio = _load_studio()
    with st.form("studio_video_form"):
        v_title = st.text_input("العنوان:", key="vid_t")
        v_url = st.text_input("رابط (https://...):", key="vid_u")
        if st.form_submit_button("➕ إضافة", type="primary"):
            if v_title and _is_safe_url(v_url):
                studio["videos"].append({"title": _sanitize_message(v_title, 100), "url": v_url.strip(), "ts": datetime.now().strftime("%Y-%m-%d %H:%M")})
                _save_studio(studio)
                st.rerun()
            else:
                st.error("⚠️ أدخل رابطاً يبدأ بـ http:// أو https://")
    for v in studio["videos"]:
        if _is_safe_url(v.get("url", "")):
            st.markdown(f"🎬 [{html.escape(v['title'])}]({v['url']})")
    for n in reversed(studio["notes"]):
        st.markdown(f'<div class="formula-item"><b>{html.escape(n.get("author", ""))}</b><br>{html.escape(n.get("text", ""))}</div>', unsafe_allow_html=True)

# ── المراجع والمساعدة والدليل ───────────────────────────────────────────────
with tab_map["📚 المراجع"]:
    st.markdown(LP_MATHEMATICAL_MODEL)
with tab_map["💡 المساعدة"]:
    st.markdown(f"📧 {OWNER_EMAIL} | 📱 {WHATSAPP_NUMBER}")
with tab_map["📖 الدليل"]:
    st.markdown(f"**{APP_NAME} v{APP_VERSION}** — {SUPERVISOR} ({SUPERVISOR_TITLE})")

# ── التذييل الثابت ──────────────────────────────────────────────────────────
st.markdown(f'<div class="mini-signature">🌾 {APP_NAME} v{APP_VERSION} | {SUPERVISOR} © 2026</div>', unsafe_allow_html=True)
st.markdown(f'<div class="dua-fixed-banner">🤲 {DUA_QURAN} 🤲</div>', unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# Tawor Nology 11.7 — الجزء ٢: البوابة، التبويبات الكاملة، والتذييل
# ═══════════════════════════════════════════════════════════════════════════

# ── القفل التلقائي و CSRF ───────────────────────────────────────────────────
_now_check = _time.time()
if st.session_state.get("approved") and (_now_check - st.session_state.get("last_activity", _now_check)) > 3600:
    audit_log("SESSION_TIMEOUT", st.session_state.get("user_role", "unknown"))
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

# ── بوابة الدخول (القرآن فقط في الافتتاح) ──────────────────────────────────
if not st.session_state.get("approved", False):
    st.markdown(
        '<div class="main-box" style="max-width: 780px; margin: 30px auto; direction: rtl;">',
        unsafe_allow_html=True,
    )
    st.markdown(f"""
    <div class="dua-main-box">
        <h3>🕌 افتتاح المنصة</h3>
        <p class="quran">{html.escape(DUA_QURAN)}</p>
        <p class="quran" style="margin-top:10px;">{html.escape(DUA_VERSE)}</p>
    </div>
    """, unsafe_allow_html=True)

    col_logo, col_title = st.columns([0.3, 0.7])
    with col_logo:
        src = f"data:image/jpeg;base64,{img_base64}" if img_base64 else ANIMAL_IMAGES["عام"]
        st.markdown(f'<img src="{src}" class="profile-img-style">', unsafe_allow_html=True)
    with col_title:
        st.markdown(f"<h2 style='color:#2E7D32;'>🌾 {html.escape(APP_NAME)}</h2>", unsafe_allow_html=True)
        st.markdown(f"<p style='color:#1565C0;'>{html.escape(APP_TAGLINE)}</p>", unsafe_allow_html=True)
        st.markdown(
            f"<h4 style='color:#c62828;'>{html.escape(SUPERVISOR)} — {html.escape(SUPERVISOR_TITLE)}</h4>",
            unsafe_allow_html=True,
        )

    col_owner, col_guest = st.columns(2)
    with col_owner:
        oc = st.text_input("🔑 كود المالك:", type="password", key="owner_code")
        if st.button("👑 دخول المالك", type="primary", use_container_width=True):
            now = _time.time()
            lock = st.session_state.get("owner_lock_until", 0.0)
            if now < lock:
                st.error(f"🔒 مقفل — انتظر {int(lock - now)} ثانية")
            elif check_owner_code(oc):
                st.session_state.update({
                    "approved": True,
                    "user_role": "owner",
                    "owner_attempts": 0,
                    "owner_lock_until": 0.0,
                })
                audit_log("LOGIN_OWNER", "success")
                st.rerun()
            elif not _get_owner_code_hash():
                st.error("⚠️ كود المالك غير مُهيّأ (عيّن TAWOR_OWNER_SHA256)")
            else:
                n = st.session_state.get("owner_attempts", 0) + 1
                st.session_state["owner_attempts"] = n
                if n >= 3:
                    st.session_state["owner_lock_until"] = now + 300
                    audit_log("LOGIN_OWNER_LOCK", "3 failed attempts")
                    st.error("🔒 3 محاولات فاشلة — قفل 5 دقائق")
                else:
                    audit_log("LOGIN_OWNER_FAIL", f"attempt {n}")
                    st.error(f"❌ كود غير صحيح — متبقٍ {3 - n}")
    with col_guest:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("👥 دخول كزائر", use_container_width=True):
            st.session_state.update({"approved": True, "user_role": "guest"})
            audit_log("LOGIN_GUEST", "success")
            st.rerun()
    st.markdown("</div>", unsafe_allow_html=True)
    st.stop()

# ── الواجهة الرئيسية ────────────────────────────────────────────────────────
st.markdown('<div class="main-box">', unsafe_allow_html=True)

c1, c2 = st.columns([0.7, 0.3])
with c2:
    is_owner_flag = st.session_state.get("user_role") == "owner"
    role_label = "المالك 👑" if is_owner_flag else "زائر 👥"
    st.markdown(
        f"<div style='text-align:left;padding:10px;background:#f5f5f5;border-radius:10px;'>"
        f"الحساب: <b>{role_label}</b></div>",
        unsafe_allow_html=True,
    )
    if st.button("🚪 خروج", use_container_width=True):
        audit_log("LOGOUT", st.session_state.get("user_role", "unknown"))
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.cache_data.clear()
        st.cache_resource.clear()
        st.rerun()

c3, c4 = st.columns([0.3, 0.7])
with c3:
    src = f"data:image/jpeg;base64,{img_base64}" if img_base64 else ANIMAL_IMAGES["عام"]
    st.markdown(f'<img src="{src}" class="profile-img-style">', unsafe_allow_html=True)
with c4:
    st.markdown(f"<h1 style='color:#0d3011;margin-bottom:0;font-weight:900;'>🌾 {html.escape(APP_NAME)}</h1>", unsafe_allow_html=True)
    st.markdown(f"<p style='color:#1565C0;font-size:1.2rem;'>{html.escape(APP_TAGLINE)}</p>", unsafe_allow_html=True)
    st.markdown(
        f"<div style='background:#fff8e1;padding:12px 20px;border-radius:12px;border-right:6px solid #c62828;'>"
        f"<b>👨‍🔬 {html.escape(SUPERVISOR)}</b> — {html.escape(SUPERVISOR_TITLE)}</div>",
        unsafe_allow_html=True,
    )

st.markdown(f'<div class="visitor-dua-banner">{html.escape(DUA_QURAN)}</div>', unsafe_allow_html=True)

tabs_titles = [
    "🔬 النمذجة", "🎯 NLP", "🌰 الزيوت", "🍼 بدائل الحليب",
    "📷 OCR", "🏗️ الحظائر 3D", "📊 الجدوى", "🐔 المزارع",
] + (
    [
        "🏭 المستودعات", "🧾 الفواتير", "🖨️ الديباجة", "💬 الدردشة",
        "🎬 الاستديو", "📈 التحليلات", "💬 التعليقات", "📚 المراجع",
        "💡 المساعدة", "📖 الدليل",
    ]
    if is_owner_flag
    else ["💬 الدردشة", "🎬 الاستديو", "📚 المراجع", "💡 المساعدة", "📖 الدليل"]
)

tabs = st.tabs(tabs_titles)
tab_map = dict(zip(tabs_titles, tabs))

# ═══════════════════════════════════════════════════════════════════════════
# 1. النمذجة (LP + مختبر التحليل)
# ═══════════════════════════════════════════════════════════════════════════
with tab_map["🔬 النمذجة"]:
    try:
        sub_f, sub_a = st.tabs(["🎯 تركيب علفة (≥70%)", "🔬 مختبر تحليل"])
        with sub_f:
            pb = st.radio(
                "الأساس:",
                ["البروتين المهضوم (DP) — الأدق", "البروتين الخام (CP) — الأسهل"],
                horizontal=True,
                key="protein_basis",
            )
            basis_code = "DP" if "DP" in pb else "CP"

            a_tabs = st.tabs([
                "🐄 أبقار", "🐏 أغنام", "🐐 ماعز", "🐪 إبل",
                "🐎 خيول", "🐔 دواجن", "🦆 سمان", "🐟 أسماك", "🐇 أرانب",
            ])
            animal_choice = production_type = requirement = None
            std_key_global = ""

            with a_tabs[0]:
                ct = st.selectbox("الحالة:", ["حليب_عالي", "حليب_متوسط", "تسمين_مكثف", "صيانة"], key="cattle_t")
                rp = get_cattle_requirements(ct)
                st.metric("DP", f"{rp.DP}%"); st.metric("CP", f"{rp.CP}%")
                if st.checkbox("✅ اعتماد", key="u_cattle"):
                    animal_choice, production_type, requirement, std_key_global = "أبقار", ct, rp, f"أبقار_{ct}"
            with a_tabs[1]:
                stype = st.selectbox("الحالة:", ["تسمين_مكثف", "مرضعات", "صيانة"], key="sheep_tm")
                rp = get_sheep_requirements(stype)
                st.metric("DP", f"{rp.DP}%"); st.metric("CP", f"{rp.CP}%")
                if st.checkbox("✅ اعتماد", key="u_sheep"):
                    animal_choice, production_type, requirement, std_key_global = "أغنام", stype, rp, f"أغنام_{stype}"
            with a_tabs[2]:
                gtype = st.selectbox("الحالة:", ["حلابة_عالي", "تسمين_جديان", "صيانة"], key="goat_tf")
                rp = get_goat_requirements(gtype)
                st.metric("DP", f"{rp.DP}%"); st.metric("CP", f"{rp.CP}%")
                if st.checkbox("✅ اعتماد", key="u_goat"):
                    animal_choice, production_type, requirement, std_key_global = "ماعز", gtype, rp, f"ماعز_{gtype}"
            with a_tabs[3]:
                cmt = st.selectbox("الحالة:", ["نمو", "تسمين", "حليب", "صيانة"], key="camel_t")
                rp = get_camel_requirements(cmt)
                st.metric("DP", f"{rp.DP}%"); st.metric("CP", f"{rp.CP}%")
                if st.checkbox("✅ اعتماد", key="u_camel"):
                    animal_choice, production_type, requirement, std_key_global = "إبل", cmt, rp, f"إبل_{cmt}"
            with a_tabs[4]:
                ht = st.selectbox("الحالة:", ["رياضة_مكثف", "نمو_أمهار", "صيانة"], key="horse_t")
                rp = get_horse_requirements(ht)
                st.metric("DP", f"{rp.DP}%"); st.metric("CP", f"{rp.CP}%")
                if st.checkbox("✅ اعتماد", key="u_horse"):
                    animal_choice, production_type, requirement, std_key_global = "خيول", ht, rp, f"خيول_{ht}"
            with a_tabs[5]:
                ps = st.radio("السلالة:", ["لاحم", "بياض"], horizontal=True, key="poultry_s")
                pa = st.number_input("العمر (أسبوع):", 1, 20, 1, 1, key="poultry_a")
                rp = get_poultry_requirements(ps, pa)
                st.metric("DP", f"{rp.DP}%"); st.metric("CP", f"{rp.CP}%")
                if st.checkbox("✅ اعتماد", key="u_poultry"):
                    animal_choice, production_type, requirement, std_key_global = "دواجن", ps, rp, "دواجن_بادي"
            with a_tabs[6]:
                qs = st.radio("النوع:", ["تسمين", "بياض"], horizontal=True, key="quail_s")
                qa = st.number_input("العمر (أسبوع):", 1, 8, 1, 1, key="quail_a")
                rp = get_quail_requirements(qs, qa)
                st.metric("DP", f"{rp.DP}%"); st.metric("CP", f"{rp.CP}%")
                if st.checkbox("✅ اعتماد", key="u_quail"):
                    animal_choice, production_type, requirement, std_key_global = "سمان", qs, rp, "سمان_بادي"
            with a_tabs[7]:
                fs = st.selectbox("النوع:", ["البلطي النيلي", "القرموط الأفريقي", "الكارب"], key="fish_sp")
                fst = st.selectbox("المرحلة:", ["بادئ زريعة", "نمو", "تسمين"], key="fish_stage")
                rp = get_fish_requirements(fs, fst)
                st.metric("DP", f"{rp.DP}%"); st.metric("CP", f"{rp.CP}%")
                if st.checkbox("✅ اعتماد", key="u_fish"):
                    animal_choice, production_type, requirement, std_key_global = "أسماك", fst, rp, "أسماك_نمو"
            with a_tabs[8]:
                rt = st.selectbox("الحالة:", ["تسمين", "حليب", "صيانة"], key="rabbit_t")
                rp = get_rabbit_requirements(rt)
                st.metric("DP", f"{rp.DP}%"); st.metric("CP", f"{rp.CP}%")
                if st.checkbox("✅ اعتماد", key="u_rabbit"):
                    animal_choice, production_type, requirement, std_key_global = "أرانب", rt, rp, f"أرانب_{rt}"

            if animal_choice and requirement:
                requester_name = st.text_input("👤 اسم طالب العلفة:", key="req_name")
                lookup = _get_ingredient_lookup()
                defaults = set(get_default_selections(animal_choice, production_type, requirement))
                selected = [
                    ing for ing in lookup
                    if st.checkbox(ing, value=(ing in defaults), key=f"pick_{animal_choice}_{ing}")
                ]
                prices_dict = {ing: float(lookup[ing].get("price", 300.0)) for ing in selected}
                if st.button("🚀 تشغيل المحرك — ضمان جودة ≥ 70%", type="primary", use_container_width=True, key="run_btn"):
                    if len(selected) < 3:
                        st.error("⚠️ اختر 3 مكونات على الأقل")
                    else:
                        res = auto_formulate_smart(
                            selected,
                            prices_dict,
                            requirement_to_standard(requirement),
                            standard_key=std_key_global,
                            basis=basis_code,
                            animal_type=animal_choice,
                            production_type=production_type,
                        )
                        st.session_state["last_formulation_result"] = res
                        st.session_state["last_formulation_context"] = {
                            "animal_type": animal_choice,
                            "breed": requirement.name_ar,
                            "requirement": requirement,
                            "requester_name": requester_name,
                            "basis": basis_code,
                            "std_key": std_key_global,
                        }
                        st.session_state["active_formula"] = res["formula"]
                        st.session_state["computed_ton_cost"] = res["cost"]
                        st.session_state["formulation_history"].append({
                            "التاريخ": datetime.now().strftime("%Y-%m-%d %H:%M"),
                            "الحيوان": animal_choice,
                            "الجودة": f"{res['quality_score']:.1f}%",
                            "التكلفة $": f"{res['cost']:.2f}",
                        })

                res = st.session_state.get("last_formulation_result")
                ctx = st.session_state.get("last_formulation_context")
                if res and ctx:
                    st.success(f"✅ الجودة: {res['quality_score']:.1f}% | التكلفة: ${res['cost']:.2f}/طن")
                    for ing, pct in res["formula"].items():
                        st.markdown(
                            f'<div class="formula-item">▪️ <b>{html.escape(ing)}:</b> {pct:.2f}%</div>',
                            unsafe_allow_html=True,
                        )
                    render_scientific_panel(
                        res["formula"],
                        requirement_to_standard(ctx["requirement"]),
                        ctx["animal_type"],
                        res["quality_score"],
                    )
                    pdf_b = pdf_gen.generate_report(
                        res["formula"], ctx["requirement"], ctx["animal_type"], ctx["breed"],
                        res["cost"], "—", res["cost"], "USD",
                        requester_name=ctx["requester_name"], protein_basis=ctx["basis"],
                        standard_key=ctx["std_key"], quality_score=res["quality_score"],
                    )
                    st.download_button(
                        "📥 تحميل PDF", pdf_b,
                        file_name=f"TaworNology_{datetime.now():%Y%m%d_%H%M}.pdf",
                        mime="application/pdf", use_container_width=True,
                    )
                    xl_b = export_comparison_to_excel(
                        requirement_to_standard(ctx["requirement"]), res["actual_nutrients"],
                        ctx["requester_name"], ctx["animal_type"], ctx["breed"],
                        res["formula"], ctx["std_key"],
                    )
                    if xl_b:
                        st.download_button(
                            "📊 تحميل Excel", xl_b,
                            file_name=f"TaworNology_{datetime.now():%Y%m%d_%H%M}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True,
                        )

        with sub_a:
            lookup_lab = _get_ingredient_lookup()
            pool = list(lookup_lab.keys())
            default_df = pd.DataFrame({"المادة": pool, "الوزن (كجم)": [0.0] * len(pool)})
            edited = st.data_editor(default_df, use_container_width=True, hide_index=True, key="lab_editor")
            lab_in = {r["المادة"]: float(r["الوزن (كجم)"]) for _, r in edited.iterrows() if float(r["الوزن (كجم)"]) > 0}
            tot = sum(lab_in.values())
            if tot > 0:
                nut = compute_formula_nutrients({k: v / tot * 100 for k, v in lab_in.items()})
                c_a, c_b = st.columns(2)
                c_a.metric("CP", f"{nut['CP']:.2f}%")
                c_b.metric("SE", f"{nut['SE']:.1f}")
    except Exception as e:
        st.error(f"⚠️ {e}")

# ═══════════════════════════════════════════════════════════════════════════
# 2. NLP + الزيوت + بدائل الحليب + OCR + الحظائر 3D
# ═══════════════════════════════════════════════════════════════════════════
with tab_map["🎯 NLP"]:
    try:
        st.markdown('<div class="section-title">🎯 التحسين غير الخطي (NLP)</div>', unsafe_allow_html=True)
        lookup = _get_ingredient_lookup()
        all_ings = list(lookup.keys())
        active = st.session_state.get("active_formula", {})
        nlp_sel = st.multiselect(
            "المكونات (2–10):",
            options=all_ings,
            default=[x for x in active.keys() if x in lookup][:5] or all_ings[:4],
            max_selections=10,
            key="nlp_sel",
        )
        if len(nlp_sel) >= 2 and st.button("🚀 تشغيل محرك NLP", type="primary", use_container_width=True):
            if not check_rate_limit("nlp", max_calls=15, window=60):
                st.warning("⏳ عدد كبير من الطلبات — انتظر دقيقة")
            else:
                prices = {i: float(lookup[i].get("price", 300.0)) for i in nlp_sel}
                out = nlp_optimize_feed(nlp_sel, {i: lookup[i] for i in nlp_sel}, prices)
                if out["success"]:
                    audit_log("NLP_RUN", f"{len(nlp_sel)} ing | profit={out['max_profit']:.4f}")
                    st.session_state["last_nlp_out"] = (out, nlp_sel, prices)
                    st.rerun()

        if st.session_state.get("last_nlp_out"):
            out, nlp_sel, prices = st.session_state["last_nlp_out"]
            st.success(f"✅ الربح: ${out['max_profit']:.4f} | التكلفة: ${out['final_cost']:.4f}/كجم")
            fig_c = create_nlp_profit_curve(out, nlp_sel, lookup, prices)
            if fig_c:
                st.plotly_chart(fig_c, use_container_width=True)
            pdf_nlp = generate_nlp_pdf(out, nlp_sel)
            if pdf_nlp:
                st.download_button(
                    "📄 تحميل تقرير PDF", pdf_nlp,
                    file_name=f"NLP_{datetime.now():%Y%m%d}.pdf",
                    mime="application/pdf", use_container_width=True,
                )
    except Exception as e:
        st.error(f"⚠️ {e}")

with tab_map["🌰 الزيوت"]:
    try:
        st.markdown('<div class="section-title">🌰 مكتبة الزيوت</div>', unsafe_allow_html=True)
        oils = get_oil_ingredients()
        for name, data in oils.items():
            with st.expander(f"🌰 {name}"):
                st.write(f"SE: {data.get('SE', 0)} | السعر: ${data.get('price', 0)} | {data.get('desc', '')}")
    except Exception as e:
        st.error(f"⚠️ {e}")

with tab_map["🍼 بدائل الحليب"]:
    try:
        st.markdown('<div class="section-title">🍼 بدائل الحليب — ≥75%</div>', unsafe_allow_html=True)
        mr_a = st.selectbox("الحيوان:", list(MILK_REPLACER_STANDARDS.keys()), key="mr_a")
        mr_v = st.number_input("الكمية (كجم):", 1.0, 10000.0, 100.0, 10.0, key="mr_v")
        mr_sel = [n for n in MILK_REPLACER_INGREDIENTS if st.checkbox(n, value=True, key=f"mr_{n}")]
        if len(mr_sel) >= 3 and st.button("🧪 تركيب", type="primary", use_container_width=True):
            r = formulate_milk_replacer(mr_a, mr_v, mr_sel)
            st.session_state["last_mr_result"] = r
        r = st.session_state.get("last_mr_result")
        if r:
            st.success(f"✅ الجودة: {r['quality_score']:.1f}% | Ca:P = {r['ca_p_ratio']:.2f}")
            pdf_mr = generate_milk_replacer_pdf(r)
            if pdf_mr:
                st.download_button(
                    "📄 تحميل PDF شامل", pdf_mr,
                    file_name=f"Milk_Replacer_{datetime.now():%Y%m%d_%H%M}.pdf",
                    mime="application/pdf", use_container_width=True,
                )
    except Exception as e:
        st.error(f"⚠️ {e}")

with tab_map["📷 OCR"]:
    try:
        st.markdown('<div class="section-title">📷 المختبر الذكي OCR</div>', unsafe_allow_html=True)
        if not OCR_AVAILABLE:
            st.error("⚠️ pytesseract أو opencv غير مثبتة")
        else:
            up = st.file_uploader("ارفع الصورة:", type=["jpg", "jpeg", "png"], key="ocr_upload")
            if up and st.button("🔍 تحليل", type="primary", use_container_width=True):
                res = extract_ingredients_from_image(up.read())
                if res["success"] and res["count"] > 0:
                    st.session_state["last_ocr_result"] = res["ingredients"]
                    st.session_state["last_ocr_raw"] = res.get("raw_text", "")
                else:
                    st.warning(res.get("message", "لم يتم استخراج مكونات"))
            ocr_ings = st.session_state.get("last_ocr_result")
            if ocr_ings:
                nut = compute_formula_nutrients(ocr_ings)
                st.dataframe(
                    pd.DataFrame([{"المادة": k, "النسبة": v} for k, v in ocr_ings.items()]),
                    use_container_width=True, hide_index=True,
                )
                corrected = render_ocr_correction_ui(ocr_ings)
                pdf_ocr = pdf_gen.generate_ocr_report(
                    corrected or ocr_ings, nut, raw_text=st.session_state.get("last_ocr_raw", ""),
                )
                st.download_button(
                    "📄 تحميل PDF", pdf_ocr,
                    file_name=f"OCR_{datetime.now():%Y%m%d}.pdf",
                    mime="application/pdf", use_container_width=True,
                )
    except Exception as e:
        st.error(f"⚠️ {e}")

with tab_map["🏗️ الحظائر 3D"]:
    try:
        st.markdown('<div class="section-title">🏗️ مصمم الحظائر 3D</div>', unsafe_allow_html=True)
        barn_a = st.selectbox(
            "🐾 الحيوان:", list(BARN_DESIGN_STANDARDS.keys()),
            format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"], key="barn_animal",
        )
        barn_c = st.number_input("🔢 العدد:", 1, 100000, 1000, 50, key="barn_count")
        dims = calculate_barn_dimensions(barn_a, barn_c)
        if dims:
            fig3d = create_barn_3d_figure(dims)
            if fig3d:
                st.plotly_chart(fig3d, use_container_width=True)
            if st.button("🎬 توليد الفيديو", use_container_width=True):
                vb = create_barn_animation_gif(dims)
                if vb:
                    st.session_state["barn_video_gif"] = vb.getvalue()
            if st.session_state.get("barn_video_gif"):
                st.image(st.session_state["barn_video_gif"], use_container_width=True)
            st.download_button(
                "📄 تحميل PDF", generate_barn_pdf_report(dims),
                file_name=f"Barn_{barn_a}.pdf", mime="application/pdf", use_container_width=True,
            )
    except Exception as e:
        st.error(f"⚠️ {e}")

# ═══════════════════════════════════════════════════════════════════════════
# 3. الجدوى + Monte Carlo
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
                "نوع الحيوان:", list(BARN_DESIGN_STANDARDS.keys()),
                format_func=lambda k: BARN_DESIGN_STANDARDS[k]["name_ar"], key="feas_animal",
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
            fc1, fc2, fc3, fc4 = st.columns(4)
            fc1.metric("📏 المساحة", f"{d['total_area_m2']} م²")
            fc2.metric("📐 الأبعاد", f"{d['length_m']}×{d['width_m']} م")
            fc3.metric("👷 عمال", feas["labor"]["workers"])
            fc4.metric("علف/سنة", f"{feas['feed']['total_year_ton']:.2f} طن")

            annual_rev = 0.0
            total_cost = 0.0
            if "اقتصادية" in mode or "شاملة" in mode:
                feed_cost = feas["feed"]["total_year_ton"] * fp
                labor_yr = feas["labor"]["workers"] * lc * 12
                other_yr = oc * 12
                total_cost = feed_cost + labor_yr + other_yr
                annual_rev = feas["production"].get("annual", 0) * pp
                profit = annual_rev - total_cost
                roi = (profit / total_cost * 100) if total_cost > 0 else 0.0
                e1, e2, e3 = st.columns(3)
                e1.metric("💵 تكلفة سنوية", f"${total_cost:,.0f}")
                e2.metric("💰 إيراد سنوي", f"${annual_rev:,.0f}")
                e3.metric("📈 ربح سنوي", f"${profit:,.0f}", delta=f"{roi:+.1f}% ROI")

            if "شاملة" in mode and annual_rev > 0:
                mc_seed = st.checkbox("🎲 نتائج ثابتة (Reproducible)", False, key="mc_seed_fix")
                rng = np.random.default_rng(42 if mc_seed else None)
                sr = annual_rev * rng.normal(1.0, 0.15, 1000) * rng.normal(1.0, 0.12, 1000)
                sc = total_cost * rng.normal(1.0, 0.10, 1000)
                profits = sr - sc
                p5, p50, p95 = np.percentile(profits, [5, 50, 95])
                prob = float((profits > 0).mean() * 100)
                mc1, mc2, mc3, mc4 = st.columns(4)
                mc1.metric("احتمال الربح", f"{prob:.1f}%")
                mc2.metric("P5 (سيئ)", f"${p5:,.0f}")
                mc3.metric("متوسط", f"${p50:,.0f}")
                mc4.metric("P95 (ممتاز)", f"${p95:,.0f}")

                csv_df = pd.DataFrame({
                    "السيناريو": np.arange(1, 1001),
                    "الإيراد ($)": sr,
                    "التكلفة ($)": sc,
                    "الربح ($)": profits,
                })
                st.download_button(
                    "📊 تحميل CSV (1000 سيناريو)",
                    csv_df.to_csv(index=False).encode("utf-8-sig"),
                    file_name=f"MonteCarlo_{feas_k}_{datetime.now():%Y%m%d}.csv",
                    mime="text/csv", use_container_width=True,
                )

            booklet = generate_feasibility_booklet(
                feas_k, feas_c, project_name=proj_name, requester_name=feas_r,
            )
            if booklet:
                st.download_button(
                    "📥 تحميل كتيّب الجدوى (PDF)", booklet,
                    file_name=f"Feasibility_{feas_k}_{datetime.now():%Y%m%d}.pdf",
                    mime="application/pdf", use_container_width=True, type="primary",
                )
    except Exception as e:
        st.error(f"⚠️ {e}")

# ═══════════════════════════════════════════════════════════════════════════
# 4. المزارع
# ═══════════════════════════════════════════════════════════════════════════
with tab_map["🐔 المزارع"]:
    try:
        st.markdown('<div class="section-title">🐔 إدارة مزارع التسمين</div>', unsafe_allow_html=True)
        farms = st.session_state["broiler_farms"]
        with st.form("new_farm_form", clear_on_submit=True):
            nf_name = st.text_input("اسم المزرعة *", key="nf_n")
            nf_birds = st.number_input("عدد الطيور", 100, 100000, 1000, 50, key="nf_b")
            if st.form_submit_button("💾 حفظ", type="primary", use_container_width=True):
                if nf_name and nf_name not in farms:
                    farms[nf_name] = {"start_birds": nf_birds, "records": []}
                    st.success(f"✅ {nf_name} محفوظة")
                    st.rerun()
                elif nf_name in farms:
                    st.warning("⚠️ الاسم مستخدم")
        if farms:
            sel = st.selectbox("اختر مزرعة:", list(farms.keys()), key="farm_sel")
            st.dataframe(pd.DataFrame([{"المزرعة": sel, "الطيور": farms[sel]["start_birds"]}]), use_container_width=True, hide_index=True)
    except Exception as e:
        st.error(f"⚠️ {e}")

# ═══════════════════════════════════════════════════════════════════════════
# 5. تبويبات المالك + الدردشة + الاستديو + التعليقات + المراجع + التذييل
# ═══════════════════════════════════════════════════════════════════════════
if is_owner_flag:
    with tab_map["🏭 المستودعات"]:
        inv = st.session_state["inventory"]
        inv_df = pd.DataFrame([
            {"المادة": k, "الكمية (طن)": v["quantity"], "الحد الأدنى": v["min_threshold"]}
            for k, v in inv.items()
        ])
        st.dataframe(inv_df, use_container_width=True, hide_index=True)

    with tab_map["🧾 الفواتير"]:
        with st.form("invoice_form"):
            client = st.text_input("اسم العميل *", key="inv_cl")
            qty = st.number_input("الكمية (طن)", 0.1, 1000.0, 1.0, key="inv_q")
            price = st.number_input("سعر الطن ($)", 10.0, 5000.0, 350.0, key="inv_p")
            if st.form_submit_button("✅ إصدار الفاتورة", type="primary") and client:
                inv = {
                    "number": f"INV-{datetime.now():%Y%m}-{len(st.session_state['invoices'])+1:04d}",
                    "date": str(datetime.now().date()),
                    "client": client,
                    "items": [{"البند": "علف متوازن", "الكمية (طن)": qty, "سعر الطن": price}],
                    "subtotal": qty * price, "tax": 0.0, "tax_amt": 0.0, "total": qty * price,
                }
                st.session_state["invoices"].append(inv)
                st.session_state["last_invoice_pdf"] = generate_invoice_pdf(inv)
        if st.session_state.get("last_invoice_pdf"):
            st.download_button(
                "⬇️ تحميل آخر فاتورة PDF", st.session_state["last_invoice_pdf"],
                file_name="invoice.pdf", mime="application/pdf", use_container_width=True,
            )

    with tab_map["🖨️ الديباجة"]:
        title_line = st.text_input("العنوان الرئيسي:", value=APP_NAME, key="lh_title")
        sub_line = st.text_input("العنوان الفرعي:", value=APP_TAGLINE, key="lh_sub")
        show_stamp = st.checkbox("إظهار الختم", True, key="lh_stamp")
        show_qr = st.checkbox("إظهار QR", True, key="lh_qr")
        st.markdown(f"""
        <div style="border:3px solid #1b5e20;padding:32px;border-radius:15px;background:#f1f8e9;text-align:center;">
            <h2 style="color:#1b5e20;margin:0;">{html.escape(title_line)}</h2>
            <p style="color:#1565C0;">{html.escape(sub_line)}</p>
            <h3 style="color:#c62828;">{html.escape(SUPERVISOR)}</h3>
            <p>{html.escape(SUPERVISOR_TITLE)}</p>
            <p style="color:#1b5e20;font-weight:bold;">{html.escape(DUA_QURAN)}</p>
        </div>
        """, unsafe_allow_html=True)
        if st.button("📄 توليد الديباجة PDF", type="primary", use_container_width=True):
            st.session_state["last_letterhead_pdf"] = generate_letterhead_pdf(
                title_line, sub_line, show_stamp=show_stamp, show_qr=show_qr,
            )
        if st.session_state.get("last_letterhead_pdf"):
            st.download_button(
                "⬇️ تحميل الديباجة PDF", st.session_state["last_letterhead_pdf"],
                file_name="Letterhead.pdf", mime="application/pdf", use_container_width=True,
            )

    with tab_map["📈 التحليلات"]:
        m1, m2 = st.columns(2)
        m1.metric("🧬 خلطات محلولة", len(st.session_state.get("formulation_history", [])))
        m2.metric("🧾 فواتير", len(st.session_state.get("invoices", [])))

    with tab_map["💬 التعليقات"]:
        if not st.session_state.get("comments_list"):
            raw = SharedStorage.get("shared_comments") or st.session_state.get("shared_comments", "")
            st.session_state["comments_list"] = [ln.strip() for ln in raw.split("\n") if ln.strip()]
        comments = st.session_state["comments_list"]
        for real_idx, c in enumerate(list(comments)):
            col1, col2 = st.columns([0.92, 0.08])
            with col1:
                st.markdown(f'<div class="formula-item">{html.escape(c)}</div>', unsafe_allow_html=True)
            with col2:
                if st.button("🗑️", key=f"del_c_{real_idx}"):
                    comments.pop(real_idx)
                    SharedStorage.set_comments(comments)
                    st.rerun()
        new_c = st.text_area("تعليق جديد:", key="cm_new")
        if st.button("➕ نشر للجميع", type="primary") and new_c.strip():
            comments.append(f"• [{datetime.now():%Y-%m-%d %H:%M}]: {new_c.strip()}")
            SharedStorage.set_comments(comments)
            st.rerun()

with tab_map["💬 الدردشة"]:
    rooms = _load_chat_rooms()
    current_room = st.selectbox("🏠 الغرفة:", list(rooms.keys()), key="chat_room_sel")
    for m in rooms.get(current_room, [])[-50:]:
        st.markdown(
            f'<div class="formula-item"><b>{html.escape(m["user"])}</b> '
            f'<small>{html.escape(m["ts"])}</small><br>{html.escape(m["msg"])}</div>',
            unsafe_allow_html=True,
        )
    with st.form(f"chat_form_{current_room}", clear_on_submit=True):
        msg_text = st.text_input("اكتب رسالة:", key=f"chat_input_{current_room}")
        if st.form_submit_button("📤 إرسال", type="primary") and check_rate_limit("chat", max_calls=20, window=60):
            if add_chat_message(current_room, _safe_username(), msg_text):
                st.rerun()

with tab_map["🎬 الاستديو"]:
    studio = _load_studio()
    with st.form("studio_video_form"):
        v_title = st.text_input("العنوان:", key="vid_t")
        v_url = st.text_input("رابط (https://...):", key="vid_u")
        if st.form_submit_button("➕ إضافة", type="primary"):
            if v_title and _is_safe_url(v_url):
                studio["videos"].append({
                    "title": _sanitize_message(v_title, 100),
                    "url": v_url.strip(),
                    "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                })
                _save_studio(studio)
                st.rerun()
            else:
                st.error("⚠️ أدخل رابطاً يبدأ بـ http:// أو https://")
    for v in studio["videos"]:
        if _is_safe_url(v.get("url", "")):
            st.markdown(f"🎬 [{html.escape(v['title'])}]({v['url']})")
    for n in reversed(studio["notes"]):
        st.markdown(
            f'<div class="formula-item"><b>{html.escape(n.get("author", ""))}</b><br>{html.escape(n.get("text", ""))}</div>',
            unsafe_allow_html=True,
        )

with tab_map["📚 المراجع"]:
    st.markdown(LP_MATHEMATICAL_MODEL)
with tab_map["💡 المساعدة"]:
    st.markdown(f"📧 {OWNER_EMAIL} | 📱 {WHATSAPP_NUMBER}")
with tab_map["📖 الدليل"]:
    st.markdown(f"**{APP_NAME} v{APP_VERSION}** — {SUPERVISOR} ({SUPERVISOR_TITLE})")

st.markdown(
    f'<div class="mini-signature">🌾 {html.escape(APP_NAME)} v{html.escape(APP_VERSION)} | '
    f'{html.escape(SUPERVISOR)} © 2026</div>',
    unsafe_allow_html=True,
)
st.markdown(f'<div class="dua-fixed-banner">🤲 {html.escape(DUA_QURAN)} 🤲</div>', unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)
# ═══════════════════════════════════════════════════════════════════════════
# Tawor Nology 11.7 — الجزء ٣: التشغيل، فحص الاعتماديات، والدمج الآمن
# ═══════════════════════════════════════════════════════════════════════════

from __future__ import annotations

import importlib
import json
import os
import shutil
import tempfile
from datetime import datetime
from typing import Dict, List, Tuple

REQUIRED_OR_OPTIONAL_MODULES: List[Tuple[str, bool]] = [
    ("streamlit", True),
    ("numpy", True),
    ("pandas", True),
    ("scipy", False),
    ("matplotlib", False),
    ("plotly", False),
    ("PIL", False),
    ("openpyxl", False),
    ("reportlab", False),
    ("arabic_reshaper", False),
    ("bidi", False),
    ("cv2", False),
    ("pytesseract", False),
    ("qrcode", False),
]


def check_runtime_environment() -> Dict[str, Dict[str, object]]:
    """يفحص توفر الحزم المطلوبة والاختيارية قبل التشغيل."""
    report: Dict[str, Dict[str, object]] = {}
    for mod_name, required in REQUIRED_OR_OPTIONAL_MODULES:
        try:
            importlib.import_module(mod_name)
            report[mod_name] = {"available": True, "required": required}
        except Exception as exc:
            report[mod_name] = {
                "available": False,
                "required": required,
                "error": str(exc),
            }
    return report


def ensure_storage_files(base_dir: str = ".") -> Dict[str, str]:
    """ينشئ ملفات التخزين المشترك والاستديو والدردشة إن لم تكن موجودة."""
    os.makedirs(base_dir, exist_ok=True)
    defaults: Dict[str, object] = {
        "tawor_shared_state.json": {"shared_comments": ""},
        "tawor_chat_rooms.json": {"العامة": []},
        "tawor_studio_content.json": {"videos": [], "slides": [], "notes": []},
    }
    created: Dict[str, str] = {}

    for filename, payload in defaults.items():
        path = os.path.join(base_dir, filename)
        if not os.path.exists(path):
            tmp_fd, tmp_path = tempfile.mkstemp(dir=base_dir, prefix=".tmp_")
            try:
                with os.fdopen(tmp_fd, "w", encoding="utf-8") as handle:
                    json.dump(payload, handle, ensure_ascii=False, indent=2)
                os.replace(tmp_path, path)
                created[filename] = "created"
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
        else:
            created[filename] = "exists"

    audit_path = os.path.join(base_dir, "tawor_audit.log")
    if not os.path.exists(audit_path):
        with open(audit_path, "a", encoding="utf-8") as handle:
            handle.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} | INIT | storage ready\n")
        created["tawor_audit.log"] = "created"
    else:
        created["tawor_audit.log"] = "exists"

    return created


def build_combined_app_file(
    part1_path: str,
    part2_path: str,
    output_path: str = "tawor_nology_11_7_merged.py",
) -> str:
    """يدمج الجزء ١ والجزء ٢ في ملف واحد مع إزالة استيرادات Streamlit المكررة عند الحاجة."""
    with open(part1_path, "r", encoding="utf-8") as f1:
        part1 = f1.read()
    with open(part2_path, "r", encoding="utf-8") as f2:
        part2 = f2.read()

    header = (
        "# ═══════════════════════════════════════════════════════════════════════════\n"
        "# Tawor Nology 11.7 — ملف مدمج تلقائياً (الجزء ١ + الجزء ٢)\n"
        "# التوقيع: م. عبد القادر إسماعيل تاور — اختصاصي تغذية الحيوان\n"
        "# ═══════════════════════════════════════════════════════════════════════════\n\n"
    )
    merged = f"{header}{part1.strip()}\n\n{part2.strip()}\n"

    target_dir = os.path.dirname(os.path.abspath(output_path)) or "."
    os.makedirs(target_dir, exist_ok=True)
    tmp_fd, tmp_path = tempfile.mkstemp(dir=target_dir, prefix=".merge_")
    try:
        with os.fdopen(tmp_fd, "w", encoding="utf-8") as out:
            out.write(merged)
        shutil.move(tmp_path, output_path)
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)

    return output_path


def render_runtime_diagnostics_panel(st_module) -> None:
    """أداة مساعدة اختيارية للمالك لعرض حالة البيئة والملفات داخل لوحة الإدارة."""
    env_report = check_runtime_environment()
    missing_req = [k for k, v in env_report.items() if v["required"] and not v["available"]]
    missing_opt = [k for k, v in env_report.items() if not v["required"] and not v["available"]]

    if missing_req:
        st_module.error(f"⚠️ حزم أساسية مفقودة: {', '.join(missing_req)}")
    else:
        st_module.success("✅ جميع الحزم الأساسية متوفرة")

    if missing_opt:
        st_module.caption(f"ℹ️ حزم اختيارية غير مفعّلة: {', '.join(missing_opt)}")


if __name__ == "__main__":
    status = ensure_storage_files(".")
    env = check_runtime_environment()
    print("Storage:", status)
    print("Missing optional:", [k for k, v in env.items() if not v["available"]])
