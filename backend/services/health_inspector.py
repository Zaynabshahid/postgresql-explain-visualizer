# backend/services/health_inspector.py
"""
Health & Live Inspector: Lightweight health checks, connectivity tests, and baseline explain runs.
Provides comprehensive health monitoring for the application and database connections.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
import os
import sys
import platform
import asyncpg
from pydantic import BaseModel, Field
from enum import Enum


class HealthStatus(str, Enum):
    """Health status levels."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class ComponentHealth(BaseModel):
    """Health status of a single component."""
    name: str
    status: HealthStatus = HealthStatus.UNKNOWN
    latency_ms: Optional[float] = None
    message: Optional[str] = None
    details: Dict[str, Any] = Field(default_factory=dict)
    last_check: datetime = Field(default_factory=datetime.utcnow)


class SystemHealth(BaseModel):
    """Overall system health report."""
    status: HealthStatus = HealthStatus.UNKNOWN
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    version: str = "1.0.0"
    uptime_seconds: float = 0.0
    components: Dict[str, ComponentHealth] = Field(default_factory=dict)
    summary: str = ""


class HealthInspector:
    """
    Health monitoring and inspection service.
    Provides health checks for all system components.
    """
    
    def __init__(self):
        self._start_time = datetime.utcnow()
        self._version = "1.0.0"
        self._last_full_check: Optional[SystemHealth] = None
        self._check_history: List[SystemHealth] = []
        self._max_history = 100
    
    @property
    def uptime(self) -> timedelta:
        """Get system uptime."""
        return datetime.utcnow() - self._start_time
    
    async def check_all(self) -> SystemHealth:
        """
        Run all health checks and return comprehensive status.
        
        Returns:
            SystemHealth with all component statuses
        """
        components: Dict[str, ComponentHealth] = {}
        
        # Check components in parallel
        checks = await asyncio.gather(
            self._check_api(),
            self._check_database(),
            self._check_analyzers(),
            self._check_cache(),
            self._check_storage(),
            return_exceptions=True
        )
        
        check_names = ["api", "database", "analyzers", "cache", "storage"]
        
        for name, result in zip(check_names, checks):
            if isinstance(result, Exception):
                components[name] = ComponentHealth(
                    name=name,
                    status=HealthStatus.UNHEALTHY,
                    message=str(result)
                )
            else:
                components[name] = result
        
        # Determine overall status
        statuses = [c.status for c in components.values()]
        
        if all(s == HealthStatus.HEALTHY for s in statuses):
            overall_status = HealthStatus.HEALTHY
            summary = "All systems operational"
        elif any(s == HealthStatus.UNHEALTHY for s in statuses):
            unhealthy = [n for n, c in components.items() if c.status == HealthStatus.UNHEALTHY]
            overall_status = HealthStatus.UNHEALTHY
            summary = f"Unhealthy components: {', '.join(unhealthy)}"
        elif any(s == HealthStatus.DEGRADED for s in statuses):
            degraded = [n for n, c in components.items() if c.status == HealthStatus.DEGRADED]
            overall_status = HealthStatus.DEGRADED
            summary = f"Degraded components: {', '.join(degraded)}"
        else:
            overall_status = HealthStatus.UNKNOWN
            summary = "Unable to determine system status"
        
        health = SystemHealth(
            status=overall_status,
            timestamp=datetime.utcnow(),
            version=self._version,
            uptime_seconds=self.uptime.total_seconds(),
            components=components,
            summary=summary
        )
        
        # Store in history
        self._last_full_check = health
        self._check_history.append(health)
        if len(self._check_history) > self._max_history:
            self._check_history = self._check_history[-self._max_history:]
        
        return health
    
    async def quick_check(self) -> Dict[str, Any]:
        """
        Quick health check - just API status.
        
        Returns:
            Basic health status
        """
        return {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": self._version,
            "uptime_seconds": round(self.uptime.total_seconds(), 2)
        }
    
    async def _check_api(self) -> ComponentHealth:
        """Check API health."""
        start = datetime.utcnow()
        
        try:
            # Basic checks
            details = {
                "python_version": sys.version,
                "platform": platform.platform(),
                "pid": os.getpid()
            }
            
            latency = (datetime.utcnow() - start).total_seconds() * 1000
            
            return ComponentHealth(
                name="api",
                status=HealthStatus.HEALTHY,
                latency_ms=round(latency, 2),
                message="API is responsive",
                details=details
            )
        except Exception as e:
            return ComponentHealth(
                name="api",
                status=HealthStatus.UNHEALTHY,
                message=str(e)
            )
    
    async def _check_database(self) -> ComponentHealth:
        """Check database connectivity."""
        start = datetime.utcnow()
        
        try:
            # Try to connect to database
            conn = await asyncpg.connect(
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD"),
                database=os.getenv("DB_NAME"),
                host=os.getenv("DB_HOST"),
                port=int(os.getenv("DB_PORT", 5432)),
                timeout=5
            )
            
            # Get server info
            version = await conn.fetchval("SELECT version()")
            
            # Test EXPLAIN capability
            try:
                await conn.fetchval("EXPLAIN (FORMAT JSON) SELECT 1")
                explain_capable = True
            except Exception:
                explain_capable = False
            
            await conn.close()
            
            latency = (datetime.utcnow() - start).total_seconds() * 1000
            
            status = HealthStatus.HEALTHY if explain_capable else HealthStatus.DEGRADED
            message = "Database connected" if explain_capable else "Database connected but EXPLAIN may be limited"
            
            return ComponentHealth(
                name="database",
                status=status,
                latency_ms=round(latency, 2),
                message=message,
                details={
                    "server_version": version,
                    "explain_capable": explain_capable,
                    "host": os.getenv("DB_HOST"),
                    "database": os.getenv("DB_NAME")
                }
            )
        
        except asyncpg.InvalidCatalogNameError:
            return ComponentHealth(
                name="database",
                status=HealthStatus.UNHEALTHY,
                message="Database does not exist"
            )
        except asyncpg.InvalidPasswordError:
            return ComponentHealth(
                name="database",
                status=HealthStatus.UNHEALTHY,
                message="Invalid database credentials"
            )
        except Exception as e:
            return ComponentHealth(
                name="database",
                status=HealthStatus.UNHEALTHY,
                message=f"Database connection failed: {str(e)}"
            )
    
    async def _check_analyzers(self) -> ComponentHealth:
        """Check analyzer modules health."""
        start = datetime.utcnow()
        
        try:
            analyzer_status = {}
            
            # Check each analyzer
            try:
                from analyzers.hotspot_analyzer import HotspotAnalyzer
                analyzer_status["hotspot_analyzer"] = "ready"
            except Exception as e:
                analyzer_status["hotspot_analyzer"] = f"error: {str(e)}"
            
            try:
                from analyzers.regression_detector import RegressionDetector
                analyzer_status["regression_detector"] = "ready"
            except Exception as e:
                analyzer_status["regression_detector"] = f"error: {str(e)}"
            
            try:
                from analyzers.index_advisor import IndexAdvisor
                analyzer_status["index_advisor"] = "ready"
            except Exception as e:
                analyzer_status["index_advisor"] = f"error: {str(e)}"
            
            try:
                from analyzers.query_rewriter import QueryRewriter
                analyzer_status["query_rewriter"] = "ready"
            except Exception as e:
                analyzer_status["query_rewriter"] = f"error: {str(e)}"
            
            try:
                from analyzers.plan_diff import PlanDiff
                analyzer_status["plan_diff"] = "ready"
            except Exception as e:
                analyzer_status["plan_diff"] = f"error: {str(e)}"
            
            try:
                from analyzers.anomaly_detector import AnomalyDetector
                analyzer_status["anomaly_detector"] = "ready"
            except Exception as e:
                analyzer_status["anomaly_detector"] = f"error: {str(e)}"
            
            latency = (datetime.utcnow() - start).total_seconds() * 1000
            
            # Determine status
            ready_count = sum(1 for v in analyzer_status.values() if v == "ready")
            total_count = len(analyzer_status)
            
            if ready_count == total_count:
                status = HealthStatus.HEALTHY
                message = f"All {total_count} analyzers ready"
            elif ready_count > 0:
                status = HealthStatus.DEGRADED
                message = f"{ready_count}/{total_count} analyzers ready"
            else:
                status = HealthStatus.UNHEALTHY
                message = "No analyzers available"
            
            return ComponentHealth(
                name="analyzers",
                status=status,
                latency_ms=round(latency, 2),
                message=message,
                details=analyzer_status
            )
        
        except Exception as e:
            return ComponentHealth(
                name="analyzers",
                status=HealthStatus.UNHEALTHY,
                message=f"Analyzer check failed: {str(e)}"
            )
    
    async def _check_cache(self) -> ComponentHealth:
        """Check cache health."""
        start = datetime.utcnow()
        
        try:
            from services.plan_cache import plan_cache
            
            stats = plan_cache.get_stats()
            latency = (datetime.utcnow() - start).total_seconds() * 1000
            
            # Determine status based on hit rate
            hit_rate = stats.get("hit_rate", 0)
            utilization = stats.get("utilization", 0)
            
            if utilization > 95:
                status = HealthStatus.DEGRADED
                message = f"Cache near capacity ({utilization:.1f}% utilized)"
            else:
                status = HealthStatus.HEALTHY
                message = f"Cache operational (hit rate: {hit_rate:.1f}%)"
            
            return ComponentHealth(
                name="cache",
                status=status,
                latency_ms=round(latency, 2),
                message=message,
                details=stats
            )
        
        except ImportError:
            return ComponentHealth(
                name="cache",
                status=HealthStatus.DEGRADED,
                message="Cache module not available"
            )
        except Exception as e:
            return ComponentHealth(
                name="cache",
                status=HealthStatus.UNHEALTHY,
                message=f"Cache check failed: {str(e)}"
            )
    
    async def _check_storage(self) -> ComponentHealth:
        """Check storage health."""
        start = datetime.utcnow()
        
        try:
            from services.plan_store import plan_store
            
            stats = plan_store.get_stats()
            latency = (datetime.utcnow() - start).total_seconds() * 1000
            
            return ComponentHealth(
                name="storage",
                status=HealthStatus.HEALTHY,
                latency_ms=round(latency, 2),
                message=f"Storage operational ({stats['total_plans']} plans stored)",
                details=stats
            )
        
        except ImportError:
            return ComponentHealth(
                name="storage",
                status=HealthStatus.DEGRADED,
                message="Storage module not available"
            )
        except Exception as e:
            return ComponentHealth(
                name="storage",
                status=HealthStatus.UNHEALTHY,
                message=f"Storage check failed: {str(e)}"
            )
    
    async def run_baseline_explain(self, target_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Run a baseline EXPLAIN to verify explain functionality.
        
        Args:
            target_id: Optional specific target to test
            
        Returns:
            Baseline explain result
        """
        start = datetime.utcnow()
        test_query = "SELECT 1"
        
        try:
            conn = await asyncpg.connect(
                user=os.getenv("DB_USER"),
                password=os.getenv("DB_PASSWORD"),
                database=os.getenv("DB_NAME"),
                host=os.getenv("DB_HOST"),
                port=int(os.getenv("DB_PORT", 5432)),
                timeout=10
            )
            
            # Run baseline explain
            explain_result = await conn.fetchval(f"EXPLAIN (FORMAT JSON) {test_query}")
            
            # Parse result
            import json
            plan = json.loads(explain_result)
            
            await conn.close()
            
            latency = (datetime.utcnow() - start).total_seconds() * 1000
            
            return {
                "success": True,
                "test_query": test_query,
                "latency_ms": round(latency, 2),
                "plan_summary": {
                    "node_type": plan[0]["Plan"]["Node Type"] if plan else "unknown",
                    "total_cost": plan[0]["Plan"].get("Total Cost", 0) if plan else 0
                },
                "timestamp": datetime.utcnow().isoformat()
            }
        
        except Exception as e:
            return {
                "success": False,
                "test_query": test_query,
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def check_target_health(self, target_id: str) -> ComponentHealth:
        """
        Check health of a specific connection target.
        
        Args:
            target_id: Target identifier
            
        Returns:
            ComponentHealth for the target
        """
        from services.connector_manager import connector_manager
        
        start = datetime.utcnow()
        
        result = await connector_manager.test_connection(target_id)
        latency = (datetime.utcnow() - start).total_seconds() * 1000
        
        if result["success"]:
            return ComponentHealth(
                name=f"target:{target_id}",
                status=HealthStatus.HEALTHY,
                latency_ms=round(latency, 2),
                message="Target connection successful",
                details=result
            )
        else:
            return ComponentHealth(
                name=f"target:{target_id}",
                status=HealthStatus.UNHEALTHY,
                latency_ms=round(latency, 2),
                message=result.get("error", "Connection failed"),
                details=result
            )
    
    def get_health_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent health check history.
        
        Args:
            limit: Maximum number of entries
            
        Returns:
            List of health check results
        """
        history = self._check_history[-limit:]
        return [h.model_dump() for h in history]
    
    def get_status_summary(self) -> Dict[str, Any]:
        """Get a simple status summary."""
        if self._last_full_check:
            return {
                "status": self._last_full_check.status.value,
                "last_check": self._last_full_check.timestamp.isoformat(),
                "summary": self._last_full_check.summary,
                "uptime_seconds": round(self.uptime.total_seconds(), 2)
            }
        
        return {
            "status": "unknown",
            "last_check": None,
            "summary": "No health check performed yet",
            "uptime_seconds": round(self.uptime.total_seconds(), 2)
        }


# Global instance
health_inspector = HealthInspector()
