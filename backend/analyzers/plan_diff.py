from typing import Dict, Any

class PlanDiff:
    def compare(self, plan_a: Dict[str, Any], plan_b: Dict[str, Any]) -> Dict:
        differences = []
        cost_a = plan_a.get("Plan", {}).get("Total Cost", 0.0)
        cost_b = plan_b.get("Plan", {}).get("Total Cost", 0.0)
        if abs(cost_a - cost_b) > 1.0:
            differences.append({"type": "cost_difference", "plan_a_value": cost_a, "plan_b_value": cost_b, "delta": cost_b - cost_a})
        if cost_b > cost_a * 1.5:
            severity = "high"
            message = f"Plan B is slower"
        else:
            severity = "low"
            message = "Plans are similar"
        return {"differences": differences, "summary": {"message": message}, "severity": severity}
