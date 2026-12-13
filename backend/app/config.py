from __future__ import annotations

from pathlib import Path
from typing import Annotated

from pydantic import BeforeValidator, SecretStr
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

# backend/app/config.py -> backend -> raíz del repositorio.
REPO_ROOT = Path(__file__).resolve().parents[2]
LABELS_PATH = REPO_ROOT / "config" / "labels.json"
ROUTING_PATH = REPO_ROOT / "config" / "routing.json"
METRICS_VALIDATION_PATH = REPO_ROOT / "ml" / "results" / "comparison_validation.json"
METRICS_MANUAL_TEST_PATH = REPO_ROOT / "ml" / "results" / "comparison_manual_test.json"
CLASSIFY_PROMPT_PATH = REPO_ROOT / "ml" / "prompts" / "classify_ticket.txt"
TFIDF_TRAIN_PATH = REPO_ROOT / "ml" / "data" / "processed" / "train.csv"
DEMO_TICKETS_PATH = REPO_ROOT / "ml" / "data" / "demo" / "inbox_demo.csv"

DEFAULT_CLASSIFIER = "groq"
DEFAULT_FALLBACK_TO_TFIDF = True


def _split_origins(value: object) -> object:
    if isinstance(value, str):
        return [origin.strip() for origin in value.split(",") if origin.strip()]
    return value


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    cors_origins: Annotated[list[str], BeforeValidator(_split_origins), NoDecode] = [
        "http://localhost:5173"
    ]

    # Entorno. Render define RENDER=true automáticamente; Qwen se deshabilita allí.
    render: bool = False
    ollama_enabled: bool = False

    # Base de datos local y desplegada (D-13).
    database_url: str = "sqlite:///./data/triageai.db"

    # Valores iniciales de los ajustes de la Inbox (D-13).
    default_classifier: str = DEFAULT_CLASSIFIER
    default_fallback_to_tfidf: bool = DEFAULT_FALLBACK_TO_TFIDF

    # LLM (Groq por defecto; Qwen/Ollama solo en local).
    llm_api_key: SecretStr = SecretStr("")
    llm_timeout_seconds: float = 120.0
    groq_base_url: str = "https://api.groq.com/openai/v1"
    groq_model: str = "openai/gpt-oss-20b"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"

    # Recurso local del clasificador TF-IDF (versionado en el repositorio).
    tfidf_train_path: Path = TFIDF_TRAIN_PATH


settings = Settings()
