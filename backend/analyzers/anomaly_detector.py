from typing import List, Dict, Any
from models import Anomaly

class AnomalyDetector:
    def __init__(self):
        self.rules = [
            self._detect_sequential_scan_on_large_table,
            self._detect_nested_loops_with_many_rows,
            self._detect_excessive_sorts,
            self._detect_cartesian_products,
            self._detect_high_estimation_error,
            self._detect_missing_statistics,
            self._detect_expensive_aggregations,
        ]
    
    def detect_anomalies(self, plan: Dict[str, Any], query: str = "") -> List[Anomaly]:
        """Run all anomaly detection rules"""
        anomalies = []
        
        for rule in self.rules:
            found = rule(plan.get("Plan", {}), query)
            anomalies.extend(found)
        
        # Sort by severity
        severity_order = {"high": 0, "medium": 1, "low": 2}
        anomalies.sort(key=lambda x: severity_order.get(x.severity, 3))
        
        return anomalies
    
    def _detect_sequential_scan_on_large_table(self, node: Dict, query: str, path: str = "root", anomalies: List = None) -> List[Anomaly]:
        """Detect sequential scans on tables with many rows"""
        if anomalies is None:
            anomalies = []
        
        if not node:
            return anomalies
        
        if node.get("Node Type") == "Seq Scan":
            rows = node.get("Plan Rows", 0)
            if rows > 10000:  # Threshold: 10k rows
                anomalies.append(Anomaly(
                    rule_name="large_sequential_scan",
                    severity="high" if rows > 100000 else "medium",
                    description=f"Sequential scan on table with {rows:,} estimated rows",
                    node_path=path,
                    details={
                        "table": node.get("Relation Name", "unknown"),
                        "rows": rows,
                        "cost": node.get("Total Cost", 0),
                        "filter": node.get("Filter", "")
                    }
                ))
        
        for idx, child in enumerate(node.get("Plans", [])):
            self._detect_sequential_scan_on_large_table(child, query, f"{path}/{node.get('Node Type', 'node')}-{idx}", anomalies)
        
        return anomalies
    
    def _detect_nested_loops_with_many_rows(self, node: Dict, query: str, path: str = "root", anomalies: List = None) -> List[Anomaly]:
        """Detect nested loops that process many rows"""
        if anomalies is None:
            anomalies = []
        
        if not node:
            return anomalies
        
        if node.get("Node Type") == "Nested Loop":
            rows = node.get("Plan Rows", 0)
            if rows > 1000:
                anomalies.append(Anomaly(
                    rule_name="nested_loop_many_rows",
                    severity="high" if rows > 10000 else "medium",
                    description=f"Nested loop processing {rows:,} rows - consider hash or merge join",
                    node_path=path,
                    details={
                        "rows": rows,
                        "cost": node.get("Total Cost", 0),
                        "join_type": node.get("Join Type", "")
                    }
                ))
        
        for idx, child in enumerate(node.get("Plans", [])):
            self._detect_nested_loops_with_many_rows(child, query, f"{path}/{node.get('Node Type', 'node')}-{idx}", anomalies)
        
        return anomalies
    
    def _detect_excessive_sorts(self, node: Dict, query: str, path: str = "root", anomalies: List = None) -> List[Anomaly]:
        """Detect expensive sort operations"""
        if anomalies is None:
            anomalies = []
        
        if not node:
            return anomalies
        
        if node.get("Node Type") == "Sort":
            sort_method = node.get("Sort Method", "")
            if "external" in sort_method.lower():
                anomalies.append(Anomaly(
                    rule_name="external_sort",
                    severity="high",
                    description="Sort operation spilled to disk - increase work_mem",
                    node_path=path,
                    details={
                        "sort_method": sort_method,
                        "sort_space_used": node.get("Sort Space Used", "unknown"),
                        "sort_space_type": node.get("Sort Space Type", "unknown")
                    }
                ))
        
        for idx, child in enumerate(node.get("Plans", [])):
            self._detect_excessive_sorts(child, query, f"{path}/{node.get('Node Type', 'node')}-{idx}", anomalies)
        
        return anomalies
    
    def _detect_cartesian_products(self, node: Dict, query: str, path: str = "root", anomalies: List = None) -> List[Anomaly]:
        """Detect accidental cartesian products"""
        if anomalies is None:
            anomalies = []
        
        if not node:
            return anomalies
        
        if "Join" in node.get("Node Type", ""):
            if not node.get("Hash Cond") and not node.get("Join Filter") and not node.get("Merge Cond"):
                anomalies.append(Anomaly(
                    rule_name="cartesian_product",
                    severity="high",
                    description="Possible cartesian product - join has no condition",
                    node_path=path,
                    details={
                        "join_type": node.get("Node Type", ""),
                        "rows": node.get("Plan Rows", 0)
                    }
                ))
        
        for idx, child in enumerate(node.get("Plans", [])):
            self._detect_cartesian_products(child, query, f"{path}/{node.get('Node Type', 'node')}-{idx}", anomalies)
        
        return anomalies
    
    def _detect_high_estimation_error(self, node: Dict, query: str, path: str = "root", anomalies: List = None) -> List[Anomaly]:
        """Detect large differences between estimated and actual rows"""
        if anomalies is None:
            anomalies = []
        
        if not node:
            return anomalies
        
        planned = node.get("Plan Rows", 0)
        actual = node.get("Actual Rows", 0)
        
        if planned > 0 and actual > 0:
            ratio = max(planned, actual) / min(planned, actual)
            if ratio > 10:  # 10x difference
                anomalies.append(Anomaly(
                    rule_name="estimation_error",
                    severity="medium",
                    description=f"Large estimation error: planned {planned} rows, got {actual} actual",
                    node_path=path,
                    details={
                        "planned_rows": planned,
                        "actual_rows": actual,
                        "ratio": ratio,
                        "node_type": node.get("Node Type", "")
                    }
                ))
        
        for idx, child in enumerate(node.get("Plans", [])):
            self._detect_high_estimation_error(child, query, f"{path}/{node.get('Node Type', 'node')}-{idx}", anomalies)
        
        return anomalies
    
    def _detect_missing_statistics(self, node: Dict, query: str, path: str = "root", anomalies: List = None) -> List[Anomaly]:
        """Detect operations that might benefit from better statistics"""
        if anomalies is None:
            anomalies = []
        
        if not node:
            return anomalies
        
        # Check for filter with many rows removed
        rows_removed = node.get("Rows Removed by Filter", 0)
        total_rows = rows_removed + node.get("Actual Rows", 0)
        
        if total_rows > 1000 and rows_removed > total_rows * 0.9:
            anomalies.append(Anomaly(
                rule_name="poor_selectivity",
                severity="medium",
                description=f"Filter removes {rows_removed}/{total_rows} rows - statistics may be stale",
                node_path=path,
                details={
                    "table": node.get("Relation Name", "unknown"),
                    "filter": node.get("Filter", ""),
                    "rows_removed": rows_removed
                }
            ))
        
        for idx, child in enumerate(node.get("Plans", [])):
            self._detect_missing_statistics(child, query, f"{path}/{node.get('Node Type', 'node')}-{idx}", anomalies)
        
        return anomalies
    
    def _detect_expensive_aggregations(self, node: Dict, query: str, path: str = "root", anomalies: List = None) -> List[Anomaly]:
        """Detect expensive aggregation operations"""
        if anomalies is None:
            anomalies = []
        
        if not node:
            return anomalies
        
        if node.get("Node Type") in ["Aggregate", "HashAggregate", "GroupAggregate"]:
            cost = node.get("Total Cost", 0)
            rows = node.get("Plan Rows", 0)
            
            if cost > 10000 or rows > 100000:
                anomalies.append(Anomaly(
                    rule_name="expensive_aggregation",
                    severity="medium",
                    description=f"Expensive aggregation (cost: {cost:.2f}, rows: {rows:,})",
                    node_path=path,
                    details={
                        "aggregation_type": node.get("Node Type"),
                        "cost": cost,
                        "rows": rows,
                        "group_key": node.get("Group Key", [])
                    }
                ))
        
        for idx, child in enumerate(node.get("Plans", [])):
            self._detect_expensive_aggregations(child, query, f"{path}/{node.get('Node Type', 'node')}-{idx}", anomalies)
        
        return anomalies
