"""
Sistema de Autenticação JWT - SIMPLES (Single User)

Para uso pessoal:
- 1 usuário (admin)
- Senha segura (hash + salt)
- Persistência em JSON
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt
from pydantic import BaseModel
import secrets
import logging

from modulo03_inteligencia_marketplace.adapters.database.simple_auth import get_simple_auth
from modulo03_inteligencia_marketplace.config.config import settings

logger = logging.getLogger(__name__)

# Configuração do JWT
SECRET_KEY = getattr(settings, "SECRET_KEY", None)
if not SECRET_KEY or SECRET_KEY == "CHANGE_THIS_IN_PRODUCTION":
    SECRET_KEY = secrets.token_urlsafe(32)
    logger.warning("SECRET_KEY gerado automaticamente (reinicia ao reiniciar servidor)")
    logger.warning("Configure SECRET_KEY no .env para persistência!")

ALGORITHM = getattr(settings, "ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = getattr(settings, "ACCESS_TOKEN_EXPIRE_MINUTES", 30)
REFRESH_TOKEN_EXPIRE_DAYS = getattr(settings, "REFRESH_TOKEN_EXPIRE_DAYS", 7)

# Security scheme
security = HTTPBearer()


class Token(BaseModel):
    """Modelo de token"""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """Dados extraídos do token"""

    username: str = "admin"
    exp: Optional[datetime] = None


class User(BaseModel):
    """Modelo de usuário (simplificado - sempre admin)"""

    username: str = "admin"
    role: str = "admin"
    disabled: bool = False


def verify_password(plain_password: str) -> bool:
    """Verifica senha contra auth persistente"""
    auth = get_simple_auth()
    return auth.verify_password(plain_password)


def change_user_password(old_password: str, new_password: str) -> bool:
    """Altera senha do usuário"""
    auth = get_simple_auth()
    try:
        return auth.change_password(old_password, new_password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


def needs_password_change() -> bool:
    """Verifica se precisa trocar senha padrão"""
    auth = get_simple_auth()
    return auth.needs_password_change()


def authenticate_user(username: str, password: str) -> Optional[User]:
    """
    Autentica usuário

    Args:
        username: Sempre "admin" (single user)
        password: Senha em texto plano

    Returns:
        User se autenticado, None caso contrário
    """
    if username != "admin":
        return None

    if verify_password(password):
        return User(username="admin", role="admin", disabled=False)

    return None


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Cria token de acesso JWT"""
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire, "type": "access"})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    return encoded_jwt


def create_refresh_token(data: Dict[str, Any]) -> str:
    """Cria refresh token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire, "type": "refresh"})

    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> TokenData:
    """Decodifica e valida token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        role: str = payload.get("role")
        exp: datetime = datetime.fromtimestamp(payload.get("exp"))

        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token inválido",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return TokenData(username=username, role=role, exp=exp)

    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Token inválido: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    """Dependency para obter usuário atual"""
    token = credentials.credentials
    _token_data = decode_token(token)  # noqa: F841

    return User(username="admin", role="admin", disabled=False)


async def get_current_active_user(current_user: User = Depends(get_current_user)) -> User:
    """Dependency para usuário ativo"""
    if current_user.disabled:
        raise HTTPException(status_code=400, detail="Usuário inativo")
    return current_user


async def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Dependency que exige role admin"""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Permissão insuficiente. Requer role: admin",
        )
    return current_user


async def require_user(current_user: User = Depends(get_current_user)) -> User:
    """Dependency que exige qualquer usuário autenticado"""
    return current_user
