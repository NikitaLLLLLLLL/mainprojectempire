from aiogram import Router, types
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from decimal import Decimal
import logging
from datetime import datetime, timedelta
import asyncio

from database import SessionLocal, User, Transaction, Referral
from keyboards import (main_menu, back_to_main, settings_menu, 
                      top_menu, business_menu, shop_menu, 
                      confirm_action, pagination)
from bot_config import config
from utils.formatters import format_balance, format_number
from utils.helpers import is_admin, get_user_info

router = Router()

class ReferralState(StatesGroup):
    waiting_for_amount = State()

@router.message(Command("start"))
async def cmd_start(message: Message, command: CommandObject = None):
    """Команда /start - регистрация пользователя"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == message.from_user.id).first()
        referrer_id = None
        
        # Проверяем реферальную ссылку
        if command and command.args:
            try:
                referrer_id = int(command.args)
                if referrer_id == message.from_user.id:
                    referrer_id = None  # Нельзя быть рефералом самому себе
            except ValueError:
                pass
        
        if not user:
            # Новый пользователь
            user = User(
                id=message.from_user.id,
                username=message.from_user.username or f"user_{message.from_user.id}",
                first_name=message.from_user.first_name or "",
                last_name=message.from_user.last_name or "",
                balance_usd=Decimal('2000'),
                balance_btc=Decimal('0'),
                registered=datetime.now(),
                level=1,
                experience=0,
                last_daily_bonus=datetime.now() - timedelta(days=1),
                referrer_id=referrer_id
            )
            db.add(user)
            
            # Создаем транзакцию стартового бонуса
            transaction = Transaction(
                user_id=user.id,
                amount=Decimal('2000'),
                currency='USD',
                type='start_bonus',
                description='Стартовый бонус'
            )
            db.add(transaction)
            
            # Начисляем бонус рефереру если есть
            if referrer_id:
                referrer = db.query(User).filter(User.id == referrer_id).first()
                if referrer:
                    # Бонус рефереру
                    referral_bonus = Decimal('1000')
                    referrer.balance_usd += referral_bonus
                    
                    # Создаем запись о реферале
                    referral = Referral(
                        referrer_id=referrer_id,
                        referred_id=user.id,
                        bonus_paid=True,
                        bonus_amount=referral_bonus
                    )
                    db.add(referral)
                    
                    # Транзакция рефереру
                    ref_transaction = Transaction(
                        user_id=referrer_id,
                        amount=referral_bonus,
                        currency='USD',
                        type='referral_bonus',
                        description=f'Бонус за приглашение @{user.username}'
                    )
                    db.add(ref_transaction)
                    
                    # Увеличиваем счетчик рефералов
                    referrer.total_referrals = (referrer.total_referrals or 0) + 1
            
            db.commit()
            
            welcome_text = (
                f"🚀 Добро пожаловать в <b>Crypto Empire Pro</b>, {message.from_user.first_name}!\n\n"
                f"💰 Ваш стартовый баланс: <b>2,000$</b>\n"
                f"🏆 Уровень: <b>1</b>\n"
                f"📊 Опыт: <b>0/100</b>\n"
            )
            
            if referrer_id:
                welcome_text += f"\n👥 Вы приглашены пользователем ID: {referrer_id}"
            
            welcome_text += (
                f"\n\n🎁 <b>Бонусы для новичков:</b>\n"
                f"• 💰 +2,000$ стартового капитала\n"
                f"• ⛏️ Первая видеокарта GTX 1050 Ti бесплатно (введите /freegpu)\n"
                f"• 🎮 3 бесплатные ставки в играх\n\n"
                f"<b>Используйте меню ниже для навигации:</b>"
            )
            
            await message.answer(
                welcome_text,
                reply_markup=main_menu(),
                parse_mode="HTML"
            )
            
            # Уведомление создателю о новом пользователе
            if message.from_user.id != config.CREATOR_ID:
                try:
                    await message.bot.send_message(
                        config.CREATOR_ID,
                        f"👤 Новый пользователь:\n"
                        f"ID: {message.from_user.id}\n"
                        f"Username: @{message.from_user.username or 'нет'}\n"
                        f"Имя: {message.from_user.first_name}\n"
                        f"Реферер: {referrer_id or 'нет'}"
                    )
                except:
                    pass
            
            # Отправляем сообщение рефереру
            if referrer_id:
                try:
                    await message.bot.send_message(
                        referrer_id,
                        f"🎉 У вас новый реферал!\n"
                        f"👤 @{user.username}\n"
                        f"💰 Вы получили 1,000$ бонуса!"
                    )
                except:
                    pass
        else:
            # Обновляем информацию, если изменилось имя
            if (user.username != message.from_user.username or 
                user.first_name != message.from_user.first_name):
                user.username = message.from_user.username or f"user_{message.from_user.id}"
                user.first_name = message.from_user.first_name or ""
                user.last_name = message.from_user.last_name or ""
                db.commit()
            
            await message.answer(
                f"👋 С возвращением, <b>{message.from_user.first_name}</b>!\n"
                f"💰 Баланс: {format_balance(user.balance_usd)}\n"
                f"🏆 Уровень: <b>{user.level}</b>\n\n"
                f"<b>Используйте меню для продолжения игры:</b>",
                reply_markup=main_menu(),
                parse_mode="HTML"
            )
    except Exception as e:
        logging.error(f"Ошибка в /start: {e}", exc_info=True)
        await message.answer("❌ Произошла ошибка. Попробуйте позже.")
    finally:
        db.close()

@router.message(Command("profile"))
async def cmd_profile(message: Message):
    """Команда /profile"""
    await process_profile_callback(message)

@router.message(Command("help"))
async def cmd_help(message: Message):
    """Команда /help"""
    help_text = (
        "🆘 <b>Помощь по Crypto Empire Pro</b>\n\n"
        "<b>Основные команды:</b>\n"
        "• /start - Начать игру\n"
        "• /profile - Ваш профиль\n"
        "• /mine - Запустить майнинг\n"
        "• /shop - Магазин видеокарт\n"
        "• /games - Игровое меню\n"
        "• /business - Бизнес-меню\n"
        "• /top - Топы игроков\n"
        "• /settings - Настройки\n\n"
        
        "<b>Бонусные команды:</b>\n"
        "• /daily - Ежедневный бонус\n"
        "• /freegpu - Бесплатная видеокарта\n"
        "• /referral - Реферальная ссылка\n"
        "• /bonus - Бонус за активность\n\n"
        
        "<b>Как играть:</b>\n"
        "1. Купите видеокарты в магазине (/shop)\n"
        "2. Запускайте майнинг каждый час (/mine)\n"
        "3. Покупайте бизнесы (/business)\n"
        "4. Играйте в азартные игры (/games)\n"
        "5. Приглашайте друзей (/referral)\n"
        "6. Купите VIP для бонусов\n\n"
        
        "<b>Поддержка:</b>\n"
        f"Создатель: {config.CREATOR_USERNAME}\n"
        "📢 Канал: @CryptoEmpireProNews\n"
        "👥 Чат: @CryptoEmpireProChat"
    )
    
    await message.answer(help_text, parse_mode="HTML", reply_markup=back_to_main())

@router.message(Command("daily"))
async def cmd_daily(message: Message):
    """Ежедневный бонус"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == message.from_user.id).first()
        if not user:
            await message.answer("❌ Пользователь не найден")
            return
        
        # Проверяем, можно ли забрать бонус
        now = datetime.now()
        last_bonus = user.last_daily_bonus or datetime.min
        
        # Проверяем, прошел ли день
        if (now - last_bonus).total_seconds() < 86400:  # 24 часа
            next_bonus = last_bonus + timedelta(days=1)
            remaining = next_bonus - now
            hours = remaining.seconds // 3600
            minutes = (remaining.seconds % 3600) // 60
            
            await message.answer(
                f"⏳ Следующий ежедневный бонус через {hours}ч {minutes}м\n\n"
                f"🎁 Серия дней: <b>{user.daily_streak or 0}</b>",
                parse_mode="HTML"
            )
            return
        
        # Вычисляем бонус
        streak = (user.daily_streak or 0) + 1
        base_bonus = Decimal('500')  # Базовый бонус 500$
        
        # Увеличение за серию дней
        streak_bonus = base_bonus * Decimal(str(min(streak, 30) / 10))  # До 3x за 30 дней
        
        # VIP бонус x2
        vip_multiplier = Decimal('2') if (user.vip_expire and user.vip_expire > now) else Decimal('1')
        total_bonus = streak_bonus * vip_multiplier
        
        # Начисляем бонус
        user.balance_usd += total_bonus
        user.last_daily_bonus = now
        user.daily_streak = streak
        
        # Транзакция
        transaction = Transaction(
            user_id=user.id,
            amount=total_bonus,
            currency='USD',
            type='daily_bonus',
            description=f'Ежедневный бонус (серия {streak} дней)'
        )
        db.add(transaction)
        
        db.commit()
        
        bonus_text = (
            f"🎁 <b>Ежедневный бонус получен!</b>\n\n"
            f"💰 Сумма: {format_balance(total_bonus)}\n"
            f"📊 Серия дней: <b>{streak}</b>\n"
            f"💎 Множитель VIP: {vip_multiplier}x\n\n"
        )
        
        if streak % 7 == 0:
            bonus_text += "🔥 <b>7-дневная серия! +10% к следующему бонусу</b>\n\n"
        
        bonus_text += f"⏳ Следующий бонус через 24 часа"
        
        await message.answer(bonus_text, parse_mode="HTML")
        
    except Exception as e:
        logging.error(f"Ошибка в daily: {e}", exc_info=True)
        await message.answer("❌ Ошибка при получении бонуса")
    finally:
        db.close()

