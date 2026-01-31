# backend/main.py
import os
import json
import asyncpg
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from models import QueryRequest, ExplainResponse

# 1. Load environment variables
load_dotenv()

app = FastAPI(title="PG Explain Visualizer API")

# 2. CORS Setup (Crucial for React Frontend interaction later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your frontend URL
    allow_methods=["*"],
    allow_headers=["*"],
)

# 3. Database Connection Helper
async def get_db_connection():
    try:
        conn = await asyncpg.connect(
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            database=os.getenv("DB_NAME"),
            host=os.getenv("DB_HOST"),
            port=int(os.getenv("DB_PORT", 5432)),
        )
        return conn
    except Exception as e:
        print(f"Database Connection Error: {e}")
        raise HTTPException(status_code=500, detail="Database connection failed")

@app.get("/")
def read_root():
    return {"status": "API is running", "service": "PostgreSQL Visualizer"}

@app.post("/explain", response_model=ExplainResponse)
async def explain_query(request: QueryRequest):
    """
    Receives a SQL query, runs EXPLAIN (ANALYZE, FORMAT JSON), 
    and returns the structured plan.
    """
    conn = await get_db_connection()
    
    try:
        # Construct the EXPLAIN command
        # [cite_start]FORMAT JSON is essential for the Visualization Engine [cite: 29, 30]
        options = ["FORMAT JSON"]
        if request.analyze:
            options.append("ANALYZE")
        if request.verbose:
            options.append("VERBOSE")
            
        explain_sql = f"EXPLAIN ({', '.join(options)}) {request.query}"
        
        # Run inside a transaction to rollback changes (safety mechanism)
        async with conn.transaction():
            # fetchval returns the first column of the first row (the JSON blob)
            raw_plan = await conn.fetchval(explain_sql)
            
            # If the query was an INSERT/UPDATE, we rollback here so data isn't actually modified
            # explicitly raising an error or relying on the context manager exit
            # For this tool, we assume 'Analyze' might commit data, 
            # so usually, we wrap in BEGIN; ... ROLLBACK; logic if strictly read-only is needed.
            # But asyncpg transaction blocks commit on successful exit.
            # To force rollback (simulate only):
            await conn.execute("ROLLBACK") 

        # Parse the JSON string into Python Dict
        plan_data = json.loads(raw_plan)

        return ExplainResponse(
            status="success",
            plan=plan_data,
            summary="Plan generated successfully"
        )

    except asyncpg.PostgresError as e:
        return ExplainResponse(status="error", error=str(e))
    except Exception as e:
        return ExplainResponse(status="error", error=f"Internal Error: {str(e)}")
    finally:
        await conn.close()
