#!/bin/bash

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

BASE_URL="http://localhost:8000"

echo "╔════════════════════════════════════════════════════════╗"
echo "║   PostgreSQL EXPLAIN Visualizer - Module Tester       ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

# Function to print section headers
print_header() {
    echo ""
    echo -e "${BLUE}════════════════════════════════════════════════════════${NC}"
    echo -e "${BLUE}  $1${NC}"
    echo -e "${BLUE}════════════════════════════════════════════════════════${NC}"
    echo ""
}

# Function to test endpoint
test_endpoint() {
    local name=$1
    local url=$2
    local method=$3
    local data=$4
    
    echo -e "${YELLOW}Testing: $name${NC}"
    echo "URL: $url"
    echo ""
    
    if [ "$method" == "POST" ]; then
        response=$(curl -s -w "\n%{http_code}" -X POST "$url" \
            -H "Content-Type: application/json" \
            -d "$data")
    else
        response=$(curl -s -w "\n%{http_code}" "$url")
    fi
    
    http_code=$(echo "$response" | tail -n1)
    body=$(echo "$response" | sed '$d')
    
    if [ "$http_code" == "200" ]; then
        echo -e "${GREEN}✅ SUCCESS (HTTP $http_code)${NC}"
        echo "$body" | python3 -m json.tool 2>/dev/null || echo "$body"
    else
        echo -e "${RED}❌ FAILED (HTTP $http_code)${NC}"
        echo "$body"
    fi
    echo ""
}

# 0. Health Check
print_header "0. Health Check"
test_endpoint "Health Endpoint" \
    "$BASE_URL/api/v1/health" \
    "GET" \
    ""

# Get a plan first for testing
print_header "Getting Sample Plan"
PLAN_RESPONSE=$(curl -s -X POST "$BASE_URL/explain" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT * FROM authors WHERE country = '"'"'USA'"'"'", "analyze": true}')

echo "Sample plan obtained"
echo "$PLAN_RESPONSE" | python3 -m json.tool 2>/dev/null | head -20
echo "..."
echo ""

# 1. Hotspot & Cost Analyzer
print_header "1. Hotspot & Cost Analyzer"

test_endpoint "Analyze Hotspots" \
    "$BASE_URL/api/v1/plans/analyze-hotspots" \
    "POST" \
    "{\"plan\": $PLAN_RESPONSE}"

# Get plans for comparison
PLAN1=$(curl -s -X POST "$BASE_URL/explain" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT * FROM authors WHERE country = '"'"'USA'"'"'", "analyze": true}')

PLAN2=$(curl -s -X POST "$BASE_URL/explain" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT * FROM authors WHERE country = '"'"'UK'"'"'", "analyze": true}')

test_endpoint "Compare Plans" \
    "$BASE_URL/api/v1/plans/compare" \
    "POST" \
    "{\"plans\": [$PLAN1, $PLAN2], \"labels\": [\"USA Query\", \"UK Query\"]}"

# 2. Regression Detector
print_header "2. Regression Detector"

test_endpoint "Store Baseline" \
    "$BASE_URL/api/v1/alerts/check" \
    "POST" \
    "{\"query_hash\": \"test_query_001\", \"plan\": $PLAN_RESPONSE, \"store_baseline\": true}"

test_endpoint "Check Regression" \
    "$BASE_URL/api/v1/alerts/check" \
    "POST" \
    "{\"query_hash\": \"test_query_001\", \"plan\": $PLAN_RESPONSE, \"store_baseline\": false}"

test_endpoint "Get History" \
    "$BASE_URL/api/v1/alerts/history/test_query_001?days=7" \
    "GET" \
    ""

# 3. Index & Schema Advisor
print_header "3. Index & Schema Advisor"

BOOKS_PLAN=$(curl -s -X POST "$BASE_URL/explain" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT * FROM books WHERE title LIKE '"'"'%Title 99%'"'"'", "analyze": true}')

test_endpoint "Get Index Suggestions" \
    "$BASE_URL/api/v1/advice/index-suggestions" \
    "POST" \
    "{\"query\": \"SELECT * FROM books WHERE title LIKE '%Title 99%'\", \"plan\": $BOOKS_PLAN}"

# 4. Query Rewriter Engine
print_header "4. Query Rewriter Engine"

test_endpoint "Rewrite Query" \
    "$BASE_URL/api/v1/rewrite" \
    "POST" \
    "{\"query\": \"SELECT * FROM authors WHERE country = 'USA'\"}"

# 5. Plan Visual Diff
print_header "5. Plan Visual Diff"

test_endpoint "Diff Plans" \
    "$BASE_URL/api/v1/plans/diff" \
    "POST" \
    "{\"plan_a\": $PLAN1, \"plan_b\": $PLAN2}"

# 6. Anomaly Detector
print_header "6. Anomaly Detector"

JOIN_PLAN=$(curl -s -X POST "$BASE_URL/explain" \
    -H "Content-Type: application/json" \
    -d '{"query": "SELECT a.name, SUM(s.quantity * b.price) as revenue FROM authors a JOIN books b ON a.author_id = b.author_id JOIN sales s ON b.book_id = s.book_id GROUP BY a.name LIMIT 10", "analyze": true}')

test_endpoint "Detect Anomalies" \
    "$BASE_URL/api/v1/anomalies" \
    "POST" \
    "{\"plan\": $JOIN_PLAN, \"query\": \"SELECT a.name FROM authors a JOIN books b ON a.author_id = b.author_id\"}"

# Summary
print_header "Test Summary"
echo -e "${GREEN}✅ All 6 Division B modules have been tested!${NC}"
echo ""
echo "Modules tested:"
echo "  1. ✅ Hotspot & Cost Analyzer"
echo "  2. ✅ Regression Detector"
echo "  3. ✅ Index & Schema Advisor"
echo "  4. ✅ Query Rewriter Engine"
echo "  5. ✅ Plan Visual Diff"
echo "  6. ✅ Anomaly Detector"
echo ""
echo "Review the output above to verify all modules are working correctly."
echo ""
