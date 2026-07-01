# -*- coding: utf-8 -*-
import os
import time
import concurrent.futures
from collections import defaultdict
from .date_utils import get_default_date_range
from datetime import datetime
from qgis.PyQt.QtCore import QLocale
from qgis.PyQt.QtCore import Qt, QDate, QDateTime, QVariant
from qgis.PyQt.QtGui import QPainter, QColor
from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QTableWidget, 
    QTableWidgetItem, QHeaderView, QComboBox, QMessageBox, QLineEdit, 
    QProgressBar, QFileDialog, QTabWidget, QScrollArea, QFrame
)
from qgis.core import (
    QgsProject, QgsFeatureRequest, QgsApplication, 
    QgsVectorFileWriter
)
from qgis.PyQt.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QBoxLayout, QPushButton, QLabel, QTableWidget,
    QTableWidgetItem, QHeaderView, QComboBox, QMessageBox, QLineEdit,
    QProgressBar, QFileDialog, QTabWidget, QScrollArea, QFrame
)
# --- IMPORT CORE PROCESSOR (V8.19) ---
try:
    from .core_processor import run_processing_v819
except ImportError:
    pass

# ================= HELPER FUNCTIONS (GLOBAL) =================
def create_rtl_layout(layout):
    layout.setDirection(QBoxLayout.Direction.RightToLeft)
    layout.setAlignment(Qt.AlignRight)
    return layout
def apply_rtl(widget):
    """
    اعمال راست به چپ روی تمام اجزای رابط کاربری
    """

    widget.setLayoutDirection(Qt.RightToLeft)

    for child in widget.findChildren(QWidget):
        child.setLayoutDirection(Qt.RightToLeft)
def normalize_text(text):
    if text is None or text == QVariant(): return ""
    return str(text).strip().replace('ي', 'ی').replace('ك', 'ک')

def generate_sql_variations(text):
    if not text: return []
    variations = set()
    variations.add(text)
    variations.add(text.replace('ی', 'ي'))
    variations.add(text.replace('ک', 'ك'))
    variations.add(text.replace('ی', 'ي').replace('ک', 'ك'))
    return list(variations)

def parse_gis_date(value):
    if value is None or value == QVariant() or str(value).strip() == '':
        return 0
    if isinstance(value, (QDate, QDateTime)):
        if isinstance(value, QDateTime): value = value.date()
        if value.isValid(): return int(value.toString("yyyyMMdd"))
    s_val = str(value).strip().replace('/', '').replace('-', '').replace('.', '')
    try:
        if s_val.isdigit() and len(s_val) >= 8:
            return int(s_val[:8])
    except: pass
    return 0

def persian_to_ordinal(date_int):
    try:
        d_str = str(int(date_int))
        if len(d_str) != 8: return 0
        y = int(d_str[:4]); m = int(d_str[4:6]); d = int(d_str[6:8])
        days_in_months = [0, 31, 62, 93, 124, 155, 186, 216, 246, 276, 306, 336]
        if m < 1 or m > 12: return 0
        day_of_year = days_in_months[m-1] + d
        return (y * 365) + day_of_year 
    except: return 0

def find_real_field_name(layer, possible_names):
    if not layer: return None
    field_names = [f.name().lower() for f in layer.fields()]
    for possible in possible_names:
        if possible.lower() in field_names:
            return layer.fields()[field_names.index(possible.lower())].name()
    return None

def get_status_message(status_code):
    try:
        code = int(status_code)
        if code == 4: return "کد پروژه یافت نشد "
        elif code == 3: return "عدم تطابق فیلد "
        elif code == 2: return "عدم تطابق تعداد "
        elif code == 1: return "تایید شده "
        else: return str(code)
    except: return str(status_code)

def get_gradient_color(index, total):
    if total <= 1: return "#2ecc71"
    ratio = index / (total - 1)
    if ratio < 0.5:
        local_ratio = ratio * 2
        r = int(46 + (241 - 46) * local_ratio)
        g = int(204 + (196 - 204) * local_ratio)
        b = int(113 + (15 - 113) * local_ratio)
    else:
        local_ratio = (ratio - 0.5) * 2
        r = int(241 + (231 - 241) * local_ratio)
        g = int(196 + (76 - 196) * local_ratio)
        b = int(15 + (60 - 15) * local_ratio)
    return f"rgb({r},{g},{b})"

