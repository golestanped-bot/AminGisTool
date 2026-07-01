# -*- coding: utf-8 -*-
"""
core_engine.py
منطق اصلی تابع run_processing_v819.
"""

# =========================
# پارت 1: import ها
# =========================
import math
from qgis.core import QgsFeatureRequest, QgsApplication
from qgis.PyQt.QtCore import QVariant

from .core_helpers import (
    normalize_text,
    generate_sql_variations,
    find_real_field_name,
    parse_gis_date,
    persian_to_ordinal,
    get_layer_part,
    safe_float,
    compute_expected_gis_count,
)
from .core_settings import load_settings
from .core_rules import build_rules_map


# =========================
# پارت 2: کش کردن لایه‌های GIS
# =========================
def cache_gis_layers(needed_layers,needed_fields, district_filter,
                     POSSIBLE_DIST_FIELDS, POSSIBLE_PROJ_FIELDS,
                     POSSIBLE_INSERT_FIELDS, POSSIBLE_UPDATE_FIELDS,
                     POSSIBLE_ACT_LEN_FIELDS, POSSIBLE_CALC_FIELDS):
    """
    مرحله CACHING - همان بخش 4 کد اصلی.
    """
    dist_clean = normalize_text(district_filter)
    gis_cache = {}
    sql_list = ""
    if dist_clean:
        d_vars = generate_sql_variations(dist_clean)
        sql_list = ", ".join([f"'{x}'" for x in d_vars])

    for lname in needed_layers:
        lyr = get_layer_part(lname)
        if not lyr:
            continue

        real_dist = find_real_field_name(lyr, POSSIBLE_DIST_FIELDS)
        real_pid = find_real_field_name(lyr, POSSIBLE_PROJ_FIELDS)
        if not real_dist or not real_pid:
            continue

        req = QgsFeatureRequest()
        if dist_clean:
            req.setFilterExpression(f"\"{real_dist}\" IN ({sql_list})")
        req.setFlags(QgsFeatureRequest.NoGeometry)

        gis_cache[lname] = {
            'data': {},
            'fields': {
                'pid': real_pid, 'dist': real_dist,
                'ins': find_real_field_name(lyr, POSSIBLE_INSERT_FIELDS),
                'upd': find_real_field_name(lyr, POSSIBLE_UPDATE_FIELDS),
                'act': find_real_field_name(lyr, POSSIBLE_ACT_LEN_FIELDS),
                'cal': find_real_field_name(lyr, POSSIBLE_CALC_FIELDS)
            }
        }
        field_indexes = []

        field_names = []

        for fld in lyr.fields():
            if fld.name() in needed_fields.get(lname, set()):
                field_names.append(fld.name())

        req.setSubsetOfAttributes(field_names, lyr.fields())
        idx_pid = lyr.fields().indexOf(real_pid)
        for feat in lyr.getFeatures(req):
            pid_val = str(feat.attributes()[idx_pid]).strip()
            if pid_val not in gis_cache[lname]['data']:
                gis_cache[lname]['data'][pid_val] = []
            gis_cache[lname]['data'][pid_val].append(feat)

    return gis_cache, dist_clean


