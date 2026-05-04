"""
Extraction Agent: витягує структурований JSON зі стенограм зустрічей
Провайдери: Ollama (локально) vs OpenAI (cloud)
"""

import requests
import json
import sys
import time
import re
from typing import Optional, Dict, List
from prompts import get_prompt, list_versions

# ── КОНФІГУРАЦІЯ ──
OLLAMA_BASE_URL = "http://localhost:11434"
OPENAI_API_KEY = "YOUR_OPENAI_API_KEY"  # set via env: export OPENAI_API_KEY=sk-...

# ── OLLAMA (self-hosted) ──
def call_ollama(prompt: str, model: str = "mistral") -> tuple[str, float]:
    """
    Викликає локальну модель через Ollama API.
    Повертає (response_text, latency_seconds)
    """
    start = time.time()
    try:
        response = requests.post(
            f'{OLLAMA_BASE_URL}/api/generate',
            json={
                "model": model,  # mistral
                "prompt": prompt,
                "stream": False
            },
            timeout=120
        )
        response.raise_for_status()
        latency = time.time() - start
        return response.json()['response'], latency
    except requests.RequestException as e:
        print(f"[ERROR] Ollama помилка: {e}")
        return None, 0


# ── OPENAI (cloud) ──
def call_openai(prompt: str, system_prompt: str = None, language: str = "ua", version: str = "v1.0") -> tuple[str, float]:
    """
    Викликає GPT-4o-mini через OpenAI API.
    Повертає (response_text, latency_seconds)
    """
    try:
        from openai import OpenAI

        start = time.time()
        client = OpenAI(api_key=OPENAI_API_KEY)

        if system_prompt is None:
            system_prompt = get_system_prompt(language=language, version=version)

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            response_format={"type": "json_object"}
        )
        latency = time.time() - start
        return response.choices[0].message.content, latency
    except ImportError:
        print("[ERROR] openai бібліотека не встановлена. Запусти: pip install openai")
        return None, 0
    except Exception as e:
        print(f"[ERROR] OpenAI помилка: {e}")
        return None, 0


# ── SYSTEM PROMPT (НАЙВАЖЛИВІШЕ) ──
def get_system_prompt(language: str = "ua", version: str = "v1.0") -> str:
    """
    Returns system prompt in specified language and version.
    language: "ua" (Ukrainian) or "en" (English)
    version: "v1.0", "v1.1", "v1.2", or "v2.0"
    """
    return get_prompt(version, language)