# ================= UI CLASSES =================

class RotatedLabel(QLabel):
    def __init__(self, text, height=150, parent=None):
        super().__init__(text, parent)
        self.text_content = text
        self.setFixedWidth(60)
        self.setMinimumHeight(height)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(Qt.black)
        painter.translate(self.width() / 2, self.height())
        painter.rotate(-90)
        painter.drawText(0, 5, self.text_content)
        painter.end()

class VerticalBarChartWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QHBoxLayout(self)
        self.layout.setAlignment(Qt.AlignBottom | Qt.AlignLeft)
        self.layout.setSpacing(10)
        self.layout.setContentsMargins(20, 20, 20, 40)

    def clear_chart(self):
        while self.layout.count():
            item = self.layout.takeAt(0)
            widget = item.widget()
            if widget: widget.deleteLater()

    def plot_data(self, data, max_val_override=None):
        self.clear_chart()
        if not data: return

        max_score = max_val_override if max_val_override else data[0][1]
        if max_score == 0: max_score = 1
        
        max_bar_height = 300
        total_items = len(data)

        for rank, (label_text, score) in enumerate(data):
            bar_height = int(score / max_score * max_bar_height)
            bar_height = max(5, bar_height)

            bar_container = QWidget()
            bar_container.setFixedWidth(60)
            bar_layout = QVBoxLayout(bar_container)
            bar_layout.setAlignment(Qt.AlignBottom | Qt.AlignCenter)
            bar_layout.setSpacing(5)
            bar_layout.setContentsMargins(0,0,0,0)

        
            score_label = QLabel(f"{int(score)}")
            score_label.setAlignment(Qt.AlignCenter)
            score_label.setFixedHeight(30)
            score_label.setStyleSheet("""
                font-weight: bold;
                font-size: 12pt;
            """)
            bar_layout.addWidget(score_label, alignment=Qt.AlignCenter)
            bar = QFrame()
            bar.setFixedWidth(40)
            bar.setFixedHeight(bar_height)
            color = get_gradient_color(rank, total_items)
            bar.setStyleSheet(f"background-color: {color}; border-radius: 4px; border: 1px solid #555;")
            bar.setToolTip(f"{label_text}: {score}")

            name_label = RotatedLabel(f"{rank+1}-{label_text}", height=120)

            
            bar_layout.addWidget(bar)
            bar_layout.addWidget(name_label)
            self.layout.addWidget(bar_container)

# ================= MAIN LOGIC CLASS =================

