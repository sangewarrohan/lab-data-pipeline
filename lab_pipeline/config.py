"""Configuration management using Pydantic Settings."""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Database
    database_url: str = "postgresql://lab_user:lab_pass@localhost:5432/lab_data"

    # Pipeline
    log_level: str = "INFO"
    output_dir: Path = Path("./reports")

    # Data generation
    seed: int = 42
    num_rows: int = 1000
    bad_row_ratio: float = 0.05  # 5% bad rows


settings = Settings()