import asyncio
import os
import re
import aiohttp
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

TOKEN = os.getenv("TOKEN") or os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

async def ask_free_ai(word: str, make_verse: bool = False) -> str | None:
    url = "https://pollinations.ai"
    headers = {"Content-Type": "application/json"}

    if make_verse:
        prompt = (
            f"Сочини одно яркое, ритмичное четверостишие на русском языке, "
            f"используя слово или фамилию «{word}» в рифму. Выдай только сам стих без пояснений и заголовков."
        )
    else:
        prompt = (
            f"Ты профессиональный русский поэт. Подбери 15–20 точных и красивых рифм на русском языке "
            f"к слову или фамилии «{word}». Обязательно учитывай правильное ударение и звучание! "
            f"Выдай только список рифм через запятую, без нумерации, точек и лишних слов."
        )

    payload = {
        "model": "openai",
        "messages": [
            {"role": "system", "content": "Ты талантливый русский поэт. Отвечай строго на русском языке, кратко и по делу."},
            {"role": "user", "content": prompt},
        ],
        "seed": 42,
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload, timeout=20) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data["choices"][0]["message"]["content"].strip()
    except Exception:
        pass
    return None

def fallback_rhyme(word: str) -> str:
    tail = word[-2:] if len(word) >= 2 else word
    samples = {
        "ов": "снов, врагов, лесов, ветров, готов, слов, берегов",
        "ай": "край, рай, мечтай, встреча́й, самурай, трамвай",
        "ей": "огней, сильней, друзей, соловей, ручей, идей",
        "ой": "герой, покой, прибой, родной, мечтой, золотой",
        "те": "мечтайте, летайте, играйте, не скучайте, побеждайте",
    }
    return samples.get(tail, "мечта, высота, красота, свет, рассвет, поэт, герой")

def verse_keyboard(word: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✨ Сочинить четверостишие", callback_data=f"verse_{word[:25]}")]]
    )

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "🧠 <b>Нейро-Рифмоплёт AI запущен!</b>\n\n"
        "Отправь мне <b>любое слово, глагол или фамилию</b> — нейросеть подберёт точные рифмы с учётом ударения и сможет сочинить стих!",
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
        answer = fallback_rhyme(clean.lower())

    await wait_msg.edit_text(
        f"🎯 <b>Рифмы к «{raw_word}»:</b>\n\n{answer}",
        reply_markup=verse_keyboard(clean),
        parse_mode="HTML",
    )

@dp.callback_query(F.data.startswith("verse_"))
async def handle_verse(callback: types.CallbackQuery):
    word = callback.data.split("_", 1)[1]
    await callback.answer("Нейросеть сочиняет стих...")
    verse = await ask_free_ai(word, make_verse=True)
    if not verse:
        await callback.message.answer("⚠️ Нейросеть сейчас перегружена, попробуй нажать кнопку ещё раз через пару секунд.")
        return
    await callback.message.answer(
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




