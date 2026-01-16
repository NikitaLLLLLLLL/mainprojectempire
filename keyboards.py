from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

# --- ГЛАВНОЕ МЕНЮ ---
def main_menu(is_vip: bool = False) -> ReplyKeyboardMarkup:
    """Главное меню бота"""
    builder = ReplyKeyboardBuilder()
    
    # Основные функции
    builder.row(KeyboardButton(text="💰 Баланс"), KeyboardButton(text="⚙️ Профиль"))
    builder.row(KeyboardButton(text="⛏️ Майнинг"), KeyboardButton(text="🎰 Игры"))
    builder.row(KeyboardButton(text="🏢 Бизнесы"), KeyboardButton(text="🔄 Обмен"))
    
    # VIP функции (если пользователь VIP)
    if is_vip:
        builder.row(KeyboardButton(text="👑 VIP Зона"), KeyboardButton(text="🚀 Буст"))
    
    builder.row(KeyboardButton(text="💎 Магазин"), KeyboardButton(text="📊 Топы"))
    builder.row(KeyboardButton(text="🎁 Бонус"), KeyboardButton(text="🆘 Помощь"))
    
    return builder.as_markup(resize_keyboard=True)

# --- МЕНЮ ИГР ---
def games_menu() -> InlineKeyboardMarkup:
    """Меню игр"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="🎰 Слоты", callback_data="game_slots"),
        InlineKeyboardButton(text="🎯 Рулетка", callback_data="game_roulette")
    )
    builder.row(
        InlineKeyboardButton(text="🎮 Кейсы", callback_data="game_cases"),
        InlineKeyboardButton(text="♠️ Блекджек", callback_data="game_blackjack")
    )
    builder.row(
        InlineKeyboardButton(text="🎲 Кости", callback_data="game_dice"),
        InlineKeyboardButton(text="📊 Лотерея", callback_data="game_lottery")
    )
    builder.row(
        InlineKeyboardButton(text="🏆 Турниры", callback_data="game_tournaments"),
        InlineKeyboardButton(text="📈 Ставки", callback_data="game_bets")
    )
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    
    return builder.as_markup()

# --- МАЙНИНГ МЕНЮ ---
def mining_menu() -> InlineKeyboardMarkup:
    """Меню майнинга"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="⛏️ Майнить", callback_data="mine_now"),
        InlineKeyboardButton(text="🛒 Купить ферму", callback_data="buy_farm")
    )
    builder.row(
        InlineKeyboardButton(text="⚡ Улучшить", callback_data="upgrade_farm"),
        InlineKeyboardButton(text="📊 Мои фермы", callback_data="my_farms")
    )
    builder.row(
        InlineKeyboardButton(text="🤖 Авто-майнинг", callback_data="auto_mining"),
        InlineKeyboardButton(text="🎁 Бонус за майнинг", callback_data="mining_bonus")
    )
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    
    return builder.as_markup()

# --- МАГАЗИН ---
def shop_menu() -> InlineKeyboardMarkup:
    """Меню магазина"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="👑 VIP", callback_data="shop_vip"),
        InlineKeyboardButton(text="⛏️ Фермы", callback_data="shop_farms")
    )
    builder.row(
        InlineKeyboardButton(text="🎮 Игровые предметы", callback_data="shop_items"),
        InlineKeyboardButton(text="🚀 Бусты", callback_data="shop_boosts")
    )
    builder.row(
        InlineKeyboardButton(text="💎 Премиум", callback_data="shop_premium"),
        InlineKeyboardButton(text="🎁 Пакеты", callback_data="shop_packs")
    )
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    
    return builder.as_markup()

# --- МЕНЮ ОПЛАТЫ ---
def payment_menu(amount: float = 3.0) -> InlineKeyboardMarkup:
    """Меню оплаты для VIP"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text=f"💳 Купить VIP ({amount} USDT)", callback_data=f"buy_vip_{amount}"),
    )
    builder.row(
        InlineKeyboardButton(text="💎 Продлить VIP", callback_data="renew_vip"),
        InlineKeyboardButton(text="🎁 Подарить VIP", callback_data="gift_vip")
    )
    builder.row(
        InlineKeyboardButton(text="💰 Пополнить баланс", callback_data="deposit"),
        InlineKeyboardButton(text="💸 Вывести", callback_data="withdraw")
    )
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    
    return builder.as_markup()

