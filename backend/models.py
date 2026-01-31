# backend/models.py
from pydantic import BaseModel, Field
from typing import Optional, Any, List, Dict
from datetime import datetime
from enum import Enum

class QueryRequest(BaseModel):
    query: str
    # Optional: allow user to select specific flags
    analyze: bool = True
    verbose: bool = False

class PlanNode(BaseModel):
    """Represents a single node in the visualizer tree."""
    node_type: str
    cost_total: float
    details: Any

class ExplainResponse(BaseModel):
    status: str
    error: Optional[str] = None
    # The raw JSON plan from Postgres
    plan: Optional[Any] = None
    # A summary string for the UI
    summary: Optional[str] = None

class AnalyzeRequest(BaseModel):
    query: str
    analyze: bool = True

class NodeType(str, Enum):
    SCAN = "scan"
    JOIN = "join"
    SORT = "sort"
    AGGREGATE = "aggregate"
    OTHER = "other"

class CostType(str, Enum):
    CPU = "cpu"
    IO = "io"
    MIXED = "mixed"

class Hotspot(BaseModel):
    node_id: str
    node_type: str
    cost: float
    actual_time: Optional[float] = None
    rows: int
    cost_type: CostType
    severity: str  # "high", "medium", "low"
    description: str

class PlanComparison(BaseModel):
    plan_id_1: str
    plan_id_2: str
    cost_delta: float
    time_delta: Optional[float] = None
    summary: str

class RegressionAlert(BaseModel):
    severity: str
    message: str
    metric: str
    baseline_value: float
    current_value: float
    threshold_exceeded: float

class IndexSuggestion(BaseModel):
    table_name: str
    columns: List[str]
    index_type: str  # "btree", "hash", "gin", etc.
    ddl: str
    estimated_cost_reduction: float
    risk_level: str  # "low", "medium", "high"
    rationale: str

class RewriteVariant(BaseModel):
    original_query: str
    rewritten_query: str
    rationale: str
    estimated_improvement: float
    safety_score: float  # 0-1
    diff: str

class PlanDiff(BaseModel):
    added_nodes: List[Dict[str, Any]]
    removed_nodes: List[Dict[str, Any]]
    modified_nodes: List[Dict[str, Any]]
    summary: str
    severity: str

class Anomaly(BaseModel):
    rule_name: str
    severity: str
    description: str
    node_path: str
    details: Dict[str, Any]

class QueryRewrite(BaseModel):
    rewrite_type: str
    rewritten_query: str
    rationale: str
    confidence: str
    estimated_improvement: Optional[float] = None

class StoredPlan(BaseModel):
    plan_id: str
    query: str
    plan: Dict[str, Any]
    total_cost: float
    execution_time: Optional[float] = None
    timestamp: datetime
