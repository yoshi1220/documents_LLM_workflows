# Backend Server (FastAPI)

FastAPI-based backend server for the workflow automation application. Provides REST API endpoints for workflow management, asynchronous task execution via Celery, and integration with multiple LLM providers.

## Technology Stack

- **Framework**: FastAPI 0.110+
- **Language**: Python 3.11+
- **Database**: MySQL 8.0 with SQLAlchemy 2.0 ORM
- **Task Queue**: Celery 5.3 + Redis 7
- **PDF Processing**: PyPDF2, pdfplumber
- **LLM Integration**:
  - Google Gemini API (`google-genai` 1.0+)
  - OpenAI API (`openai` 1.14+)
  - Anthropic Claude API (`anthropic`)
- **Migration**: Alembic
- **Testing**: pytest, pytest-asyncio

## Directory Structure

```
server/
├── main.py                 # FastAPI application entry point
├── models.py               # Pydantic models (domain models)
├── schemas.py              # Request/Response schemas
├── database.py             # SQLAlchemy models & database connection
├── tasks.py                # Celery task definitions
├── node_executors.py       # Node execution logic (Extract, AI, Formatter)
├── requirements.txt        # Python dependencies
├── Dockerfile              # Docker image definition
├── alembic.ini             # Alembic configuration
├── alembic/                # Database migrations
│   ├── env.py              # Migration environment
│   └── versions/           # Migration scripts
└── tests/                  # Test suite
    ├── unit/               # Unit tests
    └── integration/        # Integration tests
```

## Prerequisites

- Python 3.11+
- MySQL 8.0 (via Docker or local)
- Redis 7 (via Docker or local)
- API keys for LLM providers (at least one)

## Setup

### 1. Create Virtual Environment (Windows)

```bash
# Create virtual environment
py -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Upgrade pip
python -m pip install --upgrade pip
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Environment Variables

Create a `.env` file in the project root (not in `server/` directory):

```env
# Database
DATABASE_URL=mysql+pymysql://workflow_user:workflow_password@localhost:3306/workflow_db

# Redis
REDIS_URL=redis://localhost:6379/0

# LLM API Keys
GEMINI_API_KEY=your-gemini-api-key
OPENAI_API_KEY=your-openai-api-key
ANTHROPIC_API_KEY=your-anthropic-api-key

# Application
UPLOAD_DIR=/app/uploads
MAX_UPLOAD_SIZE=10485760

# Default Models
DEFAULT_LLM_PROVIDER=gemini
DEFAULT_GEMINI_MODEL=gemini-2.0-flash
DEFAULT_OPENAI_MODEL=gpt-5
DEFAULT_ANTHROPIC_MODEL=claude-sonnet-4-5-20250929
```

### 4. Start Services

**With Docker Compose** (recommended):
```bash
# From project root
docker-compose up -d mysql redis
```

**Or use local services**:
- MySQL: Port 3306
- Redis: Port 6379

### 5. Run Database Migrations

```bash
# Apply migrations
alembic upgrade head

# Create new migration
alembic revision --autogenerate -m "description"

# Rollback last migration
alembic downgrade -1
```

## Running the Application

### Development Mode (Hot Reload)

```bash
# Start FastAPI server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Start Celery Worker

```bash
# In a separate terminal
celery -A tasks worker --loglevel=info --pool=solo
```

**Note**: `--pool=solo` is required on Windows.

### Start Celery Flower (Optional Monitoring)

```bash
celery -A tasks flower --port=5555
```

Access Flower UI at: http://localhost:5555

## API Endpoints

### Workflows

**Create Workflow**
```http
POST /workflows
Content-Type: application/json

{
  "name": "My Workflow"
}
```

**Get Workflow**
```http
GET /workflows/{workflow_id}
```

**Add Node to Workflow**
```http
POST /workflows/{workflow_id}/nodes
Content-Type: application/json

{
  "node_type": "generative_ai",
  "config": {
    "provider": "gemini",
    "model": "gemini-2.0-flash",
    "prompt": "Summarize this text",
    "temperature": 0.7,
    "max_tokens": 1000
  }
}
```

### Files

**Upload File**
```http
POST /workflows/{workflow_id}/files
Content-Type: multipart/form-data

file: <PDF file>
```

### Execution

**Run Workflow**
```http
POST /workflows/{workflow_id}/run
```

**Get Execution Status**
```http
GET /workflows/{workflow_id}/executions/{execution_id}
```

## Database Models

### workflows
- `id` (VARCHAR 36, PK) - Workflow UUID
- `name` (VARCHAR 255) - Workflow name
- `created_at`, `updated_at` (DATETIME)

### nodes
- `id` (VARCHAR 36, PK) - Node UUID
- `workflow_id` (VARCHAR 36, FK) - Parent workflow
- `node_type` (ENUM) - extract_text, generative_ai, formatter
- `config` (JSON) - Node configuration
- `order` (INT) - Execution order

### workflow_executions
- `id` (VARCHAR 36, PK) - Execution UUID
- `workflow_id` (VARCHAR 36, FK)
- `status` (ENUM) - pending, running, completed, failed
- `celery_task_id` (VARCHAR 255) - Celery task identifier
- `input_data`, `output_data` (JSON)
- `error_message` (TEXT)
- `started_at`, `completed_at`, `created_at` (DATETIME)

### uploaded_files
- `id` (VARCHAR 36, PK) - File UUID
- `workflow_id` (VARCHAR 36, FK)
- `filename`, `file_path` (VARCHAR)
- `content_type` (VARCHAR) - MIME type
- `file_size` (INT) - Bytes
- `uploaded_at` (DATETIME)

## Node Executors

### Extract Text Node

Extracts text from PDF files using pdfplumber (primary) and PyPDF2 (fallback).

**Config**:
```python
{
    "file_path": "/app/uploads/document.pdf"
}
```

**Implementation**: `node_executors.py:execute_extract_text()`

### Generative AI Node

Processes text using LLM APIs.

**Supported Providers**:
- `gemini` - Google Gemini (2.0/2.5 Flash, 2.5 Pro)
- `openai` - OpenAI GPT models
- `anthropic` - Anthropic Claude (Sonnet 4.5, Haiku 4.5)

**Config**:
```python
{
    "provider": "gemini",
    "model": "gemini-2.0-flash",
    "prompt": "Summarize the following text",
    "temperature": 0.7,
    "max_tokens": 1000
}
```

**Implementation**: `node_executors.py:execute_generative_ai()`

### Formatter Node

Applies text transformation rules.

**Config**:
```python
{
    "rules": [
        {"type": "to_uppercase"},
        {"type": "trim_whitespace"}
    ]
}
```

**Supported Rules**:
- `to_uppercase`, `to_lowercase`
- `trim_whitespace`
- `half_to_full_width`

**Implementation**: `node_executors.py:execute_formatter()`

## Celery Tasks

### Workflow Execution Flow

1. Client calls `POST /workflows/{id}/run`
2. FastAPI creates `WorkflowExecution` record (status: pending)
3. FastAPI enqueues Celery task via `tasks.execute_workflow.delay()`
4. Returns `execution_id` immediately
5. Celery worker picks up task
6. Updates status to `running`
7. Executes nodes sequentially
8. Updates status to `completed` or `failed`

### Task Definition

```python
# tasks.py
@celery_app.task(bind=True)
def execute_workflow(self, execution_id: str):
    # Load execution from database
    # Fetch workflow nodes
    # Execute nodes in order
    # Update execution status and output
    pass
```

## Development Guidelines

### Adding New Node Types

1. Define node type in `NodeType` enum (models.py)
2. Create executor function in `node_executors.py`:
   ```python
   def execute_new_node(config: dict, input_data: dict) -> dict:
       # Implementation
       return {"output_key": "output_value"}
   ```
