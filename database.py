import json
import logging
from datetime import datetime, timedelta
from typing import Optional, List

from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, BigInteger, func, JSON
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship, Mapped, mapped_column
from sqlalchemy.ext.declarative import declarative_base as legacy_declarative_base

from bot_config import config

# Настройка логирования
logger = logging.getLogger(__name__)

# Создаем базовый класс для моделей (современный синтаксис SQLAlchemy 2.0)
Base = declarative_base()

# Определяем engine и сессию
engine = None
SessionLocal = None

# --- МОДЕЛИ БАЗЫ ДАННЫХ ---

class User(Base):
    """Модель пользователя"""
    __tablename__ = 'users'
    
    # Основные данные
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    username: Mapped[Optional[str]] = mapped_column(String(100))
    first_name: Mapped[Optional[str]] = mapped_column(String(100))
    last_name: Mapped[Optional[str]] = mapped_column(String(100))
    language_code: Mapped[Optional[str]] = mapped_column(String(10))
    
    # Балансы
    balance_usd: Mapped[float] = mapped_column(Float, default=config.STARTING_BALANCE)
    balance_btc: Mapped[float] = mapped_column(Float, default=0.0)
    balance_eth: Mapped[float] = mapped_column(Float, default=0.0)
    balance_usdt: Mapped[float] = mapped_column(Float, default=0.0)
    
    # Системные
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    is_vip: Mapped[bool] = mapped_column(Boolean, default=False)
    vip_until: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    
    # Майнинг
    mining_power: Mapped[float] = mapped_column(Float, default=1.0)
    last_mining_time: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    gpu_model: Mapped[str] = mapped_column(String(100), default=config.FREE_GPU_MODEL)
    farms_count: Mapped[int] = mapped_column(Integer, default=0)
    max_farms: Mapped[int] = mapped_column(Integer, default=config.MAX_FARMS_NORMAL)
    
    # Прогресс
    level: Mapped[int] = mapped_column(Integer, default=1)
    experience: Mapped[float] = mapped_column(Float, default=0.0)
    referral_id: Mapped[Optional[int]] = mapped_column(BigInteger, ForeignKey('users.id'), nullable=True)
    referrals_count: Mapped[int] = mapped_column(Integer, default=0)
    
    # Бизнесы
    businesses: Mapped[str] = mapped_column(Text, default='[]')  # JSON список бизнесов
    
    # Статистика
    total_earned: Mapped[float] = mapped_column(Float, default=0.0)
    total_spent: Mapped[float] = mapped_column(Float, default=0.0)
    games_played: Mapped[int] = mapped_column(Integer, default=0)
    games_won: Mapped[int] = mapped_column(Integer, default=0)
    
    # Активность
    registered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    last_activity: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False)
    ban_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Реферальная система
    referral_code: Mapped[Optional[str]] = mapped_column(String(50), unique=True, nullable=True)
    
    # Связи
    invoices: Mapped[List["Invoice"]] = relationship("Invoice", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User {self.id} ({self.username})>"
    
    @property
    def next_level_exp(self) -> float:
        """Опыт для следующего уровня"""
        return self.level * config.LEVEL_EXP_MULTIPLIER
    
    @property
    def can_mine(self) -> bool:
        """Может ли пользователь майнить"""
        if not self.last_mining_time:
            return True
        cooldown = timedelta(seconds=config.MINING_COOLDOWN)
        return datetime.now() >= self.last_mining_time + cooldown
    
    @property
    def mining_cooldown_left(self) -> Optional[timedelta]:
        """Сколько осталось до следующего майнинга"""
        if not self.last_mining_time or self.can_mine:
            return None
        cooldown = timedelta(seconds=config.MINING_COOLDOWN)
        next_mining_time = self.last_mining_time + cooldown
        return next_mining_time - datetime.now()

class Invoice(Base):
    """Модель счета на оплату"""
    __tablename__ = 'invoices'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.id'))
    invoice_id: Mapped[int] = mapped_column(Integer, unique=True)
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(10), default="USDT")
    status: Mapped[str] = mapped_column(String(20), default="active")  # active, paid, expired
    product_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # vip, balance, etc.
    product_data: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # JSON с дополнительными данными
    pay_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now() + timedelta(minutes=15))
    
    # Связи
    user: Mapped["User"] = relationship("User", back_populates="invoices")
    
    def __repr__(self):
        return f"<Invoice {self.invoice_id} ({self.status})>"

class Business(Base):
    """Модель бизнеса пользователя"""
    __tablename__ = 'businesses'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.id'))
    business_type: Mapped[str] = mapped_column(String(50))
    level: Mapped[int] = mapped_column(Integer, default=1)
    income_per_hour: Mapped[float] = mapped_column(Float)
    last_collected: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    position: Mapped[int] = mapped_column(Integer)  # Позиция на карте/в списке
    
    # Связи
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    
    def __repr__(self):
        return f"<Business {self.business_type} Lv.{self.level} (User {self.user_id})>"

class Transaction(Base):
    """Модель транзакции"""
    __tablename__ = 'transactions'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.id'))
    transaction_type: Mapped[str] = mapped_column(String(50))  # deposit, withdraw, game_win, game_loss, mining, etc.
    amount: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(10))
    balance_before: Mapped[float] = mapped_column(Float)
    balance_after: Mapped[float] = mapped_column(Float)
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    
    # Связи
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    
    def __repr__(self):
        return f"<Transaction {self.transaction_type} {self.amount} {self.currency}>"

