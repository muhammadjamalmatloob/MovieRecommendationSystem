from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    URL_DATABASE: str
    MONGO_URI: str = "mongodb://localhost:27017/"
    MONGO_DB_NAME: str = "movie_db"
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = ""
    SECRET_KEY: str = "qwertyuiop1234567890"
    ALGORITHM: str = "HS256"
    JWT_EXPIRY_MINUTES: int = 20


settings = Settings()
