import sys
import traceback
from datetime import datetime
from PyQt6.QtCore import QPoint, QPropertyAnimation, QSize, Qt
from PyQt6.QtGui import QFont, QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout, QLineEdit, QMainWindow,
                             QSizeGrip, QStackedWidget, QVBoxLayout, QWidget)
from sqlalchemy.exc import SQLAlchemyError
import database as db
import ui_styles as S
from dialogs import media_details, password_dialog, register_dialog, username_dialog, message_dialog
from views import (CatalogScreen, CategoriesScreen, ContactsScreen, HomeScreen, JournalScreen,
                   LoansScreen, ReportsScreen, SearchScreen, UsersScreen)
from widgets import (AnimatedBackground, AnimatedButton, Breadcrumbs, HeaderBar, IconNavButton,
                     LogoMark, RightPanel, Toast, add_password_eye, crossfade, icon_from_kind, lbl,
                     logo_pixmap)


# ────────────────────────── глобальный обработчик ошибок ──────────────────────────
def _global_excepthook(exc_type, exc_value, exc_tb):
    """Глобальный sys.excepthook: показывает message_dialog, пишет в audit_log."""
    text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
    try:
        # Пытаемся записать в лог, если есть активная сессия
        app = QApplication.instance()
        if app:
            for w in app.topLevelWidgets():
                if isinstance(w, MainWindow):
                    try:
                        db.add_log(w.session, w.user, f"Критическая ошибка: {exc_value}", commit=True)
                    except Exception:
                        pass
                    message_dialog(w, "Непредвиденная ошибка",
                                   f"Произошла ошибка:\n{exc_value}\n\nПодробности в журнале.", error=True)
                    break
    except Exception:
        pass
    # Не даём приложению упасть
    print(text, file=sys.stderr)


sys.excepthook = _global_excepthook


# ═════════════════════════ ОКНО ВХОДА ═════════════════════════
class AuthWindow(QWidget):
    def __init__(self, session):
        super().__init__()
        self.session = session
        self.setFixedSize(480, 640)
        self.setWindowTitle("KQINIZ LIBRARY — вход")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        bg = AnimatedBackground(radius=S.WINDOW_RADIUS)
        outer.addWidget(bg)
        lay = QVBoxLayout(bg)
        lay.setContentsMargins(40, 16, 40, 26)
        lay.setSpacing(10)
        top = QHBoxLayout()
        top.addStretch()
        close = AnimatedButton("✕", "iconclose")
        close.setFixedSize(34, 34)
        close.setToolTip("Закрыть")
        close.clicked.connect(self.close)
        top.addWidget(close)
        lay.addLayout(top)
        lay.addStretch(1)
        # Логотип с «дыханием» свечения
        lay.addWidget(LogoMark(120, animated=True), 0, Qt.AlignmentFlag.AlignHCenter)
        title = lbl("KQINIZ LIBRARY", "h1")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"letter-spacing: 5px; color: {S.VIOLET_SOFT}; font-size: 30px;")
        lay.addWidget(title)
        sub = lbl("Книги и фильмы — в одном каталоге", "muted")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(sub)
        lay.addSpacing(10)
        # Стеклянная карточка с формой
        card = QFrame()
        card.setObjectName("panel")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(22, 22, 22, 20)
        cl.setSpacing(12)
        self.username = QLineEdit()
        self.username.setPlaceholderText("Логин")
        self.username.setMaxLength(30)
        self.username.setFixedHeight(46)
        self.username.addAction(icon_from_kind("users", S.MUTED, 20), QLineEdit.ActionPosition.LeadingPosition)
        cl.addWidget(self.username)
        self.password = QLineEdit()
        self.password.setPlaceholderText("Пароль")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.setMaxLength(64)
        self.password.setFixedHeight(46)
        self.password.addAction(icon_from_kind("lock", S.MUTED, 20), QLineEdit.ActionPosition.LeadingPosition)
        add_password_eye(self.password)  # «глазик» внутри поля
        cl.addWidget(self.password)
        self.error = lbl("", "error")
        self.error.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.error.setFixedHeight(20)
        cl.addWidget(self.error)
        login = AnimatedButton("Войти в систему", "primary")
        login.setFixedHeight(48)
        login.setDefault(True)
        login.clicked.connect(self.handle_login)
        cl.addWidget(login)
        reg = AnimatedButton("Создать аккаунт", "ghost")
        reg.setFixedHeight(44)
        reg.clicked.connect(self.open_register)
        cl.addWidget(reg)
        lay.addWidget(card)
        lay.addStretch(1)
        self.username.returnPressed.connect(self.password.setFocus)
        self.password.returnPressed.connect(self.handle_login)
        self._faded = False

    def showEvent(self, e):
        super().showEvent(e)
        if not self._faded:  # плавное появление окна входа
            self._faded = True
            self.setWindowOpacity(0.0)
            a = QPropertyAnimation(self, b"windowOpacity", self)
            a.setDuration(450)
            a.setStartValue(0.0)
            a.setEndValue(1.0)
            a.start()
            self._fade = a

    def open_register(self):
        def _on_created(new_login):
            self.username.setText(new_login)
            self.password.clear()
            self.error.setText("")
            self.password.setFocus()

        register_dialog(self, self.session, on_created=_on_created)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.windowHandle():
            self.windowHandle().startSystemMove()

    def shake(self):
        """АНИМАЦИЯ ОБЪЕКТА: окно «трясётся» при неверном пароле."""
        x, y = self.x(), self.y()
        a = QPropertyAnimation(self, b"pos", self)
        a.setDuration(400)
        for t, dx in ((0, 0), (0.15, -12), (0.3, 12), (0.45, -9), (0.6, 9), (0.8, -4), (1, 0)):
            a.setKeyValueAt(t, QPoint(x + dx, y))
        a.start()
        self._shake = a

    def fail(self, text):
        self.error.setText(text)
        self.shake()

    def handle_login(self):
        name, pw = self.username.text().strip(), self.password.text()
        if not name or not pw:
            self.fail("Введите логин и пароль")
            return
        try:
            user = db.authenticate(self.session, name, pw)
        except (SQLAlchemyError, OSError) as ex:
            self.fail(f"Ошибка БД: {ex}")
            return
        if not user:
            self.password.clear()
            self.fail("Неверный логин или пароль")
            return
        self.main_window = MainWindow(self.session, user)
        self.main_window.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.main_window.show()
        self.close()


