from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import random
import asyncio
from datetime import datetime, timedelta

from database import SessionLocal, User
from keyboards import games_menu, dice_game_menu, roulette_menu
from bot_config import config

router = Router()

class GameStates(StatesGroup):
    """Состояния для игр"""
    waiting_bet = State()
    playing = State()

# --- СЛОТЫ ---
@router.callback_query(F.data == "game_slots")
async def slots_game(callback: CallbackQuery):
    """Игра в слоты"""
    await callback.message.edit_text(
        "🎰 <b>Игровые автоматы</b>\n\n"
        "Введите сумму ставки (от {config.MIN_BET} до {config.MAX_BET}):",
        reply_markup=None
    )

# --- РУЛЕТКА ---
@router.callback_query(F.data == "game_roulette")
async def roulette_game(callback: CallbackQuery):
    """Игра в рулетку"""
    await callback.message.edit_text(
        "🎯 <b>Рулетка</b>\n\n"
        "Ставка: 100\n"
        "Выберите цвет или число:",
        reply_markup=roulette_menu(100)
    )

@router.callback_query(F.data.startswith("roulette_"))
async def roulette_bet(callback: CallbackQuery):
    """Ставка в рулетке"""
    action = callback.data
    
    if action == "roulette_spin":
        # Крутим рулетку
        number = random.randint(0, 36)
        color = "green" if number == 0 else ("red" if number % 2 == 1 else "black")
        
        # Определяем выигрыш
        bet_type = "unknown"
        multiplier = 0
        
        if hasattr(callback, 'bet_type'):
            if callback.bet_type == "red" and color == "red":
                multiplier = 2
            elif callback.bet_type == "black" and color == "black":
                multiplier = 2
            elif callback.bet_type == "green" and color == "green":
                multiplier = 14
            elif str(callback.bet_number) == str(number):
                multiplier = 36
        
        if multiplier > 0:
            win_amount = callback.bet_amount * multiplier
            await callback.message.answer(
                f"🎯 <b>Рулетка</b>\n\n"
                f"🎲 Выпало: {number} ({color})\n"
                f"💰 Ставка: {callback.bet_amount}\n"
                f"🎉 Вы выиграли: {win_amount}!\n"
                f"📈 Множитель: x{multiplier}"
            )
        else:
            await callback.message.answer(
                f"🎯 <b>Рулетка</b>\n\n"
                f"🎲 Выпало: {number} ({color})\n"
                f"💰 Ставка: {callback.bet_amount}\n"
                f"😢 Вы проиграли"
            )
    
    elif action in ["roulette_red", "roulette_black", "roulette_green"]:
        color = action.split("_")[1]
        await callback.answer(f"Ставка на {color}", show_alert=True)
        
    elif action.startswith("roulette_"):
        try:
            number = int(action.split("_")[1])
            await callback.answer(f"Ставка на число {number}", show_alert=True)
        except:
            pass

# --- КОСТИ ---
@router.callback_query(F.data == "game_dice")
async def dice_game(callback: CallbackQuery):
    """Игра в кости"""
    await callback.message.edit_text(
        "🎲 <b>Игра в кости</b>\n\n"
        "Ставка: 100\n"
        "Бросьте кости и попытайтесь выиграть!",
        reply_markup=dice_game_menu(100)
    )

@router.callback_query(F.data == "dice_roll")
async def dice_roll(callback: CallbackQuery):
    """Бросок костей"""
    dice1 = random.randint(1, 6)
    dice2 = random.randint(1, 6)
    total = dice1 + dice2
    
    # Определяем выигрыш
    if total == 7:
        multiplier = 4
    elif total in [2, 12]:
        multiplier = 10
    elif total % 2 == 0:
        multiplier = 2
    else:
        multiplier = 0
    
    bet_amount = 100  # Это должно быть из состояния или базы
    
    if multiplier > 0:
        win_amount = bet_amount * multiplier
        result_text = f"🎉 Выигрыш: {win_amount} (x{multiplier})"
    else:
        win_amount = 0
        result_text = "😢 Проигрыш"
    
    dice_emojis = {
        1: "⚀", 2: "⚁", 3: "⚂", 
        4: "⚃", 5: "⚄", 6: "⚅"
    }
    
    await callback.message.answer(
        f"🎲 <b>Игра в кости</b>\n\n"
        f"🎲 Кости: {dice_emojis[dice1]} + {dice_emojis[dice2]} = {total}\n"
        f"💰 Ставка: {bet_amount}\n"
        f"{result_text}"
    )

