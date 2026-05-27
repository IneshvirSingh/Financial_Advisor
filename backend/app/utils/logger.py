"""
Logging configuration for the application.
Provides a consistent, readable log format across all modules.
"""

import logging
import sys


def setup_logger(name: str = "financial_advisor", level: str = "INFO") -> logging.Logger:
    """Create and configure a logger with console output."""
    logger = logging.getLogger(name)

    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, level.upper(), logging.INFO))

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        "[%(asctime)s] %(levelname)-8s %(name)-20s %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    return logger


def get_logger(name: str) -> logging.Logger:
    """Get a child logger under the main application logger."""
    return logging.getLogger(f"financial_advisor.{name}")
