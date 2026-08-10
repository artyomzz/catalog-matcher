from __future__ import annotations

import re
from dataclasses import dataclass
from difflib import SequenceMatcher


STOP_WORDS = {
    "а",
    "в",
    "вы",
    "дайте",
    "добрый",
    "день",
    "дай",
    "есть",
    "для",
    "за",
    "здравствуйте",
    "какая",
    "какие",
    "как",
    "ли",
    "длина",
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
    "силовой",
    "сколько",
    "стоит",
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
    "анкер",
    "бокорезы",
    "диск",
    "держатель",
    "дюбель",
    "фен",
    "герметик",
    "гвоздь",
    "кисть",
    "изолента",
    "кабель",
    "ключ",
    "карандаш",
    "круг",
    "лента",
    "лезвия",
    "лист",
    "лобзик",
    "маркер",
    "молоток",
    "нож",
    "ножовка",
    "очки",
    "отвертка",
    "пассатижи",
    "пена",
    "плоскогубцы",
    "перфоратор",
    "перчатки",
    "подвес",
    "провод",
    "профиль",
    "респиратор",
    "рулетка",
    "скобы",
    "скотч",
    "саморез",
    "сверло",
    "соединитель",
    "степлер",
    "стяжка",
    "труба",
    "угольник",
    "удлинитель",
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
    # Здесь только языковые синонимы и словоформы; категории/материалы/атрибуты ниже отдельно.
    "болгарка": "ушм",
    "болгарку": "ушм",
    "гайки": "гайка",
    "гкл": "гипсокартон",
    "гипсокартонный": "гипсокартон",
    "диски": "диск",
    "дисков": "диск",
    "дюбелей": "дюбель",
    "гвозди": "гвоздь",
    "кабеля": "кабель",
    "наждачка": "шкурка",
    "отвертка": "отвертка",
    "отвертку": "отвертка",
    "проф": "профильная",
    "профтруба": "профильная труба",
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

NUMBER_WORDS = {
    # Минимальный словарь числительных под реальные размеры из каталога и покупательские фразы.
    "сто двадцать пять": "125",
    "двадцать": "20",
    "двенадцать": "12",
    "десять": "10",
    "десятка": "10",
    "восемь": "8",
    "полтора": "1.5",
    "метровая": "1000",
    "шесть": "6",
    "пять": "5",
    "три": "3",
    "два": "2",
}

CATEGORY_SYNONYMS = {
    "болт": "bolt",
    "бур": "drill_bit_sds",
    "бита": "bit",
    "анкер": "anchor",
    "бокорезы": "side_cutters",
    "гайка": "nut",
    "гипсокартон": "drywall",
    "дрель": "drill",
    "диск": "disc",
    "дюбель": "dowel",
    "фен": "heat_gun",
    "герметик": "sealant",
    "гвоздь": "nail",
    "кабель": "cable",
    "карандаш": "pencil",
    "кисть": "brush",
    "ключ": "wrench",
    "круг": "disc",
    "лезвия": "blade",
    "перфоратор": "rotary_hammer",
    "лобзик": "jigsaw",
    "маркер": "marker",
    "молоток": "hammer",
    "нож": "knife",
    "ножовка": "hacksaw",
    "очки": "glasses",
    "отвертка": "screwdriver_hand",
    "пассатижи": "pliers",
    "пена": "foam",
    "плоскогубцы": "pliers",
    "подвес": "hanger",
    "перчатки": "gloves",
    "провод": "wire",
    "респиратор": "respirator",
    "рулетка": "tape_measure",
    "саморез": "screw",
    "скобы": "staple",
    "скотч": "masking_tape",
    "сверло": "drill_bit",
    "соединитель": "connector",
    "степлер": "stapler",
    "стяжка": "zip_tie",
    "труба": "pipe",
    "угольник": "square",
    "удлинитель": "extension_cord",
    "уровень": "level",
    "ушм": "angle_grinder",
    "фум": "fum_tape",
    "шайба": "washer",
    "шкурка": "sandpaper",
    "шуруповерт": "screwdriver",
    "шпилька": "stud",
    "изолента": "electrical_tape",
    "ввгнг": "cable",
    "шввп": "cable",
    "пвс": "cable",
    "пугв": "wire",
}

MATERIAL_SYNONYMS = {
    # Материалы нормализуются отдельно, потому что они являются уточняющими признаками товара.
    "бетон": "бетон",
    "дерево": "дерево",
    "дереву": "дерево",
    "металл": "металл",
    "металла": "металл",
    "металлу": "металл",
    "нитрил": "нитрил",
    "нитриловые": "нитрил",
    "оцинкованный": "оцинкованный",
    "пластиковые": "пластиковые",
}

ATTRIBUTE_SYNONYMS = {
    # Атрибуты описывают вариант или назначение товара: цвет, LS, тип диска и т.п.
    "зачистной": "cleaning",
    "зачистные": "cleaning",
    "белая": "white",
    "белый": "white",
    "желто": "yellow_green",
    "лепестковый": "flap",
    "лепестковые": "flap",
    "липучке": "hook_loop",
    "ls": "ls",
    "лс": "ls",
    "отрезной": "cutting",
    "отрезные": "cutting",
    "резки": "cutting",
    "пильный": "saw",
    "пильные": "saw",
    "синяя": "blue",
    "синий": "blue",
    "фиолетовая": "purple",
    "фиолетовый": "purple",
    "черная": "black",
    "черный": "black",
    "красная": "red",
    "красный": "red",
    "зеленая": "yellow_green",
    "шлифовальный": "grinding",
    "шлифовальные": "grinding",
}

FORM_FACTOR_SYNONYMS = {
    # Форма товара помогает различать близкие категории: например "диск" и "круг".
    "диск": "disc",
    "круг": "wheel",
    "лента": "tape",
    "лист": "sheet",
}

FUZZY_PRODUCT_TOKENS = frozenset(PRODUCT_HINTS | set(CATEGORY_SYNONYMS) | set(SYNONYMS))


@dataclass(frozen=True)
class TypoCorrectionResult:
    tokens: tuple[str, ...]
    fuzzy_categories: frozenset[str]


@dataclass(frozen=True)
class NormalizedText:
    raw: str
    text: str
    tokens: tuple[str, ...]
    dimensions: tuple[str, ...]
    categories: frozenset[str]
    attributes: frozenset[str]
    form_factors: frozenset[str]
    materials: frozenset[str]
    pack_size: int | None
    unit_hint: str | None
    fuzzy_categories: frozenset[str]
    is_product_like: bool
    is_non_product_like: bool


def normalize_text(raw: str) -> NormalizedText:
    # Пайплайн намеренно слоистый: сначала чистим язык, потом извлекаем признаки.
    text = _normalize_chars(raw)
    text = _normalize_compact_tokens(text)
    text = _normalize_number_words(text)
    text = _normalize_dimensions(text)
    tokens = tuple(_tokenize(text))
    exact_expanded = tuple(_expand_synonyms(tokens))
    exact_categories = frozenset(_extract_categories(exact_expanded))
    typo_correction = _correct_product_typos(exact_expanded)
    expanded = typo_correction.tokens
    categories = frozenset(_extract_categories(expanded))
    dimensions = tuple(dict.fromkeys(_extract_dimensions(text, expanded, categories)))
    attributes = frozenset(_extract_attributes(expanded))
    form_factors = frozenset(_extract_form_factors(expanded))
    materials = frozenset(_extract_materials(expanded))
    pack_size = _extract_pack_size(text, expanded)
    unit_hint = _extract_unit_hint(expanded)
    useful_tokens = tuple(token for token in expanded if token not in STOP_WORDS)
    non_product_hits = NON_PRODUCT_WORDS.intersection(expanded)
    exact_product_like = bool(exact_categories or PRODUCT_HINTS.intersection(exact_expanded))
    fuzzy_product_like = bool(
        typo_correction.fuzzy_categories
        and _has_strong_fuzzy_product_context(text, exact_expanded, typo_correction.fuzzy_categories)
    )
    product_like = exact_product_like or fuzzy_product_like
    non_product_like = bool(non_product_hits and not product_like)

    return NormalizedText(
        raw=raw,
        text=" ".join(useful_tokens),
        tokens=useful_tokens,
        dimensions=dimensions,
        categories=categories,
        attributes=attributes,
        form_factors=form_factors,
        materials=materials,
        pack_size=pack_size,
        unit_hint=unit_hint,
        fuzzy_categories=typo_correction.fuzzy_categories,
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
    # Склеенные технические обозначения приводим к виду, который встречается в каталоге.
    text = re.sub(r"\bввг\s*нг\s*лс\b", "ввгнг ls", text)
    text = re.sub(r"\bввгнг\s*лс\b", "ввгнг ls", text)
    text = re.sub(r"\bввгнг\s*а\s*ls\b", "ввгнг ls", text)
    text = re.sub(r"\bввгнглс\b", "ввгнг ls", text)
    text = re.sub(r"\bшввп\b", "шввп", text)
    text = re.sub(r"\bsds\s*plus\b", "sds", text)
    text = re.sub(r"\bр(?=\d)", "p", text)
    return text


def _normalize_number_words(text: str) -> str:
    for source, target in NUMBER_WORDS.items():
        text = re.sub(fr"\b{source}\b", target, text)
    return text


def _normalize_dimensions(text: str) -> str:
    # Перед извлечением размеров приводим разговорные записи к каноническому виду.
    text = re.sub(r"\b(?P<value>\d+(?:\.\d+)?)(?P<unit>вт|в)\b", r"\g<value> \g<unit>", text)
    text = re.sub(r"(?<=\d)\s+[xх]\s+(?=\d)", "х", text)
    text = re.sub(
        r"\b(?P<item>болт|шпилька)\s+(?P<thread>\d+)\s+(?P<length>\d+(?:\.\d+)?)\s*мм\b",
        r"\g<item> м\g<thread>х\g<length> мм",
        text,
    )
    text = re.sub(r"\b(?P<item>гайка|шайба)\s+на\s+(?P<thread>\d+)\b", r"\g<item> м\g<thread>", text)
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


def _correct_product_typos(tokens: tuple[str, ...]) -> TypoCorrectionResult:
    if not _has_typo_correction_context(tokens):
        return TypoCorrectionResult(tokens=tokens, fuzzy_categories=frozenset())

    corrected = []
    fuzzy_categories: set[str] = set()
    for token in tokens:
        if token in CATEGORY_SYNONYMS or token in PRODUCT_HINTS or len(token) < 3 or any(char.isdigit() for char in token):
            corrected.append(token)
            continue

        replacement = _closest_product_token(token)
        if replacement is None:
            corrected.append(token)
            continue

        replacement_tokens = tuple(replacement.split())
        corrected.extend(replacement_tokens)
        fuzzy_categories.update(_extract_categories(replacement_tokens))

    return TypoCorrectionResult(tokens=tuple(corrected), fuzzy_categories=frozenset(fuzzy_categories))


def _has_typo_correction_context(tokens: tuple[str, ...]) -> bool:
    context_words = MATERIAL_SYNONYMS | ATTRIBUTE_SYNONYMS | FORM_FACTOR_SYNONYMS
    unit_words = {"кг", "лист", "листы", "листами", "метр", "метра", "метров", "мм", "пара", "пару", "шт"}
    return any(
        any(char.isdigit() for char in token)
        or token in context_words
        or token in unit_words
        for token in tokens
    )


def _has_strong_fuzzy_product_context(
    text: str,
    exact_tokens: tuple[str, ...],
    fuzzy_categories: frozenset[str],
) -> bool:
    token_set = set(exact_tokens)

    if {"screw"} & fuzzy_categories:
        return bool({"дерево", "дереву", "металл", "металла", "металлу", "гипсокартон"} & token_set) and bool(
            re.search(r"\d+(?:\.\d+)?х\d+(?:\.\d+)?", text)
        )

    if {"bit"} & fuzzy_categories:
        return any(re.fullmatch(r"(?:ph|pz|t)\d+", token) for token in exact_tokens)

    if {"gloves"} & fuzzy_categories:
        return bool({"нитрил", "нитриловые"} & token_set)

    return bool(
        "sds" in token_set
        or {"ввгнг", "шввп"} & token_set
        or re.search(r"\d+(?:\.\d+)?х\d+(?:\.\d+)?", text)
    )


def _closest_product_token(token: str) -> str | None:
    best_token = None
    best_score = 0.0
    for candidate in FUZZY_PRODUCT_TOKENS:
        if abs(len(candidate) - len(token)) > 2:
            continue
        score = SequenceMatcher(None, token, candidate).ratio()
        if score > best_score:
            best_token = candidate
            best_score = score

    if best_score < 0.8 or best_token is None:
        return None
    return " ".join(SYNONYMS.get(part, part) for part in best_token.split("-"))


def _extract_dimensions(text: str, tokens: tuple[str, ...], categories: frozenset[str]) -> list[str]:
    # Сохраняем и полный размер, и его части: это позволяет сравнивать "3х1.5" и "1.5".
    dimensions = []

    # Метрическая резьба: "м10", "м10х30", "м10х30х..." важны для болтов, гаек и шпилек.
    # Добавляем как полный размер, так и отдельные части, чтобы запрос "гайка м10" совпал с товаром.
    for match in re.findall(r"\bм\d+(?:х\d+(?:\.\d+)?){0,2}\b", text):
        parts = match.split("х")
        dimensions.append(match)
        dimensions.append(parts[0])
        dimensions.extend(parts[1:])

    # Составные размеры через "х": саморезы 3.5х45, кабели 3х1.5, трубы 20х20х2,
    # диски 125х1.2х22.2. Для длинных размеров также сохраняем промежуточные префиксы.
    for match in re.findall(r"\d+(?:\.\d+)?(?:х\d+(?:\.\d+)?){1,3}", text):
        parts = match.split("х")
        dimensions.append(match)
        if len(parts) > 2:
            for index in range(2, len(parts)):
                dimensions.append("х".join(parts[:index]))
        dimensions.extend(parts)

    # Повторно подбираем одиночные "м10", если они не вошли в составной размер выше.
    dimensions.extend(re.findall(r"\bм\d+\b", text))

    # Линейные размеры в миллиметрах: "50 мм", "1000 мм".
    # Число без единицы тоже сохраняем, потому что в каталоге формат может отличаться.
    for match in re.findall(r"\b\d+(?:\.\d+)?\s*мм\b", text):
        dimensions.append(match)
        dimensions.append(re.match(r"\d+(?:\.\d+)?", match).group(0))

    # Длины в метрах: "5 м" нормализуем в "5м" и отдельно оставляем "5".
    for match in re.findall(r"\b\d+(?:\.\d+)?\s*м\b", text):
        value = re.match(r"\d+(?:\.\d+)?", match).group(0)
        dimensions.append(f"{value}м")
        dimensions.append(value)

    # Для пильных дисков количество зубьев является таким же отличительным размером, как диаметр.
    for match in re.findall(r"\b\d+\s*зубьев\b", text):
        dimensions.append(match)
        dimensions.append(match.split()[0])

    # Мощность и напряжение используются для электроинструмента: "750 вт", "12 в".
    for match in re.findall(r"\b\d+(?:\.\d+)?\s*вт\b", text):
        dimensions.append(match)
        dimensions.append(re.match(r"\d+(?:\.\d+)?", match).group(0))
    for match in re.findall(r"\b\d+(?:\.\d+)?\s*в\b", text):
        dimensions.append(match)
        dimensions.append(re.match(r"\d+(?:\.\d+)?", match).group(0))

    # Некоторые размеры удобнее извлекать из уже нормализованных токенов:
    # типы бит PH/PZ/T, зернистость P120 и одиночные числа, которые часто пишут без единиц.
    for token in tokens:
        if re.fullmatch(r"t\d+", token) or re.fullmatch(r"ph\d+", token) or re.fullmatch(r"pz\d+", token):
            dimensions.append(token)
        elif re.fullmatch(r"p\d+", token):
            dimensions.append(token)
        elif re.fullmatch(r"\d+\.\d+", token):
            dimensions.append(token)
        elif re.fullmatch(r"\d{2,4}", token):
            dimensions.append(token)

    # В конце досборка размеров из раздельных чисел, когда категория уже понятна:
    # например "труба 20 20 2" или "диск 125 1.2".
    dimensions.extend(_extract_compound_dimensions_from_tokens(tokens, categories))
    return dimensions


def _extract_compound_dimensions_from_tokens(tokens: tuple[str, ...], categories: frozenset[str]) -> list[str]:
    if not categories:
        return []

    # Раздельные числа собираем только когда уже понятна товарная категория.
    # Так "труба 20 20 2" станет размером, а "заказ 125" не станет товаром.
    dimensions = []
    sequence_tokens = tokens[: tokens.index("уп")] if "уп" in tokens else tokens
    numeric_tokens = [token for token in sequence_tokens if re.fullmatch(r"\d+(?:\.\d+)?", token)]
    if "pipe" in categories and len(numeric_tokens) >= 3:
        dimensions.extend(_compound_dimension_parts(numeric_tokens[:3]))
    if "disc" in categories and len(numeric_tokens) >= 2:
        dimensions.extend(_compound_dimension_parts(numeric_tokens[:2]))

    metric_threads = [token for token in tokens if re.fullmatch(r"м\d+", token)]
    if {"bolt", "stud"} & categories and metric_threads and numeric_tokens:
        thread = metric_threads[0]
        length = next((token for token in numeric_tokens if token != thread[1:]), None)
        if length:
            dimensions.extend(_compound_dimension_parts((thread, length)))

    return dimensions


def _compound_dimension_parts(parts: tuple[str, ...] | list[str]) -> list[str]:
    dimensions = ["х".join(parts)]
    if len(parts) > 2:
        for index in range(2, len(parts)):
            dimensions.append("х".join(parts[:index]))
    dimensions.extend(parts)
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


def _extract_attributes(tokens: tuple[str, ...]) -> set[str]:
    return {ATTRIBUTE_SYNONYMS[token] for token in tokens if token in ATTRIBUTE_SYNONYMS}


def _extract_form_factors(tokens: tuple[str, ...]) -> set[str]:
    return {FORM_FACTOR_SYNONYMS[token] for token in tokens if token in FORM_FACTOR_SYNONYMS}


def _extract_materials(tokens: tuple[str, ...]) -> set[str]:
    return {MATERIAL_SYNONYMS[token] for token in tokens if token in MATERIAL_SYNONYMS}


def _extract_pack_size(text: str, tokens: tuple[str, ...]) -> int | None:
    matches = re.findall(r"(?:уп\.?\s*)?(200|1000)\s*шт", text)
    if matches:
        return int(matches[-1])
    if "200" in tokens and ("пачка" in tokens or "пачку" in tokens):
        return 200
    if "1000" in tokens and ("пачка" in tokens or "пачку" in tokens):
        return 1000
    return None


def _extract_unit_hint(tokens: tuple[str, ...]) -> str | None:
    if {"пачка", "пачку", "уп", "упаковка", "упаковку"} & set(tokens):
        return "уп"
    if "кг" in tokens:
        return "кг"
    if {"лист", "листы", "листами"} & set(tokens):
        return "лист"
    if {"метр", "метра", "метров"} & set(tokens):
        return "м"
    if {"пара", "пару"} & set(tokens):
        return "пара"
    if {"шт", "штук"} & set(tokens):
        return "шт"
    return None
