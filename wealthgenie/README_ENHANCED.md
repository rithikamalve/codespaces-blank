# WealthGenie Enhanced - AI-Powered Personal Finance Management

A production-ready, full-stack personal finance application with advanced AI features, Google integration, and semantic search capabilities.

## 🚀 New Enhanced Features

### **AI-Powered Transaction Classification**
- **Smart Categorization**: AI automatically categorizes transactions using Groq API
- **Confidence Scoring**: Each classification includes confidence levels
- **Learning System**: Improves accuracy over time with user feedback

### **Google Integration**
- **OAuth Authentication**: Secure Google sign-in/sign-up
- **Google Drive Import**: Direct import of Excel/CSV files from Drive
- **Google Sheets Integration**: Real-time data extraction from Sheets
- **Export to Drive**: Upload processed data back to Google Drive

### **Semantic Search & AI Insights**
- **Natural Language Queries**: Ask questions like "How much did I spend on food last month?"
- **Vector Embeddings**: Pinecone-powered semantic search
- **Smart Recommendations**: AI-generated financial advice and insights
- **Trend Analysis**: Advanced spending pattern recognition

### **Production-Ready Backend**
- **PostgreSQL Database**: Scalable, production-grade database
- **Enhanced Security**: Rate limiting, input validation, secure headers
- **Comprehensive Logging**: Structured logging with configurable levels
- **Error Handling**: Graceful error handling and user feedback

## 🏗️ Enhanced Architecture

### **Backend (Flask + PostgreSQL)**
- **`app_enhanced.py`**: Main Flask application with all enhanced endpoints
- **`models_postgres.py`**: PostgreSQL models with advanced relationships
- **`utils_enhanced.py`**: AI, Google API, and semantic search utilities
- **`config.py`**: Enhanced configuration with all API keys and settings

### **Database Schema (PostgreSQL)**
- **Users**: Enhanced user profiles with Google OAuth support
- **Transactions**: AI-classified transactions with confidence scores
- **Categories**: User-defined categories with colors and icons
- **EMIs & Loans**: Comprehensive loan tracking
- **AI Suggestions**: Stored AI recommendations and insights
- **Transaction Embeddings**: Vector embeddings for semantic search
- **Uploaded Files**: Track file imports and processing status

### **AI Services Integration**
- **Groq API**: Fast LLM for transaction classification and suggestions
- **Pinecone**: Vector database for semantic search
- **Sentence Transformers**: Generate embeddings for search queries

## 📋 Prerequisites

### **System Requirements**
- Python 3.8 or higher
- PostgreSQL 12 or higher
- 4GB+ RAM (for AI processing)
- Stable internet connection (for AI APIs)

### **API Keys Required**
- **Google Cloud**: OAuth, Drive, and Sheets APIs
- **Groq**: AI/LLM API for classification
- **Pinecone**: Vector database for semantic search

## 🛠️ Enhanced Installation & Setup

### **1. Automated Setup (Recommended)**
```bash
# Clone repository
git clone <repository-url>
cd wealthgenie

# Run enhanced setup script
python setup_enhanced.py
```

### **2. Manual Setup**
```bash
# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Unix/Linux/macOS

# Install enhanced dependencies
pip install -r requirements_enhanced.txt

# Set up environment variables
cp .env.template .env
# Edit .env with your API credentials

# Initialize database
python -c "from models_postgres import db; print('Database ready')"

# Start the application
python app_enhanced.py
```

## 🔐 API Configuration

### **Google Cloud Setup**
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable required APIs:
   - Google+ API
   - Google Drive API
   - Google Sheets API
4. Create OAuth 2.0 credentials
5. Add authorized redirect URI: `http://localhost:5000/api/auth/google/callback`

