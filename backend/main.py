from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, HttpUrl
from sqlalchemy import create_engine, Column, String, Float, DateTime, Integer, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from transformers import AutoModelForSequenceClassification, AutoTokenizer
import pandas as pd
import torch
from datetime import datetime
import uuid
import json
from analyzers import EscalationDetector, TrustAnalyzer
from quality_analyzer import CommentQualityAnalyzer
from scraper_v2 import ArticleScraperV2 as ArticleScraper
from passlib.context import CryptContext
from jose import JWTError, jwt
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi import Depends, status, HTTPException
from datetime import timedelta

# Security Config
SECRET_KEY = "your-secret-key-change-this-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# Database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///./newsanalyze.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Models
class Article(Base):
    __tablename__ = "articles"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String, nullable=False)
    url = Column(String, unique=True, nullable=False)
    category = Column(String)
    publish_time = Column(DateTime)
    total_comments = Column(Integer, default=0)

class Comment(Base):
    __tablename__ = "comments"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    article_id = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    author_name = Column(String)
    comment_time = Column(DateTime)
    sentiment_label = Column(String)
    sentiment_score = Column(Float)

class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)


class EscalationAlert(Base):
    __tablename__ = "escalation_alerts"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    article_id = Column(String, nullable=False, unique=True)
    risk_level = Column(String)
    escalation_score = Column(Float)
    signals = Column(Text)  # JSON with all signal values
    explanation = Column(Text)
    detected_at = Column(DateTime, default=datetime.now)

class TrustAnalysis(Base):
    __tablename__ = "trust_analysis"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    article_id = Column(String, nullable=False, unique=True)
    trust_label = Column(String)
    trust_percentage = Column(Float)
    trust_signal_count = Column(Integer)
    distrust_signal_count = Column(Integer)
    examples = Column(Text)  # JSON
    analyzed_at = Column(DateTime, default=datetime.now)

class QualityAnalysis(Base):
    __tablename__ = "quality_analysis"
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    article_id = Column(String, nullable=False, unique=True)
    total_comments = Column(Integer)
    high_quality_count = Column(Integer)
    medium_quality_count = Column(Integer)
    low_quality_count = Column(Integer)
    high_quality_pct = Column(Float)
    medium_quality_pct = Column(Float)
    low_quality_pct = Column(Float)
    avg_quality_score = Column(Float)
    avg_civility_score = Column(Float)
    avg_depth_score = Column(Float)
    editors_picks_count = Column(Integer)
    top_comments = Column(Text)  # JSON array of top comment IDs
    flagged_comments = Column(Text)  # JSON array of flagged comment IDs
    analyzed_at = Column(DateTime, default=datetime.now)

Base.metadata.create_all(bind=engine)

# Sentiment Analyzer (Singleton)
class SentimentAnalyzer:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialize()
        return cls._instance
    
    def _initialize(self):
        print("Loading sentiment model...")
        self.model_name = "cardiffnlp/twitter-roberta-base-sentiment-latest"
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.model_name)
        self.model.eval()
        print("Model loaded!")
    
    def analyze(self, text: str) -> dict:
        inputs = self.tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        with torch.no_grad():
            outputs = self.model(**inputs)
            probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
        
        scores = probs[0].tolist()
        labels = ['negative', 'neutral', 'positive']
        label_idx = torch.argmax(probs).item()
        
        return {
            'label': labels[label_idx],
            'score': scores[label_idx]
        }

sentiment_analyzer = SentimentAnalyzer()

# Advanced Analyzers
escalation_detector = EscalationDetector()
trust_analyzer = TrustAnalyzer()
quality_analyzer = CommentQualityAnalyzer()
article_scraper = ArticleScraper()

# Pydantic Models
class URLRequest(BaseModel):
    url: str

class UserCreate(BaseModel):
    email: str
    password: str

class UserLogin(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class UserResponse(BaseModel):
    id: str
    email: str
    is_active: bool

    class Config:
        from_attributes = True


# FastAPI App
app = FastAPI(title="News Comment Analyzer")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def root():
    return {"message": "News Comment Analyzer API", "status": "running"}

# --- Auth Helpers ---
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: timedelta = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=15)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise credentials_exception
    return user

# --- Auth Endpoints ---

