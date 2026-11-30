"""
База данных и бизнес-логика KQINIZ LIBRARY.
Таблицы (7): users, categories, media_items, loans, audit_log, feedback, notifications.
Папки: assets/posters/ (исходники в Git), posters/ (обработанные, в .gitignore).
"""
import csv
import hashlib
import hmac
import os
import random
import re
import shutil
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta

from sqlalchemy import (Boolean, Column, DateTime, ForeignKey, Integer, String, Text,
                        create_engine, event, func)
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "library.db")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
POSTERS_DIR = os.path.join(BASE_DIR, "posters")
ASSETS_POSTERS_DIR = os.path.join(BASE_DIR, "assets", "posters")
ROLE_ADMIN = "admin"
ROLE_USER = "user"
STATUS_FREE = "Доступно"
STATUS_BUSY = "Выдано"
KINDS = ["Книга", "Фильм"]
MAX_ACTIVE_LOANS = 5

# Начальные учётные записи, создаваемые при первом запуске на пустой базе.
# После первого входа смените пароли через меню профиля («Сменить пароль»).
SEED_ADMIN_PASSWORD = "Kq!Admin2026"
SEED_USER_PASSWORD = "Kq!User2026"
SEED_READER_PASSWORD = "Kq!Reader2026"

ENGINE = None
SessionLocal = None
Base = declarative_base()


# ──────────────────────────── ИСКЛЮЧЕНИЯ ────────────────────────────
class ValidationError(Exception):
    """Ошибка валидации ввода."""
    pass


class AccessDenied(Exception):
    """Недостаточно прав."""
    pass


# ──────────────────────────── МОДЕЛИ ────────────────────────────
class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)
    # Убран cascade="all, delete-orphan" — история выдач сохраняется
    loans = relationship("Loan", back_populates="user")
    logs = relationship("AuditLog", back_populates="user")
    feedbacks = relationship("Feedback", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    media_items = relationship("MediaItem", back_populates="category")


class MediaItem(Base):
    __tablename__ = "media_items"
    id = Column(Integer, primary_key=True)
    title = Column(String(100), nullable=False)
    author_director = Column(String(100), nullable=False)
    kind = Column(String(20), nullable=False, default="Книга")
    year = Column(Integer, nullable=True)
    poster_path = Column(String(255), nullable=True)
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    status = Column(String(20), default=STATUS_FREE)
    category = relationship("Category", back_populates="media_items")
    loans = relationship("Loan", back_populates="media_item")


class Loan(Base):
    __tablename__ = "loans"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    media_id = Column(Integer, ForeignKey("media_items.id"), nullable=False)
    issue_date = Column(DateTime, default=datetime.now)
    return_date = Column(DateTime, nullable=True)
    user = relationship("User", back_populates="loans")
    media_item = relationship("MediaItem", back_populates="loans")


class AuditLog(Base):
    __tablename__ = "audit_log"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    username = Column(String(50), nullable=False, default="система")
    action = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.now)
    user = relationship("User", back_populates="logs")


class Feedback(Base):
    """6-я таблица: обращения пользователей."""
    __tablename__ = "feedback"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    subject = Column(String(100), nullable=False)
    text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    user = relationship("User", back_populates="feedbacks")


class Notification(Base):
    """7-я таблица: уведомления пользователей (колокольчик)."""
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    kind = Column(String(20), nullable=False, default="info")  # issue / return / catalog / user / feedback
    text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.now)
    is_read = Column(Boolean, nullable=False, default=False)
    user = relationship("User", back_populates="notifications")


# ──────────────────────── ПАРОЛИ (PBKDF2 + соль) ────────────────────────
_ITER = 120_000


def hash_password(password: str, salt_hex: str = None) -> str:
    salt_hex = salt_hex or os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                             bytes.fromhex(salt_hex), _ITER).hex()
    return f"pbkdf2${_ITER}${salt_hex}${dk}"


def verify_password(password: str, stored: str) -> bool:
    if stored.startswith("pbkdf2$"):
        try:
            _, it, salt_hex, dk = stored.split("$")
            test = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"),
                                       bytes.fromhex(salt_hex), int(it)).hex()
            return hmac.compare_digest(test, dk)
        except (ValueError, TypeError):
            return False
    return hmac.compare_digest(hashlib.sha256(password.encode()).hexdigest(), stored)


# ────────────────────────── КАРТИНКИ (ПОСТЕРЫ) ─────────────────────────
def resolve_poster_path(poster_path: str) -> str:
    if not poster_path:
        return ""
    if os.path.isabs(poster_path):
        return poster_path
    return os.path.join(BASE_DIR, poster_path)