# --- ИГРА В КОСТИ ---
def dice_game_menu(bet: int = 100) -> InlineKeyboardMarkup:
    """Меню для игры в кости"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="🎲 Бросить кости", callback_data="dice_roll"),
        InlineKeyboardButton(text="⚡ x2", callback_data=f"dice_bet_{bet*2}")
    )
    builder.row(
        InlineKeyboardButton(text="📈 Увеличить ставку", callback_data="dice_increase"),
        InlineKeyboardButton(text="📉 Уменьшить ставку", callback_data="dice_decrease")
    )
    builder.row(
        InlineKeyboardButton(text="🎯 Ставка на чет", callback_data="dice_even"),
        InlineKeyboardButton(text="🎯 Ставка на нечет", callback_data="dice_odd")
    )
    builder.button(text="🔙 В меню игр", callback_data="back_to_games")
    
    return builder.as_markup()

# --- ИГРА В РУЛЕТКУ ---
def roulette_menu(bet: int = 100) -> InlineKeyboardMarkup:
    """Меню для рулетки"""
    builder = InlineKeyboardBuilder()
    
    # Цвета
    builder.row(
        InlineKeyboardButton(text="🔴 Красное", callback_data="roulette_red"),
        InlineKeyboardButton(text="⚫ Черное", callback_data="roulette_black"),
        InlineKeyboardButton(text="🟢 Зеленое", callback_data="roulette_green")
    )
    
    # Числа
    numbers_row1 = [InlineKeyboardButton(text=str(i), callback_data=f"roulette_{i}") for i in range(1, 7)]
    numbers_row2 = [InlineKeyboardButton(text=str(i), callback_data=f"roulette_{i}") for i in range(7, 13)]
    numbers_row3 = [InlineKeyboardButton(text=str(i), callback_data=f"roulette_{i}") for i in range(13, 19)]
    
    for row in [numbers_row1, numbers_row2, numbers_row3]:
        builder.row(*row)
    
    # Управление ставкой
    builder.row(
        InlineKeyboardButton(text="📈 +100", callback_data="roulette_inc_100"),
        InlineKeyboardButton(text=f"💰 {bet}", callback_data="roulette_show_bet"),
        InlineKeyboardButton(text="📉 -100", callback_data="roulette_dec_100")
    )
    
    builder.row(
        InlineKeyboardButton(text="🎯 Крутить!", callback_data="roulette_spin"),
        InlineKeyboardButton(text="🎲 Быстрая игра", callback_data="roulette_quick")
    )
    
    builder.button(text="🔙 В меню игр", callback_data="back_to_games")
    
    return builder.as_markup()

# --- ПОДТВЕРЖДЕНИЕ ОПЛАТЫ ---
def confirm_payment_menu(invoice_id: int) -> InlineKeyboardMarkup:
    """Клавиатура подтверждения оплаты"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="✅ Я оплатил", callback_data=f"check_payment_{invoice_id}"),
        InlineKeyboardButton(text="🔗 Открыть ссылку", url="https://t.me/CryptoBot?start=pay")  # Пример URL
    )
    builder.button(text="❌ Отмена", callback_data="cancel_payment")
    
    return builder.as_markup()

# --- АДМИН ПАНЕЛЬ ---
def admin_menu() -> InlineKeyboardMarkup:
    """Меню администратора"""
    builder = InlineKeyboardBuilder()
    
    builder.row(
        InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats"),
        InlineKeyboardButton(text="👥 Пользователи", callback_data="admin_users")
    )
    builder.row(
        InlineKeyboardButton(text="💸 Выплаты", callback_data="admin_payouts"),
        InlineKeyboardButton(text="⚙️ Настройки", callback_data="admin_settings")
    )
    builder.row(
        InlineKeyboardButton(text="📢 Рассылка", callback_data="admin_broadcast"),
        InlineKeyboardButton(text="🔧 Тех. работы", callback_data="admin_maintenance")
    )
    builder.row(
        InlineKeyboardButton(text="🎁 Выдать бонус", callback_data="admin_give_bonus"),
        InlineKeyboardButton(text="🚫 Забанить", callback_data="admin_ban")
    )
    builder.button(text="🔙 В главное меню", callback_data="back_to_main")
    
    return builder.as_markup()

# --- МЕНЮ БИЗНЕСОВ ---
def business_menu() -> InlineKeyboardMarkup:
    """Меню бизнесов"""
    builder = InlineKeyboardBuilder()
    
    businesses = [
        ("🏪 Магазин", "business_shop"),
        ("🏭 Фабрика", "business_factory"),
        ("🏨 Отель", "business_hotel"),
        ("🏦 Банк", "business_bank"),
        ("🛢️ Нефтяная вышка", "business_oil"),
        ("⚡ Электростанция", "business_power"),
        ("🌐 IT Компания", "business_it"),
        ("🚀 Космическая компания", "business_space"),
    ]
    
    for i in range(0, len(businesses), 2):
        if i + 1 < len(businesses):
            builder.row(
                InlineKeyboardButton(text=businesses[i][0], callback_data=businesses[i][1]),
                InlineKeyboardButton(text=businesses[i+1][0], callback_data=businesses[i+1][1])
            )
        else:
            builder.row(InlineKeyboardButton(text=businesses[i][0], callback_data=businesses[i][1]))
    
    builder.button(text="📊 Мои бизнесы", callback_data="my_businesses")
    builder.button(text="💼 Управление", callback_data="manage_businesses")
    builder.button(text="🔙 Назад", callback_data="back_to_main")
    
    return builder.as_markup()