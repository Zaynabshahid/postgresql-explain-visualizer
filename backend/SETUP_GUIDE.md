# Complete Setup Guide

## Step 1: Install Python Packages

```bash
cd /Users/macbookpro/Desktop/postgresql-explain-visualizer-1/backend
pip install -r requirements.txt
```

If you get errors, install packages individually:
```bash
pip install fastapi
pip install "uvicorn[standard]"
pip install asyncpg
pip install pydantic
pip install python-dotenv
pip install requests
```

## Step 2: Set Up PostgreSQL Database

### Option A: Using existing PostgreSQL installation

1. **Connect to PostgreSQL:**
```bash
psql -U postgres
```

2. **Create the database:**
```sql
CREATE DATABASE explain_visualizer;
\c explain_visualizer
```

3. **Create the dummy tables (run the SQL from your project description):**
```sql
-- Copy and paste all the CREATE TABLE and INSERT statements here
-- (authors, books, sales tables)
```

### Option B: Install PostgreSQL if you don't have it

**On macOS:**
```bash
brew install postgresql@16
brew services start postgresql@16
```

**On Linux:**
```bash
sudo apt-get install postgresql postgresql-contrib
sudo service postgresql start
```

**On Windows:**
Download from: https://www.postgresql.org/download/windows/

## Step 3: Configure Environment Variables

Edit the `.env` file with your PostgreSQL credentials:

```bash
DB_USER=postgres
DB_PASSWORD=your_actual_password
DB_NAME=explain_visualizer
DB_HOST=localhost
DB_PORT=5432
```

## Step 4: Create Missing Directories

```bash
mkdir -p routes
mkdir -p analyzers
touch routes/__init__.py
touch analyzers/__init__.py
```

## Step 5: Start the Server

```bash
uvicorn main:app --reload
```

You should see:
