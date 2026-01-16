import os
from dotenv import load_dotenv
from dataclasses import dataclass, field
from typing import List

# Загружаем переменные окружения
load_dotenv()

@dataclass
class BotConfig:
    """Конфигурация бота"""
    
    # Токены
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    CRYPTO_PAY_TOKEN: str = os.getenv("CRYPTO_PAY_TOKEN", "")
    
    # Сеть Crypto Pay
    CRYPTO_PAY_NETWORK: str = os.getenv("CRYPTO_PAY_NETWORK", "TEST_NET")
    
    # Создатель
    CREATOR_ID: int = int(os.getenv("CREATOR_ID", 0))
    CREATOR_USERNAME: str = os.getenv("CREATOR_USERNAME", "@creator")
    
    # VIP система
    VIP_PRICE_USDT: float = float(os.getenv("VIP_PRICE_USDT", 3.0))
    VIP_DURATION_DAYS: int = int(os.getenv("VIP_DURATION_DAYS", 30))
    
    # Экономика
    BTC_TO_USD_RATE: float = float(os.getenv("BTC_TO_USD_RATE", 100000))
    MAX_BALANCE: int = int(os.getenv("MAX_BALANCE", 10**42))
    MINING_COOLDOWN: int = int(os.getenv("MINING_COOLDOWN", 3600))
    AUTO_MINING_INTERVAL: int = int(os.getenv("AUTO_MINING_INTERVAL", 7200))
    
    # Настройки админов
    ADMIN_MAX_DAILY_SELF_REWARD: float = float(os.getenv("ADMIN_MAX_DAILY_SELF_REWARD", 1000000))
    ADMIN_IDS: List[int] = field(default_factory=lambda: [int(x.strip()) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()])
    
    # Бизнесы
    VIP_BUSINESS_MULTIPLIER: float = float(os.getenv("VIP_BUSINESS_MULTIPLIER", 1.5))
    
    # Игры
    CASINO_COMMISSION: float = float(os.getenv("CASINO_COMMISSION", 5.0))
    VIP_CASINO_COMMISSION: float = float(os.getenv("VIP_CASINO_COMMISSION", 0.0))
    MIN_BET: float = float(os.getenv("MIN_BET", 100.0))
    MAX_BET: float = float(os.getenv("MAX_BET", 1000000.0))
    
    # База данных
    DATABASE_PATH: str = os.getenv("DATABASE_PATH", "./data/crypto_empire.db")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "")
    
    # Логирование
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    LOG_FILE: str = os.getenv("LOG_FILE", "./logs/bot.log")
    
    # Дополнительные настройки
    REFERRAL_BONUS: float = 1000.0  # Бонус за реферала в USD
    FREE_GPU_MODEL: str = "GTX 1050 Ti"  # Бесплатная видеокарта для новичков
    STARTING_BALANCE: float = 2000.0  # Стартовый баланс
    LEVEL_EXP_MULTIPLIER: float = 100.0  # Опыт для следующего уровня = текущий уровень * это значение
    MAX_FARMS_NORMAL: int = 5  # Максимум ферм для обычных пользователей
    MAX_FARMS_VIP: int = 7  # Максимум ферм для VIP
    
    # Комиссии выводов
    WITHDRAWAL_COMMISSION_NORMAL: float = 0.05  # 5% для обычных
    WITHDRAWAL_COMMISSION_VIP: float = 0.01  # 1% для VIP
    
    # Минимальные суммы вывода
    MIN_WITHDRAWAL_USDT: float = 10.0
    MIN_WITHDRAWAL_BTC: float = 0.001
    MIN_WITHDRAWAL_USD: float = 50.0
    
    # Лимиты депозитов
    MIN_DEPOSIT_USDT: float = 1.0
    MIN_DEPOSIT_BTC: float = 0.0001
    MIN_DEPOSIT_ETH: float = 0.01
    MIN_DEPOSIT_TON: float = 1.0
    
    # Автоматические задачи
    AUTO_TASKS_ENABLED: bool = True
    AUTO_MINING_CHECK_INTERVAL: int = 300  # Проверка авто-майнинга каждые 5 минут
    VIP_EXPIRE_CHECK_INTERVAL: int = 3600  # Проверка истечения VIP каждый час
    
    # Безопасность
    MAX_LOGIN_ATTEMPTS: int = 5
    LOGIN_BLOCK_TIME: int = 300  # 5 минут блокировки после неудачных попыток
    
    def validate(self) -> bool:
        """Проверка валидности конфигурации"""
        errors = []
        
        if not self.BOT_TOKEN:
            errors.append("BOT_TOKEN не установлен")
        
        if not self.CRYPTO_PAY_TOKEN:
            errors.append("CRYPTO_PAY_TOKEN не установлен")
        
        if self.CREATOR_ID == 0:
            errors.append("CREATOR_ID не установлен")
        
        if self.VIP_PRICE_USDT <= 0:
            errors.append("VIP_PRICE_USDT должен быть больше 0")
        
        if self.VIP_DURATION_DAYS <= 0:
            errors.append("VIP_DURATION_DAYS должен быть больше 0")
        
        if self.BTC_TO_USD_RATE <= 0:
            errors.append("BTC_TO_USD_RATE должен быть больше 0")
        
        if errors:
            print("❌ Ошибки конфигурации:")
            for error in errors:
                print(f"   - {error}")
            return False
        
        return True
    
    def __post_init__(self):
        """Проверка после инициализации"""
        # Создаем директории если их нет
        os.makedirs(os.path.dirname(self.DATABASE_PATH), exist_ok=True)
        os.makedirs(os.path.dirname(self.LOG_FILE), exist_ok=True)

# Создаем экземпляр конфигурации
config = BotConfig()

# Проверяем конфигурацию при импорте
if __name__ == "__main__":
    if config.validate():
        print("✅ Конфигурация загружена успешно")
        print(f"🤖 Бот: {config.BOT_TOKEN[:10]}...")
        print(f"👑 Создатель: {config.CREATOR_USERNAME}")
        print(f"💰 VIP цена: {config.VIP_PRICE_USDT} USDT")
        print(f"⏱️ VIP длительность: {config.VIP_DURATION_DAYS} дней")
        print(f"📈 Курс BTC: ${config.BTC_TO_USD_RATE:,.0f}")
    else:
        print("❌ Ошибка загрузки конфигурации. Проверьте файл .env")