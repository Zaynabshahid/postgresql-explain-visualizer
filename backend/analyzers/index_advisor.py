from typing import List, Dict, Any
from models import IndexSuggestion
import re

class IndexAdvisor:
    def __init__(self):
        self.index_types = {
            "equality": "btree",
            "range": "btree",
            "text_search": "gin",
            "array": "gin",
            "json": "gin"
        }
    
    def analyze_and_suggest(self, query: str, plan: Dict[str, Any]) -> List[IndexSuggestion]:
        """Analyze plan and suggest indexes"""
        suggestions = []
        
        # Validate input
        if not plan or "Plan" not in plan:
            return suggestions
        
        # Find sequential scans
        seq_scans = self._find_sequential_scans(plan.get("Plan", {}))
        for scan in seq_scans:
            suggestion = self._suggest_index_for_scan(scan, query)
            if suggestion:
                suggestions.append(suggestion)
        
        # Find filter conditions without indexes
        filters = self._find_unindexed_filters(plan.get("Plan", {}))
        for filter_info in filters:
            suggestion = self._suggest_index_for_filter(filter_info)
            if suggestion:
                suggestions.append(suggestion)
        
        # Find join conditions
        joins = self._find_join_conditions(plan.get("Plan", {}))
        for join in joins:
            suggestion = self._suggest_index_for_join(join)
            if suggestion:
                suggestions.append(suggestion)
        
        # Remove duplicates
        suggestions = self._deduplicate_suggestions(suggestions)
        
        return suggestions
    
    def _find_sequential_scans(self, node: Dict[str, Any], scans: List = None) -> List[Dict]:
        """Find all sequential scans in plan"""
        if scans is None:
            scans = []
        
        if not node:
            return scans
        
        node_type = node.get("Node Type", "")
        if node_type == "Seq Scan":
            scans.append({
                "table": node.get("Relation Name", ""),
                "filter": node.get("Filter", ""),
                "rows": node.get("Plan Rows", 0),
                "cost": node.get("Total Cost", 0.0)
            })
        
        for child in node.get("Plans", []):
            self._find_sequential_scans(child, scans)
        
        return scans
    
    def _suggest_index_for_scan(self, scan: Dict, query: str) -> IndexSuggestion:
        """Suggest index for sequential scan"""
        table = scan["table"]
        filter_cond = scan["filter"]
        
        if not table or not filter_cond:
            return None
        
        # Extract columns from filter
        columns = self._extract_columns_from_filter(filter_cond)
        if not columns:
            return None
        
        # Determine index type
        index_type = "btree"
        if "LIKE" in filter_cond or "~" in filter_cond:
            index_type = "gin"
            # Use text pattern ops for LIKE
            ddl = f"CREATE INDEX idx_{table}_{'_'.join(columns)} ON {table} USING gin ({', '.join([f'{c} gin_trgm_ops' for c in columns])});"
            rationale = f"GIN index with trigram support for text pattern matching on {table}"
        else:
            ddl = f"CREATE INDEX idx_{table}_{'_'.join(columns)} ON {table} ({', '.join(columns)});"
            rationale = f"B-tree index to eliminate sequential scan on {table}"
        
        # Estimate cost reduction (heuristic)
        current_cost = scan["cost"]
        estimated_reduction = current_cost * 0.7  # Assume 70% reduction
        
        return IndexSuggestion(
            table_name=table,
            columns=columns,
            index_type=index_type,
            ddl=ddl,
            estimated_cost_reduction=estimated_reduction,
            risk_level="low",
            rationale=rationale
        )
    
    def _find_unindexed_filters(self, node: Dict[str, Any], filters: List = None) -> List[Dict]:
        """Find filter conditions that could benefit from indexes"""
        if filters is None:
            filters = []
        
        if not node:
            return filters
        
        if "Filter" in node and "Index" not in node.get("Node Type", ""):
            filters.append({
                "table": node.get("Relation Name", "unknown"),
                "filter": node["Filter"],
                "rows_removed": node.get("Rows Removed by Filter", 0),
                "cost": node.get("Total Cost", 0.0)
            })
        
        for child in node.get("Plans", []):
            self._find_unindexed_filters(child, filters)
        
        return filters
    
    def _suggest_index_for_filter(self, filter_info: Dict) -> IndexSuggestion:
        """Suggest index for filter condition"""
        table = filter_info["table"]
        filter_cond = filter_info["filter"]
        rows_removed = filter_info["rows_removed"]
        
        if rows_removed < 100:  # Not worth indexing
            return None
        
        columns = self._extract_columns_from_filter(filter_cond)
        if not columns:
            return None
        
        ddl = f"CREATE INDEX idx_{table}_filter_{'_'.join(columns)} ON {table} ({', '.join(columns)});"
        
        return IndexSuggestion(
            table_name=table,
            columns=columns,
            index_type="btree",
            ddl=ddl,
            estimated_cost_reduction=filter_info["cost"] * 0.5,
            risk_level="low",
            rationale=f"Index to improve filter selectivity ({rows_removed} rows filtered)"
        )
    
    def _find_join_conditions(self, node: Dict[str, Any], joins: List = None) -> List[Dict]:
        """Find join operations"""
        if joins is None:
            joins = []
        
        if not node:
            return joins
        
        node_type = node.get("Node Type", "")
        if "Join" in node_type:
            joins.append({
                "type": node_type,
                "join_cond": node.get("Hash Cond") or node.get("Join Filter", ""),
                "cost": node.get("Total Cost", 0.0)
            })
        
        for child in node.get("Plans", []):
            self._find_join_conditions(child, joins)
        
        return joins
    
    def _suggest_index_for_join(self, join: Dict) -> IndexSuggestion:
        """Suggest index for join condition"""
        join_cond = join["join_cond"]
        if not join_cond:
            return None
        
        # Extract table and column from join condition
        # Example: "(authors.author_id = books.author_id)"
        match = re.findall(r'(\w+)\.(\w+)', join_cond)
        if len(match) < 2:
            return None
        
        # Suggest index on the smaller/filtered table (heuristic: second table)
        table, column = match[1]
        
        ddl = f"CREATE INDEX idx_{table}_{column}_join ON {table} ({column});"
        
        return IndexSuggestion(
            table_name=table,
            columns=[column],
            index_type="btree",
            ddl=ddl,
            estimated_cost_reduction=join["cost"] * 0.4,
            risk_level="low",
            rationale=f"Index to accelerate join operation on {table}.{column}"
        )
    
    def _extract_columns_from_filter(self, filter_str: str) -> List[str]:
        """Extract column names from filter string"""
        # Simple regex to extract column names
        # Handles: (column = value), (column > value), etc.
        columns = re.findall(r'\((\w+)\s*[=><!]', filter_str)
        return list(set(columns))  # Remove duplicates
    
    def _deduplicate_suggestions(self, suggestions: List[IndexSuggestion]) -> List[IndexSuggestion]:
        """Remove duplicate index suggestions"""
        seen = set()
        unique = []
        
        for sugg in suggestions:
            key = (sugg.table_name, tuple(sorted(sugg.columns)))
            if key not in seen:
                seen.add(key)
                unique.append(sugg)
        
        return unique
