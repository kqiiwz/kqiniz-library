import sys
from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QMessageBox, QStackedWidget, 
    QComboBox, QDialog, QFormLayout, QMenu, QGraphicsDropShadowEffect, QFrame, QScrollArea
)

from database import init_db, User, Category, MediaItem, hash_password
from ui_styles import APP_QSS
from views import CustomHeaderWidget, HomeScreen, CatalogScreen, ReportsScreen, AnimatedBackgroundWidget

class AuthWindow(QWidget):
    def __init__(self, session):
        super().__init__()
        self.session = session
        self.oldPos = QPoint()
        self.init_ui()

    def init_ui(self):
        self.setFixedSize(440, 440)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.bg_widget = AnimatedBackgroundWidget(self)
        
        main_container = QWidget(self.bg_widget)
        main_container.setGeometry(20, 20, 400, 400)
        main_container.setStyleSheet("""
            QWidget { 
                background: rgba(8, 11, 22, 0.95);
                border: 1.5px solid rgba(139, 92, 246, 0.35);
                border-radius: 24px; 
            }
        """)

        layout = QVBoxLayout(main_container)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.setContentsMargins(35, 20, 35, 25)
        layout.setSpacing(16)

        top_bar = QHBoxLayout()
        top_bar.addStretch()
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(30, 30)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setStyleSheet("QPushButton { background: transparent; border: none; color: #94A3B8; font-size: 15px; font-weight: bold; } QPushButton:hover { color: #EC4899; background: rgba(255,255,255,0.05); border-radius: 8px; }")
        close_btn.clicked.connect(self.close)
        top_bar.addWidget(close_btn)
        layout.addLayout(top_bar)

        title = QLabel("KQINIZ LIBRARY")
        title.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("border: none; background: transparent; color: #8B5CF6; letter-spacing: 2px;")
        layout.addWidget(title)

        subtitle = QLabel("Авторизация в системе")
        subtitle.setStyleSheet("color: #94A3B8; font-size: 13px; border: none; background: transparent;")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        self.username_input = QLineEdit()
        self.username_input.setFixedHeight(44)
        self.username_input.setPlaceholderText("Логин (admin / user)")
        layout.addWidget(self.username_input)

        pass_layout = QHBoxLayout()
        pass_layout.setSpacing(8)
        
        self.password_input = QLineEdit()
        self.password_input.setFixedHeight(44)
        self.password_input.setPlaceholderText("Пароль")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        pass_layout.addWidget(self.password_input)

        self.eye_btn = QPushButton("ПОКАЗАТЬ")
        self.eye_btn.setFixedSize(95, 44)
        self.eye_btn.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        self.eye_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.eye_btn.setStyleSheet("""
            QPushButton {
                background-color: #080B16;
                border: 1.5px solid rgba(139, 92, 246, 0.3);
                border-radius: 12px;
                color: #8B5CF6;
                padding: 0px;
            }
            QPushButton:hover {
                border: 1.5px solid #8B5CF6;
                background-color: #0F1223;
                color: #EC4899;
            }
        """)
        self.eye_btn.clicked.connect(self.toggle_password_visibility)
        pass_layout.addWidget(self.eye_btn)
        
        layout.addLayout(pass_layout)

        login_btn = QPushButton("Войти в систему")
        login_btn.setFixedHeight(44)
        login_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        login_btn.clicked.connect(self.handle_login)
        layout.addWidget(login_btn)

        exit_btn = QPushButton("Выйти из приложения")
        exit_btn.setFixedHeight(40)
        exit_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        exit_btn.setStyleSheet("QPushButton { background: transparent; border: 1px solid rgba(236, 72, 153, 0.3); color: #EC4899; } QPushButton:hover { background: rgba(236, 72, 153, 0.1); border: 1px solid #EC4899; }")
        exit_btn.clicked.connect(self.close)
        layout.addWidget(exit_btn)

        main_layout.addWidget(self.bg_widget)

    def toggle_password_visibility(self):
        if self.password_input.echoMode() == QLineEdit.EchoMode.Password:
            self.password_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.eye_btn.setText("СКРЫТЬ")
        else:
            self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.eye_btn.setText("ПОКАЗАТЬ")

    def mousePressEvent(self, event): self.oldPos = event.globalPosition().toPoint()
    def mouseMoveEvent(self, event):
        delta = event.globalPosition().toPoint() - self.oldPos
        self.move(self.x() + delta.x(), self.y() + delta.y())
        self.oldPos = event.globalPosition().toPoint()

    def handle_login(self):
        u = self.username_input.text().strip()
        p = self.password_input.text().strip()
        user = self.session.query(User).filter_by(username=u, password_hash=hash_password(p)).first()
        if user:
            self.main_window = MainWindow(self.session, user)
            self.main_window.show()
            self.close()
        else:
            dlg = QDialog(self)
            dlg.setFixedSize(360, 180)
            dlg.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
            dlg.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            
            c = QWidget(dlg)
            c.setGeometry(0, 0, 360, 180)
            c.setStyleSheet("background-color: #080B16; border: 1.5px solid rgba(236, 72, 153, 0.4); border-radius: 18px;")
            
            lay = QVBoxLayout(c)
            lay.setContentsMargins(25, 20, 25, 20)
            lay.setSpacing(12)
            
            t = QLabel("ОШИБКА ВХОДА")
            t.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
            t.setStyleSheet("color: #EC4899; border: none; background: transparent;")
            lay.addWidget(t)
            
            msg = QLabel("Неверный логин или пароль!")
            msg.setStyleSheet("font-size: 14px; color: #CBD5E1; border: none; background: transparent;")
            lay.addWidget(msg)
            lay.addStretch()
            
            ok = QPushButton("ОК")
            ok.setFixedHeight(38)
            ok.setCursor(Qt.CursorShape.PointingHandCursor)
            ok.clicked.connect(dlg.close)
            lay.addWidget(ok)
            dlg.exec()


