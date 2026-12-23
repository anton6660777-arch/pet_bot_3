import asyncio
import os
import random
import re
import urllib.parse
import aiohttp
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

TOKEN = os.getenv("TOKEN") or os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

async def ask_free_ai(word: str, make_verse: bool = False) -> str | None:
    if make_verse:
        prompt = (
            f"Сочини одно яркое, смешное и ритмичное четверостишие на русском языке, "
            f"используя слово или фамилию «{word}» в рифму. Напиши только 4 строчки стиха без лишних слов."
        )
    else:
        prompt = (
            f"Подбери 15 точных и красивых рифм на русском языке к слову или фамилии «{word}». "
            f"Учитывай правильное ударение. Выдай только список слов через запятую, без нумерации и пояснений."
        )

    encoded_prompt = urllib.parse.quote(prompt)
    sub = "text."
    domain = "pollinations.ai/"
    models = ["openai", "mistral", "llama"]

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    async with aiohttp.ClientSession() as session:
        for model in models:
            seed = random.randint(1, 999999)
            url = f"https://{sub}{domain}{encoded_prompt}?model={model}&seed={seed}"
            try:
                async with session.get(url, headers=headers, timeout=20) as resp:
                    if resp.status == 200:
                        text = (await resp.text()).strip()
                        if text and len(text) > 5 and "error" not in text.lower()[:30]:
                            return text
            except Exception as e:
                print(f"Ошибка AI ({model}): {e}")
            await asyncio.sleep(1)

    return None

def local_backup_verse(word: str) -> str:
    templates = [
        f"Пусть в жизни ждёт большой успех,\nЗвучит повсюду звонкий смех,\nИ слово главное — «{word}»,\nВедёт уверенно вперёд!",
        f"Когда в душе горит огонь,\nТы за мечтой своей погонь,\nНе зря звучит в стихах «{word}» —\nТебя победа точно ждёт!",
        f"Сквозь ветер, звёзды и рассвет,\nСвой оставляя яркий след,\nМы громко скажем слово «{word}»,\nВедь впереди нас чудо ждёт!",
    ]
    return random.choice(templates)

def verse_keyboard(word: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✨ Сочинить четверостишие", callback_data=f"verse_{word[:25]}")]]
    )

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "🧠 <b>Нейро-Рифмоплёт AI запущен!</b>\n\n"
        "Отправь мне <b>любое слово, глагол или фамилию</b> — нейросеть подберёт точные рифмы с учётом ударения и сочинит стих!",
        parse_mode="HTML",
    )

@dp.message(F.text)
async def handle_word(message: types.Message):
    words = message.text.strip().split()
    if len(words) > 2:
        await message.answer("☝️ Напиши <b>одно слово или фамилию</b>, чтобы я подобрал рифмы.", parse_mode="HTML")
        return

    raw_word = " ".join(words)
    clean = re.sub(r"[^а-яА-ЯёЁ\s-]", "", raw_word).strip()
    if len(clean) < 2:
        await message.answer("✍️ Введи слово на русском языке.")
        return

    wait_msg = await message.answer(f"🧠 Нейросеть подбирает рифмы к <b>«{raw_word}»</b>...", parse_mode="HTML")
    answer = await ask_free_ai(clean, make_verse=False)

    if not answer:
        await wait_msg.edit_text(
            f"⚠️ Нейросеть сейчас не ответила на слово <b>«{raw_word}»</b>. Попробуй отправить ещё раз через пару секунд!",
            parse_mode="HTML",
        )
        return

    await wait_msg.edit_text(
        f"🎯 <b>Рифмы к «{raw_word}»:</b>\n\n{answer}",
        reply_markup=verse_keyboard(clean),
        parse_mode="HTML",
    )

@dp.callback_query(F.data.startswith("verse_"))
async def handle_verse(callback: types.CallbackQuery):
    word = callback.data.split("_", 1)[1]
    await callback.answer("Нейросеть сочиняет стих...")
    wait_msg = await callback.message.answer(f"✍️ Сочиняю стих со словом <b>«{word}»</b>...", parse_mode="HTML")

    verse = await ask_free_ai(word, make_verse=True)
    if not verse:
        verse = local_backup_verse(word)

    await wait_msg.edit_text(
        f"📜 <b>Стих со словом «{word}»:</b>\n\n<i>{verse}</i>",
        parse_mode="HTML",
    )

async def setup_profile():
    await bot.set_my_short_description("🧠 Нейро-Рифмоплёт AI — точные рифмы и стихи к любым словам и фамилиям!")

async def main():
    if not TOKEN:
        raise ValueError("Не задана переменная окружения TOKEN или BOT_TOKEN!")
    await setup_profile()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())


