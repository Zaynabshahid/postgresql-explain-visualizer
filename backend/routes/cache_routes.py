# backend/routes/cache_routes.py
"""
Cache Routes: API endpoints for cache management and monitoring.
Implements Plan Caching & TTL endpoints.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional

router = APIRouter(prefix="/api/v1/cache", tags=["Cache"])


# Request/Response Models
class CacheSetRequest(BaseModel):
    """Request model for setting a cache entry."""
    key: str
    value: Any
    ttl_seconds: Optional[int] = None


class CacheEntryResponse(BaseModel):
    """Response model for a cache entry."""
    key: str
    created_at: str
    last_accessed: str
    expires_at: str
    remaining_ttl: float
    access_count: int
    is_expired: bool


class CacheStatsResponse(BaseModel):
    """Response model for cache statistics."""
    total_entries: int
    max_size: int
    utilization: float
    hits: int
    misses: int
    hit_rate: float
    evictions: int
    default_ttl: int


class CacheConfigRequest(BaseModel):
    """Request model for cache configuration."""
    default_ttl: Optional[int] = None
    max_size: Optional[int] = None


# API Endpoints
@router.get("/stats", response_model=CacheStatsResponse)
async def get_cache_stats():
    """
    Get cache statistics.
    
    Returns hit rate, utilization, and other metrics.
    """
    from services.plan_cache import plan_cache
    
    stats = plan_cache.get_stats()
    return CacheStatsResponse(**stats)


@router.get("/keys")
async def list_cache_keys(pattern: Optional[str] = None):
    """
    List all cache keys.
    
    Optionally filter by glob pattern (e.g., "plan:*").
    """
    from services.plan_cache import plan_cache
    
    keys = plan_cache.list_keys(pattern)
    
    return {
        "pattern": pattern,
        "count": len(keys),
        "keys": keys[:1000]  # Limit to prevent huge responses
    }


@router.get("/entry/{key:path}")
async def get_cache_entry_info(key: str):
    """
    Get detailed information about a cache entry.
    
    Does not return the actual value, just metadata.
    """
    from services.plan_cache import plan_cache
    
    info = plan_cache.get_entry_info(key)
    if not info:
        raise HTTPException(status_code=404, detail=f"Cache key '{key}' not found")
    
    return CacheEntryResponse(**info)


@router.get("/get/{key:path}")
async def get_cached_value(key: str):
    """
    Get a cached value by key.
    """
    from services.plan_cache import plan_cache
    
    value = plan_cache.get(key)
    if value is None:
        raise HTTPException(status_code=404, detail=f"Cache key '{key}' not found")
    
    return {
        "key": key,
        "value": value
    }


@router.post("/set")
async def set_cache_value(request: CacheSetRequest):
    """
    Set a cache value.
    """
    from services.plan_cache import plan_cache
    
    entry = plan_cache.set(request.key, request.value, request.ttl_seconds)
    
    return {
        "key": request.key,
        "message": "Value cached successfully",
        "expires_at": entry.expires_at.isoformat()
    }


@router.delete("/key/{key:path}")
async def delete_cache_key(key: str):
    """
    Delete a specific cache key.
    """
    from services.plan_cache import plan_cache
    
    deleted = plan_cache.delete(key)
    
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Cache key '{key}' not found")
    
    return {"message": f"Cache key '{key}' deleted"}


@router.delete("/pattern/{pattern:path}")
async def invalidate_pattern(pattern: str):
    """
    Invalidate all cache keys matching a pattern.
    
    Pattern supports * wildcard (e.g., "plan:*", "*:server1:*").
    """
    from services.plan_cache import plan_cache
    
    # Count keys before
    keys_before = len(plan_cache.list_keys())
    
    plan_cache.invalidate_pattern(pattern)
    
    # Count keys after
    keys_after = len(plan_cache.list_keys())
    removed = keys_before - keys_after
    
    return {
        "pattern": pattern,
        "removed_count": removed,
        "message": f"Invalidated {removed} cache entries"
    }


@router.post("/cleanup")
async def cleanup_expired_entries():
    """
    Remove all expired cache entries.
    
    This is normally done automatically, but can be triggered manually.
    """
    from services.plan_cache import plan_cache
    
    removed = plan_cache.cleanup_expired()
    
    return {
        "removed_count": removed,
        "message": f"Cleaned up {removed} expired entries"
    }


@router.post("/clear")
async def clear_cache():
    """
    Clear all cache entries.
    
    Use with caution - this removes all cached data.
    """
    from services.plan_cache import plan_cache
    
    # Get stats before clearing
    stats_before = plan_cache.get_stats()
    entries_before = stats_before["total_entries"]
    
    plan_cache.clear()
    
    return {
        "message": "Cache cleared",
        "entries_removed": entries_before
    }


@router.get("/plan/{plan_id}")
async def get_cached_plan(plan_id: str):
    """
    Get a plan from cache by ID.
    
    If not in cache, returns 404 (does not fetch from storage).
    """
    from services.plan_cache import plan_cache, key_builder
    
    key = key_builder.plan_key(plan_id)
    value = plan_cache.get(key)
    
    if value is None:
        raise HTTPException(
            status_code=404, 
            detail=f"Plan '{plan_id}' not in cache (may exist in storage)"
        )
    
    return {
        "plan_id": plan_id,
        "cached": True,
        "plan": value
    }


@router.post("/plan/{plan_id}/warm")
async def warm_cache_for_plan(plan_id: str, ttl_seconds: Optional[int] = None):
    """
    Warm the cache for a specific plan.
    
    Loads the plan from storage into cache.
    """
    from services.plan_cache import plan_cache, key_builder
    from services.plan_store import plan_store
    
    # Check if already cached
    key = key_builder.plan_key(plan_id)
    if plan_cache.exists(key):
        return {
            "plan_id": plan_id,
            "message": "Plan already in cache",
            "warmed": False
        }
    
    # Load from storage
    record = plan_store.get(plan_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Plan '{plan_id}' not found in storage")
    
    # Cache it
    plan_cache.set(key, record.normalized_plan, ttl_seconds)
    
    return {
        "plan_id": plan_id,
        "message": "Plan loaded into cache",
        "warmed": True
    }
