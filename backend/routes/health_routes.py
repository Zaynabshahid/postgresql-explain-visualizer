# backend/routes/health_routes.py
"""
Health Routes: API endpoints for health checks and system monitoring.
Implements the Health & Live Inspector endpoints.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional

router = APIRouter(prefix="/api/v1", tags=["Health"])


# Response Models
class QuickHealthResponse(BaseModel):
    """Response model for quick health check."""
    status: str
    timestamp: str
    version: str
    uptime_seconds: float


class ComponentHealthResponse(BaseModel):
    """Response model for a component's health."""
    name: str
    status: str
    latency_ms: Optional[float] = None
    message: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    last_check: str


class FullHealthResponse(BaseModel):
    """Response model for full health check."""
    status: str
    timestamp: str
    version: str
    uptime_seconds: float
    components: Dict[str, ComponentHealthResponse]
    summary: str


class BaselineExplainResponse(BaseModel):
    """Response model for baseline explain."""
    success: bool
    test_query: str
    latency_ms: Optional[float] = None
    plan_summary: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    timestamp: str


# API Endpoints
@router.get("/health", response_model=QuickHealthResponse)
async def quick_health_check():
    """
    Quick health check - lightweight endpoint for load balancers.
    
    Returns basic status without running component checks.
    """
    from services.health_inspector import health_inspector
    
    result = await health_inspector.quick_check()
    
    return QuickHealthResponse(
        status=result["status"],
        timestamp=result["timestamp"],
        version=result["version"],
        uptime_seconds=result["uptime_seconds"]
    )


@router.get("/health/full", response_model=FullHealthResponse)
async def full_health_check():
    """
    Full health check - comprehensive system status.
    
    Checks all components including database, analyzers, cache, and storage.
    """
    from services.health_inspector import health_inspector
    
    health = await health_inspector.check_all()
    
    components = {
        name: ComponentHealthResponse(
            name=comp.name,
            status=comp.status.value if hasattr(comp.status, 'value') else comp.status,
            latency_ms=comp.latency_ms,
            message=comp.message,
            details=comp.details,
            last_check=comp.last_check.isoformat()
        )
        for name, comp in health.components.items()
    }
    
    return FullHealthResponse(
        status=health.status.value if hasattr(health.status, 'value') else health.status,
        timestamp=health.timestamp.isoformat(),
        version=health.version,
        uptime_seconds=health.uptime_seconds,
        components=components,
        summary=health.summary
    )


@router.get("/health/live")
async def liveness_probe():
    """
    Kubernetes liveness probe endpoint.
    
    Returns 200 if the service is alive.
    """
    return {"status": "alive"}


@router.get("/health/ready")
async def readiness_probe():
    """
    Kubernetes readiness probe endpoint.
    
    Returns 200 if the service is ready to receive traffic.
    Checks database connectivity.
    """
    from services.health_inspector import health_inspector
    
    health = await health_inspector.check_all()
    
    # Check if critical components are healthy
    db_health = health.components.get("database")
    
    if db_health and db_health.status.value in ("healthy", "degraded"):
        return {
            "status": "ready",
            "database": db_health.status.value
        }
    
    raise HTTPException(
        status_code=503,
        detail={
            "status": "not_ready",
            "reason": "Database not available"
        }
    )


@router.get("/health/baseline", response_model=BaselineExplainResponse)
async def run_baseline_explain():
    """
    Run a baseline EXPLAIN to verify explain functionality.
    
    Executes a simple query through the explain system to verify it's working.
    """
    from services.health_inspector import health_inspector
    
    result = await health_inspector.run_baseline_explain()
    
    return BaselineExplainResponse(
        success=result["success"],
        test_query=result["test_query"],
        latency_ms=result.get("latency_ms"),
        plan_summary=result.get("plan_summary"),
        error=result.get("error"),
        timestamp=result["timestamp"]
    )


@router.get("/health/component/{component_name}")
async def check_component_health(component_name: str):
    """
    Check health of a specific component.
    
    Valid components: api, database, analyzers, cache, storage
    """
    from services.health_inspector import health_inspector
    
    health = await health_inspector.check_all()
    
    component = health.components.get(component_name)
    if not component:
        raise HTTPException(
            status_code=404,
            detail=f"Component '{component_name}' not found. Valid components: {list(health.components.keys())}"
        )
    
    return ComponentHealthResponse(
        name=component.name,
        status=component.status.value if hasattr(component.status, 'value') else component.status,
        latency_ms=component.latency_ms,
        message=component.message,
        details=component.details,
        last_check=component.last_check.isoformat()
    )


@router.get("/health/target/{target_id}")
async def check_target_health(target_id: str):
    """
    Check health of a specific connection target.
    """
    from services.health_inspector import health_inspector
    
    try:
        component = await health_inspector.check_target_health(target_id)
        
        return ComponentHealthResponse(
            name=component.name,
            status=component.status.value if hasattr(component.status, 'value') else component.status,
            latency_ms=component.latency_ms,
            message=component.message,
            details=component.details,
            last_check=component.last_check.isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health/history")
async def get_health_history(limit: int = Query(10, ge=1, le=100)):
    """
    Get recent health check history.
    """
    from services.health_inspector import health_inspector
    
    history = health_inspector.get_health_history(limit)
    
    return {
        "count": len(history),
        "history": history
    }


@router.get("/health/summary")
async def get_health_summary():
    """
    Get a simple status summary from the last health check.
    """
    from services.health_inspector import health_inspector
    
    return health_inspector.get_status_summary()
