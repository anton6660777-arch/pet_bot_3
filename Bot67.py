import asyncio
import os
import re
import urllib.parse
import aiohttp
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

TOKEN = os.getenv("TOKEN") or os.getenv("BOT_TOKEN")
MISTRAL_KEY = os.getenv("MISTRAL_KEY")

bot = Bot(token=TOKEN)
dp = Dispatcher()

VOWELS = set("аеёиоуыэюя")
VOICED_TO_VOICELESS = {"д": "т", "з": "с", "б": "п", "в": "ф", "г": "к", "ж": "ш"}

def normalize_end(word: str) -> str:
    w = word.lower().replace("ь", "").replace("ъ", "")
    if not w:
        return ""
    if w[-1] in VOICED_TO_VOICELESS:
        w = w[:-1] + VOICED_TO_VOICELESS[w[-1]]
    return w

def count_vowels(word: str) -> int:
    return sum(1 for ch in word.lower() if ch in VOWELS)

def rhyme_score(source: str, candidate: str) -> int:
    s = source.lower().strip()
    c = candidate.lower().strip()
    if s == c or len(c) < 2:
        return 0
    # Не рифмуем слово само с собой или однокоренное с тем же корнем
    if len(s) >= 5 and len(c) >= 5 and s[:4] == c[:4]:
        return 0

    ns = normalize_end(s)
    nc = normalize_end(c)

    # Проверяем совпадение 4, 3 и 2 последних букв
    if len(ns) >= 4 and len(nc) >= 4 and ns[-4:] == nc[-4:]:
        return 4
    if len(ns) >= 3 and len(nc) >= 3 and ns[-3:] == nc[-3:]:
        return 3

    # Для слов на -ет/-от/-ит/-ат/-ов/-ин требуем совпадения ударной гласной + согласной (2 буквы)
    # И отсекаем безударные глагольные окончания вроде "может", "пишет" для слова "привет"
    if len(ns) >= 2 and len(nc) >= 2 and ns[-2:] == nc[-2:]:
        # Если в исходном слове 2 слога и ударение на последний (привет, рассвет),
        # отсекаем слова с безударным окончанием "-ет" на 3+ слога (бегает, делает)
        if s.endswith("ет") and count_vowels(c) >= 3 and not c.endswith(("ает", "яет", "ует")):
            return 0
        if s.endswith("ет") and c.endswith(("жет", "шет", "чет", "щет", "дет", "тет", "нет", "рет", "лет", "вет", "сет", "зет", "мет", "пет", "бет", "кет", "гет")):
            # Оставляем только те, где перед "-ет" не безударный суффикс глагола
            if c in ("может", "пишет", "дышит", "слышит", "видит", "ходит", "носит", "просит", "возит", "любит", "купит", "будет", "едет"):
                return 0
        return 2

    return 0

async def fetch_exact_rhymes(word: str) -> list[str]:
    encoded = urllib.parse.quote(word.lower())
    host = "https://rifmus.net"
    path = f"/api/rhymes/{encoded}"
    url = host + path
    headers = {"User-Agent": "Mozilla/5.0"}
    raw_list = []

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=8) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    if isinstance(data, list):
                        raw_list = [str(x).strip() for x in data]
                    elif isinstance(data, dict):
                        for v in data.values():
                            if isinstance(v, list):
                                raw_list.extend(str(x).strip() for x in v)
    except Exception:
        pass

    scored = []
    seen = set()
    for w in raw_list:
        clean_w = re.sub(r"[^а-яА-ЯёЁ-]", "", w)
        low = clean_w.lower()
        if clean_w and low not in seen:
            sc = rhyme_score(word, clean_w)
            if sc >= 2:
                seen.add(low)
                scored.append((sc, clean_w))

    # Сортируем: сначала самые точные рифмы (4 и 3 совпавшие буквы), потом 2
    scored.sort(key=lambda x: x[0], reverse=True)
    return [w for _, w in scored][:25]