# =========================
# پارت 3: پردازش اصلی درخواست‌ها
# =========================
def process_requests(
        l_req, l_sen, l_set,
        s_date_str, e_date_str,
        district_filter, progress_callback,
        POSSIBLE_PROJ_FIELDS, POSSIBLE_DIST_FIELDS, POSSIBLE_INSERT_FIELDS,
        POSSIBLE_UPDATE_FIELDS, POSSIBLE_ACT_LEN_FIELDS, POSSIBLE_CALC_FIELDS,
        POSSIBLE_REQ_DATE, POSSIBLE_K_CODE, POSSIBLE_NO, POSSIBLE_DK,
        POSSIBLE_FINISH, POSSIBLE_UNIT, POSSIBLE_STATUS,
        POSSIBLE_GIS_COUNT, POSSIBLE_DELAY):

    # =========================
    # پارت 3-1: بارگذاری تنظیمات و قوانین
    # =========================
    whitelist, holidays = load_settings(l_set)
    rules_map, needed_layers, needed_fields = build_rules_map(l_sen)

    # =========================
    # پارت 3-2: مرحله caching
    # =========================
    if progress_callback:
        progress_callback(20)

    gis_cache, dist_clean = cache_gis_layers(
        needed_layers, needed_fields, district_filter,
        POSSIBLE_DIST_FIELDS, POSSIBLE_PROJ_FIELDS,
        POSSIBLE_INSERT_FIELDS, POSSIBLE_UPDATE_FIELDS,
        POSSIBLE_ACT_LEN_FIELDS, POSSIBLE_CALC_FIELDS
    )

    # =========================
    # پارت 3-3: آماده‌سازی برای پردازش
    # =========================
    if progress_callback:
        progress_callback(40)

    req_fields = l_req.fields()

    # Map fields
    fn_stat = find_real_field_name(l_req, POSSIBLE_STATUS)
    idx_stat = req_fields.indexOf(fn_stat) if fn_stat else -1

    fn_cgis = find_real_field_name(l_req, POSSIBLE_GIS_COUNT)
    idx_cgis = req_fields.indexOf(fn_cgis) if fn_cgis else -1

    fn_ins = find_real_field_name(l_req, POSSIBLE_INSERT_FIELDS)
    idx_ins = req_fields.indexOf(fn_ins) if fn_ins else -1

    fn_del = find_real_field_name(l_req, POSSIBLE_DELAY)
    idx_del = req_fields.indexOf(fn_del) if fn_del else -1

    fn_req_date = find_real_field_name(l_req, POSSIBLE_REQ_DATE)
    idx_req_date = req_fields.indexOf(fn_req_date) if fn_req_date else -1

    fn_req_dist = find_real_field_name(l_req, POSSIBLE_DIST_FIELDS)
    idx_req_dist = req_fields.indexOf(fn_req_dist) if fn_req_dist else -1

    fn_req_pid = find_real_field_name(l_req, POSSIBLE_PROJ_FIELDS)
    idx_req_pid = req_fields.indexOf(fn_req_pid) if fn_req_pid else -1

    fn_kc = find_real_field_name(l_req, POSSIBLE_K_CODE)
    idx_kc = req_fields.indexOf(fn_kc) if fn_kc else -1

    fn_no = find_real_field_name(l_req, POSSIBLE_NO)
    idx_no = req_fields.indexOf(fn_no) if fn_no else -1

    fn_dk = find_real_field_name(l_req, POSSIBLE_DK)
    idx_req_dk = req_fields.indexOf(fn_dk) if fn_dk else -1

    fn_fin = find_real_field_name(l_req, POSSIBLE_FINISH)
    idx_fin = req_fields.indexOf(fn_fin) if fn_fin else -1

    fn_unit = find_real_field_name(l_req, POSSIBLE_UNIT)
    idx_unit = req_fields.indexOf(fn_unit) if fn_unit else -1

    updates = {}
    deletes = []

    all_feats = list(l_req.getFeatures())
    total_count = len(all_feats)

    # =========================
    # پارت 3-4: تبدیل تاریخ‌های ورودی
    # =========================
    try:
        s_int = int(s_date_str)
    except:
        s_int = 0
    try:
        e_int = int(e_date_str)
    except:
        e_int = 99999999

    # =========================
    # پارت 3-5: حلقه اصلی پردازش عوارض
    # =========================
    for i, feat in enumerate(all_feats):
        if i % 50 == 0:
            if progress_callback:
                progress_callback(40 + int(i / total_count * 55))
            QgsApplication.processEvents()

        attrs = feat.attributes()
        fid = feat.id()

        # =========================
        # پارت 3-5-1: فیلترهای اولیه
        # =========================

        # اگر status = 1 است، رد شو
        if idx_stat != -1 and attrs[idx_stat] == 1:
            continue

        # فیلتر تاریخ درخواستی
        if idx_req_date != -1:
            d = parse_gis_date(attrs[idx_req_date])
            if d > 0 and not (s_int <= d <= e_int):
                continue

        # فیلتر district
        req_dist_val = normalize_text(attrs[idx_req_dist]) if idx_req_dist != -1 else ""
        if dist_clean and req_dist_val != dist_clean:
            continue

        # whitelist بر اساس dk
        if idx_req_dk != -1 and str(attrs[idx_req_dk]).strip() in whitelist:
            deletes.append(fid)
            continue

        r_pid = str(attrs[idx_req_pid]).strip() if idx_req_pid != -1 else ""
        r_kc = str(attrs[idx_kc]).strip() if idx_kc != -1 else ""

        if r_kc not in rules_map:
            continue

        # --- Robust Count Parsing ---
        r_no = 0.0
        if idx_no != -1:
            r_no = safe_float(attrs[idx_no], default=0.0)
        # -----------------------------

        r_fin = parse_gis_date(attrs[idx_fin]) if idx_fin != -1 else 0
        r_unit = normalize_text(attrs[idx_unit]) if idx_unit != -1 else ""

        # =========================
        # پارت 3-5-2: متغیرهای کنترل وضعیت
        # =========================
        found_proj = False
        found_attr = False
        total_raw_gis_count = 0.0
        gis_qty_display = 0.0

        valid_dates = []
        backup_dates = []

        is_cable_layer = False
        is_line_layer = False
        current_zarib = 1.0

        # =========================
        # پارت 3-5-3: بررسی قوانین روی لایه‌های مورد نیاز
        # =========================
        for rule in rules_map[r_kc]:
            lname = rule['layer']
            current_zarib = rule['zarib']
            if lname not in gis_cache:
                continue

            if "کابل" in lname:
                is_cable_layer = True
            if "خط" in lname and "هوایی" in lname:
                is_line_layer = True

            cache_info = gis_cache[lname]
            c_data = cache_info['data']
            c_flds = cache_info['fields']

            if r_pid in c_data:
                all_pid_feats = c_data[r_pid]
                feats = []
                idx_gis_dist = -1
                if c_flds['dist'] and all_pid_feats:
                    idx_gis_dist = all_pid_feats[0].fields().indexOf(c_flds['dist'])

                for gf in all_pid_feats:
                    if idx_gis_dist != -1:
                        gis_dist_val = normalize_text(gf.attributes()[idx_gis_dist])
                        if gis_dist_val != req_dist_val:
                            continue
                    feats.append(gf)

                if not feats:
                    continue

                found_proj = True

                # =========================
                # پارت 3-5-4: جمع‌آوری تاریخ‌های پشتیبان
                # =========================
                # Backup dates (برای همه feats)
                for f in feats:
                    d1 = 0
                    d2 = 0
                    if c_flds['ins']:
                        d1 = parse_gis_date(f.attributes()[f.fields().indexOf(c_flds['ins'])])
                    if c_flds['upd']:
                        d2 = parse_gis_date(f.attributes()[f.fields().indexOf(c_flds['upd'])])
                    if d1 > 0:
                        backup_dates.append(d1)
                    if d2 > 0:
                        backup_dates.append(d2)

                # =========================
                # پارت 3-5-5: فیلتر بر اساس rule checks
                # =========================
                valid_feats = []
                for f in feats:
                    match = True
                    for col, val in rule['checks']:
                        idx_c = f.fields().indexOf(col)
                        if idx_c == -1 or normalize_text(f.attributes()[idx_c]) != val:
                            match = False
                            break
                    if match:
                        valid_feats.append(f)

                if valid_feats:
                    found_attr = True

                    # =========================
                    # پارت 3-5-6: محاسبه مقدار GIS
                    # =========================
                    is_len_based = ("متر" in r_unit) or is_cable_layer or is_line_layer
                    layer_qty = 0.0

                    if is_len_based:
                        for vf in valid_feats:
                            val = 0
                            if c_flds['act']:
                                idx_a = vf.fields().indexOf(c_flds['act'])
                                if idx_a != -1:
                                    try:
                                        val = float(vf.attributes()[idx_a] or 0)
                                    except:
                                        val = 0
                            if val == 0 and c_flds['cal']:
                                idx_c2 = vf.fields().indexOf(c_flds['cal'])
                                if idx_c2 != -1:
                                    try:
                                        val = float(vf.attributes()[idx_c2] or 0)
                                    except:
                                        val = 0
                            layer_qty += val
                    else:
                        layer_qty = len(valid_feats)

                    total_raw_gis_count += layer_qty

                    if rule['zarib'] not in [0, 1]:
                        gis_qty_display += (layer_qty / rule['zarib'])
                    else:
                        gis_qty_display += layer_qty

                    # valid_dates
                    for vf in valid_feats:
                        d1 = 0
                        d2 = 0
                        if c_flds['ins']:
                            d1 = parse_gis_date(vf.attributes()[vf.fields().indexOf(c_flds['ins'])])
                        if c_flds['upd']:
                            d2 = parse_gis_date(vf.attributes()[vf.fields().indexOf(c_flds['upd'])])
                        if d1 > 0:
                            valid_dates.append(d1)
                        if d2 > 0:
                            valid_dates.append(d2)

        # =========================
        # پارت 3-6: منطق نهایی تعیین status
        # =========================
        # --- FINAL STATUS LOGIC ---
        stat = 4
        if found_proj:
            stat = 3
            if found_attr:
                if is_cable_layer or is_line_layer:
                    target = total_raw_gis_count
                    if is_cable_layer:
                        lower = target * 0.95
                        upper = (target + 5) * 1.05
                    else:
                        lower = target * 0.90
                        upper = target * 1.10

                    if lower <= r_no <= upper:
                        stat = 1
                    else:
                        stat = 2
                else:
                    # Countable Logic (با حفظ منطق 0.33 و 2 و غیره)
                    expected_gis_count, force_status_1 = compute_expected_gis_count(
                        r_no, current_zarib
                    )

                    if force_status_1:
                        stat = 1
                        if total_raw_gis_count == 0:
                            gis_qty_display = 0
                    else:
                        if total_raw_gis_count >= expected_gis_count:
                            stat = 1
                        else:
                            stat = 2

            if not found_attr:
                if abs(current_zarib - 0.33) < 0.05:
                    expected = math.floor(r_no / 3)
                    if expected < 1:
                        stat = 1
                        gis_qty_display = 0

        # =========================
        # پارت 3-7: محاسبه تاریخ نهایی و تأخیر
        # =========================
        # --- Date & Delay ---
        final_date_list = valid_dates if valid_dates else backup_dates
        final_date = max(final_date_list) if final_date_list else 0

        final_delay = None
        if stat != 4 and final_date > 0 and r_fin > 0:
            if final_date > r_fin:
                d1 = persian_to_ordinal(final_date)
                d2 = persian_to_ordinal(r_fin)
                h_cnt = sum(1 for h in holidays if d2 < h < d1)
                final_delay = max(0, d1 - d2 - h_cnt)
            else:
                final_delay = 0

        # =========================
        # پارت 3-8: ساخت نقشه تغییرات خروجی
        # =========================
        att_map = {}
        if idx_stat != -1:
            att_map[idx_stat] = stat

        if stat != 4:
            if idx_cgis != -1:
                att_map[idx_cgis] = float(gis_qty_display)
            if idx_ins != -1 and final_date > 0:
                att_map[idx_ins] = str(final_date)
            if idx_del != -1 and final_delay is not None:
                att_map[idx_del] = int(final_delay)

        updates[fid] = att_map

    # =========================
    # پارت 4: خروجی نهایی
    # =========================
    return updates, deletes