def save_poster(src_path: str) -> str:
    """Копирует изображение в posters/. Проверяет через QImageReader, лимит 4 МБ,
    ресайз до 600 px. PNG сохраняется как PNG, остальное — JPEG с расширением .jpg."""
    if not src_path:
        return None
    if not os.path.isfile(src_path):
        raise ValidationError("Файл изображения не найден")
    if os.path.getsize(src_path) > 4 * 1024 * 1024:
        raise ValidationError("Файл слишком большой (макс. 4 МБ)")
    ext = os.path.splitext(src_path)[1].lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp", ".bmp"):
        raise ValidationError("Поддерживаются форматы: PNG, JPG, JPEG, WEBP, BMP")
    # Формат файла = реальное содержимое: PNG→.png, всё остальное→.jpg
    out_ext = ".png" if ext == ".png" else ".jpg"
    fmt = "PNG" if out_ext == ".png" else "JPEG"
    os.makedirs(POSTERS_DIR, exist_ok=True)
    dest_name = f"poster_{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:8]}{out_ext}"
    dest_abs = os.path.join(POSTERS_DIR, dest_name)

    try:
        from PyQt6.QtCore import Qt
        from PyQt6.QtGui import QImageReader
        reader = QImageReader(src_path)
        if not reader.canRead():
            raise ValidationError("Файл не является корректным изображением")
        img_size = reader.size()
        if img_size.width() > 4000 or img_size.height() > 4000:
            raise ValidationError("Изображение слишком большое (макс. 4000×4000)")
        image = reader.read()
        if image.isNull():
            raise ValidationError("Не удалось прочитать изображение")
        long_side = max(image.width(), image.height())
        if long_side > 600:
            image = image.scaled(
                600, 600,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        if not image.save(dest_abs, fmt, 90):
            raise ValidationError("Не удалось сохранить обработанное изображение")
    except ImportError:
        # Без Qt — копируем и при необходимости переименовываем
        if out_ext != ext:
            dest_name = f"poster_{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:8]}{ext}"
            dest_abs = os.path.join(POSTERS_DIR, dest_name)
        shutil.copy2(src_path, dest_abs)
    return os.path.join("posters", dest_name)


def delete_poster(poster_path: str):
    if not poster_path:
        return
    abs_path = resolve_poster_path(poster_path)
    posters_abs = os.path.abspath(POSTERS_DIR)
    target_abs = os.path.abspath(abs_path)
    if target_abs.startswith(posters_abs + os.sep) and os.path.isfile(target_abs):
        try:
            os.remove(target_abs)
        except OSError:
            pass


# ────────────────────────── ПРОВЕРКА ВВОДА ─────────────────────────
def clean_text(value, field, min_len=1, max_len=100) -> str:
    v = " ".join((value or "").split())
    if len(v) < min_len:
        raise ValidationError(f"Поле «{field}» не может быть пустым" if min_len == 1
                              else f"Поле «{field}»: минимум {min_len} символа")
    if len(v) > max_len:
        raise ValidationError(f"Поле «{field}»: максимум {max_len} символов")
    return v


def clean_username(value) -> str:
    v = (value or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_]{3,30}", v):
        raise ValidationError("Логин: 3–30 символов, только латиница, цифры и «_»")
    return v


def clean_password(value) -> str:
    v = value or ""
    if len(v) < 6:
        raise ValidationError("Пароль: минимум 6 символов")
    if len(v) > 64:
        raise ValidationError("Пароль: максимум 64 символа")
    if " " in v:
        raise ValidationError("Пароль не должен содержать пробелов")
    return v


def clean_year(value):
    v = (str(value) if value is not None else "").strip()
    if not v:
        return None
    # 1.9: проверка isascii() and isdigit()
    if not (v.isascii() and v.isdigit()):
        raise ValidationError("Год должен быть числом (латинские цифры)")
    y = int(v)
    if not 1000 <= y <= datetime.now().year + 1:
        raise ValidationError(f"Год: от 1000 до {datetime.now().year + 1}")
    return y


def matches(query: str, *fields) -> bool:
    q = (query or "").strip().casefold()
    return not q or any(q in (f or "").casefold() for f in fields)


def role_title(role: str) -> str:
    return "Администратор" if role == ROLE_ADMIN else "Пользователь"


# ────────────────────────── ЖУРНАЛ И ПРАВА ─────────────────────────
def add_log(session, user, text, commit=True):
    session.add(AuditLog(user_id=user.id if user else None,
                         username=user.username if user else "система",
                         action=text, timestamp=datetime.now()))
    if commit:
        session.commit()


def _commit(session):
    try:
        session.commit()
    except Exception:
        session.rollback()
        raise


def _require_admin(actor):
    if actor is None or actor.role != ROLE_ADMIN:
        raise AccessDenied("Недостаточно прав: действие доступно только администратору")


def authenticate(session, username, password):
    name = (username or "").strip()
    user = session.query(User).filter(func.lower(User.username) == name.lower()).first()
    if user and verify_password(password or "", user.password_hash):
        if not user.password_hash.startswith("pbkdf2$"):
            user.password_hash = hash_password(password)
        add_log(session, user, "Вход в систему")
        return user
    add_log(session, None, f"Неудачная попытка входа (логин: «{name[:30]}»)")
    return None


# ────────────────────────── УВЕДОМЛЕНИЯ ─────────────────────────
def _admin_ids(session, exclude=()):
    return [r[0] for r in session.query(User.id).filter(User.role == ROLE_ADMIN) if r[0] not in exclude]


def _notify(session, user_ids, text, kind="info"):
    """Добавляет уведомления (без commit — вызывается внутри транзакции действия)."""
    now = datetime.now()
    for uid in set(user_ids):
        session.add(Notification(user_id=uid, kind=kind, text=text, created_at=now, is_read=False))


def unread_count(session, user):
    return (session.query(Notification)
            .filter(Notification.user_id == user.id, Notification.is_read.is_(False)).count())


def list_notifications(session, user, limit=100):
    return (session.query(Notification).filter(Notification.user_id == user.id)
            .order_by(Notification.created_at.desc(), Notification.id.desc()).limit(limit).all())


def mark_notifications_read(session, user):
    (session.query(Notification)
     .filter(Notification.user_id == user.id, Notification.is_read.is_(False))
     .update({"is_read": True}, synchronize_session=False))
    _commit(session)


def clear_notifications(session, user):
    session.query(Notification).filter(Notification.user_id == user.id).delete(synchronize_session=False)
    _commit(session)


# ────────────────────────── КАТАЛОГ ─────────────────────────
def create_media(session, actor, title, author, category_id, kind, year, poster_path=None):
    _require_admin(actor)
    title = clean_text(title, "Название")
    author = clean_text(author, "Автор / Режиссёр")
    year = clean_year(year)
    if kind not in KINDS:
        raise ValidationError("Выберите тип: книга или фильм")
    if not session.get(Category, category_id):
        raise ValidationError("Выберите категорию")
    item = MediaItem(title=title, author_director=author, category_id=category_id,
                     kind=kind, year=year, poster_path=poster_path, status=STATUS_FREE)
    session.add(item)
    _notify(session, [r[0] for r in session.query(User.id) if r[0] != actor.id],
            f"Новая позиция в каталоге: «{title}»", "catalog")
    add_log(session, actor, f"Добавлена запись «{title}»", commit=False)
    _commit(session)
    return item


def update_media(session, actor, item, title, author, category_id, kind, year, poster_path=None):
    _require_admin(actor)
    new_title = clean_text(title, "Название")
    new_author = clean_text(author, "Автор / Режиссёр")
    new_year = clean_year(year)
    if kind not in KINDS:
        raise ValidationError("Выберите тип: книга или фильм")
    if not session.get(Category, category_id):
        raise ValidationError("Выберите категорию")
    old_poster = item.poster_path
    item.title = new_title
    item.author_director = new_author
    item.year = new_year
    item.kind = kind
    item.category_id = category_id
    item.poster_path = poster_path
    add_log(session, actor, f"Изменена запись «{item.title}»", commit=False)
    _commit(session)
    if old_poster and old_poster != poster_path:
        delete_poster(old_poster)


def delete_media(session, actor, item):
    _require_admin(actor)
    if active_loan_for(session, item):
        raise ValidationError("Нельзя удалить: позиция сейчас выдана читателю")
    # 1.8: блокируем удаление при наличии истории выдач
    history_count = session.query(Loan).filter(Loan.media_id == item.id).count()
    if history_count > 0:
        raise ValidationError(
            f"Нельзя удалить: у записи {history_count} выдач в истории."
        )
    title = item.title
    old_poster = item.poster_path
    session.delete(item)
    add_log(session, actor, f"Удалена запись «{title}»", commit=False)
    _commit(session)
    if old_poster:
        delete_poster(old_poster)


def active_loan_for(session, item):
    return (session.query(Loan)
            .filter(Loan.media_id == item.id, Loan.return_date.is_(None)).first())


def active_loans_count(session, user):
    return (session.query(Loan)
            .filter(Loan.user_id == user.id, Loan.return_date.is_(None)).count())


# ────────────────────────── ВЫДАЧИ ─────────────────────────
def issue_item(session, actor, item, reader):
    if actor.role != ROLE_ADMIN and reader.id != actor.id:
        raise AccessDenied("Пользователь может брать позиции только для себя")
    if item.status != STATUS_FREE or active_loan_for(session, item):
        raise ValidationError("Эта позиция уже выдана")
    if active_loans_count(session, reader) >= MAX_ACTIVE_LOANS:
        raise ValidationError(f"Лимит: не более {MAX_ACTIVE_LOANS} позиций на руках одновременно")
    session.add(Loan(user_id=reader.id, media_id=item.id, issue_date=datetime.now()))
    item.status = STATUS_BUSY
    _notify(session, [reader.id],
            f"Вам выдано «{item.title}»" if reader.id != actor.id else f"Вы взяли «{item.title}»", "issue")
    _notify(session, _admin_ids(session, exclude=(actor.id, reader.id)),
            f"Выдача: «{item.title}» → {reader.username}", "issue")
    add_log(session, actor, f"Выдано «{item.title}» → {reader.username}", commit=False)
    _commit(session)


def return_loan(session, actor, loan):
    if actor.role != ROLE_ADMIN and loan.user_id != actor.id:
        raise AccessDenied("Можно вернуть только свою позицию")
    if loan.return_date is not None:
        raise ValidationError("Эта позиция уже возвращена")
    loan.return_date = datetime.now()
    loan.media_item.status = STATUS_FREE
    _notify(session, [loan.user_id],
            f"Вы вернули «{loan.media_item.title}»" if loan.user_id == actor.id
            else f"Принят возврат «{loan.media_item.title}»", "return")
    _notify(session, _admin_ids(session, exclude=(actor.id, loan.user_id)),
            f"Возврат: «{loan.media_item.title}» ({loan.user.username})", "return")
    add_log(session, actor, f"Возврат «{loan.media_item.title}» ({loan.user.username})", commit=False)
    _commit(session)


# ────────────────────────── ПОЛЬЗОВАТЕЛИ ─────────────────────────
def _admins_count(session):
    return session.query(User).filter(User.role == ROLE_ADMIN).count()


def _username_taken(session, name, except_id=None):
    q = session.query(User).filter(func.lower(User.username) == name.lower())
    if except_id:
        q = q.filter(User.id != except_id)
    return q.first() is not None


def register_user(session, username, password):
    username = clean_username(username)
    password = clean_password(password)
    if _username_taken(session, username):
        raise ValidationError("Такой логин уже существует")
    user = User(username=username, password_hash=hash_password(password), role=ROLE_USER)
    session.add(user)
    session.flush()
    _notify(session, _admin_ids(session), f"Новый пользователь: «{username}»", "user")
    add_log(session, user, f"Зарегистрирован новый аккаунт «{username}»", commit=False)
    _commit(session)
    return user


def create_user(session, actor, username, password, role):
    _require_admin(actor)
    username = clean_username(username)
    password = clean_password(password)
    if role not in (ROLE_ADMIN, ROLE_USER):
        raise ValidationError("Некорректная роль")
    if _username_taken(session, username):
        raise ValidationError("Такой логин уже существует")
    user = User(username=username, password_hash=hash_password(password), role=role)
    session.add(user)
    add_log(session, actor, f"Создан пользователь «{username}» ({role_title(role)})", commit=False)
    _commit(session)
    return user


def update_user(session, actor, user, username, role):
    _require_admin(actor)
    username = clean_username(username)
    if role not in (ROLE_ADMIN, ROLE_USER):
        raise ValidationError("Некорректная роль")
    if _username_taken(session, username, except_id=user.id):
        raise ValidationError("Такой логин уже существует")
    if user.id == actor.id and role != user.role:
        raise ValidationError("Нельзя менять собственную роль")
    if user.role == ROLE_ADMIN and role != ROLE_ADMIN and _admins_count(session) <= 1:
        raise ValidationError("Нельзя убрать права у последнего администратора")
    old = user.username
    user.username, user.role = username, role
    add_log(session, actor, f"Изменён пользователь «{old}» → «{username}» ({role_title(role)})", commit=False)
    _commit(session)


def change_own_username(session, user, new_username):
    username = clean_username(new_username)
    if username.lower() == user.username.lower():
        raise ValidationError("Новый логин совпадает с текущим")
    if _username_taken(session, username, except_id=user.id):
        raise ValidationError("Такой логин уже существует")
    old = user.username
    user.username = username
    add_log(session, user, f"Изменён собственный логин «{old}» → «{username}»", commit=False)
    _commit(session)


def reset_password(session, actor, user, new_password):
    _require_admin(actor)
    user.password_hash = hash_password(clean_password(new_password))
    add_log(session, actor, f"Сброшен пароль пользователя «{user.username}»", commit=False)
    _commit(session)


def change_own_password(session, user, old, new):
    if not verify_password(old or "", user.password_hash):
        raise ValidationError("Текущий пароль указан неверно")
    user.password_hash = hash_password(clean_password(new))
    add_log(session, user, "Изменён собственный пароль", commit=False)
    _commit(session)


def delete_user(session, actor, user):
    _require_admin(actor)
    if user.id == actor.id:
        raise ValidationError("Нельзя удалить самого себя")
    if user.role == ROLE_ADMIN and _admins_count(session) <= 1:
        raise ValidationError("Нельзя удалить последнего администратора")
    if active_loans_count(session, user):
        raise ValidationError("У пользователя есть невозвращённые позиции")
    # 1.8: блокируем удаление при истории
    history_count = session.query(Loan).filter(Loan.user_id == user.id).count()
    if history_count > 0:
        raise ValidationError(
            f"Нельзя удалить: у пользователя {history_count} выдач в истории."
        )
    name = user.username
    session.delete(user)
    add_log(session, actor, f"Удалён пользователь «{name}»", commit=False)
    _commit(session)


# ────────────────────────── КАТЕГОРИИ ─────────────────────────
def _category_taken(session, name, except_id=None):
    q = session.query(Category).filter(func.lower(Category.name) == name.lower())
    if except_id:
        q = q.filter(Category.id != except_id)
    return q.first() is not None


def create_category(session, actor, name):
    _require_admin(actor)
    name = clean_text(name, "Название категории", 2, 50)
    if _category_taken(session, name):
        raise ValidationError("Такая категория уже есть")
    session.add(Category(name=name))
    add_log(session, actor, f"Создана категория «{name}»", commit=False)
    _commit(session)


def rename_category(session, actor, cat, name):
    _require_admin(actor)
    name = clean_text(name, "Название категории", 2, 50)
    if _category_taken(session, name, except_id=cat.id):
        raise ValidationError("Такая категория уже есть")
    old, cat.name = cat.name, name
    add_log(session, actor, f"Категория «{old}» переименована в «{name}»", commit=False)
    _commit(session)


def delete_category(session, actor, cat):
    _require_admin(actor)
    if cat.media_items:
        raise ValidationError(f"Нельзя удалить: в категории {len(cat.media_items)} записей. "
                              "Сначала перенесите или удалите их")
    name = cat.name
    session.delete(cat)
    add_log(session, actor, f"Удалена категория «{name}»", commit=False)
    _commit(session)


# ────────────────────────── РЕЗЕРВНАЯ КОПИЯ ─────────────────────────
def backup_database(dest_path, actor=None):
    if actor is not None:
        _require_admin(actor)
    src = sqlite3.connect(DB_PATH)
    dst = sqlite3.connect(dest_path)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()


def check_backup_file(path):
    try:
        con = sqlite3.connect(path)
        try:
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            cols = {r[1] for r in con.execute("PRAGMA table_info(media_items)")}
        finally:
            con.close()
    except sqlite3.DatabaseError:
        return False
    # feedback — 6-я таблица; старые бэкапы без неё тоже принимаем
    return {"users", "categories", "media_items", "loans", "audit_log"} <= tables and "kind" in cols


def _make_engine(path=None):
    """Создаёт ENGINE с PRAGMA foreign_keys=ON. Единая точка инициализации."""
    global ENGINE, SessionLocal
    db_path = path or DB_PATH
    ENGINE = create_engine(f"sqlite:///{db_path}", echo=False)

    @event.listens_for(ENGINE, "connect")
    def _set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    SessionLocal = sessionmaker(bind=ENGINE)
    return ENGINE


def new_session():
    """Новая ORM-сессия (после restore или при старте)."""
    if SessionLocal is None:
        _make_engine()
    return SessionLocal()


def restore_database(session, path, actor=None):
    """Восстанавливает БД из файла. Возвращает новую сессию."""
    global ENGINE
    if actor is not None:
        _require_admin(actor)
    if not check_backup_file(path):
        raise ValidationError("Файл не является резервной копией KQINIZ LIBRARY (или другой версии)")
    os.makedirs(BACKUP_DIR, exist_ok=True)
    safety = os.path.join(BACKUP_DIR, f"safety_before_restore_{datetime.now():%Y%m%d_%H%M%S}.db")
    backup_database(safety)
    try:
        session.close()
    except Exception:
        pass
    if ENGINE is not None:
        ENGINE.dispose()
    src = sqlite3.connect(path)
    dst = sqlite3.connect(DB_PATH)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    _make_engine()
    Base.metadata.create_all(ENGINE)
    _ensure_columns(DB_PATH)
    return new_session()


# ────────────────────────── ЭКСПОРТ CSV ─────────────────────────
def _escape_formula(value: str) -> str:
    """1.5: защита от CSV-инъекций."""
    s = str(value)
    if s and s[0] in ("=", "+", "-", "@"):
        return "'" + s
    return s


def export_catalog_csv(path, session, actor=None):
    from sqlalchemy.orm import joinedload
    items = session.query(MediaItem).options(joinedload(MediaItem.category)).order_by(MediaItem.title).all()
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Название", "Автор / Режиссёр", "Тип", "Год", "Категория", "Статус"])
        for it in items:
            writer.writerow([
                _escape_formula(it.title),
                _escape_formula(it.author_director),
                _escape_formula(it.kind),
                _escape_formula(str(it.year or "")),
                _escape_formula(it.category.name),
                _escape_formula(it.status),
            ])
    if actor:
        add_log(session, actor, f"Экспорт каталога в CSV ({os.path.basename(path)})")


def export_loans_csv(path, session, date_from=None, date_to=None, actor=None):
    from sqlalchemy.orm import joinedload
    q = session.query(Loan).options(joinedload(Loan.user), joinedload(Loan.media_item)).order_by(Loan.issue_date.desc())
    if date_from:
        q = q.filter(Loan.issue_date >= datetime.combine(date_from, datetime.min.time()))
    if date_to:
        q = q.filter(Loan.issue_date <= datetime.combine(date_to, datetime.max.time()))
    loans = q.all()
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Позиция", "Читатель", "Дата выдачи", "Дата возврата", "Статус"])
        for ln in loans:
            writer.writerow([
                _escape_formula(ln.media_item.title),
                _escape_formula(ln.user.username),
                _escape_formula(ln.issue_date.strftime("%d.%m.%Y %H:%M")),
                _escape_formula(ln.return_date.strftime("%d.%m.%Y %H:%M") if ln.return_date else "—"),
                _escape_formula("На руках" if ln.return_date is None else "Возвращено"),
            ])
    if actor:
        add_log(session, actor, f"Экспорт выдач в CSV ({os.path.basename(path)})")


def export_categories_summary_csv(path, session, actor=None):
    cats = session.query(Category).order_by(Category.name).all()
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(["Категория", "Всего", "Доступно", "Выдано"])
        for c in cats:
            total = len(c.media_items)
            busy = sum(1 for m in c.media_items if m.status == STATUS_BUSY)
            writer.writerow([_escape_formula(c.name), total, total - busy, busy])
    if actor:
        add_log(session, actor, f"Экспорт сводки по категориям в CSV ({os.path.basename(path)})")


# ────────────────────────── ОБРАТНАЯ СВЯЗЬ ─────────────────────────
def create_feedback(session, user, subject, text):
    subject = clean_text(subject, "Тема", 2, 100)
    text = clean_text(text, "Текст", 5, 2000)
    fb = Feedback(user_id=user.id, subject=subject, text=text)
    session.add(fb)
    _notify(session, _admin_ids(session, exclude=(user.id,)),
            f"Новое обращение от {user.username}: «{subject}»", "feedback")
    add_log(session, user, f"Отправлено обращение: «{subject}»", commit=False)
    _commit(session)
    return fb


# ────────────────────────── ИНИЦИАЛИЗАЦИЯ ─────────────────────────
def _ensure_columns(path):
    if not os.path.exists(path):
        return
    con = sqlite3.connect(path)
    try:
        media = {r[1] for r in con.execute("PRAGMA table_info(media_items)")}
        if media and "poster_path" not in media:
            con.execute("ALTER TABLE media_items ADD COLUMN poster_path VARCHAR(255)")
        con.execute("PRAGMA foreign_keys=ON")
        con.commit()
    finally:
        con.close()


def _schema_ok(path):
    if not os.path.exists(path):
        return True
    con = sqlite3.connect(path)
    try:
        media = {r[1] for r in con.execute("PRAGMA table_info(media_items)")}
        audit = {r[1] for r in con.execute("PRAGMA table_info(audit_log)")}
    finally:
        con.close()
    if not media and not audit:
        return True
    return {"kind", "year"} <= media and "username" in audit


# (title, author, category, kind, year, poster_slug)
MEDIA_SEED = [
    ("Интерстеллар", "Кристофер Нолан", "Фантастика", "Фильм", 2014, "interstellar"),
    ("Начало", "Кристофер Нолан", "Фантастика", "Фильм", 2010, "inception"),
    ("Бойцовский клуб", "Дэвид Финчер", "Арт-хаус", "Фильм", 1999, "fight_club"),
    ("Криминальное чтиво", "Квентин Тарантино", "Боевик", "Фильм", 1994, "pulp_fiction"),
    ("Побег из Шоушенка", "Фрэнк Дарабонт", "Классика", "Фильм", 1994, "shawshank_redemption"),
    ("Сияние", "Стэнли Кубрик", "Ужасы", "Фильм", 1980, "the_shining"),
    ("Преступление и наказание", "Фёдор Достоевский", "Классика", "Книга", 1866, "crime_and_punishment"),
    ("451 градус по Фаренгейту", "Рэй Брэдбери", "Фантастика", "Книга", 1953, "fahrenheit_451"),
    ("Основание", "Айзек Азимов", "Фантастика", "Книга", 1951, "foundation"),
    ("Зелёная миля", "Фрэнк Дарабонт", "Детектив", "Фильм", 1999, "green_mile"),
    ("Матрица", "Лана и Лилли Вачовски", "Фантастика", "Фильм", 1999, "the_matrix"),
    ("Дюна", "Дени Вильнев", "Фантастика", "Фильм", 2021, "dune_2021"),
    ("Марсианин", "Ридли Скотт", "Научпоп", "Фильм", 2015, "the_martian"),
    ("Терминатор 2", "Джеймс Кэмерон", "Боевик", "Фильм", 1991, "terminator_2"),
    ("Гладиатор", "Ридли Скотт", "Боевик", "Фильм", 2000, "gladiator"),
    ("Оно", "Стивен Кинг", "Ужасы", "Книга", 1986, "it_king"),
    ("Мастер и Маргарита", "Михаил Булгаков", "Классика", "Книга", 1967, "master_and_margarita"),
    ("Война и мир", "Лев Толстой", "Классика", "Книга", 1869, "war_and_peace"),
    ("Убийство в «Восточном экспрессе»", "Агата Кристи", "Детектив", "Книга", 1934, "murder_orient_express"),
    ("Шерлок Холмс", "Артур Конан Дойл", "Детектив", "Книга", 1892, "sherlock_holmes"),
    ("Краткая история времени", "Стивен Хокинг", "Научпоп", "Книга", 1988, "brief_history_of_time"),
    ("Космос", "Карл Саган", "Научпоп", "Книга", 1980, "cosmos_sagan"),
    ("Хоббит", "Дж. Р. Р. Толкин", "Фантастика", "Книга", 1937, "the_hobbit"),
    ("Солярис", "Станислав Лем", "Фантастика", "Книга", 1961, "solaris"),
    ("Паразиты", "Пон Джун-хо", "Арт-хаус", "Фильм", 2019, "parasite"),
    ("Малхолланд Драйв", "Дэвид Линч", "Арт-хаус", "Фильм", 2001, "mulholland_drive"),
    ("Джон Уик", "Чад Стахелски", "Боевик", "Фильм", 2014, "john_wick"),
    ("Безумный Макс: Дорога ярости", "Джордж Миллер", "Боевик", "Фильм", 2015, "mad_max_fury_road"),
    ("Молчание ягнят", "Джонатан Демми", "Детектив", "Фильм", 1991, "silence_of_the_lambs"),
    ("Семь", "Дэвид Финчер", "Детектив", "Фильм", 1995, "se7en"),
    ("Изгоняющий дьявола", "Уильям Фридкин", "Ужасы", "Фильм", 1973, "the_exorcist"),
    ("Дракула", "Брэм Стокер", "Ужасы", "Книга", 1897, "dracula"),
    ("Один дома", "Крис Коламбус", "Комедия", "Фильм", 1990, "home_alone"),
    ("Двенадцать стульев", "Ильф и Петров", "Комедия", "Книга", 1928, "twelve_chairs"),
    ("Назад в будущее", "Роберт Земекис", "Комедия", "Фильм", 1985, "back_to_the_future"),
    ("Космическая одиссея 2001 года", "Стэнли Кубрик", "Фантастика", "Фильм", 1968, "2001_space_odyssey"),
]

SEED_POSTER_SLUGS = {title: slug for title, _a, _c, _k, _y, slug in MEDIA_SEED}


def _seed(session):
    rnd = random.Random(7)
    now = datetime.now()
    users = [
        User(username="admin", password_hash=hash_password(SEED_ADMIN_PASSWORD), role=ROLE_ADMIN),
        User(username="user", password_hash=hash_password(SEED_USER_PASSWORD), role=ROLE_USER),
    ]
    for name in ("anna", "ivan", "maria", "oleg"):
        users.append(User(username=name, password_hash=hash_password(SEED_READER_PASSWORD), role=ROLE_USER))
    session.add_all(users)
    cats = {n: Category(name=n) for n in
            ["Фантастика", "Детектив", "Научпоп", "Арт-хаус", "Боевик", "Классика", "Ужасы", "Комедия"]}
    session.add_all(cats.values())
    session.flush()
    items = []
    for title, author, cat, kind, year, _slug in MEDIA_SEED:
        items.append(MediaItem(title=title, author_director=author, category_id=cats[cat].id,
                               kind=kind, year=year, status=STATUS_FREE))
    session.add_all(items)
    session.flush()
    readers = users[1:]
    busy = rnd.sample(items, 11)
    for it in busy:
        rd = rnd.choice(readers)
        session.add(Loan(user_id=rd.id, media_id=it.id,
                         issue_date=now - timedelta(days=rnd.randint(1, 20), hours=rnd.randint(0, 8))))
        it.status = STATUS_BUSY
    free = [i for i in items if i not in busy]
    for it in rnd.sample(free, 9):
        rd = rnd.choice(readers)
        issued = now - timedelta(days=rnd.randint(25, 80))
        session.add(Loan(user_id=rd.id, media_id=it.id, issue_date=issued,
                         return_date=issued + timedelta(days=rnd.randint(3, 20))))
    admin = users[0]
    for text, days in [("Система инициализирована, загружены тестовые данные", 30),
                       ("Создана категория «Ужасы»", 29),
                       ("Создана категория «Комедия»", 29),
                       ("Добавлены записи каталога (пакетная загрузка)", 28)]:
        session.add(AuditLog(user_id=admin.id, username=admin.username, action=text,
                             timestamp=now - timedelta(days=days)))
    session.commit()


def clear_audit_log(session, actor):
    """Очистка журнала (только админ). Оставляет одну запись о самой очистке."""
    _require_admin(actor)
    session.query(AuditLog).delete()
    session.add(AuditLog(
        user_id=actor.id,
        username=actor.username,
        action="Журнал действий очищен администратором",
        timestamp=datetime.now(),
    ))
    session.commit()


def clear_loan_history(session, actor):
    """Очистка истории выдач (только админ): удаляются ТОЛЬКО возвращённые выдачи,
    позиции «на руках» остаются. Возвращает число удалённых записей."""
    _require_admin(actor)
    q = session.query(Loan).filter(Loan.return_date.isnot(None))
    n = q.count()
    q.delete(synchronize_session=False)
    add_log(session, actor, f"История выдач очищена (удалено возвращённых записей: {n})", commit=False)
    _commit(session)
    session.expire_all()
    return n


def slugify(text: str) -> str:
    """Транслитерация названия → slug (латиница, подчёркивания)."""
    table = {
        "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
        "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
        "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
        "ф": "f", "х": "h", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
        "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
    }
    out = []
    for ch in (text or "").lower().strip():
        if ch in table:
            out.append(table[ch])
        elif ("a" <= ch <= "z") or ("0" <= ch <= "9"):
            out.append(ch)
        elif ch in " -–—.,:;!?«»\"'()[]{}":
            out.append("_")
        else:
            out.append("_")
    s = re.sub(r"_+", "_", "".join(out)).strip("_")
    return s or "item"


def _find_asset_poster(slug: str):
    """Ищет файл <slug>.(jpg|jpeg|png|webp) в assets/posters/."""
    if not slug or not os.path.isdir(ASSETS_POSTERS_DIR):
        return None
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        path = os.path.join(ASSETS_POSTERS_DIR, slug + ext)
        if os.path.isfile(path):
            return path
    return None


def sync_seed_posters(session):
    """Привязывает постеры из assets/posters/ к позициям без poster_path.
    Идемпотентна. Возвращает (привязано, не_найдено, ошибки)."""
    linked = missing = errors = 0
    items = session.query(MediaItem).filter(
        (MediaItem.poster_path.is_(None)) | (MediaItem.poster_path == "")
    ).all()
    for it in items:
        slug = SEED_POSTER_SLUGS.get(it.title) or slugify(it.title)
        src = _find_asset_poster(slug)
        if not src:
            missing += 1
            continue
        try:
            it.poster_path = save_poster(src)
            linked += 1
        except Exception:
            errors += 1
    if linked:
        try:
            add_log(session, None, f"Синхронизация постеров: привязано {linked}, не найдено {missing}, ошибок {errors}")
        except Exception:
            session.rollback()
            session.commit()
    else:
        session.commit()
    return linked, missing, errors


def import_posters_from_folder(session, folder, actor=None):
    """Импорт постеров из произвольной папки по slug/названию файла.
    Возвращает (привязано, список без постера)."""
    if actor is not None:
        _require_admin(actor)
    if not os.path.isdir(folder):
        raise ValidationError("Папка не найдена")
    # Индекс файлов: stem → path
    files = {}
    for name in os.listdir(folder):
        stem, ext = os.path.splitext(name)
        if ext.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            files[stem.lower()] = os.path.join(folder, name)
    linked = 0
    for it in session.query(MediaItem).all():
        if it.poster_path:
            continue
        slug = SEED_POSTER_SLUGS.get(it.title) or slugify(it.title)
        src = files.get(slug.lower()) or files.get(slugify(it.title))
        if not src:
            continue
        try:
            it.poster_path = save_poster(src)
            linked += 1
        except Exception:
            continue
    still_missing = [
        it.title for it in session.query(MediaItem).filter(
            (MediaItem.poster_path.is_(None)) | (MediaItem.poster_path == "")
        ).all()
    ]
    if actor:
        add_log(session, actor, f"Импорт постеров из папки: привязано {linked}, без постера {len(still_missing)}")
    else:
        session.commit()
    return linked, still_missing


def init_db():
    global ENGINE
    if not _schema_ok(DB_PATH):
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        shutil.move(DB_PATH, DB_PATH.replace(".db", f"_old_{stamp}.db"))
    _make_engine()
    Base.metadata.create_all(ENGINE)
    _ensure_columns(DB_PATH)
    session = new_session()
    if session.query(User).count() == 0:
        _seed(session)
    # Подтягиваем постеры из assets/posters/ (можно докладывать позже)
    try:
        sync_seed_posters(session)
    except Exception:
        session.rollback()
    return session