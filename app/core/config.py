from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "dataset-auditor"
    database_url: str = "sqlite:///./dataset_auditor.db"
    max_upload_mb: int = 50

    llm_enabled: bool = False
    llm_provider: str = "openai"
    llm_api_key: str = ""
    llm_model: str = ""

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
