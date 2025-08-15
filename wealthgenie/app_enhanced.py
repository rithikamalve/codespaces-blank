from flask import Flask, request, jsonify, session, send_file, redirect, url_for
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import pandas as pd
import json
import os
from datetime import datetime, timedelta
import uuid
import io
from functools import wraps
import logging
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Import our enhanced modules
from config import Config
from models_postgres import db
from utils_enhanced import google_api, ai_manager, export_manager
from utils_enhanced import validate_file_format, process_financial_data, validate_email, validate_password, sanitize_filename

# Configure logging
logging.basicConfig(level=getattr(logging, Config.LOG_LEVEL))
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)

# Rate limiting
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)

# CORS configuration
CORS(app, supports_credentials=True, origins=Config.CORS_ORIGINS)

# Ensure directories exist
os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
os.makedirs('logs', exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    return decorated_function

def rate_limit_exempt(f):
    """Decorator to exempt routes from rate limiting"""
    f.rate_limit_exempt = True
    return f

# Authentication Routes
@app.route('/api/auth/signup', methods=['POST'])
@limiter.limit("5 per minute")
def signup():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400
    
    # Validate email format
    if not validate_email(email):
        return jsonify({'error': 'Invalid email format'}), 400
    
    # Validate password strength
    is_valid, password_msg = validate_password(password)
    if not is_valid:
        return jsonify({'error': password_msg}), 400
    
    try:
        user_id = db.create_user(email, password)
        session['user_id'] = user_id
        db.update_user_login(user_id)
        return jsonify({'message': 'User created successfully', 'user_id': user_id})
    except Exception as e:
        if 'duplicate key' in str(e).lower():
            return jsonify({'error': 'User already exists'}), 400
        logger.error(f"Signup error: {e}")
        return jsonify({'error': 'Error creating user'}), 500

@app.route('/api/auth/login', methods=['POST'])
@limiter.limit("10 per minute")
def login():
    data = request.get_json()
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400
    
    user = db.get_user_by_email(email)
    
    if user and check_password_hash(user[1], password):
        session['user_id'] = user[0]
        db.update_user_login(user[0])
        return jsonify({'message': 'Login successful', 'user_id': user[0]})
    
    return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/auth/google', methods=['GET'])
@rate_limit_exempt
def google_oauth():
    """Initiate Google OAuth flow"""
    state = request.args.get('state', str(uuid.uuid4()))
    oauth_url = google_api.get_oauth_url(state)
    return jsonify({'oauth_url': oauth_url, 'state': state})

@app.route('/api/auth/google/callback', methods=['GET'])
@rate_limit_exempt
def google_oauth_callback():
    """Handle Google OAuth callback"""
    code = request.args.get('code')
    state = request.args.get('state')
    error = request.args.get('error')
    
    if error:
        return jsonify({'error': f'OAuth error: {error}'}), 400
    
    if not code:
        return jsonify({'error': 'Authorization code not received'}), 400
    
    try:
        # Exchange code for tokens
        tokens = google_api.exchange_code_for_tokens(code)
        
        # Get user info
        user_info = google_api.get_user_info(tokens['access_token'])
        
        # Check if user exists
        existing_user = db.get_user_by_google_id(user_info['sub'])
        
        if existing_user:
            # User exists, log them in
            user_id = existing_user[0]
            session['user_id'] = user_id
            db.update_user_login(user_id)
            return jsonify({
                'message': 'Google login successful',
                'user_id': user_id,
                'user_info': user_info
            })
        else:
            # Create new user
            user_id = db.create_user(user_info['email'], google_data=user_info)
            session['user_id'] = user_id
            db.update_user_login(user_id)
            return jsonify({
                'message': 'Google signup successful',
                'user_id': user_id,
                'user_info': user_info
            })
            
    except Exception as e:
        logger.error(f"Google OAuth error: {e}")
        return jsonify({'error': 'OAuth authentication failed'}), 500

@app.route('/api/auth/logout', methods=['POST'])
def logout():
    session.pop('user_id', None)
    return jsonify({'message': 'Logged out successfully'})

@app.route('/api/auth/check', methods=['GET'])
def check_auth():
    if 'user_id' in session:
        try:
            conn = db.get_connection()
            cursor = conn.cursor()
            cursor.execute('SELECT email, google_id FROM users WHERE id = %s', (session['user_id'],))
            user = cursor.fetchone()
            conn.close()
            
            if user:
                return jsonify({
                    'authenticated': True, 
                    'user_id': session['user_id'], 
                    'email': user[0],
                    'google_user': bool(user[1])
                })
        except Exception as e:
            logger.error(f"Auth check error: {e}")
    
    return jsonify({'authenticated': False}), 401

# Google Drive & Sheets Integration
@app.route('/api/google/drive/files', methods=['GET'])
@login_required
@limiter.limit("30 per minute")
def list_drive_files():
    """List files from user's Google Drive"""
    access_token = request.args.get('access_token')
    mime_type = request.args.get('mime_type')  # 'spreadsheet' or 'excel'
    
    if not access_token:
        return jsonify({'error': 'Access token required'}), 400
    
    try:
        files = google_api.list_drive_files(access_token, mime_type)
        return jsonify({'files': files})
    except Exception as e:
        logger.error(f"Drive files error: {e}")
        return jsonify({'error': 'Failed to list Drive files'}), 500

@app.route('/api/google/sheets/read', methods=['POST'])
@login_required
@limiter.limit("20 per minute")
def read_google_sheet():
    """Read data from Google Sheets"""
    data = request.get_json()
    spreadsheet_id = data.get('spreadsheet_id')
    access_token = data.get('access_token')
    range_name = data.get('range_name', 'Sheet1')
    
    if not spreadsheet_id or not access_token:
        return jsonify({'error': 'Spreadsheet ID and access token required'}), 400
    
    try:
        df = google_api.read_google_sheet(spreadsheet_id, access_token, range_name)
        
        if df.empty:
            return jsonify({'error': 'No data found in sheet'}), 400
        
        # Validate and process data
        is_valid, validation_msg = validate_file_format_from_dataframe(df)
        if not is_valid:
            return jsonify({'error': validation_msg}), 400
        
        # Process the data
        df_clean, summary = process_financial_data(df)
        
        # Preview data
        preview_data = df_clean.head(10).to_dict('records')
        
        return jsonify({
            'preview': preview_data,
            'summary': summary,
            'total_rows': len(df_clean)
        })
        
    except Exception as e:
        logger.error(f"Google Sheets read error: {e}")
        return jsonify({'error': 'Failed to read Google Sheet'}), 500

# File Upload & Processing
@app.route('/api/upload', methods=['POST'])
@login_required
@limiter.limit("10 per minute")
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file'}), 400
    
    filename = sanitize_filename(file.filename)
    filepath = os.path.join(Config.UPLOAD_FOLDER, filename)
    file.save(filepath)
    
    try:
        # Validate file format
        is_valid, validation_msg = validate_file_format(filepath)
        if not is_valid:
            os.remove(filepath)
            return jsonify({'error': validation_msg}), 400
        
        # Process Excel/CSV file
        if filename.endswith('.csv'):
            df = pd.read_csv(filepath)
        else:
            df = pd.read_excel(filepath)
        
        # Process and clean the data
        df_clean, summary = process_financial_data(df)
        
        # AI Classification
        classified_transactions = []
        for _, row in df_clean.iterrows():
            # Classify transaction using AI
            classification = ai_manager.classify_transaction(
                row['Description'], 
                row['Amount'], 
                row['Type']
            )
            
            transaction_data = {
                'date': row['Date'],
                'description': row['Description'],
                'category': classification['category'],
                'amount': row['Amount'],
                'type': row['Type'],
                'raw_description': row['Description'],
                'metadata': {
                    'ai_classified': True,
                    'confidence_score': classification['confidence'],
                    'original_category': row['Category'],
                    'classification_reasoning': classification['reasoning']
                }
            }
            
            classified_transactions.append(transaction_data)
        
        # Insert transactions into database
        imported_count = db.insert_transactions(session['user_id'], classified_transactions)
        
        # Store embeddings for semantic search
        for i, transaction in enumerate(classified_transactions):
            embedding = ai_manager.create_embedding(transaction['description'])
            ai_manager.store_embedding(
                str(i), 
                str(session['user_id']), 
                embedding,
                {'transaction_id': i, 'category': transaction['category']}
            )
        
        # Clean up uploaded file
        os.remove(filepath)
        
        return jsonify({
            'message': f'Successfully imported {imported_count} transactions',
            'summary': summary,
            'imported_count': imported_count,
            'ai_classified': True
        })
    
    except Exception as e:
        # Clean up file on error
        if os.path.exists(filepath):
            os.remove(filepath)
        logger.error(f"File upload error: {e}")
        return jsonify({'error': f'Error processing file: {str(e)}'}), 500

@app.route('/api/upload/preview', methods=['POST'])
@login_required
@limiter.limit("20 per minute")
def preview_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '' or not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file'}), 400
    
    try:
        # Process file for preview
        if file.filename.endswith('.csv'):
            df = pd.read_csv(file)
        else:
            df = pd.read_excel(file)
        
        # Return first 10 rows for preview
        preview_data = df.head(10).to_dict('records')
        columns = df.columns.tolist()
        
        return jsonify({
            'preview': preview_data,
            'columns': columns,
            'total_rows': len(df)
        })
    
    except Exception as e:
        logger.error(f"File preview error: {e}")
        return jsonify({'error': f'Error processing file: {str(e)}'}), 500

# Transaction Management
@app.route('/api/transactions', methods=['GET'])
@login_required
@limiter.limit("100 per minute")
def get_transactions():
    """Get transactions with optional filters"""
    filters = {}
    
    # Parse filter parameters
    if request.args.get('start_date'):
        filters['start_date'] = request.args.get('start_date')
    if request.args.get('end_date'):
        filters['end_date'] = request.args.get('end_date')
    if request.args.get('type'):
        filters['type'] = request.args.get('type')
    if request.args.get('category'):
        filters['category'] = request.args.get('category')
    if request.args.get('min_amount'):
        filters['min_amount'] = float(request.args.get('min_amount'))
    if request.args.get('max_amount'):
        filters['max_amount'] = float(request.args.get('max_amount'))
    if request.args.get('limit'):
        filters['limit'] = int(request.args.get('limit'))
    
    try:
        transactions = db.get_transactions(session['user_id'], filters)
        return jsonify({'transactions': transactions})
    except Exception as e:
        logger.error(f"Get transactions error: {e}")
        return jsonify({'error': 'Failed to fetch transactions'}), 500

@app.route('/api/transactions/<int:transaction_id>/classify', methods=['PUT'])
@login_required
@limiter.limit("50 per minute")
def update_transaction_classification(transaction_id):
    """Update transaction classification"""
    data = request.get_json()
    category_id = data.get('category_id')
    confidence_score = data.get('confidence_score', 1.0)
    
    if not category_id:
        return jsonify({'error': 'Category ID required'}), 400
    
    try:
        db.update_transaction_category(transaction_id, session['user_id'], category_id, confidence_score)
        return jsonify({'message': 'Transaction classification updated'})
    except Exception as e:
        logger.error(f"Update classification error: {e}")
        return jsonify({'error': 'Failed to update classification'}), 500

# Semantic Search
@app.route('/api/semantic-search', methods=['POST'])
@login_required
@limiter.limit("30 per minute")
def semantic_search():
    """Search transactions using semantic similarity"""
    data = request.get_json()
    query = data.get('query')
    
    if not query:
        return jsonify({'error': 'Search query required'}), 400
    
    try:
        # Create embedding for search query
        query_embedding = ai_manager.create_embedding(query)
        
        # Search transactions using semantic similarity
        results = db.search_transactions_semantic(session['user_id'], query_embedding, limit=20)
        
        # Format results
        formatted_results = []
        for result in results:
            formatted_results.append({
                'id': result['id'],
                'date': result['date'].isoformat() if result['date'] else None,
                'description': result['description'],
                'category': result['category_name'],
                'amount': float(result['amount']),
                'type': result['type'],
                'similarity_score': float(result['similarity']) if result['similarity'] else 0.0
            })
        
        return jsonify({
            'query': query,
            'results': formatted_results,
            'total_results': len(formatted_results)
        })
        
    except Exception as e:
        logger.error(f"Semantic search error: {e}")
        return jsonify({'error': 'Search failed'}), 500

# AI Suggestions
@app.route('/api/suggestions', methods=['GET'])
@login_required
@limiter.limit("20 per minute")
def get_ai_suggestions():
    """Get AI-generated financial suggestions"""
    try:
        # Get user's financial data
        user_data = db.get_dashboard_overview(session['user_id'])
        
        # Generate AI suggestions
        suggestions = ai_manager.generate_ai_suggestions(user_data)
        
        # Store suggestions in database
        for suggestion in suggestions:
            db.store_ai_suggestion(session['user_id'], suggestion)
        
        return jsonify({'suggestions': suggestions})
        
    except Exception as e:
        logger.error(f"AI suggestions error: {e}")
        return jsonify({'error': 'Failed to generate suggestions'}), 500

# Dashboard & Analytics
@app.route('/api/dashboard/overview', methods=['GET'])
@login_required
@limiter.limit("50 per minute")
def dashboard_overview():
    try:
        overview_data = db.get_dashboard_overview(session['user_id'])
        return jsonify(overview_data)
    except Exception as e:
        logger.error(f"Dashboard overview error: {e}")
        return jsonify({'error': f'Error fetching dashboard data: {str(e)}'}), 500

@app.route('/api/analytics/income', methods=['GET'])
@login_required
@limiter.limit("50 per minute")
def income_analytics():
    try:
        income_data = db.get_income_analytics(session['user_id'])
        return jsonify(income_data)
    except Exception as e:
        logger.error(f"Income analytics error: {e}")
        return jsonify({'error': f'Error fetching income analytics: {str(e)}'}), 500

@app.route('/api/analytics/expenses', methods=['GET'])
@login_required
@limiter.limit("50 per minute")
def expense_analytics():
    try:
        expense_data = db.get_expense_analytics(session['user_id'])
        return jsonify(expense_data)
    except Exception as e:
        logger.error(f"Expense analytics error: {e}")
        return jsonify({'error': f'Error fetching expense analytics: {str(e)}'}), 500

# Export Functionality
@app.route('/api/export/transactions', methods=['GET'])
@login_required
@limiter.limit("10 per minute")
def export_transactions():
    """Export transactions to Excel"""
    try:
        # Get filter parameters
        filters = {}
        if request.args.get('start_date'):
            filters['start_date'] = request.args.get('start_date')
        if request.args.get('end_date'):
            filters['end_date'] = request.args.get('end_date')
        if request.args.get('type'):
            filters['type'] = request.args.get('type')
        if request.args.get('category'):
            filters['category'] = request.args.get('category')
        
        # Get transactions
        transactions = db.get_transactions(session['user_id'], filters)
        
        # Export to Excel
        excel_data = export_manager.export_transactions_to_excel(transactions, filters)
        
        filename = f'wealthgenie_transactions_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        
        return send_file(
            io.BytesIO(excel_data),
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        logger.error(f"Export error: {e}")
        return jsonify({'error': f'Error exporting data: {str(e)}'}), 500

@app.route('/api/export/upload-to-drive', methods=['POST'])
@login_required
@limiter.limit("5 per minute")
def upload_export_to_drive():
    """Upload exported file to Google Drive"""
    data = request.get_json()
    access_token = data.get('access_token')
    filters = data.get('filters', {})
    folder_id = data.get('folder_id')
    
    if not access_token:
        return jsonify({'error': 'Access token required'}), 400
    
    try:
        # Get transactions
        transactions = db.get_transactions(session['user_id'], filters)
        
        # Export to Excel
        excel_data = export_manager.export_transactions_to_excel(transactions, filters)
        
        filename = f'wealthgenie_transactions_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        
        # Upload to Google Drive
        file_id = export_manager.upload_to_google_drive(excel_data, filename, access_token, folder_id)
        
        return jsonify({
            'message': 'File uploaded to Google Drive successfully',
            'file_id': file_id,
            'filename': filename
        })
        
    except Exception as e:
        logger.error(f"Drive upload error: {e}")
        return jsonify({'error': f'Error uploading to Drive: {str(e)}'}), 500

# Health check and utility endpoints
@app.route('/api/health', methods=['GET'])
@rate_limit_exempt
def health_check():
    """Application health check"""
    try:
        # Test database connection
        conn = db.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT 1')
        cursor.fetchone()
        cursor.close()
        
        # Check AI services
        ai_status = {
            'groq': bool(ai_manager.groq_client),
            'pinecone': bool(ai_manager.pinecone_index)
        }
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'version': '2.0.0',
            'database': 'connected',
            'ai_services': ai_status
        })
        
    except Exception as e:
        logger.error(f"Health check error: {e}")
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 500

