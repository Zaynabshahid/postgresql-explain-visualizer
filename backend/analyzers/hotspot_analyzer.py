from typing import List, Dict, Any

class HotspotAnalyzer:
    def __init__(self):
        self.cost_threshold_high = 1000.0
        self.cost_threshold_medium = 100.0
    
    def analyze(self, plan: Dict[str, Any]) -> Dict[str, Any]:
        hotspots = []
        self._find_hotspots(plan.get("Plan", {}), hotspots)
        hotspots.sort(key=lambda x: x["cost"], reverse=True)
        total_cost = plan.get("Plan", {}).get("Total Cost", 0.0)
        
        return {
            "hotspots": hotspots[:10],
            "summary": {
                "total_cost": total_cost,
                "hotspot_count": len(hotspots),
                "slowest_node": hotspots[0]["node_type"] if hotspots else "N/A"
            },
            "recommendations": self._generate_recommendations(hotspots)
        }
    
    def _find_hotspots(self, node: Dict[str, Any], hotspots: List):
        if not node:
            return
        cost = node.get("Total Cost", 0.0)
        time_ms = node.get("Actual Total Time", 0.0)
        if cost > 10.0 or time_ms > 100.0:
            hotspots.append({
                "node_type": node.get("Node Type", "Unknown"),
                "cost": cost,
                "time_ms": time_ms,
                "table": node.get("Relation Name", "N/A"),
                "rows": node.get("Actual Rows", 0)
            })
        for child in node.get("Plans", []):
            self._find_hotspots(child, hotspots)
    
    def _generate_recommendations(self, hotspots: List[Dict]) -> List[str]:
        recommendations = []
        for hotspot in hotspots[:5]:
            if hotspot["node_type"] == "Seq Scan":
                recommendations.append(f"Consider adding index on {hotspot['table']}")
            elif "Join" in hotspot["node_type"]:
                recommendations.append(f"Optimize join on {hotspot['table']}")
        return recommendations
    
    def compare_multiple(self, plans: List[Dict[str, Any]], labels: List[str] = None) -> Dict:
        if labels is None:
            labels = [f"Plan {i+1}" for i in range(len(plans))]
        results = []
        for i, plan in enumerate(plans):
            analysis = self.analyze(plan)
            results.append({
                "label": labels[i],
                "total_cost": analysis["summary"]["total_cost"],
                "hotspot_count": analysis["summary"]["hotspot_count"]
            })
        best_idx = min(range(len(results)), key=lambda i: results[i]["total_cost"])
        return {
            "plans": results,
            "best_plan_index": best_idx,
            "best_plan_label": labels[best_idx]
        }
