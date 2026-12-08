from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import products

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

app.include_router(products.router)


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
