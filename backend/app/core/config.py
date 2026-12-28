"""Environment-based application configuration."""

from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "CivicMind AI API"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    log_level: str = "INFO"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "civicmind_ai"
    mongodb_max_pool_size: int = 20
    mongodb_min_pool_size: int = 2
    mongodb_connect_timeout_ms: int = 5000

    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:8081,http://127.0.0.1:8081,http://localhost:19006"
    )

    # Phase 1: Auth, JWT & Cookie Security
    jwt_secret_key: str = "dev-only-change-me-in-production-use-32-plus-random-bytes"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    email_verify_expire_hours: int = 24
    password_reset_expire_minutes: int = 30
    frontend_base_url: str = "http://localhost:5173"

    # Production-configurable email delivery (console in dev; smtp in prod)
    email_provider: Literal["console", "smtp"] = "console"
    email_from: str = "no-reply@civicmind.local"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_use_tls: bool = True

    # Phase 1: Rate Limiting & Login Lockout
    auth_rate_limit_max_requests: int = 10
    auth_rate_limit_window_seconds: int = 60
    auth_lockout_max_attempts: int = 5
    auth_lockout_minutes: int = 15

    # Phase 3: Secure Private Document Storage
    upload_storage_dir: str = "private_uploads"
    max_upload_size_mb: int = 10

    # Phase 4: Centralized Bilingual RAG Engine (CPU-friendly & free-tier first)
    embedding_provider: Literal["local_multilingual", "sentence_transformers"] = (
        "local_multilingual"
    )
    embedding_model_name: str = "intfloat/multilingual-e5-base"
    embedding_dimensions: int = 768
    rag_retrieval_backend: Literal["local", "atlas"] = "local"
    llm_provider: Literal["extractive", "gemini", "groq", "ollama"] = "extractive"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"

    # Phase 5: Independent Metasearch Engine (SearXNG primary + optional free-tier APIs)
    searxng_base_url: str = "http://localhost:8080"
    brave_search_api_key: str = ""
    tavily_api_key: str = ""
    metasearch_timeout_seconds: float = 4.0
    metasearch_cache_ttl_hours: int = 12
    metasearch_rate_limit_max_requests: int = 10

    @field_validator("api_v1_prefix")
    @classmethod
    def ensure_leading_slash(cls, value: str) -> str:
        return value if value.startswith("/") else f"/{value}"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_dev_or_test(self) -> bool:
        return self.app_env.lower() in {"development", "test", "local"}


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
