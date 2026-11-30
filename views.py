"""Экраны приложения KQINIZ LIBRARY."""
import os
from datetime import datetime, date
from PyQt6.QtCore import QDate, QEvent, QObject, Qt, QUrl, QTimer
from PyQt6.QtGui import QColor, QDesktopServices
from PyQt6.QtWidgets import (QAbstractItemView, QComboBox, QDateEdit, QFileDialog, QFrame, QGridLayout,
                             QHBoxLayout, QHeaderView, QLineEdit, QMenu, QScrollArea, QTableWidget,
                             QTableWidgetItem, QVBoxLayout, QWidget, QPushButton)
from sqlalchemy.orm import joinedload
import database as db
import ui_styles as S
from actions import delete_category_ui, delete_item_ui, delete_user_ui, return_loan_ui
from dialogs import (category_form, issue_dialog, issue_picker_dialog, loan_details, media_form,
                     password_dialog, period_dialog, user_form)
from widgets import (ActionCard, AnimatedButton, AvatarBubble, CompactMediaCard, GlassDialog,
                     MediaCard, PosterCard, TabBar, confirm_dialog, lbl, message_dialog)

ACCENTS = [S.VIOLET, S.VIOLET_LIGHT, S.LIVE_ACCENT, S.ACCENT_END]


# ────────────────────────── сортируемый элемент таблицы ─────────────────────────
class SortableTableWidgetItem(QTableWidgetItem):
    """QTableWidgetItem с корректной сортировкой чисел и дат."""

    def __lt__(self, other):
        if self is other:
            return False
        my_data = self.data(Qt.ItemDataRole.UserRole)
        other_data = other.data(Qt.ItemDataRole.UserRole)
        if my_data is not None and other_data is not None:
            try:
                return my_data < other_data
            except TypeError:
                pass
        return super().__lt__(other)


def _make_table(headers, stretch_col=0):
    t = QTableWidget(0, len(headers))
    t.setHorizontalHeaderLabels(headers)
    t.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    t.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    t.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    t.verticalHeader().setVisible(False)
    t.setShowGrid(False)
    t.setAlternatingRowColors(False)
    t.setCursor(Qt.CursorShape.PointingHandCursor)
    t.setSortingEnabled(True)
    hh = t.horizontalHeader()
    hh.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)  # порядок строк = порядок запроса, пока пользователь не нажмёт на заголовок
    hh.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
    for i in range(len(headers)):
        hh.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch if i == stretch_col
                                else QHeaderView.ResizeMode.ResizeToContents)
    return t


OBJ_ROLE = Qt.ItemDataRole.UserRole + 1


def _fill_table(table, rows, objs=None):
    """Безопасное заполнение таблицы.
    Сортировка на время заполнения отключается: иначе Qt переставляет строки
    после каждого setItem, и данные перемешиваются или дублируются.
    Объект строки хранится в первой ячейке, поэтому после сортировки по
    заголовку двойной клик и меню работают с нужной записью."""
    hh = table.horizontalHeader()
    section, order = hh.sortIndicatorSection(), hh.sortIndicatorOrder()
    table.setUpdatesEnabled(False)
    table.setSortingEnabled(False)
    try:
        table.clearSelection()
        table.setRowCount(len(rows))
        for r, cells in enumerate(rows):
            for c, cell in enumerate(cells):
                table.setItem(r, c, cell)
            if objs is not None and cells:
                cells[0].setData(OBJ_ROLE, objs[r])
    finally:
        table.setSortingEnabled(True)
        if section >= 0:
            table.sortByColumn(section, order)
        table.setUpdatesEnabled(True)


def _obj_at(table, row):
    """Объект, который отображается в строке row (с учётом текущей сортировки)."""
    it = table.item(row, 0) if row >= 0 else None
    return it.data(OBJ_ROLE) if it is not None else None


def _cell(text, color=None, data=None):
    it = SortableTableWidgetItem(str(text))
    if color:
        it.setForeground(QColor(color))
    if data is not None:
        it.setData(Qt.ItemDataRole.UserRole, data)
    return it


def _bind_row_interactions(table, on_activate=None, on_context=None):
    """Удобная работа со строками: двойной клик, Enter и контекстное меню."""
    if on_activate:
        table.cellDoubleClicked.connect(lambda r, _c: on_activate(r))
    if on_context:
        table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

        def _ctx(pos):
            idx = table.indexAt(pos)
            row = idx.row() if idx.isValid() else table.currentRow()
            if row >= 0:
                table.selectRow(row)
                on_context(row, table.viewport().mapToGlobal(pos))

        table.customContextMenuRequested.connect(_ctx)

    class _EnterFilter(QObject):
        def eventFilter(self, obj, ev):
            if obj is table and ev.type() == QEvent.Type.KeyPress:
                if ev.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and on_activate:
                    r = table.currentRow()
                    if r >= 0:
                        on_activate(r)
                        return True
            return False

    flt = _EnterFilter(table)
    table.installEventFilter(flt)
    table._enter_filter = flt


def _clear_layout(lay):
    from widgets import _safe_delete_later
    while lay.count():
        it = lay.takeAt(0)
        w = it.widget()
        if w is not None:
            w.setParent(None)
            _safe_delete_later(w)
        elif it.layout():
            _clear_layout(it.layout())


