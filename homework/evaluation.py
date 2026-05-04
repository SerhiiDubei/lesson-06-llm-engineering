"""
Detailed evaluation with sub-task breakdown.
Analyzes: name recognition, structure validity, field completeness, quality.
"""

from typing import Optional, Dict, List, Tuple
import json


GROUND_TRUTH_OWNERS = {"Іван", "Мартин", "Давід", "Сара"}
GROUND_TRUTH_TASKS = [
    {"owner": "Іван", "task": "UI дизайн макетів", "deadline": "2026-04-25"},
    {"owner": "Іван", "task": "Дизайн-система документ", "deadline": None},
    {"owner": "Іван", "task": "Інтерактивний прототип Figma", "deadline": "2026-04-23"},
    {"owner": "Мартин", "task": "Backend API три endpoint'и", "deadline": "2026-04-25"},
    {"owner": "Давід", "task": "CI/CD pipeline налаштування", "deadline": "2026-04-24"},
    {"owner": "Сара", "task": "Тестування unit та інтеграційні тести", "deadline": "2026-04-21"},
]


class DetailedEvaluation:
    """Evaluates extraction with detailed sub-task breakdown."""

    @staticmethod
    def validate_structure(data: Optional[Dict]) -> Tuple[bool, List[str]]:
        """
        Check JSON structure validity.
        Returns: (is_valid, issues_list)
        """
        issues = []

        if data is None:
            return False, ["JSON is None"]

        if not isinstance(data, dict):
            issues.append(f"Not a dict, got {type(data)}")
            return False, issues

        # Check required top-level keys
        if "summary" not in data:
            issues.append("Missing 'summary' field")
        if "tasks" not in data:
            issues.append("Missing 'tasks' field")
        if "decisions" not in data:
            issues.append("Missing 'decisions' field")

        # Check extra keys
        expected_keys = {"summary", "tasks", "decisions"}
        extra_keys = set(data.keys()) - expected_keys
        if extra_keys:
            issues.append(f"Extra fields: {extra_keys}")

        # Check tasks is array
        if "tasks" in data:
            if not isinstance(data["tasks"], list):
                issues.append(f"'tasks' is not a list, got {type(data['tasks'])}")
            else:
                # Check each task object
                for i, task in enumerate(data["tasks"]):
                    if not isinstance(task, dict):
                        issues.append(f"tasks[{i}] is not a dict, got {type(task)}")
                    else:
                        task_keys = set(task.keys())
                        expected_task_keys = {"owner", "task", "deadline"}
                        missing = expected_task_keys - task_keys
                        extra = task_keys - expected_task_keys
                        if missing:
                            issues.append(f"tasks[{i}] missing: {missing}")
                        if extra:
                            issues.append(f"tasks[{i}] extra: {extra}")

        # Check decisions is array
        if "decisions" in data:
            if not isinstance(data["decisions"], list):
                issues.append(f"'decisions' is not a list, got {type(data['decisions'])}")

        is_valid = len(issues) == 0
        return is_valid, issues

    @staticmethod
    def evaluate_names(predicted: Optional[Dict]) -> Dict:
        """
        Evaluate name recognition (owner extraction).
        Returns: {
            "names_found": set of extracted owners,
            "names_correct": set of correct owners,
            "names_correct_count": int,
            "names_hallucinated": set of false owners,
            "names_accuracy": float (0-1),
        }
        """
        result = {
            "names_found": set(),
            "names_correct": set(),
            "names_correct_count": 0,
            "names_hallucinated": set(),
            "names_accuracy": 0.0,
        }

        if predicted is None or "tasks" not in predicted:
            return result

        # Extract owners from predicted
        names_found = set()
        for task in predicted.get("tasks", []):
            if isinstance(task, dict) and "owner" in task:
                owner = task["owner"]
                if owner:  # skip None
                    names_found.add(owner)

        result["names_found"] = names_found

        # Compare with ground truth
        names_correct = names_found & GROUND_TRUTH_OWNERS
        names_hallucinated = names_found - GROUND_TRUTH_OWNERS

        result["names_correct"] = names_correct
        result["names_correct_count"] = len(names_correct)
        result["names_hallucinated"] = names_hallucinated

        # Accuracy: correct / total_found (if found any)
        if len(names_found) > 0:
            result["names_accuracy"] = len(names_correct) / len(names_found)
        else:
            result["names_accuracy"] = 0.0

        return result

    @staticmethod
    def evaluate_field_completeness(predicted: Optional[Dict]) -> Dict:
        """
        Evaluate if tasks have all required fields.
        Returns: {
            "tasks_with_all_fields": int,
            "tasks_with_owner": int,
            "tasks_with_task": int,
            "tasks_with_deadline": int,
            "total_tasks": int,
        }
        """
        result = {
            "total_tasks": 0,
            "tasks_with_owner": 0,
            "tasks_with_task": 0,
            "tasks_with_deadline": 0,
            "tasks_with_all_fields": 0,
        }

        if predicted is None or "tasks" not in predicted:
            return result

        tasks = predicted.get("tasks", [])
        result["total_tasks"] = len(tasks)

        for task in tasks:
            if not isinstance(task, dict):
                continue

            if "owner" in task and task["owner"]:
                result["tasks_with_owner"] += 1
            if "task" in task and task["task"]:
                result["tasks_with_task"] += 1
            if "deadline" in task:  # deadline can be null, that's OK
                result["tasks_with_deadline"] += 1

            # All fields present (even if null)?
            if "owner" in task and "task" in task and "deadline" in task:
                result["tasks_with_all_fields"] += 1

        return result

    @staticmethod
    def evaluate_overall(
        predicted: Optional[Dict],
        raw_response: str = ""
    ) -> Dict:
        """
        Overall evaluation combining all sub-tasks.
        """
        # Structure validation
        is_valid, structure_issues = DetailedEvaluation.validate_structure(predicted)

        # Names evaluation
        names_eval = DetailedEvaluation.evaluate_names(predicted)

        # Field completeness
        field_eval = DetailedEvaluation.evaluate_field_completeness(predicted)

        # Combine all
        result = {
            "structure_valid": is_valid,
            "structure_issues": structure_issues,
            "structure_issues_count": len(structure_issues),
            **names_eval,
            **field_eval,
            "response_length": len(raw_response),
        }

        return result

    @staticmethod
    def format_report(evaluation: Dict, version: str) -> str:
        """Format evaluation as readable report."""
        report = f"\n{'='*80}\n"
        report += f"DETAILED EVALUATION: {version}\n"
        report += f"{'='*80}\n"

        report += f"\n[STRUCTURE]\n"
        report += f"  Valid: {evaluation['structure_valid']}\n"
        if evaluation['structure_issues']:
            report += f"  Issues: {evaluation['structure_issues_count']}\n"
            for issue in evaluation['structure_issues']:
                report += f"    - {issue}\n"

        report += f"\n[NAME RECOGNITION]\n"
        report += f"  Found: {evaluation['names_found']} ({len(evaluation['names_found'])} owners)\n"
        report += f"  Correct: {evaluation['names_correct']} ({evaluation['names_correct_count']}/4)\n"
        report += f"  Hallucinated: {evaluation['names_hallucinated']} ({len(evaluation['names_hallucinated'])})\n"
        report += f"  Accuracy: {evaluation['names_accuracy']:.1%}\n"

        report += f"\n[FIELD COMPLETENESS]\n"
        report += f"  Total tasks extracted: {evaluation['total_tasks']}\n"
        report += f"  With owner: {evaluation['tasks_with_owner']}/{evaluation['total_tasks']}\n"
        report += f"  With task: {evaluation['tasks_with_task']}/{evaluation['total_tasks']}\n"
        report += f"  With deadline: {evaluation['tasks_with_deadline']}/{evaluation['total_tasks']}\n"
        report += f"  All 3 fields: {evaluation['tasks_with_all_fields']}/{evaluation['total_tasks']}\n"

        report += f"\n[SUMMARY]\n"
        report += f"  Response length: {evaluation['response_length']} chars\n"

        return report
