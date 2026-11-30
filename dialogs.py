"""Диалоговые окна приложения."""
import os
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                             QListWidgetItem, QVBoxLayout, QWidget)
import database as db
from widgets import (AnimatedButton, GlassDialog, add_password_eye, confirm_dialog, lbl,
                     message_dialog)



# Краткие описания для карточек (демо; при желании можно вынести в БД)
SHORT_BLURBS = {
    "Интерстеллар": "Экипаж отправляется через червоточину, чтобы спасти человечество.",
    "Начало": "Вор снов внедряет идею в подсознание богатого наследника.",
    "Бойцовский клуб": "Офисный работник создаёт подпольный клуб и тайную армию.",
    "Криминальное чтиво": "Переплетённые истории гангстеров Лос-Анджелеса.",
    "Побег из Шоушенка": "Банкир отбывает срок и готовит побег десятилетиями.",
    "Сияние": "Семья зимует в отеле, где просыпается зло.",
    "Преступление и наказание": "Студент совершает убийство и сталкивается с совестью.",
    "451 градус по Фаренгейту": "В мире, где книги жгут, пожарный начинает сомневаться.",
    "Основание": "Учёный предсказывает гибель империи и закладывает план спасения.",
    "Зелёная миля": "Надзиратель на блоке смертников встречает необычного заключённого.",
    "Матрица": "Хакер узнаёт, что реальность — симуляция, и присоединяется к сопротивлению.",
    "Дюна": "Наследник дома Атрейдес вступает в борьбу за пустынную планету.",
    "Марсианин": "Астронавт выживает в одиночку на Марсе и ждёт спасения.",
    "Терминатор 2": "Киборг защищает юного Джона Коннора от смертоносной машины.",
    "Гладиатор": "Римский генерал становится гладиатором, чтобы отомстить императору.",
    "Оно": "Дети небольшого города противостоят древнему злу в обличье клоуна.",
    "Мастер и Маргарита": "Дьявол посещает Москву; история любви и романа о Пилате.",
    "Война и мир": "Судьбы дворянских семей на фоне войны с Наполеоном.",
    "Убийство в «Восточном экспрессе»": "Пуаро расследует убийство в застрявшем поезде.",
    "Шерлок Холмс": "Классические расследования гениального сыщика и доктора Ватсона.",
    "Краткая история времени": "Хокинг объясняет устройство Вселенной доступным языком.",
    "Космос": "Саган ведёт читателя от атомов до границ наблюдаемой Вселенной.",
    "Хоббит": "Бильбо отправляется с гномами за сокровищем дракона.",
    "Солярис": "Учёные на станции у разумной планеты сталкиваются с воплощениями памяти.",
    "Паразиты": "Бедная семья постепенно внедряется в дом богачей — с неожиданным финалом.",
    "Малхолланд Драйв": "Загадочная история в Голливуде, где сны и реальность переплетаются.",
    "Джон Уик": "Бывший киллер выходит на тропу войны из-за убитой собаки.",
    "Безумный Макс: Дорога ярости": "Погоня по пустошам за свободу и выживание.",
    "Молчание ягнят": "Агент ФБР обращается к каннибалу-психопату, чтобы поймать маньяка.",
    "Семь": "Детективы охотятся на убийцу, вдохновлённого семью смертными грехами.",
    "Изгоняющий дьявола": "Священники проводят экзорцизм над одержимой девочкой.",
    "Дракула": "Граф-вампир из Трансильвании охотится в викторианской Англии.",
    "Один дома": "Мальчик остаётся дома один и отражает нападение грабителей.",
    "Двенадцать стульев": "Охота за бриллиантами, спрятанными в одном из стульев.",
    "Назад в будущее": "Подросток на машине времени попадает в прошлое своих родителей.",
    "Космическая одиссея 2001 года": "Экспедиция к Юпитеру и загадочный монолит меняют ход эволюции.",
}