class BaseScreen(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.session = win.session
        self.user = win.user
        self.is_admin = win.is_admin

    def refresh(self):
        pass


# ═════════════════════════ ГЛАВНАЯ ═════════════════════════
class HomeScreen(BaseScreen):
    """Главный экран дашборда."""

    def __init__(self, win):
        super().__init__(win)
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 2, 4)
        root.setSpacing(12)
        banner = QFrame()
        banner.setObjectName("banner")
        banner.setFixedHeight(86)
        b_lay = QHBoxLayout(banner)
        b_lay.setContentsMargins(22, 14, 20, 14)
        b_lay.setSpacing(12)
        b_col = QVBoxLayout()
        b_col.setSpacing(2)
        self.hello = lbl("", "h1")
        self.hello.setStyleSheet(f"font-size: 24px; color: {S.TEXT};")
        b_col.addWidget(self.hello)
        b_col.addWidget(lbl("Учёт фильмов и книг, выдач и читателей в едином каталоге", "muted"))
        b_lay.addLayout(b_col)
        b_lay.addStretch()
        self.cta_btn = AnimatedButton(
            "+ Добавить позицию" if self.is_admin else "Открыть каталог",
            "primary",
        )
        self.cta_btn.setFixedHeight(42)
        if self.is_admin:
            self.cta_btn.clicked.connect(lambda: media_form(self.win))
        else:
            self.cta_btn.clicked.connect(lambda: self.win.show_page("catalog"))
        b_lay.addWidget(self.cta_btn)
        root.addWidget(banner)
        root.addWidget(lbl("Популярное", "h2"))
        pop_scroll = QScrollArea()
        pop_scroll.setWidgetResizable(True)
        pop_scroll.setFixedHeight(224)
        pop_scroll.setFrameShape(QFrame.Shape.NoFrame)
        pop_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        pop_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        pop_host = QWidget()
        self.pop_lay = QHBoxLayout(pop_host)
        self.pop_lay.setContentsMargins(4, 6, 8, 10)
        self.pop_lay.setSpacing(14)
        pop_scroll.setWidget(pop_host)
        root.addWidget(pop_scroll)
        # Ряд: админ — «Читатели», пользователь — «Мои выдачи»
        self.row_title = lbl("Читатели" if self.is_admin else "Мои выдачи", "h2")
        root.addWidget(self.row_title)
        readers_scroll = QScrollArea()
        readers_scroll.setWidgetResizable(True)
        readers_scroll.setFixedHeight(96)
        readers_scroll.setFrameShape(QFrame.Shape.NoFrame)
        readers_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        readers_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        readers_host = QWidget()
        self.readers_lay = QHBoxLayout(readers_host)
        self.readers_lay.setContentsMargins(4, 2, 8, 4)
        self.readers_lay.setSpacing(18)
        readers_scroll.setWidget(readers_host)
        root.addWidget(readers_scroll)
        self.tabs = TabBar([
            ("new", "Новинки"),
            ("busy", "Выданные"),
            ("free", "Доступные"),
            ("all", "Все"),
        ])
        self.tabs.tab_changed.connect(lambda _k: self._rebuild_tab_cards())
        root.addWidget(self.tabs)
        tab_scroll = QScrollArea()
        tab_scroll.setWidgetResizable(True)
        tab_scroll.setFrameShape(QFrame.Shape.NoFrame)
        tab_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        tab_host = QWidget()
        self.tab_cards_lay = QHBoxLayout(tab_host)
        self.tab_cards_lay.setContentsMargins(2, 2, 8, 6)
        self.tab_cards_lay.setSpacing(12)
        tab_scroll.setWidget(tab_host)
        root.addWidget(tab_scroll, 1)
        self._all_items = []
        self._appeared = False

    def _rebuild_popular(self, items):
        _clear_layout(self.pop_lay)
        top_items = items[:7]
        mid_idx = len(top_items) // 2
        for i, it in enumerate(top_items):
            p_card = PosterCard(it, featured=(i == mid_idx))
            p_card.clicked.connect(lambda _=False, item=it: self.win.open_details(item))
            if self._appeared:
                p_card.appear(0)
            else:
                p_card.appear(min(i * 40, 240))
            self.pop_lay.addWidget(p_card)
        self.pop_lay.addStretch()

    def _rebuild_readers(self):
        """Админ: ряд читателей. Пользователь: свои активные выдачи."""
        _clear_layout(self.readers_lay)
        if self.is_admin:
            self.row_title.setText("Читатели")
            readers = self.session.query(db.User).order_by(db.User.username).limit(10).all()
            for u in readers:
                cnt = db.active_loans_count(self.session, u)
                col = QVBoxLayout()
                col.setContentsMargins(0, 0, 0, 0)
                col.setSpacing(4)
                av = AvatarBubble(u.username, size=56, badge_count=cnt, clickable=True)
                av.setToolTip(f"{u.username} ({db.role_title(u.role)}) · На руках: {cnt}")
                av.clicked.connect(lambda _=False, usr=u: self._on_reader_click(usr))
                name_lbl = lbl(u.username, "dim")
                name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                name_lbl.setStyleSheet(f"color: {S.MUTED}; font-size: 11px;")
                col.addWidget(av, 0, Qt.AlignmentFlag.AlignHCenter)
                col.addWidget(name_lbl, 0, Qt.AlignmentFlag.AlignHCenter)
                self.readers_lay.addLayout(col)
        else:
            self.row_title.setText("Мои выдачи")
            loans = (
                self.session.query(db.Loan)
                .options(joinedload(db.Loan.media_item))
                .filter(db.Loan.user_id == self.user.id, db.Loan.return_date.is_(None))
                .order_by(db.Loan.issue_date.desc())
                .limit(10)
                .all()
            )
            if not loans:
                self.readers_lay.addWidget(lbl("Нет активных выдач", "muted"))
            else:
                for ln in loans:
                    it = ln.media_item
                    col = QVBoxLayout()
                    col.setContentsMargins(0, 0, 0, 0)
                    col.setSpacing(4)
                    av = AvatarBubble(it.title[:1] if it else "?", size=56, badge_count=0, clickable=True)
                    av.setToolTip(f"{it.title} · с {ln.issue_date:%d.%m.%Y}" if it else "")
                    av.clicked.connect(lambda _=False, item=it: self.win.open_details(item) if item else None)
                    name_lbl = lbl((it.title[:12] + "…") if it and len(it.title) > 12 else (it.title if it else "—"), "dim")
                    name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    name_lbl.setStyleSheet(f"color: {S.MUTED}; font-size: 11px;")
                    col.addWidget(av, 0, Qt.AlignmentFlag.AlignHCenter)
                    col.addWidget(name_lbl, 0, Qt.AlignmentFlag.AlignHCenter)
                    self.readers_lay.addLayout(col)
        self.readers_lay.addStretch()

    def _on_reader_click(self, reader):
        if self.is_admin:
            self.win.show_page("users")
        else:
            self.win.toast.show_message(f"Читатель: {reader.username} ({db.role_title(reader.role)})")

    def _rebuild_tab_cards(self):
        _clear_layout(self.tab_cards_lay)
        key = self.tabs.current_key() or "new"
        items = list(self._all_items)
        if key == "new":
            filtered = sorted(items, key=lambda x: x.id, reverse=True)[:8]
        elif key == "busy":
            filtered = [x for x in items if x.status == db.STATUS_BUSY][:8]
        elif key == "free":
            filtered = [x for x in items if x.status == db.STATUS_FREE][:8]
        else:
            filtered = items[:8]
        if not filtered:
            self.tab_cards_lay.addWidget(lbl("Нет записей в этой вкладке", "muted"))
        else:
            for i, it in enumerate(filtered):
                c = CompactMediaCard(it)
                c.setFixedWidth(185)
                c.clicked.connect(lambda _=False, item=it: self.win.open_details(item))
                if self._appeared:
                    c.appear(0)
                else:
                    c.appear(min(i * 35, 220))
                self.tab_cards_lay.addWidget(c)
        self.tab_cards_lay.addStretch()

    def refresh(self):
        self.hello.setText(f"Здравствуйте, {self.user.username.capitalize()}!")
        self._all_items = self.session.query(db.MediaItem).options(joinedload(db.MediaItem.category)).order_by(db.MediaItem.title).all()
        self._rebuild_popular(self._all_items)
        self._rebuild_readers()
        self._rebuild_tab_cards()
        self._appeared = True


