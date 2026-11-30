import os
import math
import random
from datetime import datetime
import pandas as pd
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

from PyQt6.QtCore import Qt, QPoint, QTimer, QRectF
from PyQt6.QtGui import QFont, QLinearGradient, QPainter, QBrush, QColor, QPen, QPainterPath
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, 
    QPushButton, QMessageBox, QComboBox, QDialog, QFormLayout, 
    QGridLayout, QScrollArea, QFrame, QGraphicsDropShadowEffect
)
from database import MediaItem, Category


class NeonParticle:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.x = random.uniform(0, w)
        self.y = random.uniform(0, h)
        self.size = random.uniform(2, 5)
        self.speed_x = random.uniform(-0.5, 0.5)
        self.speed_y = random.uniform(-0.8, -0.2)
        self.alpha = random.uniform(80, 200)
        self.color = random.choice([
            QColor(59, 130, 246),
            QColor(139, 92, 246),
            QColor(236, 72, 153)
        ])

    def move(self):
        self.x += self.speed_x
        self.y += self.speed_y
        if self.y < 0:
            self.y = self.h
            self.x = random.uniform(0, self.w)
        if self.x < 0: self.x = self.w
        if self.x > self.w: self.x = 0


class AnimatedBackgroundWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.step = 0.0
        self.particles = []
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_animation)
        self.timer.start(30)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        w, h = self.width(), self.height()
        if w > 0 and h > 0:
            self.particles = [NeonParticle(w, h) for _ in range(35)]

    def update_animation(self):
        self.step += 0.025
        for p in self.particles:
            p.move()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        painter.fillRect(self.rect(), QColor(3, 4, 8, 255))
        w, h = self.width(), self.height()
        
        path1 = QPainterPath()
        path1.moveTo(0, h * 0.4)
        path1.cubicTo(w * 0.3, h * 0.2 + math.sin(self.step) * 40, 
                      w * 0.7, h * 0.6 + math.cos(self.step * 0.8) * 40, 
                      w, h * 0.3)
        
        pen1 = QPen(QColor(139, 92, 246, 30), 80, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen1)
        painter.drawPath(path1)

        path2 = QPainterPath()
        path2.moveTo(0, h * 0.7)
        path2.cubicTo(w * 0.4, h * 0.8 + math.cos(self.step * 0.7) * 50, 
                      w * 0.6, h * 0.4 + math.sin(self.step * 0.9) * 50, 
                      w, h * 0.8)
        
        pen2 = QPen(QColor(236, 72, 153, 25), 90, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        painter.setPen(pen2)
        painter.drawPath(path2)

        painter.setPen(Qt.PenStyle.NoPen)
        for p in self.particles:
            c = QColor(p.color)
            c.setAlpha(int(p.alpha))
            painter.setBrush(QBrush(c))
            painter.drawEllipse(QRectF(p.x, p.y, p.size, p.size))


class CustomHeaderWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(85)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0.0, QColor(8, 11, 22, 230))
        gradient.setColorAt(0.3, QColor(59, 130, 246, 60))
        gradient.setColorAt(0.6, QColor(139, 92, 246, 90))
        gradient.setColorAt(0.9, QColor(236, 72, 153, 70))
        gradient.setColorAt(1.0, QColor(3, 4, 8, 230))
        painter.fillRect(self.rect(), QBrush(gradient))


