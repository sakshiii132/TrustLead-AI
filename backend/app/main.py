
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.routes.evidence import router as evidence_router
from app.routes.suppression import router as suppression_router
from app.database.db import initialize_database
# API route imports
from app.routes.upload import router as upload_router
from app.routes.analysis import router as analysis_router
from app.routes.privacy import router as privacy_router
from app.routes.scoring import router as scoring_router
from app.routes.website_intelligence import router as website_intelligence_router
from app.routes.dashboard import router as dashboard_router


# Initialize FastAPI application
app = FastAPI(
    title="TRUSTLEAD AI",
    description="B2B Lead Intelligence, Data Quality and Privacy Platform",
    version="1.0.0"
)
initialize_database()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://trust-lead-ai.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Home endpoint
@app.get("/")
def home():
    return {
        "application": "TRUSTLEAD AI",
        "message": "Welcome to TRUSTLEAD AI API",
        "status": "running"
    }


# Health check endpoint
@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": "TRUSTLEAD AI Backend"
    }


# Register API routers
app.include_router(upload_router)
app.include_router(analysis_router)
app.include_router(privacy_router)
app.include_router(scoring_router)
app.include_router(evidence_router)
app.include_router(suppression_router)
app.include_router(website_intelligence_router)
app.include_router(dashboard_router)