def short_blurb(item) -> str:
    """Краткое описание позиции для карточки деталей."""
    if item.title in SHORT_BLURBS:
        return SHORT_BLURBS[item.title]
    if item.kind == "Фильм":
        return f"Фильм ({item.year or 'год не указан'}) режиссёра {item.author_director}. Категория: {item.category.name}."
    return f"Книга ({item.year or 'год не указан'}) автора {item.author_director}. Категория: {item.category.name}."


def _edit(text="", placeholder="", password=False, max_len=100):
    e = QLineEdit(text)
    e.setPlaceholderText(placeholder)
    e.setMaxLength(max_len)
    e.setFixedHeight(42)
    if password:
        e.setEchoMode(QLineEdit.EchoMode.Password)
        add_password_eye(e)
    return e


def _combo(items, current=None):
    c = QComboBox()
    c.setFixedHeight(42)
    for text, data in items:
        c.addItem(text, data)
    if current is not None:
        i = c.findData(current)
        if i >= 0:
            c.setCurrentIndex(i)
    return c


def _run(dlg, action, success_text, win):
    """Выполнить действие сервиса; при ошибке показать в диалоге."""
    from sqlalchemy.exc import SQLAlchemyError
    try:
        action()
    except (db.ValidationError, db.AccessDenied, OSError, SQLAlchemyError) as ex:
        dlg.show_error(str(ex))
        return
    dlg.accept()
    win.toast.show_message(success_text)
    win.data_changed()


def _load_pixmap(poster_path, w, h):
    if not poster_path:
        return None
    full = db.resolve_poster_path(poster_path)
    if not os.path.isfile(full):
        return None
    pm = QPixmap(full)
    if pm.isNull():
        return None
    return pm.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                     Qt.TransformationMode.SmoothTransformation)


