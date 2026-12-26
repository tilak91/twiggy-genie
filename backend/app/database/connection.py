
import os
import logging
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import ServerSelectionTimeoutError, ConnectionFailure

BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=BACKEND_ENV)
logger = logging.getLogger(__name__)

MONGODB_URI = os.getenv(
    "MONGODB_URI",
    "mongodb://127.0.0.1:27017/"
)

DATABASE_NAME = os.getenv(
    "DATABASE_NAME",
    "twiggy_genie"
)

# MongoDB connection options for security and reliability
CONNECTION_OPTIONS = {
    # Timeout settings
    "serverSelectionTimeoutMS": 5000,
    "connectTimeoutMS": 10000,
    "socketTimeoutMS": 10000,
    
    # Connection pooling
    "maxPoolSize": 10,
    "minPoolSize": 2,
    
    # Retry settings
    "retryWrites": True,
    "retryReads": True,
    
    # SSL/TLS - enable for production
    # "ssl": True,
    # "tlsCAFile": os.getenv("MONGODB_TLS_CA_FILE"),
    # "tlsCertificateKeyFile": os.getenv("MONGODB_TLS_CERT_FILE"),
    
    # Auth settings (if username/password used)
    # "authSource": "admin",
    # "authMechanism": "SCRAM-SHA-256",
    
    # App name for server logging
    "appName": "Twiggy Genie",
}

# Remove None values to avoid connection errors
CONNECTION_OPTIONS = {k: v for k, v in CONNECTION_OPTIONS.items() if v is not None}

try:
    client: MongoClient = MongoClient(MONGODB_URI, **CONNECTION_OPTIONS)
    database: Database = client[DATABASE_NAME]
    
    # Test connection on startup
    client.admin.command("ping")
    logger.info("MongoDB connection established successfully")
    
except (ServerSelectionTimeoutError, ConnectionFailure) as error:
    logger.critical(f"Failed to connect to MongoDB: {type(error).__name__}")
    logger.critical("Ensure MongoDB is running and MONGODB_URI is configured correctly")
    client = None
    database = None
    
except Exception as error:
    logger.critical(f"Unexpected MongoDB connection error: {type(error).__name__}")
    client = None
    database = None


def check_database_connection() -> bool:
    """Check if MongoDB connection is alive."""
    if client is None or database is None:
        logger.warning("MongoDB client not initialized")
        return False
    
    try:
        client.admin.command("ping")
        logger.debug("MongoDB ping successful")
        return True
    except Exception as error:
        logger.error(f"MongoDB health check failed: {type(error).__name__}: {error}")
        return False


def close_database_connection() -> None:
    """Close MongoDB connection gracefully."""
    if client is not None:
        try:
            client.close()
            logger.info("MongoDB connection closed")
        except Exception as error:
            logger.error(f"Error closing MongoDB connection: {error}")