# Error handlers
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(429)
def ratelimit_handler(error):
    return jsonify({'error': 'Rate limit exceeded'}), 429

@app.errorhandler(500)
def internal_error(error):
    logger.error(f"Internal server error: {error}")
    return jsonify({'error': 'Internal server error'}), 500

# Utility functions
def validate_file_format_from_dataframe(df: pd.DataFrame) -> Tuple[bool, str]:
    """Validate DataFrame format for financial data"""
    try:
        # Check required columns
        required_columns = ['Date', 'Description', 'Category', 'Amount', 'Type']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            return False, f"Missing required columns: {', '.join(missing_columns)}"
        
        # Check if file has data
        if len(df) == 0:
            return False, "File contains no data"
        
        # Validate data types
        try:
            df['Amount'] = pd.to_numeric(df['Amount'], errors='coerce')
            df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        except Exception as e:
            return False, f"Data type validation failed: {str(e)}"
        
        # Check for invalid data
        invalid_amounts = df['Amount'].isna().sum()
        invalid_dates = df['Date'].isna().sum()
        
        if invalid_amounts > 0 or invalid_dates > 0:
            return False, f"Found {invalid_amounts} invalid amounts and {invalid_dates} invalid dates"
        
        return True, "File format is valid"
        
    except Exception as e:
        return False, f"Error validating file: {str(e)}"

if __name__ == '__main__':
    print("🚀 Starting Enhanced WealthGenie Flask Backend...")
    print("📊 PostgreSQL database will be used")
    print("🤖 AI services: Transaction classification, semantic search, suggestions")
    print("🔐 Google OAuth, Drive, and Sheets integration enabled")
    print("🌐 Server will run on http://localhost:5000")
    print("📁 Upload folder:", Config.UPLOAD_FOLDER)
    print("💾 Database:", Config.DATABASE_URL)
    
    app.run(debug=Config.DEBUG, port=5000, host='0.0.0.0') 