class AminGisToolUILogic(QWidget):
    def __init__(self, iface, parent=None):
        super(AminGisToolUILogic, self).__init__(parent)
        self.iface = iface
        self.default_start_date, self.default_end_date = get_default_date_range()
        self.setLayoutDirection(Qt.RightToLeft)
        self.setLocale(QLocale(QLocale.Persian))
        
        self.main_layout = QVBoxLayout()
        self.main_layout.setDirection(QBoxLayout.Direction.RightToLeft)
        self.setLayout(self.main_layout)
        self.tabs = QTabWidget()
        self.tabs.setLayoutDirection(Qt.RightToLeft)
        self.tabs.tabBar().setLayoutDirection(Qt.RightToLeft)
        self.tab1 = QWidget()
        self.tab2 = QWidget()
        self.tab3 = QWidget()

        self.tabs.addTab(self.tab1, "اطلاعات ثبت اقلام")
        self.tabs.addTab(self.tab2, "عملکرد کاربران")
        self.tabs.addTab(self.tab3, "امتیاز انضباط")
        self.tabs.tabBar().setLayoutDirection(Qt.RightToLeft)
        self.setup_tab1()
        self.setup_tab2()
        self.setup_tab3()

        self.main_layout.addWidget(self.tabs)
        
        self.setStyleSheet("""
        QPushButton, QLabel, QComboBox, QLineEdit, QTableWidget, QTabBar {
        direction: rtl;
        }
        """)
        apply_rtl(self)
    # ================= TAB 1: UPDATE & EXCEL (UNCHANGED) =================
    def setup_tab1(self):
        layout = QVBoxLayout(self.tab1)
        self.tab1.setLayoutDirection(Qt.RightToLeft)

        # --- Row 1: District selection ---
        dist_layout = QHBoxLayout()
        dist_layout.setAlignment(Qt.AlignRight)
        
        lbl_dist = QLabel("انتخاب امور:")
        lbl_dist.setAlignment(Qt.AlignRight)

        self.t1_dist_combo = QComboBox()
        self.t1_dist_combo.addItem("کل استان", None)
        self.t1_dist_combo.setLayoutDirection(Qt.RightToLeft)

      #  btn_ref = QPushButton("🔄")
       # btn_ref.setFixedWidth(30)
        #btn_ref.clicked.connect(self.populate_districts_tab1)
        
        
        #dist_layout.addWidget(btn_ref)
        dist_layout.addWidget(self.t1_dist_combo)
        dist_layout.addWidget(lbl_dist)
        
        layout.addLayout(dist_layout)

        # --- Row 2: Date range ---
        date_layout = create_rtl_layout(QHBoxLayout())
        date_layout.setAlignment(Qt.AlignRight)

        self.t1_start = QLineEdit(self.default_start_date)
        self.t1_start.setPlaceholderText("شروع")
        self.t1_start.setAlignment(Qt.AlignRight)

        self.t1_end = QLineEdit(self.default_end_date)
        self.t1_end.setPlaceholderText("پایان")
        self.t1_end.setAlignment(Qt.AlignRight)

        lbl_from = QLabel("از:")
        lbl_from.setAlignment(Qt.AlignRight)

        lbl_to = QLabel("تا:")
        lbl_to.setAlignment(Qt.AlignRight)
        
        date_layout.addWidget(self.t1_end)
        date_layout.addWidget(lbl_to)
        
        date_layout.addWidget(self.t1_start)
        date_layout.addWidget(lbl_from)
        
        
        layout.addLayout(date_layout)

        # --- Row 3: Status filter ---
        self.t1_status_combo = QComboBox()
        self.t1_status_combo.setLayoutDirection(Qt.RightToLeft)
        self.t1_status_combo.addItems([
            "نواقض",
            "اقلام ثبت نشده",
            "عدم تطابق تعداد",
            "عدم تطابق فیلد",
            "همه رکوردها"
        ])

        lbl_filter = QLabel("فیلتر نمایش:")
        lbl_filter.setAlignment(Qt.AlignRight)

        layout.addWidget(lbl_filter)
        layout.addWidget(self.t1_status_combo)

        # --- Row 4: Action buttons ---
        btn_box = QHBoxLayout()

        btn_upd = QPushButton("پردازش")
        btn_upd.setStyleSheet("font-weight: bold; color: darkblue;")
        btn_upd.clicked.connect(self.run_update_tab1)

        btn_load = QPushButton("مشاهده ")
        btn_load.clicked.connect(self.load_data_tab1)

# فضای خالی در سمت چپ
        btn_box.addStretch()