# ═════════════════════════ ГЛАВНОЕ ОКНО ═════════════════════════
class MainWindow(QMainWindow):
    TITLES = {
        "home": "Главная",
        "catalog": "Каталог",
        "loans": "Выдачи",
        "search": "Поиск",
        "reports": "Отчёты",
        "users": "Пользователи",
        "categories": "Категории",
        "journal": "Журнал действий",
        "contacts": "Контакты",
    }

    def __init__(self, session, user):
        super().__init__()
        self.session = session
        self.user = user
        self.is_admin = user.role == db.ROLE_ADMIN
        self.current_key = "home"
        self._exited = False
        self.setWindowTitle("KQINIZ LIBRARY")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.resize(1380, 860)
        self.setMinimumSize(1280, 760)
        self._panel_collapsed = False
        self._panel_user_override = None  # True/False/None — ручной выбор пользователя
        bg = AnimatedBackground(radius=S.WINDOW_RADIUS)
        self.setCentralWidget(bg)
        root = QVBoxLayout(bg)
        root.setContentsMargins(6, 4, 6, 4)
        root.setSpacing(6)
        root.addWidget(self._build_header())
        body = QHBoxLayout()
        body.setContentsMargins(14, 6, 14, 4)
        body.setSpacing(16)
        body.addWidget(self._build_sidebar())
        center_col = QVBoxLayout()
        center_col.setSpacing(8)
        self.crumbs = Breadcrumbs()
        self.crumbs.navigate.connect(self.show_page)
        center_col.addWidget(self.crumbs)
        self.stack = QStackedWidget()
        center_col.addWidget(self.stack, 1)
        body.addLayout(center_col, 1)
        # Кнопка сворачивания правой панели
        self.panel_toggle = AnimatedButton("◀", "ghost")
        self.panel_toggle.setFixedSize(32, 64)
        self.panel_toggle.setToolTip("Свернуть правую панель")
        self.panel_toggle.setStyleSheet(
            "QPushButton { border-radius: 16px; font-size: 14px; padding: 0; "
            "background: rgba(26,19,66,0.75); border: 1px solid rgba(167,139,250,0.35); }"
            "QPushButton:hover { background: rgba(139,92,246,0.28); }"
        )
        self.panel_toggle.clicked.connect(self._toggle_right_panel)
        body.addWidget(self.panel_toggle, 0, Qt.AlignmentFlag.AlignVCenter)
        self.right_panel = RightPanel(self.user, self)
        self.right_panel.search_submitted.connect(self._run_search_text)
        self.right_panel.logout_requested.connect(lambda: self.logout())
        self.right_panel.username_change_requested.connect(lambda: username_dialog(self, self.user))
        self.right_panel.password_change_requested.connect(lambda: password_dialog(self, self.user, own=True))
        self.right_panel.contacts_requested.connect(lambda: self.show_page("contacts"))
        body.addWidget(self.right_panel)
        root.addLayout(body, 1)
        root.addWidget(self._build_footer())
        self.search = self.right_panel.search_input
        self.search.returnPressed.connect(self.run_search)
        self.toast = Toast(bg)
        self.pages = {}
        self._add_page("home", HomeScreen(self))
        self._add_page("catalog", CatalogScreen(self))
        self._add_page("loans", LoansScreen(self))
        self._add_page("search", SearchScreen(self))
        self._add_page("reports", ReportsScreen(self))
        if self.is_admin:
            self._add_page("users", UsersScreen(self))
            self._add_page("categories", CategoriesScreen(self))
            self._add_page("journal", JournalScreen(self))
        self._add_page("contacts", ContactsScreen(self))
        QShortcut(QKeySequence("Ctrl+K"), self, activated=self._focus_search)
        self.show_page("home")

    def _focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    def _build_header(self):
        header = HeaderBar()
        h = QHBoxLayout(header)
        h.setContentsMargins(20, 0, 14, 0)
        h.setSpacing(10)
        logo = AnimatedButton("KQINIZ LIBRARY", "crumb")
        logo.setIcon(QIcon(logo_pixmap(28)))
        logo.setIconSize(QSize(28, 28))
        logo.setStyleSheet(
            f'QPushButton {{ font-family:"{S.HEAD_FAMILY}"; font-size:17px; letter-spacing:2px; '
            f'color:{S.VIOLET_SOFT}; padding: 4px 8px; }} '
            f'QPushButton:hover {{ color:{S.LIVE_ACCENT}; }}'
        )
        logo.clicked.connect(lambda: self.show_page("home"))
        h.addWidget(logo)
        h.addStretch()
        for text, variant, handler in (
            ("—", "icon", self.showMinimized),
            ("☐", "icon", self._toggle_max),
            ("✕", "iconclose", self.close),
        ):
            b = AnimatedButton(text, variant)
            b.setFixedSize(32, 32)
            b.clicked.connect(handler)
            h.addWidget(b)
        return header

    def _build_sidebar(self):
        side = QFrame()
        side.setObjectName("railCapsule")
        side.setFixedWidth(S.RAIL_WIDTH)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(8, 16, 8, 14)
        lay.setSpacing(8)
        logo_mark = LogoMark(48, parent=side)
        logo_mark.setToolTip("KQINIZ LIBRARY — На главную")
        logo_mark.clicked.connect(lambda: self.show_page("home"))
        lay.addWidget(logo_mark, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addSpacing(8)
        self.nav = {}
        group = QButtonGroup(self)
        group.setExclusive(True)

        def add_icon_nav(key, icon_kind, tip):
            btn = IconNavButton(icon_kind, tip, side)
            btn.clicked.connect(lambda _=False, k=key: self.show_page(k))
            group.addButton(btn)
            self.nav[key] = btn
            lay.addWidget(btn, 0, Qt.AlignmentFlag.AlignHCenter)

        add_icon_nav("home", "home", "Главная")
        add_icon_nav("catalog", "catalog", "Каталог")
        add_icon_nav("loans", "loans", "Выдачи" if self.is_admin else "Мои выдачи")
        add_icon_nav("reports", "reports", "Отчёты")
        if self.is_admin:
            add_icon_nav("users", "users", "Пользователи")
            add_icon_nav("categories", "categories", "Категории")
            add_icon_nav("journal", "journal", "Журнал действий")
        add_icon_nav("contacts", "contacts", "Контакты")
        lay.addStretch()
        out_btn = IconNavButton("logout", "Сменить аккаунт", side)
        out_btn.setCheckable(False)
        out_btn.clicked.connect(lambda: self.logout())
        lay.addWidget(out_btn, 0, Qt.AlignmentFlag.AlignHCenter)
        return side

    def _build_footer(self):
        f = QWidget()
        f.setFixedHeight(32)
        h = QHBoxLayout(f)
        h.setContentsMargins(24, 0, 12, 4)
        h.addWidget(lbl("© 2026 KQINIZ LIBRARY", "dim"))
        h.addStretch()
        h.addWidget(lbl("Питаленко Екатерина · группа 22о", "dim"))
        h.addWidget(QSizeGrip(f))
        return f

    def _add_page(self, key, page):
        self.pages[key] = page
        self.stack.addWidget(page)

    def _set_crumbs(self, key, extra=None):
        title = self.TITLES[key]
        if key == "loans" and not self.is_admin:
            title = "Мои выдачи"
        path = [] if key == "home" else [("Главная", "home")]
        path.append((title, key if extra else None))
        if extra:
            path.append((extra, None))
        self.crumbs.set_path(path)

    def show_page(self, key):
        self.current_key = key
        page = self.pages[key]
        old = self.stack.currentWidget()
        snapshot = old.grab() if (self.isVisible() and old is not None and old is not page) else None
        self.stack.setCurrentWidget(page)
        page.refresh()
        self.right_panel.refresh_stats(self.session)
        if snapshot is not None:
            crossfade(self.stack, snapshot)
        self._set_crumbs(key)
        if key in self.nav:
            self.nav[key].setChecked(True)
        else:
            for b in self.nav.values():
                b.setAutoExclusive(False)
                b.setChecked(False)
                b.setAutoExclusive(True)

    def refresh_profile(self):
        self.right_panel.update_user(self.user)
        if "home" in self.pages:
            self.pages["home"].refresh()

    def data_changed(self):
        self.pages[self.current_key].refresh()
        self.right_panel.refresh_stats(self.session)

    def _run_search_text(self, text: str):
        clean = (text or "").strip()
        if len(clean) < 2:
            self.toast.show_message("Введите минимум 2 символа для поиска")
            return
        self.pages["search"].set_query(clean)
        self.show_page("search")

    def run_search(self):
        self._run_search_text(self.search.text())

    def open_details(self, item):
        self.crumbs.set_path([("Главная", "home"), ("Каталог", "catalog"), (item.title, None)])
        try:
            media_details(self, item)
        finally:
            self._set_crumbs(self.current_key)
            self.right_panel.refresh_stats(self.session)

    def _toggle_max(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def _toggle_right_panel(self):
        """Ручное сворачивание/разворачивание правой панели."""
        self._panel_user_override = not self._panel_collapsed
        self._apply_panel_visibility(force_collapsed=self._panel_user_override)

    def _apply_panel_visibility(self, force_collapsed=None):
        if force_collapsed is None:
            if self._panel_user_override is not None:
                collapsed = self._panel_user_override
            else:
                collapsed = self.width() < 1400
        else:
            collapsed = force_collapsed
        self._panel_collapsed = collapsed
        self.right_panel.setVisible(not collapsed)
        self.panel_toggle.setText("▶" if collapsed else "◀")
        self.panel_toggle.setToolTip("Развернуть панель" if collapsed else "Свернуть панель")

    def resizeEvent(self, e):
        super().resizeEvent(e)
        # Авто-сворачивание при ширине < 1400, если пользователь не задал вручную
        if self._panel_user_override is None:
            self._apply_panel_visibility()
        if self.toast.isVisible():
            self.toast.move((self.width() - self.toast.width()) // 2, self.height() - self.toast.height() - 56)

    def _log_exit(self):
        if not self._exited:
            self._exited = True
            try:
                db.add_log(self.session, self.user, "Выход из системы")
            except Exception:
                self.session.rollback()

    def logout(self, log=True):
        if log:
            self._log_exit()
        else:
            self._exited = True
        # После restore session уже новая; иначе берём текущую
        sess = self.session
        self.auth = AuthWindow(sess)
        self.auth.show()
        self.close()

    def closeEvent(self, e):
        self._log_exit()
        super().closeEvent(e)


def main():
    session = db.init_db()
    app = QApplication(sys.argv)
    head = S.pick_family(S.HEAD_CANDIDATES)
    body = S.pick_family(S.BODY_CANDIDATES)
    S.HEAD_FAMILY = head
    app.setFont(QFont(body, 11))
    app.setStyleSheet(S.build_qss(head, body))
    auth = AuthWindow(session)
    auth.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()