@router.message(Command("referral"))
async def cmd_referral(message: Message):
    """Реферальная система"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == message.from_user.id).first()
        if not user:
            await message.answer("❌ Пользователь не найден")
            return
        
        # Получаем статистику рефералов
        referrals = db.query(Referral).filter(Referral.referrer_id == user.id).all()
        total_earned = sum([r.bonus_amount for r in referrals if r.bonus_paid])
        
        # Создаем реферальную ссылку
        ref_link = f"https://t.me/{message.bot.username}?start={user.id}"
        
        ref_text = (
            f"👥 <b>Реферальная система</b>\n\n"
            f"🔗 Ваша ссылка:\n<code>{ref_link}</code>\n\n"
            f"📊 Статистика:\n"
            f"• Всего рефералов: <b>{len(referrals)}</b>\n"
            f"• Заработано: <b>{format_balance(total_earned)}</b>\n\n"
            f"🎁 <b>Бонусы:</b>\n"
            f"• За каждого реферала: <b>1,000$</b>\n"
            f"• 10% от первого депозита реферала\n"
            f"• Доп. бонус за 10+ рефералов\n\n"
            f"📈 <b>Уровни рефералов:</b>\n"
            f"• 🥉 1-5 рефералов: 1,000$/чел\n"
            f"• 🥈 6-15 рефералов: 1,500$/чел\n"
            f"• 🥇 16+ рефералов: 2,000$/чел"
        )
        
        # Кнопки для копирования ссылки
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="📋 Копировать ссылку", callback_data="copy_ref_link")],
            [types.InlineKeyboardButton(text="📊 Мои рефералы", callback_data="my_referrals")],
            [types.InlineKeyboardButton(text="🔙 Назад", callback_data="main_menu")]
        ])
        
        await message.answer(ref_text, parse_mode="HTML", reply_markup=keyboard)
        
    except Exception as e:
        logging.error(f"Ошибка в referral: {e}", exc_info=True)
        await message.answer("❌ Ошибка загрузки реферальной системы")
    finally:
        db.close()

@router.message(Command("balance"))
async def cmd_balance(message: Message):
    """Проверка баланса"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == message.from_user.id).first()
        if not user:
            await message.answer("❌ Пользователь не найден")
            return
        
        # Рассчитываем общую стоимость в USD
        total_usd = user.balance_usd + (user.balance_btc * config.BTC_TO_USD_RATE)
        
        balance_text = (
            f"💰 <b>Ваши балансы</b>\n\n"
            f"💵 Доллары: {format_balance(user.balance_usd)}\n"
            f"₿ Биткоины: {format_balance(user.balance_btc)}\n"
            f"💎 Всего в USD: {format_balance(total_usd)}\n\n"
            f"📈 Курс BTC: ${format_number(config.BTC_TO_USD_RATE)}\n"
            f"🔄 1₿ = ${format_number(config.BTC_TO_USD_RATE)}"
        )
        
        await message.answer(balance_text, parse_mode="HTML")
        
    except Exception as e:
        logging.error(f"Ошибка в balance: {e}", exc_info=True)
        await message.answer("❌ Ошибка загрузки баланса")
    finally:
        db.close()

