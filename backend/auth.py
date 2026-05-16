from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
import bcrypt
import hashlib
import base64
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import os
from dotenv import load_dotenv

load_dotenv()

# Configuration
SECRET_KEY = os.getenv("SECRET_KEY", "your-secret-key-change-this-in-production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))

# Access Token Expiry
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))

# HTTP Bearer security scheme
security = HTTPBearer()


# ==================== Password Functions ====================

def hash_password(password: str) -> str:
    """
    Hash a password securely using bcrypt directly.
    We pre-hash the password with SHA-256 to guarantee it never exceeds 
    the bcrypt 72-byte limit, regardless of the original length.
    """
    pwd_bytes = password.encode('utf-8')
    # Generate a constant-length (32-byte) SHA-256 base64 digest
    hash_digest = base64.b64encode(hashlib.sha256(pwd_bytes).digest())
    
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(hash_digest, salt)
    return hashed.decode('utf-8')


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a plain text password against a hashed password.
    Checks both the modern SHA-256 pre-hashed version and falls back 
    to raw plain text for backward compatibility with older database entries.
    """
    try:
        pwd_bytes = plain_password.encode('utf-8')
        stored_hash = hashed_password.encode('utf-8')
        
        # 1. Try checking the modern SHA-256 pre-hashed password
        hash_digest = base64.b64encode(hashlib.sha256(pwd_bytes).digest())
        if bcrypt.checkpw(hash_digest, stored_hash):
            return True
            
        # 2. Fallback: try checking raw password (for old users created before this fix)
        if len(pwd_bytes) <= 72:
            if bcrypt.checkpw(pwd_bytes, stored_hash):
                return True
                
        return False
    except Exception:
        return False


# ==================== JWT Token Functions ====================

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a JWT access token.
    
    Args:
        data: Dictionary containing user information to encode in token
        expires_delta: Optional token expiration time delta
        
    Returns:
        Encoded JWT token string
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> dict:
    """
    Decode and validate a JWT token.
    
    Args:
        token: JWT token string to decode
        
    Returns:
        Decoded token payload
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token payload",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ==================== Dependency Functions ====================

async def get_current_user_email(credentials: HTTPAuthorizationCredentials = Depends(security)) -> str:
    """
    Dependency to extract and validate user email from JWT token.
    Use this in route handlers to protect endpoints.
    
    Args:
        credentials: HTTP Bearer credentials from request header
        
    Returns:
        User email if token is valid
        
    Raises:
        HTTPException: If token is invalid or missing
    """
    token = credentials.credentials
    payload = decode_token(token)
    email: str = payload.get("sub")
    
    if email is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return email


async def get_current_user(
    email: str = Depends(get_current_user_email),
    db=Depends(None)  # Will be injected by FastAPI
) -> dict:
    """
    Dependency to get current user object from database.
    
    Args:
        email: User email from token
        db: Database session
        
    Returns:
        User object
        
    Raises:
        HTTPException: If user not found
    """
    from models import User
    
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return user


def get_current_user_with_db(email: str = Depends(get_current_user_email)):
    """
    Returns a dependency function that gets current user with database session.
    This is a factory function to handle the db dependency injection.
    """
    async def _get_current_user(db=Depends(None)):
        from models import User
        from database import SessionLocal
        
        db_session = SessionLocal()
        try:
            user = db_session.query(User).filter(User.email == email).first()
            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not found",
                    headers={"WWW-Authenticate": "Bearer"},
                )
            return user
        finally:
            db_session.close()
    
    return _get_current_user
