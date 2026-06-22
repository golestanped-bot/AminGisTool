# -*- coding: utf-8 -*-
"""
core_settings.py
لود تنظیمات، whitelist و تعطیلات از لایه تنظیمات.
"""

from qgis.PyQt.QtCore import QVariant
from .core_helpers import parse_gis_date, persian_to_ordinal


def load_settings(l_set):
    """
    خروجی:
        whitelist: set از wc_list
        holidays: set از تاریخ‌های تعطیلات به صورت ordinal (خروجی persian_to_ordinal)
    """
    if not l_set:
        raise Exception("لایه تنظیمات یافت نشد.")

    whitelist = set()
    holidays = set()

    idx_wc = l_set.fields().indexOf("wc_list")
    idx_hol = l_set.fields().indexOf("hol_date")

    for f in l_set.getFeatures():
        if idx_wc >= 0 and f["wc_list"]:
            whitelist.add(str(f["wc_list"]).strip())

        if idx_hol >= 0 and f["hol_date"]:
            h = parse_gis_date(f["hol_date"])
            if h > 0:
                holidays.add(persian_to_ordinal(h))

    return whitelist, holidays
