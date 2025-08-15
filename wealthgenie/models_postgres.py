import psycopg2
import psycopg2.extras
from psycopg2.extras import RealDictCursor
from datetime import datetime, timedelta
import json
from typing import Dict, List, Tuple, Optional, Any
from config import Config
import logging

# Configure logging
logging.basicConfig(level=getattr(logging, Config.LOG_LEVEL))
logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self):
        self.config = Config()
        self.connection_pool = None
        self.init_database()
    
    def get_connection(self):
        """Get database connection from pool"""
        try:
            if self.connection_pool is None:
                self.connection_pool = psycopg2.connect(
                    host=self.config.DATABASE_HOST,
                    port=self.config.DATABASE_PORT,
                    database=self.config.DATABASE_NAME,
                    user=self.config.DATABASE_USER,
                    password=self.config.DATABASE_PASSWORD
                )
            return self.connection_pool
        except Exception as e:
            logger.error(f"Database connection error: {e}")
            raise
    
    def init_database(self):
        """Initialize database tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            # Users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id SERIAL PRIMARY KEY,
                    email VARCHAR(255) UNIQUE NOT NULL,
                    password_hash VARCHAR(255),
                    google_id VARCHAR(255) UNIQUE,
                    google_email VARCHAR(255),
                    google_picture VARCHAR(500),
                    first_name VARCHAR(100),
                    last_name VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_login TIMESTAMP,
                    is_active BOOLEAN DEFAULT TRUE
                )
            ''')
            
            # Categories table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS categories (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    name VARCHAR(100) NOT NULL,
                    type VARCHAR(20) NOT NULL CHECK (type IN ('Income', 'Expense')),
                    color VARCHAR(7) DEFAULT '#3B82F6',
                    icon VARCHAR(50),
                    is_default BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, name, type)
                )
            ''')
            
            # Transactions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    date DATE NOT NULL,
                    description TEXT NOT NULL,
                    category_id INTEGER REFERENCES categories(id),
                    category_name VARCHAR(100),
                    amount DECIMAL(15,2) NOT NULL,
                    type VARCHAR(20) NOT NULL CHECK (type IN ('Income', 'Expense')),
                    raw_description TEXT,
                    confidence_score DECIMAL(3,2),
                    ai_classified BOOLEAN DEFAULT FALSE,
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # EMIs and Loans table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS emis (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    loan_name VARCHAR(200) NOT NULL,
                    loan_type VARCHAR(50) NOT NULL,
                    total_amount DECIMAL(15,2) NOT NULL,
                    monthly_amount DECIMAL(15,2) NOT NULL,
                    remaining_months INTEGER NOT NULL,
                    start_date DATE NOT NULL,
                    interest_rate DECIMAL(5,2),
                    lender VARCHAR(100),
                    status VARCHAR(20) DEFAULT 'Active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Savings Goals table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS savings_goals (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    goal_name VARCHAR(200) NOT NULL,
                    target_amount DECIMAL(15,2) NOT NULL,
                    current_amount DECIMAL(15,2) DEFAULT 0,
                    target_date DATE,
                    priority VARCHAR(20) DEFAULT 'Medium',
                    status VARCHAR(20) DEFAULT 'Active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # AI Suggestions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS ai_suggestions (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    suggestion_type VARCHAR(50) NOT NULL,
                    title VARCHAR(200) NOT NULL,
                    description TEXT NOT NULL,
                    impact VARCHAR(20) DEFAULT 'Medium',
                    category VARCHAR(100),
                    priority INTEGER DEFAULT 3,
                    is_implemented BOOLEAN DEFAULT FALSE,
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP
                )
            ''')
            
            # Uploaded Files table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS uploaded_files (
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    filename VARCHAR(255) NOT NULL,
                    original_filename VARCHAR(255) NOT NULL,
                    file_type VARCHAR(20) NOT NULL,
                    file_size BIGINT NOT NULL,
                    google_drive_id VARCHAR(255),
                    google_sheets_id VARCHAR(255),
                    status VARCHAR(20) DEFAULT 'Processing',
                    transaction_count INTEGER DEFAULT 0,
                    metadata JSONB,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processed_at TIMESTAMP
                )
            ''')
            
            # Transaction Embeddings table for semantic search
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transaction_embeddings (
                    id SERIAL PRIMARY KEY,
                    transaction_id INTEGER REFERENCES transactions(id) ON DELETE CASCADE,
                    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
                    embedding_vector REAL[],
                    embedding_model VARCHAR(50),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create indexes for better performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions(user_id, date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_transactions_type ON transactions(type)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_categories_user_type ON categories(user_id, type)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_ai_suggestions_user ON ai_suggestions(user_id, created_at)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_uploaded_files_user ON uploaded_files(user_id, created_at)')
            
            # Create updated_at trigger function
            cursor.execute('''
                CREATE OR REPLACE FUNCTION update_updated_at_column()
                RETURNS TRIGGER AS $$
                BEGIN
                    NEW.updated_at = CURRENT_TIMESTAMP;
                    RETURN NEW;
                END;
                $$ language 'plpgsql';
            ''')
            
            # Create triggers for updated_at
            tables_with_updated_at = ['users', 'transactions', 'emis', 'savings_goals', 'ai_suggestions', 'uploaded_files']
            for table in tables_with_updated_at:
                cursor.execute(f'''
                    DROP TRIGGER IF EXISTS update_{table}_updated_at ON {table};
                    CREATE TRIGGER update_{table}_updated_at
                        BEFORE UPDATE ON {table}
                        FOR EACH ROW
                        EXECUTE FUNCTION update_updated_at_column();
                ''')
            
            conn.commit()
            logger.info("Database initialized successfully")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Database initialization error: {e}")
            raise
        finally:
            cursor.close()
    
    def create_user(self, email: str, password_hash: str = None, google_data: Dict = None) -> int:
        """Create a new user and return user ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            if google_data:
                cursor.execute('''
                    INSERT INTO users (email, google_id, google_email, google_picture, first_name, last_name)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                ''', (
                    email,
                    google_data.get('sub'),
                    google_data.get('email'),
                    google_data.get('picture'),
                    google_data.get('given_name'),
                    google_data.get('family_name')
                ))
            else:
                cursor.execute('''
                    INSERT INTO users (email, password_hash)
                    VALUES (%s, %s)
                    RETURNING id
                ''', (email, password_hash))
            
            user_id = cursor.fetchone()[0]
            
            # Insert default categories for new user
            self._insert_default_categories(cursor, user_id)
            
            conn.commit()
            return user_id
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error creating user: {e}")
            raise
        finally:
            cursor.close()
    
    def _insert_default_categories(self, cursor, user_id: int):
        """Insert default categories for a new user"""
        default_categories = [
            ('Salary', 'Income', '#10B981'),
            ('Freelance', 'Income', '#3B82F6'),
            ('Investment', 'Income', '#8B5CF6'),
            ('Grocery', 'Expense', '#F59E0B'),
            ('Food', 'Expense', '#EF4444'),
            ('Transport', 'Expense', '#8B5CF6'),
            ('Entertainment', 'Expense', '#EC4899'),
            ('Healthcare', 'Expense', '#06B6D4'),
            ('Shopping', 'Expense', '#84CC16'),
            ('Bills', 'Expense', '#F97316'),
            ('EMI', 'Expense', '#EF4444'),
            ('Education', 'Expense', '#10B981')
        ]
        
        for cat_name, cat_type, color in default_categories:
            cursor.execute('''
                INSERT INTO categories (user_id, name, type, color, is_default)
                VALUES (%s, %s, %s, %s, %s)
            ''', (user_id, cat_name, cat_type, color, True))
    
    def get_user_by_email(self, email: str) -> Optional[Tuple]:
        """Get user by email"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('SELECT id, password_hash, google_id FROM users WHERE email = %s', (email,))
            user = cursor.fetchone()
            return user
        finally:
            cursor.close()
    
    def get_user_by_google_id(self, google_id: str) -> Optional[Tuple]:
        """Get user by Google ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('SELECT id, email, google_id FROM users WHERE google_id = %s', (google_id,))
            user = cursor.fetchone()
            return user
        finally:
            cursor.close()
    
    def update_user_login(self, user_id: int):
        """Update user's last login timestamp"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('UPDATE users SET last_login = CURRENT_TIMESTAMP WHERE id = %s', (user_id,))
            conn.commit()
        finally:
            cursor.close()
    
    def insert_transactions(self, user_id: int, transactions_data: List[Dict]) -> int:
        """Insert multiple transactions and return count of inserted records"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        inserted_count = 0
        try:
            for transaction in transactions_data:
                cursor.execute('''
                    INSERT INTO transactions (user_id, date, description, category_name, amount, type, raw_description, metadata)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ''', (
                    user_id,
                    transaction['date'],
                    transaction['description'],
                    transaction['category'],
                    transaction['amount'],
                    transaction['type'],
                    transaction.get('raw_description', transaction['description']),
                    json.dumps(transaction.get('metadata', {}))
                ))
                inserted_count += 1
            
            conn.commit()
            return inserted_count
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error inserting transactions: {e}")
            raise
        finally:
            cursor.close()
    
    def get_dashboard_overview(self, user_id: int) -> Dict:
        """Get dashboard overview data for a user"""
        conn = self.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        try:
            # Get total income and expenses
            cursor.execute('''
                SELECT type, SUM(amount) as total
                FROM transactions 
                WHERE user_id = %s GROUP BY type
            ''', (user_id,))
            
            totals = {row['type']: float(row['total']) for row in cursor.fetchall()}
            total_income = totals.get('Income', 0)
            total_expenses = totals.get('Expense', 0)
            
            # Get monthly data for current year
            cursor.execute('''
                SELECT 
                    DATE_TRUNC('month', date) as month,
                    type,
                    SUM(amount) as total
                FROM transactions 
                WHERE user_id = %s AND date >= CURRENT_DATE - INTERVAL '12 months'
                GROUP BY DATE_TRUNC('month', date), type
                ORDER BY month
            ''', (user_id,))
            
            monthly_data = cursor.fetchall()
            
            # Get category breakdown
            cursor.execute('''
                SELECT category_name, SUM(amount) as total
                FROM transactions 
                WHERE user_id = %s AND type = 'Expense'
                GROUP BY category_name
                ORDER BY SUM(amount) DESC
            ''', (user_id,))
            
            categories = {row['category_name']: float(row['total']) for row in cursor.fetchall()}
            
            # Get EMI data
            cursor.execute('''
                SELECT loan_name, monthly_amount, remaining_months, total_amount
                FROM emis WHERE user_id = %s AND status = 'Active'
            ''', (user_id,))
            
            emis = cursor.fetchall()
            total_emi = sum(float(emi['monthly_amount']) for emi in emis)
            
            # Get recent transactions
            cursor.execute('''
                SELECT date, description, category_name, amount, type
                FROM transactions 
                WHERE user_id = %s 
                ORDER BY date DESC LIMIT 5
            ''', (user_id,))
            
            recent_transactions = cursor.fetchall()
            
            return {
                'total_income': total_income,
                'total_expenses': total_expenses,
                'savings': total_income - total_expenses,
                'monthly_data': monthly_data,
                'categories': categories,
                'total_emi': total_emi,
                'emi_count': len(emis),
                'recent_transactions': recent_transactions
            }
            
        finally:
            cursor.close()
    
    def get_transactions(self, user_id: int, filters: Dict = None) -> List[Dict]:
        """Get transactions with optional filters"""
        conn = self.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        try:
            query = '''
                SELECT t.*, c.name as category_name, c.color as category_color
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.user_id = %s
            '''
            params = [user_id]
            
            if filters:
                if filters.get('start_date'):
                    query += ' AND t.date >= %s'
                    params.append(filters['start_date'])
                
                if filters.get('end_date'):
                    query += ' AND t.date <= %s'
                    params.append(filters['end_date'])
                
                if filters.get('type'):
                    query += ' AND t.type = %s'
                    params.append(filters['type'])
                
                if filters.get('category'):
                    query += ' AND t.category_name = %s'
                    params.append(filters['category'])
                
                if filters.get('min_amount'):
                    query += ' AND t.amount >= %s'
                    params.append(filters['min_amount'])
                
                if filters.get('max_amount'):
                    query += ' AND t.amount <= %s'
                    params.append(filters['max_amount'])
            
            query += ' ORDER BY t.date DESC'
            
            if filters.get('limit'):
                query += ' LIMIT %s'
                params.append(filters['limit'])
            
            cursor.execute(query, params)
            return cursor.fetchall()
            
        finally:
            cursor.close()
    
    def update_transaction_category(self, transaction_id: int, user_id: int, category_id: int, confidence_score: float = None):
        """Update transaction category and AI classification"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE transactions 
                SET category_id = %s, ai_classified = TRUE, confidence_score = %s, updated_at = CURRENT_TIMESTAMP
                WHERE id = %s AND user_id = %s
            ''', (category_id, confidence_score, transaction_id, user_id))
            
            conn.commit()
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error updating transaction category: {e}")
            raise
        finally:
            cursor.close()
    
    def store_ai_suggestion(self, user_id: int, suggestion_data: Dict):
        """Store AI-generated suggestion"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO ai_suggestions (user_id, suggestion_type, title, description, impact, category, priority, metadata)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            ''', (
                user_id,
                suggestion_data['type'],
                suggestion_data['title'],
                suggestion_data['description'],
                suggestion_data.get('impact', 'Medium'),
                suggestion_data.get('category'),
                suggestion_data.get('priority', 3),
                json.dumps(suggestion_data.get('metadata', {}))
            ))
            
            conn.commit()
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error storing AI suggestion: {e}")
            raise
        finally:
            cursor.close()
    
    def get_ai_suggestions(self, user_id: int, limit: int = 10) -> List[Dict]:
        """Get AI suggestions for a user"""
        conn = self.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        try:
            cursor.execute('''
                SELECT * FROM ai_suggestions 
                WHERE user_id = %s AND (expires_at IS NULL OR expires_at > CURRENT_TIMESTAMP)
                ORDER BY priority ASC, created_at DESC 
                LIMIT %s
            ''', (user_id, limit))
            
            return cursor.fetchall()
            
        finally:
            cursor.close()
    
    def store_transaction_embedding(self, transaction_id: int, user_id: int, embedding_vector: List[float], model: str):
        """Store transaction embedding for semantic search"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO transaction_embeddings (transaction_id, user_id, embedding_vector, embedding_model)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (transaction_id) DO UPDATE SET
                    embedding_vector = EXCLUDED.embedding_vector,
                    embedding_model = EXCLUDED.embedding_model,
                    created_at = CURRENT_TIMESTAMP
            ''', (transaction_id, user_id, embedding_vector, model))
            
            conn.commit()
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error storing transaction embedding: {e}")
            raise
        finally:
            cursor.close()
    
    def search_transactions_semantic(self, user_id: int, query_embedding: List[float], limit: int = 10) -> List[Dict]:
        """Search transactions using semantic similarity"""
        conn = self.get_connection()
        cursor = conn.cursor(cursor_factory=RealDictCursor)
        
        try:
            # Use cosine similarity for vector search
            cursor.execute('''
                SELECT 
                    t.*,
                    c.name as category_name,
                    c.color as category_color,
                    (te.embedding_vector <=> %s) as similarity
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                JOIN transaction_embeddings te ON t.id = te.transaction_id
                WHERE t.user_id = %s
                ORDER BY similarity ASC
                LIMIT %s
            ''', (query_embedding, user_id, limit))
            
            return cursor.fetchall()
            
        finally:
            cursor.close()
    
    def close(self):
        """Close database connection"""
        if self.connection_pool:
            self.connection_pool.close()

# Global database manager instance
db = DatabaseManager() 