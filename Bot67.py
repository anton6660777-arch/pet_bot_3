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

REAL_WORDS_POOL = [
    # Короткие 3-4 буквы и редкие окончания
    "кот", "рот", "год", "ход", "лёд", "мёд", "полёт", "народ", "завод", "поход", "исход",
    "дым", "рим", "крым", "грим", "экстрим", "пилигрим", "неуловимый",
    "жук", "лук", "звук", "стук", "друг", "круг", "паук", "сундук", "барсук", "каблук",
    "мяч", "грач", "врач", "плач", "калач", "силач", "трубач", "палач", "богач",
    "лев", "гнев", "напев", "припев", "запев", "посев", "прогрев", "осмелев",
    "снег", "бег", "век", "человек", "успех", "смех", "грех", "орех", "доспех", "набег",
    "борщ", "плащ", "плющ", "хрущ", "лещ", "клещ", "вещь", "мощь", "помощь",
    "дождь", "вождь", "гвоздь", "гроздь", "кость", "гость", "злость", "трость",
    "ночь", "дочь", "помочь", "прочь", "точь-в-точь", "мочь",
    "ложь", "дрожь", "нож", "ёж", "корж", "морж", "сторож", "молодёжь", "чертёж",
    "пыль", "быль", "стиль", "автомобиль", "корабль", "спектакль", "фестиваль", "хрусталь",
    "день", "тень", "лень", "пень", "олень", "ремень", "кремень", "ступень", "сирень",
    "сон", "звон", "трон", "слон", "закон", "дракон", "перрон", "сезон", "чемпион", "огонь",
    "мир", "пир", "сыр", "турнир", "кумир", "зефир", "эфир", "командир", "сувенир",
    "лес", "бес", "вес", "небес", "чудес", "прогресс", "интерес", "экспресс", "стресс",
    "дом", "гром", "сом", "альбом", "фантом", "перелом", "знаком", "потом", "кругом",
    "нос", "пёс", "вопрос", "мороз", "прогноз", "угроз", "берёз", "слёз", "грёз",
    "час", "глаз", "алмаз", "рассказ", "приказ", "экстаз", "джаз", "запас", "компас",
    "путь", "суть", "грудь", "ртуть", "забудь", "вернуть", "взглянуть", "уснуть", "мечтать",
    "кровь", "любовь", "вновь", "бровь", "морковь", "свекровь",
    "жизнь", "мысль", "смысл", "вымысел", "замысел", "каприз", "сюрприз", "девиз",
    "царь", "фонарь", "январь", "словарь", "букварь", "янтарь", "сухарь",
    "волк", "полк", "шёлк", "долг", "толк", "умолк", "осколок",
    "тигр", "игр", "вихрь", "шифр", "цифр",
    "мост", "рост", "пост", "хвост", "тост", "прост", "перекрёсток",
    "шар", "дар", "жар", "удар", "пожар", "кошмар", "бульвар", "нектар",
    "край", "рай", "май", "чай", "встречай", "мечтай", "не зевай", "случай",
    "бой", "герой", "покой", "прибой", "звёздной", "родной", "мечтой", "одной",
    # Фамилии и популярные окончания
    "снов", "врагов", "лесов", "шагов", "ветров", "готов", "слов", "цветов", "берегов", "оков",
    "один", "господин", "исполин", "рубин", "вершин", "глубин", "картин", "машин", "льдин",
    "снова", "основа", "сурова", "готова", "слова", "здорова", "улова", "покрова",
    "королева", "налево", "гнева", "древа", "посева",
    "вершина", "картина", "глубина", "причина", "машина", "долина", "лавина", "рябина",
    "близкий", "дерзкий", "резкий", "городской", "морской", "геройский", "людской",
    "морская", "городская", "земная", "родная", "большая", "золотая", "крутая",
    "звонко", "тонко", "громко", "сторонкой", "девчонка", "пелёнка",
    "далеко", "легко", "высоко", "глубоко", "молоко", "облако", "широко",
    "ураган", "океан", "капитан", "туман", "экран", "титан", "барабан", "карман",
    "ветер", "вечер", "мастер", "характер", "катер", "кратер", "офицер",
    "мотор", "простор", "топор", "костёр", "узор", "разговор", "дозор",
    "крик", "миг", "пик", "ученик", "проводник", "родник", "двойник", "штык",
    "венок", "клинок", "прыжок", "итог", "песок", "глоток", "поток", "восток",
    "река", "рука", "тоска", "облака", "строка", "издалека", "высока",
    "стрела", "мгла", "скала", "дела", "тепла", "крыла", "зола",
    "волна", "луна", "тишина", "весна", "страна", "стена",
    "игра", "жара", "гора", "пора", "искра", "утра", "ветра",
    "мечта", "высота", "красота", "пустота", "темнота", "суета",
    "летать", "искать", "сиять", "бежать", "понимать", "побеждать",
    "огней", "теней", "сильней", "быстрей", "смелей", "друзей", "дней",
]

