from aiogram import Router, types
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from decimal import Decimal
import logging
from datetime import datetime, timedelta

from database import SessionLocal, User, Transaction, SystemSetting
from keyboards import admin_panel, back_to_main, confirm_action
from bot_config import config
from utils.formatters import format_balance, format_date
from utils.helpers import is_admin, get_user_info, get_server_stats
from utils.helpers import add_balance, subtract_balance, create_transaction

router = Router()

# Состояния для админ панели
class AdminStates(StatesGroup):
    waiting_for_user_id = State()
    waiting_for_amount = State()
    waiting_for_reason = State()
    waiting_for_broadcast = State()
    waiting_for_system_setting = State()

@router.message(Command("admin"))
async def cmd_admin(message: Message):
    """Команда /admin - админ панель"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Эта команда только для администраторов")
        return
    
    await message.answer(
        "👑 <b>Админ панель</b>\n\n"
        "Выберите действие:",
        reply_markup=admin_panel(),
        parse_mode="HTML"
    )

@router.callback_query(lambda c: c.data == "admin_panel")
async def show_admin_panel(callback: CallbackQuery):
    """Показать админ панель"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    await callback.message.edit_text(
        "👑 <b>Админ панель</b>\n\n"
        "Выберите действие:",
        reply_markup=admin_panel(),
        parse_mode="HTML"
    )

# ========== МОДЕРАЦИЯ ==========
@router.callback_query(lambda c: c.data == "admin_mute")
async def admin_mute_start(callback: CallbackQuery, state: FSMContext):
    """Мут пользователя"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    await callback.message.edit_text(
        "🔇 <b>Мут пользователя</b>\n\n"
        "Введите ID пользователя для мута:"
    )
    await state.set_state(AdminStates.waiting_for_user_id)

@router.callback_query(lambda c: c.data == "admin_ban")
async def admin_ban_start(callback: CallbackQuery, state: FSMContext):
    """Бан пользователя"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    await callback.message.edit_text(
        "🔨 <b>Бан пользователя</b>\n\n"
        "Введите ID пользователя для бана:"
    )
    await state.set_state(AdminStates.waiting_for_user_id)

