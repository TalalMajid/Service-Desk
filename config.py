import os


class Config:
    APP_ENV = os.getenv("APP_ENV", "development")
    APP_PORT = int(os.getenv("APP_PORT", "5000"))
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
    ORG_NAME = os.getenv("ORG_NAME", "Relay Service Desk")

    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", "5432"))
    DB_NAME = os.getenv("DB_NAME", "servicedesk")
    DB_USER = os.getenv("DB_USER", "relay")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "relay_pass")