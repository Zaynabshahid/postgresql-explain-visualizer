# PostgreSQL EXPLAIN Plan Visualizer - Backend

## Division B: Analysis, Detection & Advice Module

This module implements advanced analysis features for PostgreSQL execution plans.

## Features Overview

### Analysis Features (v1.0)

1. Hotspot & Cost Analyzer
2. Regression Detector
3. Index & Schema Advisor
4. Query Rewriter Engine
5. Plan Visual Diff
6. Anomaly Detector

### Plan Management Features (v2.0)

7. Plan Normalizer - Canonicalize EXPLAIN JSON
8. Plan Fingerprinter - Structural hash generation
9. Plan Store & Index - Persistent storage with metadata
10. Plan Caching & TTL - In-memory LRU cache
11. Multi-DB Connector Manager - Connection profiles
12. Health & Live Inspector - Comprehensive health monitoring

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

## Plan Management Features

### 7. Plan Normalizer

Canonicalizes EXPLAIN (FORMAT JSON) output into a normalized plan model with consistent structure.

**Endpoints:**

- `POST /api/v1/plans/ingest` - Ingest and normalize a plan
- `GET /api/v1/plans/{id}` - Retrieve a stored plan

**Example - Ingest a Plan:**

```bash
curl -X POST http://localhost:8000/api/v1/plans/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "plan": [{"Plan": {"Node Type": "Seq Scan", "Total Cost": 35.5}}],
    "query_text": "SELECT * FROM users",
    "server_id": "prod-db-1",
    "tags": ["production", "users-table"]
  }'
```

### 8. Plan Fingerprinter

Generates structural hashes for plan deduplication and fast lookup.

**Endpoints:**

- `POST /api/v1/plans/fingerprint` - Generate a fingerprint without storing
- `GET /api/v1/plans/fingerprint/{fingerprint}/plans` - Find plans by fingerprint

**Fingerprint Levels:**

- `structural` - Node types and tree structure only
- `relational` - Includes table and index names
- `detailed` - Includes join types, filters, sort keys
- `full` - Includes all conditions

**Example:**

```bash
curl -X POST http://localhost:8000/api/v1/plans/fingerprint \
  -H "Content-Type: application/json" \
  -d '{
    "plan": [{"Plan": {"Node Type": "Seq Scan", "Relation Name": "users"}}],
    "level": "relational"
  }'
```

### 9. Plan Store & Index

Persistent storage for plans with metadata, tags, and provenance tracking.

**Endpoints:**

- `GET /api/v1/plans` - List plans with filters
- `GET /api/v1/plans/{id}` - Get a specific plan
- `DELETE /api/v1/plans/{id}` - Delete a plan
- `GET /api/v1/plans/stats` - Get storage statistics
- `POST /api/v1/plans/cleanup` - Remove expired plans

**Query Parameters for Listing:**

- `limit` - Maximum results (default: 100)
- `offset` - Pagination offset
- `server_id` - Filter by server
- `database_name` - Filter by database
- `tag` - Filter by tag
- `fingerprint` - Filter by fingerprint
- `query_hash` - Filter by query hash

**Example:**

```bash
curl "http://localhost:8000/api/v1/plans?server_id=prod-db-1&tag=production&limit=50"
```

### 10. Plan Caching & TTL

In-memory LRU cache with configurable TTL and automatic expiration.

**Endpoints:**

- `GET /api/v1/cache/stats` - Get cache statistics
- `GET /api/v1/cache/keys` - List cache keys
- `GET /api/v1/cache/get/{key}` - Get cached value
- `POST /api/v1/cache/set` - Set cache value
- `DELETE /api/v1/cache/key/{key}` - Delete cache key
- `DELETE /api/v1/cache/pattern/{pattern}` - Invalidate by pattern
- `POST /api/v1/cache/cleanup` - Cleanup expired entries
- `POST /api/v1/cache/clear` - Clear entire cache
- `GET /api/v1/cache/plan/{plan_id}` - Get cached plan
- `POST /api/v1/cache/plan/{plan_id}/warm` - Warm cache for a plan

**Example:**

```bash
# Get cache stats
curl http://localhost:8000/api/v1/cache/stats

# Invalidate all plan caches
curl -X DELETE http://localhost:8000/api/v1/cache/pattern/plan:*
```

### 11. Multi-DB Connector Manager

Manage multiple database connection profiles with secure credential storage.

**Endpoints:**

- `POST /api/v1/targets` - Create a connection target
- `PUT /api/v1/targets/{id}` - Update a target
- `GET /api/v1/targets/{id}` - Get target details
- `GET /api/v1/targets` - List all targets
- `DELETE /api/v1/targets/{id}` - Delete a target
- `POST /api/v1/targets/{id}/test` - Test connection
- `POST /api/v1/targets/{id}/explain` - Run EXPLAIN on target
- `GET /api/v1/targets/stats` - Get connector stats

