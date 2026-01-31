# backend/models.py
from pydantic import BaseModel
from typing import Optional, Any, List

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
