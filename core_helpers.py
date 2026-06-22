# -*- coding: utf-8 -*-
"""
core_helpers.py
کدهای کمکی عمومی که در فایل‌های دیگر استفاده می‌شود.
"""

import math
from qgis.core import QgsProject
from qgis.PyQt.QtCore import QDate, QDateTime, QVariant

# ================= HELPER FUNCTIONS =================

def normalize_text(text):
    if text is None or text == QVariant():
        return ""
    return str(text).strip().replace('ي', 'ی').replace('ك', 'ک')


def generate_sql_variations(text):
    if not text:
        return []
    variations = set()
    variations.add(text)
    variations.add(text.replace('ی', 'ي'))
    variations.add(text.replace('ک', 'ك'))
    variations.add(text.replace('ی', 'ي').replace('ک', 'ك'))
    return list(variations)


def find_real_field_name(layer, possible_names):
    if not layer:
        return None
    field_names = [f.name().lower() for f in layer.fields()]
    for possible in possible_names:
        if possible.lower() in field_names:
            return layer.fields()[field_names.index(possible.lower())].name()
    return None


def parse_gis_date(value):
    if value is None or value == QVariant() or str(value).strip() == '':
        return 0
    if isinstance(value, (QDate, QDateTime)):
        if isinstance(value, QDateTime):
            value = value.date()
        if value.isValid():
            return int(value.toString("yyyyMMdd"))

    s_val = str(value).strip().replace('/', '').replace('-', '').replace('.', '')
    try:
        if s_val.isdigit() and len(s_val) >= 8:
            return int(s_val[:8])
    except:
        pass
    return 0


def persian_to_ordinal(date_int):
    try:
        d_str = str(int(date_int))
        if len(d_str) != 8:
            return 0
        y = int(d_str[:4])
        m = int(d_str[4:6])
        d = int(d_str[6:8])
        days_in_months = [0, 31, 62, 93, 124, 155, 186, 216, 246, 276, 306, 336]
        if m < 1 or m > 12:
            return 0
        day_of_year = days_in_months[m - 1] + d
        return (y * 365) + day_of_year
    except:
        return 0


def get_layer_part(name_part):
    """
    ابتدا تطابق دقیق نام لایه را پیدا می‌کند.
    اگر پیدا نشد سراغ تطابق جزئی می‌رود.
    این کار جلوی انتخاب اشتباه لایه‌هایی مثل
    'ثابت برقگیر' به جای 'برقگیر' را می‌گیرد.
    """

    if not name_part:
        return None

    target = normalize_text(name_part).strip()

    layers = list(QgsProject.instance().mapLayers().values())

    # ==================================================
    # مرحله 1 : تطابق دقیق نرمال شده
    # ==================================================
    for lyr in layers:
        lyr_name = normalize_text(lyr.name()).strip()

        if lyr_name == target:
            return lyr

    # ==================================================
    # مرحله 2 : تطابق دقیق خام
    # ==================================================
    for lyr in layers:
        if lyr.name().strip() == str(name_part).strip():
            return lyr

    # ==================================================
    # مرحله 3 : تطابق جزئی (Fallback)
    # ==================================================
    partial_matches = []

    for lyr in layers:
        lyr_name = normalize_text(lyr.name()).strip()

        if target in lyr_name:
            partial_matches.append(lyr)

    if len(partial_matches) == 1:
        return partial_matches[0]

    # ==================================================
    # مرحله 4 : اگر چند گزینه پیدا شد
    # کوتاه‌ترین نام انتخاب شود
    # ==================================================
    if len(partial_matches) > 1:
        partial_matches.sort(key=lambda x: len(x.name().strip()))
        return partial_matches[0]

    return None


def safe_float(value, default=0.0):
    """
    تبدیل امن به float (برای جاهایی مثل r_no و zarib).
    """
    try:
        if value in [None, QVariant(), ""]:
            return default
        return float(value)
    except (ValueError, TypeError):
        return default


def compute_expected_gis_count(r_no, current_zarib):
    """
    منطق دقیق محاسبه expected_gis_count برای بخش Countable Logic
    همان منطق نسخه اصلی را نگه می‌دارد.
    """
    force_status_1 = False
    expected_gis_count = 0

    if abs(current_zarib - 0.33) < 0.05:
        expected_gis_count = math.floor(r_no / 3)
        if expected_gis_count < 1:
            force_status_1 = True
    elif abs(current_zarib - 2) < 0.05:
        expected_gis_count = int(r_no * 2)
    else:
        expected_gis_count = math.floor(r_no * current_zarib)

    return expected_gis_count, force_status_1
##############