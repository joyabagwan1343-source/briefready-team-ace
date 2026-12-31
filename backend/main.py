from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from schemas import AnalyzeRequest, AnalysisResponse
from analyzer import analyze_request
from validator import validate_analysis
from dependency_graph import rank_decisions

app = FastAPI(title="BriefReady API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_methods=["*"],
    allow_headers=["*"]
)

STATIC_DIR = Path(__file__).resolve().parent / "static"


@app.get("/")
def home():
    index = STATIC_DIR / "index.html"

    if index.exists():
        return FileResponse(index)

    return {"message": "Welcome to BriefReady API"}


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/validate-request")
def validate_request(data: AnalyzeRequest):
    return {
        "valid": True,
        "character_count": len(data.request)
    }


@app.post("/analyze", response_model=AnalysisResponse)
def analyze(data: AnalyzeRequest):
    result = analyze_request(data.request)
    result = validate_analysis(result)
    return rank_decisions(result)


if STATIC_DIR.is_dir():
    app.mount(
        "/",
        StaticFiles(directory=STATIC_DIR, html=True),
        name="frontend"
    )