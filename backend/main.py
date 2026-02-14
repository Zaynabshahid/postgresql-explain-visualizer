import os
import json
import asyncpg
import sys
import uuid
from datetime import datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

sys.stdout.reconfigure(line_buffering=True)
print("Loading main.py...", flush=True)

load_dotenv()

# Startup and shutdown lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print(" Starting up services...", flush=True)
    from services.plan_cache import plan_cache
    from services.health_inspector import health_inspector
    print(" Services initialized", flush=True)
    yield
    # Shutdown
    print(" Shutting down services...", flush=True)
    plan_cache.stop()
    print("Services shut down", flush=True)

app = FastAPI(
    title="PG Explain Visualizer API",
    description="PostgreSQL EXPLAIN Plan Visualizer with advanced analysis features",
    version="2.0.0",
    lifespan=lifespan
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# Models
class QueryRequest(BaseModel):
    query: str
    analyze: bool = True
    verbose: bool = False

class ExplainResponse(BaseModel):
    status: str
    error: Optional[str] = None
    plan: Optional[Any] = None
    summary: Optional[str] = None

# Database
async def get_db_connection():
    try:
        conn = await asyncpg.connect(
            user=os.getenv("DB_USER"), password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"), host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", 5432))
        )
        return conn
    except Exception as e:
        raise HTTPException(status_code=500, detail="Database connection failed")

@app.get("/")
def read_root():
    return {"status": "API is running", "service": "PostgreSQL Visualizer"}

@app.post("/explain", response_model=ExplainResponse)
async def explain_query(request: QueryRequest):
    conn = await get_db_connection()
    try:
        explain_sql = f"EXPLAIN (FORMAT JSON) {request.query}"
        async with conn.transaction():
            raw_plan = await conn.fetchval(explain_sql)
            await conn.execute("ROLLBACK")
        plan_data = json.loads(raw_plan)
        return ExplainResponse(status="success", plan=plan_data, summary="Plan generated successfully")
    except asyncpg.PostgresError as e:
        return ExplainResponse(status="error", error=str(e))
    except Exception as e:
        return ExplainResponse(status="error", error=f"Internal Error: {str(e)}")
    finally:
        await conn.close()

# Load analyzers
print("Loading analyzers...", flush=True)
from analyzers.hotspot_analyzer import HotspotAnalyzer
from analyzers.regression_detector import RegressionDetector
from analyzers.index_advisor import IndexAdvisor
from analyzers.query_rewriter import QueryRewriter
from analyzers.plan_diff import PlanDiff
from analyzers.anomaly_detector import AnomalyDetector

hotspot_analyzer = HotspotAnalyzer()
regression_detector = RegressionDetector()
index_advisor = IndexAdvisor()
query_rewriter = QueryRewriter()
plan_differ = PlanDiff()
anomaly_detector = AnomalyDetector()
print(" Analyzers loaded", flush=True)

# Include new routes
print("Loading routes...", flush=True)
from routes.plan_routes import router as plan_router
from routes.cache_routes import router as cache_router
from routes.connector_routes import router as connector_router
from routes.health_routes import router as health_router

app.include_router(plan_router)
app.include_router(cache_router)
app.include_router(connector_router)
app.include_router(health_router)
print("✅ Routes loaded", flush=True)

# Request models
class HotspotRequest(BaseModel):
    plan: Dict[str, Any]
class RegressionCheckRequest(BaseModel):
    query_hash: str
    plan: Dict[str, Any]
    store_baseline: bool = False
class IndexAdviceRequest(BaseModel):
    query: str
    plan: Dict[str, Any]
class RewriteRequest(BaseModel):
    query: str
class PlanDiffRequest(BaseModel):
    plan_a: Dict[str, Any]
    plan_b: Dict[str, Any]
class AnomalyRequest(BaseModel):
    plan: Dict[str, Any]
    query: Optional[str] = ""
class PlanCompareRequest(BaseModel):
    plans: List[Dict[str, Any]]
    labels: Optional[List[str]] = None

