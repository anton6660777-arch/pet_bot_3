import asyncio
import random
from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, BotCommand

TOKEN = "9115983422:AAGq7_FN52Cvl9-yk7nYlvKnpR9y99bmn48"

bot = Bot(token=TOKEN)
dp = Dispatcher()

# База питомцев игроков (в памяти)
pets = {}

# Главное меню с кнопками
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🐾 Мой питомец"), KeyboardButton(text="💰 Кликать (+монеты)")],
        [KeyboardButton(text="🍔 Покормить (15💰)"), KeyboardButton(text="🎾 Поиграть (10💰)")],
        [KeyboardButton(text="😴 Уложить спать"), KeyboardButton(text="⬆️ Прокачать клик")],
    ],
    resize_keyboard=True
)

def get_pet_status(pet):
    # Подбираем эмодзи в зависимости от уровня питомца
    if pet["level"] < 3:
        stage = "🥚 Яйцо" if pet["level"] == 1 else "🐣 Малыш"
    elif pet["level"] < 6:
        stage = "🐱 Подросток"
    elif pet["level"] < 10:
        stage = "🦁 Взрослый зверь"
    else:
        stage = "🐉 Легендарный дракон"

    # Полоски прогресса
    hunger_bar = "🟩" * (pet["hunger"] // 20) + "⬜" * (5 - pet["hunger"] // 20)
    mood_bar = "🟨" * (pet["mood"] // 20) + "⬜" * (5 - pet["mood"] // 20)
    energy_bar = "🟦" * (pet["energy"] // 20) + "⬜" * (5 - pet["energy"] // 20)

    upgrade_cost = pet["click_power"] * 50

    return (
        f"🐾 **ПИТОМЕЦ: {pet['name']}** ({stage})\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"⭐ Уровень: **{pet['level']}** (Опыт: {pet['xp']}/{pet['level'] * 100})\n"
        f"💰 Монеты: **{pet['coins']}** (За клик: +{pet['click_power']})\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🍔 Сытость: {hunger_bar} {pet['hunger']}%\n"
        f"🎾 Настроение: {mood_bar} {pet['mood']}%\n"
        f"⚡ Энергия: {energy_bar} {pet['energy']}%\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"💡 _Цена улучшения клика: {upgrade_cost}💰_"
    )

def check_level_up(pet):
    needed_xp = pet["level"] * 100
    if pet["xp"] >= needed_xp:
        pet["xp"] -= needed_xp
        pet["level"] += 1
        pet["coins"] += pet["level"] * 25
        return f"\n\n🎉 **УРОВЕНЬ ПОВЫШЕН!** Теперь у питомца **{pet['level']} уровень**! Бонус: +{pet['level'] * 25}💰"
    return ""

@dp.message(CommandStart())
async def cmd_start(message: Message):
    user_id = message.from_user.id
    if not pets.get(user_id):
        pets[user_id] = None
        await message.answer(
            "🥚 **Тебе досталось загадочное яйцо!**\n"
            "━━━━━━━━━━━━━━━━━━━━\n"
            "Напиши в чат **имя для твоего будущего питомца** (например: *Барсик*, *Рекс* или *Дракоша*):",
            parse_mode="Markdown"
        )
    else:
        await message.answer(get_pet_status(pets[user_id]), parse_mode="Markdown", reply_markup=main_kb)


@dp.message(F.text == "🐾 Мой питомец")
async def show_pet(message: Message):
    pet = pets.get(message.from_user.id)
    if not pet:
        await cmd_start(message)
        return
    await message.answer(get_pet_status(pet), parse_mode="Markdown", reply_markup=main_kb)

@dp.message(F.text == "💰 Кликать (+монеты)")
async def click_coins(message: Message):
    pet = pets.get(message.from_user.id)
    if not pet:
        await cmd_start(message)
        return

    if pet["energy"] < 5:
        await message.answer("😴 Питомец слишком устал и хочет спать! Нажми **«😴 Уложить спать»**.", parse_mode="Markdown")
        return

    earned = pet["click_power"]
    # Шанс на крит-удар x3!
    bonus_text = ""
    if random.randint(1, 10) == 1:
        earned *= 3
        bonus_text = " 🔥 **УДАЧА x3!**"

    pet["coins"] += earned
    pet["xp"] += 10
    pet["energy"] = max(0, pet["energy"] - 5)
    pet["hunger"] = max(0, pet["hunger"] - 4)

    lvl_msg = check_level_up(pet)
    await message.answer(
        f"💰 +{earned} монет!{bonus_text}\n"
        f"Баланс: **{pet['coins']}💰** | Энергия: **{pet['energy']}%**{lvl_msg}",
        parse_mode="Markdown",
        reply_markup=main_kb
    )

@dp.message(F.text == "🍔 Покормить (15💰)")
async def feed_pet(message: Message):
    pet = pets.get(message.from_user.id)
    if not pet:
        await cmd_start(message)
        return

    if pet["coins"] < 15:
        await message.answer("❌ Не хватает монет! Нужно **15💰**. Покликай немного!", parse_mode="Markdown")
        return

    if pet["hunger"] >= 100:
        await message.answer(f"😋 **{pet['name']}** уже полностью сыт и больше не хочет есть!", parse_mode="Markdown")
        return

    pet["coins"] -= 15
    pet["hunger"] = min(100, pet["hunger"] + 35)
    pet["xp"] += 20
    lvl_msg = check_level_up(pet)

    await message.answer(
        f"🍔 Ням-ням! **{pet['name']}** вкусно поел.\n"
        f"Сытость: **{pet['hunger']}%** | Осталось монет: **{pet['coins']}💰**{lvl_msg}",
        parse_mode="Markdown",
        reply_markup=main_kb
    )

@dp.message(F.text == "🎾 Поиграть (10💰)")
async def play_pet(message: Message):
    pet = pets.get(message.from_user.id)
    if not pet:
        await cmd_start(message)
        return

    if pet["coins"] < 10:
        await message.answer("❌ Не хватает монет на новую игрушку! Нужно **10💰**.", parse_mode="Markdown")
        return

    if pet["energy"] < 15:
        await message.answer("😴 У питомца нет сил играть — сначала уложи его спать!", parse_mode="Markdown")
        return

    pet["coins"] -= 10
    pet["mood"] = min(100, pet["mood"] + 35)
    pet["energy"] = max(0, pet["energy"] - 15)
    pet["xp"] += 25
    lvl_msg = check_level_up(pet)

    await message.answer(
        f"🎾 Вы весело поиграли с **{pet['name']}**!\n"
        f"Настроение: **{pet['mood']}%** | Энергия: **{pet['energy']}%**{lvl_msg}",
        parse_mode="Markdown",
        reply_markup=main_kb
    )

@dp.message(F.text == "😴 Уложить спать")
async def sleep_pet(message: Message):
    pet = pets.get(message.from_user.id)
    if not pet:
        await cmd_start(message)
        return

    pet["energy"] = 100
    pet["mood"] = min(100, pet["mood"] + 10)
    await message.answer(
        f"💤 **{pet['name']}** сладко выспался и полностью восстановил силы!\n"
        f"Энергия: **100%** ⚡",
        parse_mode="Markdown",
        reply_markup=main_kb
    )

@dp.message(F.text == "⬆️ Прокачать клик")
async def upgrade_click(message: Message):
    pet = pets.get(message.from_user.id)
    if not pet:
        await cmd_start(message)
        return

    cost = pet["click_power"] * 50
    if pet["coins"] < cost:
        await message.answer(
            f"❌ Для улучшения клика нужно **{cost}💰** (у тебя сейчас **{pet['coins']}💰**).",
            parse_mode="Markdown"
        )
        return

    pet["coins"] -= cost
    pet["click_power"] += 2
    pet["xp"] += 40
    lvl_msg = check_level_up(pet)

    await message.answer(
        f"🚀 **Прокачка успешна!**\n"
        f"Теперь каждый клик приносит **+{pet['click_power']}💰**!{lvl_msg}",
        parse_mode="Markdown",
        reply_markup=main_kb
    )

@dp.message()
async def create_pet_name(message: Message):
    user_id = message.from_user.id
    if user_id in pets and pets[user_id] is None:
        pet_name = message.text.strip()[:20]
        pets[user_id] = {
            "name": pet_name,
            "level": 1,
            "xp": 0,
            "coins": 30,
            "click_power": 5,
            "hunger": 80,
            "mood": 80,
            "energy": 100
        }
        await message.answer(
            f"🎉 Поздравляю! Твоего питомца зовут **{pet_name}**!\n"
            f"Заботься о нём, зарабатывай монеты и прокачивай уровень:\n\n"
            + get_pet_status(pets[user_id]),
            parse_mode="Markdown",
            reply_markup=main_kb
        )

async def main():
    await bot.set_my_commands([
        BotCommand(command="start", description="🐾 Открыть питомца")
    ])
    print("Бот-тамагочи запущен!", flush=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
