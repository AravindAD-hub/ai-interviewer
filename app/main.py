from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.db.database import Base, engine
from app.models import candidate, resume, interview, report, account
from app.api.routes import candidates, resumes, interviews, reports, video, auth


Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Interviewer", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(candidates.router)
app.include_router(resumes.router)
app.include_router(interviews.router)
app.include_router(reports.router)
app.include_router(video.router)
app.include_router(auth.router)


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred."})


app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