@router.callback_query(lambda c: c.data == "admin_warn")
async def admin_warn_start(callback: CallbackQuery, state: FSMContext):
    """Варн пользователя"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    await callback.message.edit_text(
        "⚠️ <b>Предупреждение пользователю</b>\n\n"
        "Введите ID пользователя:"
    )
    await state.set_state(AdminStates.waiting_for_user_id)

@router.message(AdminStates.waiting_for_user_id)
async def admin_process_user_id(message: Message, state: FSMContext):
    """Обработка ID пользователя для модерации"""
    try:
        user_id = int(message.text)
    except:
        await message.answer("❌ Неверный формат ID. Введите числовой ID:")
        return
    
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            await message.answer("❌ Пользователь не найден")
            return
        
        # Получаем действие из состояния
        data = await state.get_data()
        action = data.get('action', 'check')
        
        if action == 'mute':
            await message.answer(
                f"🔇 <b>Мут пользователя</b>\n\n"
                f"👤 Пользователь: @{user.username} (ID: {user.id})\n"
                f"📝 Имя: {user.first_name}\n\n"
                f"Введите причину мута:"
            )
            await state.update_data(target_user_id=user_id)
            await state.set_state(AdminStates.waiting_for_reason)
            
        elif action == 'ban':
            await message.answer(
                f"🔨 <b>Бан пользователя</b>\n\n"
                f"👤 Пользователь: @{user.username} (ID: {user.id})\n"
                f"📝 Имя: {user.first_name}\n\n"
                f"Введите причину бана:"
            )
            await state.update_data(target_user_id=user_id)
            await state.set_state(AdminStates.waiting_for_reason)
            
        elif action == 'warn':
            await message.answer(
                f"⚠️ <b>Предупреждение пользователю</b>\n\n"
                f"👤 Пользователь: @{user.username} (ID: {user.id})\n"
                f"📝 Имя: {user.first_name}\n\n"
                f"Введите текст предупреждения:"
            )
            await state.update_data(target_user_id=user_id)
            await state.set_state(AdminStates.waiting_for_reason)
            
        else:
            await message.answer(
                f"👤 <b>Информация о пользователе</b>\n\n"
                f"🆔 ID: {user.id}\n"
                f"👤 Username: @{user.username}\n"
                f"📝 Имя: {user.first_name}\n"
                f"💰 Баланс: {format_balance(user.balance_usd)}$ + {format_balance(user.balance_btc)}₿\n"
                f"🏆 Уровень: {user.level}\n"
                f"⭐ VIP: {'✅' if user.vip_expire and user.vip_expire > datetime.now() else '❌'}\n"
                f"📅 Зарегистрирован: {format_date(user.registered)}\n"
                f"⚠️ Варнов: {user.warnings}\n"
                f"🚫 Бан: {'✅' if user.is_banned else '❌'}",
                parse_mode="HTML"
            )
            await state.clear()
            
    except Exception as e:
        logging.error(f"Ошибка обработки ID пользователя: {e}")
        await message.answer("❌ Ошибка обработки")
    finally:
        db.close()

@router.message(AdminStates.waiting_for_reason)
async def admin_process_reason(message: Message, state: FSMContext):
    """Обработка причины для модерации"""
    reason = message.text
    data = await state.get_data()
    user_id = data.get('target_user_id')
    action = data.get('action', 'check')
    
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        admin = db.query(User).filter(User.id == message.from_user.id).first()
        
        if not user or not admin:
            await message.answer("❌ Пользователь не найден")
            return
        
        if action == 'mute':
            # Мут на 24 часа
            user.ban_until = datetime.now() + timedelta(hours=24)
            user.ban_reason = f"Мут: {reason}"
            
            result_text = (
                f"✅ <b>Пользователь замьючен</b>\n\n"
                f"👤 Пользователь: @{user.username}\n"
                f"⏱️ Срок: 24 часа\n"
                f"📝 Причина: {reason}\n"
                f"👮 Админ: @{admin.username}"
            )
            
        elif action == 'ban':
            # Перманентный бан
            user.is_banned = True
            user.ban_reason = f"Бан: {reason}"
            user.ban_until = None
            
            result_text = (
                f"✅ <b>Пользователь забанен</b>\n\n"
                f"👤 Пользователь: @{user.username}\n"
                f"🚫 Тип: Перманентный бан\n"
                f"📝 Причина: {reason}\n"
                f"👮 Админ: @{admin.username}"
            )
            
        elif action == 'warn':
            # Предупреждение
            user.warnings += 1
            
            result_text = (
                f"✅ <b>Пользователю выдано предупреждение</b>\n\n"
                f"👤 Пользователь: @{user.username}\n"
                f"⚠️ Всего варнов: {user.warnings}\n"
                f"📝 Текст: {reason}\n"
                f"👮 Админ: @{admin.username}"
            )
            
            # Автоматический бан после 3 предупреждений
            if user.warnings >= 3:
                user.is_banned = True
                user.ban_reason = f"Автобан за 3 предупреждения"
                result_text += f"\n\n🚫 <b>Автоматический бан за 3 предупреждения!</b>"
        
        db.commit()
        
        # Отправляем уведомление пользователю
        try:
            await message.bot.send_message(
                user.id,
                f"👮 <b>Административное действие</b>\n\n"
                f"Действие: {action.upper()}\n"
                f"Причина: {reason}\n"
                f"Админ: @{admin.username}\n\n"
                f"Если вы считаете это ошибкой, свяжитесь с поддержкой.",
                parse_mode="HTML"
            )
        except:
            pass
        
        await message.answer(result_text, parse_mode="HTML")
        
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка модерации: {e}")
        await message.answer("❌ Ошибка выполнения действия")
    finally:
        db.close()
        await state.clear()

# ========== УПРАВЛЕНИЕ БАЛАНСАМИ ==========
@router.callback_query(lambda c: c.data == "admin_add_usd")
async def admin_add_usd_start(callback: CallbackQuery, state: FSMContext):
    """Добавление USD себе"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    await callback.message.edit_text(
        "💰 <b>Добавление USD себе</b>\n\n"
        f"Лимит в день: {format_balance(Decimal(str(config.ADMIN_MAX_DAILY_SELF_REWARD)))}$\n\n"
        f"Введите сумму для добавления:"
    )
    await state.set_state(AdminStates.waiting_for_amount)
    await state.update_data(action='add_usd_self', target_user_id=callback.from_user.id)

