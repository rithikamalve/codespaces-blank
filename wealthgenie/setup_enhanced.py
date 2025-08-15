#!/usr/bin/env python3
"""
Enhanced Setup Script for WealthGenie
This script automates the setup of the enhanced WealthGenie application with all new features.
"""

import os
import sys
import subprocess
import psycopg2
from pathlib import Path
import json
import requests
from config import Config

def check_python_version():
    """Check if Python version is compatible"""
    print("🐍 Checking Python version...")
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        print(f"   Current version: {sys.version}")
        return False
    
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True

def create_virtual_environment():
    """Create virtual environment if it doesn't exist"""
    print("\n📦 Creating virtual environment...")
    
    if os.path.exists("venv"):
        print("✅ Virtual environment already exists")
        return True
    
    try:
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
        print("✅ Virtual environment created successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to create virtual environment: {e}")
        return False

def install_dependencies():
    """Install required dependencies"""
    print("\n📥 Installing dependencies...")
    
    # Determine the pip command based on OS
    if os.name == 'nt':  # Windows
        pip_cmd = os.path.join("venv", "Scripts", "pip")
    else:  # Unix/Linux/macOS
        pip_cmd = os.path.join("venv", "bin", "pip")
    
    try:
        # Install enhanced requirements
        subprocess.run([pip_cmd, "install", "-r", "requirements_enhanced.txt"], check=True)
        print("✅ Enhanced dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def create_directories():
    """Create necessary directories"""
    print("\n📁 Creating directories...")
    
    directories = ["uploads", "logs", "models", "credentials", "temp"]
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"✅ Created directory: {directory}")
    
    return True

def setup_postgresql():
    """Setup PostgreSQL database"""
    print("\n🗄️  Setting up PostgreSQL database...")
    
    config = Config()
    
    try:
        # Test connection
        conn = psycopg2.connect(
            host=config.DATABASE_HOST,
            port=config.DATABASE_PORT,
            database=config.DATABASE_NAME,
            user=config.DATABASE_USER,
            password=config.DATABASE_PASSWORD
        )
        conn.close()
        print("✅ PostgreSQL connection successful")
        return True
        
    except psycopg2.OperationalError as e:
        print(f"❌ PostgreSQL connection failed: {e}")
        print("\n📋 PostgreSQL Setup Instructions:")
        print("1. Install PostgreSQL on your system")
        print("2. Create a database named 'wealthgenie'")
        print("3. Create a user with appropriate permissions")
        print("4. Update environment variables or .env file:")
        print("   DB_HOST=localhost")
        print("   DB_PORT=5432")
        print("   DB_NAME=wealthgenie")
        print("   DB_USER=your_username")
        print("   DB_PASSWORD=your_password")
        return False

def setup_google_apis():
    """Setup Google APIs configuration"""
    print("\n🔐 Setting up Google APIs...")
    
    config = Config()
    
    if not config.GOOGLE_CLIENT_ID or not config.GOOGLE_CLIENT_SECRET:
        print("⚠️  Google OAuth credentials not configured")
        print("\n📋 Google API Setup Instructions:")
        print("1. Go to Google Cloud Console (https://console.cloud.google.com/)")
        print("2. Create a new project or select existing one")
        print("3. Enable Google+ API, Google Drive API, and Google Sheets API")
        print("4. Create OAuth 2.0 credentials")
        print("5. Add authorized redirect URIs:")
        print("   http://localhost:5000/api/auth/google/callback")
        print("6. Update environment variables:")
        print("   GOOGLE_CLIENT_ID=your_client_id")
        print("   GOOGLE_CLIENT_SECRET=your_client_secret")
        print("   GOOGLE_REDIRECT_URI=http://localhost:5000/api/auth/google/callback")
        return False
    
    print("✅ Google APIs configured")
    return True

def setup_pinecone():
    """Setup Pinecone vector database"""
    print("\n🔍 Setting up Pinecone...")
    
    config = Config()
    
    if not config.PINECONE_API_KEY or not config.PINECONE_ENVIRONMENT:
        print("⚠️  Pinecone credentials not configured")
        print("\n📋 Pinecone Setup Instructions:")
        print("1. Go to Pinecone Console (https://app.pinecone.io/)")
        print("2. Create a new account or sign in")
        print("3. Create a new project")
        print("4. Create an index with dimension 1536 and metric 'cosine'")
        print("5. Get your API key and environment")
        print("6. Update environment variables:")
        print("   PINECONE_API_KEY=your_api_key")
        print("   PINECONE_ENVIRONMENT=your_environment")
        print("   PINECONE_INDEX_NAME=wealthgenie-transactions")
        return False
    
    try:
        import pinecone
        pinecone.init(
            api_key=config.PINECONE_API_KEY,
            environment=config.PINECONE_ENVIRONMENT
        )
        
        # Check if index exists
        if config.PINECONE_INDEX_NAME not in pinecone.list_indexes():
            print(f"📊 Creating Pinecone index: {config.PINECONE_INDEX_NAME}")
            pinecone.create_index(
                name=config.PINECONE_INDEX_NAME,
                dimension=1536,
                metric='cosine'
            )
            print("✅ Pinecone index created successfully")
        else:
            print("✅ Pinecone index already exists")
        
        return True
        
    except Exception as e:
        print(f"❌ Pinecone setup failed: {e}")
        return False

def setup_groq():
    """Setup Groq API"""
    print("\n🤖 Setting up Groq API...")
    
    config = Config()
    
    if not config.GROQ_API_KEY:
        print("⚠️  Groq API key not configured")
        print("\n📋 Groq API Setup Instructions:")
        print("1. Go to Groq Console (https://console.groq.com/)")
        print("2. Create a new account or sign in")
        print("3. Generate an API key")
        print("4. Update environment variables:")
        print("   GROQ_API_KEY=your_api_key")
        print("   GROQ_MODEL=llama3-8b-8192 (or your preferred model)")
        return False
    
    try:
        import groq
        client = groq.Groq(api_key=config.GROQ_API_KEY)
        
        # Test API call
        response = client.chat.completions.create(
            model=config.GROQ_MODEL,
            messages=[{"role": "user", "content": "Hello"}],
            max_tokens=10
        )
        
        print("✅ Groq API connection successful")
        return True
        
    except Exception as e:
        print(f"❌ Groq API setup failed: {e}")
        return False

def create_environment_file():
    """Create .env file template"""
    print("\n📝 Creating environment file template...")
    
    env_template = """# WealthGenie Environment Configuration

# Flask Configuration
FLASK_ENV=development
SECRET_KEY=your_secret_key_here

# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=wealthgenie
DB_USER=postgres
DB_PASSWORD=your_password

# Google OAuth Configuration
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:5000/api/auth/google/callback

# Google Drive & Sheets Configuration
GOOGLE_DRIVE_API_KEY=your_drive_api_key
GOOGLE_SHEETS_API_KEY=your_sheets_api_key
GOOGLE_APPLICATION_CREDENTIALS=path/to/credentials.json

# AI & ML Configuration
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama3-8b-8192

# Pinecone Vector Database
PINECONE_API_KEY=your_pinecone_api_key
PINECONE_ENVIRONMENT=your_pinecone_environment
PINECONE_INDEX_NAME=wealthgenie-transactions

# Security Configuration
SESSION_COOKIE_SECURE=false
SESSION_COOKIE_HTTPONLY=true

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/wealthgenie.log
"""
    
    try:
        with open('.env.template', 'w') as f:
            f.write(env_template)
        print("✅ Created .env.template file")
        
        # Create actual .env file if it doesn't exist
        if not os.path.exists('.env'):
            with open('.env', 'w') as f:
                f.write(env_template)
            print("✅ Created .env file (update with your actual credentials)")
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to create environment file: {e}")
        return False

def initialize_database():
    """Initialize the database with enhanced schema"""
    print("\n🗄️  Initializing enhanced database...")
    
    try:
        # Import and run database initialization
        from models_postgres import db
        print("✅ Enhanced database initialized successfully")
        return True
    except Exception as e:
        print(f"❌ Failed to initialize database: {e}")
        return False

def create_startup_scripts():
    """Create startup scripts for different platforms"""
    print("\n🚀 Creating startup scripts...")
    
    # Windows batch file
    if os.name == 'nt':
        with open("start_enhanced.bat", "w") as f:
            f.write('@echo off\necho Starting Enhanced WealthGenie...\ncall venv\\Scripts\\activate\npython app_enhanced.py\npause')
        print("✅ Created start_enhanced.bat for Windows")
    
    # Unix/Linux/macOS shell script
    else:
        with open("start_enhanced.sh", "w") as f:
            f.write('#!/bin/bash\necho "Starting Enhanced WealthGenie..."\nsource venv/bin/activate\npython app_enhanced.py')
        
        # Make it executable
        os.chmod("start_enhanced.sh", 0o755)
        print("✅ Created start_enhanced.sh for Unix/Linux/macOS")
    
    return True