# ── ВИТЯГУВАННЯ JSON ЗІ ВІДПОВІДІ ──
def extract_json(response_text: str) -> Optional[Dict]:
    """
    Витягує JSON зі відповіді. Ollama часто обгортає в markdown або обрізає.
    """
    if response_text is None:
        return None

    # Спроба 1: прямо спарсити
    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        pass

    # Спроба 2: витягти з markdown блоку ```json ... ```
    match = re.search(r'```(?:json)?\s*(.*?)\s*```', response_text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # Спроба 2.5: видалити // коментарі (Mistral іноді додає їх в JSON)
    cleaned_comments = re.sub(r'//[^\n"]*', '', response_text)
    try:
        return json.loads(cleaned_comments)
    except json.JSONDecodeError:
        pass

    # Спроба 3: витягти від першого { до останнього } (обрізаний markdown)
    start = response_text.find('{')
    end = response_text.rfind('}')
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(response_text[start:end+1])
        except json.JSONDecodeError:
            pass

    # Спроба 4: очистити whitespace і спробувати знов
    cleaned = response_text.strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return None


def normalize_json(data: Optional[Dict]) -> Optional[Dict]:
    """
    Нормалізує JSON від Mistral: переіменовує відомі альтернативні поля.
    Mistral систематично використовує 'assignee' замість 'owner',
    та вигадує власні top-level поля замість summary/tasks/decisions.
    """
    if data is None:
        return None

    # Нормалізуємо top-level поля: шукаємо tasks/summary/decisions під різними назвами
    result = {}

    # summary
    result["summary"] = data.get("summary") or data.get("overview") or data.get("recap") or ""

    # tasks — шукаємо під різними назвами
    tasks_raw = (data.get("tasks") or data.get("action_items") or
                 data.get("assignments") or data.get("actions") or [])

    # Нормалізуємо кожен task об'єкт
    normalized_tasks = []
    for t in tasks_raw:
        if not isinstance(t, dict):
            continue
        normalized_task = {
            # owner: приймаємо assignee, person, responsible, name
            "owner": (t.get("owner") or t.get("assignee") or t.get("person") or
                      t.get("responsible") or t.get("name") or None),
            # task: приймаємо description, action, work
            "task": (t.get("task") or t.get("description") or t.get("action") or
                     t.get("work") or ""),
            # deadline: приймаємо due_date, date, due
            "deadline": (t.get("deadline") or t.get("due_date") or t.get("date") or
                         t.get("due") or None),
        }
        normalized_tasks.append(normalized_task)

    result["tasks"] = normalized_tasks

    # decisions
    result["decisions"] = (data.get("decisions") or data.get("agreements") or
                           data.get("conclusions") or [])

    return result


# ── EXTRACTION LOGIC ──
def extract_meeting_data(
    text: str,
    provider: str = "ollama",
    model: str = "mistral",
    language: str = "ua",
    version: str = "v1.0"
) -> tuple[Optional[Dict], float]:
    """
    Витягує структурований JSON зі стенограми.

    Args:
        text: Текст зустрічі
        provider: "ollama" або "openai"
        model: Ollama модель ("mistral", "llama2", тощо)
        language: "ua" (Ukrainian) або "en" (English)
        version: Версія промпта ("v1.0", "v1.1", "v1.2", "v2.0")

    Returns:
        (dict: {"summary", "tasks", "decisions"}, latency_sec)
    """

    if language == "en":
        prompt = f"""Parse this meeting transcript and extract structured JSON:

{text}

Return ONLY valid JSON, nothing else."""
    else:
        prompt = f"""Розпарси цю стенограму зустрічі та витягни структурований JSON:

{text}

Поверни ТІЛЬКИ валідний JSON, нічого більше."""

    if provider == "ollama":
        system_prompt = get_system_prompt(language=language, version=version)
        full_prompt = f"{system_prompt}\n\nТЕКСТ СТЕНОГРАМИ:\n{prompt}"
        response_text, latency = call_ollama(full_prompt, model=model)
    elif provider == "openai":
        response_text, latency = call_openai(prompt, language=language, version=version)
    else:
        raise ValueError(f"Невідомий провайдер: {provider}")

    if response_text is None:
        return None, latency

    result = extract_json(response_text)
    result = normalize_json(result)

    if result is None:
        print(f"[WARNING]  Не вдалось спарсити JSON: {response_text[:200]}")

    return result, latency


# ── ОЦІНКА РЕЗУЛЬТАТІВ ──
def evaluate_extraction(
    predicted: Optional[Dict],
    ground_truth: Dict,
    original_text: str
) -> Dict:
    """
    Простий evaluation. Перевіряє:
    - json_valid: чи вдалось спарсити JSON
    - tasks_found: скільки завдань витягнуто
    - tasks_correct: приблизна точність (match за owner)
    """
    result = {
        "json_valid": predicted is not None,
        "tasks_found": len(predicted.get("tasks", [])) if predicted else 0,
        "tasks_correct": 0,
        "decisions_found": len(predicted.get("decisions", [])) if predicted else 0,
    }

    if predicted is None:
        return result

    # Лічимо точність tasks (простий match за owner)
    ground_owners = {task["owner"] for task in ground_truth.get("tasks", [])}
    pred_owners = {task["owner"] for task in predicted.get("tasks", [])}
    result["tasks_correct"] = len(ground_owners & pred_owners)

    # Лічимо галюцинації (owner'и що існують в predicted але не в ground_truth)
    result["hallucinations"] = len(pred_owners - ground_owners)

    return result


# ── MAIN ──
if __name__ == "__main__":
    # Читай sample файл або stdin
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
        with open(input_file, 'r', encoding='utf-8') as f:
            meeting_text = f.read()
    else:
        # Використай простий приклад з README
        meeting_text = """
        Анна: Добрий день, команда. Новий квартал, новий дизайн.
        Іван, ти можеш взяти UI дизайн? Дедлайн п'ятниця.
        Мартин, ти на backend API для користувачів? До 15 травня.
        Мартин: Окей.
        Анна: Код review обов'язковий перед merge.
        """

    # Detect language from filename if possible
    detected_language = "ua"
    if len(sys.argv) > 1 and "_en" in sys.argv[1]:
        detected_language = "en"

    # Show available versions
    print("Available prompt versions:")
    for v, desc in list_versions().items():
        print(f"  {v}: {desc}")
    print()

    # Test all versions
    for version in ["v1.0", "v1.1", "v1.2", "v2.0"]:
        print("\n" + "=" * 80)
        print(f"PROMPT VERSION: {version}")
        print("=" * 80)

        for language in ["ua", "en"]:
            print(f"\n>>> Language: {language.upper()}")
            print("-" * 80)

            print("  OLLAMA (Mistral)")
            result_ollama, latency_ollama = extract_meeting_data(
                meeting_text,
                provider="ollama",
                model="mistral",
                language=language,
                version=version
            )
            print(json.dumps(result_ollama, indent=2, ensure_ascii=False)[:300] + "...")
            print(f"  [TIME] Latency: {latency_ollama:.2f}s")

            print("\n  OPENAI (GPT-4o-mini)")
            result_openai, latency_openai = extract_meeting_data(
                meeting_text,
                provider="openai",
                language=language,
                version=version
            )
            print(json.dumps(result_openai, indent=2, ensure_ascii=False)[:300] + "...")
            print(f"  [TIME] Latency: {latency_openai:.2f}s\n")