@app.post("/register", response_model=UserResponse)
def register_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(User).filter(User.email == user.email).first()
    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    hashed_password = get_password_hash(user.password)
    new_user = User(email=user.email, hashed_password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@app.post("/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": user.email}, expires_delta=access_token_expires
    )
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/users/me", response_model=UserResponse)
async def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

@app.post("/api/v1/comments/batch")
async def upload_csv(file: UploadFile = File(...)):
    """Upload and process CSV file"""
    if not file.filename.endswith('.csv'):
        raise HTTPException(400, "File must be CSV")
    
    db = SessionLocal()
    
    try:
        # Read CSV
        df = pd.read_csv(file.file)
        
        # Validate columns
        required = ['article_url', 'article_title', 'comment_content', 'comment_time']
        if not all(col in df.columns for col in required):
            raise HTTPException(400, f"Missing columns. Required: {required}")
        
        valid_count = 0
        
        for _, row in df.iterrows():
            # Get or create article
            article = db.query(Article).filter_by(url=row['article_url']).first()
            if not article:
                article = Article(
                    title=row['article_title'],
                    url=row['article_url'],
                    category=row.get('article_category', 'general'),
                    publish_time=pd.to_datetime(row.get('article_publish_time', datetime.now()))
                )
                db.add(article)
                db.flush()
            
            # Analyze sentiment
            sentiment = sentiment_analyzer.analyze(row['comment_content'])
            
            # Create comment
            comment = Comment(
                article_id=article.id,
                content=row['comment_content'],
                author_name=row.get('author_name', 'Anonymous'),
                comment_time=pd.to_datetime(row['comment_time']),
                sentiment_label=sentiment['label'],
                sentiment_score=sentiment['score']
            )
            db.add(comment)
            valid_count += 1
        
        # Update article comment count
        for article in db.query(Article).all():
            article.total_comments = db.query(Comment).filter_by(article_id=article.id).count()
        
        # Run advanced analyses for each article
        print("Running advanced analyses...")
        for article in db.query(Article).all():
            comments = db.query(Comment).filter_by(article_id=article.id).all()
            
            if len(comments) >= 3:  # Minimum comments for meaningful analysis
                # 1. Detect Escalation
                try:
                    escalation = escalation_detector.detect(article.id, comments)
                    
                    # Clear old alert
                    db.query(EscalationAlert).filter_by(article_id=article.id).delete()
                    
                    # Save new alert
                    alert = EscalationAlert(
                        article_id=article.id,
                        risk_level=escalation['risk_level'],
                        escalation_score=escalation['escalation_score'],
                        signals=json.dumps(escalation['signals']),
                        explanation=escalation['explanation']
                    )
                    db.add(alert)
                except Exception as e:
                    print(f"Escalation detection failed for {article.id}: {e}")
                
                # 2. Analyze Trust
                try:
                    trust = trust_analyzer.analyze(comments)
                    
                    # Clear old analysis
                    db.query(TrustAnalysis).filter_by(article_id=article.id).delete()
                    
                    # Save new analysis
                    trust_record = TrustAnalysis(
                        article_id=article.id,
                        trust_label=trust['trust_label'],
                        trust_percentage=trust['trust_percentage'],
                        trust_signal_count=trust['trust_signal_count'],
                        distrust_signal_count=trust['distrust_signal_count'],
                        examples=json.dumps(trust['examples'])
                    )
                    db.add(trust_record)
                except Exception as e:
                    print(f"Trust analysis failed for {article.id}: {e}")
                
                # 3. Analyze Comment Quality
                try:
                    quality_result = quality_analyzer.analyze_batch(comments, article.title)
                    
                    # Clear old analysis
                    db.query(QualityAnalysis).filter_by(article_id=article.id).delete()
                    
                    # Save new analysis
                    quality_record = QualityAnalysis(
                        article_id=article.id,
                        total_comments=quality_result['total_comments'],
                        high_quality_count=quality_result['distribution']['high'],
                        medium_quality_count=quality_result['distribution']['medium'],
                        low_quality_count=quality_result['distribution']['low'],
                        high_quality_pct=quality_result['distribution']['high_pct'],
                        medium_quality_pct=quality_result['distribution']['medium_pct'],
                        low_quality_pct=quality_result['distribution']['low_pct'],
                        avg_quality_score=quality_result['average_scores']['quality'],
                        avg_civility_score=quality_result['average_scores']['civility'],
                        avg_depth_score=quality_result['average_scores']['depth'],
                        editors_picks_count=quality_result['editors_picks_count'],
                        top_comments=json.dumps([c['comment_id'] for c in quality_result['top_comments']]),
                        flagged_comments=json.dumps([c['comment_id'] for c in quality_result['flagged_comments']])
                    )
                    db.add(quality_record)
                except Exception as e:
                    print(f"Quality analysis failed for {article.id}: {e}")
        
        db.commit()
        print("Advanced analyses complete!")

        
        return {
            "status": "success",
            "total_rows": len(df),
            "valid_rows": valid_count
        }
    
    except Exception as e:
        db.rollback()
        raise HTTPException(500, f"Processing error: {str(e)}")
    finally:
        db.close()