# ────────────────────────── записи каталога ─────────────────────────
def media_form(win, item=None):
    editing = item is not None
    d = GlassDialog(win, "Редактировать запись" if editing else "Новая запись", 500)
    title = _edit(item.title if editing else "", "Например: Интерстеллар")
    author = _edit(item.author_director if editing else "", "Автор или режиссёр")
    kind = _combo([(k, k) for k in db.KINDS], item.kind if editing else None)
    year = _edit(str(item.year or "") if editing else "", "Например: 2014", max_len=4)
    cats = _combo([(c.name, c.id) for c in win.session.query(db.Category).order_by(db.Category.name)],
                  item.category_id if editing else None)
    selected_poster = {"value": item.poster_path if editing else None}
    poster_lbl = lbl("", "muted", wrap=True)
    poster_preview = QLabel()
    poster_preview.setFixedSize(96, 132)
    poster_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
    poster_preview.setAcceptDrops(True)
    import ui_styles as S
    poster_preview.setStyleSheet(
        f"background: {S.BG}; border: 1px solid {S.BORDER_SUBTLE}; border-radius: 10px;"
    )

    def _update_poster_ui():
        val = selected_poster["value"]
        pm = _load_pixmap(val, 96, 132)
        if pm is not None:
            poster_preview.setPixmap(pm)
            poster_lbl.setText(os.path.basename(val))
        else:
            poster_preview.clear()
            poster_preview.setText("Нет\nпостера")
            poster_lbl.setText("Картинка не выбрана")

    def choose_poster():
        start_dir = os.path.dirname(db.resolve_poster_path(selected_poster["value"])) or os.path.expanduser("~")
        path, _ = QFileDialog.getOpenFileName(
            d, "Выберите картинку", start_dir,
            "Изображения (*.png *.jpg *.jpeg *.webp *.bmp)"
        )
        if path:
            selected_poster["value"] = path
            _update_poster_ui()

    def clear_poster():
        selected_poster["value"] = None
        _update_poster_ui()

    def _drag_enter(e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def _drop(e):
        urls = e.mimeData().urls()
        if not urls:
            return
        path = urls[0].toLocalFile()
        if path and os.path.isfile(path):
            selected_poster["value"] = path
            _update_poster_ui()

    poster_preview.dragEnterEvent = _drag_enter
    poster_preview.dropEvent = _drop

    _update_poster_ui()
    d.add_field("Название", title)
    d.add_field("Автор / Режиссёр", author)
    row = QHBoxLayout()
    row.setSpacing(12)
    for caption, w in (("Тип", kind), ("Год", year)):
        box = QWidget()
        bl = QVBoxLayout(box)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(10)
        bl.addWidget(lbl(caption, "field"))
        bl.addWidget(w)
        row.addWidget(box)
    d.body.addLayout(row)
    d.add_field("Категория", cats)
    d.body.addWidget(lbl("Постер / обложка", "field"))
    prow = QHBoxLayout()
    prow.setSpacing(12)
    prow.addWidget(poster_preview)
    pcol = QVBoxLayout()
    pcol.setSpacing(8)
    pcol.addWidget(poster_lbl)
    pbtns = QHBoxLayout()
    pbtns.setSpacing(8)
    pick_btn = AnimatedButton("Выбрать файл", "ghost")
    pick_btn.setFixedHeight(36)
    pick_btn.clicked.connect(choose_poster)
    clr_btn = AnimatedButton("Убрать", "ghost")
    clr_btn.setFixedHeight(36)
    clr_btn.clicked.connect(clear_poster)
    pbtns.addWidget(pick_btn)
    pbtns.addWidget(clr_btn)
    pbtns.addStretch()
    pcol.addLayout(pbtns)
    pcol.addStretch()
    prow.addLayout(pcol, 1)
    d.body.addLayout(prow)

    def save():
        # 1.4: сначала валидация, потом save_poster
        try:
            clean_title = db.clean_text(title.text(), "Название")
            clean_author = db.clean_text(author.text(), "Автор / Режиссёр")
            clean_year_val = db.clean_year(year.text())
            if kind.currentData() not in db.KINDS:
                raise db.ValidationError("Выберите тип: книга или фильм")
            if not cats.currentData():
                raise db.ValidationError("Выберите категорию")
        except (db.ValidationError, db.AccessDenied) as ex:
            d.show_error(str(ex))
            return
        # Только потом save_poster
        raw_poster = selected_poster["value"]
        final_poster = None
        newly_saved = None  # путь только что скопированного файла (для отката)
        try:
            if raw_poster is None:
                final_poster = None
            elif item and item.poster_path and os.path.abspath(db.resolve_poster_path(raw_poster)) == os.path.abspath(
                db.resolve_poster_path(item.poster_path)
            ):
                final_poster = item.poster_path
            else:
                final_poster = db.save_poster(raw_poster)
                newly_saved = final_poster
        except (db.ValidationError, OSError) as ex:
            d.show_error(str(ex))
            return

        def act():
            try:
                if editing:
                    db.update_media(
                        win.session, win.user, item, clean_title, clean_author,
                        cats.currentData(), kind.currentData(), clean_year_val, poster_path=final_poster
                    )
                else:
                    db.create_media(
                        win.session, win.user, clean_title, clean_author,
                        cats.currentData(), kind.currentData(), clean_year_val, poster_path=final_poster
                    )
            except Exception:
                # При ошибке записи в БД удаляем только что скопированный постер
                if newly_saved:
                    db.delete_poster(newly_saved)
                raise

        _run(d, act, "Запись сохранена", win)

    d.add_buttons("Сохранить", save)
    title.setFocus()
    d.exec()


def issue_dialog(win, item):
    is_admin = win.user.role == db.ROLE_ADMIN
    d = GlassDialog(win, "Выдача позиции", 440)
    d.body.addWidget(lbl(item.title, "h2"))
    d.body.addWidget(lbl(f"{item.kind} · {item.year or 'год не указан'} · {item.category.name}", "muted"))
    reader_box = None
    if is_admin:
        readers = win.session.query(db.User).order_by(db.User.username).all()
        default_reader = next((u for u in readers if u.id != win.user.id), win.user)
        reader_box = _combo(
            [(f"{u.username} ({db.role_title(u.role)})", u.id) for u in readers],
            default_reader.id,
        )
        d.add_field("Кому выдать (друг / читатель)", reader_box)
    else:
        d.body.addWidget(lbl(f"Читатель: {win.user.username}", "body"))

    def do_issue():
        reader = win.session.get(db.User, reader_box.currentData()) if reader_box else win.user
        _run(
            d,
            lambda: db.issue_item(win.session, win.user, item, reader),
            f"Выдано «{item.title}» → {reader.username}",
            win,
        )

    d.add_buttons("Выдать" if is_admin else "Взять себе", do_issue)
    d.exec()


def media_details(win, item):
    """Красивая карточка позиции: постер, описание, действия."""
    from widgets import cover_pixmap
    import ui_styles as S
    free = item.status == db.STATUS_FREE
    loan = db.active_loan_for(win.session, item)
    is_admin = win.user.role == db.ROLE_ADMIN
    d = GlassDialog(win, item.title, 580)
    d.body.addWidget(lbl(f"{item.kind} · {item.year or 'год не указан'}", "muted"))

    top_info = QHBoxLayout()
    top_info.setSpacing(18)
    # Всегда показываем обложку (файл или заглушка)
    img = QLabel()
    img.setFixedSize(140, 196)
    img.setAlignment(Qt.AlignmentFlag.AlignCenter)
    img.setPixmap(cover_pixmap(item, 140, 196))
    img.setStyleSheet(
        f"border: 1px solid {S.BORDER_HOVER}; border-radius: 14px; background: {S.SURFACE_2};"
    )
    top_info.addWidget(img)

    info_col = QVBoxLayout()
    info_col.setSpacing(6)
    for caption, value in (
        ("Автор / Режиссёр", item.author_director),
        ("Категория", item.category.name),
        ("Статус", item.status),
    ):
        info_col.addWidget(lbl(caption, "field"))
        info_col.addWidget(lbl(value, "body", wrap=True))
    if loan:
        who = loan.user.username if (is_admin or loan.user_id == win.user.id) else "другим читателем"
        info_col.addWidget(lbl("На руках", "field"))
        info_col.addWidget(lbl(f"{who} с {loan.issue_date:%d.%m.%Y}", "body", wrap=True))
    info_col.addSpacing(6)
    info_col.addWidget(lbl("О произведении", "field"))
    blurb = lbl(short_blurb(item), "body", wrap=True)
    blurb.setStyleSheet(f"color: {S.SOFT}; line-height: 1.35;")
    info_col.addWidget(blurb)
    info_col.addStretch()
    top_info.addLayout(info_col, 1)
    d.body.addLayout(top_info)
    d.body.addWidget(d.error)
    d.body.addSpacing(6)

    reader_box = None
    if free and is_admin:
        readers = win.session.query(db.User).order_by(db.User.username).all()
        default_reader = next((u for u in readers if u.id != win.user.id), win.user)
        reader_box = _combo(
            [(f"{u.username} ({db.role_title(u.role)})", u.id) for u in readers],
            default_reader.id,
        )
        d.add_field("Выдать читателю", reader_box)

    row = QHBoxLayout()
    row.setSpacing(10)

    def do_issue():
        reader = win.session.get(db.User, reader_box.currentData()) if reader_box else win.user
        _run(
            d,
            lambda: db.issue_item(win.session, win.user, item, reader),
            f"Выдано «{item.title}» → {reader.username}",
            win,
        )

    def do_return():
        _run(d, lambda: db.return_loan(win.session, win.user, loan), "Позиция возвращена", win)

    def do_edit():
        d.accept()
        media_form(win, item)

    def do_delete():
        d.accept()
        from actions import delete_item_ui
        delete_item_ui(win, item)

    if free:
        b = AnimatedButton("Выдать" if is_admin else "Взять себе", "primary")
        b.clicked.connect(do_issue)
        row.addWidget(b)
    elif loan and (is_admin or loan.user_id == win.user.id):
        b = AnimatedButton("Принять возврат" if is_admin else "Вернуть", "primary")
        b.clicked.connect(do_return)
        row.addWidget(b)
    if is_admin:
        e = AnimatedButton("Изменить", "ghost")
        e.clicked.connect(do_edit)
        x = AnimatedButton("Удалить", "danger")
        x.clicked.connect(do_delete)
        row.addWidget(e)
        row.addWidget(x)
    row.addStretch()
    close = AnimatedButton("Закрыть", "ghost")
    close.clicked.connect(d.reject)
    row.addWidget(close)
    d.body.addLayout(row)
    d.exec()


def loan_details(win, loan):
    is_admin = win.user.role == db.ROLE_ADMIN
    active = loan.return_date is None
    d = GlassDialog(win, f"Выдача #{loan.id}", 480)
    d.body.addWidget(lbl(loan.media_item.title, "h2"))
    d.body.addWidget(lbl(f"{loan.media_item.kind} · {loan.media_item.year or 'год не указан'}", "muted"))
    for caption, value in (
        ("Автор / Режиссёр", loan.media_item.author_director),
        ("Читатель", loan.user.username),
        ("Дата выдачи", f"{loan.issue_date:%d.%m.%Y %H:%M}"),
        ("Дата возврата", f"{loan.return_date:%d.%m.%Y %H:%M}" if loan.return_date else "Ещё не возвращено"),
        ("Статус", "На руках" if active else "Возвращено"),
    ):
        d.body.addWidget(lbl(caption, "field"))
        d.body.addWidget(lbl(value, "body"))
    # 1.3: добавляем d.error в layout
    d.body.addWidget(d.error)
    row = QHBoxLayout()
    row.setSpacing(10)

    def do_return():
        _run(d, lambda: db.return_loan(win.session, win.user, loan), "Позиция возвращена", win)

    if active and (is_admin or loan.user_id == win.user.id):
        b = AnimatedButton("Принять возврат" if is_admin else "Вернуть", "primary")
        b.clicked.connect(do_return)
        row.addWidget(b)
    row.addStretch()
    close = AnimatedButton("Закрыть", "ghost")
    close.clicked.connect(d.reject)
    row.addWidget(close)
    d.body.addLayout(row)
    d.exec()


# ────────────────────────── пользователи ─────────────────────────
def register_dialog(parent, session, on_created=None):
    d = GlassDialog(parent, "Создать аккаунт", 440)
    login = _edit("", "Латиница, цифры, «_» (3–30 симв.)", max_len=30)
    pw = _edit("", "Минимум 6 символов, без пробелов", password=True, max_len=64)
    rep = _edit("", "Повторите пароль", password=True, max_len=64)
    d.add_field("Логин", login)
    d.add_field("Пароль", pw)
    d.add_field("Повтор пароля", rep)

    def save():
        if pw.text() != rep.text():
            d.show_error("Пароли не совпадают")
            return
        try:
            created = db.register_user(session, login.text(), pw.text())
        except (db.ValidationError, db.AccessDenied) as ex:
            d.show_error(str(ex))
            return
        d.accept()
        if on_created:
            on_created(created.username)

    d.add_buttons("Зарегистрироваться", save)
    login.setFocus()
    d.exec()


def period_dialog(win):
    """Выбор периода дат. Возвращает (date_from, date_to) или None."""
    from PyQt6.QtCore import QDate
    from PyQt6.QtWidgets import QDateEdit
    d = GlassDialog(win, "Период выдач", 400)
    today = QDate.currentDate()
    date_from = QDateEdit()
    date_from.setCalendarPopup(True)
    date_from.setDate(QDate(today.year(), today.month(), 1))
    date_from.setFixedHeight(40)
    date_to = QDateEdit()
    date_to.setCalendarPopup(True)
    date_to.setDate(today)
    date_to.setFixedHeight(40)
    d.add_field("С даты", date_from)
    d.add_field("По дату", date_to)
    result = {"ok": False, "from": None, "to": None}

    def accept():
        if date_from.date() > date_to.date():
            d.show_error("Дата «С» не может быть позже даты «По»")
            return
        result["from"] = date_from.date().toPyDate()
        result["to"] = date_to.date().toPyDate()
        result["ok"] = True
        d.accept()

    d.add_buttons("Экспортировать", accept)
    d.exec()
    if not result["ok"]:
        return None
    return result["from"], result["to"]


def user_form(win, user=None):
    editing = user is not None
    d = GlassDialog(win, "Редактировать пользователя" if editing else "Новый пользователь", 440)
    login = _edit(user.username if editing else "", "Латиница, цифры, «_»", max_len=30)
    role = _combo([("Пользователь", db.ROLE_USER), ("Администратор", db.ROLE_ADMIN)],
                  user.role if editing else db.ROLE_USER)
    d.add_field("Логин", login)
    pw = None
    if not editing:
        pw = _edit("", "Минимум 6 символов", password=True, max_len=64)
        d.add_field("Пароль", pw)
    d.add_field("Роль", role)

    def save():
        try:
            if editing:
                db.update_user(win.session, win.user, user, login.text(), role.currentData())
            else:
                db.create_user(win.session, win.user, login.text(), pw.text(), role.currentData())
        except (db.ValidationError, db.AccessDenied) as ex:
            d.show_error(str(ex))
            return
        d.accept()
        # refresh_profile только после успешного сохранения
        if editing and user.id == win.user.id:
            win.refresh_profile()
        win.toast.show_message("Пользователь сохранён")
        win.data_changed()

    d.add_buttons("Сохранить", save)
    login.setFocus()
    d.exec()


def username_dialog(win, target):
    d = GlassDialog(win, "Смена логина", 440)
    login = _edit(target.username, "Латиница, цифры, «_» (3–30 симв.)", max_len=30)
    d.add_field("Новый логин", login)

    def save():
        try:
            db.change_own_username(win.session, target, login.text())
        except (db.ValidationError, db.AccessDenied) as ex:
            d.show_error(str(ex))
            return
        d.accept()
        win.refresh_profile()
        win.toast.show_message("Логин изменён")
        win.data_changed()

    d.add_buttons("Сохранить", save)
    login.setFocus()
    d.exec()


def password_dialog(win, target, own=False):
    d = GlassDialog(win, "Смена пароля" if own else f"Сброс пароля: {target.username}", 440)
    old = _edit("", "Текущий пароль", password=True, max_len=64) if own else None
    new = _edit("", "Минимум 6 символов", password=True, max_len=64)
    rep = _edit("", "Повторите пароль", password=True, max_len=64)
    if own:
        d.add_field("Текущий пароль", old)
    d.add_field("Новый пароль", new)
    d.add_field("Повтор пароля", rep)

    def save():
        if new.text() != rep.text():
            d.show_error("Пароли не совпадают")
            return
        try:
            if own:
                act = lambda: db.change_own_password(win.session, target, old.text(), new.text())
            else:
                act = lambda: db.reset_password(win.session, win.user, target, new.text())
            _run(d, act, "Пароль изменён", win)
        except (db.ValidationError, db.AccessDenied) as ex:
            d.show_error(str(ex))

    d.add_buttons("Сохранить", save)
    (old or new).setFocus()
    d.exec()


# ────────────────────────── выбор позиции / читателя ─────────────────────────
def issue_picker_dialog(win):
    """Окно выбора свободной позиции каталога с поиском (до 25 строк)."""
    from sqlalchemy.orm import joinedload
    free_items = (
        win.session.query(db.MediaItem)
        .options(joinedload(db.MediaItem.category))
        .filter(db.MediaItem.status == db.STATUS_FREE)
        .order_by(db.MediaItem.title)
        .all()
    )
    if not free_items:
        message_dialog(win, "Нет доступных позиций", "Все позиции сейчас выданы.", error=True)
        return None

    d = GlassDialog(win, "Выбор позиции для выдачи", 520)
    search = _edit("", "Поиск по названию или автору…")
    d.body.addWidget(search)
    hint = lbl("Двойной клик по строке — сразу выбрать", "dim")
    d.body.addWidget(hint)
    lst = QListWidget()
    lst.setMinimumHeight(320)
    lst.setSpacing(2)
    lst.setUniformItemSizes(True)
    d.body.addWidget(lst)
    selected = {"item": None}

    def _fill(query=""):
        lst.clear()
        q = (query or "").strip().casefold()
        count = 0
        for it in free_items:
            if count >= 25:
                break
            if q and q not in it.title.casefold() and q not in (it.author_director or "").casefold():
                continue
            line = f"{it.title}\n{it.author_director}  ·  {it.kind}  ·  {it.year or '—'}"
            row = QListWidgetItem(line)
            row.setData(Qt.ItemDataRole.UserRole, it.id)
            row.setSizeHint(QSize(0, 52))
            lst.addItem(row)
            count += 1

    def _accept():
        row = lst.currentItem()
        if not row:
            d.show_error("Выберите позицию из списка")
            return
        item_id = row.data(Qt.ItemDataRole.UserRole)
        selected["item"] = win.session.get(db.MediaItem, item_id)
        d.accept()

    search.textChanged.connect(_fill)
    lst.itemDoubleClicked.connect(lambda _: _accept())
    d.add_buttons("Выбрать", _accept)
    _fill()
    search.setFocus()
    d.exec()
    return selected["item"]


def reader_picker_dialog(win, readers, default=None):
    """Окно выбора читателя с поиском (замена QMenu)."""
    if not readers:
        return default
    d = GlassDialog(win, "Выбор читателя", 420)
    search = _edit("", "Поиск по логину…")
    d.body.addWidget(search)
    lst = QListWidget()
    lst.setMinimumHeight(240)
    d.body.addWidget(lst)
    selected = {"user": None}

    def _fill(query=""):
        lst.clear()
        q = (query or "").strip().casefold()
        count = 0
        for u in readers:
            if count >= 25:
                break
            if q and q not in u.username.casefold():
                continue
            text = f"{u.username}  ({db.role_title(u.role)})"
            row = QListWidgetItem(text)
            row.setData(Qt.ItemDataRole.UserRole, u.id)
            lst.addItem(row)
            count += 1
            if default and u.id == default.id:
                lst.setCurrentItem(row)

    def _accept():
        row = lst.currentItem()
        if not row:
            d.show_error("Выберите читателя")
            return
        uid = row.data(Qt.ItemDataRole.UserRole)
        selected["user"] = win.session.get(db.User, uid)
        d.accept()

    search.textChanged.connect(_fill)
    lst.itemDoubleClicked.connect(lambda _: _accept())
    d.add_buttons("Выбрать", _accept)
    _fill()
    search.setFocus()
    d.exec()
    return selected["user"] or default


# ────────────────────────── категории ─────────────────────────
def category_form(win, cat=None):
    editing = cat is not None
    d = GlassDialog(win, "Переименовать категорию" if editing else "Новая категория", 420)
    name = _edit(cat.name if editing else "", "Например: Фэнтези", max_len=50)
    d.add_field("Название", name)

    def save():
        try:
            if editing:
                act = lambda: db.rename_category(win.session, win.user, cat, name.text())
            else:
                act = lambda: db.create_category(win.session, win.user, name.text())
            _run(d, act, "Категория сохранена", win)
        except (db.ValidationError, db.AccessDenied) as ex:
            d.show_error(str(ex))

    d.add_buttons("Сохранить", save)
    name.setFocus()
    d.exec()