@router.message(Command("freegpu"))
async def cmd_free_gpu(message: Message):
    """Бесплатная видеокарта для новичков"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == message.from_user.id).first()
        if not user:
            await message.answer("❌ Пользователь не найден")
            return
        
        # Проверяем, получал ли уже бесплатную карту
        if user.free_gpu_received:
            await message.answer(
                "❌ Вы уже получали бесплатную видеокарту!\n"
                "Приобретайте карты в магазине /shop"
            )
            return
        
        # Создаем бесплатную видеокарту GTX 1050 Ti
        from mining import GPU_CATALOG
        gpu_info = None
        for gpu in GPU_CATALOG.get("era_1", []):
            if gpu['model'] == "GTX 1050 Ti":
                gpu_info = gpu
                break
        
        if not gpu_info:
            await message.answer("❌ Ошибка: карта не найдена в каталоге")
            return
        
        # Создаем ферму если нет
        from database import Farm
        farm = db.query(Farm).filter(Farm.user_id == user.id).first()
        
        if not farm:
            farm = Farm(
                user_id=user.id,
                name="Стартовая ферма",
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
            purchase_price=Decimal('0'),
            income_per_hour=gpu_info['income'],
            farm_id=farm.id,
            condition=100,
            is_active=True
        )
        db.add(gpu)
        
        # Обновляем слоты фермы
        farm.slots_used += 1
        
        # Отмечаем, что пользователь получил карту
        user.free_gpu_received = True
        
        # Даем немного опыта
        user.experience += 10
        
        db.commit()
        
        await message.answer(
            f"🎁 <b>Бесплатная видеокарта получена!</b>\n\n"
            f"🖥️ Модель: <b>GTX 1050 Ti</b>\n"
            f"⛏️ Доход/час: {gpu_info['income']}₿\n"
            f"🏭 Ферма: {farm.name}\n"
            f"🏆 +10 опыта\n\n"
            f"⚡ Запустите майнинг: /mine",
            parse_mode="HTML"
        )
        
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка в freegpu: {e}", exc_info=True)
        await message.answer("❌ Ошибка при получении карты")
    finally:
        db.close()

@router.message(Command("id"))
async def cmd_id(message: Message):
    """Показать ID пользователя"""
    user_info = (
        f"🆔 <b>Ваши ID:</b>\n\n"
        f"👤 Ваш ID: <code>{message.from_user.id}</code>\n"
        f"💬 ID чата: <code>{message.chat.id}</code>\n"
        f"👤 Username: @{message.from_user.username or 'не установлен'}\n"
        f"📝 Имя: {message.from_user.first_name or ''} {message.from_user.last_name or ''}"
    )
    
    await message.answer(user_info, parse_mode="HTML")

@router.callback_query(lambda c: c.data == "main_menu")
async def process_main_menu(callback: CallbackQuery):
    """Возврат в главное меню"""
    await callback.message.edit_text(
        "🏠 <b>Главное меню</b>\nВыберите раздел:",
        reply_markup=main_menu(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(lambda c: c.data == "profile")
async def process_profile(callback: CallbackQuery):
    """Просмотр профиля"""
    await process_profile_callback(callback)

async def process_profile_callback(source):
    """Общая функция для отображения профиля"""
    db = SessionLocal()
    try:
        if isinstance(source, CallbackQuery):
            user_id = source.from_user.id
            message_func = source.message.edit_text
        else:
            user_id = source.from_user.id
            message_func = source.answer
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            await message_func("❌ Пользователь не найден")
            return
        
        # Проверяем VIP статус
        from utils.helpers import is_vip_active
        vip_active = is_vip_active(user)
        vip_status = "✅ АКТИВЕН" if vip_active else "❌ НЕ АКТИВЕН"
        
        if vip_active:
            days_left = (user.vip_expire - datetime.now()).days
            vip_info = f"⏳ Осталось: {days_left} дней"
        else:
            vip_info = "🎁 Купить: /vip"
        
        # Рассчитываем общий доход в час
        from mining import calculate_total_income
        hourly_income_btc = calculate_total_income(user_id)
        hourly_income_usd = hourly_income_btc * config.BTC_TO_USD_RATE
        
        # Рассчитываем опыт до следующего уровня
        exp_needed = user.level * 100
        exp_progress = min(user.experience / exp_needed * 100, 100) if exp_needed > 0 else 0
        
        # Получаем рейтинг пользователя
        from database import get_user_rank
        rank = get_user_rank(user_id)
        
        # Форматируем балансы
        total_usd = user.balance_usd + (user.balance_btc * config.BTC_TO_USD_RATE)
        
        profile_text = (
            f"👤 <b>ПРОФИЛЬ: @{user.username}</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"💰 Баланс: {format_balance(user.balance_usd)} + {format_balance(user.balance_btc)}₿\n"
            f"💎 Итого: {format_balance(total_usd)}\n"
            f"🏆 Уровень: <b>{user.level}</b> (#{rank})\n"
            f"📊 Опыт: {user.experience}/{exp_needed} [{exp_progress:.1f}%]\n"
            f"⭐ VIP: {vip_status}\n"
            f"{vip_info}\n"
            f"⛏️ Доход/час: {format_balance(hourly_income_usd)}\n"
            f"👥 Рефералов: {user.total_referrals or 0}\n"
            f"📅 Зарегистрирован: {user.registered.strftime('%d.%m.%Y')}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"🆔 ID: <code>{user.id}</code>\n"
            f"🔗 Реф. ссылка: /referral"
        )
        
        # Создаем клавиатуру профиля
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="💰 Пополнить", callback_data="deposit"),
             types.InlineKeyboardButton(text="💸 Вывести", callback_data="withdraw")],
            [types.InlineKeyboardButton(text="📊 Статистика", callback_data="stats"),
             types.InlineKeyboardButton(text="🎁 Бонусы", callback_data="bonuses")],
            [types.InlineKeyboardButton(text="🔙 Главное меню", callback_data="main_menu")]
        ])
        
        await message_func(profile_text, reply_markup=keyboard, parse_mode="HTML")
        
    except Exception as e:
        logging.error(f"Ошибка в профиле: {e}", exc_info=True)
        if isinstance(source, CallbackQuery):
            await source.answer("❌ Ошибка загрузки профиля")
        else:
            await source.answer("❌ Ошибка загрузки профиля")
    finally:
        db.close()

@router.callback_query(lambda c: c.data == "settings")
async def show_settings(callback: CallbackQuery):
    """Показать настройки"""
    await callback.message.edit_text(
        "⚙️ <b>Настройки</b>\n\n"
        "Выберите настройку для изменения:",
        reply_markup=settings_menu(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(lambda c: c.data == "top_menu")
async def show_top_menu(callback: CallbackQuery):
    """Показать меню топов"""
    await callback.message.edit_text(
        "🏆 <b>Топы игроков</b>\n\n"
        "Выберите категорию для просмотра:",
        reply_markup=top_menu(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(lambda c: c.data == "business_menu")
async def show_business_menu(callback: CallbackQuery):
    """Показать меню бизнесов"""
    await callback.message.edit_text(
        "🏢 <b>Бизнес система</b>\n\n"
        "Здесь вы можете покупать и управлять бизнесами:",
        reply_markup=business_menu(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(lambda c: c.data == "shop_menu")
async def show_shop_menu(callback: CallbackQuery):
    """Показать меню магазина"""
    await callback.message.edit_text(
        "🏪 <b>Магазин</b>\n\n"
        "Выберите категорию товаров:",
        reply_markup=shop_menu(),
        parse_mode="HTML"
    )
    await callback.answer()

@router.callback_query(lambda c: c.data == "bonuses")
async def show_bonuses(callback: CallbackQuery):
    """Показать бонусы"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        
        bonus_text = (
            "🎁 <b>Доступные бонусы</b>\n\n"
            f"💰 Ежедневный бонус: /daily\n"
            f"⏳ Осталось до бонуса: {get_daily_bonus_time(user)}\n\n"
            f"🎮 <b>Игровые бонусы:</b>\n"
            f"• 🎰 Бесплатные вращения: {user.free_spins or 0}\n"
            f"• 🎁 Бесплатные кейсы: {user.free_cases or 0}\n"
            f"• 🎯 Бесплатные ставки: {user.free_bets or 0}\n\n"
            f"👥 <b>Реферальные бонусы:</b>\n"
            f"• 💰 За каждого реферала: 1,000$\n"
            f"• 📊 Всего рефералов: {user.total_referrals or 0}\n\n"
            f"⭐ <b>VIP бонусы:</b>\n"
            f"• 💎 x3 доход от майнинга\n"
            f"• ⚡ Автоматический майнинг\n"
            f"• 🎮 0% комиссия в играх\n"
            f"• 🏭 +2 дополнительные фермы"
        )
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="💰 Ежедневный", callback_data="daily_bonus")],
            [types.InlineKeyboardButton(text="👥 Реферальный", callback_data="referral_bonus")],
            [types.InlineKeyboardButton(text="⭐ VIP бонусы", callback_data="vip_bonuses")],
            [types.InlineKeyboardButton(text="🔙 Назад", callback_data="main_menu")]
        ])
        
        await callback.message.edit_text(bonus_text, reply_markup=keyboard, parse_mode="HTML")
        
    except Exception as e:
        logging.error(f"Ошибка в bonuses: {e}", exc_info=True)
        await callback.answer("❌ Ошибка загрузки бонусов")
    finally:
        db.close()

