import asyncio
import os
import random
import re
import aiohttp
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

TOKEN = os.getenv("TOKEN") or os.getenv("BOT_TOKEN")
MISTRAL_KEY = os.getenv("MISTRAL_KEY")

bot = Bot(token=TOKEN)
dp = Dispatcher()

async def ask_mistral(word: str, make_verse: bool = False) -> tuple[str | None, str]:
    if not MISTRAL_KEY:
        return None, "Не задана переменная MISTRAL_KEY на хостинге!"

    url = "https://mistral.ai"
    headers = {
        "Authorization": f"Bearer {MISTRAL_KEY}",
        "Content-Type": "application/json",
    }

    if make_verse:
        prompt = (
            f"Сочини одно яркое, смешное и ритмичное четверостишие на русском языке, "
            f"используя слово или фамилию «{word}» в рифму. Выдай только 4 строчки стиха без заголовков и пояснений."
        )
    else:
        prompt = (
            f"Ты профессиональный русский поэт. Подбери 15–20 точных и красивых рифм на русском языке "
            f"к слову или фамилии «{word}». Обязательно учитывай правильное ударение! "
            f"Выдай только список рифм через запятую, без нумерации, точек и лишних слов."
        )

    payload = {
        "model": "mistral-small-latest",
        "messages": [
            {"role": "system", "content": "Ты талантливый русский поэт. Отвечай строго на русском языке, кратко и грамотно."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.7,
        "max_tokens": 300,
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload, timeout=20) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data["choices"][0]["message"]["content"].strip(), ""
                err_text = await resp.text()
                return None, f"Ошибка API ({resp.status}): {err_text[:100]}"
    except Exception as e:
        return None, f"Ошибка сети: {e}"

def verse_keyboard(word: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✨ Сочинить четверостишие", callback_data=f"verse_{word[:25]}")]]
    )

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "🧠 <b>Нейро-Рифмоплёт (Mistral AI) запущен!</b>\n\n"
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
    answer, err = await ask_mistral(clean, make_verse=False)

    if not answer:
        await wait_msg.edit_text(
            f"⚠️ <b>Не удалось получить ответ:</b>\n<code>{err}</code>",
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

    verse, err = await ask_mistral(word, make_verse=True)
    if not verse:
        await wait_msg.edit_text(f"⚠️ <b>Ошибка при создании стиха:</b>\n<code>{err}</code>", parse_mode="HTML")
        return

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


