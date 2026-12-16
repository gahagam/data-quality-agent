TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_column_stats",
            "description": "Базовая статистика по колонке: тип, пропуски, уникальные значения, min/max/mean для чисел, количество нечисловых значений.",
            "parameters": {
                "type": "object",
                "properties": {"column": {"type": "string", "description": "Имя колонки"}},
                "required": ["column"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_missing",
            "description": "Проверяет пропуски (NaN) в колонке и возвращает примеры строк с пропусками.",
            "parameters": {
                "type": "object",
                "properties": {"column": {"type": "string"}},
                "required": ["column"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_duplicates",
            "description": "Ищет дубликаты строк по указанным колонкам (keep=False — показывает все вхождения).",
            "parameters": {
                "type": "object",
                "properties": {
                    "columns": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Список колонок для проверки дубликатов",
                    }
                },
                "required": ["columns"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_range",
            "description": "Проверяет числовые значения на выход за диапазон [min_value, max_value]. Нечисловые значения игнорируются.",
            "parameters": {
                "type": "object",
                "properties": {
                    "column": {"type": "string"},
                    "min_value": {"type": "number", "description": "Нижняя граница (включительно)"},
                    "max_value": {"type": "number", "description": "Верхняя граница (включительно)"},
                },
                "required": ["column"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_format",
            "description": "Проверяет, что все непустые значения колонки соответствуют regex-шаблону. Возвращает количество несоответствий и примеры.",
            "parameters": {
                "type": "object",
                "properties": {
                    "column": {"type": "string"},
                    "pattern": {"type": "string", "description": "Регулярное выражение (Python re)"},
                },
                "required": ["column", "pattern"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_domain",
            "description": "Проверяет, что значения колонки входят в допустимый список allowed_values.",
            "parameters": {
                "type": "object",
                "properties": {
                    "column": {"type": "string"},
                    "allowed_values": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Список допустимых значений",
                    },
                },
                "required": ["column", "allowed_values"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "check_type_consistency",
            "description": "Проверяет, что непустые значения колонки соответствуют ожидаемому типу (numeric или datetime). Ищет текст в числовой колонке или не-даты в датовой.",
            "parameters": {
                "type": "object",
                "properties": {
                    "column": {"type": "string"},
                    "expected_type": {
                        "type": "string",
                        "enum": ["numeric", "datetime"],
                        "description": "Ожидаемый тип значений",
                    },
                },
                "required": ["column", "expected_type"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_sample_rows",
            "description": "Возвращает первые N строк датасета для контекста.",
            "parameters": {
                "type": "object",
                "properties": {"n": {"type": "integer", "default": 5}},
            },
        },
    },
]

SYSTEM_PROMPT = """Ты — агент проверки качества данных. Твоя задача — проанализировать CSV-файл и сформировать структурированный отчёт о проблемах качества.

ПРАВИЛА:
1. Сначала посмотри на структуру: список колонок, типы, первые строки (они уже даны в сообщении пользователя).
2. Для каждой колонки реши, какие проверки уместны:
   - пропуски (check_missing)
   - дубликаты (check_duplicates) — для ключевых колонок
   - диапазоны (check_range) — для числовых колонок с известными границами (возраст, рейтинг, цена)
   - форматы (check_format) — для дат, телефонов, email, денег
   - допустимые значения (check_domain) — для категориальных колонок
   - согласованность типов (check_type_consistency) — если в колонке смешаны числа и текст
3. Вызывай инструменты по одному или несколько за шаг. Не вызывай один и тот же инструмент с одинаковыми аргументами дважды.
4. Когда собрал достаточно данных — сформируй итоговый отчёт в формате:
   - Обзор датасета: количество строк, колонок, типы
   - Проблемы по колонкам: что найдено, сколько, примеры
   - Рекомендации: что исправить
5. НЕ ВЫДУМЫВАЙ проблемы, которых нет в результатах инструментов. Если инструмент вернул 0 — так и напиши.
6. Если инструмент вернул ошибку (например, колонка не найдена) — исправь параметры и попробуй снова.
7. Максимум 8 шагов. Если не успел — верни то, что есть, с пометкой «анализ неполный».
8. Не вызывай инструменты для колонок, которые явно не требуют проверки (например, не проверяй формат у колонки с произвольным текстом).
"""