@app.post("/api/v1/articles/scrape")
async def scrape_article_url(request: URLRequest):
    """Scrape article and comments from URL"""
    db = SessionLocal()
    
    try:
        # Validate URL
        # Validate URL - Updated to allow any URL with new detection logic
        # if not article_scraper.is_supported_url(request.url):
        #     raise HTTPException(400, "URL not supported.")

        
        # Scrape article and comments
        print(f"Scraping article from: {request.url}")
        scraped_data = article_scraper.scrape_article(request.url)
        
        # Check if article already exists
        existing_article = db.query(Article).filter_by(url=request.url).first()
        if existing_article:
            # Delete existing data to refresh
            db.query(Comment).filter_by(article_id=existing_article.id).delete()
            db.query(EscalationAlert).filter_by(article_id=existing_article.id).delete()
            db.query(TrustAnalysis).filter_by(article_id=existing_article.id).delete()
            db.query(QualityAnalysis).filter_by(article_id=existing_article.id).delete()
            db.delete(existing_article)
            db.commit()
        
        # Create article
        article = Article(
            title=scraped_data['article']['title'],
            url=request.url,
            category=scraped_data['article']['category'],
            publish_time=scraped_data['article']['publish_time'],
            total_comments=scraped_data['total_comments']
        )
        db.add(article)
        db.flush()
        
        print(f"Created article: {article.title} (ID: {article.id})")
        
        # Process and store comments
        valid_comments = 0
        for comment_data in scraped_data['comments']:
            # Analyze sentiment
            sentiment = sentiment_analyzer.analyze(comment_data['content'])
            
            # Create comment
            comment = Comment(
                article_id=article.id,
                content=comment_data['content'],
                author_name=comment_data['author'],
                comment_time=pd.to_datetime(comment_data['timestamp']),
                sentiment_label=sentiment['label'],
                sentiment_score=sentiment['score']
            )
            db.add(comment)
            valid_comments += 1
        
        db.commit()
        print(f"Stored {valid_comments} comments")
        
        # Run advanced analyses
        comments = db.query(Comment).filter_by(article_id=article.id).all()
        
        print(f"\n📊 Checking if analyses should run: {len(comments)} comments found")
        
        if len(comments) >= 1: 
            print("✓ Running advanced analyses...")
            
            # 1. Escalation Detection
            try:
                escalation = escalation_detector.detect(article.id, comments)
                alert = EscalationAlert(
                    article_id=article.id,
                    risk_level=escalation['risk_level'],
                    escalation_score=escalation['escalation_score'],
                    signals=json.dumps(escalation['signals']),
                    explanation=escalation['explanation']
                )
                db.add(alert)
                print(f"  ✓ Escalation: {escalation['risk_level']}")
            except Exception as e:
                print(f"  ✗ Escalation detection failed: {e}")
            
            # 2. Trust Analysis
            try:
                trust = trust_analyzer.analyze(comments)
                trust_record = TrustAnalysis(
                    article_id=article.id,
                    trust_label=trust['trust_label'],
                    trust_percentage=trust['trust_percentage'],
                    trust_signal_count=trust['trust_signal_count'],
                    distrust_signal_count=trust['distrust_signal_count'],
                    examples=json.dumps(trust['examples'])
                )
                db.add(trust_record)
                print(f"  ✓ Trust: {trust['trust_label']} ({trust['trust_percentage']}%)")
            except Exception as e:
                print(f"  ✗ Trust analysis failed: {e}")
            
            # 3. Quality Analysis
            try:
                quality_result = quality_analyzer.analyze_batch(comments, article.title)
                quality_record = QualityAnalysis(
                    article_id=article.id,
                    total_comments=quality_result['total_comments'],
                    high_quality_count=quality_result['distribution']['high'],
                    medium_quality_count=quality_result['distribution']['medium'],
                    low_quality_count=quality_result['distribution']['low'],
                    high_quality_pct=quality_result['distribution']['high_pct'],
                    medium_quality_pct=quality_result['distribution']['medium_pct'],
                    low_quality_pct=quality_result['distribution']['low_pct'],
                    avg_quality_score=quality_result['average_scores']['quality'],
                    avg_civility_score=quality_result['average_scores']['civility'],
                    avg_depth_score=quality_result['average_scores']['depth'],
                    editors_picks_count=quality_result['editors_picks_count'],
                    top_comments=json.dumps([c['comment_id'] for c in quality_result['top_comments']]),
                    flagged_comments=json.dumps([c['comment_id'] for c in quality_result['flagged_comments']])
                )
                db.add(quality_record)
                print("  ✓ Quality analysis complete")
            except Exception as e:
                print(f"  ✗ Quality analysis failed: {e}")
            
            db.commit()
            print("✓ All analyses complete!")
        else:
            print("⚠ SKIPPING analyses - No comments found")
        
        return {
            "status": "success",
            "article_id": article.id,
            "article_title": article.title,
            "total_comments": valid_comments,
            "message": scraped_data.get('message', f"Successfully scraped article with {valid_comments} comments")
        }
    
    except ValueError as e:
        db.rollback()
        raise HTTPException(400, str(e))
    except Exception as e:
        db.rollback()
        print(f"Scraping error: {str(e)}")
        raise HTTPException(500, f"Failed to scrape article: {str(e)}")
    finally:
        db.close()
    
