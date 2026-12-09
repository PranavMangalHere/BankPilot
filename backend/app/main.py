from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.utils.logging_setup import configure_logging
from app.routes import auth, bookings, branches, chat, loans, notifications, officer, products, profiles, upload

configure_logging()

app = FastAPI(
    title="BankPilot API",
    description="AI-driven banking platform for loan applications",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(products.router)
app.include_router(profiles.router)
app.include_router(upload.router)
app.include_router(loans.router)
app.include_router(officer.router)
app.include_router(branches.router)
app.include_router(bookings.router)
app.include_router(notifications.router)
app.include_router(chat.router)

# Serve stored photos (UUID filenames are unguessable).
_upload_root = Path(settings.UPLOAD_DIR)
_upload_root.mkdir(parents=True, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=_upload_root), name="uploads")


@app.get("/")
def read_root():
    return {
        "message": "Welcome to BankPilot API",
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}
