from pathlib import Path
from pydantic import BaseModel


class AppSettings(BaseModel):
    app_name: str = "Agentic Blog Studio"
    data_dir: Path = Path("data")
    export_dir: Path = Path("data/exports")
    database_path: Path = Path("data/blog_studio.db")


def get_settings() -> AppSettings:
    settings = AppSettings()
    settings.data_dir.mkdir(exist_ok=True)
    settings.export_dir.mkdir(parents=True, exist_ok=True)
    return settings
