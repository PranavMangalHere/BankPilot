# Phase 2: Database Setup & Models

**Duration:** 2-3 hours  
**Status:** ⏳ Pending (After Phase 1)  
**Prerequisites:** Phase 1 Complete

---

## 🎯 Objectives

- Create SQLAlchemy database models
- Setup Alembic for migrations
- Define relationships between entities
- Create initial database schema
- Seed sample loan products

---

## 📋 Checklist

### 2.1 Setup Database Configuration (20 mins)

#### 2.1.1 Create database.py
```python
# backend/app/database.py
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings

# Create database engine
engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False}  # For SQLite
)

# Create session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()

# Dependency for FastAPI
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

#### 2.1.2 Create config.py
```python
# backend/app/config.py
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./bankpilot.db"
    CLAUDE_API_KEY: str
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    UPLOAD_DIR: str = "./uploads"
    MAX_FILE_SIZE: int = 5242880  # 5MB
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
```

---

### 2.2 Create Database Models (60 mins)

#### 2.2.1 User Model
```python
# backend/app/models/user.py
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base

class UserType(str, enum.Enum):
    CUSTOMER = "customer"
    OFFICER = "officer"
    ADMIN = "admin"

class User(Base):
    __tablename__ = "users"
    
    user_id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    user_type = Column(Enum(UserType), default=UserType.CUSTOMER)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    profiles = relationship("Profile", back_populates="user", cascade="all, delete-orphan")
```

#### 2.2.2 Profile Model
```python
# backend/app/models/profile.py
from sqlalchemy import Column, Integer, String, Date, Numeric, ForeignKey, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base

class ProfileStatus(str, enum.Enum):
    INCOMPLETE = "incomplete"
    ACTIVE = "active"
    SUSPENDED = "suspended"

class Profile(Base):
    __tablename__ = "profiles"
    
    profile_id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    date_of_birth = Column(Date)
    gender = Column(String(20))
    profile_photo_url = Column(String(500))
    occupation = Column(String(100))
    annual_income = Column(Numeric(15, 2))
    credit_score = Column(Integer)
    employment_type = Column(String(50))
    profile_status = Column(Enum(ProfileStatus), default=ProfileStatus.INCOMPLETE)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="profiles")
    applications = relationship("LoanApplication", back_populates="profile")
```

#### 2.2.3 LoanProduct Model
```python
# backend/app/models/loan_product.py
from sqlalchemy import Column, Integer, String, Numeric, Boolean, Text, Enum
from datetime import datetime
import enum
from app.database import Base

class LoanType(str, enum.Enum):
    PERSONAL = "personal"
    HOME = "home"
    AUTO = "auto"
    BUSINESS = "business"
    EDUCATIONAL = "educational"

class LoanProduct(Base):
    __tablename__ = "loan_products"
    
    product_id = Column(Integer, primary_key=True, index=True)
    product_code = Column(String(50), unique=True, nullable=False)
    product_name = Column(String(255), nullable=False)
    loan_type = Column(Enum(LoanType), nullable=False)
    description = Column(Text)
    min_amount = Column(Numeric(15, 2), nullable=False)
    max_amount = Column(Numeric(15, 2), nullable=False)
    min_tenure_months = Column(Integer, nullable=False)
    max_tenure_months = Column(Integer, nullable=False)
    min_interest_rate = Column(Numeric(5, 2), nullable=False)
    max_interest_rate = Column(Numeric(5, 2), nullable=False)
    processing_fee = Column(Numeric(5, 2))
    min_credit_score = Column(Integer, default=600)
    min_annual_income = Column(Numeric(15, 2))
    collateral_required = Column(Boolean, default=False)
    documents_required = Column(Text)  # JSON array
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
```

#### 2.2.4 LoanApplication Model
```python
# backend/app/models/loan_application.py
from sqlalchemy import Column, Integer, String, Numeric, ForeignKey, DateTime, Text, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base

class ApplicationStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    DISBURSED = "disbursed"

class LoanApplication(Base):
    __tablename__ = "loan_applications"
    
    application_id = Column(Integer, primary_key=True, index=True)
    application_code = Column(String(50), unique=True, nullable=False)
    profile_id = Column(Integer, ForeignKey("profiles.profile_id"), nullable=False)
    product_id = Column(Integer, ForeignKey("loan_products.product_id"))
    loan_amount_requested = Column(Numeric(15, 2), nullable=False)
    tenure_months_requested = Column(Integer, nullable=False)
    loan_purpose = Column(Text)
    status = Column(Enum(ApplicationStatus), default=ApplicationStatus.DRAFT)
    submitted_date = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    profile = relationship("Profile", back_populates="applications")
    suggestions = relationship("ApplicationSuggestion", back_populates="application")
```

#### 2.2.5 ApplicationSuggestion Model
```python
# backend/app/models/application_suggestion.py
from sqlalchemy import Column, Integer, String, Numeric, ForeignKey, DateTime, Text, Enum
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from app.database import Base

class SuggestionConfidence(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    VERY_HIGH = "very_high"

class ApplicationSuggestion(Base):
    __tablename__ = "application_suggestions"
    
    suggestion_id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("loan_applications.application_id"), nullable=False)
    product_id = Column(Integer, ForeignKey("loan_products.product_id"))
    suggestion_text = Column(Text, nullable=False)
    reasoning = Column(Text, nullable=False)
    confidence_level = Column(Enum(SuggestionConfidence), nullable=False)
    confidence_score = Column(Numeric(5, 2), nullable=False)
    suggested_amount = Column(Numeric(15, 2))
    suggested_tenure = Column(Integer)
    suggested_interest_rate = Column(Numeric(5, 2))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    application = relationship("LoanApplication", back_populates="suggestions")
```

#### 2.2.6 Create models __init__.py
```python
# backend/app/models/__init__.py
from app.database import Base
from app.models.user import User
from app.models.profile import Profile
from app.models.loan_product import LoanProduct
from app.models.loan_application import LoanApplication
from app.models.application_suggestion import ApplicationSuggestion

__all__ = [
    "Base",
    "User",
    "Profile",
    "LoanProduct",
    "LoanApplication",
    "ApplicationSuggestion"
]
```

---

### 2.3 Initialize Database (15 mins)

#### 2.3.1 Create init_db.py
```python
# backend/app/init_db.py
from app.database import Base, engine
from app.models import *

def init_db():
    """Create all database tables"""
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables created successfully!")

if __name__ == "__main__":
    init_db()
```

#### 2.3.2 Run initialization
```bash
cd backend
python -m app.init_db
```

**Expected Output:** `✅ Database tables created successfully!`

**Verify:**
```bash
ls -la *.db
# Should see: bankpilot.db
```

---

### 2.4 Seed Sample Loan Products (30 mins)

#### 2.4.1 Create seed_data.py
```python
# backend/app/seed_data.py
from app.database import SessionLocal
from app.models import LoanProduct, LoanType
from decimal import Decimal

