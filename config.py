"""
MatSEng configuration — reads from .env file.
"""
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///matseng.db")
LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
API_VERSION: str = os.getenv("API_VERSION", "0.4.0")
DEBUG: bool = os.getenv("DEBUG", "false").lower() == "true"

# Engineering defaults
DEFAULT_SAFETY_FACTOR: float = 3.0
DEFAULT_JOINT_EFFICIENCY: float = 1.0
DEFAULT_CORROSION_ALLOWANCE_MM: float = 3.0
ASME_ALLOWABLE_FRACTION: float = 1.0 / 3.0   # tensile / 3
