# 🎯 Complete Postman Testing Guide

## Why Postman is Better for Testing
✅ Visual interface - see requests and responses clearly  
✅ Easy to edit JSON  
✅ Save requests for later  
✅ See formatted JSON responses  
✅ No command line needed  

---

## 📥 Setup (5 minutes)

### Step 1: Install Postman
1. Download from: https://www.postman.com/downloads/
2. Install and open Postman
3. Click "Skip" on sign-in (you don't need an account)

### Step 2: Import Collection
1. In Postman, click **Import** (top left)
2. Select **File** tab
3. Choose: `Postman_Collection.json` from backend folder
4. Click **Import**

You'll see all 7 requests in the left sidebar!

---

## 🚀 Testing Each Module

### Module 0: Health Check ✅

**What it does:** Checks if all modules are loaded

1. Click on **"0. Health Check"** in left sidebar
2. Click **Send** button (blue button top right)
3. You should see:
```json
{
  "status": "healthy",
  "modules": {
    "hotspot_analyzer": "ready",
    ...
  }
}
```

✅ **If you see this = ALL 6 modules are working!**

---

### Module 1: Hotspot & Cost Analyzer 🔥

**What it does:** Finds expensive/slow operations

**Step 1:** Get a plan first
1. Click **"1. Get EXPLAIN Plan"**
2. Click **Send**
3. **Copy the entire response** (Ctrl+A, Ctrl+C in response panel)

**Step 2:** Analyze hotspots
1. Click **"Module 1: Analyze Hotspots"**
2. In the **Body** tab, replace `{{PASTE_PLAN_HERE}}` with the plan you copied
3. Click **Send**

**✅ Success looks like:**
```json
{
  "hotspots": [
    {
      "node_type": "Seq Scan",
      "cost": 25.5,
      "time_ms": 12.3
    }
  ],
  "summary": {
    "total_cost": 25.5
  },
  "recommendations": [
    "Consider adding index on authors"
  ]
}
```

---

### Module 2: Regression Detector 📊

**What it does:** Compares query performance over time

**Step 1:** Store baseline
1. Click **"Module 2: Store Baseline"**
2. Paste the plan you got earlier
3. Click **Send**

**✅ You should see:**
```json
{
  "status": "baseline_stored",
  "message": "Baseline plan stored successfully"
}
```

---

### Module 3: Index Advisor 💡

**What it does:** Suggests which indexes to create

**Easy Test (No plan needed!):**
1. Click **"Module 3: Index Suggestions"**
2. First get a plan for books:
   - Go to "1. Get EXPLAIN Plan"
   - Change query to: `SELECT * FROM books WHERE title LIKE '%Title 99%'`
   - Click Send, copy response
3. Go back to "Module 3"
4. Paste the plan
5. Click **Send**

**✅ You should see:**
```json
{
  "suggestions": [
    {
      "table_name": "books",
      "columns": ["title"],
      "ddl": "CREATE INDEX idx_books_title ON books ...",
      "estimated_cost_reduction": 45.5
    }
  ]
}
```

**This is your proof it works! 🎉**

---

### Module 4: Query Rewriter ✏️

**What it does:** Suggests better ways to write queries

**SUPER EASY - No plan needed!**
1. Click **"Module 4: Query Rewriter"**
2. Click **Send** (it already has a query)

**✅ You should see:**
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

**If you see this = Module 4 works! ✅**

---

### Module 5: Plan Diff 📋

**What it does:** Shows differences between two plans

**Steps:**
1. Get two different plans (USA and UK queries)
2. Click **"Module 5: Plan Diff"**
3. Paste plan_a and plan_b
4. Click **Send**

**✅ You should see:**
```json
{
  "differences": [...],
  "summary": {
    "message": "Plans are similar"
  },
  "severity": "low"
}
```

---

### Module 6: Anomaly Detector 🔍

**What it does:** Finds problems in query plans

1. Get a complex plan (with JOIN)
2. Click **"Module 6: Anomaly Detector"**
3. Paste the plan
4. Click **Send**

**✅ You should see:**
```json
{
  "anomalies": [
    {
      "rule_name": "large_sequential_scan",
      "severity": "medium",
      "description": "Sequential scan on table with 1,000 rows"
    }
  ],
  "count": 1
}
```

---

## ✅ SUCCESS CHECKLIST

Mark each one as you test:

