import asyncio
import logging
import sys
import crypto_payment
from datetime import datetime
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from bot_config import config
from database import init_db, SessionLocal, User
from utils.helpers import update_user_activity
from utils.tasks import start_background_tasks

# Импортируем все роутеры
from user_commands import router as user_router
from mining import router as mining_router
from payments import router as payments_router
from games import router as games_router
from admin import router as admin_router
from business import router as business_router

# После импортов, перед созданием бота
try:
    from aiocryptopay import AioCryptoPay
    crypto = AioCryptoPay(
        token=config.CRYPTO_PAY_TOKEN,
        network=config.CRYPTO_PAY_NETWORK.lower()  # 'mainnet' или 'testnet'
    )
except ImportError:
    crypto = None
    print("⚠️ Crypto Pay не установлен. Установите: pip install aiocryptopay")
except Exception as e:
    crypto = None
    print(f"⚠️ Ошибка инициализации Crypto Pay: {e}")

# Настройка логирования
def setup_logging():
    """Настройка логирования"""
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    log_file = Path(config.LOG_FILE)
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Настройка корневого логгера
    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL),
        format=log_format,
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    # Уменьшаем логирование от некоторых библиотек
    logging.getLogger('aiogram').setLevel(logging.WARNING)
    logging.getLogger('sqlalchemy').setLevel(logging.WARNING)
    logging.getLogger('apscheduler').setLevel(logging.WARNING)
    
    return logging.getLogger(__name__)

logger = setup_logging()

## После инициализации бота, перед запуском
async def setup_crypto_payment():
    """Настройка Crypto Payment"""
    try:
        # Инициализируем систему оплаты
        is_testnet = config.CRYPTO_PAY_NETWORK == "TEST_NET"
        crypto_payment.crypto_payment = crypto_payment.CryptoPayment(
            token=config.CRYPTO_PAY_TOKEN,
            is_testnet=is_testnet
        )
        
        # Проверяем подключение
        async with crypto_payment.crypto_payment as cp:
            balance = await cp.get_balance()
            if balance:
                logger.info(f"✅ Crypto Payment подключен. Баланс: {balance}")
                return cp
            else:
                logger.warning("⚠️ Crypto Payment недоступен")
                return None
                
    except Exception as e:
        logger.error(f"❌ Ошибка инициализации Crypto Payment: {e}")
        return None

# Middleware для обновления активности пользователей
class ActivityMiddleware:
    """Middleware для обновления времени последней активности"""
    
    async def __call__(self, handler, event, data):
        # Обновляем активность пользователя
        if hasattr(event, 'from_user') and event.from_user:
            try:
                update_user_activity(event.from_user.id)
            except Exception as e:
                logger.error(f"Ошибка обновления активности: {e}")
        
        # Продолжаем обработку
        return await handler(event, data)

# Middleware для проверки бана
class BanCheckMiddleware:
    """Middleware для проверки, не забанен ли пользователь"""
    
    async def __call__(self, handler, event, data):
        # Проверяем только если есть from_user
        if hasattr(event, 'from_user') and event.from_user:
            db = SessionLocal()
            try:
                user = db.query(User).filter(User.id == event.from_user.id).first()
                
                if user and user.is_banned:
                    # Пользователь забанен
                    if hasattr(event, 'answer'):
                        await event.answer(
                            f"🚫 <b>Вы забанены!</b>\n\n"
                            f"📝 Причина: {user.ban_reason or 'Не указана'}\n\n"
                            f"Если вы считаете, что это ошибка, свяжитесь с поддержкой.",
                            parse_mode="HTML"
                        )
                    return  # Прерываем обработку
                    
            except Exception as e:
                logger.error(f"Ошибка проверки бана: {e}")
            finally:
                db.close()
        
        # Продолжаем обработку
        return await handler(event, data)

