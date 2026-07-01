# -*- coding: utf-8 -*-
"""
core_processor.py
V8.20 FINAL ROBUST - ENGINEER AMIN (JORJANI)
Refactored into multiple modules بدون تغییر در منطق و خروجی.
"""

from qgis.core import QgsProject
from .core_helpers import get_layer_part
from .core_engine import process_requests


def run_processing_v819(ui_instance, s_date_str, e_date_str, district_filter, progress_callback):
    """
    V8.20 Logic Implementation - Robust Type Casting & Field Mapping.
    نسخه refactor شده، اما رابط و منطق مثل نسخه اصلی است.
    """
    # 1. SETUP
    LYR_REQ_NAME = "اقلام درخواستی"
    LYR_SENSITIVE_NAME = "اقلام حساس"
    LYR_SETTINGS_NAME = "تنظیمات"

    # Global Field Dictionaries
    POSSIBLE_PROJ_FIELDS = ["proj_id", "project_id", "code_proj", "id_proj"]
    POSSIBLE_DIST_FIELDS = ["dist_name", "distname", "district", "region", "name_man"]
    POSSIBLE_INSERT_FIELDS = ["insert_date_logical", "insert_date", "insert_dat", "created_date", "date_insert", "insertdate"]
    POSSIBLE_UPDATE_FIELDS = ["update_date_logical", "update_date", "update_dat", "last_edited_date"]
    POSSIBLE_ACT_LEN_FIELDS = ["act_length", "length_act", "actual_len", "len_act","act_len"]
    POSSIBLE_CALC_FIELDS = ["calculated", "calc_len", "len_cal"]

    # Request Layer Specific Fields
    POSSIBLE_REQ_DATE = ["req_date", "date_req", "tarikh_darkhast", "تاریخ درخواست"]
    POSSIBLE_K_CODE = ["k_code", "code_kala", "kala_code", "code"]
    POSSIBLE_NO = ["no", "count_req", "count", "tedad", "number"]
    POSSIBLE_DK = ["dk_no", "dk_code", "code_dk"]
    POSSIBLE_FINISH = ["finish_date", "end_date", "date_end"]
    POSSIBLE_UNIT = ["k_unit", "unit", "vahed"]
    POSSIBLE_STATUS = ["status", "vaziat"]
    POSSIBLE_GIS_COUNT = ["count_gis", "gis_count", "tedad_gis"]
    POSSIBLE_DELAY = ["delay", "takhir"]

    l_req = get_layer_part(LYR_REQ_NAME)
    l_sen = get_layer_part(LYR_SENSITIVE_NAME)
    l_set = get_layer_part(LYR_SETTINGS_NAME)

    if not (l_req and l_sen and l_set):
        raise Exception("لایه های مورد نیاز (درخواستی، حساس یا تنظیمات) یافت نشدند.")

    if progress_callback:
        progress_callback(5)

    # پردازش اصلی در core_engine
    updates, deletes = process_requests(
        l_req, l_sen, l_set,
        s_date_str, e_date_str,
        district_filter, progress_callback,
        POSSIBLE_PROJ_FIELDS, POSSIBLE_DIST_FIELDS, POSSIBLE_INSERT_FIELDS,
        POSSIBLE_UPDATE_FIELDS, POSSIBLE_ACT_LEN_FIELDS, POSSIBLE_CALC_FIELDS,
        POSSIBLE_REQ_DATE, POSSIBLE_K_CODE, POSSIBLE_NO, POSSIBLE_DK,
        POSSIBLE_FINISH, POSSIBLE_UNIT, POSSIBLE_STATUS,
        POSSIBLE_GIS_COUNT, POSSIBLE_DELAY
    )

    # 6. COMMIT
    if progress_callback:
        progress_callback(95)

    l_req.startEditing()
    if deletes:
        l_req.deleteFeatures(deletes)
    for fid, atts in updates.items():
        l_req.changeAttributeValues(fid, atts)
    l_req.commitChanges()

    if progress_callback:
        progress_callback(100)
