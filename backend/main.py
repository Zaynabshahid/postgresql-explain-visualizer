import os
import json
import asyncpg
import sys
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from pydantic import BaseModel
from typing import Dict, Any, List, Optional

sys.stdout.reconfigure(line_buffering=True)
print("🚀 Loading main.py...", flush=True)

load_dotenv()
app = FastAPI(title="PG Explain Visualizer API")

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
print("✅ Analyzers loaded", flush=True)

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

# API endpoints - register directly on app
@app.get("/api/v1/health")
async def health_check():
    return {"status": "healthy", "modules": {"hotspot_analyzer": "ready", "regression_detector": "ready", "index_advisor": "ready", "query_rewriter": "ready", "plan_differ": "ready", "anomaly_detector": "ready"}, "version": "1.0.0"}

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

print("✅ All routes registered directly on app", flush=True)
print(f"✅ Registered {len([r for r in app.routes if hasattr(r, 'path') and '/api/v1' in r.path])} API routes", flush=True)