async def main():
    """Основная функция запуска бота"""
    
    # Проверяем конфигурацию
    if not config.validate():
        logger.error("❌ Неверная конфигурация. Проверьте файл .env")
        return
    
    logger.info("🚀 Запуск Crypto Empire Pro Bot...")
    
    # Инициализация базы данных
    try:
        init_db()
        logger.info("✅ База данных инициализирована")
    except Exception as e:
        logger.error(f"❌ Ошибка инициализации БД: {e}")
        return
    
    # Инициализация Crypto Payment
    cp = await setup_crypto_payment()
    if cp:
        dp["crypto_payment"] = cp
        logger.info("✅ Система оплаты инициализирована")
    else:
        logger.warning("⚠️ Система оплаты недоступна. Используется тестовый режим")
        # Создаем mock для тестов
        dp["crypto_payment"] = None
    
    # Создаем бота с настройками по умолчанию
    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    
    # Создаем диспетчер с хранилищем в памяти
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Добавляем crypto в данные бота для доступа в обработчиках
    if crypto:
        dp["crypto"] = crypto
    else:
        logger.warning("⚠️ Crypto Pay недоступен. Платежи будут работать в тестовом режиме")
    
    # Добавляем middleware
    dp.update.outer_middleware(ActivityMiddleware())
    dp.update.outer_middleware(BanCheckMiddleware())
    
    # Подключаем все роутеры
    dp.include_router(user_router)
    dp.include_router(mining_router)
    dp.include_router(payments_router)
    dp.include_router(games_router)
    dp.include_router(admin_router)
    dp.include_router(business_router)
    
    # Команды бота
    @dp.startup()
    async def on_startup():
        """Действия при запуске бота"""
        logger.info("🤖 Бот запущен и готов к работе!")
        
        # Отправляем уведомление создателю
        try:
            await bot.send_message(
                config.CREATOR_ID,
                f"✅ <b>Crypto Empire Pro запущен!</b>\n\n"
                f"🕒 Время: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}\n"
                f"⚙️ Режим: {'TEST' if config.CRYPTO_PAY_NETWORK == 'TEST_NET' else 'PRODUCTION'}\n"
                f"📊 Версия: 2.0.0",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.error(f"Ошибка отправки уведомления создателю: {e}")
        
        # Запускаем фоновые задачи
        if config.AUTO_TASKS_ENABLED:
            await start_background_tasks(bot)
            logger.info("✅ Фоновые задачи запущены")
    
    @dp.shutdown()
    async def on_shutdown():
        """Действия при остановке бота"""
        logger.info("🛑 Бот остановлен")
        
        # Отправляем уведомление создателю
        try:
            await bot.send_message(
                config.CREATOR_ID,
                f"🛑 <b>Crypto Empire Pro остановлен!</b>\n\n"
                f"🕒 Время: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}",
                parse_mode="HTML"
            )
        except:
            pass
    
    # Обработка ошибок
    @dp.error()
    async def error_handler(event, exception):
        """Глобальный обработчик ошибок"""
        logger.error(f"❌ Необработанная ошибка: {exception}", exc_info=True)
        
        # Отправляем уведомление создателю о критических ошибках
        if isinstance(exception, (KeyboardInterrupt, SystemExit)):
            return
        
        try:
            error_msg = str(exception)[:1000]
            await bot.send_message(
                config.CREATOR_ID,
                f"⚠️ <b>Ошибка в боте!</b>\n\n"
                f"📝 Тип: {type(exception).__name__}\n"
                f"🔍 Сообщение: {error_msg}\n\n"
                f"🕒 Время: {datetime.now().strftime('%H:%M:%S')}",
                parse_mode="HTML"
            )
        except:
            pass
        
        # Пытаемся ответить пользователю, если это возможно
        try:
            if hasattr(event, 'answer'):
                await event.answer(
                    "❌ Произошла ошибка. Мы уже работаем над ее устранением.\n"
                    "Попробуйте еще раз через несколько минут.",
                    parse_mode="HTML"
                )
        except:
            pass
    
    # Запускаем бота
    try:
        logger.info(f"👑 Создатель: {config.CREATOR_USERNAME}")
        logger.info(f"💰 VIP цена: {config.VIP_PRICE_USDT} USDT")
        logger.info(f"📈 Курс BTC: ${config.BTC_TO_USD_RATE:,.0f}")
        logger.info("⏳ Ожидание сообщений...")
        
        # Удаляем вебхук если он был
        await bot.delete_webhook(drop_pending_updates=True)
        
        # Запускаем поллинг
        await dp.start_polling(bot)
        
    except Exception as e:
        logger.error(f"❌ Критическая ошибка при запуске бота: {e}", exc_info=True)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    # Запускаем основную функцию
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("🛑 Бот остановлен пользователем")
    except Exception as e:
        logger.error(f"❌ Критическая ошибка: {e}", exc_info=True)