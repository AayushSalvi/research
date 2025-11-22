import json
from collections import Counter

def generate_report(results):
    
    tasks =  results.get("tasks", [])
    
    if not tasks:
        print("No tasks were completed - cannot generate report")
        return "No tasks completed"
    total_tasks = len(tasks)
    solved_tasks = sum(1 for t in tasks if t["solved"])
    if total_tasks > 0:
        success_rate = (solved_tasks / total_tasks) * 100
    else:
        success_rate = 0
    
    successful_steps = [t["steps_taken"] for t in tasks if t["solved"]]
    failed_steps = [t["steps_taken"] for t in tasks if not t["solved"]]
    
    avg_steps_success = sum(successful_steps) / len(successful_steps) if successful_steps else 0
    avg_steps_failed = sum(failed_steps) / len(failed_steps) if failed_steps else 0
    
    categories = {}
    for task in tasks:
        cat = task["category"]
        if cat not in categories:
            categories[cat] = {"total": 0, "solved": 0}
        categories[cat]["total"] += 1
        if task["solved"]:
            categories[cat]["solved"] += 1
    
    failure_reasons = analyze_failures(tasks)
    
    report = f"""
# GPT-4o-mini Agent Evaluation Report

## Executive Summary
- **Total Tasks**: {total_tasks}
- **Success Rate**: {success_rate:.1f}% ({solved_tasks}/{total_tasks})
- **Average Steps (Successful)**: {avg_steps_success:.1f}
- **Average Steps (Failed)**: {avg_steps_failed:.1f}

## Task Performance Details

| Task ID | Category | Solved | Steps | Notes |
|---------|----------|--------|-------|-------|
"""
    
    for task in tasks:
        status = "Approved" if task["solved"] else "Failed"
        report += f"| {task['task_id']} | {task['category']} | {status} | {task['steps_taken']} | \n"
    
    report += f"""
## Category Performance

"""
    for cat, stats in categories.items():
        cat_success = (stats["solved"] / stats["total"]) * 100
        report += f"- **{cat}**: {cat_success:.1f}% ({stats['solved']}/{stats['total']})\n"
    
    report += f"""
## Failure Analysis

### Common Failure Modes
"""
    for failure, count in failure_reasons.most_common():
        report += f"- **{failure}**: {count} occurrences\n"
    
    
    
    # Save report
    with open("results/evaluation_report.md", "w") as f:
        f.write(report)
    
    print("Evaluation report generated!")
    return report

def analyze_failures(tasks):
    """Analyze common failure patterns"""
    failures = []
    
    for task in tasks:
        if not task["solved"]:
            # Analyze action history for patterns
            history = task.get("action_history", [])
            if len(history) >= 15:  # Max steps reached
                failures.append("Maximum steps exceeded")
            elif any("click" in str(action.get("action", "")) for action in history[-3:]):
                failures.append("Repeated clicking without progress")
            else:
                failures.append("Action sequence error")
    
    return Counter(failures)