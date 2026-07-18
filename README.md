# finstack-ai

Finstack AI is a multi-agent financial analyst platform designed for Indian listed companies (NSE/BSE).
It coordinates specialized agents using LangGraph to perform financial research, analyze filings, and process market data.
The system provides a FastAPI-powered backend with caching, indexing, and advanced retrieval capabilities.

## Architecture

- **Backend**: FastAPI Web API (`api/`) running on Python, exposing REST endpoints and SSE streams on port `8000`.
- **Frontend**: Next.js 16/React Web App (`web/`) utilizing the **"Research Desk"** aesthetic. Features real-time Progressive SSE stream bindings and a filings RAG Q&A interface on port `3000`.

---

## Local Development & Docker Compose Setup

To start the complete application stack (FastAPI Backend, Next.js Frontend, and Redis Caching Server) locally using Docker:

1. **Verify your environment secrets**:
   Create a `.env` file in the root directory (based on `.env.example`):
   ```env
   GROQ_API_KEY=your-groq-api-key
   NEWS_API_KEY=your-news-api-key
   REDIS_URL=redis://redis:6379
   ```

2. **Launch the containers**:
   Run the following command in the project root:
   ```bash
   docker-compose up --build
   ```

3. **Access the services**:
   - **FastAPI API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
   - **Next.js Research Desk UI**: [http://localhost:3000](http://localhost:3000)

---

## Direct Environment Development (Direct Process Executions)

If running the services directly on your host machine without Docker containers:

### 1. Pre-requisites & Setup
Ensure dependencies are installed for both environments:
- **Backend**: Activating `.venv` and running:
  ```bash
  pip install -r requirements.txt
  ```
- **Frontend**: Moving to `web/` and running:
  ```bash
  npm install
  ```

### 2. Run Backend
From the root folder:
```powershell
.venv\Scripts\uvicorn api.main:app --reload
```

### 3. Run Frontend
Open a separate terminal window, go to the `web/` directory, and run:
```bash
npm run dev
```
Navigate to [http://localhost:3000](http://localhost:3000) in your browser.

---

## Deployment Guide

### Backend: FastAPI Web Service (Render)

1. **Create a New Web Service**:
   - Link your GitHub repository.
   - Set **Runtime** to `Python`.

2. **Configure Build & Start Commands**:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn api.main:app --host 0.0.0.0 --port $PORT`

3. **Configure Environment Variables**:
   - `GROQ_API_KEY`: (Required) Your Groq Cloud API key.
   - `NEWS_API_KEY`: (Optional) Your NewsAPI key.
   - `REDIS_URL`: (Optional) Connection URI of a Render Redis instance.

4. **Verify Health Check Endpoint**:
   - Path: `/health` (returns `{"status": "ok"}`).

### Frontend: Next.js Web App (Vercel)

1. **Import the Project to Vercel**:
   - Set **Framework Preset** to `Next.js`.
   - Set **Root Directory** to `web`.

2. **Configure Environment Variables**:
   - Add `NEXT_PUBLIC_API_BASE_URL` pointing to your deployed Render FastAPI service URL (e.g. `https://finstack-backend.onrender.com`).

3. **Build & Deploy**:
   - Vercel automatically compiles the static and dynamic routes.
