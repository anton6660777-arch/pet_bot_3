import asyncio
import os
import re
import urllib.parse
import aiohttp
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart

TOKEN = os.getenv("TOKEN") or os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()


async def fetch_rhymes(word: str) -> list[str]:
    clean_word = re.sub(r"[^а-яА-ЯёЁ-]", "", word.strip().lower())
    if not clean_word:
        return []

    encoded = urllib.parse.quote(clean_word)
    url = f"https://rifmus.net{encoded}"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    if isinstance(data, list):
                        return [str(item) for item in data if item != clean_word][:30]
                    if isinstance(data, dict):
                        rhymes = []
                        for val in data.values():
                            if isinstance(val, list):
                                rhymes.extend(str(w) for w in val if w != clean_word)
                        return rhymes[:30]
    except Exception:
        pass

    return []


def fallback_rhymes(word: str) -> list[str]:
    ending = word[-2:] if len(word) >= 2 else word
    templates = {
        "ть": ["мечтать", "летать", "искать", "сиять", "бежать", "понимать"],
        "ой": ["герой", "покой", "прибой", "звездной", "родной", "мечтой"],
        "ам": ["мечтам", "ветрам", "годам", "словам", "небесам", "следам"],
        "ок": ["венок", "клинок", "прыжок", "итог", "песок", "глоток"],
        "ка": ["река", "рука", "тоска", "облака", "строка", "издалека"],
        "ет": ["рассвет", "привет", "ответ", "секрет", "поэт", "билет"],
        "он": ["закон", "перрон", "дракон", "сезон", "огнём", "небосклон"],
    }
    return [w for w in templates.get(ending, []) if w != word]


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "✍️ <b>Бот-рифмоплёт запущен!</b>\n\n"
        "Просто напиши мне <b>любое слово</b> на русском языке, и я подберу к нему красивые рифмы.\n\n"
        "<i>Например: мечта, дракон, скорость, огонь</i>",
        parse_mode="HTML",
    )


@dp.message(F.text)
async def find_rhyme_handler(message: types.Message):
    text = message.text.strip()
    words = text.split()

    if len(words) > 1:
        await message.answer("☝️ Напиши <b>одно слово</b>, чтобы я подобрал точную рифму.", parse_mode="HTML")
        return

    word = re.sub(r"[^а-яА-ЯёЁ-]", "", words[0].lower())
    if len(word) < 2:
        await message.answer("✍️ Введи слово минимум из двух русских букв.")
        return

    wait_msg = await message.answer(f"🔍 Ищу рифмы к слову <b>«{word}»</b>...", parse_mode="HTML")
    rhymes = await fetch_rhymes(word)

    if not rhymes:
        rhymes = fallback_rhymes(word)

    if not rhymes:
        await wait_msg.edit_text(
            f"😔 К слову <b>«{word}»</b> не удалось найти точных рифм. Попробуй другое слово или форму!",
            parse_mode="HTML",
        )
        return

    formatted = ", ".join(rhymes[:25])
    await wait_msg.edit_text(
        f"🎯 <b>Рифмы к слову «{word}»:</b>\n\n"
        f"{formatted}",
        parse_mode="HTML",
    )


async def main():
    if not TOKEN:
        raise ValueError("Не задана переменная окружения TOKEN или BOT_TOKEN!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