# دکمه‌ها از سمت راست شروع شوند
        btn_box.addWidget(btn_upd)
        btn_box.addWidget(btn_load)

        layout.addLayout(btn_box)

        # --- Table ---
        self.t1_table = QTableWidget()
        self.t1_table.setColumnCount(9)
        self.t1_table.setHorizontalHeaderLabels([
            "نام کالا", "تعداد", "GIS تعداد", "کد پروژه",
            "تاریخ صورت وضعیت","GIS تاریخ", "تاخیر", "وضعیت"
        ,"مدیریت" ])
        layout.addWidget(self.t1_table)

        # --- Export ---
        btn_excel = QPushButton("خروجی اکسل (ذخیره لایه)")
        btn_excel.setStyleSheet("color: green;")
        btn_excel.setLayoutDirection(Qt.RightToLeft)
        btn_excel.clicked.connect(self.export_excel_tab1)
        layout.addWidget(btn_excel)

        # --- Progress ---
        self.t1_progress = QProgressBar()
        layout.addWidget(self.t1_progress)

        self.populate_districts_tab1()

    def get_layer_part(self, name_part):
        """
        اول تطابق دقیق نام لایه را پیدا می‌کند،
        بعد در صورت نبود، تطابق جزئی را به عنوان fallback استفاده می‌کند.
        این کار جلوی انتخاب اشتباه لایه‌هایی مثل 'ثابت برقگیر' به جای 'برقگیر' را می‌گیرد.
        """
        if not name_part:
            return None

        target = normalize_text(name_part).strip()
        if not target:
            return None

        layers = list(QgsProject.instance().mapLayers().values())

        # 1) تطابق دقیق نرمال‌شده
        for lyr in layers:
            lyr_name_norm = normalize_text(lyr.name()).strip()
            if lyr_name_norm == target:
                return lyr

        # 2) تطابق دقیق خام
        for lyr in layers:
            if lyr.name().strip() == str(name_part).strip():
                return lyr

        # 3) fallback: تطابق جزئی نرمال‌شده
        partial_matches = []
        for lyr in layers:
            lyr_name_norm = normalize_text(lyr.name()).strip()
            if target in lyr_name_norm:
                partial_matches.append(lyr)

        if len(partial_matches) == 1:
            return partial_matches[0]

        if len(partial_matches) > 1:
            # اگر چند لایه مشابه بود، کوتاه‌ترین نام را ترجیح می‌دهیم
            partial_matches.sort(key=lambda x: len(x.name().strip()))
            return partial_matches[0]

        return None

    def populate_districts_tab1(self):
        self.t1_dist_combo.clear()
        self.t1_dist_combo.addItem("کل استان", None)
        l = self.get_layer_part("اقلام درخواستی")
        if not l:
            return
        fn = find_real_field_name(l, ["distname", "dist_name", "امور", "district"])
        if fn:
            vals = l.uniqueValues(l.fields().indexOf(fn))
            clean = sorted([str(v) for v in vals if v and str(v).strip()])
            for v in clean:
                self.t1_dist_combo.addItem(v, v)

    def load_data_tab1(self):
        self.t1_table.setSortingEnabled(False)
        l = self.get_layer_part("اقلام درخواستی")
        if not l:
            return

        exprs = []
        idx = self.t1_status_combo.currentIndex()
        if idx == 0:
            exprs.append("\"status\" != 1")
        elif idx == 1:
            exprs.append("\"status\" = 4")
        elif idx == 2:
            exprs.append("\"status\" = 2")
        elif idx == 3:
            exprs.append("\"status\" = 3")

        dist = self.t1_dist_combo.currentData()
        fn_d = find_real_field_name(l, ["distname", "dist_name"])
        if dist and fn_d:
            exprs.append(f"\"{fn_d}\" = '{dist}'")

        s, e = self.t1_start.text(), self.t1_end.text()
        fn_req = find_real_field_name(l, ["req_date", "تاریخ درخواست"])
        if s and e and fn_req:
            exprs.append(f"\"{fn_req}\" >= '{s}' AND \"{fn_req}\" <= '{e}'")

        req = QgsFeatureRequest()
        if exprs:
            req.setFilterExpression(" AND ".join(exprs))

        flds = l.fields()
        cols = {
            'kname': find_real_field_name(l, ["k_name", "name_kala", "شرح کالا"]),
            'no': find_real_field_name(l, ["no", "count_req", "تعداد"]),
            'cgis': "count_gis",
            'pid': "proj_id",
            'fin': find_real_field_name(l, ["finish_date", "تاریخ اختتام"]),
            'ins': "insertdate",
            'del': "delay",
            'stat': "status",
            'dist': find_real_field_name(l, ["distname"])
        }

        fts = list(l.getFeatures(req))
        self.t1_table.setRowCount(len(fts))

        for i, f in enumerate(fts):
            attrs = f.attributes()

            def get_val(key):
                if not cols[key]:
                    return ""
                idx = flds.indexOf(cols[key])
                return attrs[idx] if idx != -1 and attrs[idx] else ""

            self.t1_table.setItem(i, 0, QTableWidgetItem(str(get_val('kname'))))
                        # ستون تعداد
            no_val = get_val('no')
            try:
                no_float = float(no_val)
                if no_float.is_integer():
                    no_text = str(int(no_float))
                else:
                    no_text = f"{no_float:.1f}"
            except:
                no_text = str(no_val)

            self.t1_table.setItem(i, 1, QTableWidgetItem(no_text))

            # ستون تعداد GIS
            gis_val = get_val('cgis')
            try:
                gis_float = float(gis_val)
                if gis_float.is_integer():
                    gis_text = str(int(gis_float))
                else:
                    gis_text = f"{gis_float:.1f}"
            except:
                gis_text = str(gis_val)

            self.t1_table.setItem(i, 2, QTableWidgetItem(gis_text))
            self.t1_table.setItem(i, 3, QTableWidgetItem(str(get_val('pid'))))
            self.t1_table.setItem(i, 4, QTableWidgetItem(str(get_val('fin'))))
            self.t1_table.setItem(i, 5, QTableWidgetItem(str(get_val('ins'))))
            self.t1_table.setItem(i, 6, QTableWidgetItem(str(get_val('del'))))
            self.t1_table.setItem(i, 7, QTableWidgetItem(get_status_message(get_val('stat'))))
            self.t1_table.setItem(i, 8, QTableWidgetItem(str(get_val('dist'))))
        self.t1_table.setSortingEnabled(True)

    def export_excel_tab1(self):
    # =========================
    # پارت 1: انتخاب مسیر خروجی
    # =========================
        path, _ = QFileDialog.getSaveFileName(
            self,
            "ذخیره",
            "",
            "Excel Files (*.xlsx)"
        )

        if not path:
            return

        if not path.endswith('.xlsx'):
            path += '.xlsx'

        temp_layer = None

        try:
            # =========================
            # پارت 2: ساخت لایه موقت بر اساس جدول نمایش داده شده
            # =========================
            from qgis.core import QgsVectorLayer, QgsField, QgsFeature
            from qgis.PyQt.QtCore import QVariant

            temp_layer = QgsVectorLayer("None", "خروجی جدول پلاگین", "memory")
            provider = temp_layer.dataProvider()

            # عنوان ستون‌ها دقیقاً همان‌هایی که کاربر در پلاگین می‌بیند
            headers = []
            for col in range(self.t1_table.columnCount()):
                header_item = self.t1_table.horizontalHeaderItem(col)
                headers.append(header_item.text() if header_item else "")

            provider.addAttributes([QgsField(h, QVariant.String) for h in headers])
            temp_layer.updateFields()

            # =========================
            # پارت 3: انتقال داده‌های جدول به لایه موقت
            # =========================
            feats = []

            for row in range(self.t1_table.rowCount()):
                feat = QgsFeature(temp_layer.fields())
                values = []

                for col in range(self.t1_table.columnCount()):
                    item = self.t1_table.item(row, col)
                    values.append(item.text() if item else "")

                feat.setAttributes(values)
                feats.append(feat)

            provider.addFeatures(feats)
            temp_layer.updateExtents()

            # =========================
            # پارت 4: خروجی با همان روش فعلی QGIS
            # =========================
            opt = QgsVectorFileWriter.SaveVectorOptions()
            opt.driverName = "XLSX"
            opt.fileEncoding = "UTF-8"
            opt.actionOnExistingFile = QgsVectorFileWriter.CreateOrOverwriteFile

            err = QgsVectorFileWriter.writeAsVectorFormatV2(
                temp_layer,
                path,
                QgsProject.instance().transformContext(),
                opt
            )

            if err[0] == QgsVectorFileWriter.NoError:
                QMessageBox.information(self, "OK", "فایل اکسل با جدول نمایش داده شده ذخیره شد.")
            else:
                QMessageBox.critical(self, "Error", "خطا در ذخیره فایل اکسل")

        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

        finally:
            # =========================
            # پارت 5: پاک کردن لایه موقت
            # =========================
            temp_layer = None
        
    def run_update_tab1(self):
        self.t1_progress.setValue(0)
        QgsApplication.processEvents()

        s_date = self.t1_start.text()
        e_date = self.t1_end.text()
        dist_filter = self.t1_dist_combo.currentData()

        def update_prog(val):
            self.t1_progress.setValue(val)
            QgsApplication.processEvents()

        try:
            run_processing_v819(self, s_date, e_date, dist_filter, update_prog)
            QMessageBox.information(self, "پایان", "پردازش V8.19 با موفقیت انجام شد.")
            self.load_data_tab1()
        except Exception as e:
            QMessageBox.critical(self, "خطا", f"خطا در پردازش:\n{str(e)}")

