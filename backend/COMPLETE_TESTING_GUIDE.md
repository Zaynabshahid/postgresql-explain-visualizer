# Complete Testing Guide - Step by Step

## ⚠️ IMPORTANT: Prerequisites

Before testing, make sure:

1. **PostgreSQL is running** with the dummy database
2. **Backend server is running**: `uvicorn main:app --reload`
3. **You're in the backend directory**: `cd /Users/macbookpro/Desktop/postgresql-explain-visualizer-1/backend`

---

## 🎯 EASIEST WAY: Automated Testing

### Option 1: Run Python Test Script

```bash
# Make sure you're in the backend directory
cd /Users/macbookpro/Desktop/postgresql-explain-visualizer-1/backend

# Run the test script
python test_modules.py
```

**What this does:**
- Tests all 6 modules automatically
- Shows ✅ or ❌ for each module
- Displays the JSON responses
- Takes about 30 seconds

---

### Option 2: Run Shell Script (Mac/Linux)

```bash
# Make it executable (only need to do this once)
chmod +x test_all_modules.sh

# Run it
./test_all_modules.sh
```

---

## 📝 MANUAL TESTING (Step-by-Step with Explanations)

If automated tests don't work or you want to understand each step:

### 🔹 Module 1: Hotspot & Cost Analyzer

**What it does:** Finds the slowest/most expensive parts of your query

**Step 1: Get a query plan**
```bash
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM authors WHERE country = '\''USA'\''", "analyze": true}'
```

**What happens:** Server runs EXPLAIN on your query and returns a JSON plan

**Step 2: Copy the entire JSON response** from Step 1 and save it to a file:

```bash
# Run this command (it saves the plan to plan1.json)
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM authors WHERE country = '\''USA'\''", "analyze": true}' > plan1.json
```

**Step 3: Analyze the hotspots**
```bash
curl -X POST http://localhost:8000/api/v1/plans/analyze-hotspots \
  -H "Content-Type: application/json" \
  -d @plan1.json
```

**What to look for:**
✅ You should see:
- `"hotspots"` array with expensive operations
- `"summary"` with total_cost
- `"recommendations"` array

❌ If you get error:
- Check if server is running: `curl http://localhost:8000/`
- Check if plan1.json exists: `cat plan1.json`

---

### 🔹 Module 2: Regression Detector

**What it does:** Compares query performance over time

**Step 1: Store a baseline (first-time run)**
```bash
curl -X POST http://localhost:8000/api/v1/alerts/check \
  -H "Content-Type: application/json" \
  -d '{
    "query_hash": "test_query_001",
    "plan": '$(cat plan1.json)',
    "store_baseline": true
  }'
```

**What happens:** Server stores this plan as your "baseline" for comparison

**Expected response:**
```json
{
  "status": "baseline_stored",
  "query_hash": "test_query_001",
  "message": "Baseline plan stored successfully"
}
```

**Step 2: Get a different plan to compare**
```bash
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM authors WHERE name LIKE '\''%Author 99%'\''", "analyze": true}' > plan2.json
```

**Step 3: Check for regression**
```bash
curl -X POST http://localhost:8000/api/v1/alerts/check \
  -H "Content-Type: application/json" \
  -d '{
    "query_hash": "test_query_001",
    "plan": '$(cat plan2.json)',
    "store_baseline": false
  }'
```

**What to look for:**
✅ You should see:
- `"alerts"` array (may be empty if no regression)
- Each alert has: severity, message, metric
- `"has_regression": true/false`

---

### 🔹 Module 3: Index & Schema Advisor

**What it does:** Suggests which indexes to create for better performance

**Step 1: Get a plan with sequential scan (slow operation)**
```bash
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM books WHERE title LIKE '\''%Title 99%'\''", "analyze": true}' > books_plan.json
```

**Step 2: Get index suggestions**
```bash
curl -X POST http://localhost:8000/api/v1/advice/index-suggestions \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SELECT * FROM books WHERE title LIKE '\''%Title 99%'\''",
    "plan": '$(cat books_plan.json)'
  }'
```

