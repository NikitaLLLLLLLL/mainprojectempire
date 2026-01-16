from aiogram import Router, types
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from decimal import Decimal
import logging
from datetime import datetime, timedelta

from database import SessionLocal, User, GPU, Farm
from keyboards import mining_menu, gpu_eras, back_to_main
from bot_config import config

router = Router()

# Каталог видеокарт
GPU_CATALOG = {
    "era_1": [
        {"model": "GTX 1050 Ti", "price": Decimal('300000'), "income": Decimal('0.000025')},
        {"model": "GTX 1060 6GB", "price": Decimal('800000'), "income": Decimal('0.000050')},
        {"model": "GTX 1070", "price": Decimal('1200000'), "income": Decimal('0.000080')},
        {"model": "GTX 1070 Ti", "price": Decimal('1500000'), "income": Decimal('0.000100')},
        {"model": "GTX 1080", "price": Decimal('2500000'), "income": Decimal('0.000150')},
        {"model": "GTX 1080 Ti", "price": Decimal('3000000'), "income": Decimal('0.000200')},
    ],
    "era_2": [
        {"model": "RTX 2060", "price": Decimal('5000000'), "income": Decimal('0.000300')},
        {"model": "RTX 2070", "price": Decimal('7000000'), "income": Decimal('0.000400')},
        {"model": "RTX 2080", "price": Decimal('10000000'), "income": Decimal('0.000500')},
        {"model": "RTX 2080 Ti", "price": Decimal('15000000'), "income": Decimal('0.000800')},
    ],
    "era_3": [
        {"model": "RTX 3060", "price": Decimal('12000000'), "income": Decimal('0.000600')},
        {"model": "RTX 3070", "price": Decimal('18000000'), "income": Decimal('0.000800')},
        {"model": "RTX 3080", "price": Decimal('25000000'), "income": Decimal('0.001000')},
        {"model": "RTX 3090", "price": Decimal('35000000'), "income": Decimal('0.001500')},
    ],
    "era_4": [
        {"model": "RTX 4070", "price": Decimal('40000000'), "income": Decimal('0.001800')},
        {"model": "RTX 4080", "price": Decimal('45000000'), "income": Decimal('0.002000')},
        {"model": "RTX 4090", "price": Decimal('50000000'), "income": Decimal('0.002500')},
    ],
    "era_legend": [
        {"model": "RTX 5090 (VIP)", "price": Decimal('100000000'), "income": Decimal('0.005000'), "vip_only": True},
        {"model": "ASIC Titan", "price": Decimal('0.5'), "income": Decimal('0.010000'), "crypto_price": True},
    ]
}

