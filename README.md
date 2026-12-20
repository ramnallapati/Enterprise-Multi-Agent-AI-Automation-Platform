
# Enterprise Multi-Agent AI Automation Platform

A production-oriented enterprise AI automation platform
powered by specialized AI agents and intelligent workflows.

## Technology Stack

- Python 3.11
- FastAPI
- LangGraph
- LangChain
- PostgreSQL
- Qdrant
- Redis
- Celery
- Streamlit
- Docker
- Pytest

## Architecture

The platform uses a modular architecture with specialized
agents coordinated by a supervisor.

Planned agents:

1. Supervisor Agent
2. Research Agent
3. Data Analyst Agent
4. Content Generation Agent
5. Automation Agent
6. Quality Assurance Agent
7. Human Approval Agent

## Project Structure

- src/api: REST API
- src/agents: Specialized agents
- src/orchestration: LangGraph workflows
- src/tools: Agent tools
- src/core: Configuration and shared infrastructure
- src/database: Persistence
- src/services: Business services
- frontend: Streamlit interface
- tests: Automated tests

## Installation

### 1. Create environment

conda create -n multiagent python=3.11 -y

conda activate multiagent

### 2. Install dependencies

pip install --upgrade pip

pip install -r requirements.txt

### 3. Configure environment

Copy .env.example to .env.

Update environment variables as needed.

### 4. Run tests

pytest

### 5. Run linting

ruff check src tests

ruff format --check src tests

### 6. Start backend

uvicorn src.main:app --reload --host 127.0.0.1 --port 8000

## API Documentation

http://127.0.0.1:8000/docs

## Health Check

http://127.0.0.1:8000/health

## Development Roadmap

The project is developed incrementally through 20 phases,
covering enterprise infrastructure, multi-agent orchestration,
security, integrations, testing and deployment.
