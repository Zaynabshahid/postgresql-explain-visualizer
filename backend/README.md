# PostgreSQL EXPLAIN Plan Visualizer - Backend

## Division B: Analysis, Detection & Advice Module

This module implements advanced analysis features for PostgreSQL execution plans.

## Features

### 1. Hotspot & Cost Analyzer
- Node-level cost breakdown
- CPU vs I/O classification
- Top-N hotspots identification
- Plan comparison

**Endpoints:**
- `GET /api/v1/plans/{id}/hotspots?top_n=10` - Get hotspots
- `POST /api/v1/plans/compare` - Compare two plans

### 2. Regression Detector
- Baseline comparisons
- Regression scoring
- Trend history
- Rule-based thresholds

**Endpoint:**
- `POST /api/v1/alerts/check` - Check for regressions

### 3. Index & Schema Advisor
- Concrete DDL suggestions
- Partial and expression indexes
- Estimated cost delta
- Risk assessment

**Endpoint:**
- `POST /api/v1/advice/index-suggestions` - Get index recommendations

### 4. Query Rewriter Engine
- Safe query variants
- Rationale and SQL diffs
- Performance estimates
- Safety scores

**Endpoint:**
- `POST /api/v1/rewrite` - Get rewritten queries

### 5. Plan Visual Diff
- Node-to-node diff
- Semantic summary
- Severity tags

**Endpoint:**
- `POST /api/v1/plans/diff` - Diff two plans

### 6. Anomaly Detector
- Rule-based anomaly detection
- Unexpected plan shapes
- Estimate deltas
- Performance anti-patterns

**Endpoint:**
- `GET /api/v1/anomalies?plan_id={id}` - Detect anomalies

## Installation

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\Activate
pip install -r requirements.txt
```

## Configuration

Update `.env` file with your PostgreSQL credentials.

## Running

```bash
uvicorn main:app --reload
```

API docs available at: `http://localhost:8000/docs`

## Example Usage

### Check for Regressions
```bash
curl -X POST http://localhost:8000/api/v1/alerts/check \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SELECT * FROM authors WHERE country = '\''USA'\''",
    "analyze": true
  }'
```

### Get Index Suggestions
```bash
curl -X POST http://localhost:8000/api/v1/advice/index-suggestions \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SELECT * FROM books WHERE title LIKE '\''%Title 99%'\''",
    "analyze": true
  }'
```

### Rewrite Query
```bash
curl -X POST http://localhost:8000/api/v1/rewrite \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SELECT * FROM authors WHERE author_id NOT IN (SELECT author_id FROM books)",
    "analyze": false
  }'
```

### Detect Anomalies
```bash
curl "http://localhost:8000/api/v1/anomalies?query=SELECT%20*%20FROM%20authors"
```

## Architecture

