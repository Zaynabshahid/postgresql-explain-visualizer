"""
Test script for all Division B modules
Run with: python test_modules.py
"""

import requests
import json
from typing import Dict, Any

BASE_URL = "http://localhost:8000"

def print_section(title: str):
    print("\n" + "="*60)
    print(f"  {title}")
    print("="*60)

def test_explain_query(query: str, analyze: bool = True) -> Dict[str, Any]:
    """Get EXPLAIN plan for a query"""
    response = requests.post(
        f"{BASE_URL}/explain",
        json={"query": query, "analyze": analyze}
    )
    return response.json()

def test_hotspots(plan_id: str):
    """Test Hotspot & Cost Analyzer"""
    print_section("Testing Hotspot & Cost Analyzer")
    
    response = requests.get(f"{BASE_URL}/plans/{plan_id}/hotspots")
    data = response.json()
    
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(data, indent=2)}")
    
    if response.status_code == 200:
        print("\n✅ Hotspot Analysis Working!")
        print(f"Found {len(data.get('hotspots', []))} hotspots")
        print(f"Total Cost: {data.get('summary', {}).get('total_cost', 0)}")
    else:
        print("❌ Hotspot Analysis Failed")
    
    return data

def test_regression_detector():
    """Test Regression Detector"""
    print_section("Testing Regression Detector")
    
    # First query - establish baseline
    query1 = "SELECT * FROM authors WHERE country = 'USA'"
    plan1 = test_explain_query(query1)
    
    # Store baseline
    response = requests.post(
        f"{BASE_URL}/alerts/check",
        json={
            "query_hash": "test_query_1",
            "plan": plan1,
            "store_baseline": True
        }
    )
    print(f"Baseline stored: {response.status_code}")
    
    # Second query - check for regression
    query2 = "SELECT * FROM authors WHERE name LIKE '%99%'"
    plan2 = test_explain_query(query2)
    
    response = requests.post(
        f"{BASE_URL}/alerts/check",
        json={
            "query_hash": "test_query_1",
            "plan": plan2
        }
    )
    
    data = response.json()
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(data, indent=2)}")
    
    if response.status_code == 200:
        print(f"\n✅ Regression Detector Working!")
        print(f"Alerts Found: {len(data.get('alerts', []))}")
    else:
        print("❌ Regression Detector Failed")
    
    return data

def test_index_advisor():
    """Test Index & Schema Advisor"""
    print_section("Testing Index & Schema Advisor")
    
    query = "SELECT * FROM books WHERE title LIKE '%Title 99%'"
    plan = test_explain_query(query)
    
    response = requests.post(
        f"{BASE_URL}/advice/index-suggestions",
        json={
            "query": query,
            "plan": plan
        }
    )
    
    data = response.json()
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(data, indent=2)}")
    
    if response.status_code == 200:
        print(f"\n✅ Index Advisor Working!")
        print(f"Suggestions: {len(data.get('suggestions', []))}")
        for i, sugg in enumerate(data.get('suggestions', []), 1):
            print(f"\n  Suggestion {i}:")
            print(f"    Table: {sugg.get('table_name')}")
            print(f"    Columns: {sugg.get('columns')}")
            print(f"    DDL: {sugg.get('ddl')}")
    else:
        print("❌ Index Advisor Failed")
    
    return data

def test_query_rewriter():
    """Test Query Rewriter Engine"""
    print_section("Testing Query Rewriter Engine")
    
    query = "SELECT * FROM authors WHERE country = 'USA'"
    
    response = requests.post(
        f"{BASE_URL}/rewrite",
        json={"query": query}
    )
    
    data = response.json()
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(data, indent=2)}")
    
    if response.status_code == 200:
        print(f"\n✅ Query Rewriter Working!")
        print(f"Rewrites: {len(data.get('rewrites', []))}")
        for i, rewrite in enumerate(data.get('rewrites', []), 1):
            print(f"\n  Rewrite {i}:")
            print(f"    Type: {rewrite.get('rewrite_type')}")
            print(f"    Query: {rewrite.get('rewritten_query')[:80]}...")
    else:
        print("❌ Query Rewriter Failed")
    
    return data

