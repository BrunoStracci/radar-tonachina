"""
Auth Simples - Persistente para Uso Pessoal

Sistema minimalista para 1 usuário:
- Senha segura (hash + salt)
- Persistência em JSON
- Sem multi-user, sem auditoria complexa
"""

import json
import hashlib
import secrets
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class SimpleAuth:
    """
    Auth simples para uso pessoal (1 usuário)
    
    Armazena em arquivo JSON:
    - hashed_password (PBKDF2)
    - salt
    - created_at
    - last_login
    """
    
    def __init__(self, auth_file: Optional[Path] = None):
        """
        Inicializa sistema de auth simples
        
        Args:
            auth_file: Arquivo JSON para armazenar credenciais
                      Default: dados/.auth.json
        """
        if auth_file is None:
            root_dir = Path(__file__).resolve().parents[2]
            auth_file = root_dir / "dados" / ".auth.json"
        
        self.auth_file = Path(auth_file)
        self.auth_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Cria usuário inicial se não existir
        if not self.auth_file.exists():
            self._create_initial_user()
    
    def _generate_salt(self) -> str:
        """Gera salt aleatório"""
        return secrets.token_hex(32)
    
    def _hash_password(self, password: str, salt: str) -> str:
        """Hash seguro com PBKDF2"""
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            bytes.fromhex(salt),
            iterations=100000
        )
        return password_hash.hex()
    
    def _create_initial_user(self):
        """Cria usuário inicial com senha padrão (deve ser alterada!)"""
        salt = self._generate_salt()
        hashed = self._hash_password("admin123", salt)
        
        data = {
            "hashed_password": hashed,
            "salt": salt,
            "created_at": datetime.now().isoformat(),
            "last_login": None,
            "warning_shown": False
        }
        
        self._save(data)
        logger.warning("=" * 60)
        logger.warning("USUÁRIO INICIAL CRIADO")
        logger.warning("Username: admin")
        logger.warning("Senha padrão: admin123")
        logger.warning("ALTERE A SENHA NO PRIMEIRO ACESSO!")
        logger.warning("=" * 60)
    
    def _load(self) -> Dict[str, Any]:
        """Carrega dados de auth"""
        with open(self.auth_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _save(self, data: Dict[str, Any]):
        """Salva dados de auth"""
        with open(self.auth_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
    
    def verify_password(self, password: str) -> bool:
        """
        Verifica se senha está correta
        
        Args:
            password: Senha em texto plano
        
        Returns:
            True se senha correta
        """
        data = self._load()
        expected_hash = self._hash_password(password, data["salt"])
        
        if expected_hash == data["hashed_password"]:
            # Atualiza last_login
            data["last_login"] = datetime.now().isoformat()
            self._save(data)
            return True
        
        return False
    
    def change_password(self, old_password: str, new_password: str) -> bool:
        """
        Altera senha do usuário
        
        Args:
            old_password: Senha atual
            new_password: Nova senha (mínimo 8 caracteres)
        
        Returns:
            True se alterado com sucesso
        """
        if not self.verify_password(old_password):
            return False
        
        if len(new_password) < 8:
            raise ValueError("Nova senha deve ter no mínimo 8 caracteres")
        
        salt = self._generate_salt()
        hashed = self._hash_password(new_password, salt)
        
        data = self._load()
        data["hashed_password"] = hashed
        data["salt"] = salt
        data["warning_shown"] = True
        self._save(data)
        
        logger.info("Senha alterada com sucesso")
        return True
    
    def reset_password(self, new_password: str):
        """
        Reseta senha (emergência - sem verificar senha antiga)
        Use com cuidado!
        """
        if len(new_password) < 8:
            raise ValueError("Nova senha deve ter no mínimo 8 caracteres")
        
        salt = self._generate_salt()
        hashed = self._hash_password(new_password, salt)
        
        data = self._load()
        data["hashed_password"] = hashed
        data["salt"] = salt
        data["warning_shown"] = True
        self._save(data)
        
        logger.warning("Senha resetada manualmente!")
    
    def needs_password_change(self) -> bool:
        """Verifica se usuário ainda usa senha padrão"""
        data = self._load()
        return not data.get("warning_shown", False)
    
    def get_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas básicas"""
        data = self._load()
        return {
            "created_at": data.get("created_at"),
            "last_login": data.get("last_login"),
            "needs_password_change": self.needs_password_change()
        }


# Singleton para uso global
_simple_auth_instance = None

def get_simple_auth(auth_file: Optional[Path] = None) -> SimpleAuth:
    """Retorna instância singleton"""
    global _simple_auth_instance
    if _simple_auth_instance is None:
        _simple_auth_instance = SimpleAuth(auth_file)
    return _simple_auth_instance


def reset_simple_auth():
    """Reset singleton (útil para testes)"""
    global _simple_auth_instance
    _simple_auth_instance = None
