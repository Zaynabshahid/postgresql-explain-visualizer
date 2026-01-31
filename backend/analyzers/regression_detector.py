from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

class RegressionAlert:
    def __init__(self, severity, message, metric, baseline_value, current_value, threshold_exceeded):
        self.severity = severity
        self.message = message
        self.metric = metric
        self.baseline_value = baseline_value
        self.current_value = current_value
        self.threshold_exceeded = threshold_exceeded
    def dict(self):
        return {"severity": self.severity, "message": self.message, "metric": self.metric, "baseline_value": self.baseline_value, "current_value": self.current_value, "threshold_exceeded": self.threshold_exceeded}

class RegressionDetector:
    def __init__(self):
        self.baselines = {}
        self.history = []
        self.thresholds = {"cost_increase": 1.5, "time_increase": 1.3, "rows_estimate_error": 2.0}
    def store_baseline(self, query_hash: str, plan: Dict[str, Any]):
        metrics = self._extract_metrics(plan)
        self.baselines[query_hash] = {"metrics": metrics, "timestamp": datetime.now(), "plan": plan}
        self.history.append({"query_hash": query_hash, "metrics": metrics, "timestamp": datetime.now()})
    def check_regression(self, query_hash: str, current_plan: Dict[str, Any]) -> List:
        alerts = []
        if query_hash not in self.baselines:
            self.store_baseline(query_hash, current_plan)
            return alerts
        baseline_metrics = self.baselines[query_hash]["metrics"]
        current_metrics = self._extract_metrics(current_plan)
        cost_alert = self._check_cost_regression(baseline_metrics, current_metrics)
        if cost_alert:
            alerts.append(cost_alert)
        return alerts
    def _extract_metrics(self, plan: Dict[str, Any]) -> Dict[str, float]:
        plan_node = plan.get("Plan", {})
        return {"total_cost": plan_node.get("Total Cost", 0.0), "execution_time": plan_node.get("Actual Total Time", 0.0), "rows_planned": plan_node.get("Plan Rows", 0), "rows_actual": plan_node.get("Actual Rows", 0)}
    def _check_cost_regression(self, baseline: Dict, current: Dict) -> Optional:
        baseline_cost = baseline.get("total_cost", 0.0)
        current_cost = current.get("total_cost", 0.0)
        if baseline_cost == 0:
            return None
        ratio = current_cost / baseline_cost
        if ratio > self.thresholds["cost_increase"]:
            return RegressionAlert("high" if ratio > 2.0 else "medium", f"Query cost increased by {(ratio-1)*100:.1f}%", "total_cost", baseline_cost, current_cost, (ratio - self.thresholds["cost_increase"]) * 100)
        return None
    def get_trend_history(self, query_hash: str, days: int = 7) -> List[Dict]:
        cutoff = datetime.now() - timedelta(days=days)
        return [h for h in self.history if h["query_hash"] == query_hash and h["timestamp"] > cutoff]