# ═════════════════════════ КАТАЛОГ ═════════════════════════
class CatalogScreen(BaseScreen):
    def __init__(self, win):
        super().__init__(win)
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 2, 4)
        root.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(lbl("Каталог", "h1"))
        top.addStretch()
        self.add_btn = AnimatedButton("+ Добавить позицию", "primary")
        self.add_btn.setFixedHeight(40)
        self.add_btn.clicked.connect(lambda: media_form(self.win))
        self.add_btn.setVisible(self.is_admin)
        top.addWidget(self.add_btn)
        self.import_btn = AnimatedButton("Импорт постеров", "ghost")
        self.import_btn.setFixedHeight(40)
        self.import_btn.clicked.connect(self._import_posters)
        self.import_btn.setVisible(self.is_admin)
        top.addWidget(self.import_btn)
        root.addLayout(top)
        flt = QHBoxLayout()
        flt.setSpacing(10)
        self.q = QLineEdit()
        self.q.setPlaceholderText("Фильтр по названию, автору или году…")
        self.q.setFixedHeight(40)
        self.q.setClearButtonEnabled(True)
        self.kind = QComboBox()
        self.kind.setFixedHeight(40)
        self.kind.addItem("Все типы", None)
        for k in db.KINDS:
            self.kind.addItem(k, k)
        self.cat = QComboBox()
        self.cat.setFixedHeight(40)
        self.status = QComboBox()
        self.status.setFixedHeight(40)
        self.status.addItem("Все статусы", None)
        self.status.addItem(db.STATUS_FREE, db.STATUS_FREE)
        self.status.addItem(db.STATUS_BUSY, db.STATUS_BUSY)
        self.sort = QComboBox()
        self.sort.setFixedHeight(40)
        self.sort.addItem("Название А–Я", "title_asc")
        self.sort.addItem("Название Я–А", "title_desc")
        self.sort.addItem("Год (новые)", "year_desc")
        self.sort.addItem("Год (старые)", "year_asc")
        self.sort.addItem("Автор", "author")
        self.sort.addItem("Статус", "status")
        flt.addWidget(self.q, 1)
        flt.addWidget(self.kind)
        flt.addWidget(self.cat)
        flt.addWidget(self.status)
        flt.addWidget(self.sort)
        root.addLayout(flt)
        # Debounce фильтров
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(200)
        self._debounce_timer.timeout.connect(self.refresh)
        self.q.textChanged.connect(lambda: self._debounce_timer.start())
        self.kind.currentIndexChanged.connect(lambda: self._debounce_timer.start())
        self.cat.currentIndexChanged.connect(lambda: self._debounce_timer.start())
        self.status.currentIndexChanged.connect(lambda: self._debounce_timer.start())
        self.sort.currentIndexChanged.connect(lambda: self._debounce_timer.start())
        self.count_lbl = lbl("", "muted")
        root.addWidget(self.count_lbl)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.grid_host = QWidget()
        self.grid = QGridLayout(self.grid_host)
        self.grid.setSpacing(14)
        self.scroll.setWidget(self.grid_host)
        root.addWidget(self.scroll, 1)
        self._appeared = False

    def _reload_cats(self):
        cur = self.cat.currentData()
        self.cat.blockSignals(True)
        self.cat.clear()
        self.cat.addItem("Все категории", None)
        for c in self.session.query(db.Category).order_by(db.Category.name):
            self.cat.addItem(c.name, c.id)
        idx = self.cat.findData(cur)
        self.cat.setCurrentIndex(idx if idx >= 0 else 0)
        self.cat.blockSignals(False)

    def refresh(self):
        self._reload_cats()
        _clear_layout(self.grid)
        items = self.session.query(db.MediaItem).options(joinedload(db.MediaItem.category)).order_by(db.MediaItem.title).all()
        q = self.q.text()
        k = self.kind.currentData()
        c = self.cat.currentData()
        st = self.status.currentData()
        sort_key = self.sort.currentData()
        filtered = [
            it for it in items
            if (not k or it.kind == k)
            and (not c or it.category_id == c)
            and (not st or it.status == st)
            and db.matches(q, it.title, it.author_director, str(it.year or ""), it.category.name)
        ]
        # Сортировка
        if sort_key == "title_asc":
            filtered.sort(key=lambda x: x.title.casefold())
        elif sort_key == "title_desc":
            filtered.sort(key=lambda x: x.title.casefold(), reverse=True)
        elif sort_key == "year_desc":
            filtered.sort(key=lambda x: x.year or 0, reverse=True)
        elif sort_key == "year_asc":
            filtered.sort(key=lambda x: x.year or 0)
        elif sort_key == "author":
            filtered.sort(key=lambda x: x.author_director.casefold())
        elif sort_key == "status":
            filtered.sort(key=lambda x: x.status)
        self.count_lbl.setText(f"Найдено записей: {len(filtered)}")
        cols = 2
        for i, it in enumerate(filtered):
            accent = ACCENTS[it.id % len(ACCENTS)]
            card = MediaCard(it, accent)
            card.clicked.connect(lambda _=False, item=it: self.win.open_details(item))
            card.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
            card.customContextMenuRequested.connect(
                lambda pos, item=it, w=card: self._card_menu(item, w.mapToGlobal(pos))
            )
            if self._appeared:
                card.appear(0)
            else:
                card.appear(min(i * 35, 320))
            self.grid.addWidget(card, i // cols, i % cols)
        self.grid.setRowStretch((len(filtered) // cols) + 1, 1)
        self._appeared = True

    def _import_posters(self):
        folder = QFileDialog.getExistingDirectory(self, "Папка с постерами", db.BASE_DIR)
        if not folder:
            return
        try:
            linked, missing = db.import_posters_from_folder(self.session, folder, self.user)
        except (db.ValidationError, db.AccessDenied, OSError) as ex:
            message_dialog(self.win, "Ошибка импорта", str(ex), error=True)
            return
        self.win.toast.show_message(f"Постеров привязано: {linked}, без постера: {len(missing)}")
        self.win.data_changed()

    def _card_menu(self, item, global_pos):
        menu = QMenu(self)
        menu.addAction("Открыть карточку", lambda: self.win.open_details(item))
        if item.status == db.STATUS_FREE:
            menu.addAction(
                "Выдать читателю…" if self.is_admin else "Взять себе",
                lambda: issue_dialog(self.win, item),
            )
        else:
            loan = db.active_loan_for(self.session, item)
            if loan and (self.is_admin or loan.user_id == self.user.id):
                menu.addAction(
                    "Принять возврат" if self.is_admin else "Вернуть",
                    lambda l=loan: self._return_loan(l),
                )
        if self.is_admin:
            menu.addSeparator()
            menu.addAction("Изменить", lambda: media_form(self.win, item))
            menu.addAction("Удалить", lambda: self._delete_item(item))
        menu.exec(global_pos)

    def _return_loan(self, loan):
        return_loan_ui(self.win, loan)

    def _delete_item(self, item):
        delete_item_ui(self.win, item)


# ═════════════════════════ ВЫДАЧИ ═════════════════════════
class LoansScreen(BaseScreen):
    def __init__(self, win):
        super().__init__(win)
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 2, 4)
        root.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(lbl("Выдачи" if self.is_admin else "Мои выдачи", "h1"))
        top.addStretch()
        self.issue_btn = AnimatedButton("+ Выдать позицию", "primary")
        self.issue_btn.setFixedHeight(40)
        self.issue_btn.clicked.connect(self._open_issue_picker)
        top.addWidget(self.issue_btn)
        self.ret_btn = AnimatedButton("Вернуть выбранное", "ghost")
        self.ret_btn.setFixedHeight(40)
        self.ret_btn.clicked.connect(self._return_selected)
        top.addWidget(self.ret_btn)
        self.clear_btn = AnimatedButton("Очистить историю", "danger")
        self.clear_btn.setFixedHeight(40)
        self.clear_btn.clicked.connect(self._clear_history)
        self.clear_btn.setVisible(self.is_admin)
        top.addWidget(self.clear_btn)
        root.addLayout(top)
        flt = QHBoxLayout()
        flt.setSpacing(10)
        self.only_active = QComboBox()
        self.only_active.setFixedHeight(40)
        self.only_active.addItem("Все выдачи", "all")
        self.only_active.addItem("Только на руках", "active")
        self.only_active.addItem("Возвращённые", "returned")
        self.only_active.currentIndexChanged.connect(self.refresh)
        flt.addWidget(self.only_active)
        self.q = QLineEdit()
        self.q.setPlaceholderText("Поиск по названию или читателю…")
        self.q.setFixedHeight(40)
        self.q.setClearButtonEnabled(True)
        self.q.textChanged.connect(self.refresh)
        flt.addWidget(self.q, 1)
        root.addLayout(flt)
        headers = ["Позиция", "Читатель", "Выдано", "Возврат", "Статус"] if self.is_admin \
            else ["Позиция", "Выдано", "Возврат", "Статус"]
        self.table = _make_table(headers, stretch_col=0)
        _bind_row_interactions(
            self.table,
            on_activate=self._open_row_details,
            on_context=self._row_menu,
        )
        root.addWidget(self.table, 1)

    def _open_issue_picker(self):
        item = issue_picker_dialog(self.win)
        if item:
            issue_dialog(self.win, item)

    def _loan_at_row(self, row):
        return _obj_at(self.table, row)

    def _open_row_details(self, row):
        loan = self._loan_at_row(row)
        if loan:
            loan_details(self.win, loan)

    def _return_loan(self, loan):
        return_loan_ui(self.win, loan)

    def _clear_history(self):
        if not confirm_dialog(
            self.win, "Очистка истории выдач",
            "Будут удалены все возвращённые выдачи.\nПозиции, которые сейчас на руках, останутся.\n"
            "Действие нельзя отменить.",
            "Очистить", danger=True,
        ):
            return
        try:
            n = db.clear_loan_history(self.session, self.user)
        except (db.ValidationError, db.AccessDenied) as ex:
            message_dialog(self.win, "Не удалось очистить", str(ex), error=True)
            return
        self.win.toast.show_message(f"История очищена, удалено записей: {n}")
        self.win.data_changed()

    def _return_selected(self):
        loan = self._loan_at_row(self.table.currentRow())
        if not loan:
            self.win.toast.show_message("Выберите строку в таблице")
            return
        if loan.return_date is not None:
            self.win.toast.show_message("Эта позиция уже возвращена")
            return
        self._return_loan(loan)

    def _row_menu(self, row, global_pos):
        loan = self._loan_at_row(row)
        if not loan:
            return
        menu = QMenu(self)
        menu.addAction("Подробнее", lambda: loan_details(self.win, loan))
        menu.addAction("Открыть позицию каталога", lambda: self.win.open_details(loan.media_item))
        if loan.return_date is None and (self.is_admin or loan.user_id == self.user.id):
            menu.addSeparator()
            menu.addAction(
                "Принять возврат" if self.is_admin else "Вернуть",
                lambda: self._return_loan(loan),
            )
        menu.exec(global_pos)

    def refresh(self):
        q = self.session.query(db.Loan).options(joinedload(db.Loan.user), joinedload(db.Loan.media_item)).order_by(db.Loan.issue_date.desc())
        if not self.is_admin:
            q = q.filter(db.Loan.user_id == self.user.id)
        mode = self.only_active.currentData()
        txt = self.q.text()
        rows = []
        for ln in q.all():
            if mode == "active" and ln.return_date is not None:
                continue
            if mode == "returned" and ln.return_date is None:
                continue
            if not db.matches(txt, ln.media_item.title, ln.user.username, ln.media_item.author_director):
                continue
            rows.append(ln)
        table_rows = []
        for ln in rows:
            active = ln.return_date is None
            st_text = "На руках" if active else "Возвращено"
            st_col = S.BUSY_PINK if active else S.AVAIL_GREEN
            ret_str = f"{ln.return_date:%d.%m.%Y}" if ln.return_date else "—"
            vals = [
                _cell(ln.media_item.title),
                _cell(ln.user.username, S.VIOLET_SOFT),
                _cell(f"{ln.issue_date:%d.%m.%Y}", S.MUTED, ln.issue_date),
                _cell(ret_str, S.MUTED, ln.return_date),
                _cell(st_text, st_col),
            ] if self.is_admin else [
                _cell(ln.media_item.title),
                _cell(f"{ln.issue_date:%d.%m.%Y}", S.MUTED, ln.issue_date),
                _cell(ret_str, S.MUTED, ln.return_date),
                _cell(st_text, st_col),
            ]
            table_rows.append(vals)
        _fill_table(self.table, table_rows, rows)


# ═════════════════════════ ПОИСК ═════════════════════════
class SearchScreen(BaseScreen):
    def __init__(self, win):
        super().__init__(win)
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 2, 4)
        root.setSpacing(12)
        root.addWidget(lbl("Поиск по каталогу", "h1"))
        row = QHBoxLayout()
        row.setSpacing(10)
        self.box = QLineEdit()
        self.box.setPlaceholderText("Введите название, автора, режиссёра, категорию или год…")
        self.box.setFixedHeight(42)
        self.box.setClearButtonEnabled(True)
        self.box.returnPressed.connect(self.refresh)
        row.addWidget(self.box, 1)
        btn = AnimatedButton("Найти", "primary")
        btn.setFixedSize(120, 42)
        btn.clicked.connect(self.refresh)
        row.addWidget(btn)
        root.addLayout(row)
        self.info = lbl("", "muted")
        root.addWidget(self.info)
        self.table = _make_table(["Группа", "Название", "Детали", "Статус"], stretch_col=1)
        _bind_row_interactions(
            self.table,
            on_activate=self._open_row,
        )
        root.addWidget(self.table, 1)
        self._items = []

    def set_query(self, text):
        self.box.setText(text)
        self.win.search.setText(text)
        self.refresh()

    def _open_row(self, row):
        item_data = _obj_at(self.table, row)
        if item_data is not None:
            if isinstance(item_data, db.MediaItem):
                self.win.open_details(item_data)
            elif isinstance(item_data, db.Loan):
                loan_details(self.win, item_data)
            elif isinstance(item_data, db.User):
                self.win.show_page("users")
            elif isinstance(item_data, db.Category):
                self.win.show_page("categories")

    def refresh(self):
        q = self.box.text().strip()
        self._items = []
        rows = []
        # Каталог
        all_items = self.session.query(db.MediaItem).options(joinedload(db.MediaItem.category)).order_by(db.MediaItem.title).all()
        found_items = [
            it for it in all_items
            if db.matches(q, it.title, it.author_director, it.kind, str(it.year or ""),
                          it.category.name, it.status)
        ]
        for it in found_items:
            st_col = S.AVAIL_GREEN if it.status == db.STATUS_FREE else S.BUSY_PINK
            self._items.append(it)
            rows.append([
                _cell("Каталог", S.VIOLET_LIGHT),
                _cell(it.title),
                _cell(f"{it.author_director} · {it.kind} · {it.year or '—'}", S.MUTED),
                _cell(it.status, st_col),
            ])
        # Выдачи
        loans_q = self.session.query(db.Loan).options(joinedload(db.Loan.user), joinedload(db.Loan.media_item))
        if not self.is_admin:
            loans_q = loans_q.filter(db.Loan.user_id == self.user.id)
        loans = loans_q.all()
        found_loans = [
            ln for ln in loans
            if db.matches(q, ln.media_item.title, ln.user.username, ln.media_item.author_director)
        ]
        for ln in found_loans:
            self._items.append(ln)
            rows.append([
                _cell("Выдача", S.LIVE_ACCENT),
                _cell(ln.media_item.title),
                _cell(f"{ln.user.username} · {ln.issue_date:%d.%m.%Y}", S.MUTED),
                _cell("На руках" if ln.return_date is None else "Возвращено",
                      S.BUSY_PINK if ln.return_date is None else S.AVAIL_GREEN),
            ])
        # Пользователи и категории (только админ)
        if self.is_admin:
            users = self.session.query(db.User).order_by(db.User.username).all()
            found_users = [u for u in users if db.matches(q, u.username, db.role_title(u.role))]
            for u in found_users:
                self._items.append(u)
                rows.append([
                    _cell("Пользователь", S.CYAN),
                    _cell(u.username),
                    _cell(db.role_title(u.role), S.MUTED),
                    _cell(""),
                ])
            cats = self.session.query(db.Category).order_by(db.Category.name).all()
            found_cats = [c for c in cats if db.matches(q, c.name)]
            for c in found_cats:
                self._items.append(c)
                rows.append([
                    _cell("Категория", S.VIOLET_SOFT),
                    _cell(c.name),
                    _cell(f"{len(c.media_items)} записей", S.MUTED),
                    _cell(""),
                ])
        self.info.setText(f"Найдено: {len(self._items)}" + (f" по запросу «{q}»" if q else ""))
        _fill_table(self.table, rows, self._items)


# ═════════════════════════ ОТЧЁТЫ И КОПИИ БД ═════════════════════════
class ReportsScreen(BaseScreen):
    def __init__(self, win):
        super().__init__(win)
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 2, 4)
        root.setSpacing(12)
        root.addWidget(lbl("Отчёты и резервные копии", "h1"))
        top = QHBoxLayout()
        top.setSpacing(10)
        csv_btn = AnimatedButton("Экспорт каталога в CSV", "primary")
        csv_btn.setFixedHeight(40)
        csv_btn.clicked.connect(self._export_catalog)
        top.addWidget(csv_btn)
        loans_btn = AnimatedButton("Экспорт выдач за период", "primary")
        loans_btn.setFixedHeight(40)
        loans_btn.clicked.connect(self._export_loans)
        top.addWidget(loans_btn)
        cats_btn = AnimatedButton("Сводка по категориям", "ghost")
        cats_btn.setFixedHeight(40)
        cats_btn.clicked.connect(self._export_cats)
        top.addWidget(cats_btn)
        if self.is_admin:
            bk_btn = AnimatedButton("Создать копию БД", "ghost")
            bk_btn.setFixedHeight(40)
            bk_btn.clicked.connect(self._backup)
            top.addWidget(bk_btn)
            rst_btn = AnimatedButton("Восстановить из копии", "ghost")
            rst_btn.setFixedHeight(40)
            rst_btn.clicked.connect(self._restore)
            top.addWidget(rst_btn)
        top.addStretch()
        root.addLayout(top)
        self.summary = lbl("", "muted", wrap=True)
        root.addWidget(self.summary)
        self.table = _make_table(["Категория", "Всего позиций", "Доступно", "Выдано"], stretch_col=0)
        root.addWidget(self.table, 1)

    def _export_catalog(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить CSV", "catalog_report.csv", "CSV (*.csv)")
        if not path:
            return
        try:
            db.export_catalog_csv(path, self.session, self.user)
        except OSError as ex:
            message_dialog(self.win, "Ошибка записи", str(ex), error=True)
            return
        self.win.toast.show_message("Отчёт каталога сохранён в CSV")

    def _export_loans(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить CSV", "loans_report.csv", "CSV (*.csv)")
        if not path:
            return
        period = period_dialog(self.win)
        if not period:
            return
        try:
            db.export_loans_csv(path, self.session, period[0], period[1], self.user)
        except OSError as ex:
            message_dialog(self.win, "Ошибка записи", str(ex), error=True)
            return
        self.win.toast.show_message("Отчёт выдач сохранён в CSV")

    def _export_cats(self):
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить CSV", "categories_summary.csv", "CSV (*.csv)")
        if not path:
            return
        try:
            db.export_categories_summary_csv(path, self.session, self.user)
        except OSError as ex:
            message_dialog(self.win, "Ошибка записи", str(ex), error=True)
            return
        self.win.toast.show_message("Сводка по категориям сохранена в CSV")

    def _backup(self):
        os.makedirs(db.BACKUP_DIR, exist_ok=True)
        default_name = os.path.join(db.BACKUP_DIR, f"library_backup_{datetime.now():%Y%m%d_%H%M%S}.db")
        path, _ = QFileDialog.getSaveFileName(self, "Сохранить резервную копию", default_name, "SQLite DB (*.db)")
        if not path:
            return
        try:
            db.backup_database(path, self.user)
        except (db.AccessDenied, OSError) as ex:
            message_dialog(self.win, "Ошибка бэкапа", str(ex), error=True)
            return
        db.add_log(self.session, self.user, f"Создана резервная копия БД ({os.path.basename(path)})")
        self.win.toast.show_message("Резервная копия создана")

    def _restore(self):
        start_dir = db.BACKUP_DIR if os.path.isdir(db.BACKUP_DIR) else db.BASE_DIR
        path, _ = QFileDialog.getOpenFileName(self, "Выберите резервную копию", start_dir, "SQLite DB (*.db)")
        if not path:
            return
        if not confirm_dialog(
            self.win, "Восстановление БД",
            "Текущие данные в базе будут заменены данными из выбранной копии.\nПродолжить?",
            "Восстановить", danger=True,
        ):
            return
        try:
            db.restore_database(self.session, path, self.user)
        except (db.ValidationError, db.AccessDenied, OSError) as ex:
            message_dialog(self.win, "Ошибка восстановления", str(ex), error=True)
            return
        self.win.toast.show_message("База восстановлена. Перезайдите в аккаунт.")
        self.win.logout(log=False)

    def refresh(self):
        cats = self.session.query(db.Category).order_by(db.Category.name).all()
        total = self.session.query(db.MediaItem).count()
        busy = self.session.query(db.MediaItem).filter(db.MediaItem.status == db.STATUS_BUSY).count()
        self.summary.setText(f"Всего в каталоге: {total} · Доступно: {total - busy} · На руках: {busy}")
        rows = []
        for c in cats:
            cnt = len(c.media_items)
            c_busy = sum(1 for m in c.media_items if m.status == db.STATUS_BUSY)
            rows.append([
                _cell(c.name),
                _cell(cnt, data=cnt),
                _cell(cnt - c_busy, S.AVAIL_GREEN, data=cnt - c_busy),
                _cell(c_busy, S.BUSY_PINK, data=c_busy),
            ])
        _fill_table(self.table, rows, cats)


# ═════════════════════════ ПОЛЬЗОВАТЕЛИ (АДМИН) ═════════════════════════
class UsersScreen(BaseScreen):
    def __init__(self, win):
        super().__init__(win)
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 2, 4)
        root.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(lbl("Пользователи", "h1"))
        top.addStretch()
        add_btn = AnimatedButton("+ Новый пользователь", "primary")
        add_btn.setFixedHeight(40)
        add_btn.clicked.connect(lambda: user_form(self.win))
        top.addWidget(add_btn)
        root.addLayout(top)
        self.table = _make_table(["Логин", "Роль", "На руках"], stretch_col=0)
        _bind_row_interactions(
            self.table,
            on_activate=self._edit_row,
            on_context=self._row_menu,
        )
        root.addWidget(self.table, 1)

    def _user_at_row(self, row):
        return _obj_at(self.table, row)

    def _edit_row(self, row):
        u = self._user_at_row(row)
        if u:
            user_form(self.win, u)

    def _row_menu(self, row, global_pos):
        u = self._user_at_row(row)
        if not u:
            return
        menu = QMenu(self)
        menu.addAction("Изменить логин / роль", lambda: user_form(self.win, u))
        menu.addAction("Сбросить пароль", lambda: password_dialog(self.win, u, own=False))
        if u.id != self.user.id:
            menu.addSeparator()
            menu.addAction("Удалить пользователя", lambda: self._delete_user(u))
        menu.exec(global_pos)

    def _delete_user(self, target):
        delete_user_ui(self.win, target)

    def refresh(self):
        users = self.session.query(db.User).order_by(db.User.username).all()
        rows = []
        for u in users:
            active_cnt = db.active_loans_count(self.session, u)
            rows.append([
                _cell(u.username),
                _cell(db.role_title(u.role), S.VIOLET_LIGHT if u.role == db.ROLE_ADMIN else S.AVAIL_GREEN),
                _cell(active_cnt, S.LIVE_ACCENT if active_cnt else S.MUTED, data=active_cnt),
            ])
        _fill_table(self.table, rows, users)


# ═════════════════════════ КАТЕГОРИИ (АДМИН) ═════════════════════════
class CategoriesScreen(BaseScreen):
    def __init__(self, win):
        super().__init__(win)
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 2, 4)
        root.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(lbl("Категории", "h1"))
        top.addStretch()
        add_btn = AnimatedButton("+ Новая категория", "primary")
        add_btn.setFixedHeight(40)
        add_btn.clicked.connect(lambda: category_form(self.win))
        top.addWidget(add_btn)
        root.addLayout(top)
        self.table = _make_table(["Название", "Записей в категории"], stretch_col=0)
        _bind_row_interactions(
            self.table,
            on_activate=self._edit_row,
            on_context=self._row_menu,
        )
        root.addWidget(self.table, 1)

    def _cat_at_row(self, row):
        return _obj_at(self.table, row)

    def _edit_row(self, row):
        c = self._cat_at_row(row)
        if c:
            category_form(self.win, c)

    def _row_menu(self, row, global_pos):
        c = self._cat_at_row(row)
        if not c:
            return
        menu = QMenu(self)
        menu.addAction("Переименовать", lambda: category_form(self.win, c))
        menu.addSeparator()
        menu.addAction("Удалить", lambda: self._delete_cat(c))
        menu.exec(global_pos)

    def _delete_cat(self, cat):
        delete_category_ui(self.win, cat)

    def refresh(self):
        cats = self.session.query(db.Category).order_by(db.Category.name).all()
        rows = [[_cell(c.name),
                 _cell(len(c.media_items), S.VIOLET_LIGHT, data=len(c.media_items))] for c in cats]
        _fill_table(self.table, rows, cats)