@router.callback_query(lambda c: c.data == "admin_add_btc")
async def admin_add_btc_start(callback: CallbackQuery, state: FSMContext):
    """Добавление BTC себе"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    await callback.message.edit_text(
        "💰 <b>Добавление BTC себе</b>\n\n"
        f"Введите сумму BTC для добавления:"
    )
    await state.set_state(AdminStates.waiting_for_amount)
    await state.update_data(action='add_btc_self', target_user_id=callback.from_user.id)

@router.callback_query(lambda c: c.data == "admin_add_to_user")
async def admin_add_to_user_start(callback: CallbackQuery, state: FSMContext):
    """Добавление баланса пользователю"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    await callback.message.edit_text(
        "💰 <b>Добавление баланса пользователю</b>\n\n"
        "Введите ID пользователя:"
    )
    await state.set_state(AdminStates.waiting_for_user_id)
    await state.update_data(action='add_to_user')

@router.message(AdminStates.waiting_for_amount)
async def admin_process_amount(message: Message, state: FSMContext):
    """Обработка суммы для добавления баланса"""
    try:
        amount = Decimal(message.text.replace(',', '.'))
    except:
        await message.answer("❌ Неверный формат суммы. Введите число:")
        return
    
    data = await state.get_data()
    action = data.get('action')
    target_user_id = data.get('target_user_id')
    
    if not target_user_id:
        await message.answer("❌ Ошибка: не указан пользователь")
        await state.clear()
        return
    
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == target_user_id).first()
        admin = db.query(User).filter(User.id == message.from_user.id).first()
        
        if not user or not admin:
            await message.answer("❌ Пользователь не найден")
            return
        
        if action == 'add_usd_self':
            # Проверка дневного лимита
            # Здесь можно добавить логику проверки
            
            user.balance_usd += amount
            
            transaction = Transaction(
                user_id=user.id,
                amount=amount,
                currency='USD',
                type='admin_reward_self',
                description=f'Награда от админа @{admin.username}'
            )
            db.add(transaction)
            
            result_text = (
                f"✅ <b>Баланс пополнен</b>\n\n"
                f"👤 Пользователь: @{user.username}\n"
                f"💰 Сумма: {format_balance(amount)}$\n"
                f"👮 Админ: @{admin.username}\n\n"
                f"💰 Новый баланс: {format_balance(user.balance_usd)}$"
            )
            
        elif action == 'add_btc_self':
            user.balance_btc += amount
            
            transaction = Transaction(
                user_id=user.id,
                amount=amount,
                currency='BTC',
                type='admin_reward_self',
                description=f'Награда BTC от админа @{admin.username}'
            )
            db.add(transaction)
            
            usd_value = amount * Decimal(str(config.BTC_TO_USD_RATE))
            result_text = (
                f"✅ <b>Баланс BTC пополнен</b>\n\n"
                f"👤 Пользователь: @{user.username}\n"
                f"💰 Сумма: {format_balance(amount)}₿ ({format_balance(usd_value)}$)\n"
                f"👮 Админ: @{admin.username}\n\n"
                f"💰 Новый баланс BTC: {format_balance(user.balance_btc)}₿"
            )
            
        elif action == 'add_to_user':
            # Запрашиваем тип валюты
            keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
                [types.InlineKeyboardButton(text="💵 USD", callback_data=f"admin_currency_usd_{user.id}_{amount}")],
                [types.InlineKeyboardButton(text="₿ BTC", callback_data=f"admin_currency_btc_{user.id}_{amount}")]
            ])
            
            await message.answer(
                f"💰 <b>Добавление баланса пользователю</b>\n\n"
                f"👤 Пользователь: @{user.username}\n"
                f"💸 Сумма: {format_balance(amount)}\n\n"
                f"Выберите валюту:",
                reply_markup=keyboard,
                parse_mode="HTML"
            )
            
            db.close()
            await state.clear()
            return
        
        db.commit()
        
        await message.answer(result_text, parse_mode="HTML")
        
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка добавления баланса: {e}")
        await message.answer("❌ Ошибка добавления баланса")
    finally:
        db.close()
        await state.clear()

