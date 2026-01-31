from typing import Dict, Any, List, Optional
from datetime import datetime
import hashlib
import json

class PlanStorage:
    """Simple in-memory storage for execution plans"""
    
    def __init__(self):
        self.plans: Dict[str, Dict[str, Any]] = {}
        self.query_hashes: Dict[str, str] = {}
    
    def store_plan(self, query: str, plan: Dict[str, Any]) -> str:
        """Store a plan and return its ID"""
        plan_id = self._generate_id(query)
        query_hash = self._hash_query(query)
        
        self.plans[plan_id] = {
            "plan_id": plan_id,
            "query": query,
            "query_hash": query_hash,
            "plan": plan,
            "total_cost": plan.get("Plan", {}).get("Total Cost", 0.0),
            "execution_time": plan.get("Plan", {}).get("Actual Total Time", None),
            "timestamp": datetime.now()
        }
        
        self.query_hashes[query_hash] = plan_id
        return plan_id
    
    def get_plan(self, plan_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a plan by ID"""
        return self.plans.get(plan_id)
    
    def get_recent_plans(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most recent plans"""
        sorted_plans = sorted(
            self.plans.values(),
            key=lambda x: x["timestamp"],
            reverse=True
        )
        return sorted_plans[:limit]
    
    def _generate_id(self, query: str) -> str:
        """Generate unique ID for plan"""
        timestamp = datetime.now().isoformat()
        return hashlib.md5(f"{query}{timestamp}".encode()).hexdigest()[:12]
    
    def _hash_query(self, query: str) -> str:
        """Generate hash for query (normalized)"""
        # Simple normalization: lowercase, remove extra spaces
        normalized = " ".join(query.lower().split())
        return hashlib.md5(normalized.encode()).hexdigest()

# Global instance
plan_storage = PlanStorage()
