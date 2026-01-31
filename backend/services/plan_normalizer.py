# backend/services/plan_normalizer.py
"""
Plan Normalizer: Canonicalizes EXPLAIN (FORMAT JSON) output into a normalized plan model.
Provides consistent structure for storage, comparison, and analysis.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field
import json
import re


class NormalizedNode(BaseModel):
    """Normalized representation of a plan node."""
    node_id: str
    node_type: str
    parent_id: Optional[str] = None
    depth: int = 0
    
    # Cost metrics
    startup_cost: float = 0.0
    total_cost: float = 0.0
    plan_rows: int = 0
    plan_width: int = 0
    
    # Actual metrics (if ANALYZE was run)
    actual_startup_time: Optional[float] = None
    actual_total_time: Optional[float] = None
    actual_rows: Optional[int] = None
    actual_loops: Optional[int] = None
    
    # Node-specific details
    relation_name: Optional[str] = None
    schema_name: Optional[str] = None
    alias: Optional[str] = None
    index_name: Optional[str] = None
    index_cond: Optional[str] = None
    filter: Optional[str] = None
    join_type: Optional[str] = None
    hash_cond: Optional[str] = None
    merge_cond: Optional[str] = None
    sort_key: Optional[List[str]] = None
    group_key: Optional[List[str]] = None
    
    # Buffer stats
    shared_hit_blocks: Optional[int] = None
    shared_read_blocks: Optional[int] = None
    shared_written_blocks: Optional[int] = None
    local_hit_blocks: Optional[int] = None
    local_read_blocks: Optional[int] = None
    local_written_blocks: Optional[int] = None
    temp_read_blocks: Optional[int] = None
    temp_written_blocks: Optional[int] = None
    
    # I/O timing
    io_read_time: Optional[float] = None
    io_write_time: Optional[float] = None
    
    # Workers
    workers_planned: Optional[int] = None
    workers_launched: Optional[int] = None
    
    # Additional properties
    extra: Dict[str, Any] = Field(default_factory=dict)
    
    # Children node IDs
    children: List[str] = Field(default_factory=list)


class NormalizedPlan(BaseModel):
    """Normalized execution plan model."""
    plan_id: str
    fingerprint: Optional[str] = None
    
    # Query info
    query_text: Optional[str] = None
    query_hash: Optional[str] = None
    
    # Plan structure
    root_node_id: str
    nodes: Dict[str, NormalizedNode] = Field(default_factory=dict)
    node_count: int = 0
    max_depth: int = 0
    
    # Aggregate metrics
    total_cost: float = 0.0
    total_time: Optional[float] = None
    planning_time: Optional[float] = None
    execution_time: Optional[float] = None
    
    # Provenance
    server_id: Optional[str] = None
    database_name: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    tags: List[str] = Field(default_factory=list)
    
    # Settings
    jit_enabled: bool = False
    parallel_workers: int = 0
    
    # Triggers
    triggers: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Original raw plan
    raw_plan: Optional[Dict[str, Any]] = None


class PlanNormalizer:
    """
    Normalizes PostgreSQL EXPLAIN (FORMAT JSON) output into a canonical model.
    """
    
    # Known node types for categorization
    SCAN_TYPES = {
        "Seq Scan", "Index Scan", "Index Only Scan", "Bitmap Heap Scan",
        "Bitmap Index Scan", "Tid Scan", "Tid Range Scan", "Subquery Scan",
        "Function Scan", "Table Function Scan", "Values Scan", "CTE Scan",
        "Named Tuplestore Scan", "WorkTable Scan", "Foreign Scan", "Custom Scan"
    }
    
    JOIN_TYPES = {
        "Nested Loop", "Hash Join", "Merge Join"
    }
    
    AGGREGATE_TYPES = {
        "Aggregate", "Group", "GroupAggregate", "HashAggregate", "MixedAggregate",
        "WindowAgg"
    }
    
    SORT_TYPES = {
        "Sort", "Incremental Sort"
    }
    
    def __init__(self):
        self._node_counter = 0
    
    def normalize(
        self,
        raw_plan: Dict[str, Any],
        query_text: Optional[str] = None,
        server_id: Optional[str] = None,
        database_name: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> NormalizedPlan:
        """
        Normalize a raw EXPLAIN (FORMAT JSON) plan into canonical form.
        
        Args:
            raw_plan: The raw JSON plan from PostgreSQL EXPLAIN
            query_text: Original query text
            server_id: Identifier for the source server
            database_name: Source database name
            tags: Optional tags for categorization
            
        Returns:
            NormalizedPlan: Canonicalized plan model
        """
        self._node_counter = 0
        
        # Handle array wrapper from EXPLAIN output
        if isinstance(raw_plan, list):
            if len(raw_plan) == 0:
                raise ValueError("Empty plan array")
            raw_plan = raw_plan[0]
        
        plan_data = raw_plan.get("Plan", {})
        
        # Generate unique plan ID
        plan_id = self._generate_plan_id()
        
        # Parse all nodes recursively
        nodes: Dict[str, NormalizedNode] = {}
        max_depth = [0]  # Use list to allow modification in nested function
        
        root_node = self._parse_node(plan_data, nodes, max_depth, depth=0)
        
        # Calculate query hash if query provided
        query_hash = None
        if query_text:
            query_hash = self._hash_query(query_text)
        
        # Extract timing information
        planning_time = raw_plan.get("Planning Time")
        execution_time = raw_plan.get("Execution Time")
        
        # Extract triggers
        triggers = raw_plan.get("Triggers", [])
        
        # Check for JIT
        jit_info = raw_plan.get("JIT", {})
        jit_enabled = bool(jit_info)
        
        # Count parallel workers
        parallel_workers = self._count_parallel_workers(nodes)
        
        normalized = NormalizedPlan(
            plan_id=plan_id,
            query_text=query_text,
            query_hash=query_hash,
            root_node_id=root_node.node_id,
            nodes={n.node_id: n for n in nodes.values()},
            node_count=len(nodes),
            max_depth=max_depth[0],
            total_cost=root_node.total_cost,
            total_time=root_node.actual_total_time,
            planning_time=planning_time,
            execution_time=execution_time,
            server_id=server_id,
            database_name=database_name,
            timestamp=datetime.utcnow(),
            tags=tags or [],
            jit_enabled=jit_enabled,
            parallel_workers=parallel_workers,
            triggers=triggers,
            raw_plan=raw_plan
        )
        
        return normalized
    
    def _parse_node(
        self,
        node_data: Dict[str, Any],
        nodes: Dict[str, NormalizedNode],
        max_depth: List[int],
        depth: int = 0,
        parent_id: Optional[str] = None
    ) -> NormalizedNode:
        """Recursively parse a plan node."""
        
        self._node_counter += 1
        node_id = f"node_{self._node_counter}"
        
        max_depth[0] = max(max_depth[0], depth)
        
        # Extract core metrics
        node = NormalizedNode(
            node_id=node_id,
            node_type=node_data.get("Node Type", "Unknown"),
            parent_id=parent_id,
            depth=depth,
            startup_cost=node_data.get("Startup Cost", 0.0),
            total_cost=node_data.get("Total Cost", 0.0),
            plan_rows=node_data.get("Plan Rows", 0),
            plan_width=node_data.get("Plan Width", 0),
            actual_startup_time=node_data.get("Actual Startup Time"),
            actual_total_time=node_data.get("Actual Total Time"),
            actual_rows=node_data.get("Actual Rows"),
            actual_loops=node_data.get("Actual Loops"),
            relation_name=node_data.get("Relation Name"),
            schema_name=node_data.get("Schema"),
            alias=node_data.get("Alias"),
            index_name=node_data.get("Index Name"),
            index_cond=node_data.get("Index Cond"),
            filter=node_data.get("Filter"),
            join_type=node_data.get("Join Type"),
            hash_cond=node_data.get("Hash Cond"),
            merge_cond=node_data.get("Merge Cond"),
            sort_key=node_data.get("Sort Key"),
            group_key=node_data.get("Group Key"),
            shared_hit_blocks=node_data.get("Shared Hit Blocks"),
            shared_read_blocks=node_data.get("Shared Read Blocks"),
            shared_written_blocks=node_data.get("Shared Written Blocks"),
            local_hit_blocks=node_data.get("Local Hit Blocks"),
            local_read_blocks=node_data.get("Local Read Blocks"),
            local_written_blocks=node_data.get("Local Written Blocks"),
            temp_read_blocks=node_data.get("Temp Read Blocks"),
            temp_written_blocks=node_data.get("Temp Written Blocks"),
            io_read_time=node_data.get("I/O Read Time"),
            io_write_time=node_data.get("I/O Write Time"),
            workers_planned=node_data.get("Workers Planned"),
            workers_launched=node_data.get("Workers Launched"),
        )
        
        # Capture additional properties not explicitly modeled
        known_keys = {
            "Node Type", "Startup Cost", "Total Cost", "Plan Rows", "Plan Width",
            "Actual Startup Time", "Actual Total Time", "Actual Rows", "Actual Loops",
            "Relation Name", "Schema", "Alias", "Index Name", "Index Cond", "Filter",
            "Join Type", "Hash Cond", "Merge Cond", "Sort Key", "Group Key",
            "Shared Hit Blocks", "Shared Read Blocks", "Shared Written Blocks",
            "Local Hit Blocks", "Local Read Blocks", "Local Written Blocks",
            "Temp Read Blocks", "Temp Written Blocks", "I/O Read Time", "I/O Write Time",
            "Workers Planned", "Workers Launched", "Plans", "Workers"
        }
        
        extra = {}
        for key, value in node_data.items():
            if key not in known_keys:
                extra[key] = value
        node.extra = extra
        
        # Process children
        children_ids = []
        
        # Main children (Plans)
        for child_data in node_data.get("Plans", []):
            child_node = self._parse_node(child_data, nodes, max_depth, depth + 1, node_id)
            children_ids.append(child_node.node_id)
        
        # Worker children
        for worker in node_data.get("Workers", []):
            if "Plans" in worker:
                for child_data in worker["Plans"]:
                    child_node = self._parse_node(child_data, nodes, max_depth, depth + 1, node_id)
                    children_ids.append(child_node.node_id)
        
        node.children = children_ids
        nodes[node_id] = node
        
        return node
    
    def _generate_plan_id(self) -> str:
        """Generate a unique plan ID."""
        import hashlib
        timestamp = datetime.utcnow().isoformat()
        import uuid
        unique = f"{timestamp}-{uuid.uuid4()}"
        return hashlib.sha256(unique.encode()).hexdigest()[:16]
    
    def _hash_query(self, query: str) -> str:
        """Generate a normalized hash of the query text."""
        import hashlib
        # Normalize: lowercase, collapse whitespace
        normalized = " ".join(query.lower().split())
        return hashlib.md5(normalized.encode()).hexdigest()
    
    def _count_parallel_workers(self, nodes: Dict[str, NormalizedNode]) -> int:
        """Count total parallel workers used in the plan."""
        max_workers = 0
        for node in nodes.values():
            if node.workers_launched:
                max_workers = max(max_workers, node.workers_launched)
        return max_workers
    
    def get_node_category(self, node_type: str) -> str:
        """Get the category of a node type."""
        if node_type in self.SCAN_TYPES:
            return "scan"
        elif node_type in self.JOIN_TYPES:
            return "join"
        elif node_type in self.AGGREGATE_TYPES:
            return "aggregate"
        elif node_type in self.SORT_TYPES:
            return "sort"
        else:
            return "other"
    
    def to_dict(self, plan: NormalizedPlan) -> Dict[str, Any]:
        """Convert a normalized plan to a dictionary for JSON serialization."""
        # Use mode='json' to ensure datetime objects are serialized as ISO strings
        return plan.model_dump(mode='json')
    
    def from_dict(self, data: Dict[str, Any]) -> NormalizedPlan:
        """Reconstruct a normalized plan from a dictionary."""
        return NormalizedPlan.model_validate(data)


# Global instance
plan_normalizer = PlanNormalizer()