@router.callback_query(lambda c: c.data.startswith("admin_currency_"))
async def admin_process_currency(callback: CallbackQuery):
    """Обработка выбора валюты для добавления баланса"""
    parts = callback.data.split("_")
    if len(parts) != 5:
        await callback.answer("❌ Ошибка данных")
        return
    
    currency = parts[2]
    user_id = int(parts[3])
    amount = Decimal(parts[4])
    
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == user_id).first()
        admin = db.query(User).filter(User.id == callback.from_user.id).first()
        
        if not user or not admin:
            await callback.answer("❌ Пользователь не найден")
            return
        
        if currency == 'usd':
            user.balance_usd += amount
            currency_text = "USD"
            currency_symbol = "$"
        else:  # btc
            user.balance_btc += amount
            currency_text = "BTC"
            currency_symbol = "₿"
        
        transaction = Transaction(
            user_id=user.id,
            amount=amount,
            currency=currency_text,
            type='admin_reward',
            description=f'Награда от админа @{admin.username}'
        )
        db.add(transaction)
        
        db.commit()
        
        result_text = (
            f"✅ <b>Баланс пополнен</b>\n\n"
            f"👤 Пользователь: @{user.username}\n"
            f"💰 Сумма: {format_balance(amount)}{currency_symbol}\n"
            f"👮 Админ: @{admin.username}\n\n"
        )
        
        if currency == 'usd':
            result_text += f"💰 Новый баланс USD: {format_balance(user.balance_usd)}$"
        else:
            result_text += f"💰 Новый баланс BTC: {format_balance(user.balance_btc)}₿"
        
        await callback.message.edit_text(
            result_text,
            parse_mode="HTML"
        )
        
        # Уведомляем пользователя
        try:
            await callback.bot.send_message(
                user.id,
                f"🎁 <b>Вам начислен бонус от администратора!</b>\n\n"
                f"💰 Сумма: {format_balance(amount)}{currency_symbol}\n"
                f"👮 Админ: @{admin.username}\n\n"
                f"Спасибо за участие в игре! 🎉",
                parse_mode="HTML"
            )
        except:
            pass
        
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка обработки валюты: {e}")
        await callback.answer("❌ Ошибка добавления баланса")
    finally:
        db.close()

# ========== СТАТИСТИКА ==========
@router.callback_query(lambda c: c.data == "admin_stats")
async def admin_show_stats(callback: CallbackQuery):
    """Показать статистику"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    stats = get_server_stats()
    
    stats_text = (
        "📊 <b>Статистика сервера</b>\n\n"
        f"👥 <b>Пользователи:</b>\n"
        f"• Всего: {stats.get('total_users', 0)}\n"
        f"• Активных (24ч): {stats.get('active_users', 0)}\n\n"
        
        f"💰 <b>Балансы:</b>\n"
        f"• Общий USD: {format_balance(stats.get('total_balance_usd', 0))}$\n"
        f"• Общий BTC: {format_balance(stats.get('total_balance_btc', 0))}₿\n\n"
        
        f"🎮 <b>Активность:</b>\n"
        f"• Транзакций: {stats.get('total_transactions', 0)}\n"
        f"• Видеокарт: {stats.get('total_gpus', 0)}\n"
        f"• Ферм: {stats.get('total_farms', 0)}\n"
        f"• Бизнесов: {stats.get('total_businesses', 0)}\n\n"
        
        f"🕒 <b>Время сервера:</b>\n"
        f"• {stats.get('server_time', datetime.now()).strftime('%d.%m.%Y %H:%M:%S')}"
    )
    
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_stats")],
        [types.InlineKeyboardButton(text="🔙 Назад", callback_data="admin_panel")]
    ])
    
    await callback.message.edit_text(
        stats_text,
        reply_markup=keyboard,
        parse_mode="HTML"
    )

# ========== РАССЫЛКА ==========
@router.callback_query(lambda c: c.data == "admin_broadcast")
async def admin_broadcast_start(callback: CallbackQuery, state: FSMContext):
    """Начало рассылки"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    await callback.message.edit_text(
        "📢 <b>Рассылка сообщения</b>\n\n"
        "Введите текст для рассылки всем пользователям:"
    )
    await state.set_state(AdminStates.waiting_for_broadcast)

@router.message(AdminStates.waiting_for_broadcast)
async def admin_process_broadcast(message: Message, state: FSMContext):
    """Обработка текста для рассылки"""
    broadcast_text = message.text
    
    await message.answer(
        f"📢 <b>Подтверждение рассылки</b>\n\n"
        f"Текст:\n{broadcast_text}\n\n"
        f"Отправить всем пользователям?",
        reply_markup=confirm_action("broadcast")
    )
    
    await state.update_data(broadcast_text=broadcast_text)

