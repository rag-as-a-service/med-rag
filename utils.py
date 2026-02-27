"""
Utility Functions
Helper functions and logging configuration.
"""
import logging
import os
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def get_project_root() -> Path:
    """Get the project root directory."""
    return Path(__file__).parent


def get_medical_knowledge_dir() -> Path:
    """Get the medical knowledge directory."""
    return get_project_root() / "medical_knowledge"


def get_vector_store_path() -> Path:
    """Get the vector store directory path."""
    return get_project_root() / "vector_store"


def ensure_dir_exists(dir_path: Path) -> None:
    """Ensure a directory exists, create if it doesn't."""
    dir_path.mkdir(parents=True, exist_ok=True)


def load_env():
    """Load environment variables from .env file."""
    from dotenv import load_dotenv
    load_dotenv()
    
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY not found in environment variables")
    
    return api_key
