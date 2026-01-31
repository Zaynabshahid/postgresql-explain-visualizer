# backend/services/plan_fingerprinter.py
"""
Plan Fingerprinter: Generates structural hashes for deduplication and fast lookup.
Creates fingerprints that capture the essential structure of execution plans.
"""

from typing import Dict, Any, List, Optional, Tuple
import hashlib
import json
from .plan_normalizer import NormalizedPlan, NormalizedNode


class PlanFingerprinter:
    """
    Generates structural fingerprints for execution plans.
    
    Fingerprints capture the essential structure (node types, relationships)
    while ignoring volatile details (costs, row estimates, timing).
    """
    
    # Elements to include in different fingerprint levels
    FINGERPRINT_LEVELS = {
        "structural": ["node_type", "children_count"],
        "relational": ["node_type", "children_count", "relation_name", "index_name"],
        "detailed": ["node_type", "children_count", "relation_name", "index_name", 
                     "join_type", "filter", "sort_key"],
        "full": ["node_type", "children_count", "relation_name", "index_name",
                 "join_type", "filter", "sort_key", "index_cond", "hash_cond", "merge_cond"]
    }
    
    def __init__(self):
        self._fingerprint_index: Dict[str, List[str]] = {}  # fingerprint -> list of plan_ids
    
    def generate_fingerprint(
        self,
        plan: NormalizedPlan,
        level: str = "relational"
    ) -> str:
        """
        Generate a fingerprint for a normalized plan.
        
        Args:
            plan: Normalized plan to fingerprint
            level: Fingerprint detail level (structural, relational, detailed, full)
            
        Returns:
            str: Hex fingerprint string
        """
        if level not in self.FINGERPRINT_LEVELS:
            level = "relational"
        
        # Build fingerprint string from tree structure
        root_node = plan.nodes.get(plan.root_node_id)
        if not root_node:
            raise ValueError("Plan has no root node")
        
        fingerprint_parts = self._build_fingerprint_tree(
            root_node, 
            plan.nodes, 
            self.FINGERPRINT_LEVELS[level]
        )
        
        # Generate hash
        fingerprint_str = "|".join(fingerprint_parts)
        fingerprint = hashlib.sha256(fingerprint_str.encode()).hexdigest()[:32]
        
        return fingerprint
    
    def generate_fingerprint_from_raw(
        self,
        raw_plan: Dict[str, Any],
        level: str = "relational"
    ) -> str:
        """
        Generate a fingerprint directly from raw EXPLAIN JSON.
        
        Args:
            raw_plan: Raw EXPLAIN (FORMAT JSON) output
            level: Fingerprint detail level
            
        Returns:
            str: Hex fingerprint string
        """
        if level not in self.FINGERPRINT_LEVELS:
            level = "relational"
        
        # Handle array wrapper
        if isinstance(raw_plan, list):
            if len(raw_plan) == 0:
                raise ValueError("Empty plan array")
            raw_plan = raw_plan[0]
        
        plan_data = raw_plan.get("Plan", {})
        
        fingerprint_parts = self._build_raw_fingerprint_tree(
            plan_data,
            self.FINGERPRINT_LEVELS[level]
        )
        
        fingerprint_str = "|".join(fingerprint_parts)
        fingerprint = hashlib.sha256(fingerprint_str.encode()).hexdigest()[:32]
        
        return fingerprint
    
    def _build_fingerprint_tree(
        self,
        node: NormalizedNode,
        all_nodes: Dict[str, NormalizedNode],
        elements: List[str]
    ) -> List[str]:
        """Build fingerprint parts from normalized node tree."""
        parts = []
        
        # Node signature
        sig = self._node_signature(node, elements)
        parts.append(sig)
        
        # Process children in order
        for child_id in sorted(node.children):
            child_node = all_nodes.get(child_id)
            if child_node:
                child_parts = self._build_fingerprint_tree(child_node, all_nodes, elements)
                parts.extend(child_parts)
        
        return parts
    
    def _build_raw_fingerprint_tree(
        self,
        node_data: Dict[str, Any],
        elements: List[str]
    ) -> List[str]:
        """Build fingerprint parts from raw plan node."""
        parts = []
        
        # Node signature
        sig = self._raw_node_signature(node_data, elements)
        parts.append(sig)
        
        # Process children
        children = node_data.get("Plans", [])
        for child in children:
            child_parts = self._build_raw_fingerprint_tree(child, elements)
            parts.extend(child_parts)
        
        return parts
    
    def _node_signature(self, node: NormalizedNode, elements: List[str]) -> str:
        """Create a signature string for a normalized node."""
        sig_parts = []
        
        for elem in elements:
            if elem == "node_type":
                sig_parts.append(f"T:{node.node_type}")
            elif elem == "children_count":
                sig_parts.append(f"C:{len(node.children)}")
            elif elem == "relation_name":
                if node.relation_name:
                    sig_parts.append(f"R:{node.relation_name}")
            elif elem == "index_name":
                if node.index_name:
                    sig_parts.append(f"I:{node.index_name}")
            elif elem == "join_type":
                if node.join_type:
                    sig_parts.append(f"J:{node.join_type}")
            elif elem == "filter":
                if node.filter:
                    # Normalize filter for fingerprint
                    sig_parts.append(f"F:{self._normalize_condition(node.filter)}")
            elif elem == "sort_key":
                if node.sort_key:
                    sig_parts.append(f"S:{','.join(node.sort_key)}")
            elif elem == "index_cond":
                if node.index_cond:
                    sig_parts.append(f"IC:{self._normalize_condition(node.index_cond)}")
            elif elem == "hash_cond":
                if node.hash_cond:
                    sig_parts.append(f"HC:{self._normalize_condition(node.hash_cond)}")
            elif elem == "merge_cond":
                if node.merge_cond:
                    sig_parts.append(f"MC:{self._normalize_condition(node.merge_cond)}")
        
        return ";".join(sig_parts)
    
    def _raw_node_signature(self, node_data: Dict[str, Any], elements: List[str]) -> str:
        """Create a signature string for a raw plan node."""
        sig_parts = []
        
        for elem in elements:
            if elem == "node_type":
                sig_parts.append(f"T:{node_data.get('Node Type', 'Unknown')}")
            elif elem == "children_count":
                sig_parts.append(f"C:{len(node_data.get('Plans', []))}")
            elif elem == "relation_name":
                if node_data.get("Relation Name"):
                    sig_parts.append(f"R:{node_data['Relation Name']}")
            elif elem == "index_name":
                if node_data.get("Index Name"):
                    sig_parts.append(f"I:{node_data['Index Name']}")
            elif elem == "join_type":
                if node_data.get("Join Type"):
                    sig_parts.append(f"J:{node_data['Join Type']}")
            elif elem == "filter":
                if node_data.get("Filter"):
                    sig_parts.append(f"F:{self._normalize_condition(node_data['Filter'])}")
            elif elem == "sort_key":
                if node_data.get("Sort Key"):
                    sig_parts.append(f"S:{','.join(node_data['Sort Key'])}")
            elif elem == "index_cond":
                if node_data.get("Index Cond"):
                    sig_parts.append(f"IC:{self._normalize_condition(node_data['Index Cond'])}")
            elif elem == "hash_cond":
                if node_data.get("Hash Cond"):
                    sig_parts.append(f"HC:{self._normalize_condition(node_data['Hash Cond'])}")
            elif elem == "merge_cond":
                if node_data.get("Merge Cond"):
                    sig_parts.append(f"MC:{self._normalize_condition(node_data['Merge Cond'])}")
        
        return ";".join(sig_parts)
    
    def _normalize_condition(self, condition: str) -> str:
        """
        Normalize a condition string for fingerprinting.
        Removes literal values to allow matching of structurally similar queries.
        """
        import re
        
        # Replace string literals
        normalized = re.sub(r"'[^']*'", "'?'", condition)
        # Replace numeric literals
        normalized = re.sub(r'\b\d+(\.\d+)?\b', '?', normalized)
        # Collapse whitespace
        normalized = " ".join(normalized.split())
        
        return normalized
    
    def index_fingerprint(self, fingerprint: str, plan_id: str):
        """
        Add a fingerprint to the index for fast lookup.
        
        Args:
            fingerprint: The plan fingerprint
            plan_id: The plan ID to associate
        """
        if fingerprint not in self._fingerprint_index:
            self._fingerprint_index[fingerprint] = []
        
        if plan_id not in self._fingerprint_index[fingerprint]:
            self._fingerprint_index[fingerprint].append(plan_id)
    
    def remove_from_index(self, fingerprint: str, plan_id: str):
        """Remove a plan from the fingerprint index."""
        if fingerprint in self._fingerprint_index:
            if plan_id in self._fingerprint_index[fingerprint]:
                self._fingerprint_index[fingerprint].remove(plan_id)
            if not self._fingerprint_index[fingerprint]:
                del self._fingerprint_index[fingerprint]
    
    def find_similar_plans(self, fingerprint: str) -> List[str]:
        """
        Find plan IDs with the same fingerprint.
        
        Args:
            fingerprint: Fingerprint to search for
            
        Returns:
            List of plan IDs with matching fingerprint
        """
        return self._fingerprint_index.get(fingerprint, [])
    
    def is_duplicate(self, fingerprint: str, exclude_plan_id: Optional[str] = None) -> bool:
        """
        Check if a fingerprint already exists in the index.
        
        Args:
            fingerprint: Fingerprint to check
            exclude_plan_id: Plan ID to exclude from consideration
            
        Returns:
            True if duplicate exists
        """
        existing = self._fingerprint_index.get(fingerprint, [])
        if exclude_plan_id:
            existing = [p for p in existing if p != exclude_plan_id]
        return len(existing) > 0
    
    def get_index_stats(self) -> Dict[str, Any]:
        """Get statistics about the fingerprint index."""
        total_fingerprints = len(self._fingerprint_index)
        total_plans = sum(len(plans) for plans in self._fingerprint_index.values())
        
        # Find fingerprints with most duplicates
        duplicates = [
            (fp, len(plans)) 
            for fp, plans in self._fingerprint_index.items() 
            if len(plans) > 1
        ]
        duplicates.sort(key=lambda x: x[1], reverse=True)
        
        return {
            "total_fingerprints": total_fingerprints,
            "total_indexed_plans": total_plans,
            "unique_plans": total_fingerprints,
            "duplicate_groups": len(duplicates),
            "top_duplicates": duplicates[:10]
        }
    
    def clear_index(self):
        """Clear the fingerprint index."""
        self._fingerprint_index.clear()


# Global instance
plan_fingerprinter = PlanFingerprinter()