**Example - Create Target:**

```bash
curl -X POST http://localhost:8000/api/v1/targets \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Production DB",
    "host": "prod-db.example.com",
    "port": 5432,
    "database": "myapp",
    "username": "readonly",
    "password": "secret123",
    "ssl_mode": "require",
    "tags": ["production", "primary"],
    "environment": "production"
  }'
```

**Example - Test Connection:**

```bash
curl -X POST http://localhost:8000/api/v1/targets/{target_id}/test
```

### 12. Health & Live Inspector

Comprehensive health monitoring with component-level status.

**Endpoints:**

- `GET /api/v1/health` - Quick health check
- `GET /api/v1/health/full` - Full component health check
- `GET /api/v1/health/live` - Kubernetes liveness probe
- `GET /api/v1/health/ready` - Kubernetes readiness probe
- `GET /api/v1/health/baseline` - Run baseline EXPLAIN test
- `GET /api/v1/health/component/{name}` - Check specific component
- `GET /api/v1/health/target/{id}` - Check target health
- `GET /api/v1/health/history` - Get health check history
- `GET /api/v1/health/summary` - Get status summary

**Components Monitored:**

- `api` - API server status
- `database` - Primary database connectivity
- `analyzers` - Analyzer modules status
- `cache` - Cache service status
- `storage` - Plan storage status

**Example:**

```bash
# Full health check
curl http://localhost:8000/api/v1/health/full

# Baseline EXPLAIN test
curl http://localhost:8000/api/v1/health/baseline
```

## Architecture

```
backend/
├── main.py                     # FastAPI application entry point
├── models.py                   # Pydantic models
├── storage.py                  # Legacy storage (deprecated)
├── requirements.txt            # Python dependencies
│
├── services/                   # Core services
│   ├── __init__.py
│   ├── plan_normalizer.py      # Plan canonicalization
│   ├── plan_fingerprinter.py   # Structural hashing
│   ├── plan_store.py           # Persistent storage (SQLite)
│   ├── plan_cache.py           # LRU cache with TTL
│   ├── connector_manager.py    # Multi-DB connections
│   └── health_inspector.py     # Health monitoring
│
├── routes/                     # API route handlers
│   ├── __init__.py
│   ├── analysis_routes.py      # Analysis endpoints
│   ├── plan_routes.py          # Plan management endpoints
│   ├── cache_routes.py         # Cache management endpoints
│   ├── connector_routes.py     # Connection target endpoints
│   └── health_routes.py        # Health check endpoints
│
└── analyzers/                  # Analysis modules
    ├── __init__.py
    ├── hotspot_analyzer.py
    ├── regression_detector.py
    ├── index_advisor.py
    ├── query_rewriter.py
    ├── plan_diff.py
    └── anomaly_detector.py
```

## Data Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                     EXPLAIN (FORMAT JSON)                        │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Plan Normalizer                               │
│  • Parse raw JSON                                                │
│  • Extract node hierarchy                                        │
│  • Standardize metrics                                           │
└─────────────────────────┬───────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────────┐
│                   Plan Fingerprinter                             │
│  • Generate structural hash                                      │
│  • Detect duplicates                                             │
│  • Index for lookup                                              │
└─────────────────────────┬───────────────────────────────────────┘
                          │
              ┌───────────┴───────────┐
              ▼                       ▼
┌─────────────────────┐   ┌─────────────────────┐
│    Plan Cache       │   │    Plan Store       │
│  • LRU eviction     │   │  • SQLite backend   │
│  • TTL expiration   │   │  • Metadata index   │
│  • Fast access      │   │  • Tag support      │
└─────────────────────┘   └─────────────────────┘
```

## API Summary

| Endpoint                    | Method | Description                 |
| --------------------------- | ------ | --------------------------- |
| `/api/v1/plans/ingest`      | POST   | Ingest and normalize a plan |
| `/api/v1/plans/{id}`        | GET    | Get a stored plan           |
| `/api/v1/plans`             | GET    | List plans with filters     |
| `/api/v1/plans/fingerprint` | POST   | Generate fingerprint        |
| `/api/v1/cache/stats`       | GET    | Cache statistics            |
| `/api/v1/targets`           | POST   | Create connection target    |
| `/api/v1/targets/{id}/test` | POST   | Test connection             |
| `/api/v1/health`            | GET    | Quick health check          |
| `/api/v1/health/full`       | GET    | Full health check           |
| `/api/v1/health/baseline`   | GET    | Baseline EXPLAIN test       |

## Environment Variables

```bash
# Database connection
DB_HOST=localhost
DB_PORT=5432
DB_NAME=postgres
DB_USER=postgres
DB_PASSWORD=your_password

# Optional: Cache configuration
CACHE_MAX_SIZE=1000
CACHE_DEFAULT_TTL=3600
```

## License

MIT License
