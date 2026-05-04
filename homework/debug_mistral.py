"""
Показує що Mistral реально повертає для v3.0 — до і після нормалізації.
"""
from extraction_agent import call_ollama, extract_json, normalize_json
from prompts import get_prompt

with open("samples/simple_meeting_ua.txt", encoding="utf-8") as f:
    text = f.read()

system_prompt = get_prompt("v3.0", "ua")
full_prompt = f"{system_prompt}\n\nТЕКСТ:\n{text}"

print("=== RAW RESPONSE FROM MISTRAL ===")
raw, latency = call_ollama(full_prompt, model="mistral")
print(f"Latency: {latency:.2f}s")
print(f"Length: {len(raw) if raw else 0} chars")
print()
print(raw[:1500] if raw else "None")

print("\n=== AFTER extract_json ===")
parsed = extract_json(raw)
print(parsed)

print("\n=== AFTER normalize_json ===")
normalized = normalize_json(parsed)
print(normalized)
