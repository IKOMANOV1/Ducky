from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Konfiguracja aplikacji wczytywana ze zmiennych środowiskowych (.env)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://ducky:ducky@localhost:5432/ducky"
    jwt_secret: str = "zmien-mnie"
    jwt_expire_minutes: int = 60 * 24

    # Konto superadministratora tworzone przy pierwszym uruchomieniu.
    superadmin_email: str = "admin@ducky.local"
    superadmin_password: str = "zmien-mnie"

    binance_base_url: str = "https://api.binance.com"
    cors_origins: str = "http://localhost:5173"


settings = Settings()