VOWELS = set("аеёиоуыэюя")
PHONETIC_PAIRS = {
    "д": "т", "т": "д",
    "з": "с", "с": "з",
    "б": "п", "п": "б",
    "в": "ф", "ф": "в",
    "г": "к", "к": "г",
    "ж": "ш", "ш": "ж",
    "ё": "о", "о": "ё",
    "я": "а", "а": "я",
    "ю": "у", "у": "ю",
    "е": "э", "э": "е",
}

def normalize_phonetics(text: str) -> str:
    clean = text.replace("ь", "").replace("ъ", "")
    if not clean:
        return text
    last = clean[-1]
    if last in PHONETIC_PAIRS and last in "дзбвгж":
        clean = clean[:-1] + PHONETIC_PAIRS[last]
    return clean

def find_smart_rhymes(word: str) -> list[str]:
    results = []
    norm_word = normalize_phonetics(word)

    # 1. Точное совпадение конца слова (4, 3 или 2 последние буквы)
    for length in (4, 3, 2):
        if len(word) >= length:
            tail = word[-length:]
            for candidate in REAL_WORDS_POOL:
                if candidate != word and candidate.endswith(tail) and candidate not in results:
                    results.append(candidate)

    # 2. Фонетическое совпадение (учитывает оглушение: кот-год, ёж-нож, снег-успех, лев-напев)
    for length in (3, 2):
        if len(norm_word) >= length:
            norm_tail = norm_word[-length:]
            for candidate in REAL_WORDS_POOL:
                if candidate != word and candidate not in results:
                    if normalize_phonetics(candidate).endswith(norm_tail):
                        results.append(candidate)

    # 3. Если слово из 3-4 букв или со странным окончанием — ищем по последней гласной + конечной согласной
    if len(results) < 5:
        last_v = -1
        for i in range(len(norm_word) - 1, -1, -1):
            if norm_word[i] in VOWELS:
                last_v = i
                break
        if last_v != -1:
            vowel_tail = norm_word[last_v:]
            for candidate in REAL_WORDS_POOL:
                if candidate != word and candidate not in results:
                    norm_cand = normalize_phonetics(candidate)
                    if norm_cand.endswith(vowel_tail):
                        results.append(candidate)

    return results[:25]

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
        "Пиши <b>любое слово, имя или фамилию</b> — даже короткие из 3 букв или со сложными окончаниями:\n"
        "<i>Например: кот, ёж, дождь, борщ, пыль, Иванов, Ковальчук, мечта</i>",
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

    api_rhymes = await fetch_api_rhymes(word)
    local_rhymes = find_smart_rhymes(word)

    combined = []
    for w in api_rhymes + local_rhymes:
        if w.lower() != word and w not in combined:
            combined.append(w)

    formatted = ", ".join(combined[:25]) if combined else "не удалось подобрать"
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

