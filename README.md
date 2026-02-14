# PostgreSQL EXPLAIN Plan Visualizer

AI-Integrated PostgreSQL EXPLAIN Plan Visualizer with advanced analysis, optimization suggestions, and multi-database support.

![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-000000?style=flat&logo=nextdotjs&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=flat&logo=postgresql&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?style=flat&logo=typescript&logoColor=white)

## Features

### Core Features

- **Query EXPLAIN Visualization** - Parse and visualize PostgreSQL EXPLAIN plans as interactive trees
- **Hotspot Analysis** - Identify costly operations and performance bottlenecks
- **Index Suggestions** - AI-powered recommendations for missing indexes
- **Query Rewriting** - Suggestions for optimized query alternatives
- **Anomaly Detection** - Detect unusual patterns in execution plans
- **Plan Comparison** - Side-by-side diff of multiple execution plans

### Advanced Features

- **Multi-Database Connections** - Manage multiple PostgreSQL targets
- **Plan Storage & Fingerprinting** - Store, index, and deduplicate plans
- **Query Simulation** - Test queries with custom GUCs and HypoPG virtual indexes
- **Action Management** - Propose, review, and execute DDL changes (CREATE INDEX, etc.)
- **CI/CD Integration** - Validate query costs in pipelines
- **Benchmarking** - Compare query performance across configurations
- **Plan Caching** - TTL-based caching with hit/miss statistics
- **Health Monitoring** - Comprehensive system health checks

## Project Structure

```
postgresql-explain-visualizer/
├── backend/                 # FastAPI backend
│   ├── main.py             # Main application & API routes
│   ├── models.py           # Pydantic models
│   ├── analyzers/          # Analysis modules
│   │   ├── hotspot_analyzer.py
│   │   ├── index_advisor.py
│   │   ├── query_rewriter.py
│   │   ├── anomaly_detector.py
│   │   ├── plan_diff.py
│   │   └── regression_detector.py
│   ├── routes/             # API route modules
│   │   ├── plan_routes.py
│   │   ├── cache_routes.py
│   │   ├── connector_routes.py
│   │   └── health_routes.py
│   └── services/           # Business logic services
│       ├── plan_cache.py
│       ├── plan_store.py
│       ├── connector_manager.py
│       └── health_inspector.py
├── frontend/               # Next.js frontend
│   └── src/
│       ├── app/           # App router pages
│       ├── components/    # React components
│       └── lib/           # API client & utilities
├── database/              # Database migrations & scripts
├── ml_engine/             # ML models (future)
└── docs/                  # Documentation
```

## Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- PostgreSQL 13+

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt

# Configure environment
# Edit .env with your PostgreSQL credentials:
# DB_USER=postgres
# DB_PASSWORD=your_password
# DB_HOST=localhost
# DB_PORT=5432
# DB_NAME=postgres

# Run the server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Backend will be available at `http://localhost:8000`

- API docs: `http://localhost:8000/docs`

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

Frontend will be available at `http://localhost:3000`

## API Endpoints

### Core APIs

| Method | Endpoint                           | Description                   |
| ------ | ---------------------------------- | ----------------------------- |
| GET    | `/`                                | Health check                  |
| POST   | `/explain`                         | Run EXPLAIN on a query        |
| POST   | `/api/v1/plans/analyze-hotspots`   | Analyze plan hotspots         |
| POST   | `/api/v1/advice/index-suggestions` | Get index suggestions         |
| POST   | `/api/v1/rewrite`                  | Get query rewrite suggestions |
| POST   | `/api/v1/plans/diff`               | Compare two plans             |
| POST   | `/api/v1/anomalies`                | Detect plan anomalies         |

### Plan Management

| Method | Endpoint               | Description     |
| ------ | ---------------------- | --------------- |
| POST   | `/api/v1/plans/ingest` | Store a plan    |
| GET    | `/api/v1/plans/{id}`   | Get stored plan |
| GET    | `/api/v1/plans`        | List plans      |
| DELETE | `/api/v1/plans/{id}`   | Delete plan     |

### Connection Targets

| Method | Endpoint                       | Description              |
| ------ | ------------------------------ | ------------------------ |
| POST   | `/api/v1/targets`              | Create connection target |
| GET    | `/api/v1/targets`              | List targets             |
| POST   | `/api/v1/targets/{id}/test`    | Test connection          |
| POST   | `/api/v1/targets/{id}/explain` | Run EXPLAIN on target    |

### Simulation & Actions

| Method | Endpoint           | Description               |
| ------ | ------------------ | ------------------------- |
| POST   | `/simulate`        | Simulate with GUCs/HypoPG |
| POST   | `/actions/propose` | Propose DDL action        |
| POST   | `/actions/execute` | Execute action            |
| POST   | `/ci/validate`     | CI/CD cost validation     |
| POST   | `/benchmark/run`   | Run benchmarks            |
| POST   | `/playground`      | Combined workflow         |

### Health & Cache

| Method | Endpoint              | Description        |
| ------ | --------------------- | ------------------ |
| GET    | `/api/v1/health`      | Quick health check |
| GET    | `/api/v1/health/full` | Full health report |
| GET    | `/api/v1/cache/stats` | Cache statistics   |

## Usage Examples

### Run EXPLAIN

```bash
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM users WHERE id = 1"}'
```

### Get Index Suggestions

```bash
curl -X POST http://localhost:8000/api/v1/advice/index-suggestions \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM orders WHERE customer_id = 5", "plan": {...}}'
```

### Simulate with Custom GUCs

```bash
curl -X POST http://localhost:8000/simulate \
  -H "Content-Type: application/json" \
  -d '{
    "query": "SELECT * FROM large_table",
    "gucs": {"work_mem": "256MB", "enable_seqscan": "off"}
  }'
```

### CI/CD Validation

```bash
curl -X POST http://localhost:8000/ci/validate \
  -H "Content-Type: application/json" \
  -d '{"query": "SELECT * FROM users", "max_cost": 1000}'
```

## Environment Variables

| Variable      | Description         | Default     |
| ------------- | ------------------- | ----------- |
| `DB_USER`     | PostgreSQL username | `postgres`  |
| `DB_PASSWORD` | PostgreSQL password | -           |
| `DB_HOST`     | PostgreSQL host     | `localhost` |
| `DB_PORT`     | PostgreSQL port     | `5432`      |
| `DB_NAME`     | PostgreSQL database | `postgres`  |

## Tech Stack

**Backend:**

- FastAPI - Modern async Python web framework
- asyncpg - Fast PostgreSQL driver
- Pydantic - Data validation
- SQLAlchemy - ORM (for local storage)

**Frontend:**

- Next.js 14 - React framework with App Router
- TypeScript - Type safety
- Tailwind CSS - Styling
- Axios - HTTP client

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