@router.callback_query(lambda c: c.data == "mining_menu")
async def show_mining_menu(callback: CallbackQuery):
    """Показать меню майнинга"""
    await callback.message.edit_text(
        "⛏️ <b>Система майнинга</b>\n\n"
        "Здесь вы можете:\n"
        "• 🛒 Купить видеокарты\n"
        "• ⚡ Запустить майнинг\n"
        "• 🏭 Управлять фермами\n"
        "• 🔧 Улучшать оборудование",
        reply_markup=mining_menu(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(lambda c: c.data == "buy_gpu")
async def show_gpu_eras(callback: CallbackQuery):
    """Показать эры видеокарт"""
    await callback.message.edit_text(
        "🛒 <b>Магазин видеокарт</b>\n\n"
        "Выберите поколение видеокарт:",
        reply_markup=gpu_eras(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(lambda c: c.data.startswith("era_"))
async def show_gpu_list(callback: CallbackQuery):
    """Показать список видеокарт в эре"""
    era = callback.data
    db = SessionLocal()
    
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        if not user:
            await callback.answer("❌ Пользователь не найден")
            return
        
        if era not in GPU_CATALOG:
            await callback.answer("❌ Эра не найдена")
            return
        
        gpus = GPU_CATALOG[era]
        from utils.formatters import format_balance
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[])
        
        for gpu in gpus:
            price_text = f"{format_balance(gpu['price'])}$"
            if gpu.get('crypto_price'):
                price_text = f"{gpu['price']}₿"
            
            btn_text = f"{gpu['model']} - {price_text}"
            callback_data = f"buy_{era}_{gpu['model'].replace(' ', '_')}"
            
            keyboard.inline_keyboard.append([
                types.InlineKeyboardButton(text=btn_text, callback_data=callback_data)
            ])
        
        keyboard.inline_keyboard.append([
            types.InlineKeyboardButton(text="🔙 Назад", callback_data="buy_gpu")
        ])
        
        await callback.message.edit_text(
            f"🛒 <b>Видеокарты {era.replace('_', ' ').upper()}</b>\n\n"
            f"Выберите видеокарту для покупки:",
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    except Exception as e:
        logging.error(f"Ошибка показа GPU: {e}")
        await callback.answer("❌ Ошибка загрузки каталога")
    finally:
        db.close()

@router.callback_query(lambda c: c.data.startswith("buy_"))
async def buy_gpu(callback: CallbackQuery):
    """Покупка видеокарты"""
    db = SessionLocal()
    
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        if not user:
            await callback.answer("❌ Пользователь не найден")
            return
        
        # Парсим данные
        parts = callback.data.split('_')
        if len(parts) < 3:
            await callback.answer("❌ Ошибка данных")
            return
        
        era = parts[1]
        model = ' '.join(parts[2:])
        
        # Находим карту в каталоге
        gpu_info = None
        for gpu in GPU_CATALOG.get(era, []):
            if gpu['model'] == model:
                gpu_info = gpu
                break
        
        if not gpu_info:
            await callback.answer("❌ Карта не найдена")
            return
        
        # Проверяем VIP для VIP-карт
        if gpu_info.get('vip_only'):
            from utils.helpers import is_vip_active
            if not is_vip_active(user):
                await callback.answer("❌ Эта карта доступна только VIP!")
                return
        
        # Проверяем баланс
        if gpu_info.get('crypto_price'):
            # Покупка за BTC
            if user.balance_btc < gpu_info['price']:
                await callback.answer("❌ Недостаточно BTC")
                return
            user.balance_btc -= gpu_info['price']
        else:
            # Покупка за USD
            if user.balance_usd < gpu_info['price']:
                await callback.answer("❌ Недостаточно $")
                return
            user.balance_usd -= gpu_info['price']
        
        # Находим свободную ферму
        farm = db.query(Farm).filter(
            Farm.user_id == user.id,
            Farm.slots_used < Farm.slots_total
        ).first()
        
        if not farm:
            # Создаем новую ферму
            farm_count = db.query(Farm).filter(Farm.user_id == user.id).count()
            max_farms = 7 if user.vip_expire and user.vip_expire > datetime.now() else 5
            
            if farm_count >= max_farms:
                await callback.answer("❌ Достигнут лимит ферм!")
                return
            
            farm = Farm(
                user_id=user.id,
                name=f"Ферма #{farm_count + 1}",
                slots_total=8,
                slots_used=0
            )
            db.add(farm)
            db.commit()
            db.refresh(farm)
        
        # Создаем видеокарту
        gpu = GPU(
            user_id=user.id,
            model=gpu_info['model'],
            purchase_price=gpu_info['price'],
            income_per_hour=gpu_info['income'],
            farm_id=farm.id,
            condition=100
        )
        db.add(gpu)
        
        # Обновляем слоты фермы
        farm.slots_used += 1
        
        db.commit()
        
        price_text = f"{gpu_info['price']}₿" if gpu_info.get('crypto_price') else f"{gpu_info['price']}$"
        
        await callback.message.edit_text(
            f"✅ <b>Покупка успешна!</b>\n\n"
            f"🎮 Видеокарта: <b>{gpu_info['model']}</b>\n"
            f"💰 Стоимость: {price_text}\n"
            f"⛏️ Доход/час: {gpu_info['income']}₿\n"
            f"🏭 Ферма: {farm.name}\n\n"
            f"Осталось слотов: {farm.slots_total - farm.slots_used}",
            reply_markup=back_to_main(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка покупки GPU: {e}")
        await callback.answer("❌ Ошибка при покупке")
    finally:
        db.close()

@router.callback_query(lambda c: c.data == "mine")
@router.message(Command("mine"))
async def start_mining(callback: CallbackQuery = None, message: Message = None):
    """Запуск майнинга"""
    source = callback or message
    db = SessionLocal()
    
    try:
        user = db.query(User).filter(User.id == source.from_user.id).first()
        if not user:
            await source.answer("❌ Пользователь не найден")
            return
        
        # Проверяем КД (1 час)
        if user.last_mine and (datetime.now() - user.last_mine).seconds < config.MINING_COOLDOWN:
            remaining = config.MINING_COOLDOWN - (datetime.now() - user.last_mine).seconds
            minutes = remaining // 60
            seconds = remaining % 60
            
            await source.answer(
                f"⏳ Майнинг доступен через {minutes}м {seconds}с",
                show_alert=True
            )
            return
        
        # Получаем все активные карты пользователя
        gpus = db.query(GPU).join(Farm).filter(
            GPU.user_id == user.id,
            GPU.is_active == True,
            Farm.is_mining == False
        ).all()
        
        if not gpus:
            await source.answer(
                "❌ У вас нет активных видеокарт!\nКупите карты в магазине.",
                show_alert=True
            )
            return
        
        # Рассчитываем общий доход
        total_income = Decimal('0')
        for gpu in gpus:
            # Учитываем VIP бонус x3
            income_multiplier = Decimal('3') if (user.vip_expire and user.vip_expire > datetime.now()) else Decimal('1')
            total_income += gpu.income_per_hour * income_multiplier
        
        # Начисляем доход
        user.balance_btc += total_income
        user.last_mine = datetime.now()
        
        # Обновляем статус ферм
        farms = db.query(Farm).filter(Farm.user_id == user.id).all()
        for farm in farms:
            farm.is_mining = True
            farm.mining_start = datetime.now()
        
        db.commit()
        
        from utils.formatters import format_balance
        usd_value = total_income * config.BTC_TO_USD_RATE
        
        response_text = (
            f"⛏️ <b>Майнинг запущен!</b>\n\n"
            f"🎮 Активных карт: <b>{len(gpus)}</b>\n"
            f"💰 Заработано: {total_income}₿ ({format_balance(usd_value)})\n"
            f"⏳ Следующий запуск: через 1 час\n\n"
            f"💎 VIP бонус: {income_multiplier}x"
        )
        
        if isinstance(source, CallbackQuery):
            await source.message.edit_text(
                response_text,
                reply_markup=back_to_main(),
                parse_mode="HTML"
            )
        else:
            await source.answer(
                response_text,
                reply_markup=back_to_main(),
                parse_mode="HTML"
            )
        
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка майнинга: {e}")
        await source.answer("❌ Ошибка запуска майнинга")
    finally:
        db.close()