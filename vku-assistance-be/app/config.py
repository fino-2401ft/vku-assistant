from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "dev"
    cors_origins: str = "http://localhost:3000"

    # Auth
    auth_disabled: bool = False
    cognito_region: str = "ap-southeast-1"
    cognito_user_pool_id: str = ""
    cognito_client_id: str = ""

    # AWS
    aws_region: str = "ap-southeast-1"
    s3_bucket: str = ""
    s3_docs_prefix: str = "raw-docs/"
    s3_index_key: str = "index/chroma.tar.gz"

    # DynamoDB
    dynamodb_table: str = "vku-assistant-messages"
    dynamodb_endpoint: str = ""

    # RAG
    data_dir: str = "data/normalized_en"
    chroma_dir: str = "chroma_data"
    collection_name: str = "vku_docs"
    ollama_base_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen2.5:3b"
    embed_model: str = "nomic-embed-text"
    llm_temperature: float = 0.2
    llm_num_ctx: int = 4096
    top_k: int = 3
    warm_up_models: bool = True  # load the models when the API starts
    chunk_max_chars: int = 1500
    chunk_overlap_chars: int = 200

    # Chat
    history_context_messages: int = 6
    max_message_chars: int = 1000
    rate_limit: str = "10/minute"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def cognito_issuer(self) -> str:
        return (
            f"https://cognito-idp.{self.cognito_region}.amazonaws.com/{self.cognito_user_pool_id}"
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
