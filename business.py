from aiogram import Router, types
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from decimal import Decimal
import logging
from datetime import datetime, timedelta

from database import SessionLocal, User, Business, Transaction
from keyboards import business_menu, back_to_main, confirm_action
from bot_config import config
from utils.formatters import format_balance
from utils.helpers import is_vip_active

router = Router()

# Состояния для бизнесов
class BusinessStates(StatesGroup):
    waiting_for_business_type = State()
    waiting_for_upgrade_confirmation = State()

# Каталог бизнесов
BUSINESS_CATALOG = [
    {
        "type": "crypto_exchange",
        "name": "Криптобиржа",
        "price": Decimal('50000'),
        "income_per_hour": Decimal('500'),
        "upgrade_multiplier": Decimal('1.5'),
        "description": "Торговая площадка для криптовалют"
    },
    {
        "type": "mining_farm",
        "name": "Майнинг-ферма",
        "price": Decimal('100000'),
        "income_per_hour": Decimal('1000'),
        "upgrade_multiplier": Decimal('1.6'),
        "description": "Промышленная майнинг ферма"
    },
    {
        "type": "nft_marketplace",
        "name": "NFT Маркетплейс",
        "price": Decimal('250000'),
        "income_per_hour": Decimal('2500'),
        "upgrade_multiplier": Decimal('1.7'),
        "description": "Площадка для торговли NFT"
    },
    {
        "type": "crypto_bank",
        "name": "Криптобанк",
        "price": Decimal('500000'),
        "income_per_hour": Decimal('5000'),
        "upgrade_multiplier": Decimal('1.8'),
        "description": "Банковские услуги для крипто"
    },
    {
        "type": "metaverse",
        "name": "Метавселенная",
        "price": Decimal('1000000'),
        "income_per_hour": Decimal('10000'),
        "upgrade_multiplier": Decimal('2.0'),
        "description": "Виртуальная вселенная"
    },
    {
        "type": "ai_trading",
        "name": "AI Трейдинг",
        "price": Decimal('5000000'),
        "income_per_hour": Decimal('50000'),
        "upgrade_multiplier": Decimal('2.2'),
        "description": "Искусственный интеллект для торговли"
    }
]

