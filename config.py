import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'trekmanager_secret_key_2025'
    # Use absolute path or relative to project root
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///trek.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    DEBUG = True