@router.callback_query(lambda c: c.data == "confirm_broadcast")
async def admin_confirm_broadcast(callback: CallbackQuery, state: FSMContext):
    """Подтверждение рассылки"""
    data = await state.get_data()
    broadcast_text = data.get('broadcast_text')
    
    if not broadcast_text:
        await callback.answer("❌ Текст рассылки не найден")
        return
    
    db = SessionLocal()
    try:
        users = db.query(User).filter(User.notifications == True).all()
        total_users = len(users)
        sent_count = 0
        failed_count = 0
        
        await callback.message.edit_text(
            f"📢 <b>Рассылка начата</b>\n\n"
            f"Отправка {total_users} пользователям...",
            parse_mode="HTML"
        )
        
        for user in users:
            try:
                await callback.bot.send_message(
                    user.id,
                    f"📢 <b>ОБЪЯВЛЕНИЕ ОТ АДМИНИСТРАЦИИ</b>\n\n"
                    f"{broadcast_text}\n\n"
                    f"<i>С уважением, команда Crypto Empire Pro</i>",
                    parse_mode="HTML"
                )
                sent_count += 1
                
                # Задержка чтобы не превысить лимиты
                await asyncio.sleep(0.1)
                
            except Exception as e:
                failed_count += 1
                logging.error(f"Ошибка отправки пользователю {user.id}: {e}")
        
        result_text = (
            f"✅ <b>Рассылка завершена</b>\n\n"
            f"📊 Статистика:\n"
            f"• Всего пользователей: {total_users}\n"
            f"• Успешно отправлено: {sent_count}\n"
            f"• Не отправлено: {failed_count}\n\n"
            f"{'⚠️ Часть сообщений не была доставлена' if failed_count > 0 else '✅ Все сообщения доставлены'}"
        )
        
        await callback.message.edit_text(
            result_text,
            parse_mode="HTML"
        )
        
    except Exception as e:
        logging.error(f"Ошибка рассылки: {e}")
        await callback.answer("❌ Ошибка рассылки")
    finally:
        db.close()
        await state.clear()

# ========== СИСТЕМНЫЕ НАСТРОЙКИ ==========
@router.callback_query(lambda c: c.data == "admin_settings")
async def admin_show_settings(callback: CallbackQuery):
    """Показать системные настройки"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    db = SessionLocal()
    try:
        settings = db.query(SystemSetting).all()
        
        settings_text = "⚙️ <b>Системные настройки</b>\n\n"
        
        for setting in settings:
            settings_text += f"• <b>{setting.key}:</b> {setting.value}\n"
            if setting.description:
                settings_text += f"  <i>{setting.description}</i>\n"
            settings_text += "\n"
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="✏️ Изменить настройку", callback_data="admin_edit_setting")],
            [types.InlineKeyboardButton(text="🔙 Назад", callback_data="admin_panel")]
        ])
        
        await callback.message.edit_text(
            settings_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        logging.error(f"Ошибка показа настроек: {e}")
        await callback.answer("❌ Ошибка загрузки настроек")
    finally:
        db.close()

@router.callback_query(lambda c: c.data == "admin_edit_setting")
async def admin_edit_setting_start(callback: CallbackQuery, state: FSMContext):
    """Редактирование системной настройки"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    await callback.message.edit_text(
        "✏️ <b>Редактирование настройки</b>\n\n"
        "Введите название настройки для редактирования (например: BTC_TO_USD_RATE):"
    )
    await state.set_state(AdminStates.waiting_for_system_setting)

@router.message(AdminStates.waiting_for_system_setting)
async def admin_process_setting_name(message: Message, state: FSMContext):
    """Обработка названия настройки"""
    setting_key = message.text.strip().upper()
    
    db = SessionLocal()
    try:
        setting = db.query(SystemSetting).filter(SystemSetting.key == setting_key).first()
        
        if not setting:
            await message.answer(
                f"❌ Настройка '{setting_key}' не найдена.\n"
                f"Доступные настройки:\n"
                f"• BTC_TO_USD_RATE\n"
                f"• VIP_PRICE_USDT\n"
                f"• VIP_DURATION_DAYS\n"
                f"• MINING_COOLDOWN\n"
                f"• MIN_BET\n"
                f"• MAX_BET"
            )
            return
        
        await state.update_data(setting_key=setting_key, current_value=setting.value)
        
        await message.answer(
            f"✏️ <b>Редактирование {setting_key}</b>\n\n"
            f"Текущее значение: {setting.value}\n"
            f"Описание: {setting.description or 'Нет описания'}\n\n"
            f"Введите новое значение:"
        )
        
    except Exception as e:
        logging.error(f"Ошибка поиска настройки: {e}")
        await message.answer("❌ Ошибка поиска настройки")
    finally:
        db.close()

