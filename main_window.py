"""Main window: sidebar navigation, top header and the stacked pages."""
from __future__ import annotations

from datetime import date
from pathlib import Path

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton, QScrollArea, QStackedWidget,
    QVBoxLayout, QWidget,
)

from ..core.database import DEFAULT_DB_PATH, DatabaseManager
from ..services import ServiceHub
from .icons import brand_pixmap, make_icon
from .notifier import Notifier
from .pages.base_page import BasePage
from .pages.category_page import CategoryPage
from .pages.dashboard_page import DashboardPage
from .pages.history_page import HistoryPage
from .pages.inventory_page import InventoryPage
from .pages.stock_page import StockInPage, StockOutPage
from .pages.supplier_page import SupplierPage

APP_NAME = "CleanStock"
APP_TAGLINE = "Laundry Shop Inventory System"


class Sidebar(QFrame):
    """Left navigation panel."""

    def __init__(self, pages: list[BasePage], on_select, on_exit, db_name: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(248)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 22, 16, 18)
        layout.setSpacing(6)

        brand = QHBoxLayout()
        brand.setSpacing(12)
        logo = QLabel()
        logo.setPixmap(brand_pixmap(46))
        names = QVBoxLayout()
        names.setSpacing(0)
        name = QLabel(APP_NAME); name.setObjectName("brandName")
        tag = QLabel("Inventory & Stock System"); tag.setObjectName("brandTag")
        names.addWidget(name); names.addWidget(tag)
        brand.addWidget(logo); brand.addLayout(names); brand.addStretch(1)
        layout.addLayout(brand)
        layout.addSpacing(26)

        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: list[QPushButton] = []
        for index, page in enumerate(pages):
            button = QPushButton(f"  {page.page_title}")
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setIcon(make_icon(page.nav_icon, "#ffffff", 22))
            button.setIconSize(QSize(22, 22))
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked, i=index: on_select(i))
            self.group.addButton(button, index)
            self.buttons.append(button)
            layout.addWidget(button)
        layout.addStretch(1)

        footer = QLabel(f"Database: {db_name}")
        footer.setObjectName("sideFooter")
        footer.setWordWrap(True)
        layout.addWidget(footer)
        layout.addSpacing(6)
        exit_button = QPushButton("  Exit")
        exit_button.setObjectName("navButton")
        exit_button.setIcon(make_icon("exit", "#ffffff", 22))
        exit_button.setIconSize(QSize(22, 22))
        exit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        exit_button.clicked.connect(on_exit)
        layout.addWidget(exit_button)

    def select(self, index: int) -> None:
        self.buttons[index].setChecked(True)


class MainWindow(QMainWindow):
    def __init__(self, db_path: str | Path | None = None):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — {APP_TAGLINE}")
        self.setWindowIcon(QIcon(brand_pixmap(64)))
        self.resize(1320, 820)
        self.setMinimumSize(1080, 680)

        # data layer ---------------------------------------------------------
        self.db = DatabaseManager(db_path or DEFAULT_DB_PATH)
        self.services = ServiceHub(self.db)

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        self.notifier = Notifier(self)

        # pages ---------------------------------------------------------------
        self.pages: list[BasePage] = [
            DashboardPage(self.services, self.notifier),
            InventoryPage(self.services, self.notifier),
            CategoryPage(self.services, self.notifier),
            SupplierPage(self.services, self.notifier),
            StockInPage(self.services, self.notifier),
            StockOutPage(self.services, self.notifier),
            HistoryPage(self.services, self.notifier),
        ]
        self.stack = QStackedWidget()
        for page in self.pages:
            page.data_changed.connect(self.refresh_all)
            self.stack.addWidget(page)

        # layout --------------------------------------------------------------
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        self.sidebar = Sidebar(self.pages, self.navigate, self.close, self.db.path.name)
        outer.addWidget(self.sidebar)

        right = QVBoxLayout()
        right.setSpacing(0)
        right.addWidget(self._build_header())
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        holder = QWidget()
        holder.setObjectName("page")
        holder_layout = QVBoxLayout(holder)
        holder_layout.setContentsMargins(28, 24, 28, 24)
        holder_layout.addWidget(self.stack)
        scroll.setWidget(holder)
        right.addWidget(scroll, 1)
        outer.addLayout(right, 1)

        self.refresh_all()      # every page starts populated from the database
        self.navigate(0)

    # ------------------------------------------------------------------ header
    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(88)
        row = QHBoxLayout(header)
        row.setContentsMargins(28, 0, 28, 0)
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addStretch(1)
        self.title_label = QLabel(); self.title_label.setObjectName("pageTitle")
        self.subtitle_label = QLabel(); self.subtitle_label.setObjectName("pageSubtitle")
        titles.addWidget(self.title_label); titles.addWidget(self.subtitle_label)
        titles.addStretch(1)
        row.addLayout(titles, 1)

        logo = QLabel(); logo.setPixmap(brand_pixmap(34))
        info = QVBoxLayout(); info.setSpacing(0); info.addStretch(1)
        app = QLabel(APP_NAME); app.setObjectName("headerApp"); app.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.date_label = QLabel(); self.date_label.setObjectName("headerDate")
        self.date_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        info.addWidget(app); info.addWidget(self.date_label); info.addStretch(1)
        row.addLayout(info)
        row.addSpacing(10)
        row.addWidget(logo)
        return header

    # -------------------------------------------------------------- navigation
    def navigate(self, index: int) -> None:
        page = self.pages[index]
        self.stack.setCurrentIndex(index)
        self.sidebar.select(index)
        self.title_label.setText(page.page_title)
        self.subtitle_label.setText(page.page_subtitle)
        self.date_label.setText(f"{APP_TAGLINE}  ·  {date.today():%A, %B %d, %Y}")
        page.on_show()

    def refresh_all(self) -> None:
        # Polymorphism: every page implements refresh() in its own way.
        for page in self.pages:
            page.refresh()

    def closeEvent(self, event):
        self.db.close()
        event.accept()
