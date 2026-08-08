from __future__ import annotations

import re
from dataclasses import dataclass


STOP_WORDS = {
    "а",
    "в",
    "вы",
    "дайте",
    "добрый",
    "день",
    "есть",
    "за",
    "здравствуйте",
    "какая",
    "какие",
    "как",
    "ли",
    "мне",
    "можно",
    "на",
    "недорогой",
    "нужен",
    "нужна",
    "нужны",
    "пачка",
    "пачку",
    "по",
    "подскажите",
    "посоветуйте",
    "сколько",
    "у",
    "шт",
}

NON_PRODUCT_WORDS = {
    "адрес",
    "заказ",
    "картой",
    "магазин",
    "находитесь",
    "оплатить",
    "получении",
    "работаете",
    "спасибо",
    "статус",
}

PRODUCT_HINTS = {
    "адаптер",
    "болгарка",
    "болт",
    "бур",
    "бита",
    "гайка",
    "гипсокартон",
    "гкл",
    "дрель",
    "диск",
    "держатель",
    "дюбель",
    "изолента",
    "кабель",
    "ключ",
    "круг",
    "лента",
    "лист",
    "перфоратор",
    "перчатки",
    "провод",
    "профиль",
    "саморез",
    "сверло",
    "стяжка",
    "труба",
    "уровень",
    "ушм",
    "фум",
    "хомут",
    "червячный",
    "шайба",
    "шввп",
    "шкурка",
    "шуруповерт",
    "шпилька",
}

SYNONYMS = {
    "болгарка": "ушм",
    "болгарку": "ушм",
    "ввгнглс": "ввгнг ls",
    "гайки": "гайка",
    "гкл": "гипсокартон",
    "гипсокартонный": "гипсокартон",
    "диски": "диск",
    "дисков": "диск",
    "дюбелей": "дюбель",
    "лс": "ls",
    "метровая": "1000",
    "наждачка": "шкурка",
    "полтора": "1.5",
    "проф": "профильная",
    "сдс": "sds",
    "саморезы": "саморез",
    "саморезов": "саморез",
    "сверла": "сверло",
    "стенка": "",
    "шурик": "шуруповерт",
    "шуруповёрт": "шуруповерт",
    "шуруповерта": "шуруповерт",
    "хомуты": "стяжка",
}

CATEGORY_SYNONYMS = {
    "болт": "bolt",
    "бур": "drill_bit_sds",
    "бита": "bit",
    "гайка": "nut",
    "гипсокартон": "drywall",
    "дрель": "drill",
    "диск": "disc",
    "дюбель": "dowel",
    "кабель": "cable",
    "ключ": "wrench",
    "круг": "disc",
    "перфоратор": "rotary_hammer",
    "перчатки": "gloves",
    "провод": "wire",
    "саморез": "screw",
    "сверло": "drill_bit",
    "стяжка": "zip_tie",
    "труба": "pipe",
    "уровень": "level",
    "ушм": "angle_grinder",
    "фум": "fum_tape",
    "шайба": "washer",
    "шкурка": "sandpaper",
    "шуруповерт": "screwdriver",
    "шпилька": "stud",
    "ввгнг": "cable",
    "шввп": "cable",
    "пвс": "cable",
    "пугв": "wire",
}

MATERIAL_WORDS = {
    "бетон",
    "дерево",
    "дереву",
    "металл",
    "металлу",
    "нитриловые",
    "оцинкованный",
    "пластиковые",
}


@dataclass(frozen=True)
class NormalizedText:
    raw: str
    text: str
    tokens: tuple[str, ...]
    dimensions: tuple[str, ...]
    categories: frozenset[str]
    materials: frozenset[str]
    pack_size: int | None
    is_product_like: bool
    is_non_product_like: bool


def normalize_text(raw: str) -> NormalizedText:
    text = _normalize_chars(raw)
    text = _normalize_compact_tokens(text)
    text = _normalize_dimensions(text)
    tokens = tuple(_tokenize(text))
    expanded = tuple(_expand_synonyms(tokens))
    dimensions = tuple(dict.fromkeys(_extract_dimensions(text, expanded)))
    categories = frozenset(_extract_categories(expanded))
    materials = frozenset(_normalize_material(token) for token in expanded if token in MATERIAL_WORDS)
    pack_size = _extract_pack_size(text, expanded)
    useful_tokens = tuple(token for token in expanded if token not in STOP_WORDS)
    non_product_hits = NON_PRODUCT_WORDS.intersection(expanded)
    product_like = bool(categories or dimensions or PRODUCT_HINTS.intersection(expanded))
    non_product_like = bool(non_product_hits and not product_like)

    return NormalizedText(
        raw=raw,
        text=" ".join(useful_tokens),
        tokens=useful_tokens,
        dimensions=dimensions,
        categories=categories,
        materials=materials,
        pack_size=pack_size,
        is_product_like=product_like,
        is_non_product_like=non_product_like,
    )


