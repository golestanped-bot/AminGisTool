# -*- coding: utf-8 -*-
"""
core_rules.py
لود قوانین از لایه اقلام حساس و ساخت ساختار rules_map و needed_layers.
"""

from qgis.PyQt.QtCore import QVariant
from .core_helpers import normalize_text, safe_float


def build_rules_map(l_sen):
    """
    خروجی:
        rules_map: dict با کلید k_code و مقدار list از rule dicts
        needed_layers: set از نام لایه‌های مورد نیاز
    rule dict:
        {
            'layer': ln,
            'zarib': z_val,
            'checks': [(field_name, normalized_value), ...]
        }
    """
    if not l_sen:
        raise Exception("لایه اقلام حساس یافت نشد.")

    rules_map = {}
    needed_layers = set()
    needed_fields = {}
    for f in l_sen.getFeatures():
        kc = str(f["k_code"]).strip()
        if not kc:
            continue

        # --- Robust Zarib Loading (همان منطق نسخه اصلی) ---
        raw_zarib = f["l_zarib"]
        try:
            if raw_zarib in [None, QVariant(), ""]:
                zarib = 1.0
            else:
                zarib = float(raw_zarib)
        except (ValueError, TypeError):
            zarib = 1.0
        if zarib == 0:
            zarib = 1.0
        # ---------------------------------------------------

        def make_rule(ln, z_val, f1, v1, f2, v2, f3, v3):
            if not ln:
                return None
            needed_layers.add(ln)

            if ln not in needed_fields:
                needed_fields[ln] = set()

            chk = []

            if f1:
                needed_fields[ln].add(str(f1))
                chk.append((f1, normalize_text(v1)))

            if f2:
                needed_fields[ln].add(str(f2))
                chk.append((f2, normalize_text(v2)))

            if f3:
                needed_fields[ln].add(str(f3))
                chk.append((f3, normalize_text(v3)))



            return {'layer': ln, 'zarib': z_val, 'checks': chk}

        rls = []
        r1 = make_rule(
            f["Layer 1"], zarib,
            f["Field 1"], f["Value 1"],
            f["Field 2"], f["Value 2"],
            f["Field 3"], f["Value 3"]
        )
        if r1:
            rls.append(r1)

        r2 = make_rule(
            f["Layer 2"], zarib,
            f["Field 4"], f["Value 4"],
            f["Field 5"], f["Value 5"],
            f["Field 6"], f["Value 6"]
        )
        if r2:
            rls.append(r2)

        if rls:
            if kc not in rules_map:
                rules_map[kc] = []
            rules_map[kc].extend(rls)
    

    for layer_name in needed_fields:

        needed_fields[layer_name].update([
            "proj_id",
            "project_id",
            "code_proj",
            "id_proj",

            "dist_name",
            "distname",
            "district",
            "region",
            "name_man",

            "insertdate",
            "insert_date",
            "insert_date_logical",
            "insert_dat",
            "created_date",
            "date_insert",

            "update_date",
            "update_date_logical",
            "update_dat",
            "last_edited_date",

            "act_length",
            "length_act",
            "actual_len",
            "len_act",
            "act_len",

            "calculated",
            "calc_len",
            "len_cal",
        ])
    return rules_map, needed_layers, needed_fields