def get_daily_bonus_time(user):
    """Получить время до следующего ежедневного бонуса"""
    if not user.last_daily_bonus:
        return "готово"
    
    now = datetime.now()
    next_bonus = user.last_daily_bonus + timedelta(days=1)
    
    if next_bonus > now:
        remaining = next_bonus - now
        return f"{remaining.seconds // 3600}ч {(remaining.seconds % 3600) // 60}м"
    else:
        return "готово"

@router.callback_query(lambda c: c.data.startswith("top_"))
async def show_top(callback: CallbackQuery):
    """Показать топ по категории"""
    top_type = callback.data.replace("top_", "")
    db = SessionLocal()
    
    try:
        if top_type == "balance":
            title = "💰 Богачи"
            users = db.query(User).order_by(User.balance_usd.desc()).limit(10).all()
        elif top_type == "mining":
            title = "⛏️ Майнеры"
            # Здесь нужна логика расчета общего дохода от майнинга
            users = db.query(User).order_by(User.balance_btc.desc()).limit(10).all()
        elif top_type == "gamblers":
            title = "🎮 Игроки"
            # Нужна статистика игр
            users = db.query(User).order_by(User.balance_usd.desc()).limit(10).all()
        elif top_type == "business":
            title = "🏢 Бизнесмены"
            # Нужна статистика бизнесов
            users = db.query(User).order_by(User.balance_usd.desc()).limit(10).all()
        elif top_type == "vip":
            title = "⭐ VIP"
            users = db.query(User).filter(
                User.vip_expire.isnot(None),
                User.vip_expire > datetime.now()
            ).order_by(User.vip_expire.desc()).limit(10).all()
        elif top_type == "level":
            title = "📈 Уровни"
            users = db.query(User).order_by(User.level.desc(), User.experience.desc()).limit(10).all()
        else:
            await callback.answer("❌ Неизвестный топ")
            return
        
        top_text = f"🏆 <b>{title}</b>\n\n"
        
        for i, user in enumerate(users, 1):
            medal = get_medal(i)
            if top_type == "balance":
                value = format_balance(user.balance_usd)
            elif top_type == "mining":
                value = f"{format_balance(user.balance_btc)}₿"
            elif top_type == "vip":
                days_left = (user.vip_expire - datetime.now()).days
                value = f"{days_left} дней"
            elif top_type == "level":
                value = f"Ур. {user.level} ({user.experience} опыта)"
            else:
                value = format_balance(user.balance_usd)
            
            top_text += f"{medal} {i}. @{user.username} - {value}\n"
        
        await callback.message.edit_text(
            top_text,
            reply_markup=back_to_main(),
            parse_mode="HTML"
        )
        
    except Exception as e:
        logging.error(f"Ошибка в топе: {e}", exc_info=True)
        await callback.answer("❌ Ошибка загрузки топа")
    finally:
        db.close()

