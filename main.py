"""Orbilo main entry point.

Starts the FastAPI server with Chainlit mounted at /chat.
"""

import logging
import sys

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from orbilo.config.settings import settings


# Load .env before anything else
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Orbilo",
        description="Personal multi-agent project second brain",
        version="0.1.0",
    )

    # CORS — strict, only allow Chainlit frontend
    # TODO(security): Tighten origins for production deployment
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:8000", "http://localhost:8000"],
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    async def health_check():
        """Health check endpoint."""
        return {"status": "ok", "version": "0.1.0"}

    # Mount Chainlit
    try:
        from chainlit.utils import mount_chainlit

        mount_chainlit(app=app, target="src/orbilo/app.py", path="/chat")
        logger.info("Chainlit mounted at /chat")
    except ImportError:
        logger.warning("Chainlit not installed, chat UI will not be available")
    except Exception as e:
        logger.warning("Failed to mount Chainlit: %s", e)

    return app


def main():
    """Run the Orbilo server."""
    # Validate required settings
    try:
        settings.validate_required()
    except RuntimeError as e:
        logger.error(str(e))
        sys.exit(1)

    logger.info("Starting Orbilo on %s:%d", settings.app_host, settings.app_port)

    app = create_app()
    uvicorn.run(
        app,
        host=settings.app_host,  # 127.0.0.1 — never 0.0.0.0
        port=settings.app_port,
    )


if __name__ == "__main__":
    main()