# ================= TAB 2: USER PERFORMANCE (FIXED FOR NETWORK DB) =================
    def setup_tab2(self):
        layout = QVBoxLayout(self.tab2)
        
        d_layout = QHBoxLayout()
        self.t2_start = QLineEdit(self.default_start_date); self.t2_start.setPlaceholderText("تاریخ شروع")
        self.t2_end = QLineEdit(self.default_end_date); self.t2_end.setPlaceholderText("تاریخ پایان")
        d_layout.addWidget(QLabel("بازه گزارش:")); d_layout.addWidget(self.t2_start); d_layout.addWidget(self.t2_end)
        
        btn_run = QPushButton("اجرای گزارش عملکرد")
        btn_run.clicked.connect(self.run_tab2_report)
        d_layout.addWidget(btn_run)
        layout.addLayout(d_layout)

        self.t2_scroll = QScrollArea()
        self.t2_scroll.setWidgetResizable(True)
        self.t2_chart_widget = VerticalBarChartWidget()
        self.t2_scroll.setWidget(self.t2_chart_widget)
        layout.addWidget(self.t2_scroll)

    def run_tab2_report(self):
        s_str, e_str = self.t2_start.text(), self.t2_end.text()
        if not (s_str.isdigit() and e_str.isdigit()):
            QMessageBox.warning(self, "خطا", "تاریخ نامعتبر")
            return
        s_int, e_int = int(s_str), int(e_str)

        layer_names_list = [
            'پست توزیع زمینی','پست توزیع هوایی','ترانسفورماتور توزیع','اتوبوستر','فیدر فشار متوسط','فیدر فشار ضعیف',
            'سیستم زمین','خط یا کابل روشنایی','چراغ روشنایی','کنتاکتور','پایه روشنایی معابر','سیستم فرمان روشنایی',
            'خط فشار ضعیف زمینی','خط فشار ضعیف هوایی','کابل خودنگهدار فشار ضعیف','مفصل فشار ضعیف','کابل شو فشار ضعیف',
            'مقره فشار ضعیف','ترمینال کابل خودنگهدار فشار ضعیف','باسبار فشار ضعیف','خازن فشار ضعیف','جمپر فشار ضعیف',
            'شالتر','جعبه انشعاب','تابلو فشار ضعیف','پایه فشار ضعیف','خط فشار متوسط زمینی','خط فشار متوسط هوایی',
            'کابل خودنگهدار فشار متوسط','مفصل فشار متوسط','سرکابل فشار متوسط','مقره فشار متوسط','ترمینال کابل خودنگهدار فشار متوسط',
            'جمپر فشار متوسط','خازن فشار متوسط','آر تی یو','MOF','برقگیر','نشانگر خطا','باسبار فشار متوسط','تابلو فشار متوسط',
            'پایه فشار متوسط','ریکلوزر','رله حفاظت','کلید اتوماتیک','سکسیونر','کلید فیوز','کات اوت','سکشنالایزر','دیژنکتور',
            'آمپر متر','ولت متر','ثبات','کنتور تبادل انرژی','مودم','ترانسفورماتور ولتاژ','ترانسفورماتور جریان'
        ]
        
        target_layers = []
        for ln in layer_names_list:
            ls = QgsProject.instance().mapLayersByName(ln)
            if ls: target_layers.append(ls[0])
        
        if not target_layers:
            QMessageBox.warning(self, "خطا", "هیچ لایه‌ای یافت نشد.")
            return

        # Worker function for ThreadPool
        def process_layer(args):
            lyr, s_txt, e_txt, s_num, e_num = args
            if not lyr.isValid(): return []
            
            fi_ins = find_real_field_name(lyr, ['insert_use', 'insert_user','insert_user_logical'])
            fi_upd = find_real_field_name(lyr, ['update_use', 'update_user','update_user_logical'])
            fd_ins = find_real_field_name(lyr, ['insert_dat', 'insert_date','insert_date_logical'])
            fd_upd = find_real_field_name(lyr, ['update_dat', 'update_date', 'update_date_logical'])
            
            if not (fi_ins and fi_upd and fd_ins and fd_upd): return []
            
            flds = lyr.fields()
            exprs = []
            
            # FIXED LOGIC: FORCE INT CONVERSION
            # Regardless of whether the field is String or Number, we force it to INT
            # using QGIS expression 'to_int()'. This solves the ASCII sorting issue.
            for date_field, _, val_n in [(fd_ins, s_txt, s_num), (fd_upd, s_txt, s_num)]:
                idx = flds.indexOf(date_field)
                if idx == -1: continue
                
                # We ignore field type and enforce INT comparison:
                exprs.append(f"to_int(\"{date_field}\") >= {val_n} AND to_int(\"{date_field}\") <= {e_num}")
            
            if not exprs: return []
            
            final_filter = f"({exprs[0]}) OR ({exprs[1]})"
            req = QgsFeatureRequest()
            req.setFlags(QgsFeatureRequest.NoGeometry)
            req.setFilterExpression(final_filter)
            req.setSubsetOfAttributes([fi_ins, fi_upd, fd_ins, fd_upd], flds)
            
            res = []
            for f in lyr.getFeatures(req):
                res.append({
                    'iu': f[fi_ins], 'uu': f[fi_upd],
                    'id': f[fd_ins], 'ud': f[fd_upd],
                    'ln': lyr.name()
                })
            return res

        tasks = [(l, s_str, e_str, s_int, e_int) for l in target_layers]
        all_recs = []
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            for r in executor.map(process_layer, tasks):
                all_recs.extend(r)
        
        # Aggregation with 30-limit rule & Date Parsing
        counts = defaultdict(int)
        daily_check = defaultdict(int)
        
        for r in all_recs:
            # Insert Check
            id_val = parse_gis_date(r['id']) 
            if s_int <= id_val <= e_int:
                u = r['iu']
                if u:
                    k = (u, r['ln'], id_val)
                    if daily_check[k] < 30:
                        daily_check[k] += 1
                        counts[u] += 1

            # Update Check
            ud_val = parse_gis_date(r['ud']) 
            if s_int <= ud_val <= e_int:
                u = r['uu']
                if u:
                    k = (u, r['ln'], ud_val)
                    if daily_check[k] < 30:
                        daily_check[k] += 1
                        counts[u] += 1
        
        sorted_data = sorted(counts.items(), key=lambda x: x[1], reverse=True)
        self.t2_chart_widget.plot_data(sorted_data)

