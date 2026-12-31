from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from schemas import AnalyzeRequest
from fastapi import HTTPException
from schemas import AnalysisResponse
from analyzer import analyze_request
from validator import validate_analysis
from dependency_graph import rank_decisions
app = FastAPI(
    title="BriefReady API",
    description="Project requirement analysis engine",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"]
)

@app.get("/")
def home():
    return {
        "message": "Welcome to BriefReady API"
    }

@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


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
    result = rank_decisions(result)

    return result