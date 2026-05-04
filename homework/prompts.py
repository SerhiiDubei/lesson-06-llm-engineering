"""
Versioned prompts for meeting extraction.
ACTIVE versions: v9.0, v13.0 (best performers on Mistral)
ARCHIVED: v1.0-v8.0, v10.0-v12.0, v14.0 (all gave 0 tasks or invalid structure)
"""

PROMPTS = {

    "v3.0": {
        "description": "Chain-of-Thought: Think step-by-step before extracting",
        "ua": """Ти парсер стенограм. ДУМАЙ КРОК ЗА КРОКОМ.

КРОК 1: Знайди всіх ЛЮДЕЙ в тексті (ім'я + повнота)
КРОК 2: Для КОЖНОЇ людини знайди:
  - Яка ДІЯ їй дана? (дієслово + об'єкт)
  - Яка ДАТА дедлайну? (явна дата або NONE)
КРОК 3: Знайди РІШЕННЯ (що ВИРІШЕНО, не пропозиції)
КРОК 4: Напиши РЕЗЮМЕ одним реченням
КРОК 5: ТІЛЬКИ ПОТІМ форматуй в JSON

JSON:
{
  "summary": "одне речення",
  "tasks": [{"owner": "...", "task": "...", "deadline": "..."}],
  "decisions": ["..."]
}

Поверни ТІЛЬКИ JSON.
""",
        "en": """You are a meeting parser. THINK STEP BY STEP before extracting.

STEP 1: Find all PEOPLE in the text
STEP 2: For EACH person find: ACTION and DEADLINE date
STEP 3: Find DECISIONS (what was DECIDED, not proposals)
STEP 4: Write SUMMARY in one sentence
STEP 5: ONLY THEN format as JSON

JSON:
{
  "summary": "one sentence",
  "tasks": [{"owner": "...", "task": "...", "deadline": "..."}],
  "decisions": ["..."]
}

Return ONLY JSON.
"""
    },

    "v7.0": {
        "description": "Numbered Checklist: Explicit checklist format for clarity",
        "ua": """ПЕРЕДЛО ВИТЯГУВАННЯМ:

ДЛЯ КОЖНОГО ЗАВДАННЯ перевір:
1. owner = ЛЮДИНА? (ім'я в тексті) → YES/NO
2. task = ДІЯ? (дієслово + об'єкт явно) → YES/NO
3. future = МАЙБУТНЄ? (не минулий, не гіпотеза) → YES/NO
4. deadline = ДАТА в тексті? (якщо ні → null) → YES/NO

ВИТЯГУЙ ТІЛЬКИ якщо ВСІ 4 = YES!

JSON:
{
  "summary": "одне речення",
  "tasks": [{"owner": "людина", "task": "дія", "deadline": "дата"}],
  "decisions": ["рішення"]
}
""",
        "en": """BEFORE EXTRACTION:

FOR EACH TASK check:
1. owner = PERSON? (name in text) → YES/NO
2. task = ACTION? (verb + object explicit) → YES/NO
3. future = FUTURE? (not past, not hypothetical) → YES/NO
4. deadline = DATE in text? (if no → null) → YES/NO

EXTRACT ONLY if ALL 4 = YES!

JSON:
{
  "summary": "one sentence",
  "tasks": [{"owner": "person", "task": "action", "deadline": "date"}],
  "decisions": ["decision"]
}
"""
    },

    "v9.0": {
        "description": "Template Fill: Give empty template to fill",
        "ua": """Заповни цей JSON шаблон даними зі стенограми. НЕ міняй назви полів.

ШАБЛОН (заповни, не міняй структуру):
{
  "summary": "ОДНЕ речення про зустріч",
  "tasks": [
    {
      "owner": "ІМ'Я ЛЮДИНИ (з тексту)",
      "task": "ДІЯ (з тексту)",
      "deadline": "YYYY-MM-DD або null"
    }
  ],
  "decisions": [
    "РІШЕННЯ (з тексту)"
  ]
}

ПРАВИЛА заповнення:
- owner = тільки ім'я людини, якій дали завдання
- task = тільки явна дія з тексту
- deadline = тільки дата якщо є в тексті, інакше null
- decisions = тільки те що ВИРІШЕНО (не питання, не пропозиції)

Поверни ТІЛЬКИ заповнений JSON. Назви полів НЕ міняти.
""",
        "en": """Fill this JSON template with data from the transcript. DO NOT change field names.

TEMPLATE (fill in, do not change structure):
{
  "summary": "ONE sentence about the meeting",
  "tasks": [
    {
      "owner": "PERSON'S NAME (from text)",
      "task": "ACTION (from text)",
      "deadline": "YYYY-MM-DD or null"
    }
  ],
  "decisions": [
    "DECISION (from text)"
  ]
}

FILLING RULES:
- owner = only name of person who was assigned task
- task = only explicit action from text
- deadline = only date if mentioned in text, otherwise null
- decisions = only what was DECIDED (not questions, not proposals)

Return ONLY the filled JSON. Do NOT change field names.
"""
    },

    "v13.0": {
        "description": "Template Fill + Ignore Rules: v9.0 + what to skip",
        "ua": """Заповни цей JSON шаблон даними зі стенограми. НЕ міняй назви полів.

ШАБЛОН:
{
  "summary": "ОДНЕ речення про зустріч",
  "tasks": [
    {
      "owner": "ІМ'Я ЛЮДИНИ (з тексту)",
      "task": "ДІЯ (з тексту)",
      "deadline": "YYYY-MM-DD або null"
    }
  ],
  "decisions": [
    "РІШЕННЯ (з тексту)"
  ]
}

ІГНОРУЙ — не додавай в tasks:
- Минулий час: "вже зробив", "закінчив" → пропусти
- Гіпотетичне: "можливо", "мабуть", "міг би" → пропусти
- Без owner: "команда зробить", "хтось вирішить" → пропусти
- Вигадані дати: якщо дата не в тексті → deadline = null

Поверни ТІЛЬКИ заповнений JSON.
""",
        "en": """Fill this JSON template with data from the transcript. DO NOT change field names.

TEMPLATE:
{
  "summary": "ONE sentence about the meeting",
  "tasks": [
    {
      "owner": "PERSON'S NAME (from text)",
      "task": "ACTION (from text)",
      "deadline": "YYYY-MM-DD or null"
    }
  ],
  "decisions": [
    "DECISION (from text)"
  ]
}

IGNORE — do not add to tasks:
- Past tense: "already did", "finished" → skip
- Hypothetical: "maybe", "perhaps", "could" → skip
- No owner: "team will do", "someone will decide" → skip
- Invented dates: if date not in text → deadline = null

Return ONLY the filled JSON.
"""
    },
}


def get_prompt(version: str, language: str) -> str:
    if version not in PROMPTS:
        raise ValueError(f"Unknown version: {version}. Available: {list(PROMPTS.keys())}")
    return PROMPTS[version][language]


def list_versions() -> dict:
    return {v: PROMPTS[v]["description"] for v in PROMPTS}
