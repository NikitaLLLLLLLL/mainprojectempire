from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import SessionLocal, User, Invoice
from keyboards import payment_menu, confirm_payment_menu
from bot_config import config
import crypto_payment
from datetime import datetime, timedelta

router = Router()

class PaymentStates(StatesGroup):
    """Состояния для оплаты"""
    waiting_amount = State()
    waiting_confirmation = State()

@router.message(Command("deposit"))
async def deposit_command(message: Message):
    """Команда пополнения баланса"""
    await message.answer(
        "💳 <b>Пополнение баланса</b>\n\n"
        "Выберите способ оплаты:",
        reply_markup=payment_menu()
    )

@router.callback_query(F.data == "deposit")
async def deposit_callback(callback: CallbackQuery, state: FSMContext):
    """Пополнение баланса"""
    await callback.message.edit_text(
        "💰 <b>Пополнение баланса</b>\n\n"
        "Введите сумму в USDT, которую хотите пополнить (минимум 1 USDT):"
    )
    await state.set_state(PaymentStates.waiting_amount)

@router.message(PaymentStates.waiting_amount)
async def process_amount(message: Message, state: FSMContext):
    """Обработка введенной суммы"""
    try:
        amount = float(message.text)
        
        if amount < 1:
            await message.answer("❌ Минимальная сумма пополнения: 1 USDT")
            return
            
        if amount > 10000:
            await message.answer("❌ Максимальная сумма пополнения: 10,000 USDT")
            return
        
        # Создаем счет
        invoice_data = await crypto_payment.crypto_payment.create_invoice(
            amount=amount,
            currency="USDT",
            description=f"Пополнение баланса для пользователя {message.from_user.id}"
        )
        
        if not invoice_data:
            await message.answer("❌ Ошибка при создании счета. Попробуйте позже.")
            await state.clear()
            return
        
        # Сохраняем в базу
        db = SessionLocal()
        try:
            invoice = Invoice(
                user_id=message.from_user.id,
                invoice_id=invoice_data["invoice_id"],
                amount=amount,
                currency=invoice_data["currency"],
                status="active",
                created_at=datetime.now(),
                pay_url=invoice_data["pay_url"]
            )
            db.add(invoice)
            db.commit()
            
            await message.answer(
                f"📄 <b>Счет #{invoice_data['invoice_id']} создан</b>\n\n"
                f"💸 Сумма: {amount} USDT\n"
                f"🕒 Счет действителен 15 минут\n\n"
                f"<b>Инструкция:</b>\n"
                f"1. Нажмите кнопку ниже\n"
                f"2. Оплатите счет\n"
                f"3. Нажмите 'Я оплатил'\n\n"
                f"После оплаты баланс пополнится автоматически.",
                reply_markup=confirm_payment_menu(invoice_data["invoice_id"])
            )
            
        finally:
            db.close()
            
        await state.clear()
        
    except ValueError:
        await message.answer("❌ Пожалуйста, введите корректную сумму (например: 10.5)")

@router.callback_query(F.data.startswith("buy_vip_"))
async def buy_vip(callback: CallbackQuery):
    """Покупка VIP"""
    amount = float(callback.data.split("_")[-1])
    
    # Создаем счет для VIP
    invoice_data = await crypto_payment.crypto_payment.create_invoice(
        amount=amount,
        currency="USDT",
        description=f"Покупка VIP на {config.VIP_DURATION_DAYS} дней для пользователя {callback.from_user.id}"
    )
    
    if not invoice_data:
        await callback.answer("❌ Ошибка при создании счета", show_alert=True)
        return
    
    # Сохраняем в базу
    db = SessionLocal()
    try:
        invoice = Invoice(
            user_id=callback.from_user.id,
            invoice_id=invoice_data["invoice_id"],
            amount=amount,
            currency=invoice_data["currency"],
            status="active",
            created_at=datetime.now(),
            pay_url=invoice_data["pay_url"],
            product_type="vip"
        )
        db.add(invoice)
        db.commit()
        
        await callback.message.edit_text(
            f"👑 <b>Покупка VIP</b>\n\n"
            f"💎 Вы покупаете VIP статус на {config.VIP_DURATION_DAYS} дней\n"
            f"💰 Сумма: {amount} USDT\n"
            f"📅 Срок: {config.VIP_DURATION_DAYS} дней\n\n"
            f"<b>Преимущества VIP:</b>\n"
            f"• Нет комиссии на вывод\n"
            f"• x{config.VIP_BUSINESS_MULTIPLIER} доход от бизнесов\n"
            f"• Авто-майнинг\n"
            f"• Эксклюзивные игры\n\n"
            f"<b>Инструкция:</b>\n"
            f"1. Нажмите кнопку ниже\n"
            f"2. Оплатите счет\n"
            f"3. Нажмите 'Я оплатил'",
            reply_markup=confirm_payment_menu(invoice_data["invoice_id"])
        )
        
    finally:
        db.close()