def get_medal(position: int) -> str:
    """Получить медаль для позиции"""
    medals = {
        1: "🥇",
        2: "🥈", 
        3: "🥉"
    }
    return medals.get(position, "▫️")

# Добавляем обработчики для настроек
@router.callback_query(lambda c: c.data == "change_name")
async def change_name_start(callback: CallbackQuery, state: FSMContext):
    """Начать смену имени"""
    await callback.message.edit_text(
        "✏️ <b>Смена имени</b>\n\n"
        "Введите новое имя (максимум 32 символа):",
        parse_mode="HTML"
    )
    await state.set_state("waiting_for_name")
    await callback.answer()

@router.message(lambda message: len(message.text) <= 32)
async def change_name_finish(message: Message, state: FSMContext):
    """Завершить смену имени"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == message.from_user.id).first()
        if user:
            user.first_name = message.text[:32]
            db.commit()
            
            await message.answer(
                f"✅ Имя успешно изменено на: <b>{user.first_name}</b>",
                parse_mode="HTML",
                reply_markup=back_to_main()
            )
        else:
            await message.answer("❌ Пользователь не найден")
    except Exception as e:
        logging.error(f"Ошибка смены имени: {e}")
        await message.answer("❌ Ошибка при изменении имени")
    finally:
        db.close()
        await state.clear()

@router.callback_query(lambda c: c.data == "notifications")
async def toggle_notifications(callback: CallbackQuery):
    """Включить/выключить уведомления"""
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == callback.from_user.id).first()
        if user:
            user.notifications = not user.notifications
            db.commit()
            
            status = "✅ ВКЛЮЧЕНЫ" if user.notifications else "❌ ВЫКЛЮЧЕНЫ"
            await callback.message.edit_text(
                f"🔔 <b>Уведомления: {status}</b>\n\n"
                f"Уведомления о майнинге, бонусах и событиях игры теперь {status.lower()}.",
                reply_markup=back_to_main(),
                parse_mode="HTML"
            )
    except Exception as e:
        logging.error(f"Ошибка переключения уведомлений: {e}")
        await callback.answer("❌ Ошибка")
    finally:
        db.close()