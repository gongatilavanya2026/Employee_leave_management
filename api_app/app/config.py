import os


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "local-development-secret-change-before-deployment-32chars")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///leave_management.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "local-development-jwt-secret-change-before-deployment-32chars")
    JWT_ACCESS_TOKEN_EXPIRES = 3600
    CACHE_TYPE = "SimpleCache"
    CACHE_DEFAULT_TIMEOUT = 30
    CACHE_KEY_PREFIX = "leave-management:"
    JSON_SORT_KEYS = False


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    JWT_SECRET_KEY = "test-only-jwt-secret-at-least-32-characters-long"
    CACHE_TYPE = "SimpleCache"
    WTF_CSRF_ENABLED = False