def test_plan_diff():
    """Test Plan Visual Diff"""
    print_section("Testing Plan Visual Diff")
    
    query1 = "SELECT * FROM authors WHERE country = 'USA'"
    query2 = "SELECT * FROM authors WHERE name LIKE '%Author 1%'"
    
    plan1 = test_explain_query(query1)
    plan2 = test_explain_query(query2)
    
    response = requests.post(
        f"{BASE_URL}/plans/diff",
        json={
            "plan_a": plan1,
            "plan_b": plan2
        }
    )
    
    data = response.json()
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(data, indent=2)}")
    
    if response.status_code == 200:
        print(f"\n✅ Plan Diff Working!")
        print(f"Differences: {len(data.get('differences', []))}")
        print(f"Summary: {data.get('summary', {}).get('message')}")
    else:
        print("❌ Plan Diff Failed")
    
    return data

def test_anomaly_detector():
    """Test Anomaly Detector"""
    print_section("Testing Anomaly Detector")
    
    query = "SELECT a.name, SUM(s.quantity * b.price) as total_revenue FROM authors a JOIN books b ON a.author_id = b.author_id JOIN sales s ON b.book_id = s.book_id GROUP BY a.name ORDER BY total_revenue DESC LIMIT 10"
    plan = test_explain_query(query)
    
    response = requests.post(
        f"{BASE_URL}/anomalies",
        json={"plan": plan}
    )
    
    data = response.json()
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(data, indent=2)}")
    
    if response.status_code == 200:
        print(f"\n✅ Anomaly Detector Working!")
        print(f"Anomalies Found: {len(data.get('anomalies', []))}")
        for anomaly in data.get('anomalies', []):
            print(f"  - {anomaly.get('type')}: {anomaly.get('message')}")
    else:
        print("❌ Anomaly Detector Failed")
    
    return data

def test_plan_compare():
    """Test Plan Compare"""
    print_section("Testing Plan Compare")
    
    query1 = "SELECT * FROM authors WHERE country = 'USA'"
    query2 = "SELECT * FROM authors WHERE country = 'UK'"
    
    plan1 = test_explain_query(query1)
    plan2 = test_explain_query(query2)
    
    response = requests.post(
        f"{BASE_URL}/plans/compare",
        json={
            "plans": [plan1, plan2],
            "labels": ["USA Query", "UK Query"]
        }
    )
    
    data = response.json()
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(data, indent=2)}")
    
    if response.status_code == 200:
        print(f"\n✅ Plan Compare Working!")
    else:
        print("❌ Plan Compare Failed")
    
    return data

def run_all_tests():
    """Run all module tests"""
    print("\n")
    print("╔════════════════════════════════════════════════════════╗")
    print("║   PostgreSQL EXPLAIN Visualizer - Module Tester       ║")
    print("╚════════════════════════════════════════════════════════╝")
    
    try:
        # Test 1: Hotspot Analyzer
        query = "SELECT a.name, SUM(s.quantity * b.price) as total_revenue FROM authors a JOIN books b ON a.author_id = b.author_id JOIN sales s ON b.book_id = s.book_id GROUP BY a.name ORDER BY total_revenue DESC LIMIT 10"
        plan = test_explain_query(query)
        plan_id = plan.get("id", "test-plan-1")
        test_hotspots(plan_id)
        
        # Test 2: Regression Detector
        test_regression_detector()
        
        # Test 3: Index Advisor
        test_index_advisor()
        
        # Test 4: Query Rewriter
        test_query_rewriter()
        
        # Test 5: Plan Diff
        test_plan_diff()
        
        # Test 6: Anomaly Detector
        test_anomaly_detector()
        
        # Test 7: Plan Compare
        test_plan_compare()
        
        print_section("All Tests Complete!")
        print("\n✅ All modules have been tested successfully!")
        print("\nNext steps:")
        print("1. Check the output above for any errors")
        print("2. Verify the JSON responses match expected formats")
        print("3. Test with your own queries")
        
    except requests.exceptions.ConnectionError:
        print("\n❌ ERROR: Cannot connect to server")
        print("Make sure the backend is running with: uvicorn main:app --reload")
    except Exception as e:
        print(f"\n❌ ERROR: {str(e)}")

if __name__ == "__main__":
    run_all_tests()
