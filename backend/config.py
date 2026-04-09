"""DarkLens configuration — loads all settings from environment variables."""

from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

    # --- Anthropic ---
    anthropic_api_key: str = Field(default="", description="Anthropic API key")
    default_model: str = Field(default="claude-sonnet-4-20250514", description="Default Claude model")

    # --- LLM Provider ---
    llm_provider: str = Field(default="ollama", description="LLM provider: 'anthropic' or 'ollama'")
    ollama_base_url: str = Field(default="http://ollama:11434", description="Ollama API base URL")
    ollama_model: str = Field(default="llama3.2", description="Ollama model name")

    # --- Pinecone ---
    pinecone_api_key: str = Field(default="", description="Pinecone API key")
    pinecone_index: str = Field(default="darklens", description="Pinecone index name")
    pinecone_environment: str = Field(default="us-east-1", description="Pinecone environment")

    # --- PostgreSQL ---
    database_url: str = Field(
        default="postgresql+asyncpg://darklens:darklens@localhost:5432/darklens",
        description="PostgreSQL async connection URL",
    )

    # --- Redis ---
    redis_url: str = Field(default="redis://localhost:6379/0", description="Redis connection URL")

    # --- Elasticsearch ---
    elasticsearch_url: str = Field(
        default="http://localhost:9200", description="Elasticsearch URL"
    )

    # --- Tor ---
    tor_proxy: str = Field(
        default="socks5h://127.0.0.1:9050", description="Tor SOCKS5 proxy URL"
    )
    tor_host: str = Field(default="127.0.0.1", description="Tor host for control connection")
    tor_control_port: int = Field(default=9051, description="Tor control port")
    tor_control_password: str = Field(default="", description="Tor control password")

    # --- AWS / S3 ---
    aws_s3_bucket: str = Field(default="darklens-raw", description="S3 bucket for raw content")
    aws_access_key: str = Field(default="", description="AWS access key ID")
    aws_secret_key: str = Field(default="", description="AWS secret access key")

    # --- Application ---
    allowed_origins: str = Field(
        default="http://localhost:5173", description="Comma-separated CORS origins"
    )
    max_crawl_depth: int = Field(default=3, description="Maximum crawl depth")
    rate_limit_rpm: int = Field(default=10, description="Rate limit: requests per minute")
    jwt_secret: str = Field(default="change-me-in-production", description="JWT signing secret")
    debug: bool = Field(default=True, description="Debug mode")


settings = Settings()