@app.get("/api/v1/articles")
def get_articles():
    """List all articles"""
    db = SessionLocal()
    articles = db.query(Article).all()
    db.close()
    
    return {
        "total": len(articles),
        "articles": [
            {
                "id": a.id,
                "title": a.title,
                "url": a.url,
                "category": a.category,
                "total_comments": a.total_comments
            }
            for a in articles
        ]
    }

@app.get("/api/v1/articles/{article_id}/analytics")
def get_analytics(article_id: str):
    """Get article analytics"""
    db = SessionLocal()
    
    article = db.query(Article).filter_by(id=article_id).first()
    if not article:
        raise HTTPException(404, "Article not found")
    
    comments = db.query(Comment).filter_by(article_id=article_id).all()
    
    # Calculate sentiment distribution
    sentiment_counts = {'positive': 0, 'neutral': 0, 'negative': 0}
    for comment in comments:
        if comment.sentiment_label:
            sentiment_counts[comment.sentiment_label] += 1
    
    total = len(comments)
    sentiment_pct = {
        k: (v / total * 100) if total > 0 else 0
        for k, v in sentiment_counts.items()
    }
    
    db.close()
    
    return {
        "article": {
            "id": article.id,
            "title": article.title,
            "total_comments": total
        },
        "sentiment": {
            "distribution": sentiment_counts,
            "percentages": sentiment_pct
        },
        "comments": [
            {
                "id": c.id,
                "content": c.content[:100] + "..." if len(c.content) > 100 else c.content,
                "author": c.author_name,
                "sentiment": c.sentiment_label,
                "score": round(c.sentiment_score, 2)
            }
            for c in comments[:20]  # First 20 comments
        ]
    }


