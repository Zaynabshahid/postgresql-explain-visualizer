# backend/routes/plan_routes.py
"""
Plan Routes: API endpoints for plan ingestion, storage, retrieval, and management.
Implements Plan Normalizer, Fingerprinter, Store & Index endpoints.
"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict
from typing import Dict, Any, List, Optional
from datetime import datetime

router = APIRouter(prefix="/api/v1/plans", tags=["Plans"])


# Request/Response Models
class PlanIngestRequest(BaseModel):
    """Request model for plan ingestion."""
    model_config = ConfigDict(ser_json_timedelta='iso8601')
    
    plan: Dict[str, Any]  # Raw EXPLAIN (FORMAT JSON) output
    query_text: Optional[str] = None
    server_id: Optional[str] = None
    database_name: Optional[str] = None
    tags: Optional[List[str]] = Field(default_factory=list)
    ttl_seconds: Optional[int] = None  # Optional TTL for the stored plan


class PlanIngestResponse(BaseModel):
    """Response model for plan ingestion."""
    model_config = ConfigDict(ser_json_timedelta='iso8601')
    
    plan_id: str
    fingerprint: str
    is_duplicate: bool
    similar_plans: List[str]
    normalized: Dict[str, Any]
    message: str


class StoredPlanResponse(BaseModel):
    """Response model for a stored plan."""
    plan_id: str
    fingerprint: str
    query_text: Optional[str]
    query_hash: Optional[str]
    normalized_plan: Dict[str, Any]
    raw_plan: Optional[Dict[str, Any]]
    total_cost: float
    execution_time: Optional[float]
    planning_time: Optional[float]
    node_count: int
    server_id: Optional[str]
    database_name: Optional[str]
    tags: List[str]
    created_at: str
    expires_at: Optional[str]


class PlanListResponse(BaseModel):
    """Response model for plan listing."""
    plans: List[StoredPlanResponse]
    total: int
    limit: int
    offset: int


class FingerprintRequest(BaseModel):
    """Request model for fingerprint generation."""
    plan: Dict[str, Any]
    level: str = "relational"  # structural, relational, detailed, full


class FingerprintResponse(BaseModel):
    """Response model for fingerprint generation."""
    fingerprint: str
    level: str
    similar_plans: List[str]
    is_duplicate: bool


class PlanStatsResponse(BaseModel):
    """Response model for storage statistics."""
    total_plans: int
    unique_fingerprints: int
    unique_servers: int
    unique_tags: int
    top_servers: List[Dict[str, Any]]
    top_tags: List[Dict[str, Any]]


# API Endpoints
@router.post("/ingest", response_model=PlanIngestResponse)
async def ingest_plan(request: PlanIngestRequest):
    """
    Ingest and normalize an EXPLAIN plan.
    
    - Normalizes the raw plan into canonical form
    - Generates a structural fingerprint
    - Stores the plan with metadata
    - Detects duplicates based on fingerprint
    """
    from services.plan_normalizer import plan_normalizer
    from services.plan_fingerprinter import plan_fingerprinter
    from services.plan_store import plan_store
    
    try:
        # Normalize the plan
        normalized = plan_normalizer.normalize(
            raw_plan=request.plan,
            query_text=request.query_text,
            server_id=request.server_id,
            database_name=request.database_name,
            tags=request.tags
        )
        
        # Generate fingerprint
        fingerprint = plan_fingerprinter.generate_fingerprint_from_raw(
            request.plan,
            level="relational"
        )
        
        # Check for duplicates
        similar_plans = plan_fingerprinter.find_similar_plans(fingerprint)
        is_duplicate = len(similar_plans) > 0
        
        # Store the plan
        stored = plan_store.store(
            plan_id=normalized.plan_id,
            fingerprint=fingerprint,
            normalized_plan=plan_normalizer.to_dict(normalized),
            query_text=request.query_text,
            query_hash=normalized.query_hash,
            raw_plan=request.plan,
            total_cost=normalized.total_cost,
            execution_time=normalized.execution_time,
            planning_time=normalized.planning_time,
            node_count=normalized.node_count,
            server_id=request.server_id,
            database_name=request.database_name,
            tags=request.tags,
            ttl_seconds=request.ttl_seconds
        )
        
        # Index the fingerprint
        plan_fingerprinter.index_fingerprint(fingerprint, normalized.plan_id)
        
        return PlanIngestResponse(
            plan_id=normalized.plan_id,
            fingerprint=fingerprint,
            is_duplicate=is_duplicate,
            similar_plans=similar_plans[:10],  # Limit to top 10
            normalized=plan_normalizer.to_dict(normalized),
            message="Plan ingested successfully" + (" (duplicate detected)" if is_duplicate else "")
        )
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to ingest plan: {str(e)}")


# IMPORTANT: Static routes must come BEFORE dynamic /{plan_id} route
@router.get("/stats", response_model=PlanStatsResponse)
async def get_plan_stats():
    """Get storage statistics."""
    from services.plan_store import plan_store
    
    stats = plan_store.get_stats()
    
    return PlanStatsResponse(**stats)


@router.post("/cleanup")
async def cleanup_expired():
    """Remove all expired plans."""
    from services.plan_store import plan_store
    
    removed = plan_store.cleanup_expired()
    
    return {
        "message": f"Cleaned up {removed} expired plans",
        "removed_count": removed
    }


@router.post("/fingerprint", response_model=FingerprintResponse)
async def generate_fingerprint(request: FingerprintRequest):
    """
    Generate a fingerprint for a plan without storing it.
    
    Useful for checking duplicates before ingestion.
    """
    from services.plan_fingerprinter import plan_fingerprinter
    
    try:
        fingerprint = plan_fingerprinter.generate_fingerprint_from_raw(
            request.plan,
            level=request.level
        )
        
        similar_plans = plan_fingerprinter.find_similar_plans(fingerprint)
        is_duplicate = len(similar_plans) > 0
        
        return FingerprintResponse(
            fingerprint=fingerprint,
            level=request.level,
            similar_plans=similar_plans[:10],
            is_duplicate=is_duplicate
        )
    
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate fingerprint: {str(e)}")


@router.get("/fingerprint/{fingerprint}/plans")
async def get_plans_by_fingerprint(fingerprint: str):
    """Get all plans with a specific fingerprint."""
    from services.plan_store import plan_store
    
    records = plan_store.get_by_fingerprint(fingerprint)
    
    return {
        "fingerprint": fingerprint,
        "count": len(records),
        "plan_ids": [r.plan_id for r in records]
    }


@router.get("/{plan_id}", response_model=StoredPlanResponse)
async def get_plan(plan_id: str):
    """
    Retrieve a stored plan by ID.
    
    Returns the normalized plan with all metadata.
    """
    from services.plan_store import plan_store
    
    record = plan_store.get(plan_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Plan {plan_id} not found")
    
    return StoredPlanResponse(
        plan_id=record.plan_id,
        fingerprint=record.fingerprint,
        query_text=record.query_text,
        query_hash=record.query_hash,
        normalized_plan=record.normalized_plan,
        raw_plan=record.raw_plan,
        total_cost=record.total_cost,
        execution_time=record.execution_time,
        planning_time=record.planning_time,
        node_count=record.node_count,
        server_id=record.server_id,
        database_name=record.database_name,
        tags=record.tags,
        created_at=record.created_at.isoformat(),
        expires_at=record.expires_at.isoformat() if record.expires_at else None
    )


@router.get("", response_model=PlanListResponse)
async def list_plans(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    server_id: Optional[str] = None,
    database_name: Optional[str] = None,
    tag: Optional[str] = None,
    fingerprint: Optional[str] = None,
    query_hash: Optional[str] = None
):
    """
    List stored plans with optional filters.
    
    Supports pagination and filtering by server, database, tag, fingerprint, or query hash.
    """
    from services.plan_store import plan_store
    
    try:
        if fingerprint:
            records = plan_store.get_by_fingerprint(fingerprint)
        elif query_hash:
            records = plan_store.get_by_query_hash(query_hash)
        else:
            tags = [tag] if tag else None
            records = plan_store.list_plans(
                limit=limit,
                offset=offset,
                server_id=server_id,
                database_name=database_name,
                tags=tags
            )
        
        plans = [
            StoredPlanResponse(
                plan_id=r.plan_id,
                fingerprint=r.fingerprint,
                query_text=r.query_text,
                query_hash=r.query_hash,
                normalized_plan=r.normalized_plan,
                raw_plan=r.raw_plan,
                total_cost=r.total_cost,
                execution_time=r.execution_time,
                planning_time=r.planning_time,
                node_count=r.node_count,
                server_id=r.server_id,
                database_name=r.database_name,
                tags=r.tags,
                created_at=r.created_at.isoformat(),
                expires_at=r.expires_at.isoformat() if r.expires_at else None
            )
            for r in records
        ]
        
        return PlanListResponse(
            plans=plans,
            total=len(plans),
            limit=limit,
            offset=offset
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list plans: {str(e)}")


@router.delete("/{plan_id}")
async def delete_plan(plan_id: str):
    """Delete a stored plan by ID."""
    from services.plan_store import plan_store
    from services.plan_fingerprinter import plan_fingerprinter
    from services.plan_cache import plan_cache, key_builder
    
    # Get the plan to find its fingerprint
    record = plan_store.get(plan_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Plan {plan_id} not found")
    
    # Remove from fingerprint index
    plan_fingerprinter.remove_from_index(record.fingerprint, plan_id)
    
    # Remove from cache
    plan_cache.delete(key_builder.plan_key(plan_id))
    
    # Delete from store
    plan_store.delete(plan_id)
    
    return {"message": f"Plan {plan_id} deleted successfully"}
