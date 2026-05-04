"""
Benchmark: Test all 7 prompt versions on Mistral ONLY
Detailed evaluation with sub-task breakdown:
  - Structure validation
  - Name recognition accuracy
  - Field completeness
  - Hallucinations detection
Tests on: simple_meeting_ua.txt (Ukrainian, ~900 words)
Output: metrics_detailed.csv + detailed_logs.txt
"""

import json
import csv
import time
from typing import Optional, Dict, List

from prompts import get_prompt, list_versions
from extraction_agent import extract_json, extract_meeting_data
from evaluation import DetailedEvaluation


# ── BENCHMARK RUNNER ──
def run_benchmark(csv_output: str = "metrics_detailed.csv", log_output: str = "detailed_logs.txt"):
    """
    Test all 7 prompt versions on Mistral.
    Detailed evaluation with sub-task breakdown.
    """

    versions = ["v9.0", "v13.0"]
    results = []
    logs = []

    print("\n" + "=" * 100)
    print("BENCHMARK: v9.0 + v13.0 via MISTRAL (local) on 3 datasets")
    print("=" * 100)
    print(f"CSV Output: {csv_output}")
    print(f"Log Output: {log_output}")
    print()

    datasets = [
        ("simple_meeting", "samples/simple_meeting_ua.txt"),
        ("technical_sync", "samples/technical_sync_ua.txt"),
        ("chaotic_standup", "samples/chaotic_standup_ua.txt"),
    ]

    all_combinations = [
        (dataset_name, filepath, version)
        for dataset_name, filepath in datasets
        for version in versions
    ]

    for dataset_name, filepath, version in all_combinations:
        with open(filepath, 'r', encoding='utf-8') as f:
            test_text = f.read()

        run_id = f"{dataset_name}/{version}"
        print(f"\n[{run_id}] Testing...", end=" ", flush=True)

        try:
            predicted, latency = extract_meeting_data(
                test_text,
                provider="ollama",
                model="mistral",
                language="ua",
                version=version
            )
            latency = round(latency, 2)

            eval_result = DetailedEvaluation.evaluate_overall(predicted, raw_response=str(predicted))

            metrics = {
                "dataset": dataset_name,
                "version": version,
                "prompt_desc": list_versions()[version],
                "latency": latency,
                **eval_result
            }

            results.append(metrics)

            # Детальний лог: evaluation + RAW JSON від моделі
            report = DetailedEvaluation.format_report(eval_result, run_id)
            raw_json_str = json.dumps(predicted, ensure_ascii=False, indent=2) if predicted else "None"
            report += f"\n[RAW MODEL OUTPUT]\n{raw_json_str}\n"
            logs.append(report)

            print(f"Valid={eval_result['structure_valid']} | "
                  f"Tasks={eval_result['total_tasks']} | "
                  f"Names={eval_result['names_correct_count']} | "
                  f"AllFields={eval_result['tasks_with_all_fields']}/{eval_result['total_tasks']} | "
                  f"Time={latency}s")

        except Exception as e:
            print(f"[ERROR] {e}")
            results.append({
                "dataset": dataset_name,
                "version": version,
                "prompt_desc": list_versions()[version],
                "structure_valid": False,
                "latency": 0,
                "error": str(e)
            })
            logs.append(f"\n[ERROR in {run_id}] {e}\n")

    # Write detailed logs
    print("\n" + "=" * 100)
    print("Writing detailed logs...")
    with open(log_output, 'w', encoding='utf-8') as f:
        f.write("DETAILED EVALUATION LOGS\n")
        f.write("=" * 100 + "\n")
        f.writelines(logs)
    print(f"[OK] Logs written to {log_output}")

    # Write to CSV
    print("Writing results to CSV...")
    fieldnames = [
        "dataset",
        "version",
        "prompt_desc",
        "structure_valid",
        "structure_issues_count",
        "total_tasks",
        "tasks_with_owner",
        "tasks_with_task",
        "tasks_with_deadline",
        "tasks_with_all_fields",
        "names_found",
        "names_correct_count",
        "names_accuracy",
        "names_hallucinated",
        "latency"
    ]

    with open(csv_output, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction='ignore')
        writer.writeheader()
        for row in results:
            # Convert sets to strings for CSV
            clean_row = row.copy()
            if "names_found" in clean_row:
                clean_row["names_found"] = str(clean_row["names_found"])
            if "names_hallucinated" in clean_row:
                clean_row["names_hallucinated"] = str(clean_row["names_hallucinated"])
            writer.writerow(clean_row)

    print(f"[OK] Results written to {csv_output}")

    # Print summary table
    print("\n" + "=" * 100)
    print("SUMMARY TABLE (Quick View)")
    print("=" * 100)
    print(f"{'Dataset':<18} {'Ver':<6} {'Valid':<8} {'Tasks':<8} {'Names':<8} {'AllFields':<12} {'Time':<8}")
    print("-" * 100)

    for r in results:
        valid = r.get('structure_valid', False)
        tasks = r.get('total_tasks', 0)
        names = r.get('names_correct_count', 0)
        all_f = f"{r.get('tasks_with_all_fields', 0)}/{tasks}"
        time_s = r.get('latency', 0)
        dataset = r.get('dataset', '')[:16]

        print(f"{dataset:<18} {r['version']:<6} {str(valid):<8} {tasks:<8} {names:<8} {all_f:<12} {time_s:<8}")

    print("\n" + "=" * 100)
    print("KEY METRICS EXPLAINED")
    print("=" * 100)
    print("""
    structure_valid = Is JSON valid? (top-level keys, types correct)
    total_tasks = How many task objects extracted
    tasks_with_owner/task/deadline = How many have that field filled
    tasks_with_all_fields = How many have owner+task+deadline (complete)
    names_correct_count = How many owners matched ground truth (max 4: Іван, Мартин, Давід, Сара)
    names_accuracy = % of extracted owners that were correct
    names_hallucinated = Owners that were invented

    Goal: Find version where:
      1. structure_valid = True
      2. names_correct_count = 4 (all owners found)
      3. tasks_with_all_fields = high (complete tasks)
      4. names_hallucinated = 0 (no false owners)
    """)


# ── MAIN ──
if __name__ == "__main__":
    run_benchmark(csv_output="metrics_mistral.csv", log_output="logs_mistral.txt")