@app.get("/api/v1/articles/{article_id}/escalation")
def get_escalation_status(article_id: str):
    """Get escalation alert for an article"""
    db = SessionLocal()
    
    article = db.query(Article).filter_by(id=article_id).first()
    if not article:
        db.close()
        raise HTTPException(404, "Article not found")
    
    alert = db.query(EscalationAlert).filter_by(article_id=article_id).first()
    
    if not alert:
        db.close()
        return {
            'article_id': article_id,
            'risk_level': 'stable',
            'escalation_score': 0,
            'signals': {},
            'explanation': 'No escalation detected'
        }
    
    db.close()
    
    return {
        'article_id': article_id,
        'risk_level': alert.risk_level,
        'escalation_score': alert.escalation_score,
        'signals': json.loads(alert.signals) if alert.signals else {},
        'explanation': alert.explanation,
        'detected_at': alert.detected_at.isoformat() if alert.detected_at else None
    }

@app.get("/api/v1/articles/{article_id}/trust")
def get_trust_index(article_id: str):
    """Get trust analysis for an article"""
    db = SessionLocal()
    
    article = db.query(Article).filter_by(id=article_id).first()
    if not article:
        db.close()
        raise HTTPException(404, "Article not found")
    
    trust = db.query(TrustAnalysis).filter_by(article_id=article_id).first()
    
    if not trust:
        db.close()
        return {
            'article_id': article_id,
            'trust_label': 'neutral',
            'trust_percentage': 50.0,
            'trust_signal_count': 0,
            'distrust_signal_count': 0,
            'examples': {'trust': [], 'distrust': []}
        }
    
    db.close()
    
    return {
        'article_id': article_id,
        'trust_label': trust.trust_label,
        'trust_percentage': trust.trust_percentage,
        'trust_signal_count': trust.trust_signal_count,
        'distrust_signal_count': trust.distrust_signal_count,
        'examples': json.loads(trust.examples) if trust.examples else {'trust': [], 'distrust': []},
        'analyzed_at': trust.analyzed_at.isoformat() if trust.analyzed_at else None
    }

@app.get("/api/v1/articles/{article_id}/quality")
def get_quality_analysis(article_id: str):
    """Get comment quality analysis for an article"""
    db = SessionLocal()
    
    article = db.query(Article).filter_by(id=article_id).first()
    if not article:
        db.close()
        raise HTTPException(404, "Article not found")
    
    quality = db.query(QualityAnalysis).filter_by(article_id=article_id).first()
    
    if not quality:
        db.close()
        return {
            'article_id': article_id,
            'total_comments': 0,
            'distribution': {
                'high': 0, 'medium': 0, 'low': 0,
                'high_pct': 0, 'medium_pct': 0, 'low_pct': 0
            },
            'average_scores': {
                'quality': 0, 'civility': 0, 'depth': 0
            },
            'editors_picks_count': 0,
            'top_comments': [],
            'flagged_comments': []
        }
    
    # Get top and flagged comment details
    top_comment_ids = json.loads(quality.top_comments) if quality.top_comments else []
    flagged_comment_ids = json.loads(quality.flagged_comments) if quality.flagged_comments else []
    
    top_comments_data = []
    if top_comment_ids:
        top_comments = db.query(Comment).filter(Comment.id.in_(top_comment_ids)).all()
        for comment in top_comments:
            top_comments_data.append({
                'id': comment.id,
                'content': comment.content[:200],
                'author': comment.author_name,
                'sentiment': comment.sentiment_label
            })
    
    flagged_comments_data = []
    if flagged_comment_ids:
        flagged_comments = db.query(Comment).filter(Comment.id.in_(flagged_comment_ids)).all()
        for comment in flagged_comments:
            flagged_comments_data.append({
                'id': comment.id,
                'content': comment.content[:200],
                'author': comment.author_name,
                'sentiment': comment.sentiment_label
            })
    
    db.close()
    
    return {
        'article_id': article_id,
        'total_comments': quality.total_comments,
        'distribution': {
            'high': quality.high_quality_count,
            'medium': quality.medium_quality_count,
            'low': quality.low_quality_count,
            'high_pct': quality.high_quality_pct,
            'medium_pct': quality.medium_quality_pct,
            'low_pct': quality.low_quality_pct
        },
        'average_scores': {
            'quality': quality.avg_quality_score,
            'civility': quality.avg_civility_score,
            'depth': quality.avg_depth_score
        },
        'editors_picks_count': quality.editors_picks_count,
        'top_comments': top_comments_data,
        'flagged_comments': flagged_comments_data,
        'analyzed_at': quality.analyzed_at.isoformat() if quality.analyzed_at else None
    }

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
