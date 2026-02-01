"""
Database setup script
Run this to initialize the database
"""

import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from data.database import init_db
from config import settings
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    """Initialize database tables"""
    logger.info("Initializing SuperBot database...")
    logger.info(f"Database URL: {settings.database_url}")

    try:
        init_db()
        logger.info("✅ Database initialized successfully!")
        logger.info("Tables created:")
        logger.info("  - trades")
        logger.info("  - positions")
        logger.info("  - signals")
        logger.info("  - config")
        logger.info("  - activity_logs")

    except Exception as e:
        logger.error(f"❌ Error initializing database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