# --- КЕЙСЫ ---
@router.callback_query(F.data == "game_cases")
async def cases_game(callback: CallbackQuery):
    """Игра в кейсы"""
    cases = [
        {"name": "💰 Бронзовый кейс", "price": 100, "multiplier": (0.1, 2)},
        {"name": "💎 Серебряный кейс", "price": 500, "multiplier": (0.5, 5)},
        {"name": "👑 Золотой кейс", "price": 1000, "multiplier": (1, 10)},
        {"name": "🚀 Алмазный кейс", "price": 5000, "multiplier": (5, 50)},
    ]
    
    text = "🎮 <b>Кейсы</b>\n\n"
    for i, case in enumerate(cases, 1):
        text += f"{i}. {case['name']} - {case['price']} USD\n"
    
    text += "\nВыберите кейс (введите номер):"
    
    await callback.message.edit_text(text, reply_markup=None)

# --- БЛЕКДЖЕК ---
@router.callback_query(F.data == "game_blackjack")
async def blackjack_game(callback: CallbackQuery):
    """Игра в блекджек"""
    await callback.message.edit_text(
        "♠️ <b>Блекджек</b>\n\n"
        "Введите сумму ставки:",
        reply_markup=None
    )

# --- ЛОТЕРЕЯ ---
@router.callback_query(F.data == "game_lottery")
async def lottery_game(callback: CallbackQuery):
    """Лотерея"""
    ticket_price = 50
    jackpot = 10000
    
    await callback.message.edit_text(
        f"📊 <b>Лотерея</b>\n\n"
        f"🎫 Цена билета: {ticket_price} USD\n"
        f"💰 Джекпот: {jackpot} USD\n"
        f"⏰ Розыгрыш: каждые 24 часа\n\n"
        f"Купить билет?",
        reply_markup=None
    )

# --- ТУРНИРЫ ---
@router.callback_query(F.data == "game_tournaments")
async def tournaments_game(callback: CallbackQuery):
    """Турниры"""
    tournaments = [
        {"name": "⚔️ Ежедневный турнир", "prize": 1000, "players": 50},
        {"name": "🏆 Недельный турнир", "prize": 5000, "players": 200},
        {"name": "👑 Месячный турнир", "prize": 25000, "players": 1000},
    ]
    
    text = "🏆 <b>Турниры</b>\n\n"
    for tournament in tournaments:
        text += f"• {tournament['name']}\n"
        text += f"  Приз: {tournament['prize']} USD\n"
        text += f"  Игроков: {tournament['players']}/?\n\n"
    
    await callback.message.edit_text(text, reply_markup=None)

# --- СТАВКИ НА СПОРТ ---
@router.callback_query(F.data == "game_bets")
async def sports_bets(callback: CallbackQuery):
    """Ставки на спорт"""
    events = [
        {"teams": "⚽ Реал Мадрид - Барселона", "odds": {"1": 2.5, "X": 3.2, "2": 2.8}},
        {"teams": "🏀 LA Lakers - Golden State", "odds": {"1": 1.8, "2": 2.0}},
        {"teams": "🎾 Надаль - Джокович", "odds": {"1": 2.2, "2": 1.7}},
    ]
    
    text = "📈 <b>Ставки на спорт</b>\n\n"
    for i, event in enumerate(events, 1):
        text += f"{i}. {event['teams']}\n"
        for outcome, odd in event['odds'].items():
            text += f"   {outcome}: {odd}\n"
        text += "\n"
    
    await callback.message.edit_text(text, reply_markup=None)