import html
import io
import os
import time as _time
import traceback
import urllib.parse
from datetime import datetime
from typing import Dict, Optional

import pandas as pd
import streamlit as st
from PIL import Image, ImageDraw, ImageFont

# ═══════════════════════════════════════════════════════════════════════
# معالجة الختم عالي الوضوح (Stamp Engine)
# ═══════════════════════════════════════════════════════════════════════


def _find_arabic_font_path() -> Optional[str]:
    """يبحث عن خط عربي واضح متوفر على النظام أو مجلد المشروع."""
    candidates = [
        "Amiri-Bold.ttf",
        "Amiri-Regular.ttf",
        "Cairo-Bold.ttf",
        "Cairo-Regular.ttf",
        "NotoNaskhArabic-Bold.ttf",
        "NotoNaskhArabic-Regular.ttf",
        "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "C:/Windows/Fonts/tahoma.ttf",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def _load_font(size: int):
    font_path = _find_arabic_font_path()
    if font_path:
        try:
            return ImageFont.truetype(font_path, size=size)
        except Exception:
            pass
    return ImageFont.load_default()


def _reshape_ar(text: str) -> str:
    """يشكّل النص العربي ويربط حروفه إذا كانت مكتبتا arabic-reshaper و python-bidi متاحتين."""
    t = str(text or "")
    try:
        import arabic_reshaper  # type: ignore
        from bidi.algorithm import get_display  # type: ignore

        return get_display(arabic_reshaper.reshape(t))
    except Exception:
        return t


def build_clear_stamp_image(
    supervisor_name: str = "م. عبد القادر إسماعيل تاور اختصاصي تغذية الحيوان",
    app_name: str = "تاور نولجي",
    subtitle: str = "اعتماد وتدقيق فني — تغذية وإنتاج حيواني",
) -> bytes:
    """يولّد صورة ختم عالية الوضوح والتباين بصيغة PNG لدمجها بوضوح في تقارير PDF."""
    width, height = 560, 240
    img = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)

    border_color = (13, 48, 17, 255)
    gold_color = (166, 124, 0, 255)
    text_main = (13, 48, 17, 255)
    text_accent = (150, 25, 25, 255)

    draw.rounded_rectangle([12, 12, width - 12, height - 12], radius=24, outline=border_color, width=5)
    draw.rounded_rectangle([22, 22, width - 22, height - 22], radius=18, outline=gold_color, width=2)

    font_title = _load_font(28)
    font_body = _load_font(22)
    font_sub = _load_font(18)

    lines = [
        (_reshape_ar(app_name), font_title, text_main, 36),
        (_reshape_ar(supervisor_name), font_body, text_accent, 92),
        (_reshape_ar(subtitle), font_sub, border_color, 152),
    ]

    for txt, fnt, col, y_pos in lines:
        bbox = draw.textbbox((0, 0), txt, font=fnt)
        tw = bbox[2] - bbox[0]
        x_pos = max(28, (width - tw) // 2)
        draw.text((x_pos, y_pos), txt, font=fnt, fill=col)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def get_owner_stamp_png() -> bytes:
    """يُرجع صورة الختم المحدّثة باستخدام بيانات الجلسة الحالية."""
    app_n = str(_g("APP_NAME", "تاور نولجي") or "تاور نولجي")
    sup_t = str(_g("SUPERVISOR_TITLE", "م. عبد القادر إسماعيل تاور اختصاصي تغذية الحيوان") or "م. عبد القادر إسماعيل تاور اختصاصي تغذية الحيوان")
    return build_clear_stamp_image(supervisor_name=sup_t, app_name=app_n)


# ═══════════════════════════════════════════════════════════════════════
# الجلسة
# ═══════════════════════════════════════════════════════════════════════

_APP_NAME = _g("APP_NAME", "تاور نولجي")
_DUA_SHORT = _g("DUA_SHORT", "اللهم بارك لنا فيما رزقتنا")
_DUA_QURAN = _g("DUA_QURAN", "")
_DUA_VISITOR = _g("DUA_VISITOR", "")
_SUPERVISOR = _g("SUPERVISOR", "عبدالقادر إسماعيل تاور")
_SUPERVISOR_TITLE = _g("SUPERVISOR_TITLE", "م. عبد القادر إسماعيل تاور اختصاصي تغذية الحيوان")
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
# الواجهة الرئيسية
# ═══════════════════════════════════════════════════════════════════════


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
        "owner": "المالك 👑",
        "specialist": "مختص 🔬",
        "guest": "زائر 👥",
    }.get(st.session_state.get("user_role"), "—")
    st.markdown(
        f"<div style='text-align:left; padding:10px; background:#f5f5f5;"
        f"border-radius:10px;'>الحساب: <b>{role_label}</b></div>",
        unsafe_allow_html=True,
    )
    if st.button("🚪 خروج", use_container_width=True, key="logout_btn_v1111"):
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
        "🔬 النمذجة",
        "🧪 مختبر التركيبات",
        "🎯 NLP",
        "🌰 الزيوت",
        "🍼 بدائل الحليب",
        "📷 OCR",
        "🏗️ الحظائر 3D",
        "📊 الجدوى",
        "🐔 المزارع",
        "🏭 المستودعات",
        "📋 طلبات PDF",
        "🧾 الفواتير",
        "🖨️ الديباجة",
        "📈 التحليلات",
        "💬 غرفة التواصل",
        "🎬 الاستديو",
        "📚 المراجع",
        "📖 الدليل",
    ]
elif role == "specialist":
    tabs_titles = [
        "🔬 النمذجة",
        "🧪 مختبر التركيبات",
        "🎯 NLP",
        "🌰 الزيوت",
        "🍼 بدائل الحليب",
        "📷 OCR",
        "🏗️ الحظائر 3D",
        "📊 الجدوى",
        "🐔 المزارع",
        "💬 غرفة التواصل",
        "📚 المراجع",
        "📖 الدليل",
    ]
else:
    tabs_titles = [
        "🧮 حاسبة مبسطة",
        "🧪 مختبر التركيبات",
        "💬 غرفة التواصل",
        "📚 المراجع",
        "📖 الدليل",
    ]

tabs = st.tabs(tabs_titles)
tab_map = dict(zip(tabs_titles, tabs))


def _render_consult_button(animal: str = "", quality: float = 0.0, cost: float = 0.0, key_suffix: str = ""):
    num = "".join(ch for ch in str(_WHATSAPP_NUMBER or "") if ch.isdigit())
    email_addr = str(_OWNER_EMAIL or "").strip()
    if not num and not email_addr:
        return
    msg = (
        f"مرحباً {_SUPERVISOR}، أود استشارة حول تركيبة/تقرير في {_APP_NAME} "
        f"(الحيوان: {animal or '—'} | الجودة: {float(quality or 0.0):.1f}% | التكلفة: ${float(cost or 0.0):.2f}/طن)."
    )
    href = (
        f"https://wa.me/{num}?text={urllib.parse.quote(msg)}"
        if num
        else f"mailto:{email_addr}?subject={urllib.parse.quote(f'استشارة — {_APP_NAME}')}&body={urllib.parse.quote(msg)}"
    )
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

    lib = _g("BIG_FEEDS_LIBRARY", {}) or {}
    col1, col2 = st.columns(2)
    with col1:
        lab_animal = st.selectbox(
            "🐾 الحيوان:",
            ["أبقار", "أغنام", "ماعز", "إبل", "خيول", "دواجن", "سمان", "أسماك", "أرانب"],
            key="lab_animal_v1111",
        )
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
                    cat_name.replace("🌾 ", "")
                    .replace("🌱 ", "")
                    .replace("🚜 ", "")
                    .replace("🧬 ", "")
                    .replace("🌰 ", "")
                    .replace("🧪 ", "")
                    .replace("🔬 ", "")
                    .replace("🪨 ", "")
                    .replace("💊 ", "")
                )
                all_ings_rows.append(
                    {
                        "المكوّن": ing_name,
                        "الفئة": clean_cat,
                        "CP %": float(ing_data.get("CP", 0) or 0),
                        "SE": float(ing_data.get("SE", 0) or 0),
                        "السعر": float(ing_data.get("price", 300) or 300),
                        "✅ النسبة % (أدخل)": float(st.session_state["lab_full_proportions"].get(ing_name, 0.0)),
                    }
                )

        if not all_ings_rows:
            st.warning("⚠️ لا توجد مكونات مطابقة")
        else:
            st.caption(f"📊 {len(all_ings_rows)} مكوّن متاح")
            df_full = pd.DataFrame(all_ings_rows)

            edited = st.data_editor(
                df_full,
                use_container_width=True,
                hide_index=True,
                height=550,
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
                st.rerun()

    elif input_method == "📋 لصق نص":
        st.caption("مثال: `ذرة صفراء 45` أو `كسب فول صويا 44% 25`")
        text_input = st.text_area(
            "الصق:",
            height=200,
            key="lab_text_v1111",
            placeholder="ذرة صفراء 45\nكسب فول صويا 44% 25\nشعير مطحون 20",
        )
        if text_input:
            parsed = _call_if_exists("_parse_ingredients_from_text", text_input, default={}) or {}
            if parsed:
                formula_input = parsed
                st.success(f"✅ {len(parsed)} مكوّن")
                st.dataframe(
                    pd.DataFrame([{"المكوّن": k, "النسبة %": f"{float(v):.2f}"} for k, v in parsed.items()]),
                    use_container_width=True,
                    hide_index=True,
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

    if st.button("🔬 تشغيل المختبر", type="primary", use_container_width=True, key="lab_run_v1111"):
        if not formula_input:
            st.error("⚠️ أدخل التركيبة")
        else:
            with st.spinner("🧪 جاري التحليل..."):
                result = _call_if_exists(
                    "analyze_existing_formula",
                    formula_input,
                    lab_animal,
                    lab_prod,
                    default={"success": False, "message": "دالة التحليل غير متاحة"},
                )
            if not result or not result.get("success"):
                st.error(f"❌ {(result or {}).get('message', 'تعذر التحليل')}")
            else:
                st.session_state["lab_result"] = result
                st.session_state["lab_context"] = {"animal": lab_animal, "production": lab_prod}

    if not st.session_state.get("lab_result"):
        return

    result = st.session_state["lab_result"]
    ctx = st.session_state.get("lab_context", {})
    quality = float(result.get("quality_score", 0.0) or 0.0)
    meets = quality >= 70.0

    st.markdown("---")
    if meets:
        st.markdown(
            f"""<div class="quality-good-v113">
            <h3 style="color:#1b5e20; margin:0;">✅ جودة: {quality:.1f}%</h3>
        </div>""",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"""<div class="quality-bad-v113">
            <h3 style="color:#c62828; margin:0;">⚠️ جودة: {quality:.1f}%</h3>
        </div>""",
            unsafe_allow_html=True,
        )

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
    bal3.metric("⚠️ الحالة" if p_share > e_share else "✅ الحالة", "بروتين أعلى!" if p_share > e_share else "متوازن")

    st.markdown("### 📋 جدول المقارنة")
    comp_df = pd.DataFrame(
        [
            {
                "العنصر": c.get("العنصر", "—"),
                "المعيار": f"{float(c.get('المعيار', 0.0)):.2f}",
                "المحسوب": f"{float(c.get('المحسوب', 0.0)):.2f}",
                "الفرق": f"{float(c.get('الفرق', 0.0)):+.3f}",
                "الفرق %": f"{float(c.get('الفرق %', 0.0)):+.2f}%",
                "التقييم": c.get("التقييم", "—"),
            }
            for c in (result.get("comparison") or [])
        ]
    )
    if not comp_df.empty:
        st.dataframe(comp_df, use_container_width=True, hide_index=True)

    with st.expander("📐 المعادلات المرجعية", expanded=False):
        eqs = _call_if_exists(
            "get_reference_equations",
            result.get("animal_type", lab_animal),
            result.get("production_type", lab_prod),
            default={},
        )
        if eqs:
            st.markdown(f"**📖 {eqs.get('source', '')}**")
            for k, v in eqs.items():
                if k in ("source", "example"):
                    continue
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
            if refs.get("primary"):
                st.markdown(f"**📖 {refs['primary']}**")
            if refs.get("table"):
                st.markdown(f"**📑 {refs['table']}**")

    try:
        pdf_bytes = _call_if_exists("generate_lab_pdf", result, ctx)
        fname = f"Lab_{ctx.get('animal','Analysis')}_{datetime.now():%Y%m%d}.pdf"
        _call_if_exists(
            "render_pdf_download_with_approval",
            pdf_bytes=pdf_bytes,
            file_name=fname,
            doc_title=f"مختبر — {ctx.get('animal','')} — {ctx.get('production','')}",
            user_role=role,
            user_name=st.session_state.get("chat_username", "مستخدم"),
            doc_context={
                "الحيوان": ctx.get("animal", ""),
                "الإنتاج": ctx.get("production", ""),
                "الجودة": f"{quality:.1f}%",
            },
            key_suffix="lab_v1111",
        )
    except Exception as e:
        st.error(f"⚠️ PDF: {e}")

    render_share_buttons(
        result.get("formula") or {},
        ctx.get("animal", ""),
        quality,
        float(result.get("cost_per_ton", 0.0) or 0.0),
        key_suffix="lab_v1111",
    )
    _render_consult_button(ctx.get("animal", ""), quality, float(result.get("cost_per_ton", 0.0) or 0.0), "lab_v1111")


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

            c1, c2 = st.columns(2)
            with c1:
                g_animal = st.selectbox("🐾 الحيوان:", list(GUEST_PRODUCTION.keys()), key="g_animal_v1111")
                prod_opts = GUEST_PRODUCTION[g_animal]
                g_prod = st.selectbox(
                    "🎯 الغرض:",
                    list(prod_opts.keys()),
                    format_func=lambda x: prod_opts[x]["label"],
                    key="g_prod_v1111",
                )
                g_weight = st.number_input("⚖️ الوزن (كجم):", 1.0, 900.0, 400.0, 5.0, key="g_w_v1111")
            with c2:
                g_count = st.number_input("🔢 العدد:", 1, 100000, 1, 1, key="g_cnt_v1111")
                g_name = st.text_input("👤 اسمك:", placeholder="اتركه فارغاً", key="g_name_v1111")

            if st.button("🧮 احسب", type="primary", use_container_width=True, key="g_calc_v1111"):
                prod_info = prod_opts[g_prod]
                if g_animal in ("أبقار", "أغنام"):
                    rough = {
                        "ذرة صفراء": 40.0,
                        "شعير مطحون": 20.0,
                        "كسب فول صويا 44%": 18.0,
                        "نخالة قمح (ردة)": 15.0,
                        "الحجر الجيري": 1.5,
                        "ملح الطعام": 0.5,
                        "بريمكس مجترات": 0.25,
                        "فوسفات ثنائي الكالسيوم": 0.75,
                    }
                elif g_animal == "دواجن":
                    if "بادي" in g_prod:
                        rough = {
                            "ذرة صفراء": 52.0,
                            "كسب فول صويا 48%": 36.0,
                            "زيت فول الصويا": 4.0,
                            "الحجر الجيري": 1.2,
                            "فوسفات ثنائي الكالسيوم": 1.8,
                            "ملح الطعام": 0.3,
                            "بريمكس تسمين دواجن": 0.3,
                            "ليسين نقي": 0.25,
                            "ميثيونين نقي": 0.15,
                        }
                    elif "بياض" in g_prod:
                        rough = {
                            "ذرة صفراء": 58.0,
                            "كسب فول صويا 44%": 22.0,
                            "نخالة قمح (ردة)": 6.0,
                            "الحجر الجيري": 8.0,
                            "فوسفات ثنائي الكالسيوم": 1.8,
                            "ملح الطعام": 0.3,
                            "بريمكس بياض": 0.3,
                            "ميثيونين نقي": 0.1,
                        }
                    else:
                        rough = {
                            "ذرة صفراء": 55.0,
                            "كسب فول صويا 48%": 32.0,
                            "زيت فول الصويا": 4.0,
                            "الحجر الجيري": 1.2,
                            "فوسفات ثنائي الكالسيوم": 1.8,
                            "ملح الطعام": 0.3,
                            "بريمكس تسمين دواجن": 0.3,
                            "ليسين نقي": 0.2,
                            "ميثيونين نقي": 0.15,
                        }
                else:
                    if "بادئ" in g_prod:
                        rough = {
                            "كسب فول صويا 44%": 30.0,
                            "مسحوق أسماك 60%": 40.0,
                            "قمح محلي": 20.0,
                            "زيت السمك (Fish Oil)": 6.0,
                            "بريمكس أسماك": 0.3,
                            "فوسفات ثنائي الكالسيوم": 2.0,
                        }
                    else:
                        rough = {
                            "كسب فول صويا 44%": 40.0,
                            "مسحوق أسماك 60%": 25.0,
                            "قمح محلي": 25.0,
                            "زيت السمك (Fish Oil)": 5.0,
                            "بريمكس أسماك": 0.3,
                            "فوسفات ثنائي الكالسيوم": 2.0,
                        }

                lookup = _call_if_exists("_get_ingredient_lookup", default={}) or {}
                actual = _call_if_exists("compute_formula_nutrients", rough, default={}) or {}
                std_chart = {"DP": prod_info["dp"], "CP": prod_info["cp"], "SE": prod_info["se"]}
                act_chart = {
                    "DP": float(actual.get("DP", 0.0) or 0.0),
                    "CP": float(actual.get("CP", 0.0) or 0.0),
                    "SE": float(actual.get("SE", 0.0) or 0.0),
                }
                q_res = _call_if_exists("evaluate_quality_weighted", rough, std_chart, g_animal, default=(0.0, {}))
                quality = float(q_res[0] if isinstance(q_res, (tuple, list)) else (q_res or 0.0))
                cost = sum(
                    (float(pct) / 100.0) * float((lookup.get(ing) or {}).get("price", 300.0) or 300.0)
                    for ing, pct in rough.items()
                )

                if quality >= 70.0:
                    st.markdown(
                        f"""<div class="quality-good-v113">
                        <h3 style="color:#1b5e20; margin:0;">✅ جودة: {quality:.1f}%</h3>
                    </div>""",
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"""<div class="quality-bad-v113">
                        <h3 style="color:#c62828; margin:0;">⚠️ جودة: {quality:.1f}%</h3>
                    </div>""",
                        unsafe_allow_html=True,
                    )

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
                    ev = _call_if_exists("evaluate_difference", pct, standard_value=target, default={"label": "—"}) or {}
                    cmp_data.append(
                        {
                            "العنصر": lab,
                            "المعيار": f"{target:.1f}",
                            "المحسوب": f"{cv:.1f}",
                            "الفرق": f"{diff:+.2f}",
                            "الفرق %": f"{pct:+.1f}%",
                            "التقييم": ev.get("label", "—"),
                        }
                    )
                st.dataframe(pd.DataFrame(cmp_data), use_container_width=True, hide_index=True)

                eqs = _call_if_exists("get_reference_equations", g_animal, g_prod, default={})
                if eqs:
                    with st.expander("📐 المعادلات المرجعية", expanded=False):
                        if eqs.get("source"):
                            st.markdown(f"**📖 {eqs['source']}**")
                        for k, v in eqs.items():
                            if k in ("source", "example"):
                                continue
                            st.markdown(f"- **{k}:** {v}")
                        if eqs.get("example"):
                            st.info(f"💡 {eqs['example']}")

                st.markdown("### 🌾 المكونات")
                for ing, pct in rough.items():
                    st.markdown(
                        f'<div class="formula-item">▪️ <b>{html.escape(str(ing))}:</b> {float(pct):.1f}%</div>',
                        unsafe_allow_html=True,
                    )

                st.markdown("### 📈 الرسوم البيانية")
                ch1, ch2 = st.columns(2)
                with ch1:
                    _render_chart_image(
                        _call_if_exists("create_colorful_bar_chart", std_chart, act_chart),
                        caption="المقارنة",
                    )
                with ch2:
                    _render_chart_image(
                        _call_if_exists("create_colorful_pie_chart", rough),
                        caption="التوزيع",
                    )

                ch3, ch4 = st.columns(2)
                with ch3:
                    _render_chart_image(
                        _call_if_exists("create_radar_chart", std_chart, act_chart),
                        caption="الرادار",
                    )
                with ch4:
                    _render_chart_image(
                        _call_if_exists("create_gauge_chart", quality),
                        caption="الجودة",
                    )

                if p_val > 0:
                    _render_chart_image(
                        _call_if_exists("create_ca_p_ratio_chart", ca_val, p_val),
                        caption="⚖️ Ca:P",
                    )

                daily = float(g_weight) * 0.025 * int(g_count)
                st.info(f"📊 العلف اليومي: **{daily:.1f} كجم**")

                try:
                    req_cls = _g("AnimalRequirement", None)
                    pdf_generator_obj = _g("pdf_gen", None)
                    if callable(req_cls) and pdf_generator_obj and hasattr(pdf_generator_obj, "generate_report"):
                        guest_req = req_cls(
                            DP=prod_info["dp"],
                            CP=prod_info["cp"],
                            SE=prod_info["se"],
                            NDF=30,
                            ADF=20,
                            EE=4,
                            ASH=8,
                            Ca=0.7,
                            P=0.4,
                            name_ar=prod_info["name"],
                            note="تقرير استرشادي",
                        )
                        pdf_bytes = pdf_generator_obj.generate_report(
                            formula=rough,
                            requirement=guest_req,
                            animal_type=g_animal,
                            breed=prod_info["name"],
                            cost=cost,
                            city="—",
                            local_cost=cost,
                            local_sym="USD",
                            requester_name=g_name.strip() or "زائر",
                            protein_basis="CP",
                            standard_key="",
                            include_charts=True,
                            quality_score=quality,
                        )
                        _call_if_exists(
                            "render_pdf_download_with_approval",
                            pdf_bytes=pdf_bytes,
                            file_name=f"Guest_{g_animal}_{datetime.now():%Y%m%d}.pdf",
                            doc_title=f"زائر — {g_animal} — {prod_info['name']}",
                            user_role=role,
                            user_name=g_name.strip() or st.session_state.get("chat_username", "زائر"),
                            doc_context={
                                "الحيوان": g_animal,
                                "الغرض": prod_info["name"],
                                "الجودة": f"{quality:.1f}%",
                            },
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
            pb = st.radio(
                "الأساس:",
                ["البروتين المهضوم (DP) — الأدق", "البروتين الخام (CP) — الأسهل"],
                horizontal=True,
                key="protein_basis_v1111",
            )
            basis_code = "DP" if "DP" in pb else "CP"

            st.markdown('<div class="section-title">🐾 اختر الحيوان</div>', unsafe_allow_html=True)
            a_tabs = st.tabs(
                ["🐄 أبقار", "🐏 أغنام", "🐐 ماعز", "🐪 إبل", "🐎 خيول", "🐔 دواجن", "🦆 سمان", "🐟 أسماك", "🐇 أرانب"]
            )

            animal_choice = None
            production_type = None
            requirement = None
            std_key_global = ""

            with a_tabs[0]:
                st.markdown("### 🐄 الأبقار — NRC 2001")
                ct = st.selectbox(
                    "الحالة:",
                    ["حليب_عالي", "حليب_متوسط", "حليب_منخفض", "تسمين_مكثف", "تسمين_عادي", "حمل_أخير", "صيانة"],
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
                    cp_["milk_yield"] = st.number_input("🥛 الحليب:", 5.0, 60.0, 20.0, 1.0, key="cattle_m_v1111")
                w_tape = _g("weight_tape_widget", None)
                cp_["weight_kg"] = (
                    w_tape("أبقار", "cattle_w_v1111", 500.0)
                    if callable(w_tape)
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

            with a_tabs[1]:
                st.markdown("### 🐏 الأغنام — NRC 2007")
                sg = st.radio("الجنس:", ["ذكر", "أنثى"], horizontal=True, key="sheep_g_v1111")
                is_m = "ذكر" in sg
                stype = st.selectbox(
                    "الحالة:",
                    ["تسمين_مكثف", "تسمين_عادي", "حملان_تيد"]
                    if is_m
                    else ["مرضعات", "حامل_أخير", "حامل_متوسط", "صيانة"],
                    key="sheep_t_v1111",
                )
                lit = 1
                if stype == "مرضعات":
                    lit = st.number_input("المواليد:", 1, 3, 1, 1, key="sheep_l_v1111")
                w_tape = _g("weight_tape_widget", None)
                ws = (
                    w_tape("أغنام", "sheep_w_v1111", 50.0)
                    if callable(w_tape)
                    else st.number_input("⚖️ الوزن:", 10.0, 150.0, 50.0, 2.0, key="sheep_w_fb")
                )
                rp = _call_if_exists("get_sheep_requirements", stype, is_male=is_m, weight_kg=ws, litter_size=lit)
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

            with a_tabs[2]:
                st.markdown("### 🐐 الماعز — NRC 2007")
                gg = st.radio("الجنس:", ["ذكر", "أنثى"], horizontal=True, key="goat_g_v1111")
                is_m = "ذكر" in gg
                mg = 0.0
                gtype = st.selectbox(
                    "الحالة:",
                    ["تسمين_جديان", "تيوس"] if is_m else ["حلابة_عالي", "حلابة_متوسط", "حامل_أخير", "صيانة"],
                    key="goat_t_v1111",
                )
                if "حلابة" in gtype:
                    mg = st.number_input("🥛 الحليب:", 0.5, 8.0, 2.0, 0.25, key="goat_m_v1111")
                w_tape = _g("weight_tape_widget", None)
                if callable(w_tape):
                    w_tape("ماعز", "goat_w_v1111", 45.0)
                rp = _call_if_exists("get_goat_requirements", gtype, is_male=is_m, milk_yield=mg)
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

            with a_tabs[3]:
                st.markdown("### 🐪 الإبل — FAO 2010")
                cmt = st.selectbox("الحالة:", ["نمو", "تسمين", "حليب", "سباق", "صيانة"], key="camel_t_v1111")
                cm = 5.0
                if cmt == "حليب":
                    cm = st.number_input("🥛 الحليب:", 2.0, 20.0, 5.0, 0.5, key="camel_m_v1111")
                w_tape = _g("weight_tape_widget", None)
                cwt = (
                    w_tape("إبل", "camel_w_v1111", 400.0)
                    if callable(w_tape)
                    else st.number_input("⚖️ الوزن:", 50.0, 900.0, 400.0, 10.0, key="camel_w_fb")
                )
                rp = _call_if_exists("get_camel_requirements", cmt, weight_kg=cwt, milk_yield=cm)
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

            with a_tabs[4]:
                st.markdown("### 🐎 الخيول — NRC 2007")
                ht = st.selectbox(
                    "الحالة:", ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار", "مرضعات", "صيانة"], key="horse_t_v1111"
                )
                w_tape = _g("weight_tape_widget", None)
                hwt = (
                    w_tape("خيول", "horse_w_v1111", 450.0)
                    if callable(w_tape)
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

            with a_tabs[5]:
                st.markdown("### 🐔 الدواجن")
                ps = st.radio("السلالة:", ["لاحم", "بياض"], horizontal=True, key="poultry_s_v1111")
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

            with a_tabs[6]:
                st.markdown("### 🦆 السمان")
                qs = st.radio("النوع:", ["تسمين", "بياض"], horizontal=True, key="quail_s_v1111")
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

            with a_tabs[7]:
                st.markdown("### 🐟 الأسماك")
                fs = st.selectbox("النوع:", ["البلطي النيلي", "القرموط الأفريقي", "الكارب"], key="fish_sp_v1111")
                fst = st.selectbox("المرحلة:", ["بادئ زريعة", "نمو", "تسمين"], key="fish_stage_v1111")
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

                eqs = _call_if_exists("get_reference_equations", animal_choice, production_type, default={})
                if eqs:
                    with st.expander("📐 المعادلات المرجعية", expanded=False):
                        if eqs.get("source"):
                            st.markdown(f"**📖 {eqs['source']}**")
                        for k, v in eqs.items():
                            if k in ("source", "example"):
                                continue
                            st.markdown(f"- **{k}:** `{v}`")
                        if eqs.get("example"):
                            st.info(f"💡 {eqs['example']}")

                oil_std_info = _call_if_exists("get_oil_standard", std_key_global, default={"max": 5.0, "optimal": 2.5}) or {
                    "max": 5.0,
                    "optimal": 2.5,
                }
                st.info(f"🌰 الزيوت: أقصى {oil_std_info.get('max', 5.0)}% | مثالي {oil_std_info.get('optimal', 2.5)}%")

                requester_name = st.text_input("👤 اسم الطالب:", key="req_name_v1111")

                st.markdown('<div class="section-title">🌾 المكونات</div>', unsafe_allow_html=True)
                sq = st.text_input("🔍 بحث:", key="ing_search_v1111")
                selected = []
                default_set = set(
                    _call_if_exists("get_default_selections", animal_choice, production_type, requirement, default=[]) or []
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
                                if st.checkbox(
                                    ing_name,
                                    value=dflt,
                                    key=f"pick_{animal_choice}_{ing_name}_v1111",
                                ):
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
                                min_value=5.0,
                                value=default_price,
                                step=10.0,
                                key=f"p_sel_{animal_choice}_{ing}_v1111",
                            )
                st.success(f"✅ المختارة: **{len(selected)}** مادة")

                if st.button("🚀 تشغيل المحرك (لن يفشل)", type="primary", use_container_width=True, key="run_btn_v1111"):
                    if len(selected) < 2:
                        st.error("⚠️ اختر مكونين على الأقل")
                    else:
                        custom_std = _call_if_exists("requirement_to_standard", requirement, default={}) or {}
                        with st.spinner(f"⏳ جاري التركيب ({basis_code})..."):
                            result = _call_if_exists(
                                "auto_formulate_smart",
                                selected,
                                prices_dict,
                                custom_std,
                                standard_key=std_key_global,
                                basis=basis_code,
                                min_quality=70.0,
                                animal_type=animal_choice,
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
                                [{"المكوّن": ing, "النسبة %": pct} for ing, pct in (result.get("formula") or {}).items()]
                            )
                            st.session_state["formulation_history"].append(
                                {
                                    "التاريخ": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                    "الحيوان": animal_choice,
                                    "الحالة": requirement.name_ar,
                                    "الجودة": f"{float(result.get('quality_score', 0.0)):.1f}%",
                                    "التكلفة $": f"{float(result.get('cost', 0.0)):.2f}",
                                }
                            )
                        else:
                            st.error(f"❌ {(result or {}).get('message', 'فشل التركيب')}")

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
                        st.markdown(
                            f"""<div class="quality-good-v113">
                            <h3 style="color:#1b5e20; margin:0;">✅ جودة: {quality:.1f}%</h3>
                            <p style="color:#2e7d32;">Ca:P = {ca_p:.2f}</p>
                        </div>""",
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f"""<div class="quality-bad-v113">
                            <h3 style="color:#c62828; margin:0;">⚠️ جودة: {quality:.1f}%</h3>
                        </div>""",
                            unsafe_allow_html=True,
                        )

                    compare_rows = []
                    labels = {
                        "CP": "بروتين",
                        "DP": "مهضوم",
                        "SE": "SE",
                        "NDF": "NDF",
                        "ADF": "ADF",
                        "EE": "دهن",
                        "ASH": "رماد",
                        "Ca": "Ca",
                        "P": "P",
                    }
                    for k, sv in custom_std.items():
                        sv_f = float(sv or 0.0)
                        if sv_f == 0:
                            continue
                        cv = float(actual.get(k, 0.0) or 0.0)
                        diff = cv - sv_f
                        pct = (diff / sv_f * 100.0) if sv_f else 0.0
                        ev = _call_if_exists("evaluate_difference", pct, standard_value=sv_f, default={"label": "—", "score": 0}) or {}
                        compare_rows.append(
                            {
                                "العنصر": labels.get(k, k),
                                "المعيار": f"{sv_f:.2f}",
                                "المحسوب": f"{cv:.2f}",
                                "الفرق": f"{diff:+.3f}",
                                "الفرق %": f"{pct:+.2f}%",
                                "التقييم": ev.get("label", "—"),
                            }
                        )
                    if compare_rows:
                        st.dataframe(pd.DataFrame(compare_rows), use_container_width=True, hide_index=True)

                    st.markdown("### 🌾 المكونات:")
                    for ing, pct in formula.items():
                        pct_f = float(pct or 0.0)
                        st.markdown(
                            f'<div class="formula-item">▪️ <b>{html.escape(str(ing))}:</b> {pct_f:.2f}% ({pct_f * 10.0:.1f} كجم/طن)</div>',
                            unsafe_allow_html=True,
                        )

                    st.metric("💰 التكلفة:", f"${cost:.2f}")
                    render_share_buttons(formula, ctx.get("animal_choice", ""), quality, cost, key_suffix="model_v1111")
                    _render_consult_button(ctx.get("animal_choice", ""), quality, cost, "model_v1111")

                    ch1, ch2 = st.columns(2)
                    with ch1:
                        _render_chart_image(
                            _call_if_exists("create_colorful_bar_chart", custom_std, actual),
                            caption="المقارنة",
                        )
                    with ch2:
                        _render_chart_image(
                            _call_if_exists("create_colorful_pie_chart", formula),
                            caption="التوزيع",
                        )

                    ch3, ch4 = st.columns(2)
                    with ch3:
                        _render_chart_image(
                            _call_if_exists("create_radar_chart", custom_std, actual),
                            caption="الرادار",
                        )
                    with ch4:
                        _render_chart_image(
                            _call_if_exists("create_gauge_chart", quality),
                            caption="الجودة",
                        )

                    if p_act > 0:
                        _render_chart_image(
                            _call_if_exists("create_ca_p_ratio_chart", ca_act, p_act),
                            caption="⚖️ Ca:P",
                        )

                    try:
                        pdf_generator_obj = _g("pdf_gen", None)
                        if pdf_generator_obj and hasattr(pdf_generator_obj, "generate_report"):
                            pdf_bytes = pdf_generator_obj.generate_report(
                                formula=formula,
                                requirement=ctx.get("requirement"),
                                animal_type=ctx.get("animal_type", ""),
                                breed=ctx.get("requirement_name", ""),
                                cost=cost,
                                city="—",
                                local_cost=cost,
                                local_sym="USD",
                                requester_name=ctx.get("requester_name", ""),
                                protein_basis=ctx.get("basis_label", "DP"),
                                standard_key=ctx.get("std_key_global", ""),
                                include_charts=True,
                                quality_score=quality,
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
                    st.markdown('<div class="section-title">✏️ تصحيح التركيبة يدوياً</div>', unsafe_allow_html=True)
                    st.caption("💡 عدّل النسب ثم اضغط 'تحقق'")

                    edit_data = [{"المكوّن": ing, "النسبة %": float(pct or 0.0)} for ing, pct in formula.items()]
                    edit_key = f"edit_df_{ctx.get('animal_type','')}_{ctx.get('production_type','')}"
                    if edit_key not in st.session_state:
                        st.session_state[edit_key] = pd.DataFrame(edit_data)

                    edited_formula_df = st.data_editor(
                        st.session_state[edit_key],
                        num_rows="dynamic",
                        use_container_width=True,
                        hide_index=True,
                        column_config={
                            "المكوّن": st.column_config.SelectboxColumn(
                                options=sorted(lookup_all.keys()), required=True, width="medium"
                            ),
                            "النسبة %": st.column_config.NumberColumn(
                                min_value=0.0, max_value=100.0, step=0.5, format="%.2f%%", width="small"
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
                            "🔄 تحقق من التصحيح",
                            type="primary",
                            use_container_width=True,
                            key=f"verify_v1111_{ctx.get('animal_type','')}",
                            disabled=(edit_total <= 0),
                        )
                    with v_col2:
                        reset_btn = st.button(
                            "↩️ استرجع الأصلية",
                            use_container_width=True,
                            key=f"reset_v1111_{ctx.get('animal_type','')}",
                        )

                    if reset_btn:
                        st.session_state[edit_key] = pd.DataFrame(edit_data)
                        st.session_state["edited_result"] = None
                        st.rerun()

                    if verify_btn:
                        edited_f: Dict[str, float] = {}
                        for _, r in edited_formula_df.iterrows():
                            pct_val = float(r["النسبة %"] or 0.0)
                            ing_val = r["المكوّن"]
                            if ing_val and pct_val > 0:
                                edited_f[ing_val] = pct_val

                        if edited_f:
                            with st.spinner("🧪 جاري التحقق..."):
                                new_res = _call_if_exists(
                                    "analyze_existing_formula",
                                    edited_f,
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
                                st.rerun()
                            else:
                                st.error(f"❌ {(new_res or {}).get('message', 'تعذر التحقق')}")

                    if st.session_state.get("edited_result"):
                        er = st.session_state["edited_result"]
                        e_quality = float(er.get("quality_score", 0.0) or 0.0)
                        e_meets = e_quality >= 70.0

                        st.markdown("---")
                        st.markdown("### 📊 نتيجة التركيبة المعدلة")

                        if e_meets:
                            st.markdown(
                                f"""<div class="quality-good-v113">
                                <h3 style="color:#1b5e20; margin:0;">✅ جودة المعدلة: {e_quality:.1f}%</h3>
                            </div>""",
                                unsafe_allow_html=True,
                            )
                        else:
                            st.markdown(
                                f"""<div class="quality-bad-v113">
                                <h3 style="color:#c62828; margin:0;">⚠️ جودة المعدلة: {e_quality:.1f}%</h3>
                            </div>""",
                                unsafe_allow_html=True,
                            )

                        em1, em2, em3, em4 = st.columns(4)
                        em1.metric("🧬 الجودة", f"{e_quality:.1f}%")
                        em2.metric("💰 التكلفة", f"${float(er.get('cost_per_ton', 0.0)):.2f}/طن")
                        em3.metric("⚖️ Ca:P", f"{float(er.get('ca_p_ratio', 0.0)):.2f}")
                        em4.metric("📊 المكونات", len(er.get("formula") or {}))

                        cmp_df2 = pd.DataFrame(
                            [
                                {
                                    "العنصر": c.get("العنصر", "—"),
                                    "المعيار": f"{float(c.get('المعيار', 0.0)):.2f}",
                                    "المحسوب": f"{float(c.get('المحسوب', 0.0)):.2f}",
                                    "الفرق %": f"{float(c.get('الفرق %', 0.0)):+.2f}%",
                                    "التقييم": c.get("التقييم", "—"),
                                }
                                for c in (er.get("comparison") or [])
                            ]
                        )
                        if not cmp_df2.empty:
                            st.dataframe(cmp_df2, use_container_width=True, hide_index=True)

                        ech1, ech2 = st.columns(2)
                        with ech1:
                            _render_chart_image(
                                _call_if_exists("create_colorful_bar_chart", er.get("standard"), er.get("actual")),
                                caption="المقارنة",
                            )
                        with ech2:
                            _render_chart_image(
                                _call_if_exists("create_colorful_pie_chart", er.get("formula")),
                                caption="التوزيع",
                            )

                        try:
                            edited_pdf = _call_if_exists("generate_lab_pdf", er, st.session_state.get("edited_ctx"))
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
            st.markdown('<div class="section-title">🎯 التحسين غير الخطي</div>', unsafe_allow_html=True)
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
                    "_get_requirement_for_nlp", nlp_animal, nlp_prod, default={"ME": 2500.0, "CP": 15.0, "DP": 11.0}
                ) or {"ME": 2500.0, "CP": 15.0, "DP": 11.0}

                m1, m2 = st.columns(2)
                m1.metric("🎯 ME", f"{float(nlp_req.get('ME', 0.0)):.0f} kcal/kg")
                m2.metric("🎯 CP", f"{float(nlp_req.get('CP', 0.0)):.2f}%")

                active = st.session_state.get("active_formula") or {}
                lookup = _call_if_exists("_get_ingredient_lookup", default={}) or {}
                all_ings = list(lookup.keys())
                default_nlp = [k for k in list(active.keys())[:5] if k in lookup]

                nlp_sel = st.multiselect(
                    "المكونات:",
                    options=all_ings,
                    default=default_nlp,
                    max_selections=10,
                    key="nlp_sel_v1111",
                )

                if len(nlp_sel) >= 2:
                    ing_data = {i: lookup[i] for i in nlp_sel}
                    nlp_prices: Dict[str, float] = {}
                    pcols = st.columns(min(3, len(nlp_sel)))
                    for i, ing in enumerate(nlp_sel):
                        with pcols[i % 3]:
                            nlp_prices[ing] = st.number_input(
                                f"{ing}:",
                                min_value=10.0,
                                value=float((lookup[ing] or {}).get("price", 300.0) or 300.0),
                                step=10.0,
                                key=f"nlp_p_{ing}_v1111",
                            )
                    price_product = st.number_input("💵 سعر المنتج:", 0.5, 100.0, 2.5, 0.1, key="nlp_pp_v1111")

                    if st.button("🚀 تشغيل NLP", type="primary", use_container_width=True, key="nlp_run_v1111"):
                        with st.spinner("⏳ جاري التحسين..."):
                            result = _call_if_exists(
                                "nlp_optimize_feed",
                                nlp_sel,
                                ing_data,
                                nlp_prices,
                                animal_type=nlp_animal,
                                production_type=nlp_prod,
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
                            m1, m2, m3, m4 = st.columns(4)
                            m1.metric("💰 التكلفة", f"${float(result.get('final_cost', 0.0)):.4f}")
                            m2.metric("⚡ ME", f"{float(result.get('final_me', 0.0)):.0f}")
                            m3.metric("🧬 CP", f"{float(result.get('final_cp', 0.0)):.2f}%")
                            m4.metric("📈 الربح", f"${float(result.get('max_profit', 0.0)):.4f}")

                            nlp_formula = result.get("formula") or {}
                            for ing, pct in nlp_formula.items():
                                st.markdown(
                                    f'<div class="formula-item">▪️ <b>{html.escape(str(ing))}:</b> {float(pct or 0.0):.2f}%</div>',
                                    unsafe_allow_html=True,
                                )

                            st.markdown("### 📊 تقييم أولي ومقارنة بالقياسي")
                            nlp_actual = _call_if_exists("compute_formula_nutrients", nlp_formula, default={}) or {}
                            me_act = float(nlp_actual.get("SE", 0.0) or 0.0) * 41.0
                            cp_act = float(nlp_actual.get("CP", 0.0) or 0.0)
                            dp_act = float(nlp_actual.get("DP", 0.0) or 0.0)
                            me_std = float(nlp_req.get("ME", 0.0) or 0.0)
                            cp_std = float(nlp_req.get("CP", 0.0) or 0.0)
                            dp_std = float(nlp_req.get("DP", 0.0) or 0.0)

                            cmp_nlp = [
                                {
                                    "العنصر": "ME (kcal/kg)",
                                    "المعيار": f"{me_std:.0f}",
                                    "المحسوب": f"{me_act:.0f}",
                                    "التقييم": "✅" if me_act >= me_std * 0.9 else "⚠️",
                                },
                                {
                                    "العنصر": "CP (%)",
                                    "المعيار": f"{cp_std:.2f}",
                                    "المحسوب": f"{cp_act:.2f}",
                                    "التقييم": "✅" if cp_act >= cp_std * 0.95 else "⚠️",
                                },
                                {
                                    "العنصر": "DP (%)",
                                    "المعيار": f"{dp_std:.2f}",
                                    "المحسوب": f"{dp_act:.2f}",
                                    "التقييم": "✅" if dp_act >= dp_std * 0.95 else "⚠️",
                                },
                            ]
                            st.dataframe(pd.DataFrame(cmp_nlp), use_container_width=True, hide_index=True)

                            r_col1, r_col2 = st.columns(2)
                            with r_col1:
                                chart_std = {"ME/100": me_std / 100.0, "CP": cp_std, "DP": dp_std}
                                chart_act = {"ME/100": me_act / 100.0, "CP": cp_act, "DP": dp_act}
                                _render_chart_image(
                                    _call_if_exists("create_colorful_bar_chart", chart_std, chart_act),
                                    caption="مقارنة ME/CP/DP",
                                )
                            with r_col2:
                                _render_chart_image(
                                    _call_if_exists("create_colorful_pie_chart", nlp_formula),
                                    caption="توزيع المكونات",
                                )

                            fig_curve = _call_if_exists(
                                "create_nlp_profit_curve", result, nlp_sel, ing_data, nlp_prices
                            )
                            if fig_curve:
                                st.plotly_chart(fig_curve, use_container_width=True)

                            try:
                                pdf_nlp = _call_if_exists(
                                    "generate_nlp_math_pdf", result, nlp_animal, nlp_prod, nlp_sel, ing_data, nlp_prices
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
                                            "الحيوان": nlp_animal,
                                            "الحالة": nlp_prod,
                                            "التكلفة": f"${float(result.get('final_cost', 0.0)):.4f}",
                                        },
                                        key_suffix="nlp_v1111",
                                    )
                            except Exception as e:
                                st.warning(f"⚠️ PDF: {e}")
                        else:
                            st.error(f"❌ {(result or {}).get('message', 'فشل التحسين')}")
                else:
                    st.info("💡 اختر مكونين على الأقل")
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 🌰 الزيوت ═══
if "🌰 الزيوت" in tab_map:
    with tab_map["🌰 الزيوت"]:
        try:
            st.markdown('<div class="section-title">🌰 مكتبة الزيوت</div>', unsafe_allow_html=True)
            max_oil_pct = _g("MAX_OIL_PERCENTAGE", {}) or {}
            if max_oil_pct:
                oil_rows = [
                    {
                        "الحيوان": k,
                        "أقصى %": f"{float(v.get('max', 0.0)):.1f}%",
                        "مثالي %": f"{float(v.get('optimal', 0.0)):.1f}%",
                        "المرجع": v.get("source", "—"),
                    }
                    for k, v in max_oil_pct.items()
                    if isinstance(v, dict)
                ]
                if oil_rows:
                    st.dataframe(pd.DataFrame(oil_rows), use_container_width=True, hide_index=True)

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
            st.markdown('<div class="section-title">🍼 بدائل الحليب</div>', unsafe_allow_html=True)
            mr_stds = _g("MILK_REPLACER_STANDARDS", {}) or {}
            mr_ings = _g("MILK_REPLACER_INGREDIENTS", {}) or {}

            if not mr_stds or not mr_ings:
                st.warning("⚠️ بيانات بدائل الحليب غير متوفرة حالياً")
            else:
                mr1, mr2 = st.columns(2)
                with mr1:
                    mr_a = st.selectbox("الحيوان:", list(mr_stds.keys()), key="mr_a_v1111")
                    mr_v = st.number_input("الكمية (كجم):", 1.0, 10000.0, 100.0, 10.0, key="mr_v_v1111")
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
                            st.caption(f"💵 ${float(data.get('price', 0.0)):.2f}/كجم | حد: {float(data.get('max', 0.0)):.1f}%")
                            if st.checkbox("إضافة", key=f"mr_{name}_v1111"):
                                mr_sel.append(name)

                if st.button("🧪 تركيب", type="primary", use_container_width=True, key="mr_run_v1111"):
                    if len(mr_sel) < 3:
                        st.warning("⚠️ اختر 3 مكونات على الأقل")
                    else:
                        with st.spinner("⏳ جاري التركيب..."):
                            r = _call_if_exists(
                                "formulate_milk_replacer",
                                mr_a,
                                mr_v,
                                mr_sel,
                                default={"success": False, "message": "تعذر تركيب بديل الحليب"},
                            )
                        if r and r.get("success"):
                            quality = float(r.get("quality_score", 0.0) or 0.0)
                            meets70 = quality >= 70.0
                            bg = "quality-good-v113" if meets70 else "quality-bad-v113"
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
                                    f'<div class="formula-item">▪️ <b>{html.escape(str(ing))}:</b> {pct_f:.2f}% ({kg:.2f} كجم)</div>',
                                    unsafe_allow_html=True,
                                )
                            st.metric("💰 تكلفة 100 كجم", f"${float(r.get('cost_per_100kg', 0.0)):.2f}")

                            pdf_mr = _call_if_exists("generate_milk_replacer_pdf", r)
                            if pdf_mr:
                                _call_if_exists(
                                    "render_pdf_download_with_approval",
                                    pdf_bytes=pdf_mr,
                                    file_name=f"Milk_{str(mr_a).split()[0]}_{datetime.now():%Y%m%d}.pdf",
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
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 📷 OCR ═══
if "📷 OCR" in tab_map:
    with tab_map["📷 OCR"]:
        try:
            st.markdown('<div class="section-title">📷 OCR</div>', unsafe_allow_html=True)
            if not bool(_g("OCR_AVAILABLE", False)):
                st.error("⚠️ pytesseract غير مثبتة")
            else:
                up = st.file_uploader("ارفع الصورة:", type=["jpg", "jpeg", "png"], key="ocr_upload_v1111")
                if up:
                    uploaded = up.read()
                    _render_chart_image(uploaded, caption="الصورة")
                    if st.button("🔍 تحليل", type="primary", use_container_width=True, key="ocr_run_v1111"):
                        with st.spinner("🔬 جاري التحليل..."):
                            result = _call_if_exists(
                                "extract_ingredients_from_image",
                                uploaded,
                                default={"success": False, "count": 0, "message": "تعذر استخراج النص"},
                            )
                        if result and result.get("success") and int(result.get("count", 0)) > 0:
                            ings = result.get("ingredients") or {}
                            st.success(f"✅ {result['count']} مادة")
                            nut = _call_if_exists("compute_formula_nutrients", ings, default={}) or {}
                            st.dataframe(
                                pd.DataFrame([{"المادة": k, "النسبة": v} for k, v in ings.items()]),
                                use_container_width=True,
                                hide_index=True,
                            )
                            n1, n2, n3, n4 = st.columns(4)
                            n1.metric("CP", f"{float(nut.get('CP', 0.0)):.2f}%")
                            n2.metric("DP", f"{float(nut.get('DP', 0.0)):.2f}%")
                            n3.metric("SE", f"{float(nut.get('SE', 0.0)):.1f}")
                            n4.metric("NDF", f"{float(nut.get('NDF', 0.0)):.2f}%")

                            with st.expander("✏️ تصحيح", expanded=True):
                                corrected = _call_if_exists("render_ocr_correction_ui", ings)
                                if st.button("✅ تطبيق", type="primary", use_container_width=True, key="ocr_apply_v1111"):
                                    if corrected:
                                        st.session_state["last_ocr_result"] = corrected
                                        st.session_state["last_ocr_nutrients"] = _call_if_exists(
                                            "compute_formula_nutrients", corrected, default={}
                                        )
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
                                        user_name=st.session_state.get("chat_username", "مستخدم"),
                                        doc_context={"عدد المواد": str(result["count"])},
                                        key_suffix="ocr_v1111",
                                    )
                            except Exception as e:
                                st.warning(f"⚠️ PDF: {e}")
                        else:
                            st.warning(f"⚠️ {(result or {}).get('message', 'لم يتم العثور على مكونات')}")
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 🏗️ الحظائر 3D ═══
if "🏗️ الحظائر 3D" in tab_map:
    with tab_map["🏗️ الحظائر 3D"]:
        try:
            st.markdown('<div class="section-title">🏗️ مصمم الحظائر 3D</div>', unsafe_allow_html=True)

            barn_mode = st.radio(
                "نوع الحساب:",
                ["🏠 حظيرة قياسية", "🐎 مربط خيول علمي"],
                horizontal=True,
                key="barn_mode_v1111",
            )

            horse_stall_sci = _g("HORSE_STALL_SCIENCE", {}) or {}
            horse_barn_sci = _g("HORSE_BARN_SCIENCE", {}) or {}
            barn_stds = _g("BARN_DESIGN_STANDARDS", {}) or {}

            if "🐎" in barn_mode:
                st.markdown("### 🐎 مربط خيول علمي (NRC 2007 + MWPS-1)")
                if not horse_stall_sci:
                    st.warning("⚠️ معايير مربط الخيول غير متوفرة")
                else:
                    c1, c2, c3 = st.columns(3)
                    with c1:
                        horse_count = st.number_input("🔢 عدد الخيول:", 1, 100, 10, 1, key="horse_count_v1111")
                    with c2:
                        stall_type = st.selectbox(
                            "📦 نوع المربط:",
                            list(horse_stall_sci.keys()),
                            format_func=lambda k: (
                                f"{horse_stall_sci[k].get('name_ar', k)} — "
                                f"{horse_stall_sci[k].get('width', 0)}×{horse_stall_sci[k].get('length', 0)} م"
                            ),
                            key="stall_type_v1111",
                        )
                    with c3:
                        include_service = st.checkbox("🚿 خدمات", value=True, key="service_v1111")

                    if st.button("🏗️ حساب المربط", type="primary", use_container_width=True, key="horse_calc_v1111"):
                        dims = _call_if_exists("calculate_horse_barn_scientific", horse_count, stall_type, include_service)
                        if dims:
                            st.session_state["horse_barn_dims"] = dims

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

                        eqs = _call_if_exists("get_reference_equations", "خيول", "مربط", default={})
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
                        k2.metric("📐 الأبعاد", f"{dims.get('building_length_m', 0)}×{dims.get('building_width_m', 0)} م")
                        k3.metric("🏔️ الارتفاع", f"{dims.get('building_height_m', 0)} م")
                        k4.metric("📦 الحجم", f"{dims.get('volume_m3', 0)} م³")

                        k5, k6, k7, k8 = st.columns(4)
                        k5.metric("🐎 مربطات", f"{dims.get('num_horses', 0)} ({dims.get('rows_count', 0)} صف × {dims.get('stalls_per_row', 0)})")
                        k6.metric("🚪 الممر", f"{dims.get('aisle_width_m', 0)} م")
                        k7.metric("🍽️ معالف", f"{dims.get('feeders_count', 0)}")
                        k8.metric("💧 سقايات", f"{dims.get('drinkers_count', 0)}")

                        st.markdown("### 🌀 التهوية")
                        v1, v2, v3, v4 = st.columns(4)
                        v1.metric("💨 الصيف", f"{float(dims.get('vent_summer_m3h', 0)):,.0f} م³/س")
                        v2.metric("💨 الشتاء", f"{float(dims.get('vent_winter_m3h', 0)):,.0f} م³/س")
                        v3.metric("🌀 مراوح نفق", f"{dims.get('tunnel_fans_count', 0)}")
                        v4.metric("🌀 مراوح جانبية", f"{dims.get('side_fans_count', 0)}")

                        st.markdown("### 🚪 الأبواب والنوافذ والفرشة")
                        d1, d2, d3, d4 = st.columns(4)
                        d1.metric("🚪 الأبواب", f"{dims.get('doors_count', 0)} × {dims.get('door_dimensions', '')}")
                        d2.metric("🪟 النوافذ", f"{dims.get('window_area_m2', 0)} م²")
                        d3.metric("🧱 الحاجز", f"{horse_barn_sci.get('front_partition_m', '—')} م")
                        d4.metric("🛏️ الفرشة", f"{dims.get('bedding_cm', 0)} سم ({dims.get('bedding_m3', 0)} م³)")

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
                        cost_df = pd.DataFrame([{"البند": k, "التكلفة ($)": f"${v:,.0f}"} for k, v in cost_data.items()])
                        st.dataframe(cost_df, use_container_width=True, hide_index=True)
                        st.metric("💰 إجمالي", f"${float(dims.get('cost_total_usd', 0) or 0):,.0f}")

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
                        barn_c = st.number_input("🔢 العدد:", 1, 100000, 1000, 50, key="barn_count_v1111")
                    with c3:
                        barn_s = st.selectbox("🏠 النظام:", ["أرضي مفتوح", "بطاريات"], key="barn_system_v1111")

                    dims = _call_if_exists("calculate_barn_dimensions", barn_a, barn_c, barn_s)
                    if dims:
                        k1, k2, k3, k4 = st.columns(4)
                        k1.metric("📏 المساحة", f"{dims.get('total_area_m2', 0)} م²")
                        k2.metric("📐 الأبعاد", f"{dims.get('length_m', 0)}×{dims.get('width_m', 0)} م")
                        k3.metric("🏔️ القمة", f"{dims.get('ridge_height_m', 0)} م")
                        k4.metric("📦 الحجم", f"{dims.get('volume_m3', 0)} م³")

                        v1, v2, v3, v4 = st.columns(4)
                        v1.metric("🌀 مراوح نفق", f"{dims.get('tunnel_fans_count', 0)}")
                        v2.metric("🌀 مراوح جانبية", f"{dims.get('side_fans_count', 0)}")
                        v3.metric(
                            "❄️ ألواح تبريد",
                            f"{dims.get('cooling_pad_area_m2', 0)} م²" if dims.get("cooling_pad_enabled") else "—",
                        )
                        v4.metric("💧 ماء/يوم", f"{float(dims.get('water_per_day_L', 0) or 0):,.0f} لتر")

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
            st.markdown('<div class="section-title">📊 دراسة الجدوى</div>', unsafe_allow_html=True)
            barn_stds = _g("BARN_DESIGN_STANDARDS", {}) or {}
            if not barn_stds:
                st.warning("⚠️ معايير الجدوى غير متوفرة")
            else:
                mode = st.radio("النوع:", ["🔬 فنية", "💰 اقتصادية"], horizontal=True, key="feas_mode_v1111")
                f1, f2 = st.columns(2)
                fp = 350.0
                pp = 2.5
                with f1:
                    feas_k = st.selectbox(
                        "الحيوان:",
                        list(barn_stds.keys()),
                        format_func=lambda k: barn_stds[k].get("name_ar", k),
                        key="feas_animal_v1111",
                    )
                    feas_c = st.number_input("العدد:", 1, 100000, 1000, 50, key="feas_count_v1111")
                with f2:
                    if "اقتصادية" in mode:
                        fp = st.number_input("💵 سعر العلف ($/طن):", 50.0, 5000.0, 350.0, 10.0, key="feas_fp_v1111")
                        pp = st.number_input("💵 سعر المنتج ($/كجم):", 0.1, 10000.0, 2.5, 0.1, key="feas_pp_v1111")

                dims = _call_if_exists("calculate_barn_dimensions", feas_k, feas_c)
                if dims:
                    fc1, fc2, fc3, fc4 = st.columns(4)
                    fc1.metric("📏 المساحة", f"{dims.get('total_area_m2', 0)} م²")
                    fc2.metric("📦 الحجم", f"{dims.get('volume_m3', 0)} م³")
                    fc3.metric("💧 ماء/يوم", f"{float(dims.get('water_per_day_L', 0) or 0):,.0f} لتر")
                    fc4.metric("💰 تكلفة الحظيرة", f"${float(dims.get('cost_total_usd', 0) or 0):,.0f}")

                    if "اقتصادية" in mode:
                        est_feed_tons = float(feas_c) * 0.08 * 30.0 / 1000.0
                        est_prod_kg = float(feas_c) * 1.8
                        est_feed_cost = est_feed_tons * float(fp)
                        est_rev = est_prod_kg * float(pp)
                        e1, e2, e3 = st.columns(3)
                        e1.metric("🌾 علف تقديري/دورة", f"{est_feed_tons:.1f} طن")
                        e2.metric("💵 تكلفة علف تقديرية", f"${est_feed_cost:,.0f}")
                        e3.metric("📈 إيراد تقديري", f"${est_rev:,.0f}")
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 🐔 المزارع ═══
if "🐔 المزارع" in tab_map:
    with tab_map["🐔 المزارع"]:
        try:
            st.markdown('<div class="section-title">🐔 إدارة المزارع</div>', unsafe_allow_html=True)
            farms = st.session_state.setdefault("broiler_farms", {})
            with st.form("new_farm_v1111", clear_on_submit=True):
                c1, c2 = st.columns(2)
                with c1:
                    nf_name = st.text_input("اسم المزرعة *", key="nf_n_v1111")
                    nf_strain = st.selectbox("السلالة", ["Ross 308", "Cobb 500"], key="nf_s_v1111")
                with c2:
                    nf_birds = st.number_input("الطيور:", 100, 100000, 1000, 50, key="nf_b_v1111")
                    nf_date = st.date_input("التاريخ", key="nf_d_v1111")
                if st.form_submit_button("💾 حفظ", type="primary", use_container_width=True) and nf_name.strip():
                    clean_name = nf_name.strip()
                    if clean_name not in farms:
                        farms[clean_name] = {
                            "strain": nf_strain,
                            "start_birds": int(nf_birds),
                            "start_date": str(nf_date),
                            "records": [],
                        }
                        st.success(f"✅ {clean_name}")
                        st.rerun()
                    else:
                        st.warning("⚠️ موجودة")

            if farms:
                sel = st.selectbox("اختر مزرعة:", list(farms.keys()), key="farm_sel_v1111")
                farm = farms[sel]
                safe_sel_key = abs(hash(sel)) % 1000000
                st.markdown(f"### 📝 {html.escape(str(farm.get('strain', '')))} — قراءة يومية")
                with st.form(f"rec_{safe_sel_key}_v1111"):
                    rc = st.columns(3)
                    with rc[0]:
                        age = st.number_input("العمر", 1, 60, 1, key=f"r_age_{safe_sel_key}")
                    with rc[1]:
                        alive = st.number_input(
                            "حي",
                            0,
                            int(farm.get("start_birds", 1000)),
                            value=int(farm.get("start_birds", 1000)),
                            key=f"r_alive_{safe_sel_key}",
                        )
                    with rc[2]:
                        wt = st.number_input("وزن (كجم)", 0.01, 5.0, 0.045, 0.005, key=f"r_wt_{safe_sel_key}")
                    if st.form_submit_button("➕ تسجيل", type="primary", use_container_width=True):
                        farm.setdefault("records", []).append(
                            {"date": str(datetime.now().date()), "age": int(age), "alive": int(alive), "wt": float(wt)}
                        )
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
                st.markdown('<div class="section-title">🏭 المستودعات</div>', unsafe_allow_html=True)
                inv = st.session_state.setdefault("inventory", {})
                q = [float(v.get("quantity", 0.0) or 0.0) for v in inv.values() if isinstance(v, dict)]
                c1, c2, c3, c4 = st.columns(4)
                c1.metric("📦 المواد", len(inv))
                c2.metric("🟢 آمنة", sum(1 for x in q if x >= 5.0))
                c3.metric("🟡 منخفضة", sum(1 for x in q if 0.0 < x < 5.0))
                c4.metric("🔴 نافذة", sum(1 for x in q if x <= 0.0))

                inv_df = pd.DataFrame(
                    [
                        {
                            "المادة": name,
                            "الكمية (طن)": float(inv[name].get("quantity", 0.0) or 0.0),
                            "الحد الأدنى": float(inv[name].get("min_threshold", 0.0) or 0.0),
                        }
                        for name in inv.keys()
                        if isinstance(inv[name], dict)
                    ]
                )
                edited = st.data_editor(
                    inv_df,
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "المادة": st.column_config.TextColumn(disabled=True),
                        "الكمية (طن)": st.column_config.NumberColumn(min_value=0.0, step=1.0),
                        "الحد الأدنى": st.column_config.NumberColumn(min_value=0.0, step=1.0),
                    },
                    key="inv_editor_v1111",
                )
                if st.button("💾 حفظ", type="primary", use_container_width=True, key="inv_save_v1111"):
                    for _, r in edited.iterrows():
                        name = r["المادة"]
                        if name in inv:
                            inv[name]["quantity"] = float(r["الكمية (طن)"] or 0.0)
                            inv[name]["min_threshold"] = float(r["الحد الأدنى"] or 0.0)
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
                st.markdown('<div class="section-title">🧾 الفواتير</div>', unsafe_allow_html=True)
                st.info("💡 نظام فواتير كامل")
            except Exception as e:
                st.error(f"⚠️ {e}")

    if "🖨️ الديباجة" in tab_map:
        with tab_map["🖨️ الديباجة"]:
            try:
                st.markdown('<div class="section-title">🖨️ الديباجة</div>', unsafe_allow_html=True)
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
                st.markdown('<div class="section-title">📈 التحليلات</div>', unsafe_allow_html=True)
                history = st.session_state.get("formulation_history", [])
                m1, m2, m3 = st.columns(3)
                m1.metric("🧬 خلطات", len(history))
                m2.metric("🐔 مزارع", len(st.session_state.get("broiler_farms", {})))
                m3.metric("📦 مواد", len(st.session_state.get("inventory", {})))
                if history:
                    st.dataframe(pd.DataFrame(history), use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"⚠️ {e}")


# ═══ 💬 غرفة التواصل ═══
if "💬 غرفة التواصل" in tab_map:
    with tab_map["💬 غرفة التواصل"]:
        try:
            st.markdown('<div class="section-title">💬 غرفة التواصل</div>', unsafe_allow_html=True)
            st.caption("🔒 نقاش علمي — مشاركة العلفة والنتائج")

            rooms = dict(_call_if_exists("_load_chat_rooms", default={}) or {})
            for dr in ["🌾 النقاش العام", "🧬 نقاش علمي", "💰 نقاش اقتصادي"]:
                if dr not in rooms:
                    rooms[dr] = []
            _call_if_exists("_save_chat_rooms", rooms)

            c1, c2, c3 = st.columns([0.5, 0.25, 0.25])
            with c1:
                current_room = st.selectbox("🏠 الغرفة:", list(rooms.keys()), key="comm_room_v1111")
            with c2:
                if role in ("owner", "specialist"):
                    if st.button("➕ غرفة جديدة", use_container_width=True, key="comm_new_v1111"):
                        st.session_state["show_new_room"] = True
            with c3:
                if role == "owner" and st.button("🗑️ حذف", use_container_width=True, key="comm_del_v1111"):
                    if current_room in rooms and len(rooms) > 1:
                        del rooms[current_room]
                        _call_if_exists("_save_chat_rooms", rooms)
                        st.rerun()

            if st.session_state.get("show_new_room"):
                nr = st.text_input("اسم الغرفة:", key="comm_nr_v1111")
                if st.button("إنشاء", key="comm_nr_btn_v1111") and nr.strip():
                    if _call_if_exists("create_chat_room", nr.strip(), default=False):
                        st.session_state["show_new_room"] = False
                        st.rerun()

            username = _call_if_exists("_safe_username", default=st.session_state.get("chat_username", "مستخدم"))
            msgs = (rooms.get(current_room) or [])[-80:]
            st.caption(f"👤 {username} | 🏠 {current_room} | عدد: {len(msgs)}")

            chat_html = (
                '<div style="background:#fafafa; padding:15px; border-radius:14px; '
                'height:450px; overflow-y:auto; border:1px solid #e0e0e0; direction:rtl;">'
            )
            if not msgs:
                chat_html += '<p style="text-align:center;color:#999;">لا رسائل — كن أول من يكتب 👋</p>'
            for m in msgs:
                is_mine = m.get("user") == username
                role_icon = {"owner": "👑", "specialist": "🔬", "guest": "👥"}.get(m.get("role", "guest"), "")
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

            safe_room_key = abs(hash(current_room)) % 1000000
            with st.form(f"comm_form_{safe_room_key}_v1111", clear_on_submit=True):
                msg_text = st.text_area("✍️ رسالتك:", height=80, key=f"comm_msg_{safe_room_key}_v1111")
                cc1, cc2 = st.columns([0.75, 0.25])
                with cc1:
                    share_formula = st.checkbox("📎 إرفاق التركيبة", value=False, key="comm_attach_v1111")
                with cc2:
                    send = st.form_submit_button("📤 إرسال", type="primary", use_container_width=True)
                if send:
                    rate_ok = _call_if_exists("check_rate_limit", "comm", max_calls=30, window=60, default=True)
                    if not rate_ok:
                        st.warning("⏳ تهدئة")
                    else:
                        final_msg = msg_text
                        if share_formula:
                            active = st.session_state.get("active_formula") or {}
                            if active:
                                fs = " | ".join(f"{k}: {float(v):.1f}%" for k, v in active.items())
                                final_msg = f"{final_msg}\n\n📋 التركيبة:\n{fs}".strip()
                        if _call_if_exists("add_chat_message", current_room, username, final_msg, default=False):
                            st.rerun()

            if st.button("🔄 تحديث", key="comm_refresh_v1111"):
                st.rerun()
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 🎬 الاستديو ═══
if "🎬 الاستديو" in tab_map:
    with tab_map["🎬 الاستديو"]:
        try:
            st.markdown('<div class="section-title">🎬 الاستديو</div>', unsafe_allow_html=True)
            studio = dict(_call_if_exists("_load_studio", default={}) or {})
            studio.setdefault("videos", [])
            studio.setdefault("slides", [])
            studio.setdefault("notes", [])

            sub_s1, sub_s2, sub_s3 = st.tabs(["📹 فيديوهات", "📊 شرائح", "📝 ملاحظات"])
            with sub_s1:
                with st.form("sv_v1111", clear_on_submit=True):
                    vt = st.text_input("العنوان:", key="vid_t_v1111")
                    vu = st.text_input("رابط:", key="vid_u_v1111")
                    vd = st.text_area("الوصف:", key="vid_d_v1111")
                    if st.form_submit_button("➕ إضافة", type="primary") and vt.strip() and vu.strip():
                        if not _is_safe_url(vu.strip()):
                            st.error("⚠️ يرجى إدخال رابط يبدأ بـ http:// أو https://")
                        else:
                            sanitize = lambda x, n: _call_if_exists("_sanitize_message", x, n, default=x)
                            studio["videos"].append(
                                {
                                    "title": sanitize(vt.strip(), 100),
                                    "url": vu.strip()[:500],
                                    "desc": sanitize(vd.strip(), 500),
                                    "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                }
                            )
                            _call_if_exists("_save_studio", studio)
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
                            st.rerun()

            with sub_s2:
                with st.form("ss_v1111", clear_on_submit=True):
                    s_title = st.text_input("العنوان:", key="sl_t_v1111")
                    s_url = st.text_input("رابط الصورة:", key="sl_u_v1111")
                    if st.form_submit_button("➕ إضافة", type="primary") and s_title.strip() and s_url.strip():
                        if not _is_safe_url(s_url.strip()):
                            st.error("⚠️ يرجى إدخال رابط صورة يبدأ بـ http:// أو https://")
                        else:
                            sanitize = lambda x, n: _call_if_exists("_sanitize_message", x, n, default=x)
                            studio["slides"].append(
                                {
                                    "title": sanitize(s_title.strip(), 100),
                                    "url": s_url.strip()[:500],
                                    "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                }
                            )
                            _call_if_exists("_save_studio", studio)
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
                        st.rerun()

            with sub_s3:
                with st.form("sn_v1111", clear_on_submit=True):
                    nt = st.text_area("ملاحظة:", key="note_t_v1111")
                    if st.form_submit_button("➕ حفظ", type="primary") and nt.strip():
                        sanitize = lambda x, n: _call_if_exists("_sanitize_message", x, n, default=x)
                        author = _call_if_exists("_safe_username", default=st.session_state.get("chat_username", "مستخدم"))
                        studio["notes"].append(
                            {
                                "text": sanitize(nt.strip(), 1000),
                                "ts": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                "author": author,
                            }
                        )
                        _call_if_exists("_save_studio", studio)
                        st.rerun()
                total_notes = len(studio["notes"])
                for i, n in enumerate(reversed(list(studio["notes"]))):
                    ri = total_notes - 1 - i
                    st.markdown(
                        f'<div class="formula-item"><b>{html.escape(str(n.get("author", "")))}</b> — '
                        f'<small>{html.escape(str(n.get("ts", "")))}</small><br>{html.escape(str(n.get("text", ""))).replace(chr(10), "<br>")}</div>',
                        unsafe_allow_html=True,
                    )
                    if st.button("🗑️", key=f"del_note_{ri}_v1111"):
                        if 0 <= ri < len(studio["notes"]):
                            studio["notes"].pop(ri)
                            _call_if_exists("_save_studio", studio)
                            st.rerun()
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══ 📚 المراجع ═══
if "📚 المراجع" in tab_map:
    with tab_map["📚 المراجع"]:
        try:
            st.markdown('<div class="section-title">📚 المراجع</div>', unsafe_allow_html=True)
            st.markdown("### 🎯 مراجع حسب الحالة")
            ref_animal = st.selectbox(
                "اختر الحيوان:",
                ["أبقار", "أغنام", "ماعز", "إبل", "خيول", "دواجن", "سمان", "أسماك", "أرانب"],
                key="ref_animal_v1111",
            )
            ref_prod_map = {
                "أبقار": ["حليب_عالي", "حليب_متوسط", "حليب_منخفض", "تسمين_مكثف", "تسمين_عادي", "حمل_أخير", "صيانة"],
                "أغنام": ["تسمين_مكثف", "تسمين_عادي", "حملان_تيد", "مرضعات", "حامل_أخير", "حامل_متوسط", "صيانة"],
                "ماعز": ["تسمين_جديان", "تيوس", "حلابة_عالي", "حلابة_متوسط", "حامل_أخير", "صيانة"],
                "إبل": ["نمو", "تسمين", "حليب", "سباق", "صيانة"],
                "خيول": ["رياضة_مكثف", "رياضة_عادي", "نمو_أمهار", "مرضعات", "صيانة", "مربط"],
                "دواجن": ["لاحم", "بياض"],
                "سمان": ["تسمين", "بياض"],
                "أسماك": ["بادئ زريعة", "نمو", "تسمين"],
                "أرانب": ["تسمين", "حليب", "صيانة"],
            }
            ref_prod = st.selectbox("نوع الإنتاج:", ref_prod_map.get(ref_animal, ["عام"]), key="ref_prod_v1111")

            refs = _call_if_exists("get_references", ref_animal, ref_prod, default={}) or {}
            eqs = _call_if_exists("get_reference_equations", ref_animal, ref_prod, default={}) or {}

            st.markdown(
                f"""<div class="physio-card">
                <h4>📖 المرجع الأساسي</h4>
                <p style="color:#1a237e; font-size:1.15rem; font-weight:700; margin:0;">{html.escape(str(refs.get('primary', '—')))}</p>
                <p style="color:#555; margin:8px 0 0 0;">📑 <b>الجدول:</b> {html.escape(str(refs.get('table', '—')))}</p>
            </div>""",
                unsafe_allow_html=True,
            )

            if eqs:
                st.markdown("### 📐 المعادلات المرجعية")
                eq_data = [{"المؤشر": k, "المعادلة": v} for k, v in eqs.items() if k not in ("source", "example")]
                if eq_data:
                    st.table(pd.DataFrame(eq_data))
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
            st.markdown('<div class="section-title">📖 دليل المستخدم</div>', unsafe_allow_html=True)
            app_n = _g("APP_NAME", "تاور نولجي")
            app_v = _g("APP_VERSION", "11.11.0")
            oils_cnt = len(_call_if_exists("get_oil_ingredients", default={}) or {})
            wa_num = _g("WHATSAPP_NUMBER", "")
            own_mail = _g("OWNER_EMAIL", "")
            dua_f = _g("DUA_FULL", "")

            st.markdown(
                f"""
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
"""
            )
        except Exception as e:
            st.error(f"⚠️ {e}")


# ═══════════════════════════════════════════════════════════════════════
# التذييل
# ═══════════════════════════════════════════════════════════════════════
_app_ver = _g("APP_VERSION", "11.11.0")
st.markdown(
    f'<div class="mini-signature">🌾 {html.escape(str(_g("APP_NAME", "تاور نولجي")))} v{html.escape(str(_app_ver))} | {html.escape(str(_g("SUPERVISOR", "")))} © 2026</div>',
    unsafe_allow_html=True,
)
if _g("DUA_SHORT", ""):
    st.markdown(f'<div class="dua-fixed-banner">🤲 {html.escape(str(_g("DUA_SHORT", "")))} 🤲</div>', unsafe_allow_html=True)
st.markdown("</div>", unsafe_allow_html=True)
