"""
arabic_text_utils.py
أدوات مساعدة لتشكيل النصوص العربية وعرضها في ReportLab،
وتعقيم النصوص للـ XML، وتطبيع النصوص المستخرجة من ملفات PDF.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable, List, Optional

import arabic_reshaper
from bidi.algorithm import get_display

# نطاقات التشكيل والحركات العربية لإزالتها عند الفحص أو المطابقة
_ARABIC_DIACRITICS_RE = re.compile(r"[\u064B-\u065F\u0670\u06D6-\u06ED]")
_TATWEEL_RE = re.compile(r"\u0640+")
_ARABIC_LETTERS_RE = re.compile(r"[\u0600-\u06FF]")
_LATIN_DIGITS_RE = re.compile(r"[A-Za-z0-9]")
_MULTI_SPACE_RE = re.compile(r"\s+")


def _build_reshaper(language: Optional[str] = None) -> arabic_reshaper.ArabicReshaper:
    """يبني مهيئ تشكيل عربي يدعم الحروف والأرقام بسلاسة."""
    config = {
        "delete_harakat": False,
        "support_ligatures": True,
        "shift_harakat_position": False,
    }
    if language:
        config["language"] = language
    return arabic_reshaper.ArabicReshaper(configuration=config)


_DEFAULT_RESHAPER = _build_reshaper()


def escape_xml_text(text: Optional[str]) -> str:
    """يعقّم الرموز الخاصة قبل إدراج النص داخل ReportLab Paragraph."""
    if not text:
        return ""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def reshape_arabic(
    text: Optional[str],
    *,
    escape_xml: bool = False,
    preserve_newlines: bool = False,
) -> str:
    """
    يشكّل النص العربي ويعيد ترتيبه للعرض الصحيح (RTL/BiDi) داخل ReportLab.
    - preserve_newlines: إذا كانت True يعالج كل سطر على حدة للحفاظ على فواصل الأسطر.
    """
    if not text:
        return ""

    raw = str(text)
    if preserve_newlines:
        lines = raw.splitlines()
        return "\n".join(
            reshape_arabic(line, escape_xml=escape_xml, preserve_newlines=False)
            for line in lines
        )

    reshaped = _DEFAULT_RESHAPER.reshape(raw)
    displayed = get_display(reshaped)
    return escape_xml_text(displayed) if escape_xml else displayed


def strip_arabic_diacritics(text: Optional[str], *, remove_tatweel: bool = True) -> str:
    """يزيل التشكيل والمد (التطويل) لتوحيد النصوص في البحث والمطابقة."""
    if not text:
        return ""
    cleaned = _ARABIC_DIACRITICS_RE.sub("", str(text))
    if remove_tatweel:
        cleaned = _TATWEEL_RE.sub("", cleaned)
    return cleaned


def looks_reversed_arabic(text: Optional[str]) -> bool:
    """
    تقدير سريع لاحتمال انعكاس النص العربي المستخرج من PDF.
    يُستخدم كإشارة تشخيصية وليس حكماً مطلقاً.
    """
    if not text:
        return False
    sample = _MULTI_SPACE_RE.sub(" ", str(text)).strip()
    if len(sample) < 6:
        return False

    arabic_count = len(_ARABIC_LETTERS_RE.findall(sample))
    if arabic_count < 4:
        return False

    # إذا كان النص يبدأ بعلامات ترقيم ختامية أو أرقام معكوسة مع أحرف عربية كثيرة
    reversed_score = 0
    if sample[0] in ".،؛:!?)]}":
        reversed_score += 1
    if sample[-1] in "([{":
        reversed_score += 1
    if re.search(r"\d+\s*[-+/%]", sample[::-1]):
        reversed_score += 1
    return reversed_score >= 2


def normalize_extracted_arabic(
    text: Optional[str],
    *,
    include_reversed_variant: bool = True,
    strip_diacritics: bool = True,
) -> str:
    """
    يطبّع النص العربي المستخرج من PDF عبر pypdf/pdfplumber:
    1) توحيد Unicode (NFKC) وإزالة التشكيل.
    2) ضغط المسافات الزائدة.
    3) إرفاق نسخة معكوسة اختيارياً لالتقاط البصمات أو العبارات المقلوبة في الفحص.
    """
    if not text:
        return ""

    normalized = unicodedata.normalize("NFKC", str(text))
    if strip_diacritics:
        normalized = strip_arabic_diacritics(normalized, remove_tatweel=True)
    cleaned = _MULTI_SPACE_RE.sub(" ", normalized).strip()

    if not include_reversed_variant:
        return cleaned

    reversed_cleaned = _MULTI_SPACE_RE.sub(" ", cleaned[::-1]).strip()
    if reversed_cleaned and reversed_cleaned != cleaned:
        return f"{cleaned}\n{reversed_cleaned}"
    return cleaned


def prepare_lines_for_pdf(lines: Iterable[str], *, escape_xml: bool = True) -> List[str]:
    """يحوّل قائمة أسطر نصية إلى صيغة جاهزة للعرض في ReportLab."""
    return [reshape_arabic(line, escape_xml=escape_xml, preserve_newlines=False) for line in lines]


if __name__ == "__main__":
    sample_ar = "تقرير مراجعة العليقة — كسبة بذرة زهرة الشمس (0.9%)"
    reshaped_sample = reshape_arabic(sample_ar, escape_xml=True)
    extracted_sample = "  تَقرِيرُ   مُراجَعَةِ   العَلِيقَةِ  "
    norm_sample = normalize_extracted_arabic(extracted_sample, include_reversed_variant=False)

    print("Original :", sample_ar)
    print("Reshaped :", reshaped_sample)
    print("Normalized:", norm_sample)
    print("Reversed? :", looks_reversed_arabic(".ةقيلعلا ةعجارم ريرقت"))
