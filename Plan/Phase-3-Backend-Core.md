# Phase 3: Backend Core APIs

**Duration:** 3-4 hours  
**Prerequisites:** Phase 1 & 2 Complete

## 🎯 Objectives
- Authentication (JWT)
- Profile CRUD endpoints
- File upload handling

## 📋 Tasks

### 3.1 Authentication System (90 mins)
```python
# backend/app/utils/auth.py
from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=30)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, "SECRET_KEY", algorithm="HS256")
```

### 3.2 Auth Routes (60 mins)
```python
# backend/app/routes/auth.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.utils.auth import hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["Auth"])

@router.post("/signup")
def signup(email: str, password: str, phone: str, db: Session = Depends(get_db)):
    # Check if user exists
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(400, "Email already registered")
    
    # Create user
    user = User(
        email=email,
        phone=phone,
        password_hash=hash_password(password)
    )
    db.add(user)
    db.commit()
    return {"message": "User created", "user_id": user.user_id}

@router.post("/login")
def login(email: str, password: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(401, "Invalid credentials")
    
    token = create_access_token({"sub": user.email, "user_id": user.user_id})
    return {"access_token": token, "token_type": "bearer"}
```

### 3.3 Profile Routes (60 mins)
```python
# backend/app/routes/profiles.py
from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Profile

router = APIRouter(prefix="/api/profiles", tags=["Profiles"])

@router.post("/create")
def create_profile(
    user_id: int,
    first_name: str,
    last_name: str,
    occupation: str,
    annual_income: float,
    db: Session = Depends(get_db)
):
    profile = Profile(
        user_id=user_id,
        first_name=first_name,
        last_name=last_name,
        occupation=occupation,
        annual_income=annual_income
    )
    db.add(profile)
    db.commit()
    return {"profile_id": profile.profile_id}

@router.get("/{profile_id}")
def get_profile(profile_id: int, db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.profile_id == profile_id).first()
    if not profile:
        raise HTTPException(404, "Profile not found")
    return profile
```

### 3.4 File Upload (45 mins)
```python
# backend/app/routes/upload.py
from fastapi import APIRouter, File, UploadFile
import shutil
from pathlib import Path

router = APIRouter(prefix="/api/upload", tags=["Upload"])

@router.post("/photo")
async def upload_photo(file: UploadFile = File(...)):
    # Save file
    upload_dir = Path("uploads/photos")
    upload_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = upload_dir / file.filename
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    return {"filename": file.filename, "path": str(file_path)}
```

## ✅ Success Criteria
- POST `/api/auth/signup` creates user
- POST `/api/auth/login` returns JWT token
- POST `/api/profiles/create` creates profile
- POST `/api/upload/photo` saves file

## 📝 Git Commit
```bash
git commit -m "Phase 3: Backend core APIs complete"
```