**What to look for:**
✅ You should see:
- `"suggestions"` array with CREATE INDEX statements
- Each suggestion has:
  - `table_name`: "books"
  - `columns`: ["title"]
  - `ddl`: "CREATE INDEX idx_books_title ON books..."
  - `estimated_cost_reduction`: some number
  - `rationale`: why this index helps

**Example of what you'll see:**
```json
{
  "suggestions": [
    {
      "table_name": "books",
      "columns": ["title"],
      "index_type": "gin",
      "ddl": "CREATE INDEX idx_books_title ON books USING gin (title gin_trgm_ops);",
      "estimated_cost_reduction": 45.5,
      "risk_level": "low",
      "rationale": "GIN index with trigram support for text pattern matching on books"
    }
  ],
  "count": 1,
  "total_estimated_reduction": 45.5
}
```

---

### 🔹 Module 4: Query Rewriter Engine

**What it does:** Suggests better ways to write your SQL query

**Test it:**
```bash
curl -X POST http://localhost:8000/api/v1/rewrite \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM authors WHERE country = '\''USA'\''"}'
```

**What to look for:**
✅ You should see:
- `"rewrites"` array with different query versions
- Each rewrite has:
  - `rewrite_type`: "limit_addition", "select_specific_columns", etc.
  - `rewritten_query`: the improved query
  - `rationale`: why this is better
  - `confidence`: "high", "medium", or "low"

**Example:**
```json
{
  "rewrites": [
    {
      "rewrite_type": "limit_addition",
      "rewritten_query": "SELECT * FROM authors WHERE country = 'USA' LIMIT 1000",
      "rationale": "Added LIMIT to prevent full table scan on large tables",
      "confidence": "high"
    }
  ]
}
```

---

### 🔹 Module 5: Plan Visual Diff

**What it does:** Shows differences between two query plans

**Test it:**
```bash
curl -X POST http://localhost:8000/api/v1/plans/diff \
  -H "Content-Type: application/json" \
  -d '{
    "plan_a": '$(cat plan1.json)',
    "plan_b": '$(cat plan2.json)'
  }'
```

**What to look for:**
✅ You should see:
- `"differences"` array showing what changed
- `"summary"` with a message like "Plan B is 45% slower"
- `"severity"`: "high", "medium", "low", or "positive"

---

### 🔹 Module 6: Anomaly Detector

**What it does:** Finds potential problems in your query plan

**Step 1: Get a complex query plan (with joins)**
```bash
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT a.name, SUM(s.quantity * b.price) as revenue FROM authors a JOIN books b ON a.author_id = b.author_id JOIN sales s ON b.book_id = s.book_id GROUP BY a.name LIMIT 10", "analyze": true}' > complex_plan.json
```

**Step 2: Detect anomalies**
```bash
curl -X POST http://localhost:8000/api/v1/anomalies \
  -H "Content-Type: application/json" \
  -d '{
    "plan": '$(cat complex_plan.json)',
    "query": "SELECT a.name FROM authors"
  }'
```

**What to look for:**
✅ You should see:
- `"anomalies"` array with potential problems
- Each anomaly has:
  - `rule_name`: type of problem
  - `severity`: "high", "medium", "low"
  - `description`: what's wrong
  - `details`: specific information

**Common anomalies it detects:**
- Sequential scans on large tables
- Nested loops processing many rows
- External sorts (spilling to disk)
- Missing statistics
- Estimation errors

---

## 🎬 QUICK START (Copy-Paste This)

If you just want to test everything quickly:

```bash
# 1. Go to backend directory
cd /Users/macbookpro/Desktop/postgresql-explain-visualizer-1/backend

# 2. Make sure server is running (in another terminal)
# uvicorn main:app --reload

# 3. Run this ONE command to test everything:
python test_modules.py
```

**That's it!** The script will test all 6 modules and show you the results.

---

## 📊 Understanding the Results

### ✅ Success looks like this:
