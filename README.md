# Workflow Application

A modern workflow automation application that allows users to create, configure, and execute multi-step workflows with LLM integration, text processing, and PDF text extraction capabilities.

## Features

- **Visual Workflow Builder**: Create workflows with an intuitive drag-and-drop interface powered by React Flow
- **Multiple Node Types**:
  - **Extract Text**: Extract text content from PDF files
  - **Generative AI**: Process text using LLM models (Gemini, OpenAI GPT, Anthropic Claude)
  - **Formatter**: Apply text transformation rules (uppercase, lowercase, trim, etc.)
- **Asynchronous Execution**: Non-blocking workflow execution using Celery task queue
- **Execution History**: Track workflow runs with detailed status and output data
- **File Upload**: Support for PDF file uploads with multipart/form-data
- **Real-time Monitoring**: Monitor task execution via Celery Flower dashboard

## Tech Stack

### Backend
- **Framework**: FastAPI 0.110+
- **Language**: Python 3.11+
- **Database**: MySQL 8.0 (Docker)
- **ORM**: SQLAlchemy 2.0 + PyMySQL
- **Migration**: Alembic
- **Task Queue**: Celery 5.3 + Redis 7
- **PDF Processing**: PyPDF2, pdfplumber
- **LLM SDKs**:
  - Google Gemini: `google-genai` 1.0+
  - OpenAI: `openai` 1.14+
  - Anthropic: `anthropic` latest

### Frontend
- **Framework**: React 18 + TypeScript 4.5+
- **Build Tool**: Vite 4.0
- **State Management**: TanStack Query (React Query), Zustand
- **UI Components**: shadcn/ui + Radix UI + Tailwind CSS
- **Workflow Editor**: React Flow
- **File Upload**: React Dropzone
- **Forms**: React Hook Form + Zod

### Infrastructure
- **Containerization**: Docker + Docker Compose
- **Services**: MySQL, Redis, FastAPI, Celery Worker, Celery Flower

## Architecture

```
┌──────────────┐
│   Client     │
│ (React+Vite) │
│  Port: 3000  │
└──────┬───────┘
       │ HTTP
       ▼
┌──────────────────────────────────────┐
│         FastAPI Application          │
│            Port: 8000                │
└───────┬──────────────┬───────────────┘
        │              │
        ▼              ▼
┌──────────────┐  ┌──────────────┐
│    MySQL     │  │    Redis     │
│   Port:3306  │  │  Port: 6379  │
└──────────────┘  └──────┬───────┘
                         │
                         ▼
                ┌─────────────────┐
                │  Celery Worker  │
                └─────────────────┘
```

## Prerequisites

- **Docker** and **Docker Compose**
- **Python 3.11+** (for local development)
- **Node.js 16+** (for frontend development)
- API Keys for LLM providers:
  - Google Gemini API Key (free tier available)
  - OpenAI API Key (optional)
  - Anthropic API Key (optional)

## Getting Started

### 1. Clone the Repository

```bash
git clone <repository-url>
cd documents_LLM_workflows
```

### 2. Environment Configuration

Create a `.env` file in the root directory:

```bash
cp .env.example .env
```

Edit `.env` and configure the following variables:

```env
# Database
DATABASE_URL=mysql+pymysql://workflow_user:workflow_password@mysql:3306/workflow_db

# Redis
REDIS_URL=redis://redis:6379/0

# LLM API Keys
# Google Gemini (Recommended: Free tier available)
GEMINI_API_KEY=your-gemini-api-key-here

# OpenAI (Optional: Pay-as-you-go)
OPENAI_API_KEY=your-openai-api-key-here

# Anthropic Claude (Optional: Pay-as-you-go)
ANTHROPIC_API_KEY=your-anthropic-api-key-here

# Application Settings
UPLOAD_DIR=/app/uploads
MAX_UPLOAD_SIZE=10485760  # 10MB

# Default Models
DEFAULT_LLM_PROVIDER=gemini
DEFAULT_GEMINI_MODEL=gemini-2.0-flash
DEFAULT_OPENAI_MODEL=gpt-5
DEFAULT_ANTHROPIC_MODEL=claude-sonnet-4-5-20250929
```

#### How to Get API Keys

**Google Gemini (Recommended)**:
1. Visit [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Get API Key"
4. Copy the generated key to `.env`

**Free Tier Comparison**:
| Model | RPM | RPD | Use Case |
|-------|-----|-----|----------|
| Gemini 2.0/2.5 Flash | 15 | 1,500 | General purpose |
| Gemini 2.5 Pro | 5 | 100 | Complex reasoning |

**OpenAI**: [OpenAI Platform](https://platform.openai.com/)

**Anthropic**: [Anthropic Console](https://console.anthropic.com/)

### 3. Start with Docker Compose

```bash
# Start all services
docker-compose up -d

# Check logs
docker-compose logs -f api
docker-compose logs -f celery_worker

# Stop services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

### 4. Run Database Migrations

```bash
# Apply migrations
docker-compose exec api alembic upgrade head

# Create new migration (if needed)
docker-compose exec api alembic revision --autogenerate -m "description"
```

### 5. Access the Application

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Celery Flower (Monitoring)**: http://localhost:5555

## API Endpoints

### Workflows

- `POST /workflows` - Create a new workflow
- `GET /workflows/{workflow_id}` - Get workflow details
- `POST /workflows/{workflow_id}/nodes` - Add a node to workflow

### Files

- `POST /workflows/{workflow_id}/files` - Upload a PDF file

### Execution

- `POST /workflows/{workflow_id}/run` - Execute a workflow (async)
- `GET /workflows/{workflow_id}/executions/{execution_id}` - Get execution status

## Node Types

### 1. Extract Text

Extracts text content from uploaded PDF files.

**Configuration**:
```json
{
  "file_path": "/app/uploads/document.pdf"
}
```

**Output**: `{"text": "extracted text content"}`

### 2. Generative AI

Process text using LLM models.

**Supported Providers**:
- `gemini` - Google Gemini (default, free tier)
- `openai` - OpenAI GPT models
- `anthropic` - Anthropic Claude models

**Configuration Example (Gemini)**:
```json
{
  "provider": "gemini",
  "model": "gemini-2.0-flash",
  "prompt": "Summarize the following text",
  "temperature": 0.7,
  "max_tokens": 1000
}
```

**Configuration Example (OpenAI)**:
```json
{
  "provider": "openai",
  "model": "gpt-5",
  "prompt": "Summarize the following text",
  "temperature": 0.7,
  "max_tokens": 1000
}
```

**Configuration Example (Anthropic)**:
```json
{
  "provider": "anthropic",
  "model": "claude-sonnet-4-5-20250929",
  "prompt": "Summarize the following text",
  "temperature": 0.7,
  "max_tokens": 1000
}
```

**Output**: `{"text": "generated text"}`

### 3. Formatter

Apply text transformation rules.

**Configuration**:
```json
{
  "rules": [
    {"type": "to_uppercase"},
    {"type": "trim_whitespace"},
    {"type": "half_to_full_width"}
  ]
}
```

**Supported Rules**:
- `to_uppercase` - Convert to uppercase
- `to_lowercase` - Convert to lowercase
- `trim_whitespace` - Remove leading/trailing whitespace
- `half_to_full_width` - Convert half-width to full-width characters

**Output**: `{"text": "formatted text"}`

## Development

### Backend Development

```bash
# Create virtual environment (Windows)
py -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r server/requirements.txt

# Run FastAPI with hot reload
cd server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Development

```bash
cd client

# Install dependencies
npm install

# Run dev server
npm run dev

# Build for production
npm run build
```

### Database Operations

```bash
# MySQL Console
docker-compose exec mysql mysql -u workflow_user -pworkflow_password workflow_db

# Redis Console
docker-compose exec redis redis-cli
```

## Testing

```bash
# Run unit tests
pytest

# Run with coverage
pytest --cov=server --cov-report=html

# Run integration tests
pytest tests/integration/
```

## Project Structure

```
.
├── server/                 # Backend (FastAPI)
│   ├── main.py            # Application entry point
│   ├── models.py          # Pydantic models
│   ├── schemas.py         # Request/Response schemas
│   ├── database.py        # SQLAlchemy models & DB setup
│   ├── tasks.py           # Celery tasks
│   ├── node_executors.py  # Node execution logic
│   └── alembic/           # Database migrations
│
├── client/                # Frontend (React + TypeScript)
│   ├── src/
│   │   ├── routes/        # Page components
│   │   ├── components/    # Reusable components
│   │   ├── hooks/         # Custom React hooks
│   │   ├── api.ts         # API client
│   │   └── types.ts       # TypeScript types
│   └── package.json
│
├── docker-compose.yml     # Docker services configuration
├── .env.example          # Environment variables template
└── README.md             # This file
```

## Troubleshooting

### Common Issues

**Database connection error**:
- Ensure MySQL container is running: `docker-compose ps`
- Check database credentials in `.env`

**Celery tasks not executing**:
- Check Redis is running: `docker-compose logs redis`
- Verify Celery worker logs: `docker-compose logs celery_worker`

**File upload fails**:
- Check `UPLOAD_DIR` exists and has write permissions
- Verify file size is within `MAX_UPLOAD_SIZE` limit

**LLM API errors**:
- Verify API keys are correctly set in `.env`
- Check rate limits for your API tier
- Ensure model names are correct (see official documentation)

## Contributing

1. Follow Clean Architecture and SOLID principles
2. Write comprehensive tests for new features
3. Ensure code passes linting and type checking
4. Update documentation for API changes

## License

This project is private and not licensed for public use.

## Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy 2.0 Documentation](https://docs.sqlalchemy.org/)
- [Celery Documentation](https://docs.celeryq.dev/)
- [React Flow Documentation](https://reactflow.dev/)
- [Google Gemini API](https://ai.google.dev/gemini-api/docs)
- [OpenAI API](https://platform.openai.com/docs/)
- [Anthropic API](https://docs.anthropic.com/)