class MainWindow(QMainWindow):
    def __init__(self, session, user):
        super().__init__()
        self.session = session
        self.current_user = user
        self.oldPos = QPoint()
        self.init_ui()

    def init_ui(self):
        self.resize(1350, 820)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(15, 10, 15, 12)
        layout.setSpacing(12)

        header = CustomHeaderWidget()
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(25, 0, 25, 0)
        
        self.logo_btn = QPushButton("KQINIZ LIBRARY")
        self.logo_btn.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        self.logo_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.logo_btn.setStyleSheet("""
            QPushButton { background: transparent; border: none; color: #8B5CF6; letter-spacing: 1.5px; text-align: left; }
            QPushButton:hover { color: #EC4899; background: transparent; border: none; }
        """)
        self.logo_btn.clicked.connect(lambda: self.switch_screen(0, "Главная"))
        h_layout.addWidget(self.logo_btn)

        self.breadcrumb = QLabel("Главная")
        self.breadcrumb.setStyleSheet("color: #94A3B8; font-size: 15px; background: transparent; margin-left: 20px; border: none;")
        h_layout.addWidget(self.breadcrumb)
        h_layout.addStretch()

        b_home = QPushButton("Главная")
        b_home.setCursor(Qt.CursorShape.PointingHandCursor)
        b_home.clicked.connect(lambda: self.switch_screen(0, "Главная"))
        h_layout.addWidget(b_home)

        b_cat = QPushButton("Каталог")
        b_cat.setCursor(Qt.CursorShape.PointingHandCursor)
        b_cat.clicked.connect(lambda: self.switch_screen(1, "Главная / Каталог"))
        h_layout.addWidget(b_cat)

        b_rep = QPushButton("Отчеты")
        b_rep.setCursor(Qt.CursorShape.PointingHandCursor)
        b_rep.clicked.connect(lambda: self.switch_screen(2, "Главная / Отчеты"))
        h_layout.addWidget(b_rep)

        self.prof_btn = QPushButton(f"  {self.current_user.username.capitalize()} ({self.current_user.role.upper()})  ▼")
        self.prof_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        menu = QMenu(self)
        menu.addAction("О программе", self.show_about)
        menu.addSeparator()
        menu.addAction("Сменить аккаунт", self.switch_acc)
        menu.addAction("Выйти", self.close)
        self.prof_btn.setMenu(menu)
        h_layout.addWidget(self.prof_btn)

        min_b = QPushButton("—")
        min_b.setFixedSize(34, 34)
        min_b.setCursor(Qt.CursorShape.PointingHandCursor)
        min_b.clicked.connect(self.showMinimized)
        min_b.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-weight: bold; font-size: 16px;")
        h_layout.addWidget(min_b)

        cls_b = QPushButton("✕")
        cls_b.setFixedSize(34, 34)
        cls_b.setCursor(Qt.CursorShape.PointingHandCursor)
        cls_b.clicked.connect(self.close)
        cls_b.setStyleSheet("background: transparent; border: none; color: #94A3B8; font-weight: bold; font-size: 16px;")
        h_layout.addWidget(cls_b)

        layout.addWidget(header)

        self.stack = QStackedWidget()
        self.home_screen = HomeScreen(self.session, self.current_user, self)
        self.catalog_screen = CatalogScreen(self.session, self.current_user, self)
        self.reports_screen = ReportsScreen(self.session)
        
        self.stack.addWidget(self.home_screen)
        self.stack.addWidget(self.catalog_screen)
        self.stack.addWidget(self.reports_screen)
        layout.addWidget(self.stack)

        footer = QLabel("© 2026 KQINIZ LIBRARY. Учебный проект колледжа.")
        footer.setStyleSheet("color: #475569; font-size: 13px; border: none;")
        layout.addWidget(footer)

        self.setCentralWidget(central)

    def mousePressEvent(self, event): self.oldPos = event.globalPosition().toPoint()
    def mouseMoveEvent(self, event):
        delta = event.globalPosition().toPoint() - self.oldPos
        self.move(self.x() + delta.x(), self.y() + delta.y())
        self.oldPos = event.globalPosition().toPoint()

    def switch_acc(self):
        self.auth = AuthWindow(self.session)
        self.auth.show()
        self.close()

    def switch_screen(self, idx, text):
        self.stack.setCurrentIndex(idx)
        self.breadcrumb.setText(text)
        if idx == 1:
            self.catalog_screen.load_cards()

    def open_details(self, item):
        dlg = QDialog(self)
        dlg.setFixedSize(460, 310)
        dlg.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        dlg.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        c = QWidget(dlg)
        c.setGeometry(0, 0, 460, 310)
        c.setStyleSheet("background-color: #080B16; border: 1.5px solid rgba(139, 92, 246, 0.4); border-radius: 20px;")
        
        lay = QVBoxLayout(c)
        lay.setContentsMargins(30, 25, 30, 25)
        lay.setSpacing(16)

        t = QLabel(item.title)
        t.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        t.setStyleSheet("color: #8B5CF6; border: none; background: transparent;")
        lay.addWidget(t)

        info = QLabel(f"<b>ID:</b> {item.id}<br><br><b>Автор / Режиссер:</b> {item.author_director}<br><br><b>Категория:</b> {item.category.name}<br><br><b>Статус:</b> {item.status}")
        info.setStyleSheet("font-size: 15px; color: #CBD5E1; line-height: 1.4; border: none; background: transparent;")
        lay.addWidget(info)
        lay.addStretch()

        b_lay = QHBoxLayout()
        if self.current_user.role == 'admin':
            ed = QPushButton("Изменить")
            ed.setFixedHeight(42)
            ed.setCursor(Qt.CursorShape.PointingHandCursor)
            ed.clicked.connect(lambda: [dlg.close(), self.edit_item(item)])
            b_lay.addWidget(ed)
            
            dl = QPushButton("Удалить")
            dl.setFixedHeight(42)
            dl.setCursor(Qt.CursorShape.PointingHandCursor)
            dl.setStyleSheet("background-color: #7F1D1D; border-color: #991B1B;")
            dl.clicked.connect(lambda: [dlg.close(), self.delete_item(item)])
            b_lay.addWidget(dl)
        
        cls = QPushButton("Закрыть")
        cls.setFixedHeight(42)
        cls.setCursor(Qt.CursorShape.PointingHandCursor)
        cls.clicked.connect(dlg.close)
        b_lay.addWidget(cls)
        
        lay.addLayout(b_lay)
        dlg.exec()

    def add_item(self):
        dlg = QDialog(self)
        dlg.setFixedSize(460, 390)
        dlg.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        dlg.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        c = QWidget(dlg)
        c.setGeometry(0, 0, 460, 390)
        c.setStyleSheet("background-color: #080B16; border: 1.5px solid rgba(139, 92, 246, 0.4); border-radius: 20px;")
        
        lay = QVBoxLayout(c)
        lay.setContentsMargins(30, 25, 30, 25)
        lay.setSpacing(10)

        t_lbl = QLabel("Добавить запись")
        t_lbl.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        t_lbl.setStyleSheet("color: #8B5CF6; border: none; background: transparent;")
        lay.addWidget(t_lbl)
        
        t_in, a_in, c_in = QLineEdit(), QLineEdit(), QComboBox()
        t_in.setFixedHeight(42)
        a_in.setFixedHeight(42)
        c_in.setFixedHeight(42)
        
        for cat in self.session.query(Category).all(): 
            c_in.addItem(cat.name, cat.id)
        
        lay.addWidget(QLabel("Название:"))
        lay.addWidget(t_in)
        lay.addWidget(QLabel("Автор / Режиссер:"))
        lay.addWidget(a_in)
        lay.addWidget(QLabel("Жанр:"))
        lay.addWidget(c_in)
        
        lay.addSpacing(6)
        b_lay = QHBoxLayout()
        save = QPushButton("Сохранить")
        save.setFixedHeight(42)
        save.setCursor(Qt.CursorShape.PointingHandCursor)
        save.clicked.connect(lambda: (
            self.session.add(MediaItem(title=t_in.text(), author_director=a_in.text(), category_id=c_in.currentData(), status="Доступно")),
            self.session.commit(), self.catalog_screen.load_cards(), dlg.close()
        ))
        b_lay.addWidget(save)
        
        cls = QPushButton("Закрыть")
        cls.setFixedHeight(42)
        cls.setCursor(Qt.CursorShape.PointingHandCursor)
        cls.clicked.connect(dlg.close)
        b_lay.addWidget(cls)
        
        lay.addLayout(b_lay)
        dlg.exec()

    def edit_item(self, item):
        dlg = QDialog(self)
        dlg.setFixedSize(460, 330)
        dlg.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        dlg.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        c = QWidget(dlg)
        c.setGeometry(0, 0, 460, 330)
        c.setStyleSheet("background-color: #080B16; border: 1.5px solid rgba(139, 92, 246, 0.4); border-radius: 20px;")
        
        lay = QVBoxLayout(c)
        lay.setContentsMargins(30, 25, 30, 25)
        lay.setSpacing(12)
        
        t_label = QLabel("Редактировать запись")
        t_label.setFont(QFont("Segoe UI", 18, QFont.Weight.Bold))
        t_label.setStyleSheet("color: #8B5CF6; border: none; background: transparent;")
        lay.addWidget(t_label)

        t_in = QLineEdit(item.title)
        a_in = QLineEdit(item.author_director)
        t_in.setFixedHeight(42)
        a_in.setFixedHeight(42)
        
        lbl_title = QLabel("Название:")
        lbl_title.setStyleSheet("border: none; background: transparent; color: #94A3B8;")
        lay.addWidget(lbl_title)
        lay.addWidget(t_in)

        lbl_author = QLabel("Автор / Режиссер:")
        lbl_author.setStyleSheet("border: none; background: transparent; color: #94A3B8;")
        lay.addWidget(lbl_author)
        lay.addWidget(a_in)
        
        lay.addSpacing(6)
        b_lay = QHBoxLayout()
        upd = QPushButton("Обновить")
        upd.setFixedHeight(42)
        upd.setCursor(Qt.CursorShape.PointingHandCursor)
        upd.clicked.connect(lambda: (
            setattr(item, 'title', t_in.text()), 
            setattr(item, 'author_director', a_in.text()),
            self.session.commit(), 
            self.catalog_screen.load_cards(), 
            dlg.close()
        ))
        b_lay.addWidget(upd)
        
        cls = QPushButton("Закрыть")
        cls.setFixedHeight(42)
        cls.setCursor(Qt.CursorShape.PointingHandCursor)
        cls.clicked.connect(dlg.close)
        b_lay.addWidget(cls)
        
        lay.addLayout(b_lay)
        dlg.exec()

    def delete_item(self, item):
        dlg = QDialog(self)
        dlg.setFixedSize(380, 180)
        dlg.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        dlg.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        c = QWidget(dlg)
        c.setGeometry(0, 0, 380, 180)
        c.setStyleSheet("background-color: #080B16; border: 1.5px solid rgba(236, 72, 153, 0.4); border-radius: 18px;")
        
        lay = QVBoxLayout(c)
        lay.setContentsMargins(25, 20, 25, 20)
        lay.setSpacing(14)
        
        t = QLabel("ПОДТВЕРЖДЕНИЕ")
        t.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        t.setStyleSheet("color: #EC4899; border: none; background: transparent;")
        lay.addWidget(t)
        
        msg = QLabel(f"Удалить «{item.title}»?")
        msg.setStyleSheet("font-size: 15px; color: #CBD5E1; border: none; background: transparent;")
        lay.addWidget(msg)
        lay.addStretch()
        
        b_lay = QHBoxLayout()
        yes_btn = QPushButton("Удалить")
        yes_btn.setFixedHeight(40)
        yes_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        yes_btn.setStyleSheet("background-color: #7F1D1D; border-color: #991B1B;")
        yes_btn.clicked.connect(lambda: (
            self.session.delete(item),
            self.session.commit(),
            self.catalog_screen.load_cards(),
            dlg.close()
        ))
        b_lay.addWidget(yes_btn)
        
        no_btn = QPushButton("Отмена")
        no_btn.setFixedHeight(40)
        no_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        no_btn.clicked.connect(dlg.close)
        b_lay.addWidget(no_btn)
        
        lay.addLayout(b_lay)
        dlg.exec()

    def show_about(self):
        dlg = QDialog(self)
        dlg.setFixedSize(500, 320)
        dlg.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        dlg.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        c = QWidget(dlg)
        c.setGeometry(0, 0, 500, 320)
        c.setStyleSheet("""
            QWidget {
                background-color: #080B16;
                border: 1.5px solid rgba(139, 92, 246, 0.4);
                border-radius: 20px;
            }
            QLabel {
                border: none;
                background: transparent;
            }
        """)
        
        lay = QVBoxLayout(c)
        lay.setContentsMargins(35, 30, 35, 25)
        lay.setSpacing(16)
        
        t = QLabel("О ПРОГРАММЕ")
        t.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        t.setStyleSheet("color: #8B5CF6; letter-spacing: 1px;")
        lay.addWidget(t)
        
        info = QLabel(
            "<span style='color: #94A3B8;'>Проект:</span> <b style='color: #FFFFFF;'>KQINIZ LIBRARY</b><br><br>"
            "<span style='color: #94A3B8;'>Разработчик:</span> <b style='color: #FFFFFF;'>Питаленко Екатерина (группа 22о)</b><br><br>"
            "<span style='color: #94A3B8;'>Стек технологий:</span> <b style='color: #8B5CF6;'>Python, PyQt6, SQLAlchemy, SQLite, Pandas</b>"
        )
        info.setStyleSheet("font-size: 15px; line-height: 1.6;")
        lay.addWidget(info)
        lay.addStretch()
        
        cls = QPushButton("Закрыть")
        cls.setFixedHeight(42)
        cls.setCursor(Qt.CursorShape.PointingHandCursor)
        cls.clicked.connect(dlg.close)
        lay.addWidget(cls)
        dlg.exec()


if __name__ == "__main__":
    session = init_db()
    app = QApplication(sys.argv)
    
    app_font = QFont("Segoe UI", 11)
    app.setFont(app_font)

    app.setStyleSheet(APP_QSS)
    auth = AuthWindow(session)
    auth.show()
    sys.exit(app.exec())