class HomeScreen(QWidget):
    def __init__(self, session, user, parent_window):
        super().__init__()
        self.session = session
        self.current_user = user
        self.parent_window = parent_window
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.bg_widget = AnimatedBackgroundWidget(self)
        bg_layout = QVBoxLayout(self.bg_widget)
        bg_layout.setContentsMargins(30, 20, 30, 20)
        bg_layout.setSpacing(20)

        banner = QFrame()
        banner.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(59, 130, 246, 0.15), stop:0.5 rgba(139, 92, 246, 0.2), stop:1 rgba(236, 72, 153, 0.15));
                border: 1.5px solid rgba(139, 92, 246, 0.35);
                border-radius: 24px;
                padding: 30px;
            }
        """)
        b_layout = QVBoxLayout(banner)
        b_layout.setSpacing(14)
        
        title = QLabel(f"Добро пожаловать, {self.current_user.username.capitalize()}!")
        title.setFont(QFont("Segoe UI", 28, QFont.Weight.Bold))
        title.setStyleSheet("color: #FFFFFF; border: none; background: transparent;")
        b_layout.addWidget(title)

        desc = QLabel("Премиальная цифровая система KQINIZ LIBRARY. Интерактивная среда управления каталогом шедевров.")
        desc.setStyleSheet("color: #CBD5E1; font-size: 16px; border: none; background: transparent; line-height: 1.5;")
        b_layout.addWidget(desc)

        action_box = QHBoxLayout()
        rand_btn = QPushButton("Случайная рекомендация")
        rand_btn.setFixedSize(240, 45)
        rand_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        rand_btn.clicked.connect(self.recommend_random_item)
        action_box.addWidget(rand_btn)
        action_box.addStretch()
        b_layout.addLayout(action_box)

        bg_layout.addWidget(banner)

        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(20)
        
        total = self.session.query(MediaItem).count()
        available = self.session.query(MediaItem).filter_by(status='Доступно').count()
        loaned = self.session.query(MediaItem).filter_by(status='Выдано').count()

        stats_layout.addWidget(self.make_card("Всего записей", str(total), "#3B82F6"))
        stats_layout.addWidget(self.make_card("В наличии", str(available), "#8B5CF6"))
        stats_layout.addWidget(self.make_card("Выдано", str(loaned), "#EC4899"))
        
        bg_layout.addLayout(stats_layout)
        bg_layout.addStretch()
        main_layout.addWidget(self.bg_widget)

    def recommend_random_item(self):
        items = self.session.query(MediaItem).all()
        if items:
            chosen = random.choice(items)
            self.parent_window.open_details(chosen)
        else:
            QMessageBox.information(self, "Пусто", "В каталоге пока нет записей.")

    def make_card(self, title, value, color):
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background: rgba(12, 16, 32, 0.85);
                border: 1.5px solid rgba(139, 92, 246, 0.25);
                border-left: 6px solid {color};
                border-radius: 20px;
                padding: 22px;
            }}
            QFrame:hover {{
                border: 1.5px solid {color};
                background: rgba(20, 26, 50, 0.9);
            }}
        """)
        v = QVBoxLayout(card)
        v.setSpacing(8)
        t = QLabel(title)
        t.setStyleSheet("color: #94A3B8; font-size: 15px; font-weight: 600; border: none; background: transparent;")
        v.addWidget(t)

        val = QLabel(value)
        val.setFont(QFont("Segoe UI", 34, QFont.Weight.Bold))
        val.setStyleSheet(f"color: {color}; border: none; background: transparent;")
        v.addWidget(val)
        return card


