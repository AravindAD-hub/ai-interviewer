# AI Interviewer

A resume-based mock interview web application built with FastAPI, SQLite, Groq, and plain HTML/CSS/JavaScript.

## Setup

1. Create and activate a Python virtual environment.
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your Groq API key.
4. Start the application:
   ```powershell
   uvicorn app.main:app --reload
   ```
5. Open `http://127.0.0.1:8000`.

Groq is optional for local UI testing: without a key, the app uses a clearly limited fallback profile and interview/evaluation flow.

## API documentation

FastAPI provides interactive documentation at `http://127.0.0.1:8000/docs`.

## Tests

```powershell
pytest -q
```

## Privacy

PDFs are stored in the private `uploads/` directory, provider keys remain server-side, and no audio/video recording is enabled by default. Prototype interview and resume data is intended for a configurable 30-day retention period.
