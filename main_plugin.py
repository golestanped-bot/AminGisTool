# -*- coding: utf-8 -*-
import os.path
from qgis.PyQt.QtWidgets import QAction, QDockWidget
from qgis.PyQt.QtGui import QIcon
from .ui_logic import AminGisToolUILogic

class AminGisPlugin:
    """QGIS Plugin Implementation."""

    def __init__(self, iface):
        """Constructor.

        :param iface: An interface instance that will be passed to this class
            which provides access to the QGIS application.
        :type iface: QgsInterface
        """
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.actions = []
        self.menu = u'&Amin Gis Tool'
        
        # Reference to the dock widget
        self.dockwidget = None
        self.ui_logic_instance = None


    def initGui(self):
        """Create the menu entries and toolbar icons."""
        # 1. ساخت آیکون از فایل
        icon_path = os.path.join(self.plugin_dir, 'icon.png')
        
        # 2. ساخت یک Action (عملیات) که با کلیک اجرا می‌شود
        self.action = QAction(
            QIcon(icon_path),
            u'ابزار تحلیل GIS امین', # متنی که با نگه داشتن ماوس روی دکمه نمایش داده می‌شود
            self.iface.mainWindow())
            
        # 3. اتصال سیگنال "triggered" (یعنی کلیک شدن) به تابع run
        self.action.triggered.connect(self.run)

        # 4. اضافه کردن دکمه به نوار ابزار (Toolbar)
        self.iface.addToolBarIcon(self.action)

        # 5. اضافه کردن گزینه به منوی Plugins
        self.iface.addPluginToMenu(self.menu, self.action)


    def unload(self):
        """Removes the plugin menu item and icon from QGIS GUI."""
        # حذف اکشن از منو و نوار ابزار
        self.iface.removePluginMenu(u'&Amin Gis Tool', self.action)
        self.iface.removeToolBarIcon(self.action)
        
        # اگر داک ویجت باز است، آن را ببند
        if self.dockwidget:
            self.iface.removeDockWidget(self.dockwidget)
            # del self.dockwidget # To be safe
        

    def run(self):
        """Run method that performs all the work."""
        # اگر ویجت قبلاً ساخته نشده، آن را بساز
        if not self.dockwidget:
            # 1. یک DockWidget خالی (قاب) ایجاد کن
            self.dockwidget = QDockWidget("Amin GIS Tool", self.iface.mainWindow())
            
            # 2. یک نمونه از کلاس منطق رابط کاربری (که تمام ویجت‌ها را دارد) بساز
            self.ui_logic_instance = AminGisToolUILogic(self.iface)
            
            # 3. ویجت ساخته شده را به عنوان محتوای اصلی DockWidget قرار بده
            self.dockwidget.setWidget(self.ui_logic_instance)

        # 4. DockWidget را به محیط QGIS اضافه کن و آن را نشان بده
        self.iface.addDockWidget(1, self.dockwidget) # 1 means Qt.RightDockWidgetArea
        self.dockwidget.show()