def _normalize_chars(raw: str) -> str:
    text = raw.lower().replace("ё", "е")
    text = text.replace("×", "х").replace("*", "х")
    text = re.sub(r"(?<=\d)[xх](?=\d)", "х", text)
    text = text.replace(",", ".")
    text = re.sub(r"[^a-zа-я0-9.х\\-]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _normalize_compact_tokens(text: str) -> str:
    text = re.sub(r"\bввг\s*нг\s*лс\b", "ввгнг ls", text)
    text = re.sub(r"\bввгнг\s*лс\b", "ввгнг ls", text)
    text = re.sub(r"\bввгнг\s*а\s*ls\b", "ввгнг ls", text)
    text = re.sub(r"\bшввп\b", "шввп", text)
    text = re.sub(r"\bsds\s*plus\b", "sds", text)
    text = re.sub(r"\bр(?=\d)", "p", text)
    return text


def _normalize_dimensions(text: str) -> str:
    text = re.sub(r"(?P<a>\d+(?:\.\d+)?)\s+на\s+(?P<b>\d+(?:\.\d+)?)", r"\g<a>х\g<b>", text)
    text = re.sub(r"\bм\s*(?P<size>\d+)\b", r"м\g<size>", text)
    return re.sub(r"(?<=\d)\s*х\s*(?=\d)", "х", text)


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zа-я0-9]+(?:[.х\\-][a-zа-я0-9]+)*", text)


def _expand_synonyms(tokens: tuple[str, ...]) -> list[str]:
    expanded: list[str] = []
    for token in tokens:
        parts = token.split("-")
        replacement = " ".join(SYNONYMS.get(part, part) for part in parts)
        expanded.extend(replacement.split())
    return expanded


def _extract_dimensions(text: str, tokens: tuple[str, ...]) -> list[str]:
    dimensions = []
    for match in re.findall(r"\d+(?:\.\d+)?(?:х\d+(?:\.\d+)?){1,3}", text):
        parts = match.split("х")
        dimensions.append(match)
        if len(parts) > 2:
            for index in range(2, len(parts)):
                dimensions.append("х".join(parts[:index]))
        dimensions.extend(parts)
    dimensions.extend(re.findall(r"\bм\d+\b", text))
    for match in re.findall(r"\b\d+(?:\.\d+)?\s*мм\b", text):
        dimensions.append(match)
        dimensions.append(match.split()[0])
    for match in re.findall(r"\b\d+\s*зубьев\b", text):
        dimensions.append(match)
        dimensions.append(match.split()[0])
    for match in re.findall(r"\b\d+(?:\.\d+)?\s*вт\b", text):
        dimensions.append(match)
        dimensions.append(match.split()[0])
    for token in tokens:
        if re.fullmatch(r"t\d+", token) or re.fullmatch(r"ph\d+", token) or re.fullmatch(r"pz\d+", token):
            dimensions.append(token)
        elif re.fullmatch(r"p\d+", token):
            dimensions.append(token)
        elif re.fullmatch(r"\d+\.\d+", token):
            dimensions.append(token)
        elif re.fullmatch(r"\d{2,4}", token):
            dimensions.append(token)
    return dimensions


def _extract_categories(tokens: tuple[str, ...]) -> set[str]:
    categories: set[str] = set()
    for token in tokens:
        category = CATEGORY_SYNONYMS.get(token)
        if category:
            categories.add(category)
    if "sds" in tokens:
        categories.add("drill_bit_sds")
    if "фум" in tokens or ("лента" in tokens and "фум" in tokens):
        categories.add("fum_tape")
    return categories


def _normalize_material(token: str) -> str:
    if token == "дереву":
        return "дерево"
    if token == "металлу":
        return "металл"
    return token


def _extract_pack_size(text: str, tokens: tuple[str, ...]) -> int | None:
    matches = re.findall(r"(?:уп\.?\s*)?(200|1000)\s*шт", text)
    if matches:
        return int(matches[-1])
    if "200" in tokens and ("пачка" in tokens or "пачку" in tokens):
        return 200
    if "1000" in tokens and ("пачка" in tokens or "пачку" in tokens):
        return 1000
    return None