3. Register in `tasks.py:execute_workflow()` executor mapping
4. Create Pydantic config schema in `schemas.py`
5. Add API endpoint for node configuration
6. Write unit tests

### Error Handling

- Use FastAPI's `HTTPException` for API errors
- Log all errors with appropriate severity
- Return structured error responses:
  ```python
  {
      "detail": "Error message",
      "error_code": "ERROR_CODE"
  }
  ```

### Type Hints

Always use type hints for better code quality:

```python
from typing import List, Dict, Optional
from pydantic import BaseModel

def process_data(input: Dict[str, str]) -> Optional[str]:
    ...
```

## Testing

### Unit Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=. --cov-report=html

# Run specific test file
pytest tests/unit/test_node_executors.py

# Run specific test
pytest tests/unit/test_node_executors.py::test_extract_text
```

### Integration Tests

```bash
# Requires running MySQL and Redis
pytest tests/integration/
```

### Test Structure

```python
# tests/unit/test_node_executors.py
import pytest
from node_executors import execute_generative_ai

def test_generative_ai_gemini():
    config = {
        "provider": "gemini",
        "model": "gemini-2.0-flash",
        "prompt": "Summarize",
        "temperature": 0.7
    }
    input_data = {"text": "Long text..."}

    result = execute_generative_ai(config, input_data)

    assert "text" in result
    assert len(result["text"]) > 0
```

## Debugging

### Enable Debug Logging

```python
# main.py
import logging

logging.basicConfig(level=logging.DEBUG)
```

### FastAPI Interactive Docs

Access Swagger UI at: http://localhost:8000/docs

### Database Inspection

```bash
# Connect to MySQL
mysql -h localhost -u workflow_user -pworkflow_password workflow_db

# View tables
SHOW TABLES;

# Query workflows
SELECT * FROM workflows;
```

### Celery Task Debugging

```bash
# View active tasks
celery -A tasks inspect active

# View registered tasks
celery -A tasks inspect registered

# Purge all tasks
celery -A tasks purge
```

## Common Issues

### Import Errors

Ensure you're running from the `server/` directory or adjust `PYTHONPATH`:

```bash
export PYTHONPATH="${PYTHONPATH}:${PWD}"
```

### Database Connection Issues

- Verify MySQL is running: `docker-compose ps mysql`
- Check credentials in `.env`
- Test connection: `mysql -h localhost -u workflow_user -pworkflow_password`

### Celery Task Not Running

- Ensure Redis is running: `docker-compose ps redis`
- Check Celery worker logs
- Verify task is registered: `celery -A tasks inspect registered`

### LLM API Errors

- Check API key is set correctly
- Verify model name is correct (check official docs)
- Check rate limits for your tier
- Review API response in logs

## Performance Optimization

### Database Connection Pooling

SQLAlchemy connection pool is configured in `database.py`:

```python
engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True
)
```

### Celery Concurrency

Adjust worker concurrency based on workload:

```bash
celery -A tasks worker --concurrency=4
```

### Caching

Consider implementing Redis caching for frequently accessed data:

```python
import redis
cache = redis.Redis.from_url(REDIS_URL)
```

## Security Best Practices

- **Never commit `.env` files** - Use `.env.example` as template
- **Validate all input** - Use Pydantic models
- **Sanitize file uploads** - Check file types and sizes
- **Use parameterized queries** - SQLAlchemy ORM prevents SQL injection
- **Implement rate limiting** - Use FastAPI middleware
- **Secure API keys** - Use environment variables only

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/en/20/)
- [Celery Documentation](https://docs.celeryq.dev/)
- [Alembic Documentation](https://alembic.sqlalchemy.org/)
- [Pydantic Documentation](https://docs.pydantic.dev/)
- [Google Gemini API](https://ai.google.dev/gemini-api/docs)
- [OpenAI API](https://platform.openai.com/docs/)
- [Anthropic API](https://docs.anthropic.com/)