def seed_loan_products():
    db = SessionLocal()
    
    # Check if products already exist
    existing = db.query(LoanProduct).first()
    if existing:
        print("⚠️ Loan products already seeded")
        return
    
    products = [
        {
            "product_code": "PL001",
            "product_name": "BankPilot Personal Loan",
            "loan_type": LoanType.PERSONAL,
            "description": "Flexible personal loan for any need",
            "min_amount": Decimal("50000"),
            "max_amount": Decimal("1000000"),
            "min_tenure_months": 12,
            "max_tenure_months": 60,
            "min_interest_rate": Decimal("9.5"),
            "max_interest_rate": Decimal("15.0"),
            "processing_fee": Decimal("0.5"),
            "min_credit_score": 650,
            "min_annual_income": Decimal("300000"),
            "collateral_required": False,
            "documents_required": '["Salary slips", "Bank statements", "ID proof"]',
            "is_active": True
        },
        {
            "product_code": "HL001",
            "product_name": "BankPilot Home Loan",
            "loan_type": LoanType.HOME,
            "description": "Home loan for property purchase or construction",
            "min_amount": Decimal("1000000"),
            "max_amount": Decimal("10000000"),
            "min_tenure_months": 60,
            "max_tenure_months": 300,
            "min_interest_rate": Decimal("7.0"),
            "max_interest_rate": Decimal("9.5"),
            "processing_fee": Decimal("0.5"),
            "min_credit_score": 700,
            "min_annual_income": Decimal("600000"),
            "collateral_required": True,
            "documents_required": '["Property documents", "Income proof", "ID proof"]',
            "is_active": True
        },
        {
            "product_code": "AL001",
            "product_name": "BankPilot Auto Loan",
            "loan_type": LoanType.AUTO,
            "description": "Two-wheeler and four-wheeler loans",
            "min_amount": Decimal("100000"),
            "max_amount": Decimal("2000000"),
            "min_tenure_months": 12,
            "max_tenure_months": 84,
            "min_interest_rate": Decimal("8.5"),
            "max_interest_rate": Decimal("12.0"),
            "processing_fee": Decimal("1.0"),
            "min_credit_score": 650,
            "min_annual_income": Decimal("300000"),
            "collateral_required": False,
            "documents_required": '["Income proof", "ID proof", "Vehicle details"]',
            "is_active": True
        }
    ]
    
    for p in products:
        loan_product = LoanProduct(**p)
        db.add(loan_product)
    
    db.commit()
    print(f"✅ Seeded {len(products)} loan products")
    db.close()

if __name__ == "__main__":
    seed_loan_products()
```

#### 2.4.2 Run seeding
```bash
python -m app.seed_data
```

**Expected:** `✅ Seeded 3 loan products`

---

### 2.5 Create Database Query Helper (20 mins)

```python
# backend/app/utils/db_helpers.py
from sqlalchemy.orm import Session
from app.models import LoanProduct, LoanType

def get_all_active_products(db: Session):
    """Get all active loan products"""
    return db.query(LoanProduct).filter(
        LoanProduct.is_active == True
    ).all()

def get_products_by_type(db: Session, loan_type: LoanType):
    """Get products by loan type"""
    return db.query(LoanProduct).filter(
        LoanProduct.loan_type == loan_type,
        LoanProduct.is_active == True
    ).all()
```

---

### 2.6 Add Database Routes to API (30 mins)

```python
# backend/app/routes/products.py
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import LoanProduct

router = APIRouter(prefix="/api/products", tags=["Products"])

@router.get("/")
def get_products(db: Session = Depends(get_db)):
    products = db.query(LoanProduct).filter(
        LoanProduct.is_active == True
    ).all()
    return {
        "count": len(products),
        "products": products
    }

@router.get("/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.query(LoanProduct).filter(
        LoanProduct.product_id == product_id
    ).first()
    if not product:
        return {"error": "Product not found"}
    return product
```

#### Update main.py
```python
# backend/app/main.py - add this
from app.routes import products

app.include_router(products.router)
```

---

## ✅ Success Criteria

- [ ] All 5 database models created
- [ ] Database file `bankpilot.db` exists
- [ ] 3 loan products seeded
- [ ] GET `/api/products` returns loan products
- [ ] SQLite database viewable with DB Browser

---

## 📝 Git Commit

```bash
git add .
git commit -m "Phase 2 Complete: Database setup

- Created SQLAlchemy models (User, Profile, LoanProduct, etc.)
- Initialized SQLite database
- Seeded sample loan products
- Added products API endpoint

Co-Authored-By: Claude Code <noreply@anthropic.com>"
```

---

## 🚀 Next Phase

**Phase 3: Backend Core APIs**
- Authentication routes
- Profile CRUD operations
- File upload handling
