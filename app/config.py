from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Jan Bos Regielijst"
    database_url: str = "sqlite:///./data/regielijst.db"
    default_export_email: str = "info@janbosschilderwerken.nl"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