@router.callback_query(F.data.startswith("check_payment_"))
async def check_payment(callback: CallbackQuery):
    """Проверка оплаты счета"""
    invoice_id = int(callback.data.split("_")[-1])
    
    db = SessionLocal()
    try:
        invoice = db.query(Invoice).filter(
            Invoice.invoice_id == invoice_id,
            Invoice.user_id == callback.from_user.id
        ).first()
        
        if not invoice:
            await callback.answer("❌ Счет не найден", show_alert=True)
            return
        
        if invoice.status == "paid":
            await callback.answer("✅ Этот счет уже оплачен", show_alert=True)
            return
        
        # Проверяем статус через API
        invoice_data = await crypto_payment.crypto_payment.check_invoice(invoice_id)
        
        if not invoice_data:
            await callback.answer("❌ Ошибка проверки счета", show_alert=True)
            return
        
        if invoice_data["status"] == "paid":
            # Обновляем статус
            invoice.status = "paid"
            invoice.paid_at = datetime.now()
            
            # Начисляем средства или активируем VIP
            user = db.query(User).filter(User.id == callback.from_user.id).first()
            
            if invoice.product_type == "vip":
                # Активируем VIP
                user.is_vip = True
                user.vip_until = datetime.now() + timedelta(days=config.VIP_DURATION_DAYS)
                await callback.message.answer(
                    f"🎉 <b>VIP активирован!</b>\n\n"
                    f"👑 Теперь вы VIP на {config.VIP_DURATION_DAYS} дней!\n"
                    f"💎 До: {user.vip_until.strftime('%d.%m.%Y %H:%M')}\n\n"
                    f"<b>Ваши преимущества:</b>\n"
                    f"• Нет комиссии на вывод\n"
                    f"• x{config.VIP_BUSINESS_MULTIPLIER} доход от бизнесов\n"
                    f"• Авто-майнинг\n"
                    f"• Эксклюзивные игры"
                )
            else:
                # Пополняем баланс
                user.balance_usd += invoice.amount * config.BTC_TO_USD_RATE
                await callback.message.answer(
                    f"✅ <b>Баланс пополнен!</b>\n\n"
                    f"💸 Сумма: {invoice.amount} USDT\n"
                    f"💰 Зачислено: ${invoice.amount * config.BTC_TO_USD_RATE:,.2f}\n"
                    f"📈 Новый баланс: ${user.balance_usd:,.2f}"
                )
            
            db.commit()
            await callback.answer("✅ Оплата подтверждена! Награда начислена.", show_alert=True)
            
            # Удаляем клавиатуру
            await callback.message.edit_reply_markup(reply_markup=None)
            
        elif invoice_data["status"] == "active":
            await callback.answer("⏳ Счет еще не оплачен", show_alert=True)
        else:
            await callback.answer("❌ Счет истек", show_alert=True)
            
    finally:
        db.close()

@router.callback_query(F.data == "cancel_payment")
async def cancel_payment(callback: CallbackQuery):
    """Отмена оплаты"""
    await callback.message.edit_text(
        "❌ <b>Оплата отменена</b>\n\n"
        "Вы можете создать новый счет в любое время.",
        reply_markup=payment_menu()
    )