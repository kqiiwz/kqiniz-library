"""
actions.py — общие UI-действия, вынесенные из views.py и dialogs.py
для устранения дублирования.
"""
import database as db
from dialogs import confirm_dialog, message_dialog, reader_picker_dialog


def return_loan_ui(win, loan):
    """UI-обёртка возврата позиции."""
    try:
        db.return_loan(win.session, win.user, loan)
    except (db.ValidationError, db.AccessDenied) as ex:
        message_dialog(win, "Ошибка возврата", str(ex), error=True)
        return
    win.toast.show_message("Позиция возвращена")
    win.data_changed()


def delete_item_ui(win, item):
    """UI-обёртка удаления позиции каталога."""
    if not confirm_dialog(
        win, "Удаление",
        f"Удалить «{item.title}» из каталога?\nДействие нельзя отменить.",
        "Удалить", danger=True,
    ):
        return
    try:
        db.delete_media(win.session, win.user, item)
    except (db.ValidationError, db.AccessDenied) as ex:
        message_dialog(win, "Не удалось удалить", str(ex), error=True)
        return
    win.toast.show_message("Запись удалена")
    win.data_changed()


def delete_user_ui(win, target):
    """UI-обёртка удаления пользователя."""
    if not confirm_dialog(
        win, "Удаление пользователя",
        f"Удалить пользователя «{target.username}»?",
        "Удалить", danger=True,
    ):
        return
    try:
        db.delete_user(win.session, win.user, target)
    except (db.ValidationError, db.AccessDenied) as ex:
        message_dialog(win, "Не удалось удалить", str(ex), error=True)
        return
    win.toast.show_message("Пользователь удалён")
    win.data_changed()


def delete_category_ui(win, cat):
    """UI-обёртка удаления категории."""
    if not confirm_dialog(
        win, "Удаление категории",
        f"Удалить категорию «{cat.name}»?",
        "Удалить", danger=True,
    ):
        return
    try:
        db.delete_category(win.session, win.user, cat)
    except (db.ValidationError, db.AccessDenied) as ex:
        message_dialog(win, "Не удалось удалить", str(ex), error=True)
        return
    win.toast.show_message("Категория удалена")
    win.data_changed()


def reader_picker(win, readers, default=None):
    """Выбор читателя из списка с поиском (QListWidget + QLineEdit)."""
    return reader_picker_dialog(win, readers, default=default)