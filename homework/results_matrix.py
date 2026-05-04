"""
Evaluation Matrix — Завдання 3.
Запускає v9.0 на 3 датасетах x 2 провайдери.
Збирає: JSON valid, tasks, hallucinations, tokens, cost, latency.
Виводить eval_results.csv
"""

import json
import csv
from typing import Optional, Dict

from extraction_agent import extract_meeting_data
from prompts import get_prompt

# ── GROUND TRUTH ──
GROUND_TRUTH = {
    "simple_meeting":  {"tasks_expected": 6, "owners": {"Іван", "Мартин", "Давід", "Сара"}},
    "technical_sync":  {"tasks_expected": 4, "owners": {"Софія", "Петро", "Марк"}},
    "chaotic_standup": {"tasks_expected": 0, "owners": set()},
}

DATASETS = [
    ("simple_meeting",  "samples/simple_meeting_ua.txt"),
    ("technical_sync",  "samples/technical_sync_ua.txt"),
    ("chaotic_standup", "samples/chaotic_standup_ua.txt"),
]

# Однаковий промпт v9.0 для обох — чесне порівняння
RUNS = [
    ("OpenAI", "openai", None,      "v9.0"),
    ("Ollama", "ollama", "mistral", "v9.0"),
]

PRICE_INPUT_PER_M  = 0.15
PRICE_OUTPUT_PER_M = 0.60


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def count_hallucinations(predicted: Optional[Dict], dataset_name: str) -> int:
    if not predicted:
        return 0
    gt_owners = GROUND_TRUTH[dataset_name]["owners"]
    pred_owners = {t.get("owner") for t in predicted.get("tasks", []) if t.get("owner")}
    return len(pred_owners - gt_owners)


def run():
    results = []

    print("\n" + "=" * 80)
    print("EVALUATION MATRIX: v9.0 | OpenAI vs Ollama | 3 datasets")
    print("=" * 80)

    for dataset_name, filepath in DATASETS:
        with open(filepath, "r", encoding="utf-8") as f:
            text = f.read()

        gt = GROUND_TRUTH[dataset_name]

        for provider_name, provider, model, version in RUNS:
            system_prompt = get_prompt(version, "ua")
            user_prompt = f"Розпарси цю стенограму зустрічі та витягни структурований JSON:\n\n{text}\n\nПоверни ТІЛЬКИ валідний JSON."
            full_input = system_prompt + "\n" + user_prompt
            input_tokens = estimate_tokens(full_input)

            try:
                predicted, latency = extract_meeting_data(
                    text,
                    provider=provider,
                    model=model or "mistral",
                    language="ua",
                    version=version
                )

                json_valid = predicted is not None
                tasks_found = len(predicted.get("tasks", [])) if predicted else 0
                hallucinations = count_hallucinations(predicted, dataset_name)

                output_str = json.dumps(predicted, ensure_ascii=False) if predicted else ""
                output_tokens = estimate_tokens(output_str)
                total_tokens = input_tokens + output_tokens

                if provider == "openai":
                    cost = (input_tokens / 1_000_000 * PRICE_INPUT_PER_M) + \
                           (output_tokens / 1_000_000 * PRICE_OUTPUT_PER_M)
                    cost_str = f"${cost:.6f}"
                else:
                    cost = 0.0
                    cost_str = "$0"

                tasks_str = f"{tasks_found}/{gt['tasks_expected']}"
                hall_str = f"+{hallucinations}" if hallucinations > 0 else "0"

                # Вивід що модель реально повернула
                if predicted:
                    print(f"  >>> {json.dumps(predicted, ensure_ascii=False)[:200]}")

                results.append({
                    "dataset": dataset_name,
                    "provider": provider_name,
                    "version": version,
                    "json_valid": "OK" if json_valid else "FAIL",
                    "tasks_found": tasks_found,
                    "tasks_expected": gt["tasks_expected"],
                    "hallucinations": hallucinations,
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                    "total_tokens": total_tokens,
                    "cost_usd": round(cost, 8),
                    "latency_sec": round(latency, 2),
                })

            except Exception as e:
                print(f"{dataset_name:<18} {provider_name:<10} {version:<7} ERROR: {e}")

    # Final table in required format
    print("\n")
    header = f"{'Dataset':<12}| {'Provider':<10}| {'JSON':^6}| {'Tasks':<8}| {'Halluc':<8}| {'Tokens':<8}| {'Cost':<12}| {'Latency'}"
    sep    = "-" * 12 + "+" + "-" * 11 + "+" + "-" * 7 + "+" + "-" * 9 + "+" + "-" * 9 + "+" + "-" * 9 + "+" + "-" * 13 + "+" + "-" * 9
    print(header)
    print(sep)

    # Sort: Ollama first, OpenAI second — within same dataset
    sorted_results = sorted(results, key=lambda r: (r["dataset"], r["provider"]))
    for r in sorted_results:
        json_icon = "OK" if r["json_valid"] == "OK" else "FAIL"
        tasks_str = f"{r['tasks_found']}/{r['tasks_expected']}"
        hall_str  = f"+{r['hallucinations']}" if r['hallucinations'] > 0 else "0"
        cost_str  = f"${r['cost_usd']:.6f}" if r['cost_usd'] > 0 else "$0"
        lat_str   = f"{r['latency_sec']}s"
        print(f"{r['dataset']:<12}| {r['provider']:<10}| {json_icon:^6}| {tasks_str:<8}| {hall_str:<8}| {r['total_tokens']:<8}| {cost_str:<12}| {lat_str}")

    # Write CSV in same format
    with open("eval_results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=[
            "dataset", "provider", "version",
            "json_valid", "tasks_found", "tasks_expected", "hallucinations",
            "input_tokens", "output_tokens", "total_tokens",
            "cost_usd", "latency_sec"
        ])
        writer.writeheader()
        writer.writerows(results)

    print("\n[OK] eval_results.csv saved")

    # Summary comparison
    print()
    openai_rows = [r for r in results if r["provider"] == "OpenAI"]
    ollama_rows  = [r for r in results if r["provider"] == "Ollama"]
    def safe_avg(rows, key):
        return sum(r[key] for r in rows) / len(rows) if rows else 0

    print(f"Tasks:        OpenAI {sum(r['tasks_found'] for r in openai_rows)} | Ollama {sum(r['tasks_found'] for r in ollama_rows)}")
    print(f"Hallucations: OpenAI {sum(r['hallucinations'] for r in openai_rows)} | Ollama {sum(r['hallucinations'] for r in ollama_rows)}")
    print(f"Avg latency:  OpenAI {safe_avg(openai_rows, 'latency_sec'):.2f}s | Ollama {safe_avg(ollama_rows, 'latency_sec'):.2f}s")
    print(f"Total cost:   OpenAI ${sum(r['cost_usd'] for r in openai_rows):.6f} | Ollama $0")


if __name__ == "__main__":
    run()
