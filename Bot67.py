import asyncio
import html
import os
import random
import re
import aiohttp
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

TOKEN = os.getenv("TOKEN") or os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

DICT_WORDS: list[str] = []
VOWELS = set("аеёиоуыэюя")
VOICED_TO_VOICELESS = {"д": "т", "з": "с", "б": "п", "в": "ф", "г": "к", "ж": "ш"}

FALLBACK_WORDS = [
    "привет", "рассвет", "ответ", "совет", "секрет", "билет", "поэт", "сюжет", "букет", "портрет", "свет", "след", "побед", "обед", "завет", "запрет", "монет", "планет",
    "трос", "нос", "пёс", "вопрос", "мороз", "прогноз", "кросс", "спрос", "покос", "утёс", "колёс", "полос", "волос", "запрос", "допрос", "поднос", "насос", "пылесос", "абрикос", "кокос", "альбатрос", "матрос", "барбос",
    "мечта", "высота", "красота", "пустота", "темнота", "суета", "чистота", "доброта", "простота",
    "герой", "покой", "прибой", "родной", "мечтой", "золотой", "крутой", "простой", "живой", "большой", "чужой", "ночной", "весной", "звездой",
    "огонь", "дракон", "закон", "перрон", "сезон", "чемпион", "небосклон", "звон", "трон", "слон", "сон",
    "друг", "круг", "звук", "стук", "паук", "сундук", "вокруг", "рук", "наук", "жук", "лук",
    "снег", "бег", "век", "человек", "успех", "смех", "грех", "орех", "доспех",
    "день", "тень", "лень", "олень", "ремень", "кремень", "ступень", "сирень",
    "мир", "пир", "сыр", "турнир", "кумир", "зефир", "эфир", "командир", "сувенир",
    "дом", "гром", "сом", "альбом", "фантом", "перелом", "знаком", "потом", "кругом",
    "час", "глаз", "алмаз", "рассказ", "приказ", "экстаз", "джаз", "запас", "компас",
    "путь", "суть", "грудь", "ртуть", "забудь", "вернуть", "взглянуть", "уснуть", "мечтать", "летать", "искать", "сиять", "бежать",
    "край", "рай", "май", "чай", "встречай", "мечтай", "случай", "урожай", "самурай", "трамвай",
    "дайте", "знайте", "мечтайте", "встречайте", "летайте", "читайте", "играйте", "гуляйте", "побеждайте",
    "бейте", "лейте", "пейте", "грейте", "смейте", "умейте", "не жалейте", "успейте", "согрейте",
    "стойте", "пойте", "кройте", "мойте", "откройте", "закройте", "успокойте", "постройте",
    "дуйте", "танцуйте", "рисуйте", "ликуйте", "колдуйте", "не горюйте", "целуйте", "тренируйте",
    "снов", "врагов", "лесов", "шагов", "ветров", "готов", "слов", "цветов", "берегов", "оков",
    "один", "господин", "исполин", "рубин", "вершин", "глубин", "картин", "машин", "льдин",
    "снова", "основа", "сурова", "готова", "слова", "здорова", "улова", "покрова",
    "вершина", "картина", "глубина", "причина", "машина", "долина", "лавина", "рябина",
    "ураган", "океан", "капитан", "туман", "экран", "титан", "барабан", "карман",
    "ветер", "вечер", "мастер", "характер", "катер", "кратер", "офицер",
    "мотор", "простор", "топор", "костёр", "узор", "разговор", "дозор",
    "река", "рука", "тоска", "облака", "строка", "издалека", "высока",
    "волна", "луна", "тишина", "весна", "страна", "стена",
    "игра", "жара", "гора", "пора", "искра", "утра", "ветра",
]

async def load_russian_dictionary():
    global DICT_WORDS
    host = "https://raw." + "https://githubusercontent.com"
    urls = [
        host + "Harrix/Russian-Nouns/main/dist/russian_nouns.txt",
        host + "danakt/russian-words/master/russian.txt",
    ]
    loaded = set(FALLBACK_WORDS)
    async with aiohttp.ClientSession() as session:
        for url in urls:
            try:
                async with session.get(url, timeout=15) as resp:
                    if resp.status == 200:
                        text = await resp.text(encoding="utf-8", errors="ignore")
                        for line in text.splitlines():
                            w = line.strip().lower()
                            if 2 <= len(w) <= 18 and re.fullmatch(r"[а-яё-]+", w):
                                loaded.add(w)
                        if len(loaded) > 10000:
                            break
            except Exception as e:
                print(f"Ошибка загрузки словаря: {e}")
    DICT_WORDS = list(loaded)
    print(f"Словарь загружен: {len(DICT_WORDS)} слов")