# ═════════════════════════ ЖУРНАЛ (АДМИН) ═════════════════════════
class JournalScreen(BaseScreen):
    def __init__(self, win):
        super().__init__(win)
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 2, 4)
        root.setSpacing(12)
        head = QHBoxLayout()
        head.addWidget(lbl("Журнал действий", "h1"))
        head.addStretch()
        clear_btn = AnimatedButton("Очистить журнал", "danger")
        clear_btn.setFixedHeight(40)
        clear_btn.clicked.connect(self._clear_log)
        head.addWidget(clear_btn)
        root.addLayout(head)
        flt = QHBoxLayout()
        flt.setSpacing(10)
        self.q = QLineEdit()
        self.q.setPlaceholderText("Фильтр по пользователю или действию…")
        self.q.setFixedHeight(40)
        self.q.setClearButtonEnabled(True)
        self.date_from = QDateEdit()
        self.date_from.setCalendarPopup(True)
        _today = QDate.currentDate()
        self.date_from.setDate(QDate(_today.year(), _today.month(), 1))
        self.date_from.setFixedHeight(40)
        self.date_from.setMinimumWidth(180)
        self.date_to = QDateEdit()
        self.date_to.setCalendarPopup(True)
        self.date_to.setDate(_today)
        self.date_to.setFixedHeight(40)
        self.date_to.setMinimumWidth(180)
        flt.addWidget(self.q, 1)
        flt.addWidget(lbl("С:", "muted"))
        flt.addWidget(self.date_from)
        flt.addWidget(lbl("По:", "muted"))
        flt.addWidget(self.date_to)
        root.addLayout(flt)
        self.q.textChanged.connect(self._reset_and_render)
        self.date_from.dateChanged.connect(self._reset_and_render)
        self.date_to.dateChanged.connect(self._reset_and_render)
        self.table = _make_table(["Время", "Пользователь", "Действие"], stretch_col=2)
        root.addWidget(self.table, 1)
        self.more_btn = AnimatedButton("Показать ещё (+50)", "ghost")
        self.more_btn.setFixedHeight(36)
        self.more_btn.clicked.connect(self._load_more)
        root.addWidget(self.more_btn, 0, Qt.AlignmentFlag.AlignCenter)
        self._limit = 50
        self._all_logs = []
        self._shown = 0

    def _clear_log(self):
        if not confirm_dialog(
            self.win, "Очистка журнала",
            "Все записи журнала действий будут удалены.\nОстанется одна запись об очистке.\n"
            "Действие нельзя отменить.",
            "Очистить", danger=True,
        ):
            return
        try:
            db.clear_audit_log(self.session, self.user)
        except (db.ValidationError, db.AccessDenied) as ex:
            message_dialog(self.win, "Не удалось очистить", str(ex), error=True)
            return
        self.win.toast.show_message("Журнал очищен")
        self.win.data_changed()

    def _reset_and_render(self):
        self._shown = 50
        self._render_logs()

    def _load_more(self):
        self._shown += 50
        self._render_logs()

    def _render_logs(self):
        txt = self.q.text()
        date_from = self.date_from.date().toPyDate()
        date_to = self.date_to.date().toPyDate()
        filtered = [
            lg for lg in self._all_logs
            if db.matches(txt, lg.username, lg.action)
            and date_from <= lg.timestamp.date() <= date_to
        ]
        shown = filtered[:self._shown]
        rows = [[_cell(f"{lg.timestamp:%d.%m.%Y %H:%M}", S.MUTED, lg.timestamp),
                 _cell(lg.username, S.VIOLET_LIGHT),
                 _cell(lg.action)] for lg in shown]
        _fill_table(self.table, rows)
        self.more_btn.setVisible(len(shown) < len(filtered))

    def refresh(self):
        self._all_logs = self.session.query(db.AuditLog).order_by(db.AuditLog.timestamp.desc()).all()
        self._shown = 50
        self._render_logs()


