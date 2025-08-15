import os
from datetime import timedelta

class Config:
    # Flask Configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'wealthgenie_secret_key_2024'
    SESSION_COOKIE_SECURE = os.environ.get('FLASK_ENV') == 'production'  # True in production
    SESSION_COOKIE_HTTPONLY = True
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)
    
    # Environment
    FLASK_ENV = os.environ.get('FLASK_ENV', 'development')
    DEBUG = FLASK_ENV == 'development'
    
    # Database Configuration - PostgreSQL
    DATABASE_URL = os.environ.get('DATABASE_URL') or 'postgresql://localhost/wealthgenie'
    DATABASE_HOST = os.environ.get('DB_HOST', 'localhost')
    DATABASE_PORT = os.environ.get('DB_PORT', '5432')
    DATABASE_NAME = os.environ.get('DB_NAME', 'wealthgenie')
    DATABASE_USER = os.environ.get('DB_USER', 'postgres')
    DATABASE_PASSWORD = os.environ.get('DB_PASSWORD', '')
    
    # Google OAuth Configuration
    GOOGLE_CLIENT_ID = os.environ.get('GOOGLE_CLIENT_ID')
    GOOGLE_CLIENT_SECRET = os.environ.get('GOOGLE_CLIENT_SECRET')
    GOOGLE_REDIRECT_URI = os.environ.get('GOOGLE_REDIRECT_URI', 'http://localhost:5000/api/auth/google/callback')
    
    # Google Drive & Sheets Configuration
    GOOGLE_DRIVE_API_KEY = os.environ.get('GOOGLE_DRIVE_API_KEY')
    GOOGLE_SHEETS_API_KEY = os.environ.get('GOOGLE_SHEETS_API_KEY')
    GOOGLE_APPLICATION_CREDENTIALS = os.environ.get('GOOGLE_APPLICATION_CREDENTIALS')
    
    # AI & ML Configuration
    GROQ_API_KEY = os.environ.get('GROQ_API_KEY')
    GROQ_MODEL = os.environ.get('GROQ_MODEL', 'llama3-8b-8192')
    
    # Pinecone Vector Database
    PINECONE_API_KEY = os.environ.get('PINECONE_API_KEY')
    PINECONE_ENVIRONMENT = os.environ.get('PINECONE_ENVIRONMENT')
    PINECONE_INDEX_NAME = os.environ.get('PINECONE_INDEX_NAME', 'wealthgenie-transactions')
    
    # File Upload Configuration
    UPLOAD_FOLDER = 'uploads'
    ALLOWED_EXTENSIONS = {'xlsx', 'xls', 'csv'}
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    
    # CORS Configuration
    CORS_ORIGINS = [
        'http://localhost:3000',
        'http://127.0.0.1:3000', 
        'http://localhost:5000',
        'http://localhost:8080'
    ]
    
    # AI Configuration
    AI_MODEL_PATH = 'models/'
    AI_SUGGESTIONS_ENABLED = True
    TRANSACTION_CLASSIFICATION_ENABLED = True
    
    # Export Configuration
    EXPORT_FORMATS = ['xlsx', 'csv', 'pdf']
    
    # Security Configuration
    PASSWORD_MIN_LENGTH = 6
    SESSION_TIMEOUT = 3600  # 1 hour in seconds
    
    # Production Security
    if FLASK_ENV == 'production':
        SESSION_COOKIE_SECURE = True
        SESSION_COOKIE_SAMESITE = 'Lax'
        SESSION_COOKIE_HTTPONLY = True
        PERMANENT_SESSION_LIFETIME = timedelta(hours=2)  # Shorter in production
    
    # Rate Limiting
    RATELIMIT_ENABLED = True
    RATELIMIT_STORAGE_URL = 'memory://'
    
    # Logging
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FILE = os.environ.get('LOG_FILE', 'logs/wealthgenie.log') 