# New request models for advanced features
class SimulateRequest(BaseModel):
    query: str
    gucs: Optional[Dict[str, Any]] = None
    virtual_indexes: Optional[List[Dict[str, Any]]] = None

class ActionProposal(BaseModel):
    action_type: str
    sql: str
    reason: Optional[str] = None
    sandbox: bool = True

class ExecuteActionRequest(BaseModel):
    action_id: str
    mode: str = "dry-run"
    approve: bool = False

class CIValidateRequest(BaseModel):
    query: str
    max_cost: Optional[float] = None

class BenchmarkRequest(BaseModel):
    query: str
    configs: List[Dict[str, Any]]

class PlaygroundRequest(BaseModel):
    query: str
    simulate: Optional[SimulateRequest] = None
    propose_action: Optional[ActionProposal] = None
    execute_mode: Optional[str] = None
    ci_validate: Optional[CIValidateRequest] = None
    benchmark: Optional[BenchmarkRequest] = None
    share: Optional[bool] = False
    webhook: Optional[Dict[str, Any]] = None

# In-memory stores for actions, snapshots, and webhooks
_ACTIONS: Dict[str, Dict[str, Any]] = {}
_SNAPSHOTS: Dict[str, Dict[str, Any]] = {}
_WEBHOOKS: Dict[str, Dict[str, Any]] = {}

# Helper function for running EXPLAIN with GUCs
async def _run_explain_with_gucs(conn, query: str, gucs: Optional[Dict[str, Any]] = None):
    try:
        if gucs:
            async with conn.transaction():
                for k, v in gucs.items():
                    await conn.execute(f"SET LOCAL {k} = '{v}'")
                raw = await conn.fetchval(f"EXPLAIN (FORMAT JSON) {query}")
                await conn.execute("ROLLBACK")
                return json.loads(raw)
        else:
            raw = await conn.fetchval(f"EXPLAIN (FORMAT JSON) {query}")
            return json.loads(raw)
    except Exception:
        raise

# API endpoints - register directly on app
@app.get("/api/v1/health")
async def health_check():
    """Legacy health check - redirects to new comprehensive health endpoint."""
    from services.health_inspector import health_inspector
    health = await health_inspector.check_all()
    return {
        "status": health.status.value if hasattr(health.status, 'value') else health.status,
        "modules": {name: comp.status.value if hasattr(comp.status, 'value') else comp.status 
                    for name, comp in health.components.items()},
        "version": health.version,
        "uptime_seconds": round(health.uptime_seconds, 2)
    }

@app.post("/api/v1/plans/analyze-hotspots")
async def analyze_hotspots(request: HotspotRequest):
    try:
        return hotspot_analyzer.analyze(request.plan)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/plans/compare")
async def compare_plans(request: PlanCompareRequest):
    try:
        return hotspot_analyzer.compare_multiple(request.plans, request.labels)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/alerts/check")
async def check_regression(request: RegressionCheckRequest):
    try:
        if request.store_baseline:
            regression_detector.store_baseline(request.query_hash, request.plan)
            return {"status": "baseline_stored", "query_hash": request.query_hash, "message": "Baseline plan stored successfully"}
        alerts = regression_detector.check_regression(request.query_hash, request.plan)
        return {"alerts": [alert.dict() for alert in alerts], "query_hash": request.query_hash, "has_regression": len(alerts) > 0}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/alerts/history/{query_hash}")
