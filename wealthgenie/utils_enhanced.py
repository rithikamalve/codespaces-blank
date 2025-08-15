import pandas as pd
import os
import re
import json
import requests
from typing import Dict, List, Tuple, Optional, Any
from datetime import datetime, timedelta
import logging
from config import Config
import groq
import pinecone
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import Flow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
import io

# Configure logging
logging.basicConfig(level=getattr(logging, Config.LOG_LEVEL))
logger = logging.getLogger(__name__)

class GoogleAPIManager:
    """Manages Google OAuth, Drive, and Sheets API interactions"""
    
    def __init__(self):
        self.config = Config()
        self.credentials = None
        self.drive_service = None
        self.sheets_service = None
    
    def get_oauth_url(self, state: str = None) -> str:
        """Generate Google OAuth URL"""
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.config.GOOGLE_CLIENT_ID,
                    "client_secret": self.config.GOOGLE_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.config.GOOGLE_REDIRECT_URI]
                }
            },
            scopes=[
                'https://www.googleapis.com/auth/userinfo.profile',
                'https://www.googleapis.com/auth/userinfo.email',
                'https://www.googleapis.com/auth/drive.readonly',
                'https://www.googleapis.com/auth/spreadsheets.readonly'
            ]
        )
        
        if state:
            flow.state = state
            
        return flow.authorization_url()[0]
    
    def exchange_code_for_tokens(self, code: str) -> Dict:
        """Exchange authorization code for access tokens"""
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": self.config.GOOGLE_CLIENT_ID,
                    "client_secret": self.config.GOOGLE_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [self.config.GOOGLE_REDIRECT_URI]
                }
            },
            scopes=[
                'https://www.googleapis.com/auth/userinfo.profile',
                'https://www.googleapis.com/auth/userinfo.email',
                'https://www.googleapis.com/auth/drive.readonly',
                'https://www.googleapis.com/auth/spreadsheets.readonly'
            ]
        )
        
        flow.fetch_token(code=code)
        return {
            'access_token': flow.credentials.token,
            'refresh_token': flow.credentials.refresh_token,
            'token_uri': flow.credentials.token_uri,
            'client_id': flow.credentials.client_id,
            'client_secret': flow.credentials.client_secret,
            'scopes': flow.credentials.scopes
        }
    
    def get_user_info(self, access_token: str) -> Dict:
        """Get user information from Google"""
        try:
            response = requests.get(
                'https://www.googleapis.com/oauth2/v2/userinfo',
                headers={'Authorization': f'Bearer {access_token}'}
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error getting user info: {e}")
            raise
    
    def list_drive_files(self, access_token: str, mime_type: str = None) -> List[Dict]:
        """List files from Google Drive"""
        try:
            credentials = Credentials(access_token)
            service = build('drive', 'v3', credentials=credentials)
            
            query = "trashed=false"
            if mime_type:
                if mime_type == 'spreadsheet':
                    query += " and mimeType='application/vnd.google-apps.spreadsheet'"
                elif mime_type == 'excel':
                    query += " and (mimeType='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' or mimeType='application/vnd.ms-excel')"
            
            results = service.files().list(
                q=query,
                pageSize=50,
                fields="nextPageToken, files(id, name, mimeType, modifiedTime, size)"
            ).execute()
            
            return results.get('files', [])
            
        except Exception as e:
            logger.error(f"Error listing Drive files: {e}")
            raise
    
    def download_drive_file(self, file_id: str, access_token: str) -> Tuple[bytes, str]:
        """Download file from Google Drive"""
        try:
            credentials = Credentials(access_token)
            service = build('drive', 'v3', credentials=credentials)
            
            # Get file metadata
            file_metadata = service.files().get(fileId=file_id).execute()
            filename = file_metadata['name']
            
            # Download file content
            request = service.files().get_media(fileId=file_id)
            file_content = io.BytesIO()
            downloader = MediaIoBaseDownload(file_content, request)
            
            done = False
            while not done:
                status, done = downloader.next_chunk()
            
            return file_content.getvalue(), filename
            
        except Exception as e:
            logger.error(f"Error downloading Drive file: {e}")
            raise
    
    def read_google_sheet(self, spreadsheet_id: str, access_token: str, range_name: str = 'Sheet1') -> pd.DataFrame:
        """Read data from Google Sheets"""
        try:
            credentials = Credentials(access_token)
            service = build('sheets', 'v4', credentials=credentials)
            
            result = service.spreadsheets().values().get(
                spreadsheetId=spreadsheet_id,
                range=range_name
            ).execute()
            
            values = result.get('values', [])
            if not values:
                return pd.DataFrame()
            
            # Convert to DataFrame
            df = pd.DataFrame(values[1:], columns=values[0])
            return df
            
        except Exception as e:
            logger.error(f"Error reading Google Sheet: {e}")
            raise

class AIManager:
    """Manages AI transaction classification and suggestions"""
    
    def __init__(self):
        self.config = Config()
        self.groq_client = None
        self.pinecone_index = None
        self._initialize_ai_services()
    
    def _initialize_ai_services(self):
        """Initialize AI services (Groq and Pinecone)"""
        try:
            # Initialize Groq client
            if self.config.GROQ_API_KEY:
                self.groq_client = groq.Groq(api_key=self.config.GROQ_API_KEY)
                logger.info("Groq client initialized successfully")
            
            # Initialize Pinecone
            if self.config.PINECONE_API_KEY and self.config.PINECONE_ENVIRONMENT:
                pinecone.init(
                    api_key=self.config.PINECONE_API_KEY,
                    environment=self.config.PINECONE_ENVIRONMENT
                )
                
                # Get or create index
                if self.config.PINECONE_INDEX_NAME not in pinecone.list_indexes():
                    pinecone.create_index(
                        name=self.config.PINECONE_INDEX_NAME,
                        dimension=1536,  # OpenAI embedding dimension
                        metric='cosine'
                    )
                
                self.pinecone_index = pinecone.Index(self.config.PINECONE_INDEX_NAME)
                logger.info("Pinecone index initialized successfully")
                
        except Exception as e:
            logger.warning(f"AI services initialization failed: {e}")
    
    def classify_transaction(self, description: str, amount: float, transaction_type: str) -> Dict:
        """Classify transaction using AI"""
        if not self.groq_client:
            return self._fallback_classification(description, amount, transaction_type)
        
        try:
            prompt = f"""
            Classify this financial transaction:
            Description: {description}
            Amount: {amount}
            Type: {transaction_type}
            
            Return a JSON response with:
            {{
                "category": "best_category_name",
                "confidence": 0.95,
                "reasoning": "brief explanation",
                "suggested_keywords": ["keyword1", "keyword2"]
            }}
            
            Use these categories for expenses: Grocery, Food, Transport, Entertainment, Healthcare, Shopping, Bills, EMI, Education, Utilities, Insurance, Travel, Clothing, Beauty, Sports, Pets, Gifts, Charity, Taxes, Other
            
            Use these categories for income: Salary, Freelance, Investment, Business, Rental, Commission, Bonus, Refund, Other
            """
            
            response = self.groq_client.chat.completions.create(
                model=self.config.GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=200
            )
            
            content = response.choices[0].message.content
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return {
                    'category': result.get('category', 'Other'),
                    'confidence': result.get('confidence', 0.8),
                    'reasoning': result.get('reasoning', 'AI classification'),
                    'suggested_keywords': result.get('suggested_keywords', [])
                }
            
            return self._fallback_classification(description, amount, transaction_type)
            
        except Exception as e:
            logger.error(f"AI classification error: {e}")
            return self._fallback_classification(description, amount, transaction_type)
    
    def _fallback_classification(self, description: str, amount: float, transaction_type: str) -> Dict:
        """Fallback classification using rule-based approach"""
        description_lower = description.lower()
        
        # Expense categories
        if transaction_type == 'Expense':
            if any(word in description_lower for word in ['grocery', 'supermarket', 'food store']):
                category = 'Grocery'
            elif any(word in description_lower for word in ['restaurant', 'cafe', 'dining', 'food']):
                category = 'Food'
            elif any(word in description_lower for word in ['petrol', 'gas', 'fuel', 'uber', 'taxi', 'transport']):
                category = 'Transport'
            elif any(word in description_lower for word in ['movie', 'cinema', 'entertainment', 'game']):
                category = 'Entertainment'
            elif any(word in description_lower for word in ['medical', 'hospital', 'doctor', 'pharmacy']):
                category = 'Healthcare'
            elif any(word in description_lower for word in ['shopping', 'amazon', 'flipkart', 'store']):
                category = 'Shopping'
            elif any(word in description_lower for word in ['electricity', 'water', 'gas', 'internet', 'phone']):
                category = 'Bills'
            elif any(word in description_lower for word in ['loan', 'emi', 'credit']):
                category = 'EMI'
            elif any(word in description_lower for word in ['school', 'college', 'course', 'training']):
                category = 'Education'
            else:
                category = 'Other'
        else:
            # Income categories
            if any(word in description_lower for word in ['salary', 'payroll', 'wage']):
                category = 'Salary'
            elif any(word in description_lower for word in ['freelance', 'contract', 'project']):
                category = 'Freelance'
            elif any(word in description_lower for word in ['investment', 'dividend', 'interest', 'profit']):
                category = 'Investment'
            elif any(word in description_lower for word in ['business', 'sales', 'revenue']):
                category = 'Business'
            else:
                category = 'Other'
        
        return {
            'category': category,
            'confidence': 0.7,
            'reasoning': 'Rule-based classification',
            'suggested_keywords': []
        }
    
    def generate_ai_suggestions(self, user_data: Dict) -> List[Dict]:
        """Generate AI-powered financial suggestions"""
        if not self.groq_client:
            return self._generate_fallback_suggestions(user_data)
        
        try:
            prompt = f"""
            Based on this financial data, provide 5 personalized financial suggestions:
            
            Total Income: {user_data.get('total_income', 0)}
            Total Expenses: {user_data.get('total_expenses', 0)}
            Savings Rate: {((user_data.get('total_income', 0) - user_data.get('total_expenses', 0)) / max(user_data.get('total_income', 1), 1) * 100):.1f}%
            Top Expense Categories: {list(user_data.get('categories', {}).keys())[:3]}
            EMI Burden: {user_data.get('total_emi', 0)}
            
            Return JSON array with suggestions:
            [
                {{
                    "type": "savings|investment|expense|debt",
                    "title": "Suggestion Title",
                    "description": "Detailed description",
                    "impact": "High|Medium|Low",
                    "category": "Category name",
                    "priority": 1-5,
                    "estimated_savings": "Amount or percentage",
                    "action_items": ["action1", "action2"]
                }}
            ]
            """
            
            response = self.groq_client.chat.completions.create(
                model=self.config.GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=500
            )
            
            content = response.choices[0].message.content
            json_match = re.search(r'\[.*\]', content, re.DOTALL)
            if json_match:
                suggestions = json.loads(json_match.group())
                return suggestions
            
            return self._generate_fallback_suggestions(user_data)
            
        except Exception as e:
            logger.error(f"AI suggestions error: {e}")
            return self._generate_fallback_suggestions(user_data)
    
    def _generate_fallback_suggestions(self, user_data: Dict) -> List[Dict]:
        """Generate fallback suggestions using rule-based approach"""
        suggestions = []
        
        total_income = user_data.get('total_income', 0)
        total_expenses = user_data.get('total_expenses', 0)
        savings_rate = ((total_income - total_expenses) / max(total_income, 1) * 100) if total_income > 0 else 0
        
        # Savings suggestions
        if savings_rate < 20:
            suggestions.append({
                'type': 'savings',
                'title': 'Increase Your Savings Rate',
                'description': f'Your current savings rate is {savings_rate:.1f}%. Aim for 20% by reducing non-essential expenses.',
                'impact': 'High',
                'category': 'Savings',
                'priority': 1,
                'estimated_savings': f'₹{int(total_income * 0.05):,}/month',
                'action_items': ['Review monthly expenses', 'Set up automatic savings', 'Create budget categories']
            })
        
        # Expense optimization
        categories = user_data.get('categories', {})
        if categories:
            top_category = max(categories.items(), key=lambda x: x[1])
            if top_category[1] > total_income * 0.3:
                suggestions.append({
                    'type': 'expense',
                    'title': f'Optimize {top_category[0]} Spending',
                    'description': f'{top_category[0]} accounts for {top_category[1]/total_income*100:.1f}% of your income.',
                    'impact': 'Medium',
                    'category': top_category[0],
                    'priority': 2,
                    'estimated_savings': f'₹{int(top_category[1] * 0.15):,}/month',
                    'action_items': ['Find cheaper alternatives', 'Negotiate better rates', 'Set spending limits']
                })
        
        # Investment suggestions
        if savings_rate > 15:
            suggestions.append({
                'type': 'investment',
                'title': 'Start Investment Portfolio',
                'description': f'With a {savings_rate:.1f}% savings rate, consider investing for long-term wealth.',
                'impact': 'High',
                'category': 'Investment',
                'priority': 2,
                'estimated_savings': '10-15% annual returns',
                'action_items': ['Open SIP account', 'Diversify investments', 'Consult financial advisor']
            })
        
        return suggestions[:5]
    
    def create_embedding(self, text: str) -> List[float]:
        """Create embedding for semantic search"""
        if not self.groq_client:
            # Return dummy embedding for testing
            return [0.1] * 1536
        
        try:
            prompt = f"Create a numerical representation for this text: {text}"
            
            response = self.groq_client.chat.completions.create(
                model=self.config.GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=100
            )
            
            # For now, return a simple hash-based embedding
            # In production, use proper embedding models
            import hashlib
            hash_obj = hashlib.md5(text.encode())
            hash_hex = hash_obj.hexdigest()
            
            # Convert hash to 1536-dimensional vector
            embedding = []
            for i in range(1536):
                start = (i * 4) % len(hash_hex)
                end = start + 4
                hex_val = hash_hex[start:end].ljust(4, '0')
                embedding.append((int(hex_val, 16) / 65535.0) - 0.5)
            
            return embedding
            
        except Exception as e:
            logger.error(f"Embedding creation error: {e}")
            return [0.1] * 1536
    
    def store_embedding(self, transaction_id: str, user_id: str, embedding: List[float], metadata: Dict = None):
        """Store embedding in Pinecone"""
        if not self.pinecone_index:
            logger.warning("Pinecone not available, skipping embedding storage")
            return
        
        try:
            self.pinecone_index.upsert(
                vectors=[{
                    'id': f"{user_id}_{transaction_id}",
                    'values': embedding,
                    'metadata': metadata or {}
                }]
            )
            logger.info(f"Embedding stored for transaction {transaction_id}")
            
        except Exception as e:
            logger.error(f"Error storing embedding: {e}")

class ExportManager:
    """Manages data export functionality"""
    
    def __init__(self):
        self.config = Config()
    
    def export_transactions_to_excel(self, transactions: List[Dict], filters: Dict = None) -> bytes:
        """Export transactions to Excel format"""
        try:
            # Convert to DataFrame
            df = pd.DataFrame(transactions)
            
            # Add filter information
            if filters:
                filter_info = pd.DataFrame([filters])
                df = pd.concat([filter_info, df], ignore_index=True)
            
            # Create Excel file in memory
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Transactions', index=False)
                
                # Add summary sheet
                if len(transactions) > 0:
                    summary_data = {
                        'Metric': ['Total Transactions', 'Total Income', 'Total Expenses', 'Net Savings'],
                        'Value': [
                            len(transactions),
                            sum(t.get('amount', 0) for t in transactions if t.get('type') == 'Income'),
                            sum(t.get('amount', 0) for t in transactions if t.get('type') == 'Expense'),
                            sum(t.get('amount', 0) for t in transactions if t.get('type') == 'Income') - 
                            sum(t.get('amount', 0) for t in transactions if t.get('type') == 'Expense')
                        ]
                    }
                    summary_df = pd.DataFrame(summary_data)
                    summary_df.to_excel(writer, sheet_name='Summary', index=False)
            
            output.seek(0)
            return output.getvalue()
            
        except Exception as e:
            logger.error(f"Export error: {e}")
            raise
    
    def upload_to_google_drive(self, file_content: bytes, filename: str, access_token: str, folder_id: str = None) -> str:
        """Upload file to Google Drive"""
        try:
            credentials = Credentials(access_token)
            service = build('drive', 'v3', credentials=credentials)
            
            file_metadata = {'name': filename}
            if folder_id:
                file_metadata['parents'] = [folder_id]
            
            media = io.BytesIO(file_content)
            file = service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id'
            ).execute()
            
            return file.get('id')
            
        except Exception as e:
            logger.error(f"Google Drive upload error: {e}")
            raise

# Global instances
google_api = GoogleAPIManager()
ai_manager = AIManager()
export_manager = ExportManager() 