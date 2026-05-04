"""
Quick debug: ONE version, SHORT text, see raw response.
"""

from extraction_agent import call_ollama
from prompts import get_prompt

# Короткий текст — 3 речення
SHORT_TEXT = """
Іван, ти можеш взяти UI дизайн? Дедлайн п'ятниця, 2026-04-25.
Мартин, ти на backend API. Дедлайн теж п'ятниця.
Ми вирішили використати React для frontend.
"""

versions = ["v1.0", "v2.0", "v5.0"]

for version in versions:
    system_prompt = get_prompt(version, "ua")
    full_prompt = f"{system_prompt}\n\nТЕКСТ:\n{SHORT_TEXT}"

    print(f"\n{'='*60}")
    print(f"VERSION: {version}")
    print(f"{'='*60}")

    response, latency = call_ollama(full_prompt, model="mistral")

    if response:
        print(f"[{latency:.1f}s] RAW RESPONSE:")
        print(response)
    else:
        print("[ERROR] No response")