# ================= TAB 3: DISCIPLINE SCORE (UNCHANGED) =================
    def setup_tab3(self):
        layout = QVBoxLayout(self.tab3)
        
        d_layout = QHBoxLayout()
        self.t3_start = QLineEdit(self.default_start_date); self.t3_start.setPlaceholderText("شروع")
        self.t3_end = QLineEdit(self.default_end_date); self.t3_end.setPlaceholderText("پایان")
        d_layout.addWidget(QLabel("بازه فیلتر (تاریخ اختتام):"))
        d_layout.addWidget(self.t3_start); d_layout.addWidget(self.t3_end)
        
        btn = QPushButton("محاسبه امتیاز انضباط")
        btn.clicked.connect(self.run_tab3_discipline)
        d_layout.addWidget(btn)
        layout.addLayout(d_layout)
        
        self.t3_scroll = QScrollArea()
        self.t3_scroll.setWidgetResizable(True)
        self.t3_chart_widget = VerticalBarChartWidget()
        self.t3_scroll.setWidget(self.t3_chart_widget)
        layout.addWidget(self.t3_scroll)

    def run_tab3_discipline(self):
        l = self.get_layer_part("اقلام درخواستی")
        if not l: return
        
        s_txt, e_txt = self.t3_start.text(), self.t3_end.text()
        try: s_int = int(s_txt); e_int = int(e_txt)
        except: return

        fn_fin = find_real_field_name(l, ["finish_date", "end_date", "تاریخ اختتام"])
        fn_dist = find_real_field_name(l, ["distname", "dist_name", "امور"])
        fn_del = "delay"
        fn_stat = "status"
        
        if not (fn_fin and fn_dist): return
        
        req = QgsFeatureRequest()
        req.setFilterExpression(f"\"{fn_fin}\" >= '{s_txt}' AND \"{fn_fin}\" <= '{e_txt}'")
        
        dist_scores = defaultdict(list)
        special_districts = ["شرق گرگان", "گنبد", "آق قلا"]
        
        for f in l.getFeatures(req):
            st = f[fn_stat]
            if st == 4:
                score = 0
            else:
                delay = f[fn_del]
                try: delay = int(delay)
                except: delay = 0
                if delay < 0: delay = 0
                
                d_name = normalize_text(f[fn_dist])
                grace = 2 if any(x in d_name for x in special_districts) else 1
                
                excess = delay - grace
                if excess <= 0:
                    score = 100
                else:
                    score = 100 - (excess * 20)
                    if score < 0: score = 0
            
            d_name = normalize_text(f[fn_dist])
            if d_name:
                dist_scores[d_name].append(score)
        
        final_data = []
        for d_name, scores in dist_scores.items():
            avg = sum(scores) / len(scores)
            final_data.append((d_name, avg))
            
        final_data.sort(key=lambda x: x[1], reverse=True)
        self.t3_chart_widget.plot_data(final_data, max_val_override=100)
