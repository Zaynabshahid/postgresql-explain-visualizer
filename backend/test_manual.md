# Manual Testing Guide for Division B Modules

## Prerequisites
1. Start the server: `uvicorn main:app --reload`
2. Open a new terminal for testing

## Test Each Module

### Module 1: Hotspot & Cost Analyzer

**Step 1: Get a plan first**
```bash
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM authors WHERE country = '\''USA'\''", "analyze": true}' > plan1.json
```

**Step 2: Analyze hotspots**
```bash
curl -X POST http://localhost:8000/api/v1/plans/analyze-hotspots \
  -H "Content-Type: application/json" \
  -d @plan1.json
```

**Expected**: JSON with hotspots array, summary with total_cost

**Step 3: Compare plans**
```bash
# Get second plan
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM authors WHERE country = '\''UK'\''", "analyze": true}' > plan2.json

# Compare
curl -X POST http://localhost:8000/api/v1/plans/compare \
  -H "Content-Type: application/json" \
  -d '{"plans": ['$(cat plan1.json)', '$(cat plan2.json)'], "labels": ["USA", "UK"]}'
```

**Expected**: Comparison with best_plan_index

---

### Module 2: Regression Detector

**Step 1: Store baseline**
```bash
curl -X POST http://localhost:8000/api/v1/alerts/check \
  -H "Content-Type: application/json" \
  -d '{
    "query_hash": "my_test_query",
    "plan": '$(cat plan1.json)',
    "store_baseline": true
  }'
```

**Expected**: `{"status": "baseline_stored"}`

**Step 2: Check for regression**
```bash
curl -X POST http://localhost:8000/api/v1/alerts/check \
  -H "Content-Type: application/json" \
  -d '{
    "query_hash": "my_test_query",
    "plan": '$(cat plan2.json)',
    "store_baseline": false
  }'
```

**Expected**: JSON with `alerts` array (may be empty if no regression)

**Step 3: Get history**
```bash
curl http://localhost:8000/api/v1/alerts/history/my_test_query?days=7
```

**Expected**: JSON with `history` array

---

### Module 3: Index & Schema Advisor

**Step 1: Get plan with sequential scan**
```bash
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM books WHERE title LIKE '\''%Title 99%'\''", "analyze": true}' > books_plan.json
```

**Step 2: Get suggestions**
```bash
curl -X POST http://localhost:8000/api/v1/advice/index-suggestions \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SELECT * FROM books WHERE title LIKE '"'"'%Title 99%'"'"'",
    "plan": '$(cat books_plan.json)'
  }'
```

**Expected**: JSON with `suggestions` array containing:
- table_name
- columns
- index_type
- ddl (CREATE INDEX statement)
- estimated_cost_reduction

---

### Module 4: Query Rewriter Engine

**Test: Get rewrite suggestions**
```bash
curl -X POST http://localhost:8000/api/v1/rewrite \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM authors WHERE country = '\''USA'\''"}'
```

**Expected**: JSON with `rewrites` array containing:
- rewrite_type
- rewritten_query
- rationale
- confidence

**Test with SELECT ***
```bash
curl -X POST http://localhost:8000/api/v1/rewrite \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM books WHERE price > 20 OR genre = '\''Fiction'\''"}'
```

**Expected**: Multiple rewrite suggestions

---

### Module 5: Plan Visual Diff

**Test: Compare two different plans**
```bash
curl -X POST http://localhost:8000/api/v1/plans/diff \
  -H "Content-Type: application/json" \
  -d '{
    "plan_a": '$(cat plan1.json)',
    "plan_b": '$(cat plan2.json)'
  }'
```

**Expected**: JSON with:
- differences array
- summary with message
- severity level

---

### Module 6: Anomaly Detector

**Step 1: Get complex plan**
```bash
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT a.name, SUM(s.quantity * b.price) FROM authors a JOIN books b ON a.author_id = b.author_id JOIN sales s ON b.book_id = s.book_id GROUP BY a.name ORDER BY 2 DESC LIMIT 10", "analyze": true}' > complex_plan.json
```

**Step 2: Detect anomalies**
```bash
curl -X POST http://localhost:8000/api/v1/anomalies \
  -H "Content-Type: application/json" \
  -d '{
    "plan": '$(cat complex_plan.json)',
    "query": "SELECT a.name FROM authors a"
  }'
```

**Expected**: JSON with:
- anomalies array
- count
- severity_breakdown (high/medium/low)

**Each anomaly should have:**
- rule_name
- severity
- description
- node_path
- details

---

## Verification Checklist

Copy this checklist and mark each item:

