import jwt, os, datetime
from functools import wraps
from flask import request, jsonify
from passlib.hash import pbkdf2_sha256

SECRET_KEY = os.environ.get('SECRET_KEY', 'troque_esta_chave')

def hash_password(password: str) -> str:
    return pbkdf2_sha256.hash(password)

def verify_password(password: str, hash_: str) -> bool:
    return pbkdf2_sha256.verify(password, hash_)

def generate_token(user_id, empresa_id, is_admin, expires_minutes=1440):
    payload = {
        'sub': user_id,
        'empresa_id': empresa_id,
        'is_admin': is_admin,
        'exp': datetime.datetime.utcnow() + datetime.timedelta(minutes=expires_minutes)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm='HS256')

def decode_token(token):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except Exception:
        return None

def jwt_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth = request.headers.get('Authorization', None)
        if not auth:
            return jsonify({'error': 'token ausente'}), 401
        parts = auth.split()
        if parts[0].lower() != 'bearer' or len(parts) != 2:
            return jsonify({'error': 'formato de token inválido'}), 401
        token = parts[1]
        decoded = decode_token(token)
        if not decoded:
            return jsonify({'error': 'token inválido ou expirado'}), 401
        # injeta user meta no request (pouco hack)
        request.user = decoded
        return fn(*args, **kwargs)
    return wrapper