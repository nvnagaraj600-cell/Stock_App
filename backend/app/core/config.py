from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/stock_app"
    jwt_secret: str = "change-me"
    admin_api_key: str = "change-me"
    google_service_account_json: str = ""
    google_spreadsheet_id: str = ""
    google_worksheet_name: str = "Sheet1"
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    gmail_client_id: str = ""
    gmail_client_secret: str = ""
    gmail_refresh_token: str = ""
    gmail_sender: str = ""
    gmail_recipient: str = ""
    notifications_enabled: bool = True
    scheduler_timezone: str = "Asia/Kolkata"
    cors_origins: str = "http://localhost:5173"
    nse_holidays: str = ""


settings = Settings()
