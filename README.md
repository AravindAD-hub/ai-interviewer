# AI Interviewer

A resume-based mock interview web application built with FastAPI, SQLite, Groq, and plain HTML/CSS/JavaScript.

## Streamlit deployment

The Streamlit entry file is [app.py](/C:/ai%20interviewer/app.py).

Run locally:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL shown by Streamlit, normally `http://localhost:8501`.

For Streamlit Community Cloud or another hosted Streamlit service:

1. Upload the project to a Git repository.
2. Set the Streamlit entry point to `app.py`.
3. Add `GROQ_API_KEY` and `GROQ_MODEL` under Streamlit Secrets.
4. Deploy.

Use [.streamlit/secrets.toml.example](/C:/ai%20interviewer/.streamlit/secrets.toml.example) as a template.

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