class GameHistory(Base):
    """История игр"""
    __tablename__ = 'game_history'
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey('users.id'))
    game_type: Mapped[str] = mapped_column(String(50))
    bet_amount: Mapped[float] = mapped_column(Float)
    win_amount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    result: Mapped[str] = mapped_column(String(50))  # win, loss, draw
    details: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    
    # Связи
    user: Mapped["User"] = relationship("User", foreign_keys=[user_id])
    
    def __repr__(self):
        return f"<GameHistory {self.game_type} {self.result} {self.bet_amount}>"

# --- ФУНКЦИИ БАЗЫ ДАННЫХ ---

def init_db():
    """Инициализация базы данных"""
    global engine, SessionLocal
    
    try:
        # Используем PostgreSQL если указан URL, иначе SQLite
        if config.DATABASE_URL:
            engine = create_engine(config.DATABASE_URL)
        else:
            # Создаем директорию для базы данных если её нет
            import os
            os.makedirs(os.path.dirname(config.DATABASE_PATH), exist_ok=True)
            engine = create_engine(f"sqlite:///{config.DATABASE_PATH}")
        
        # Создаем все таблицы
        Base.metadata.create_all(engine)
        
        # Настраиваем фабрику сессий
        SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        
        # Создаем администратора, если его нет
        db = SessionLocal()
        try:
            admin = db.query(User).filter(User.id == config.CREATOR_ID).first()
            if not admin:
                admin = User(
                    id=config.CREATOR_ID,
                    username=config.CREATOR_USERNAME,
                    is_admin=True,
                    is_vip=True,
                    balance_usd=1000000,
                    mining_power=10.0,
                    max_farms=config.MAX_FARMS_VIP
                )
                db.add(admin)
                db.commit()
                logger.info(f"✅ Администратор {config.CREATOR_USERNAME} создан")
            else:
                # Обновляем данные администратора
                admin.is_admin = True
                admin.username = config.CREATOR_USERNAME
                db.commit()
                
        except Exception as e:
            logger.error(f"❌ Ошибка создания администратора: {e}")
            db.rollback()
        finally:
            db.close()
            
        logger.info("✅ База данных инициализирована")
        
    except Exception as e:
        logger.error(f"❌ Ошибка инициализации базы данных: {e}")
        raise

def get_db() -> Session: # type: ignore
    """Получение сессии базы данных"""
    if not SessionLocal:
        init_db()
    
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def update_user_activity(user_id: int):
    """Обновление времени последней активности пользователя"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if user:
            user.last_activity = datetime.now()
            db.commit()
    except Exception as e:
        logger.error(f"Ошибка обновления активности пользователя {user_id}: {e}")
        db.rollback()
    finally:
        db.close()

def create_transaction(
    user_id: int,
    transaction_type: str,
    amount: float,
    currency: str = "USD",
    details: str = None
) -> bool:
    """Создание записи о транзакции"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.error(f"Пользователь {user_id} не найден для транзакции")
            return False
        
        # Определяем баланс до и после
        if currency == "USD":
            balance_before = user.balance_usd
            user.balance_usd += amount
            balance_after = user.balance_usd
        elif currency == "BTC":
            balance_before = user.balance_btc
            user.balance_btc += amount
            balance_after = user.balance_btc
        elif currency == "USDT":
            balance_before = user.balance_usdt
            user.balance_usdt += amount
            balance_after = user.balance_usdt
        else:
            balance_before = 0
            balance_after = 0
        
        # Создаем транзакцию
        transaction = Transaction(
            user_id=user_id,
            transaction_type=transaction_type,
            amount=amount,
            currency=currency,
            balance_before=balance_before,
            balance_after=balance_after,
            details=details
        )
        
        db.add(transaction)
        
        # Обновляем статистику
        if amount > 0:
            user.total_earned += amount
        else:
            user.total_spent += abs(amount)
        
        db.commit()
        logger.info(f"✅ Транзакция создана: {transaction_type} {amount} {currency} для пользователя {user_id}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка создания транзакции: {e}")
        db.rollback()
        return False
    finally:
        db.close()

def create_game_history(
    user_id: int,
    game_type: str,
    bet_amount: float,
    win_amount: float = None,
    result: str = "loss",
    details: str = None
) -> bool:
    """Создание записи об игре"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            logger.error(f"Пользователь {user_id} не найден для истории игры")
            return False
        
        game = GameHistory(
            user_id=user_id,
            game_type=game_type,
            bet_amount=bet_amount,
            win_amount=win_amount,
            result=result,
            details=details
        )
        
        db.add(game)
        
        # Обновляем статистику пользователя
        user.games_played += 1
        if result == "win":
            user.games_won += 1
        
        db.commit()
        logger.info(f"✅ История игры создана: {game_type} {result} для пользователя {user_id}")
        return True
        
    except Exception as e:
        logger.error(f"❌ Ошибка создания истории игры: {e}")
        db.rollback()
        return False
    finally:
        db.close()

# Проверяем инициализацию при импорте
if __name__ == "__main__":
    init_db()
    print("✅ База данных готова к работе")