from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.auth import router as auth_router

from app.api.chat import router as chat_router
from app.api.documents import router as document_router

app = FastAPI(
    title="Enterprise AI Knowledge Intelligenece Platform",
    description="Enterprise AI Knowledge Intelligenece Platform",
    version="0.1.0"
)

app.include_router(chat_router)
app.include_router(auth_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=['*'],
    allow_headers=['*'],
)

app.include_router(document_router)

@app.get("/")
def home():
    return {
        "message": "Enterprise RAG Platfrom API is running",
        "version": "0.1.0"
    }

@app.get("/api/v1/health")
def health_check():
    return {
        "status":"healthy",
        "application": "Enterprise RAG Platform",
        "backend": "FastAPI",
    }
