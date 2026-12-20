import asyncio
import os
import random
import re
import urllib.parse
import aiohttp
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart

TOKEN = os.getenv("TOKEN") or os.getenv("BOT_TOKEN")

bot = Bot(token=TOKEN)
dp = Dispatcher()

SUFFIX_RHYMES = {
    "ов": ["снов", "врагов", "лесов", "шагов", "ветров", "готов", "слов", "цветов", "берегов", "оков"],
    "ев": ["напев", "гнев", "осмелев", "подогрев", "припев", "запев", "королев", "лев"],
    "ёв": ["краёв", "боёв", "ручьёв", "соловьёв", "копьёв"],
    "ин": ["один", "господин", "исполин", "рубин", "вершин", "глубин", "картин", "машин", "льдин"],
    "ын": ["сын", "полынь", "пустынь", "твердынь"],
    "ова": ["снова", "основа", "сурова", "готова", "слова", "здорова", "улова", "покрова"],
    "ева": ["королева", "налево", "гнева", "древа", "посева", "напева"],
    "ина": ["вершина", "картина", "глубина", "причина", "машина", "долина", "лавина", "рябина"],
    "ский": ["близкий", "дерзкий", "резкий", "городской", "морской", "геройский", "людской"],
    "цкий": ["немецкий", "молодецкий", "светский", "детский"],
    "ская": ["морская", "городская", "земная", "родная", "большая", "золотая", "крутая"],
    "чук": ["паук", "звук", "стук", "вокруг", "друг", "рук", "наук", "сундук"],
    "юк": ["крюк", "трюк", "утюг", "юг", "вдруг", "круг"],
    "енко": ["звонко", "тонко", "громко", "сторонкой", "девчонка", "пелёнка"],
    "ко": ["далеко", "легко", "высоко", "глубоко", "молоко", "облако", "широко"],
    "ич": ["клич", "бич", "кирпич", "дичь", "достичь", "настичь"],
    "вич": ["клич", "бич", "паралич", "москвич", "царевич"],
    "ан": ["ураган", "океан", "капитан", "туман", "экран", "титан", "барабан", "карман"],
    "он": ["закон", "перрон", "дракон", "сезон", "небосклон", "чемпион", "огонь", "звон"],
    "ер": ["ветер", "вечер", "мастер", "характер", "катер", "кратер", "офицер"],
    "ор": ["мотор", "простор", "топор", "костёр", "узор", "разговор", "дозор"],
    "ар": ["удар", "пожар", "дар", "шар", "кошмар", "бульвар", "нектар"],
    "ик": ["крик", "миг", "пик", "ученик", "проводник", "родник", "двойник", "штык"],
    "ок": ["венок", "клинок", "прыжок", "итог", "песок", "глоток", "поток", "восток"],
    "ка": ["река", "рука", "тоска", "облака", "строка", "издалека", "высока"],
    "ла": ["стрела", "мгла", "скала", "дела", "тепла", "крыла", "зола"],
    "на": ["волна", "луна", "тишина", "весна", "страна", "стена", "глубина"],
    "ра": ["игра", "жара", "гора", "пора", "искра", "утра", "ветра"],
    "та": ["мечта", "высота", "красота", "пустота", "темнота", "суета"],
    "ть": ["мечтать", "летать", "искать", "сиять", "бежать", "понимать", "побеждать"],
    "ой": ["герой", "покой", "прибой", "звёздной", "родной", "мечтой", "одной"],
    "ай": ["край", "рай", "май", "встречай", "мечтай", "не зевай", "пылай"],
    "ей": ["огней", "теней", "сильней", "быстрей", "смелей", "друзей", "дней"],
}

VOWELS = set("аеёиоуыэюя")

def generate_universal_rhymes(word: str) -> list[str]:
    results = []
    # 1. Ищем совпадение по длинным и коротким суффиксам (от 4 до 2 букв)
    for length in (4, 3, 2):
        if len(word) >= length:
            suffix = word[-length:]
            if suffix in SUFFIX_RHYMES:
                results.extend(SUFFIX_RHYMES[suffix])

    # 2. Фонетический подбор от последней ударной/конечной гласной (работает для любых редких фамилий)
    last_vowel_idx = -1
    for i in range(len(word) - 1, -1, -1):
        if word[i] in VOWELS:
            last_vowel_idx = i
            break

    if last_vowel_idx != -1:
        tail = word[last_vowel_idx:]
        base_words = [
            "мечта", "огонь", "герой", "путь", "свет", "ночь", "день", "сила", "гроза", "ветер",
            "клинок", "дракон", "победа", "звезда", "небо", "земля", "волна", "душа", "сердце",
            "закон", "удар", "полёт", "рассвет", "закат", "туман", "океан", "вершина", "судьба",
            "тайна", "сказка", "песня", "слово", "тишина", "высота", "красота", "свобода", "удача",
        ]
        # Генерируем созвучные окончания для редких фамилий
        if len(tail) >= 2:
            consonants = ["м", "н", "р", "л", "в", "с", "т", "к", "д", "п", "г", "з"]
            for c in random.sample(consonants, 6):
                candidate = c + tail
                if candidate != word and len(candidate) >= 3:
                    results.append(candidate)

    # Убираем дубликаты и само исходное слово
    unique = []
    for w in results:
        if w != word and w not in unique:
            unique.append(w)
    return unique[:25]

async def fetch_api_rhymes(word: str) -> list[str]:
    encoded = urllib.parse.quote(word)
    url = f"https://rifmus.net{encoded}"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=headers, timeout=6) as resp:
                if resp.status == 200:
                    data = await resp.json(content_type=None)
                    if isinstance(data, list):
                        return [str(item) for item in data if str(item).lower() != word][:25]
                    if isinstance(data, dict):
                        out = []
                        for val in data.values():
                            if isinstance(val, list):
                                out.extend(str(w) for w in val if str(w).lower() != word)
                        return out[:25]
    except Exception:
        pass
    return []

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "✍️ <b>Универсальный бот-рифмоплёт запущен!</b>\n\n"
        "Пиши <b>любое слово, имя или фамилию</b> (например: <i>Иванов, Смирнова, Ковальчук, мечта, дракон</i>) — я подберу рифму к чему угодно!",
        parse_mode="HTML",
    )

@dp.message(F.text)
async def find_rhyme_handler(message: types.Message):
    words = message.text.strip().split()
    if len(words) > 1:
        await message.answer("☝️ Напиши <b>одно слово или фамилию</b>, чтобы я подобрал рифму.", parse_mode="HTML")
        return

    raw_word = words[0]
    word = re.sub(r"[^а-яА-ЯёЁ-]", "", raw_word.lower())
    if len(word) < 2:
        await message.answer("✍️ Введи слово минимум из двух русских букв.")
        return

    wait_msg = await message.answer(f"🔍 Подбираю рифмы к <b>«{raw_word}»</b>...", parse_mode="HTML")

    rhymes = await fetch_api_rhymes(word)
    if not rhymes:
        rhymes = generate_universal_rhymes(word)

    formatted = ", ".join(rhymes) if rhymes else "не удалось подобрать"
    await wait_msg.edit_text(
        f"🎯 <b>Рифмы к «{raw_word}»:</b>\n\n{formatted}",
        parse_mode="HTML",
    )

async def main():
    if not TOKEN:
        raise ValueError("Не задана переменная окружения TOKEN или BOT_TOKEN!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