@router.callback_query(lambda c: c.data == "business_menu")
async def show_business_menu(callback: CallbackQuery):
    """Показать меню бизнесов"""
    await callback.message.edit_text(
        "🏢 <b>Система бизнесов</b>\n\n"
        "Здесь вы можете покупать и управлять бизнесами:\n\n"
        "• 🏪 Купить бизнес - инвестируйте в различные предприятия\n"
        "• 📊 Мои бизнесы - просмотр ваших активных бизнесов\n"
        "• 💰 Собрать доход - получить накопленный доход\n"
        "• ⚡ Улучшить - повысить уровень бизнеса\n\n"
        "Каждый бизнес приносит пассивный доход каждый час!",
        reply_markup=business_menu(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(lambda c: c.data == "buy_business")
async def show_business_catalog(callback: CallbackQuery):
    """Показать каталог бизнесов"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        
        catalog_text = "🏪 <b>Каталог бизнесов</b>\n\n"
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[])
        
        for biz in BUSINESS_CATALOG:
            # Проверяем, есть ли у пользователя этот бизнес
            existing = db.query(Business).filter(
                Business.user_id == user.id,
                Business.type == biz["type"]
            ).first()
            
            if existing:
                btn_text = f"✅ {biz['name']} (Ур. {existing.level})"
                callback_data = f"business_info_{biz['type']}"
            else:
                btn_text = f"{biz['name']} - {format_balance(biz['price'])}$"
                callback_data = f"buy_business_{biz['type']}"
            
            keyboard.inline_keyboard.append([
                types.InlineKeyboardButton(text=btn_text, callback_data=callback_data)
            ])
        
        keyboard.inline_keyboard.append([
            types.InlineKeyboardButton(text="🔙 Назад", callback_data="business_menu")
        ])
        
        catalog_text += (
            "💡 <b>Как работают бизнесы:</b>\n"
            "1. Купите бизнес за доллары\n"
            "2. Бизнес приносит доход каждый час\n"
            "3. Собирайте доход когда удобно\n"
            "4. Улучшайте бизнес для увеличения дохода\n\n"
            "⭐ <b>VIP бонус:</b> +50% к доходу от всех бизнесов"
        )
        
        await callback.message.edit_text(
            catalog_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        logging.error(f"Ошибка показа каталога бизнесов: {e}")
        await callback.answer("❌ Ошибка загрузки каталога")
    finally:
        db.close()

@router.callback_query(lambda c: c.data.startswith("buy_business_"))
async def buy_business_info(callback: CallbackQuery):
    """Информация о бизнесе перед покупкой"""
    business_type = callback.data.replace("buy_business_", "")
    
    # Находим бизнес в каталоге
    biz_info = None
    for biz in BUSINESS_CATALOG:
        if biz["type"] == business_type:
            biz_info = biz
            break
    
    if not biz_info:
        await callback.answer("❌ Бизнес не найден")
        return
    
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        
        info_text = (
            f"🏪 <b>{biz_info['name']}</b>\n\n"
            f"📝 {biz_info['description']}\n\n"
            f"💰 <b>Стоимость:</b> {format_balance(biz_info['price'])}$\n"
            f"💵 <b>Доход/час:</b> {format_balance(biz_info['income_per_hour'])}$\n"
            f"📈 <b>Множитель улучшения:</b> {biz_info['upgrade_multiplier']}x\n\n"
        )
        
        # VIP бонус
        if is_vip_active(user):
            vip_income = biz_info['income_per_hour'] * Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
            info_text += f"⭐ <b>VIP доход/час:</b> {format_balance(vip_income)}$ (+{int((config.VIP_BUSINESS_MULTIPLIER-1)*100)}%)\n\n"
        
        info_text += f"💵 <b>Ваш баланс:</b> {format_balance(user.balance_usd)}$"
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(
                text=f"✅ Купить за {format_balance(biz_info['price'])}$",
                callback_data=f"confirm_buy_business_{business_type}"
            )],
            [types.InlineKeyboardButton(text="🔙 Назад", callback_data="buy_business")]
        ])
        
        await callback.message.edit_text(
            info_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        logging.error(f"Ошибка информации о бизнесе: {e}")
        await callback.answer("❌ Ошибка загрузки информации")
    finally:
        db.close()

@router.callback_query(lambda c: c.data.startswith("confirm_buy_business_"))
async def confirm_buy_business(callback: CallbackQuery):
    """Подтверждение покупки бизнеса"""
    business_type = callback.data.replace("confirm_buy_business_", "")
    
    # Находим бизнес в каталоге
    biz_info = None
    for biz in BUSINESS_CATALOG:
        if biz["type"] == business_type:
            biz_info = biz
            break
    
    if not biz_info:
        await callback.answer("❌ Бизнес не найден")
        return
    
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        
        # Проверяем баланс
        if user.balance_usd < biz_info['price']:
            await callback.answer(
                f"❌ Недостаточно средств!\n"
                f"Нужно: {format_balance(biz_info['price'])}$\n"
                f"У вас: {format_balance(user.balance_usd)}$",
                show_alert=True
            )
            return
        
        # Проверяем, есть ли уже такой бизнес
        existing = db.query(Business).filter(
            Business.user_id == user.id,
            Business.type == business_type
        ).first()
        
        if existing:
            await callback.answer(
                "❌ У вас уже есть этот бизнес!\n"
                "Вы можете улучшить его в разделе 'Мои бизнесы'",
                show_alert=True
            )
            return
        
        # Списываем средства
        user.balance_usd -= biz_info['price']
        
        # Создаем бизнес
        business = Business(
            user_id=user.id,
            type=business_type,
            name=biz_info['name'],
            level=1,
            purchase_price=biz_info['price'],
            income_per_hour=biz_info['income_per_hour'],
            upgrade_cost=biz_info['price'] * biz_info['upgrade_multiplier'],
            collected_at=datetime.now(),
            is_active=True
        )
        db.add(business)
        
        # Транзакция
        transaction = Transaction(
            user_id=user.id,
            amount=-biz_info['price'],
            currency='USD',
            type='business_purchase',
            description=f'Покупка бизнеса {biz_info["name"]}'
        )
        db.add(transaction)
        
        # Добавляем опыт
        from database import add_experience
        add_experience(user.id, Decimal('50'))
        
        db.commit()
        
        # VIP доход если пользователь VIP
        actual_income = biz_info['income_per_hour']
        if is_vip_active(user):
            actual_income *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
        
        success_text = (
            f"✅ <b>Бизнес приобретен!</b>\n\n"
            f"🏪 <b>{biz_info['name']}</b>\n"
            f"📊 Уровень: 1\n"
            f"💰 Стоимость: {format_balance(biz_info['price'])}$\n"
            f"💵 Доход/час: {format_balance(actual_income)}$\n"
            f"🏆 +50 опыта\n\n"
        )
        
        if is_vip_active(user):
            success_text += f"⭐ <b>VIP бонус:</b> +{int((config.VIP_BUSINESS_MULTIPLIER-1)*100)}% к доходу\n\n"
        
        success_text += (
            f"📈 Бизнес начал приносить доход!\n"
            f"Собирайте его в разделе 'Собрать доход'."
        )
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="📊 Мои бизнесы", callback_data="my_businesses")],
            [types.InlineKeyboardButton(text="💰 Собрать доход", callback_data="collect_business")],
            [types.InlineKeyboardButton(text="🔙 В меню бизнесов", callback_data="business_menu")]
        ])
        
        await callback.message.edit_text(
            success_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка покупки бизнеса: {e}")
        await callback.answer("❌ Ошибка при покупке бизнеса")
    finally:
        db.close()

@router.callback_query(lambda c: c.data == "my_businesses")
async def show_my_businesses(callback: CallbackQuery):
    """Показать мои бизнесы"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        
        businesses = db.query(Business).filter(
            Business.user_id == user.id,
            Business.is_active == True
        ).order_by(Business.purchase_price.desc()).all()
        
        if not businesses:
            await callback.message.edit_text(
                "🏪 <b>У вас пока нет бизнесов</b>\n\n"
                "Купите свой первый бизнес в разделе 'Купить бизнес'!",
                reply_markup=back_to_main(),
                parse_mode="HTML"
            )
            return
        
        total_income = Decimal('0')
        businesses_text = "🏪 <b>Ваши бизнесы</b>\n\n"
        
        for biz in businesses:
            # Рассчитываем накопленный доход
            if biz.collected_at:
                hours_passed = max(0, (datetime.now() - biz.collected_at).total_seconds() / 3600)
                accumulated = biz.income_per_hour * Decimal(str(hours_passed))
            else:
                accumulated = Decimal('0')
            
            # Учитываем VIP бонус
            actual_income = biz.income_per_hour
            if is_vip_active(user):
                actual_income *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
                accumulated *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
            
            total_income += accumulated
            
            businesses_text += (
                f"🏪 <b>{biz.name}</b>\n"
                f"📊 Уровень: {biz.level}\n"
                f"💵 Доход/час: {format_balance(actual_income)}$\n"
                f"💰 Накоплено: {format_balance(accumulated)}$\n"
                f"⚡ Улучшение: {format_balance(biz.upgrade_cost)}$\n\n"
            )
        
        businesses_text += f"💰 <b>Общий накопленный доход:</b> {format_balance(total_income)}$"
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
    [types.InlineKeyboardButton(text="💰 Собрать весь доход", callback_data="collect_all_business")],
    [types.InlineKeyboardButton(text="⚡ Улучшить бизнес", callback_data="upgrade_business_menu"),
     types.InlineKeyboardButton(text="🔙 Назад", callback_data="business_menu")]
])
        
        await callback.message.edit_text(
            businesses_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        logging.error(f"Ошибка показа бизнесов: {e}")
        await callback.answer("❌ Ошибка загрузки бизнесов")
    finally:
        db.close()

@router.callback_query(lambda c: c.data == "collect_business")
@router.callback_query(lambda c: c.data == "collect_all_business")
async def collect_business_income(callback: CallbackQuery):
    """Собрать доход со всех бизнесов"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        
        businesses = db.query(Business).filter(
            Business.user_id == user.id,
            Business.is_active == True
        ).all()
        
        if not businesses:
            await callback.answer(
                "❌ У вас нет активных бизнесов",
                show_alert=True
            )
            return
        
        total_collected = Decimal('0')
        vip_active = is_vip_active(user)
        
        for biz in businesses:
            if biz.collected_at:
                # Рассчитываем, сколько часов прошло с последнего сбора
                hours_passed = max(0, (datetime.now() - biz.collected_at).total_seconds() / 3600)
                
                # Рассчитываем доход
                income = biz.income_per_hour * Decimal(str(hours_passed))
                
                # VIP бонус
                if vip_active:
                    income *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
                
                # Ограничиваем максимальное время накопления (24 часа)
                max_hours = 24
                if hours_passed > max_hours:
                    income = biz.income_per_hour * Decimal(str(max_hours))
                    if vip_active:
                        income *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
                
                # Добавляем к общему доходу
                total_collected += income
                
                # Обновляем время последнего сбора
                biz.collected_at = datetime.now()
                biz.total_income += income
        
        if total_collected <= 0:
            await callback.answer(
                "⏳ Доход еще не накопился\n"
                "Подождите хотя бы 1 час",
                show_alert=True
            )
            return
        
        # Начисляем средства
        user.balance_usd += total_collected
        
        # Транзакция
        transaction = Transaction(
            user_id=user.id,
            amount=total_collected,
            currency='USD',
            type='business_income',
            description=f'Доход от бизнесов'
        )
        db.add(transaction)
        
        # Опыт
        from database import add_experience
        experience_gained = total_collected / Decimal('100')  # 1 опыт за 100$ дохода
        add_experience(user.id, experience_gained)
        
        db.commit()
        
        collection_text = (
            f"💰 <b>Доход от бизнесов собран!</b>\n\n"
            f"💵 Сумма: {format_balance(total_collected)}$\n"
            f"🏢 Бизнесов: {len(businesses)}\n"
        )
        
        if vip_active:
            collection_text += f"⭐ <b>VIP бонус:</b> +{int((config.VIP_BUSINESS_MULTIPLIER-1)*100)}%\n\n"
        
        collection_text += f"🏆 Получено опыта: {experience_gained:.1f}\n\n"
        collection_text += "📈 Следующий сбор через 1 час"
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="🏪 Мои бизнесы", callback_data="my_businesses")],
            [types.InlineKeyboardButton(text="🔙 В меню бизнесов", callback_data="business_menu")]
        ])
        
        await callback.message.edit_text(
            collection_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка сбора дохода: {e}")
        await callback.answer("❌ Ошибка при сборе дохода")
    finally:
        db.close()

@router.callback_query(lambda c: c.data == "upgrade_business")
@router.callback_query(lambda c: c.data == "upgrade_business_menu")
async def show_upgrade_business_menu(callback: CallbackQuery):
    """Меню улучшения бизнесов"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        
        businesses = db.query(Business).filter(
            Business.user_id == user.id,
            Business.is_active == True
        ).order_by(Business.level).all()
        
        if not businesses:
            await callback.answer(
                "❌ У вас нет бизнесов для улучшения",
                show_alert=True
            )
            return
        
        upgrade_text = "⚡ <b>Улучшение бизнесов</b>\n\n"
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[])
        
        for biz in businesses:
            # Рассчитываем доход после улучшения
            new_income = biz.income_per_hour * biz.upgrade_cost / biz.purchase_price
            
            btn_text = (
                f"{biz.name} (Ур. {biz.level}) - "
                f"{format_balance(biz.upgrade_cost)}$"
            )
            
            keyboard.inline_keyboard.append([
                types.InlineKeyboardButton(
                    text=btn_text,
                    callback_data=f"upgrade_biz_{biz.id}"
                )
            ])
        
        keyboard.inline_keyboard.append([
            types.InlineKeyboardButton(text="🔙 Назад", callback_data="my_businesses")
        ])
        
        upgrade_text += (
            "Улучшение бизнеса увеличивает его доход.\n"
            "💡 <b>Формула улучшения:</b>\n"
            "Новый доход = Текущий доход * Множитель\n\n"
            "Выберите бизнес для улучшения:"
        )
        
        await callback.message.edit_text(
            upgrade_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        logging.error(f"Ошибка меню улучшения: {e}")
        await callback.answer("❌ Ошибка загрузки меню улучшения")
    finally:
        db.close()

@router.callback_query(lambda c: c.data.startswith("upgrade_biz_"))
async def upgrade_business_info(callback: CallbackQuery):
    """Информация об улучшении бизнеса"""
    business_id = int(callback.data.replace("upgrade_biz_", ""))
    
    db = SessionLocal()
    try:
        business = db.query(Business).filter(Business.id == business_id).first()
        if not business:
            await callback.answer("❌ Бизнес не найден")
            return
        
        user = db.query(User).filter(User.id == business.user_id).first()
        
        # Проверяем, принадлежит ли бизнес пользователю
        if user.id != callback.from_user.id:
            await callback.answer("❌ Это не ваш бизнес")
            return
        
        # Рассчитываем новые значения
        new_level = business.level + 1
        new_income = business.income_per_hour * (business.upgrade_cost / business.purchase_price)
        next_upgrade_cost = business.upgrade_cost * (business.upgrade_cost / business.purchase_price)
        
        # VIP бонус
        vip_active = is_vip_active(user)
        current_income_vip = business.income_per_hour
        new_income_vip = new_income
        if vip_active:
            current_income_vip *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
            new_income_vip *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
        
        info_text = (
            f"⚡ <b>Улучшение {business.name}</b>\n\n"
            f"📊 <b>Текущие параметры:</b>\n"
            f"• Уровень: {business.level}\n"
            f"• Доход/час: {format_balance(current_income_vip)}$\n\n"
            f"📈 <b>После улучшения:</b>\n"
            f"• Уровень: {new_level}\n"
            f"• Доход/час: {format_balance(new_income_vip)}$\n"
            f"• Увеличение: +{((new_income/business.income_per_hour)-1)*100:.1f}%\n\n"
        )
        
        if vip_active:
            info_text += f"⭐ <b>VIP бонус:</b> +{int((config.VIP_BUSINESS_MULTIPLIER-1)*100)}% к доходу\n\n"
        
        info_text += (
            f"💰 <b>Стоимость улучшения:</b> {format_balance(business.upgrade_cost)}$\n"
            f"💵 <b>Ваш баланс:</b> {format_balance(user.balance_usd)}$\n\n"
            f"Следующее улучшение будет стоить: {format_balance(next_upgrade_cost)}$"
        )
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(
                text=f"✅ Улучшить за {format_balance(business.upgrade_cost)}$",
                callback_data=f"confirm_upgrade_{business.id}"
            )],
            [types.InlineKeyboardButton(text="🔙 Назад", callback_data="upgrade_business_menu")]
        ])
        
        await callback.message.edit_text(
            info_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        logging.error(f"Ошибка информации об улучшении: {e}")
        await callback.answer("❌ Ошибка загрузки информации")
    finally:
        db.close()

@router.callback_query(lambda c: c.data.startswith("confirm_upgrade_"))
async def confirm_upgrade_business(callback: CallbackQuery):
    """Подтверждение улучшения бизнеса"""
    business_id = int(callback.data.replace("confirm_upgrade_", ""))
    
    db = SessionLocal()
    try:
        business = db.query(Business).filter(Business.id == business_id).first()
        if not business:
            await callback.answer("❌ Бизнес не найден")
            return
        
        user = db.query(User).filter(User.id == business.user_id).first()
        
        # Проверяем, принадлежит ли бизнес пользователю
        if user.id != callback.from_user.id:
            await callback.answer("❌ Это не ваш бизнес")
            return
        
        # Проверяем баланс
        if user.balance_usd < business.upgrade_cost:
            await callback.answer(
                f"❌ Недостаточно средств!\n"
                f"Нужно: {format_balance(business.upgrade_cost)}$\n"
                f"У вас: {format_balance(user.balance_usd)}$",
                show_alert=True
            )
            return
        
        # Рассчитываем новые значения
        new_income = business.income_per_hour * (business.upgrade_cost / business.purchase_price)
        next_upgrade_cost = business.upgrade_cost * (business.upgrade_cost / business.purchase_price)
        
        # Списание средств
        user.balance_usd -= business.upgrade_cost
        
        # Обновление бизнеса
        business.level += 1
        business.income_per_hour = new_income
        business.upgrade_cost = next_upgrade_cost
        business.last_upgrade = datetime.now()
        
        # Транзакция
        transaction = Transaction(
            user_id=user.id,
            amount=-business.upgrade_cost,
            currency='USD',
            type='business_upgrade',
            description=f'Улучшение {business.name} до уровня {business.level}'
        )
        db.add(transaction)
        
        # Опыт
        from database import add_experience
        experience_gained = Decimal('100') * business.level  # 100 опыта за уровень
        add_experience(user.id, experience_gained)
        
        db.commit()
        
        # VIP бонус
        vip_active = is_vip_active(user)
        actual_income = business.income_per_hour
        if vip_active:
            actual_income *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
        
        success_text = (
            f"✅ <b>Бизнес улучшен!</b>\n\n"
            f"🏪 <b>{business.name}</b>\n"
            f"📊 Новый уровень: {business.level}\n"
            f"💵 Новый доход/час: {format_balance(actual_income)}$\n"
            f"💰 Потрачено: {format_balance(business.upgrade_cost)}$\n"
            f"🏆 Получено опыта: {experience_gained}\n\n"
        )
        
        if vip_active:
            success_text += f"⭐ <b>VIP бонус:</b> +{int((config.VIP_BUSINESS_MULTIPLIER-1)*100)}% к доходу\n\n"
        
        success_text += (
            f"Следующее улучшение будет стоить: {format_balance(next_upgrade_cost)}$"
        )
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="⚡ Улучшить еще", callback_data=f"upgrade_biz_{business.id}")],
            [types.InlineKeyboardButton(text="🏪 Мои бизнесы", callback_data="my_businesses")],
            [types.InlineKeyboardButton(text="🔙 В меню бизнесов", callback_data="business_menu")]
        ])
        
        await callback.message.edit_text(
            success_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка улучшения бизнеса: {e}")
        await callback.answer("❌ Ошибка при улучшении бизнеса")
    finally:
        db.close()

@router.callback_query(lambda c: c.data.startswith("business_info_"))
async def business_info(callback: CallbackQuery):
    """Информация о конкретном бизнесе пользователя"""
    business_type = callback.data.replace("business_info_", "")
    
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        
        business = db.query(Business).filter(
            Business.user_id == user.id,
            Business.type == business_type
        ).first()
        
        if not business:
            await callback.answer("❌ Бизнес не найден")
            return
        
        # Находим информацию о бизнесе в каталоге
        biz_info = None
        for biz in BUSINESS_CATALOG:
            if biz["type"] == business_type:
                biz_info = biz
                break
        
        # Рассчитываем накопленный доход
        if business.collected_at:
            hours_passed = max(0, (datetime.now() - business.collected_at).total_seconds() / 3600)
            accumulated = business.income_per_hour * Decimal(str(hours_passed))
        else:
            accumulated = Decimal('0')
        
        # VIP бонус
        vip_active = is_vip_active(user)
        actual_income = business.income_per_hour
        if vip_active:
            actual_income *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
            accumulated *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
        
        info_text = (
            f"🏪 <b>{business.name}</b>\n\n"
            f"📝 {biz_info['description'] if biz_info else 'Бизнес'}\n\n"
            f"📊 <b>Параметры:</b>\n"
            f"• Уровень: {business.level}\n"
            f"• Доход/час: {format_balance(actual_income)}$\n"
            f"• Накоплено: {format_balance(accumulated)}$\n"
            f"• Общий доход: {format_balance(business.total_income)}$\n"
            f"• Следующее улучшение: {format_balance(business.upgrade_cost)}$\n\n"
        )
        
        if vip_active:
            info_text += f"⭐ <b>VIP бонус:</b> +{int((config.VIP_BUSINESS_MULTIPLIER-1)*100)}% к доходу\n\n"
        
        info_text += (
            f"📅 <b>Статистика:</b>\n"
            f"• Куплен: {business.created_at.strftime('%d.%m.%Y')}\n"
        )
        
        if business.last_upgrade:
            info_text += f"• Последнее улучшение: {business.last_upgrade.strftime('%d.%m.%Y')}\n"
        
        if business.collected_at:
            info_text += f"• Последний сбор: {business.collected_at.strftime('%d.%m.%Y %H:%M')}"
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="💰 Собрать доход", callback_data=f"collect_business_{business.id}")],
            [types.InlineKeyboardButton(text="⚡ Улучшить", callback_data=f"upgrade_biz_{business.id}")],
            [types.InlineKeyboardButton(text="🔙 Назад", callback_data="my_businesses")]
        ])
        
        await callback.message.edit_text(
            info_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        logging.error(f"Ошибка информации о бизнесе: {e}")
        await callback.answer("❌ Ошибка загрузки информации")
    finally:
        db.close()

@router.callback_query(lambda c: c.data.startswith("collect_business_"))
async def collect_single_business_income(callback: CallbackQuery):
    """Собрать доход с конкретного бизнеса"""
    business_id = int(callback.data.replace("collect_business_", ""))
    
    db = SessionLocal()
    try:
        business = db.query(Business).filter(Business.id == business_id).first()
        if not business:
            await callback.answer("❌ Бизнес не найден")
            return
        
        user = db.query(User).filter(User.id == business.user_id).first()
        
        # Проверяем, принадлежит ли бизнес пользователю
        if user.id != callback.from_user.id:
            await callback.answer("❌ Это не ваш бизнес")
            return
        
        if not business.collected_at:
            await callback.answer("❌ Нет накопленного дохода")
            return
        
        # Рассчитываем доход
        hours_passed = max(0, (datetime.now() - business.collected_at).total_seconds() / 3600)
        income = business.income_per_hour * Decimal(str(hours_passed))
        
        # VIP бонус
        vip_active = is_vip_active(user)
        if vip_active:
            income *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
        
        # Ограничиваем максимальное время накопления (24 часа)
        max_hours = 24
        if hours_passed > max_hours:
            income = business.income_per_hour * Decimal(str(max_hours))
            if vip_active:
                income *= Decimal(str(config.VIP_BUSINESS_MULTIPLIER))
        
        if income <= 0:
            await callback.answer(
                "⏳ Доход еще не накопился\n"
                "Подождите хотя бы 1 час",
                show_alert=True
            )
            return
        
        # Начисляем средства
        user.balance_usd += income
        business.collected_at = datetime.now()
        business.total_income += income
        
        # Транзакция
        transaction = Transaction(
            user_id=user.id,
            amount=income,
            currency='USD',
            type='business_income',
            description=f'Доход от {business.name}'
        )
        db.add(transaction)
        
        # Опыт
        from database import add_experience
        experience_gained = income / Decimal('100')  # 1 опыт за 100$ дохода
        add_experience(user.id, experience_gained)
        
        db.commit()
        
        collection_text = (
            f"💰 <b>Доход от {business.name} собран!</b>\n\n"
            f"💵 Сумма: {format_balance(income)}$\n"
            f"⏱️ Накоплено за: {hours_passed:.1f} часов\n"
        )
        
        if vip_active:
            collection_text += f"⭐ <b>VIP бонус:</b> +{int((config.VIP_BUSINESS_MULTIPLIER-1)*100)}%\n\n"
        
        collection_text += f"🏆 Получено опыта: {experience_gained:.1f}"
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="🏪 Мои бизнесы", callback_data="my_businesses")],
            [types.InlineKeyboardButton(text="🔙 В меню бизнесов", callback_data="business_menu")]
        ])
        
        await callback.message.edit_text(
            collection_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка сбора дохода с бизнеса: {e}")
        await callback.answer("❌ Ошибка при сборе дохода")
    finally:
        db.close()

@router.message(Command("business"))
async def cmd_business(message: Message):
    """Команда /business - меню бизнесов"""
    await message.answer(
        "🏢 <b>Система бизнесов</b>\n\n"
        "Используйте кнопки ниже для управления бизнесами:",
        reply_markup=business_menu(),
        parse_mode="HTML"
    )