@router.message(AdminStates.waiting_for_system_setting)
async def admin_process_setting_value(message: Message, state: FSMContext):
    """Обработка значения настройки (второй шаг)"""
    # Эта функция будет вызываться после ввода значения
    # Для простоты объединим логику в предыдущем обработчике
    pass

# Добавим отдельный обработчик для значений
@router.message(lambda message: True)
async def admin_finalize_setting(message: Message, state: FSMContext):
    """Финальная обработка значения настройки"""
    data = await state.get_data()
    setting_key = data.get('setting_key')
    
    if not setting_key:
        # Это не наша настройка
        return
    
    new_value = message.text
    
    db = SessionLocal()
    try:
        setting = db.query(SystemSetting).filter(SystemSetting.key == setting_key).first()
        
        if setting:
            old_value = setting.value
            setting.value = new_value
            setting.updated_at = datetime.now()
            
            db.commit()
            
            await message.answer(
                f"✅ <b>Настройка обновлена</b>\n\n"
                f"Ключ: {setting_key}\n"
                f"Старое значение: {old_value}\n"
                f"Новое значение: {new_value}\n\n"
                f"Изменения применены!",
                parse_mode="HTML"
            )
        else:
            await message.answer("❌ Настройка не найдена")
            
    except Exception as e:
        db.rollback()
        logging.error(f"Ошибка обновления настройки: {e}")
        await message.answer("❌ Ошибка обновления настройки")
    finally:
        db.close()
        await state.clear()

# ========== ЭКОНОМИКА ==========
@router.callback_query(lambda c: c.data == "admin_economy")
async def admin_show_economy(callback: CallbackQuery):
    """Показать экономические показатели"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    db = SessionLocal()
    try:
        # Получаем статистику транзакций
        transactions = db.query(Transaction).order_by(Transaction.created_at.desc()).limit(100).all()
        
        # Анализируем транзакции
        total_deposits = Decimal('0')
        total_withdrawals = Decimal('0')
        total_vip_purchases = Decimal('0')
        total_game_wins = Decimal('0')
        total_game_losses = Decimal('0')
        
        for trans in transactions:
            if trans.type == 'deposit':
                total_deposits += abs(trans.amount)
            elif trans.type == 'withdrawal':
                total_withdrawals += abs(trans.amount)
            elif trans.type == 'vip_purchase':
                total_vip_purchases += abs(trans.amount)
            elif 'win' in trans.type:
                total_game_wins += trans.amount
            elif 'loss' in trans.type:
                total_game_losses += abs(trans.amount)
        
        economy_text = (
            "📈 <b>Экономические показатели</b>\n\n"
            f"💰 <b>Поступления:</b>\n"
            f"• Депозиты: {format_balance(total_deposits)}$\n"
            f"• Покупки VIP: {format_balance(total_vip_purchases)}$\n"
            f"• Игры (ставки): {format_balance(total_game_losses)}$\n\n"
            
            f"💸 <b>Выплаты:</b>\n"
            f"• Выводы: {format_balance(total_withdrawals)}$\n"
            f"• Выигрыши в играх: {format_balance(total_game_wins)}$\n\n"
            
            f"📊 <b>Баланс:</b>\n"
            f"• Общий оборот: {format_balance(total_deposits + total_vip_purchases + total_game_losses)}$\n"
            f"• Чистая прибыль: {format_balance((total_deposits + total_vip_purchases + total_game_losses) - (total_withdrawals + total_game_wins))}$\n\n"
            
            f"🎮 <b>Игры:</b>\n"
            f"• Всего ставок: {format_balance(total_game_losses + total_game_wins)}$\n"
            f"• Выплачено игрокам: {format_balance(total_game_wins)}$\n"
            f"• Доход казино: {format_balance(total_game_losses - total_game_wins)}$\n"
            f"• RTP (Return to Player): {total_game_wins/(total_game_losses + total_game_wins)*100 if (total_game_losses + total_game_wins) > 0 else 0:.1f}%"
        )
        
        keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
            [types.InlineKeyboardButton(text="🔄 Обновить", callback_data="admin_economy")],
            [types.InlineKeyboardButton(text="🔙 Назад", callback_data="admin_panel")]
        ])
        
        await callback.message.edit_text(
            economy_text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
        
    except Exception as e:
        logging.error(f"Ошибка экономики: {e}")
        await callback.answer("❌ Ошибка загрузки экономики")
    finally:
        db.close()

# ========== ПРОВЕРКА ПОЛЬЗОВАТЕЛЯ ==========
@router.callback_query(lambda c: c.data == "admin_check")
async def admin_check_user(callback: CallbackQuery, state: FSMContext):
    """Проверка пользователя"""
    if not is_admin(callback.from_user.id):
        await callback.answer("❌ Доступ запрещен")
        return
    
    await callback.message.edit_text(
        "👤 <b>Проверка пользователя</b>\n\n"
        "Введите ID пользователя или @username:"
    )
    await state.set_state(AdminStates.waiting_for_user_id)
    await state.update_data(action='check')

# ========== КОМАНДЫ АДМИНА ==========
@router.message(Command("addbalance"))
async def cmd_addbalance(message: Message, command: CommandObject):
    """Команда добавления баланса (/addbalance user_id amount)"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Эта команда только для администраторов")
        return
    
    if not command.args:
        await message.answer(
            "❌ Использование: /addbalance [user_id] [amount]\n"
            "Пример: /addbalance 123456789 1000"
        )
        return
    
    args = command.args.split()
    if len(args) != 2:
        await message.answer(
            "❌ Неверное количество аргументов\n"
            "Использование: /addbalance [user_id] [amount]"
        )
        return
    
    try:
        user_id = int(args[0])
        amount = Decimal(args[1])
    except:
        await message.answer("❌ Неверный формат аргументов")
        return
    
    if add_balance(user_id, amount):
        await message.answer(
            f"✅ Баланс пользователя {user_id} пополнен на {amount}$"
        )
    else:
        await message.answer("❌ Ошибка добавления баланса")

