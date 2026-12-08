"""Configuracion del proyecto, leida desde el archivo .env"""
import os
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "olist")

QUERIES_DIR = BASE_DIR / "queries"
OUTPUT_DIR = BASE_DIR / "output"
KAGGLE_DIR = BASE_DIR / "kaggle"


def get_db_url():
    """URL de conexion para SQLAlchemy (quote_plus protege caracteres raros en la password)."""
    return (
        f"mysql+mysqlconnector://{DB_USER}:{quote_plus(DB_PASSWORD)}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
