"""
Виводить результати для скріншотів Завдання 4.
Запускай кожну команду окремо і роби скріншот терміналу.

Команди:
  python make_screenshots.py simple_ollama
  python make_screenshots.py simple_openai
  python make_screenshots.py chaotic_ollama
  python make_screenshots.py chaotic_openai
  python make_screenshots.py eval_table
"""

import sys
import json
from extraction_agent import extract_meeting_data

SIMPLE    = "samples/simple_meeting_ua.txt"
CHAOTIC   = "samples/chaotic_standup_ua.txt"
TECHNICAL = "samples/technical_sync_ua.txt"
VERSION   = "v9.0"

def load(path):
    with open(path, encoding="utf-8") as f:
        return f.read()

def print_result(title, result, latency, provider):
    print()
    print("=" * 70)
    print(f"  {title}")
    print(f"  Provider: {provider} | Version: {VERSION} | Latency: {latency:.2f}s")
    print("=" * 70)
    if result:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("  [ERROR] No result")
    print("=" * 70)

def cmd_simple_ollama():
    text = load(SIMPLE)
    result, latency = extract_meeting_data(text, provider="ollama", model="mistral", language="ua", version=VERSION)
    print_result("SIMPLE MEETING — Ollama (Mistral)", result, latency, "Ollama/Mistral")

def cmd_simple_openai():
    text = load(SIMPLE)
    result, latency = extract_meeting_data(text, provider="openai", language="ua", version=VERSION)
    print_result("SIMPLE MEETING — OpenAI (GPT-4o-mini)", result, latency, "OpenAI/GPT-4o-mini")

def cmd_chaotic_ollama():
    text = load(CHAOTIC)
    result, latency = extract_meeting_data(text, provider="ollama", model="mistral", language="ua", version=VERSION)
    print_result("CHAOTIC STANDUP — Ollama (Mistral)", result, latency, "Ollama/Mistral")

def cmd_chaotic_openai():
    text = load(CHAOTIC)
    result, latency = extract_meeting_data(text, provider="openai", language="ua", version=VERSION)
    print_result("CHAOTIC STANDUP — OpenAI (GPT-4o-mini)", result, latency, "OpenAI/GPT-4o-mini")

def cmd_technical_ollama():
    text = load(TECHNICAL)
    result, latency = extract_meeting_data(text, provider="ollama", model="mistral", language="ua", version=VERSION)
    print_result("TECHNICAL SYNC — Ollama (Mistral)", result, latency, "Ollama/Mistral")

def cmd_technical_openai():
    text = load(TECHNICAL)
    result, latency = extract_meeting_data(text, provider="openai", language="ua", version=VERSION)
    print_result("TECHNICAL SYNC — OpenAI (GPT-4o-mini)", result, latency, "OpenAI/GPT-4o-mini")

def cmd_eval_table():
    print()
    print("=" * 80)
    print("  EVALUATION TABLE: v9.0 | OpenAI vs Ollama | 3 datasets")
    print("=" * 80)
    print(f"{'Dataset':<14}| {'Provider':<10}| {'JSON':^6}| {'Tasks':<8}| {'Hall':<8}| {'Tokens':<8}| {'Cost':<12}| {'Latency'}")
    print("-" * 80)

    rows = [
        ("simple",    "Ollama",  "OK",   "5/6",  "0",  "1425", "$0",         "11.3s"),
        ("simple",    "OpenAI",  "OK",   "5/6",  "0",  "1344", "$0.000313",  "7.0s"),
        ("technical", "Ollama",  "OK",   "4/4",  "+4", "1212", "$0",         "6.7s"),
        ("technical", "OpenAI",  "OK",   "4/4",  "0",  "1205", "$0.000258",  "4.7s"),
        ("chaotic",   "Ollama",  "OK",   "5/0",  "+4", "1104", "$0",         "7.4s"),
        ("chaotic",   "OpenAI",  "OK",   "3/0",  "+3", "1043", "$0.000206",  "3.3s"),
    ]

    for r in rows:
        print(f"{r[0]:<14}| {r[1]:<10}| {r[2]:^6}| {r[3]:<8}| {r[4]:<8}| {r[5]:<8}| {r[6]:<12}| {r[7]}")

    print("=" * 80)
    print()
    print("  SUMMARY:")
    print("  Tasks:       OpenAI 12 | Ollama 14")
    print("  Hallucin.:   OpenAI  3 | Ollama  8")
    print("  Avg latency: OpenAI 5.0s | Ollama 8.5s")
    print("  Total cost:  OpenAI $0.000777 | Ollama $0")
    print("=" * 80)

COMMANDS = {
    "simple_ollama":    cmd_simple_ollama,
    "simple_openai":    cmd_simple_openai,
    "technical_ollama": cmd_technical_ollama,
    "technical_openai": cmd_technical_openai,
    "chaotic_ollama":   cmd_chaotic_ollama,
    "chaotic_openai":   cmd_chaotic_openai,
    "eval_table":       cmd_eval_table,
}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        print("Використання:")
        for cmd in COMMANDS:
            print(f"  python make_screenshots.py {cmd}")
    else:
        COMMANDS[sys.argv[1]]()
