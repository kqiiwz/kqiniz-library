import os
import hashlib
from datetime import datetime
import random
from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, DateTime, Text
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(128), nullable=False)
    role = Column(String(20), nullable=False)
    loans = relationship('Loan', back_populates='user', cascade="all, delete-orphan")
    logs = relationship('AuditLog', back_populates='user', cascade="all, delete-orphan")

class Category(Base):
    __tablename__ = 'categories'
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True, nullable=False)
    media_items = relationship('MediaItem', back_populates='category', cascade="all, delete-orphan")

class MediaItem(Base):
    __tablename__ = 'media_items'
    id = Column(Integer, primary_key=True)
    title = Column(String(100), nullable=False)
    author_director = Column(String(100), nullable=False)
    category_id = Column(Integer, ForeignKey('categories.id'), nullable=False)
    status = Column(String(20), default='Доступно')
    
    category = relationship('Category', back_populates='media_items')
    loans = relationship('Loan', back_populates='media_item', cascade="all, delete-orphan")

class Loan(Base):
    __tablename__ = 'loans'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    media_id = Column(Integer, ForeignKey('media_items.id'), nullable=False)
    issue_date = Column(DateTime, default=datetime.utcnow)
    return_date = Column(DateTime, nullable=True)
    
    user = relationship('User', back_populates='loans')
    media_item = relationship('MediaItem', back_populates='loans')

class AuditLog(Base):
    __tablename__ = 'audit_log'
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    action = Column(Text, nullable=False)
    timestamp = Column(DateTime, default=datetime.utcnow)
    
    user = relationship('User', back_populates='logs')

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def init_db():
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "library.db")
    engine = create_engine(f"sqlite:///{db_path}", echo=False)
    
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    
    Session = sessionmaker(bind=engine)
    session = Session()

    admin = User(username="admin", password_hash=hash_password("admin123"), role="admin")
    regular_user = User(username="user", password_hash=hash_password("user123"), role="user")
    session.add_all([admin, regular_user])
    session.commit()

    cat_names = ["Фантастика", "Детектив", "Научпоп", "Арт-хаус", "Боевик", "Классика"]
    categories = {name: Category(name=name) for name in cat_names}
    session.add_all(categories.values())
    session.commit()

    real_media = [
        ("Интерстеллар", "Кристофер Нолан", "Фантастика"),
        ("Начало", "Кристофер Нолан", "Фантастика"),
        ("Бойцовский клуб", "Дэвид Финчер", "Арт-хаус"),
        ("Криминальное чтиво", "Квентин Тарантино", "Боевик"),
        ("Побег из Шоушенка", "Фрэнк Дарабонт", "Классика"),
        ("Сияние", "Стэнли Кубрик", "Детектив"),
        ("Преступление и наказание", "Фёдор Достоевский", "Классика"),
        ("451 градус по Фаренгейту", "Рэй Брэдбери", "Фантастика"),
        ("Основание", "Айзек Азимов", "Фантастика"),
        ("Зеленая миля", "Фрэнк Дарабонт", "Детектив"),
        ("Матрица", "Лана и Лилли Вачовски", "Фантастика"),
        ("Дюна", "Дени Вильнев", "Фантастика"),
        ("Марсианин", "Ридли Скотт", "Научпоп"),
        ("Терминатор 2", "Джеймс Кэмерон", "Боевик"),
        ("Гладиатор", "Ридли Скотт", "Боевик"),
        ("Оно", "Стивен Кинг", "Детектив")
    ]

    media_items = []
    for title, author, cat_name in real_media:
        item = MediaItem(
            title=title,
            author_director=author,
            category_id=categories[cat_name].id,
            status=random.choice(["Доступно", "Выдано"])
        )
        media_items.append(item)
    
    session.add_all(media_items)
    session.commit()

    return session