# backend/routes/__init__.py
"""
Routes package for PostgreSQL Explain Visualizer API.
"""

from .plan_routes import router as plan_router
from .cache_routes import router as cache_router
from .connector_routes import router as connector_router
from .health_routes import router as health_router

__all__ = [
    "plan_router",
    "cache_router", 
    "connector_router",
    "health_router",
]
