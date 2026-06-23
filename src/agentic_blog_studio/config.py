from pathlib import Path
import os

from dotenv import load_dotenv
from pydantic import BaseModel


class AppSettings(BaseModel):
    app_name: str = "Agentic Blog Studio"
    data_dir: Path = Path("data")
    export_dir: Path = Path("data/exports")
    database_path: Path = Path("data/blog_studio.db")
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2:3b"


def get_settings() -> AppSettings:
    load_dotenv()

    settings = AppSettings(
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2:3b"),
    )
    settings.data_dir.mkdir(exist_ok=True)
    settings.export_dir.mkdir(parents=True, exist_ok=True)
    return settings
