from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from api.store import init_db
from api.data_loader import load_data
from api.routes import puzzle, guess, hint

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"

def create_app() -> FastAPI:
    app = FastAPI(
        title="Animle API",
        description="Daily anime character guessing game backend",
        version="1.0.0"
    )

    # CORS configuration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API routers
    app.include_router(puzzle.router, tags=["Puzzle"])
    app.include_router(guess.router, tags=["Guess"])
    app.include_router(hint.router, tags=["Hint"])

    # Startup event: initialize DB and load data
    @app.on_event("startup")
    def on_startup():
        init_db()
        load_data()

    # Mount static frontend if directory exists
    if FRONTEND_DIR.exists():
        app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