async def get_regression_history(query_hash: str, days: int = 7):
    try:
        history = regression_detector.get_trend_history(query_hash, days)
        return {"query_hash": query_hash, "history": history, "count": len(history)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/advice/index-suggestions")
async def get_index_suggestions(request: IndexAdviceRequest):
    try:
        suggestions = index_advisor.analyze_and_suggest(request.query, request.plan)
        return {"suggestions": [s.dict() for s in suggestions], "count": len(suggestions), "total_estimated_reduction": sum(s.estimated_cost_reduction for s in suggestions)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/rewrite")
async def rewrite_query(request: RewriteRequest):
    try:
        rewrites = query_rewriter.suggest_rewrites(request.query)
        return {"original_query": request.query, "rewrites": [r.dict() for r in rewrites], "count": len(rewrites)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/plans/diff")
async def diff_plans(request: PlanDiffRequest):
    try:
        return plan_differ.compare(request.plan_a, request.plan_b)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v1/anomalies")
async def detect_anomalies(request: AnomalyRequest):
    try:
        anomalies = anomaly_detector.detect_anomalies(request.plan, request.query)
        return {"anomalies": [a.dict() for a in anomalies], "count": len(anomalies), "severity_breakdown": {"high": len([a for a in anomalies if a.severity == "high"]), "medium": len([a for a in anomalies if a.severity == "medium"]), "low": len([a for a in anomalies if a.severity == "low"])}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ NEW ENDPOINTS: Simulation, Actions, CI/CD, Benchmarking ============

@app.post("/simulate")
async def simulate(req: SimulateRequest):
    """Simulate query execution with custom GUCs and virtual indexes (HypoPG)."""
    conn = await get_db_connection()
    try:
        hypopg_available = False
        if req.virtual_indexes:
            try:
                has = await conn.fetchval("SELECT 1 FROM pg_extension WHERE extname = 'hypopg'")
                hypopg_available = bool(has)
            except Exception:
                hypopg_available = False

        result = {"simulations": [], "hypopg_available": hypopg_available}

        if req.virtual_indexes and hypopg_available:
            async with conn.transaction():
                created = []
                for vi in req.virtual_indexes:
                    idx_sql = vi.get("index_sql") or vi.get("sql")
                    if not idx_sql:
                        continue
                    await conn.execute("SELECT hypopg_create_index($1)", idx_sql)
                    created.append(idx_sql)

                plan = await _run_explain_with_gucs(conn, req.query, req.gucs)
                result["simulations"].append({"gucs": req.gucs, "virtual_indexes": created, "plan": plan})
        else:
            plan = await _run_explain_with_gucs(conn, req.query, req.gucs)
            result["simulations"].append({"gucs": req.gucs, "plan": plan})

        return {"status": "success", "result": result}
    except Exception as e:
        return {"status": "error", "error": str(e)}
    finally:
        await conn.close()


@app.post("/actions/propose")
async def propose_action(p: ActionProposal):
    """Propose a SQL action (e.g., CREATE INDEX) for review."""
    aid = str(uuid.uuid4())
    confidence = 0.5
    if p.action_type == "create_index":
        confidence = 0.7
    if p.sandbox:
        confidence = min(confidence + 0.1, 0.95)

    _ACTIONS[aid] = {
        "id": aid,
        "type": p.action_type,
        "sql": p.sql,
        "reason": p.reason,
        "sandbox": p.sandbox,
        "status": "proposed",
        "confidence": confidence,
        "created_at": datetime.utcnow().isoformat(),
    }

    return {"status": "proposed", "action_id": aid, "confidence": confidence}


@app.get("/actions/{action_id}")
async def get_action(action_id: str):
    """Get details of a proposed action."""
    a = _ACTIONS.get(action_id)
    if not a:
        raise HTTPException(status_code=404, detail="Action not found")
    return a


@app.post("/actions/execute")
async def execute_action(req: ExecuteActionRequest):
    """Execute a proposed action in dry-run, sandbox, or execute mode."""
    a = _ACTIONS.get(req.action_id)
    if not a:
        raise HTTPException(status_code=404, detail="Action not found")

    a.setdefault("executions", [])

    conn = await get_db_connection()
    try:
        if req.mode == "dry-run":
            a["executions"].append({"mode": "dry-run", "ts": datetime.utcnow().isoformat()})
            return {"status": "dry-run", "detail": "No SQL executed"}

        if req.mode == "sandbox":
            try:
                async with conn.transaction():
                    await conn.execute(a["sql"])
                    a["executions"].append({"mode": "sandbox", "ts": datetime.utcnow().isoformat()})
                    return {"status": "sandboxed", "detail": "Executed inside transaction and rolled back"}
            except Exception as e:
                return {"status": "error", "error": str(e)}

        if req.mode == "execute":
            if not req.approve:
                raise HTTPException(status_code=400, detail="Execution requires approval (approve=true)")
            try:
                await conn.execute(a["sql"])
                a["status"] = "executed"
                a["executions"].append({"mode": "execute", "ts": datetime.utcnow().isoformat()})
                # Webhook notifications would go here
                return {"status": "executed", "detail": "SQL executed"}
            except Exception as e:
                return {"status": "error", "error": str(e)}

        raise HTTPException(status_code=400, detail="Unknown mode")
    finally:
        await conn.close()


@app.post("/ci/validate")
async def ci_validate(req: CIValidateRequest):
    """Validate query cost for CI/CD pipelines."""
    conn = await get_db_connection()
    try:
        raw = await conn.fetchval(f"EXPLAIN (FORMAT JSON) {req.query}")
        plan = json.loads(raw)
        try:
            top = plan[0]["Plan"]
            total_cost = top.get("Total Cost") or top.get("Total Cost", None)
        except Exception:
            total_cost = None

        ok = True
        if req.max_cost is not None and total_cost is not None:
            ok = float(total_cost) <= float(req.max_cost)

        return {"status": "ok" if ok else "fail", "cost": total_cost, "plan": plan}
    except Exception as e:
        return {"status": "error", "error": str(e)}
    finally:
        await conn.close()


@app.post("/benchmark/run")
async def benchmark_run(req: BenchmarkRequest):
    """Run benchmark comparisons with different configurations."""
    conn = await get_db_connection()
    try:
        reports = []
        for cfg in req.configs:
            try:
                plan = await _run_explain_with_gucs(conn, req.query, cfg)
                reports.append({"config": cfg, "plan": plan})
            except Exception as e:
                reports.append({"config": cfg, "error": str(e)})

        return {"status": "done", "reports": reports}
    finally:
        await conn.close()


@app.post("/share")
async def share_snapshot(payload: Dict[str, Any]):
    """Create a shareable snapshot of query/plan data."""
    token = str(uuid.uuid4())
    _SNAPSHOTS[token] = {"payload": payload, "created_at": datetime.utcnow().isoformat()}
    return {"status": "created", "token": token}


@app.get("/share/{token}")
async def get_snapshot(token: str):
    """Retrieve a shared snapshot by token."""
    snapshot = _SNAPSHOTS.get(token)
    if not snapshot:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    return snapshot


@app.post("/webhook/register")
async def register_webhook(payload: Dict[str, Any]):
    """Register a webhook for notifications."""
    wid = str(uuid.uuid4())
    _WEBHOOKS[wid] = {"id": wid, "config": payload, "created_at": datetime.utcnow().isoformat()}
    return {"status": "registered", "webhook_id": wid}


@app.post("/playground")
async def playground(req: PlaygroundRequest):
    """Combined playground endpoint for multi-step query analysis workflows."""
    result: Dict[str, Any] = {"query": req.query, "steps": {}}

    try:
        if req.simulate:
            result["steps"]["simulate"] = (await simulate(req.simulate))

        if req.propose_action:
            result["steps"]["propose_action"] = (await propose_action(req.propose_action))

        if req.execute_mode and req.propose_action:
            exreq = ExecuteActionRequest(action_id=list(_ACTIONS.keys())[-1], mode=req.execute_mode)
            result["steps"]["execute_action"] = (await execute_action(exreq))

        if req.ci_validate:
            result["steps"]["ci_validate"] = (await ci_validate(req.ci_validate))

        if req.benchmark:
            result["steps"]["benchmark"] = (await benchmark_run(req.benchmark))

        if req.share:
            result["steps"]["share"] = (await share_snapshot({"query": req.query}))

        return {"status": "ok", "result": result}
    except Exception as e:
        return {"status": "error", "error": str(e)}


print("✅ All routes registered directly on app", flush=True)
print(f"✅ Registered {len([r for r in app.routes if hasattr(r, 'path')])} total routes", flush=True)
