from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from analyzers.hotspot_analyzer import HotspotAnalyzer
from analyzers.regression_detector import RegressionDetector
from analyzers.index_advisor import IndexAdvisor
from analyzers.query_rewriter import QueryRewriter
from analyzers.plan_diff import PlanDiff
from analyzers.anomaly_detector import AnomalyDetector

router = APIRouter()

# Initialize analyzers
hotspot_analyzer = HotspotAnalyzer()
regression_detector = RegressionDetector()
index_advisor = IndexAdvisor()
query_rewriter = QueryRewriter()
plan_differ = PlanDiff()
anomaly_detector = AnomalyDetector()

# Request/Response Models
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

@router.get("/plans/{plan_id}/hotspots")
async def get_hotspots(plan_id: str):
    return {
        "message": "Use POST /api/v1/plans/analyze-hotspots with plan data",
        "plan_id": plan_id
    }

@router.post("/plans/analyze-hotspots")
async def analyze_hotspots(request: HotspotRequest):
    try:
        result = hotspot_analyzer.analyze(request.plan)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/plans/compare")
async def compare_plans(request: PlanCompareRequest):
    try:
        result = hotspot_analyzer.compare_multiple(request.plans, request.labels)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/alerts/check")
async def check_regression(request: RegressionCheckRequest):
    try:
        if request.store_baseline:
            regression_detector.store_baseline(request.query_hash, request.plan)
            return {
                "status": "baseline_stored",
                "query_hash": request.query_hash,
                "message": "Baseline plan stored successfully"
            }
        
        alerts = regression_detector.check_regression(request.query_hash, request.plan)
        return {
            "alerts": [alert.dict() for alert in alerts],
            "query_hash": request.query_hash,
            "has_regression": len(alerts) > 0
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/alerts/history/{query_hash}")
async def get_regression_history(query_hash: str, days: int = 7):
    try:
        history = regression_detector.get_trend_history(query_hash, days)
        return {
            "query_hash": query_hash,
            "history": history,
            "count": len(history)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/advice/index-suggestions")
async def get_index_suggestions(request: IndexAdviceRequest):
    try:
        suggestions = index_advisor.analyze_and_suggest(request.query, request.plan)
        return {
            "suggestions": [s.dict() for s in suggestions],
            "count": len(suggestions),
            "total_estimated_reduction": sum(s.estimated_cost_reduction for s in suggestions)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/rewrite")
async def rewrite_query(request: RewriteRequest):
    try:
        rewrites = query_rewriter.suggest_rewrites(request.query)
        return {
            "original_query": request.query,
            "rewrites": [r.dict() for r in rewrites],
            "count": len(rewrites)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/plans/diff")
async def diff_plans(request: PlanDiffRequest):
    try:
        diff_result = plan_differ.compare(request.plan_a, request.plan_b)
        return diff_result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/anomalies")
async def detect_anomalies(request: AnomalyRequest):
    try:
        anomalies = anomaly_detector.detect_anomalies(request.plan, request.query)
        return {
            "anomalies": [a.dict() for a in anomalies],
            "count": len(anomalies),
            "severity_breakdown": {
                "high": len([a for a in anomalies if a.severity == "high"]),
                "medium": len([a for a in anomalies if a.severity == "medium"]),
                "low": len([a for a in anomalies if a.severity == "low"])
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "modules": {
            "hotspot_analyzer": "ready",
            "regression_detector": "ready",
            "index_advisor": "ready",
            "query_rewriter": "ready",
            "plan_differ": "ready",
            "anomaly_detector": "ready"
        },
        "version": "1.0.0",
        "endpoints": [
            "GET /api/v1/health",
            "POST /api/v1/plans/analyze-hotspots",
            "POST /api/v1/plans/compare",
            "POST /api/v1/alerts/check",
            "GET /api/v1/alerts/history/{query_hash}",
            "POST /api/v1/advice/index-suggestions",
            "POST /api/v1/rewrite",
            "POST /api/v1/plans/diff",
            "POST /api/v1/anomalies"
        ]
    }