def normalize_end(word: str) -> str:
    w = word.lower().replace("ь", "").replace("ъ", "")
    if not w:
        return ""
    if w[-1] in VOICED_TO_VOICELESS:
        w = w[:-1] + VOICED_TO_VOICELESS[w[-1]]
    return w

def count_vowels(word: str) -> int:
    return sum(1 for ch in word.lower() if ch in VOWELS)

def find_rhymes(source: str) -> list[str]:
    if not DICT_WORDS:
        DICT_WORDS.extend(FALLBACK_WORDS)

    s = source.lower().strip()
    ns = normalize_end(s)
    s_vowels = count_vowels(s)

    exact_4 = []
    exact_3 = []
    exact_2 = []

    for cand in DICT_WORDS:
        if cand == s or len(cand) < 2:
            continue
        if len(s) >= 5 and len(cand) >= 5 and s[:4] == cand[:4]:
            continue

        nc = normalize_end(cand)

        if len(ns) >= 4 and len(nc) >= 4 and ns[-4:] == nc[-4:]:
            exact_4.append(cand)
        elif len(ns) >= 3 and len(nc) >= 3 and ns[-3:] == nc[-3:]:
            exact_3.append(cand)
        elif len(ns) >= 2 and len(nc) >= 2 and ns[-2:] == nc[-2:]:
            if abs(count_vowels(cand) - s_vowels) <= 1:
                exact_2.append(cand)

    random.shuffle(exact_4)
    random.shuffle(exact_3)
    random.shuffle(exact_2)

    return (exact_4 + exact_3 + exact_2)[:25]

def generate_verse(word: str, rhymes: list[str]) -> str:
    r1 = rhymes[0] if len(rhymes) > 0 else "рассвет"
    r2 = rhymes[1] if len(rhymes) > 1 else "успех"
    templates = [
        f"Пусть в жизни ждёт тебя большой успех,\nИ в каждом деле будет яркий <b>{r1}</b>,\nМы произносим слово «<b>{word}</b>» —\nИ слышим в сердце правильный <b>{r2}</b>!",
        f"Когда вокруг сияет новый день,\nУходит прочь сомнений грустных тень,\nЗвучит красиво слово «<b>{word}</b>»,\nНеся с собой удачу и <b>{r1}</b>!",
        f"Сквозь ветер перемен и звёздный свет,\nТы оставляешь свой победный след,\nПусть станет талисманом слово «<b>{word}</b>»,\nДаря тебе и радость, и <b>{r1}</b>!",
    ]
    return random.choice(templates)

def verse_keyboard(word: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="✨ Сочинить четверостишие", callback_data=f"verse_{word[:25]}")]]
    )

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        f"🎯 <b>Точный Рифмоплёт запущен!</b>\n"
        f"📚 В базе: <b>{len(DICT_WORDS):,}</b> русских слов.\n\n"
        f"Отправь <b>любое слово, глагол или фамилию</b> — я мгновенно подберу точные рифмы без сбоев и ограничений!",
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

    rhymes = find_rhymes(clean)
    if not rhymes:
        await message.answer(
            f"😔 Не удалось найти точных рифм к <b>«{html.escape(raw_word)}»</b>. Попробуй другое слово!",
            parse_mode="HTML",
        )
        return

    await message.answer(
        f"🎯 <b>Точные рифмы к «{html.escape(raw_word)}»:</b>\n\n{', '.join(rhymes)}",
        reply_markup=verse_keyboard(clean),
        parse_mode="HTML",
    )

@dp.callback_query(F.data.startswith("verse_"))
async def handle_verse(callback: types.CallbackQuery):
    word = callback.data.split("_", 1)[1]
    await callback.answer("Сочиняю стих...")
    rhymes = find_rhymes(word)
    verse = generate_verse(html.escape(word), [html.escape(r) for r in rhymes])
    await callback.message.answer(
        f"📜 <b>Стих со словом «{html.escape(word)}»:</b>\n\n<i>{verse}</i>",
        parse_mode="HTML",
    )

async def setup_profile():
    await bot.set_my_short_description("🎯 Точный Рифмоплёт — мгновенный подбор рифм из словаря на 50 000+ слов!")

async def main():
    if not TOKEN:
        raise ValueError("Не задана переменная окружения TOKEN или BOT_TOKEN!")
    await load_russian_dictionary()
    await setup_profile()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())




