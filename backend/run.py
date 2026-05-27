"""
Entry point to start the FastAPI server.
Run with: python run.py
"""

import uvicorn
from app.config import settings
from app.utils.logger import setup_logger

if __name__ == "__main__":
    setup_logger(level=settings.LOG_LEVEL)

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