# ═════════════════════════ КОНТАКТЫ ═════════════════════════
class ContactsScreen(BaseScreen):
    def __init__(self, win):
        super().__init__(win)
        root = QVBoxLayout(self)
        root.setContentsMargins(2, 0, 2, 4)
        root.setSpacing(14)
        root.addWidget(lbl("Контакты и о программе", "h1"))
        card = QFrame()
        card.setObjectName("card")
        lay = QVBoxLayout(card)
        lay.setContentsMargins(24, 20, 24, 20)
        lay.setSpacing(10)
        lay.addWidget(lbl("KQINIZ LIBRARY", "h2"))
        lay.addWidget(lbl("Настольное приложение для учёта книг и фильмов с выдачей читателям.", "body", wrap=True))
        lay.addWidget(lbl("Автор: Питаленко Екатерина · группа 22о", "muted"))
        lay.addWidget(lbl("Почта для связи: support@kqiniz-library.local", "muted"))
        row = QHBoxLayout()
        mail_btn = AnimatedButton("Написать письмо", "primary")
        mail_btn.setFixedHeight(40)
        mail_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("mailto:support@kqiniz-library.local")))
        row.addWidget(mail_btn)
        row.addStretch()
        lay.addLayout(row)
        root.addWidget(card)
        # Форма обратной связи
        fb_card = QFrame()
        fb_card.setObjectName("card")
        fb_lay = QVBoxLayout(fb_card)
        fb_lay.setContentsMargins(24, 20, 24, 20)
        fb_lay.setSpacing(10)
        fb_lay.addWidget(lbl("Обратная связь", "h2"))
        from PyQt6.QtWidgets import QTextEdit
        self.fb_subject = QLineEdit()
        self.fb_subject.setPlaceholderText("Тема обращения")
        self.fb_subject.setFixedHeight(42)
        self.fb_text = QTextEdit()
        self.fb_text.setPlaceholderText("Текст обращения…")
        self.fb_text.setFixedHeight(100)
        fb_lay.addWidget(self.fb_subject)
        fb_lay.addWidget(self.fb_text)
        send_btn = AnimatedButton("Отправить", "primary")
        send_btn.setFixedHeight(40)
        send_btn.clicked.connect(self._send_feedback)
        fb_lay.addWidget(send_btn)
        root.addWidget(fb_card)
        # Список обращений для администратора
        self.fb_table = None
        if self.is_admin:
            admin_card = QFrame()
            admin_card.setObjectName("card")
            admin_lay = QVBoxLayout(admin_card)
            admin_lay.setContentsMargins(24, 20, 24, 20)
            admin_lay.setSpacing(10)
            admin_lay.addWidget(lbl("Обращения пользователей", "h2"))
            self.fb_table = _make_table(["Дата", "Пользователь", "Тема", "Текст"], stretch_col=3)
            admin_lay.addWidget(self.fb_table)
            root.addWidget(admin_card, 1)
        else:
            root.addStretch()

    def _send_feedback(self):
        subject = self.fb_subject.text().strip()
        text = self.fb_text.toPlainText().strip()
        if not subject or not text:
            self.win.toast.show_message("Заполните тему и текст")
            return
        try:
            db.create_feedback(self.session, self.user, subject, text)
        except (db.ValidationError, db.AccessDenied) as ex:
            message_dialog(self.win, "Ошибка", str(ex), error=True)
            return
        self.fb_subject.clear()
        self.fb_text.clear()
        self.win.toast.show_message("Обращение отправлено")
        self.refresh()

    def refresh(self):
        if not self.fb_table:
            return
        from sqlalchemy.orm import joinedload
        items = (
            self.session.query(db.Feedback)
            .options(joinedload(db.Feedback.user))
            .order_by(db.Feedback.created_at.desc())
            .limit(100)
            .all()
        )
        rows = []
        for fb in items:
            preview = (fb.text[:80] + "…") if len(fb.text) > 80 else fb.text
            rows.append([
                _cell(f"{fb.created_at:%d.%m.%Y %H:%M}", S.MUTED, fb.created_at),
                _cell(fb.user.username if fb.user else "—", S.VIOLET_LIGHT),
                _cell(fb.subject),
                _cell(preview, S.MUTED),
            ])
        _fill_table(self.fb_table, rows)