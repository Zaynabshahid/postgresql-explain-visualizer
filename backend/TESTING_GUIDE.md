# Testing Guide for Division B Modules

## Prerequisites

1. **Start the Backend Server**
   ```bash
   cd backend
   uvicorn main:app --reload
   ```

2. **Ensure PostgreSQL Database is Running**
   - Database should have the dummy data loaded (authors, books, sales)

## Quick Test (Automated)

Run the automated test script:
```bash
python test_modules.py
```

This will test all 7 modules and show you colored output with ✅ or ❌ indicators.

## Manual Testing with cURL

### 1. Hotspot & Cost Analyzer

```bash
# First, get a plan
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM authors WHERE country = '\''USA'\''", "analyze": true}'

# Then analyze hotspots (use the plan_id from above)
curl http://localhost:8000/plans/{plan_id}/hotspots
```

**Expected Output:**
```json
{
  "hotspots": [
    {
      "node_type": "Seq Scan",
      "cost": 25.5,
      "time_ms": 12.3,
      "table": "authors"
    }
  ],
  "summary": {
    "total_cost": 25.5,
    "slowest_node": "Seq Scan"
  }
}
```

### 2. Regression Detector

```bash
# Store baseline
curl -X POST http://localhost:8000/alerts/check \
  -H "Content-Type: application/json" \
  -d '{
    "query_hash": "test_query_1",
    "plan": {...},
    "store_baseline": true
  }'

# Check for regression
curl -X POST http://localhost:8000/alerts/check \
  -H "Content-Type: application/json" \
  -d '{
    "query_hash": "test_query_1",
    "plan": {...}
  }'
```

**Expected Output:**
```json
{
  "alerts": [
    {
      "severity": "medium",
      "message": "Query cost increased by 45.2%",
      "metric": "total_cost"
    }
  ]
}
```

### 3. Index Advisor

```bash
curl -X POST http://localhost:8000/advice/index-suggestions \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SELECT * FROM books WHERE title LIKE '\''%Title 99%'\''",
    "plan": {...}
  }'
```

**Expected Output:**
```json
{
  "suggestions": [
    {
      "table_name": "books",
      "columns": ["title"],
      "index_type": "gin",
      "ddl": "CREATE INDEX idx_books_title ON books USING gin (title gin_trgm_ops);",
      "estimated_cost_reduction": 45.5,
      "risk_level": "low"
    }
  ]
}
```

### 4. Query Rewriter

```bash
curl -X POST http://localhost:8000/rewrite \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM authors WHERE country = '\''USA'\''"}'
```

**Expected Output:**
```json
{
  "rewrites": [
    {
      "rewrite_type": "limit_addition",
      "rewritten_query": "SELECT * FROM authors WHERE country = 'USA' LIMIT 1000",
      "rationale": "Added LIMIT to prevent full table scan"
    }
  ]
}
```

### 5. Plan Diff

```bash
curl -X POST http://localhost:8000/plans/diff \
  -H "Content-Type: application/json" \
  -d '{
    "plan_a": {...},
    "plan_b": {...}
  }'
```

### 6. Anomaly Detector

```bash
curl -X POST http://localhost:8000/anomalies \
  -H "Content-Type: application/json" \
  -d '{"plan": {...}}'
```

### 7. Plan Compare

```bash
curl -X POST http://localhost:8000/plans/compare \
  -H "Content-Type: application/json" \
  -d '{
    "plans": [{...}, {...}],
    "labels": ["Query A", "Query B"]
  }'
```

## Testing with Postman

Import this collection:
1. Open Postman
2. Import > Link
3. Use: `http://localhost:8000/openapi.json`

## Verification Checklist

- [ ] Server starts without errors
- [ ] All endpoints return 200 status
- [ ] JSON responses are well-formed
- [ ] Hotspot analyzer identifies slow nodes
- [ ] Regression detector compares plans
- [ ] Index advisor suggests valid DDL
- [ ] Query rewriter produces valid SQL
- [ ] Plan diff shows differences
- [ ] Anomaly detector finds issues
- [ ] Plan compare works with multiple plans

## Common Issues

### Issue: "Cannot connect to database"
**Solution:** Check `.env` file has correct DATABASE_URL

### Issue: "Module not found"
**Solution:** Run `pip install -r requirements.txt`

### Issue: "No plan data"
**Solution:** Ensure EXPLAIN query returns JSON format

## Success Criteria

All modules are working if you see:
✅ Valid JSON responses
✅ No 500 errors
✅ Reasonable suggestions/alerts
✅ Test script completes without exceptions
