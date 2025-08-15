import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import json

class DatabaseManager:
    def __init__(self, db_path: str = 'wealthgenie.db'):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def init_database(self):
        """Initialize database tables"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Financial data table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                date TEXT NOT NULL,
                description TEXT,
                category TEXT,
                amount REAL NOT NULL,
                type TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # EMI/Loans table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS emis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                loan_name TEXT NOT NULL,
                total_amount REAL NOT NULL,
                monthly_amount REAL NOT NULL,
                remaining_months INTEGER NOT NULL,
                start_date TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Savings goals table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS savings_goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                goal_name TEXT NOT NULL,
                target_amount REAL NOT NULL,
                current_amount REAL DEFAULT 0,
                target_date TEXT,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        # Categories table for better organization
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                color TEXT DEFAULT '#3B82F6',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def get_savings_analytics(self, user_id: int) -> Dict:
        """Get savings analytics for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Get savings goals
        cursor.execute('''
            SELECT goal_name, target_amount, current_amount, target_date
            FROM savings_goals WHERE user_id = ?
        ''', (user_id,))
        
        goals = cursor.fetchall()
        
        # Calculate monthly savings trend
        cursor.execute('''
            SELECT strftime('%Y-%m', date) as month, 
                   SUM(CASE WHEN type = 'Income' THEN amount ELSE 0 END) as income,
                   SUM(CASE WHEN type = 'Expense' THEN amount ELSE 0 END) as expense
            FROM transactions 
            WHERE user_id = ? AND date >= date('now', '-12 months')
            GROUP BY month
            ORDER BY month
        ''', (user_id,))
        
        monthly_savings = cursor.fetchall()
        
        conn.close()
        
        return {
            'goals': goals,
            'monthly_savings': monthly_savings
        }

    def create_user(self, email: str, password_hash: str) -> int:
        """Create a new user and return user ID"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('INSERT INTO users (email, password_hash) VALUES (?, ?)', 
                         (email, password_hash))
            user_id = cursor.lastrowid
            
            # Insert default categories for new user
            self._insert_default_categories(cursor, user_id)
            
            conn.commit()
            return user_id
        finally:
            conn.close()
    
    def _insert_default_categories(self, cursor, user_id: int):
        """Insert default categories for a new user"""
        default_categories = [
            ('Salary', 'Income', '#10B981'),
            ('Freelance', 'Income', '#3B82F6'),
            ('Grocery', 'Expense', '#F59E0B'),
            ('Food', 'Expense', '#EF4444'),
            ('Transport', 'Expense', '#8B5CF6'),
            ('Entertainment', 'Expense', '#EC4899'),
            ('Healthcare', 'Expense', '#06B6D4'),
            ('Shopping', 'Expense', '#84CC16'),
            ('Bills', 'Expense', '#F97316')
        ]
        
        for cat_name, cat_type, color in default_categories:
            cursor.execute('INSERT INTO categories (user_id, name, type, color) VALUES (?, ?, ?, ?)',
                          (user_id, cat_name, cat_type, color))
    
    def get_user_by_email(self, email: str) -> Optional[Tuple[int, str]]:
        """Get user by email, returns (user_id, password_hash) or None"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, password_hash FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        conn.close()
        
        return user
    
    def insert_transactions(self, user_id: int, transactions_data: List[Dict]) -> int:
        """Insert multiple transactions and return count of inserted records"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        inserted_count = 0
        for transaction in transactions_data:
            try:
                cursor.execute('''
                    INSERT INTO transactions (user_id, date, description, category, amount, type)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (user_id, transaction['date'], transaction['description'], 
                      transaction['category'], transaction['amount'], transaction['type']))
                inserted_count += 1
            except Exception as e:
                print(f"Error inserting transaction: {transaction}, Error: {e}")
                continue
        
        conn.commit()
        conn.close()
        return inserted_count
    
    def get_dashboard_overview(self, user_id: int) -> Dict:
        """Get dashboard overview data for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Get total income and expenses
        cursor.execute('''
            SELECT type, SUM(amount) FROM transactions 
            WHERE user_id = ? GROUP BY type
        ''', (user_id,))
        
        totals = dict(cursor.fetchall())
        total_income = totals.get('Income', 0)
        total_expenses = totals.get('Expense', 0)
        
        # Get monthly data for current year
        cursor.execute('''
            SELECT strftime('%Y-%m', date) as month, type, SUM(amount)
            FROM transactions 
            WHERE user_id = ? AND date >= date('now', '-12 months')
            GROUP BY month, type
            ORDER BY month
        ''', (user_id,))
        
        monthly_data = cursor.fetchall()
        
        # Get category breakdown
        cursor.execute('''
            SELECT category, SUM(amount) FROM transactions 
            WHERE user_id = ? AND type = 'Expense'
            GROUP BY category
            ORDER BY SUM(amount) DESC
        ''', (user_id,))
        
        categories = dict(cursor.fetchall())
        
        # Get EMI data
        cursor.execute('''
            SELECT loan_name, monthly_amount, remaining_months, total_amount
            FROM emis WHERE user_id = ?
        ''', (user_id,))
        
        emis = cursor.fetchall()
        total_emi = sum(emi[1] for emi in emis)
        
        # Get recent transactions
        cursor.execute('''
            SELECT date, description, category, amount, type
            FROM transactions 
            WHERE user_id = ? 
            ORDER BY date DESC LIMIT 5
        ''', (user_id,))
        
        recent_transactions = cursor.fetchall()
        
        conn.close()
        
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
    
    def get_income_analytics(self, user_id: int) -> Dict:
        """Get income analytics for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Monthly income trend
        cursor.execute('''
            SELECT strftime('%Y-%m', date) as month, SUM(amount)
            FROM transactions 
            WHERE user_id = ? AND type = 'Income' AND date >= date('now', '-12 months')
            GROUP BY month
            ORDER BY month
        ''', (user_id,))
        
        monthly_income = cursor.fetchall()
        
        # Income sources
        cursor.execute('''
            SELECT category, SUM(amount) FROM transactions 
            WHERE user_id = ? AND type = 'Income'
            GROUP BY category
        ''', (user_id,))
        
        income_sources = dict(cursor.fetchall())
        
        conn.close()
        
        total_income = sum(amount for _, amount in monthly_income)
        avg_monthly = total_income / max(len(monthly_income), 1)
        
        return {
            'monthly_trend': monthly_income,
            'income_sources': income_sources,
            'total_income': total_income,
            'avg_monthly': avg_monthly
        }
    
    def get_expense_analytics(self, user_id: int) -> Dict:
        """Get expense analytics for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Monthly expense trend
        cursor.execute('''
            SELECT strftime('%Y-%m', date) as month, SUM(amount)
            FROM transactions 
            WHERE user_id = ? AND type = 'Expense' AND date >= date('now', '-12 months')
            GROUP BY month
            ORDER BY month
        ''', (user_id,))
        
        monthly_expenses = cursor.fetchall()
        
        # Category breakdown
        cursor.execute('''
            SELECT category, SUM(amount) FROM transactions 
            WHERE user_id = ? AND type = 'Expense'
            GROUP BY category
            ORDER BY SUM(amount) DESC
        ''', (user_id,))
        
        categories = dict(cursor.fetchall())
        
        # Highest single expense
        cursor.execute('''
            SELECT description, amount, category FROM transactions 
            WHERE user_id = ? AND type = 'Expense'
            ORDER BY amount DESC LIMIT 1
        ''', (user_id,))
        
        highest_expense = cursor.fetchone()
        
        conn.close()
        
        return {
            'monthly_trend': monthly_expenses,
            'categories': categories,
            'highest_expense': highest_expense,
            'most_expensive_category': max(categories.items(), key=lambda x: x[1]) if categories else None
        }
    
    def get_emis(self, user_id: int) -> List[Dict]:
        """Get EMI data for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT loan_name, total_amount, monthly_amount, remaining_months, start_date
            FROM emis WHERE user_id = ?
        ''', (user_id,))
        
        emis = cursor.fetchall()
        conn.close()
        
        emi_data = []
        for emi in emis:
            loan_name, total_amount, monthly_amount, remaining_months, start_date = emi
            paid_amount = total_amount - (monthly_amount * remaining_months)
            completion_percentage = (paid_amount / total_amount) * 100
            
            emi_data.append({
                'loan_name': loan_name,
                'total_amount': total_amount,
                'monthly_amount': monthly_amount,
                'remaining_months': remaining_months,
                'remaining_amount': monthly_amount * remaining_months,
                'completion_percentage': completion_percentage
            })
        
        return emi_data
    
    def get_categories(self, user_id: int) -> List[Tuple]:
        """Get categories for a user"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT name, type, color FROM categories 
            WHERE user_id = ? ORDER BY type, name
        ''', (user_id,))
        
        categories = cursor.fetchall()
        conn.close()
        
        return categories
    
    def export_transactions(self, user_id: int) -> pd.DataFrame:
        """Export transactions for a user as DataFrame"""
        conn = self.get_connection()
        
        query = '''
            SELECT date, description, category, amount, type
            FROM transactions 
            WHERE user_id = ? 
            ORDER BY date DESC
        '''
        
        df = pd.read_sql_query(query, conn, params=(user_id,))
        conn.close()
        
        return df

# Global database manager instance
db = DatabaseManager() 