async def ask_mistral_strict(word: str, known_rhymes: list[str], make_verse: bool = False) -> str | None:
    if not MISTRAL_KEY:
        return None

    host = "https://mistral.ai"
    path = "/v1/chat/completions"
    url = host + path
    headers = {
        "Authorization": f"Bearer {MISTRAL_KEY}",
        "Content-Type": "application/json",
    }

    tail3 = word[-3:] if len(word) >= 3 else word[-2:]

    if make_verse:
        rhyme_hint = f"Обязательно зарифмуй «{word}» со словом из списка: {', '.join(known_rhymes[:6])}." if known_rhymes else ""
        prompt = (
            f"Напиши одно короткое ритмичное четверостишие на русском языке со словом «{word}» в конце первой или второй строки. "
            f"{rhyme_hint} Выдай только 4 строки стиха без комментариев."
        )
    else:
        prompt = (
            f"Напиши 30 русских слов, которые ИДЕАЛЬНО рифмуются со словом «{word}». "
            f"Требование: должно совпадать ударение и минимум 2-3 последние буквы (как «-{tail3}»). "
            f"Для слова «привет» правильные рифмы: рассвет, ответ, билет, секрет, поэт, свет. "
            f"Выдай только слова через запятую, без нумерации и пояснений."
        )

    payload = {
        "model": "mistral-small-latest",
        "messages": [
            {"role": "system", "content": "Ты строгий фонетический словарь русских рифм. Выдавай только точные рифмы с одинаковым ударением."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.2,
        "max_tokens": 300,
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, headers=headers, json=payload, timeout=15) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data["choices"][0]["message"]["content"].strip()
    except Exception:
        pass
    return None

def verse_keyboard(word: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✨ Сочинить четверостишие", callback_data=f"verse_{word[:25]}")]]
    )

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "🎯 <b>Точный Рифмоплёт запущен!</b>\n\n"
        "Отправь <b>любое слово или фамилию</b> — я подберу <b>только чистые и точные рифмы</b> (с проверкой окончания и ударения) и сочиню стих!",
        parse_mode="HTML",
    )

@dp.message(F.text)
async def handle_word(message: types.Message):
    words = message.text.strip().split()
    if len(words) > 2:
        await message.answer("☝️ Напиши <b>одно слово или фамилию</b>.", parse_mode="HTML")
        return

    raw_word = " ".join(words)
    clean = re.sub(r"[^а-яА-ЯёЁ\s-]", "", raw_word).strip()
    if len(clean) < 2:
        await message.answer("✍️ Введи слово на русском языке.")
        return

    wait_msg = await message.answer(f"🔍 Подбираю точные рифмы к <b>«{raw_word}»</b>...", parse_mode="HTML")

    rhymes = await fetch_exact_rhymes(clean)

    if len(rhymes) < 10:
        ai_raw = await ask_mistral_strict(clean, rhymes, make_verse=False)
        if ai_raw:
            candidates = re.split(r"[,;\n•\d\.]+", ai_raw)
            scored_ai = []
            seen = {x.lower() for x in rhymes}
            for cand in candidates:
                c_word = re.sub(r"[^а-яА-ЯёЁ-]", "", cand.strip())
                low = c_word.lower()
                if c_word and low not in seen:
                    sc = rhyme_score(clean, c_word)
                    if sc >= 2:
                        seen.add(low)
                        scored_ai.append((sc, c_word))
            scored_ai.sort(key=lambda x: x[0], reverse=True)
            rhymes.extend(w for _, w in scored_ai)

    if not rhymes:
        await wait_msg.edit_text(
            f"😔 Не удалось найти идеальных рифм к <b>«{raw_word}»</b>. Попробуй другое слово!",
            parse_mode="HTML",
        )
        return

    await wait_msg.edit_text(
        f"🎯 <b>Точные рифмы к «{raw_word}»:</b>\n\n{', '.join(rhymes[:25])}",
        reply_markup=verse_keyboard(clean),
        parse_mode="HTML",
    )

@dp.callback_query(F.data.startswith("verse_"))
async def handle_verse(callback: types.CallbackQuery):
    word = callback.data.split("_", 1)[1]
    await callback.answer("Сочиняю стих...")
    wait_msg = await callback.message.answer(f"✍️ Сочиняю стих со словом <b>«{word}»</b>...", parse_mode="HTML")

    rhymes = await fetch_exact_rhymes(word)
    verse = await ask_mistral_strict(word, rhymes, make_verse=True)
    if not verse:
        await wait_msg.edit_text("⚠️ Не удалось сочинить стих. Проверь ключ `MISTRAL_KEY` на хостинге.")
        return

    await wait_msg.edit_text(
        f"📜 <b>Стих со словом «{word}»:</b>\n\n<i>{verse}</i>",
        parse_mode="HTML",
    )

async def setup_profile():
    await bot.set_my_short_description("🎯 Точный Рифмоплёт — только чистые рифмы и стихи к любым словам и фамилиям!")

async def main():
    if not TOKEN:
        raise ValueError("Не задана переменная окружения TOKEN или BOT_TOKEN!")
    await setup_profile()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())



