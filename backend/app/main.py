
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.chat import router as chat_router
from app.api.documents import router as document_router
from app.api.users import router as users_router
from app.api.admin import router as admin_router
from app.database.init_db import initialize_database

app = FastAPI(
    title="Enterprise AI Knowledge Intelligence Platform",
    description="Enterprise AI Knowledge Intelligence Platform",
    version="0.1.0",
)


@app.on_event("startup")
def startup_event():
    initialize_database()

# Register API routers
app.include_router(chat_router)
app.include_router(auth_router)
app.include_router(document_router)
app.include_router(users_router)
app.include_router(admin_router)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://enterprise-rag-platform-eta-murex.vercel.app",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



@app.get("/")
def home():
    return {
        "message": "Enterprise RAG Platform API is running",
        "version": "0.1.0",
    }


@app.get("/api/v1/health")
def health_check():
    return {
        "status": "healthy",
        "application": "Enterprise RAG Platform",
        "backend": "FastAPI",
    }
