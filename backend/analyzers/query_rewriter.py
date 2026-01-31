from typing import List
import re

class QueryRewrite:
    def __init__(self, rewrite_type, rewritten_query, rationale, confidence, estimated_improvement=None):
        self.rewrite_type = rewrite_type
        self.rewritten_query = rewritten_query
        self.rationale = rationale
        self.confidence = confidence
        self.estimated_improvement = estimated_improvement
    def dict(self):
        return {"rewrite_type": self.rewrite_type, "rewritten_query": self.rewritten_query, "rationale": self.rationale, "confidence": self.confidence, "estimated_improvement": self.estimated_improvement}

class QueryRewriter:
    def suggest_rewrites(self, query: str) -> List:
        rewrites = []
        if "LIMIT" not in query.upper():
            rewrites.append(QueryRewrite("limit_addition", f"{query.rstrip(';')} LIMIT 1000", "Added LIMIT to prevent full table scan", "high", 30.0))
        if re.search(r'SELECT\s+\*', query, re.IGNORECASE):
            rewrites.append(QueryRewrite("select_specific_columns", query.replace("SELECT *", "SELECT [columns]"), "Select specific columns", "medium", 15.0))
        return rewrites
