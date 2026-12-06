# tests/test_security.py — Unit Tests for Password Hashing and JWT Auth
import pytest
from app.core.security import get_password_hash, verify_password, create_access_token, decode_access_token

def test_password_hashing_and_verification():
    raw_password = "SecurePassword@SRHU2026"
    hashed = get_password_hash(raw_password)
    
    assert hashed != raw_password
    assert "$" in hashed
    assert verify_password(raw_password, hashed) is True
    assert verify_password("WrongPassword", hashed) is False

def test_jwt_token_lifecycle():
    data = {"sub": "test_recruiter", "role": "RECRUITER"}
    token = create_access_token(data)
    assert isinstance(token, str)

    decoded = decode_access_token(token)
    assert decoded is not None
    assert decoded.get("sub") == "test_recruiter"
    assert decoded.get("role") == "RECRUITER"

def test_invalid_jwt_handling():
    invalid_token = "invalid.token.payload"
    assert decode_access_token(invalid_token) is None