class CatalogScreen(QWidget):
    def __init__(self, session, user, parent_window):
        super().__init__()
        self.session = session
        self.current_user = user
        self.parent_window = parent_window
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.bg_widget = AnimatedBackgroundWidget(self)
        layout = QVBoxLayout(self.bg_widget)
        layout.setContentsMargins(20, 15, 20, 15)
        layout.setSpacing(15)

        controls = QHBoxLayout()
        self.search_in = QLineEdit()
        self.search_in.setFixedHeight(44)
        self.search_in.setPlaceholderText("Поиск фильма или книги по названию / автору...")
        self.search_in.textChanged.connect(self.load_cards)
        controls.addWidget(self.search_in, stretch=2)

        self.filter_cb = QComboBox()
        self.filter_cb.setFixedHeight(44)
        self.filter_cb.addItem("Все жанры и категории")
        for cat in self.session.query(Category).all():
            self.filter_cb.addItem(cat.name, cat.id)
        self.filter_cb.currentIndexChanged.connect(self.load_cards)
        controls.addWidget(self.filter_cb, stretch=1)

        self.sort_btn = QPushButton("Сортировка: А-Я")
        self.sort_btn.setFixedHeight(44)
        self.sort_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.sort_btn.clicked.connect(self.toggle_sort)
        self.sort_order_asc = True
        controls.addWidget(self.sort_btn)

        if self.current_user.role == 'admin':
            add_btn = QPushButton("Добавить запись")
            add_btn.setFixedHeight(44)
            add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            add_btn.clicked.connect(self.parent_window.add_item)
            controls.addWidget(add_btn)

        layout.addLayout(controls)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setStyleSheet("background: transparent; border: none;")
        
        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.grid = QGridLayout(self.container)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.grid.setSpacing(20)
        self.scroll.setWidget(self.container)
        
        layout.addWidget(self.scroll)
        main_layout.addWidget(self.bg_widget)
        self.load_cards()

    def toggle_sort(self):
        self.sort_order_asc = not self.sort_order_asc
        if self.sort_order_asc:
            self.sort_btn.setText("Сортировка: А-Я")
        else:
            self.sort_btn.setText("Сортировка: Я-А")
        self.load_cards()

    def load_cards(self):
        for i in reversed(range(self.grid.count())):
            w = self.grid.itemAt(i).widget()
            if w: w.setParent(None)

        query = self.session.query(MediaItem)
        text = self.search_in.text().strip()
        if text:
            query = query.filter(
                (MediaItem.title.ilike(f"%{text}%")) | 
                (MediaItem.author_director.ilike(f"%{text}%"))
            )
        cat_id = self.filter_cb.currentData()
        if cat_id is not None:
            query = query.filter(MediaItem.category_id == cat_id)

        if self.sort_order_asc:
            query = query.order_by(MediaItem.title.asc())
        else:
            query = query.order_by(MediaItem.title.desc())

        items = query.all()

        if not items:
            empty_box = QWidget()
            eb_lay = QVBoxLayout(empty_box)
            eb_lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
            txt = QLabel("Ничего не найдено по вашему запросу...")
            txt.setStyleSheet("color: #94A3B8; font-size: 16px; border: none;")
            eb_lay.addWidget(txt)
            self.grid.addWidget(empty_box, 0, 0, 1, 3)
            return

        row, col = 0, 0
        for idx, item in enumerate(items, start=1):
            card = self.make_card(item, idx)
            self.grid.addWidget(card, row, col)
            col += 1
            if col >= 3:
                col = 0
                row += 1

    def make_card(self, item, idx):
        card_frame = QFrame()
        card_frame.setFixedSize(390, 160)
        
        color_status = "#3B82F6" if item.status == "Доступно" else "#EC4899"
        bg_status = "rgba(59, 130, 246, 0.15)" if item.status == "Доступно" else "rgba(236, 72, 153, 0.15)"
        
        card_frame.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(14, 18, 38, 0.9), stop:1 rgba(6, 8, 16, 0.95));
                border: 1.5px solid rgba(139, 92, 246, 0.25);
                border-radius: 20px;
            }}
            QFrame:hover {{
                border: 1.5px solid #8B5CF6;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(24, 30, 60, 0.95), stop:1 rgba(12, 15, 30, 0.95));
            }}
        """)

        shadow = QGraphicsDropShadowEffect(card_frame)
        shadow.setBlurRadius(25)
        shadow.setColor(QColor(139, 92, 246, 60))
        shadow.setOffset(0, 4)
        card_frame.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card_frame)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(8)

        top_bar = QHBoxLayout()
        idx_lbl = QLabel(f"#{idx:02d}")
        idx_lbl.setFont(QFont("Segoe UI", 12, QFont.Weight.Bold))
        idx_lbl.setStyleSheet("color: #8B5CF6; border: none; background: transparent;")
        top_bar.addWidget(idx_lbl)
        
        top_bar.addStretch()

        status_lbl = QLabel(f" {item.status} ")
        status_lbl.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        status_lbl.setStyleSheet(f"color: {color_status}; background-color: {bg_status}; border-radius: 8px; padding: 3px 8px; border: none;")
        top_bar.addWidget(status_lbl)
        layout.addLayout(top_bar)

        title_lbl = QLabel(item.title)
        title_lbl.setFont(QFont("Segoe UI", 17, QFont.Weight.Bold))
        title_lbl.setStyleSheet("color: #FFFFFF; border: none; background: transparent;")
        layout.addWidget(title_lbl)

        bottom_bar = QHBoxLayout()
        author_lbl = QLabel(item.author_director)
        author_lbl.setStyleSheet("color: #94A3B8; font-size: 13px; border: none; background: transparent;")
        bottom_bar.addWidget(author_lbl)
        
        bottom_bar.addStretch()

        cat_lbl = QLabel(item.category.name)
        cat_lbl.setStyleSheet("color: #EC4899; font-size: 12px; font-weight: bold; border: none; background: transparent;")
        bottom_bar.addWidget(cat_lbl)
        layout.addLayout(bottom_bar)

        btn = QPushButton(card_frame)
        btn.setGeometry(0, 0, 390, 160)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet("QPushButton { background: transparent; border: none; } QPushButton:hover { background: transparent; }")
        btn.clicked.connect(lambda _, it=item: self.parent_window.open_details(it))

        return card_frame


class ReportsScreen(QWidget):
    def __init__(self, session):
        super().__init__()
        self.session = session
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.bg_widget = AnimatedBackgroundWidget(self)
        layout = QVBoxLayout(self.bg_widget)
        layout.setContentsMargins(40, 25, 40, 25)
        layout.setSpacing(20)

        t_box = QVBoxLayout()
        title = QLabel("ОТЧЕТЫ И БЭКАПЫ")
        title.setFont(QFont("Segoe UI", 24, QFont.Weight.Bold))
        title.setStyleSheet("color: #8B5CF6; letter-spacing: 1px;")
        t_box.addWidget(title)

        desc = QLabel("Мгновенная выгрузка базы данных в Excel, генерация профессиональных PDF-отчетов и создание защищенных резервных копий.")
        desc.setStyleSheet("color: #94A3B8; font-size: 15px;")
        t_box.addWidget(desc)
        layout.addLayout(t_box)

        grid = QGridLayout()
        grid.setSpacing(20)
        grid.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        grid.addWidget(self.make_report_card("Экспорт в Excel", "Выгрузка актуального каталога медиа-материалов в формате .xlsx", self.export_excel, "#3B82F6"), 0, 0)
        grid.addWidget(self.make_report_card("PDF-отчет", "Генерация официального печатного отчета по библиотеке", self.export_pdf, "#8B5CF6"), 0, 1)
        grid.addWidget(self.make_report_card("Создать бэкап", "Создание полной резервной копии базы данных SQLite", self.make_backup, "#EC4899"), 1, 0)
        grid.addWidget(self.make_report_card("Статистика жанров", "Аналитика распределения элементов по категориям", self.show_stats, "#3B82F6"), 1, 1)

        layout.addLayout(grid)
        layout.addStretch()
        main_layout.addWidget(self.bg_widget)

    def make_report_card(self, title, subtitle, callback, color):
        card = QFrame()
        card.setFixedSize(450, 150)
        card.setStyleSheet(f"""
            QFrame {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(14, 18, 38, 0.9), stop:1 rgba(6, 8, 16, 0.95));
                border: 1.5px solid rgba(139, 92, 246, 0.25);
                border-radius: 20px;
                border-left: 6px solid {color};
            }}
            QFrame:hover {{
                border: 1.5px solid {color};
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(24, 30, 60, 0.95), stop:1 rgba(12, 15, 30, 0.95));
            }}
        """)

        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(20)
        shadow.setColor(QColor(139, 92, 246, 40))
        shadow.setOffset(0, 4)
        card.setGraphicsEffect(shadow)

        v = QVBoxLayout(card)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(8)

        t = QLabel(title)
        t.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        t.setStyleSheet(f"color: {color}; border: none; background: transparent;")
        v.addWidget(t)

        sub = QLabel(subtitle)
        sub.setWordWrap(True)
        sub.setStyleSheet("color: #94A3B8; font-size: 14px; border: none; background: transparent;")
        v.addWidget(sub)

        v.addStretch()

        btn = QPushButton(card)
        btn.setGeometry(0, 0, 450, 150)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setStyleSheet("QPushButton { background: transparent; border: none; } QPushButton:hover { background: transparent; }")
        btn.clicked.connect(callback)

        return card

    def export_excel(self):
        items = self.session.query(MediaItem).all()
        data = [{"ID": i.id, "Название": i.title, "Автор": i.author_director, "Категория": i.category.name, "Статус": i.status} for i in items]
        pd.DataFrame(data).to_excel("media_catalog.xlsx", index=False)
        QMessageBox.information(self, "Успех", "Каталог успешно сохранен в media_catalog.xlsx")

    def export_pdf(self):
        pdf_path = "media_report.pdf"
        c = canvas.Canvas(pdf_path, pagesize=letter)
        c.drawString(50, 750, "Отчет по каталогу KQINIZ LIBRARY")
        y = 720
        for item in self.session.query(MediaItem).all()[:25]:
            c.drawString(50, y, f"- {item.title} ({item.author_director}) [{item.status}]")
            y -= 20
        c.save()
        QMessageBox.information(self, "Успех", f"PDF-отчет успешно сохранен: {pdf_path}")

    def make_backup(self):
        os.makedirs("backups", exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = f"backups/library_backup_{ts}.db"
        with open("library.db", "rb") as src, open(path, "wb") as dst:
            dst.write(src.read())
        QMessageBox.information(self, "Успех", f"Бэкап сохранен:\n{path}")

    def show_stats(self):
        categories = self.session.query(Category).all()
        report = "<b>Статистика по категориям:</b><br><br>"
        for cat in categories:
            count = self.session.query(MediaItem).filter_by(category_id=cat.id).count()
            report += f"• {cat.name}: <b>{count}</b> записей<br>"
            
        dlg = QDialog()
        dlg.setFixedSize(460, 450)
        dlg.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        dlg.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        c = QWidget(dlg)
        c.setGeometry(0, 0, 460, 450)
        c.setStyleSheet("background-color: #080B16; border: 1.5px solid rgba(139, 92, 246, 0.4); border-radius: 22px;")
        
        lay = QVBoxLayout(c)
        lay.setContentsMargins(35, 30, 35, 30)
        lay.setSpacing(16)
        
        t = QLabel("АНАЛИТИКА ЖАНРОВ")
        t.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        t.setStyleSheet("color: #8B5CF6; border: none; background: transparent;")
        lay.addWidget(t)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("background: transparent; border: none;")
        
        content_widget = QWidget()
        content_widget.setStyleSheet("background: transparent; border: none;")
        content_lay = QVBoxLayout(content_widget)
        content_lay.setContentsMargins(0, 0, 0, 0)
        
        info = QLabel(report)
        info.setStyleSheet("font-size: 15px; color: #CBD5E1; border: none; background: transparent; line-height: 1.8;")
        content_lay.addWidget(info)
        content_lay.addStretch()
        
        scroll.setWidget(content_widget)
        lay.addWidget(scroll)
        
        cls = QPushButton("Закрыть")
        cls.setCursor(Qt.CursorShape.PointingHandCursor)
        cls.setFixedHeight(44)
        cls.clicked.connect(dlg.close)
        lay.addWidget(cls)
        dlg.exec()