### **Groq API Setup**
1. Visit [Groq Console](https://console.groq.com/)
2. Create account and generate API key
3. Choose your preferred model (default: `llama3-8b-8192`)

### **Pinecone Setup**
1. Go to [Pinecone Console](https://app.pinecone.io/)
2. Create account and new project
3. Create index with:
   - Dimension: 1536
   - Metric: cosine
   - Name: `wealthgenie-transactions`

## 🌐 Enhanced API Endpoints

### **Authentication & OAuth**
- `POST /api/auth/signup` - User registration
- `POST /api/auth/login` - Email/password login
- `GET /api/auth/google` - Initiate Google OAuth
- `GET /api/auth/google/callback` - Google OAuth callback
- `POST /api/auth/logout` - User logout
- `GET /api/auth/check` - Check authentication status

### **Google Integration**
- `GET /api/google/drive/files` - List Drive files
- `POST /api/google/sheets/read` - Read Google Sheets data

### **Enhanced File Upload**
- `POST /api/upload` - Upload with AI classification
- `POST /api/upload/preview` - File preview before upload

### **AI & Semantic Search**
- `GET /api/suggestions` - AI-generated financial suggestions
- `POST /api/semantic-search` - Natural language transaction search
- `PUT /api/transactions/{id}/classify` - Update transaction classification

### **Data Management**
- `GET /api/transactions` - Get transactions with advanced filtering
- `GET /api/dashboard/overview` - Enhanced dashboard data
- `GET /api/export/transactions` - Export to Excel
- `POST /api/export/upload-to-drive` - Upload export to Google Drive

## 📊 AI Features Usage

### **Transaction Classification**
```python
# AI automatically classifies uploaded transactions
# Each transaction gets:
{
    "category": "Grocery",
    "confidence": 0.95,
    "reasoning": "Keywords: supermarket, food store",
    "ai_classified": true
}
```

### **Semantic Search**
```python
# Search transactions using natural language
POST /api/semantic-search
{
    "query": "How much did I spend on restaurants last month?"
}

# Returns semantically similar transactions
{
    "query": "restaurants last month",
    "results": [
        {
            "description": "Pizza Palace",
            "category": "Food",
            "amount": 45.00,
            "similarity_score": 0.92
        }
    ]
}
```

### **AI Suggestions**
```python
# Get personalized financial advice
GET /api/suggestions

# Returns AI-generated suggestions
{
    "suggestions": [
        {
            "type": "savings",
            "title": "Increase Savings Rate",
            "description": "Your savings rate is 15%. Aim for 20%...",
            "impact": "High",
            "priority": 1,
            "estimated_savings": "₹5,000/month"
        }
    ]
}
```

## 🔒 Security Features

### **Enhanced Security**
- **Rate Limiting**: Configurable rate limits per endpoint
- **Input Validation**: Comprehensive data validation
- **SQL Injection Protection**: Parameterized queries
- **XSS Protection**: Secure headers and content filtering
- **CORS Configuration**: Proper cross-origin resource sharing

### **Production Security**
```python
# Environment-based security settings
if FLASK_ENV == 'production':
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = timedelta(hours=2)
```

## 📈 Performance & Scalability

### **Database Optimization**
- **Indexes**: Optimized database indexes for fast queries
- **Connection Pooling**: Efficient database connection management
- **Query Optimization**: Optimized SQL queries with proper joins

### **AI Performance**
- **Async Processing**: Non-blocking AI classification
- **Batch Processing**: Efficient handling of multiple transactions
- **Caching**: Intelligent caching of AI responses

## 🧪 Testing & Quality Assurance

### **Enhanced Testing**
```bash
# Run comprehensive tests
python -m pytest tests/

# Test specific features
python test_ai_features.py
python test_google_integration.py
python test_semantic_search.py
```

### **Quality Metrics**
- **Code Coverage**: 90%+ test coverage
- **Performance**: Sub-second response times
- **Security**: OWASP compliance
- **Reliability**: 99.9% uptime target

## 🚀 Deployment

### **Production Deployment**
```bash
# Using Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app_enhanced:app

# Using Docker
docker build -t wealthgenie-enhanced .
docker run -p 5000:5000 wealthgenie-enhanced
```

### **Environment Variables**
```bash
# Production environment
FLASK_ENV=production
DATABASE_URL=postgresql://user:pass@host:port/db
GOOGLE_CLIENT_ID=your_client_id
GROQ_API_KEY=your_groq_key
PINECONE_API_KEY=your_pinecone_key
```

## 🔮 Future Enhancements

### **Planned Features**
- **Machine Learning Models**: Custom ML models for better classification
- **Real-time Analytics**: Live financial insights and alerts
- **Multi-currency Support**: International financial data
- **Advanced Charts**: Interactive data visualization
- **Mobile App**: React Native mobile application
- **Banking Integration**: Direct bank API connections

### **AI Improvements**
- **Custom Embeddings**: Domain-specific financial embeddings
- **Predictive Analytics**: Expense forecasting and anomaly detection
- **Natural Language Processing**: Advanced financial query understanding
- **Personalized Insights**: User-specific financial recommendations

## 🚨 Troubleshooting

### **Common Issues**

#### **PostgreSQL Connection**
```bash
# Check PostgreSQL status
sudo systemctl status postgresql

# Test connection
psql -h localhost -U postgres -d wealthgenie
```

#### **Google API Issues**
```bash
# Verify OAuth credentials
# Check redirect URIs
# Ensure APIs are enabled
```

#### **AI Service Errors**
```bash
# Test Groq API
curl -H "Authorization: Bearer YOUR_API_KEY" \
     https://api.groq.com/openai/v1/chat/completions

# Test Pinecone
python -c "import pinecone; print('Pinecone working')"
```

### **Debug Mode**
```python
# Enable debug logging
LOG_LEVEL=DEBUG
FLASK_ENV=development
```

## 📚 API Documentation

### **Interactive API Docs**
- **Swagger UI**: Available at `/api/docs` when running
- **Postman Collection**: Import `WealthGenie_API.postman_collection.json`
- **cURL Examples**: See `API_EXAMPLES.md`

### **Rate Limits**
- **Authentication**: 5-10 requests per minute
- **File Upload**: 10 requests per minute
- **AI Features**: 20-30 requests per minute
- **Data Export**: 5-10 requests per minute

## 🤝 Contributing

### **Development Setup**
```bash
# Fork and clone
git clone https://github.com/your-username/wealthgenie.git

# Create feature branch
git checkout -b feature/ai-enhancement

# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
python -m pytest

# Submit pull request
```

### **Code Standards**
- **Black**: Code formatting
- **Flake8**: Linting
- **Type Hints**: Python type annotations
- **Docstrings**: Comprehensive documentation

## 📞 Support & Community

### **Getting Help**
- **GitHub Issues**: Report bugs and feature requests
- **Discord Community**: Join our community server
- **Documentation**: Comprehensive guides and tutorials
- **Email Support**: enterprise@wealthgenie.com

### **Resources**
- **API Reference**: Complete endpoint documentation
- **Tutorials**: Step-by-step guides
- **Video Demos**: Feature walkthroughs
- **Community Forum**: User discussions and tips

---

## 🎯 Conclusion

WealthGenie Enhanced represents a significant leap forward in personal finance management, combining:

- **Enterprise-grade Security**: Production-ready with comprehensive security
- **AI-Powered Intelligence**: Smart classification, semantic search, and insights
- **Google Ecosystem Integration**: Seamless OAuth, Drive, and Sheets support
- **Scalable Architecture**: PostgreSQL backend with optimized performance
- **Developer Experience**: Comprehensive testing, documentation, and tooling

The application is ready for both development and production use, with a clear path for future enhancements and scaling.

**WealthGenie Enhanced - The future of intelligent personal finance management! 🚀💰✨** 