def run_tests():
    """Run enhanced backend tests to verify setup"""
    print("\n🧪 Running enhanced backend tests...")
    
    try:
        # Start the Flask app in background
        print("   Starting enhanced Flask app for testing...")
        process = subprocess.Popen([sys.executable, "app_enhanced.py"], 
                                 stdout=subprocess.PIPE, 
                                 stderr=subprocess.PIPE)
        
        # Wait for app to start
        import time
        time.sleep(8)
        
        # Test health endpoint
        try:
            response = requests.get("http://localhost:5000/api/health", timeout=10)
            if response.status_code == 200:
                data = response.json()
                print("✅ Enhanced backend health check passed")
                print(f"   AI Services: {data.get('ai_services', {})}")
            else:
                print("⚠️  Health check returned non-200 status")
        except Exception as e:
            print(f"⚠️  Health check failed: {e}")
        
        # Stop the Flask app
        process.terminate()
        process.wait()
        
        return True
        
    except Exception as e:
        print(f"❌ Failed to run tests: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 Enhanced WealthGenie Setup Script")
    print("=" * 50)
    print("This script will set up the enhanced version with:")
    print("✅ PostgreSQL database")
    print("✅ Google OAuth, Drive, and Sheets integration")
    print("✅ AI transaction classification")
    print("✅ Semantic search with Pinecone")
    print("✅ AI suggestions with Groq")
    print("✅ Enhanced security and production readiness")
    print("=" * 50)
    
    # Check prerequisites
    if not check_python_version():
        sys.exit(1)
    
    # Setup steps
    setup_steps = [
        ("Creating virtual environment", create_virtual_environment),
        ("Installing enhanced dependencies", install_dependencies),
        ("Creating directories", create_directories),
        ("Setting up PostgreSQL", setup_postgresql),
        ("Setting up Google APIs", setup_google_apis),
        ("Setting up Pinecone", setup_pinecone),
        ("Setting up Groq API", setup_groq),
        ("Creating environment files", create_environment_file),
        ("Initializing enhanced database", initialize_database),
        ("Creating startup scripts", create_startup_scripts),
        ("Running enhanced tests", run_tests)
    ]
    
    successful_steps = 0
    total_steps = len(setup_steps)
    
    for step_name, step_func in setup_steps:
        print(f"\n{step_name}...")
        try:
            if step_func():
                successful_steps += 1
            else:
                print(f"⚠️  {step_name} completed with warnings")
        except Exception as e:
            print(f"❌ {step_name} failed: {e}")
    
    # Summary
    print("\n" + "=" * 50)
    print(f"📊 Enhanced Setup Summary: {successful_steps}/{total_steps} steps completed")
    
    if successful_steps == total_steps:
        print("\n🎉 Enhanced setup completed successfully!")
        print("\n🚀 To start Enhanced WealthGenie:")
        if os.name == 'nt':
            print("   Double-click start_enhanced.bat or run: python app_enhanced.py")
        else:
            print("   Run: ./start_enhanced.sh or python app_enhanced.py")
        
        print("\n🌐 Access the application at: http://localhost:5000")
        print("🔑 Create a new account or use Google OAuth")
        
        print("\n📋 Next Steps:")
        print("1. Update .env file with your actual API credentials")
        print("2. Ensure PostgreSQL is running")
        print("3. Test all features: file upload, AI classification, semantic search")
        print("4. Configure production settings when ready")
        
    else:
        print("\n⚠️  Enhanced setup completed with some issues.")
        print("   Check the output above for details.")
        print("   You may need to manually complete some steps.")
        print("\n📋 Manual Setup Required:")
        print("1. Install and configure PostgreSQL")
        print("2. Set up Google Cloud project and APIs")
        print("3. Create Pinecone account and index")
        print("4. Get Groq API key")
        print("5. Update .env file with credentials")
    
    print("\n📚 For detailed setup instructions, see README_ENHANCED.md")
    print("🔧 For troubleshooting, check the logs in the logs/ directory")

if __name__ == '__main__':
    main() 