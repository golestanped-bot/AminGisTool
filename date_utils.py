# -*- coding: utf-8 -*-

"""
date_utils.py

توابع کمکی تاریخ شمسی
بدون نیاز به نصب هیچ کتابخانه‌ای

فرمت تاریخ‌ها:
YYYYMMDD
مثال:
14050101
"""


# ==========================================================
# Imports
# ==========================================================

from datetime import datetime, timedelta


# ==========================================================
# Gregorian -> Jalali
# ==========================================================

def gregorian_to_jalali(gy, gm, gd):
    """
    تبدیل تاریخ میلادی به شمسی

    ورودی:
        gy, gm, gd

    خروجی:
        (jy, jm, jd)
    """

    g_d_m = [0, 31, 59, 90, 120, 151,
             181, 212, 243, 273, 304, 334]

    if gy > 1600:
        jy = 979
        gy -= 1600
    else:
        jy = 0
        gy -= 621

    gy2 = gy + 1 if gm > 2 else gy

    days = (
        365 * gy
        + (gy2 + 3) // 4
        - (gy2 + 99) // 100
        + (gy2 + 399) // 400
        - 80
        + gd
        + g_d_m[gm - 1]
    )

    jy += 33 * (days // 12053)
    days %= 12053

    jy += 4 * (days // 1461)
    days %= 1461

    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365

    if days < 186:
        jm = 1 + days // 31
        jd = 1 + (days % 31)
    else:
        jm = 7 + (days - 186) // 30
        jd = 1 + ((days - 186) % 30)

    return jy, jm, jd


# ==========================================================
# Formatting
# ==========================================================

def format_jalali(jy, jm, jd):
    """
    تبدیل به رشته 14050125
    """

    return f"{jy:04d}{jm:02d}{jd:02d}"


# ==========================================================
# Today
# ==========================================================

def today_jalali():
    """
    تاریخ امروز شمسی

    خروجی:
        14050125
    """

    now = datetime.now()

    jy, jm, jd = gregorian_to_jalali(
        now.year,
        now.month,
        now.day
    )

    return format_jalali(jy, jm, jd)


# ==========================================================
# Yesterday
# ==========================================================

def yesterday_jalali():
    """
    تاریخ دیروز شمسی

    خروجی:
        14050124
    """

    dt = datetime.now() - timedelta(days=1)

    jy, jm, jd = gregorian_to_jalali(
        dt.year,
        dt.month,
        dt.day
    )

    return format_jalali(jy, jm, jd)


# ==========================================================
# First day of current Jalali year
# ==========================================================

def first_day_of_current_jalali_year():
    """
    اولین روز سال شمسی جاری

    خروجی:
        14050101
    """

    today = datetime.now()

    jy, _, _ = gregorian_to_jalali(
        today.year,
        today.month,
        today.day
    )

    return f"{jy:04d}0101"


# ==========================================================
# Default Date Range
# ==========================================================

def get_default_date_range():
    """
    بازه پیش‌فرض

    شروع:
        اول سال شمسی جاری

    پایان:
        دیروز

    خروجی:
        start_date, end_date
    """

    return (
        first_day_of_current_jalali_year(),
        yesterday_jalali()
    )