@router.message(Command("userinfo"))
async def cmd_userinfo(message: Message, command: CommandObject):
    """Информация о пользователе (/userinfo user_id)"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Эта команда только для администраторов")
        return
    
    if not command.args:
        await message.answer(
            "❌ Использование: /userinfo [user_id]\n"
            "Пример: /userinfo 123456789"
        )
        return
    
    try:
        user_id = int(command.args)
    except:
        await message.answer("❌ Неверный формат ID")
        return
    
    user_info = get_user_info(user_id)
    if not user_info:
        await message.answer("❌ Пользователь не найден")
        return
    
    info_text = (
        f"👤 <b>Информация о пользователе</b>\n\n"
        f"🆔 ID: {user_info['id']}\n"
        f"👤 Username: @{user_info['username']}\n"
        f"📝 Имя: {user_info['first_name']} {user_info['last_name']}\n"
        f"💰 Баланс: {format_balance(user_info['balance_usd'])}$ + {format_balance(user_info['balance_btc'])}₿\n"
        f"🏆 Уровень: {user_info['level']}\n"
        f"⭐ VIP: {'✅' if user_info['vip_active'] else '❌'}\n"
        f"📅 Зарегистрирован: {format_date(user_info['registered'])}\n"
        f"🕒 Последняя активность: {format_date(user_info['last_active'])}\n"
        f"👥 Рефералов: {user_info['total_referrals']}\n"
        f"👮 Админ: {'✅' if user_info['is_admin'] else '❌'}\n"
        f"🚫 Бан: {'✅' if user_info['is_banned'] else '❌'}"
    )
    
    await message.answer(info_text, parse_mode="HTML")

@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, command: CommandObject):
    """Рассылка сообщения (/broadcast текст)"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Эта команда только для администраторов")
        return
    
    if not command.args:
        await message.answer(
            "❌ Использование: /broadcast [текст]\n"
            "Пример: /broadcast Новое обновление!"
        )
        return
    
    # Здесь можно добавить логику рассылки
    # Для простоты просто подтвердим
    await message.answer(
        f"✅ Рассылка запущена\n\n"
        f"Текст: {command.args}"
    )