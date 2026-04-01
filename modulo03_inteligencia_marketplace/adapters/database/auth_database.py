"""
Database de Autenticação Persistente

Substitui o fake_users_db por SQLite persistente
com migrações automáticas e segurança
"""

import sqlite3
import secrets
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Dict, Any, List
from contextlib import contextmanager
import logging

logger = logging.getLogger(__name__)


class AuthDatabase:
    """
    Banco de dados persistente para autenticação

    Features:
    - SQLite thread-safe com WAL mode
    - Schema versionado com migrações
    - Senhas com salt e hash seguro (PBKDF2)
    - Auditoria de acessos
    """

    CURRENT_SCHEMA_VERSION = 2

    def __init__(self, db_path: Optional[Path] = None):
        """
        Inicializa database de auth

        Args:
            db_path: Caminho para o SQLite. Default: dados/auth.db
        """
        if db_path is None:
            # Determina caminho padrão
            root_dir = Path(__file__).resolve().parents[2]
            db_path = root_dir / "dados" / "auth.db"

        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

        # Inicializa schema
        self._init_database()

    @contextmanager
    def _get_connection(self):
        """Context manager para conexões thread-safe"""
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_database(self):
        """Inicializa schema do banco"""
        with self._get_connection() as conn:
            # Habilita WAL mode para concorrência
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")

            # Cria tabela de versão
            conn.execute("""
                CREATE TABLE IF NOT EXISTS schema_version (
                    version INTEGER PRIMARY KEY,
                    applied_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Verifica versão atual
            cursor = conn.execute(
                "SELECT version FROM schema_version ORDER BY version DESC LIMIT 1"
            )
            current_version = cursor.fetchone()
            current_version = current_version[0] if current_version else 0

            # Aplica migrações pendentes
            if current_version < self.CURRENT_SCHEMA_VERSION:
                self._apply_migrations(conn, current_version)

    def _apply_migrations(self, conn: sqlite3.Connection, from_version: int):
        """Aplica migrações pendentes"""
        migrations = {
            1: self._migration_v1,
            2: self._migration_v2,
        }

        for version in range(from_version + 1, self.CURRENT_SCHEMA_VERSION + 1):
            if version in migrations:
                logger.info(f"Aplicando migração v{version}")
                migrations[version](conn)
                conn.execute("INSERT INTO schema_version (version) VALUES (?)", (version,))
                logger.info(f"Migração v{version} aplicada com sucesso")

    def _migration_v1(self, conn: sqlite3.Connection):
        """Migração inicial - cria tabelas de usuários"""
        # Tabela de usuários
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                hashed_password TEXT NOT NULL,
                salt TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user',
                disabled BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_login TIMESTAMP,
                login_attempts INTEGER DEFAULT 0,
                locked_until TIMESTAMP
            )
        """)

        # Índices
        conn.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_users_disabled ON users(disabled)")

        # Tabela de tokens (para blacklist e refresh tokens)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS token_blacklist (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                token_jti TEXT UNIQUE NOT NULL,
                expires_at TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("CREATE INDEX IF NOT EXISTS idx_token_jti ON token_blacklist(token_jti)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_token_expires ON token_blacklist(expires_at)")

        # Tabela de auditoria
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                action TEXT NOT NULL,
                details TEXT,
                ip_address TEXT,
                user_agent TEXT,
                success BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_user ON audit_log(username)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_action ON audit_log(action)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_audit_created ON audit_log(created_at)")

        # Cria usuário admin inicial (senha deve ser alterada!)
        admin_salt = self._generate_salt()
        admin_hash = self._hash_password("admin123", admin_salt)

        conn.execute(
            """
            INSERT OR IGNORE INTO users 
            (username, hashed_password, salt, role, disabled)
            VALUES (?, ?, ?, ?, ?)
        """,
            ("admin", admin_hash, admin_salt, "admin", 0),
        )

    def _migration_v2(self, conn: sqlite3.Connection):
        """Migração V2 - adiciona tabela de secrets/api keys"""
        # Tabela de secrets/variáveis de ambiente criptografadas
        conn.execute("""
            CREATE TABLE IF NOT EXISTS secrets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chave TEXT UNIQUE NOT NULL,
                valor_cifrado TEXT NOT NULL,
                descricao TEXT,
                categoria TEXT DEFAULT 'api',  -- 'api', 'database', 'general'
                ultimos_4 TEXT,  -- Últimos 4 caracteres para identificação
                criado_por TEXT,
                ambiente TEXT DEFAULT 'development',  -- 'development', 'staging', 'production'
                rotacao_em TIMESTAMP,  -- Data de expiração/rotacionamento
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Índices
        conn.execute("CREATE INDEX IF NOT EXISTS idx_secrets_chave ON secrets(chave)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_secrets_categoria ON secrets(categoria)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_secrets_ambiente ON secrets(ambiente)")

        # Tabela de histórico de acesso a secrets (audit)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS secrets_audit (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                secret_chave TEXT NOT NULL,
                acao TEXT NOT NULL,  -- 'read', 'update', 'delete', 'rotate'
                username TEXT,
                ip_address TEXT,
                success BOOLEAN,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (secret_chave) REFERENCES secrets(chave) ON DELETE CASCADE
            )
        """)

        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_secrets_audit_chave ON secrets_audit(secret_chave)"
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_secrets_audit_created ON secrets_audit(created_at)"
        )

    def _generate_salt(self) -> str:
        """Gera salt aleatório seguro"""
        return secrets.token_hex(32)

    def _hash_password(self, password: str, salt: str) -> str:
        """
        Gera hash seguro de senha usando PBKDF2

        Args:
            password: Senha em texto plano
            salt: Salt hexadecimal

        Returns:
            Hash hexadecimal da senha
        """
        # PBKDF2 com SHA-256, 100k iterações
        password_hash = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt), iterations=100000
        )
        return password_hash.hex()

    def create_user(
        self, username: str, password: str, role: str = "user", disabled: bool = False
    ) -> Dict[str, Any]:
        """
        Cria novo usuário

        Args:
            username: Nome de usuário único
            password: Senha em texto plano
            role: Role do usuário (admin, user, readonly)
            disabled: Se o usuário está desativado

        Returns:
            Dados do usuário criado

        Raises:
            ValueError: Se username já existe
        """
        salt = self._generate_salt()
        hashed_password = self._hash_password(password, salt)

        try:
            with self._get_connection() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO users 
                    (username, hashed_password, salt, role, disabled)
                    VALUES (?, ?, ?, ?, ?)
                """,
                    (username, hashed_password, salt, role, int(disabled)),
                )

                user_id = cursor.lastrowid

                return {
                    "id": user_id,
                    "username": username,
                    "role": role,
                    "disabled": disabled,
                    "created_at": datetime.now().isoformat(),
                }

        except sqlite3.IntegrityError:
            raise ValueError(f"Username '{username}' já existe")

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        """
        Busca usuário por username

        Args:
            username: Nome de usuário

        Returns:
            Dados do usuário ou None se não encontrado
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT id, username, hashed_password, salt, role, disabled,
                       created_at, updated_at, last_login, login_attempts, locked_until
                FROM users WHERE username = ?
            """,
                (username,),
            )

            row = cursor.fetchone()
            if not row:
                return None

            return {
                "id": row["id"],
                "username": row["username"],
                "hashed_password": row["hashed_password"],
                "salt": row["salt"],
                "role": row["role"],
                "disabled": bool(row["disabled"]),
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "last_login": row["last_login"],
                "login_attempts": row["login_attempts"],
                "locked_until": row["locked_until"],
            }

    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """
        Autentica usuário verificando senha

        Args:
            username: Nome de usuário
            password: Senha em texto plano

        Returns:
            Dados do usuário autenticado ou None
        """
        user = self.get_user(username)
        if not user:
            return None

        # Verifica se usuário está bloqueado
        if user["locked_until"]:
            locked_until = datetime.fromisoformat(user["locked_until"])
            if datetime.now() < locked_until:
                logger.warning(f"Tentativa de login em usuário bloqueado: {username}")
                return None

        # Verifica senha
        expected_hash = self._hash_password(password, user["salt"])
        if expected_hash != user["hashed_password"]:
            # Incrementa tentativas falhas
            self._increment_login_attempts(username)
            return None

        # Limpa tentativas e atualiza last_login
        with self._get_connection() as conn:
            conn.execute(
                """
                UPDATE users 
                SET login_attempts = 0, 
                    locked_until = NULL,
                    last_login = CURRENT_TIMESTAMP
                WHERE username = ?
            """,
                (username,),
            )

        return user

    def _increment_login_attempts(self, username: str):
        """Incrementa contador de tentativas falhas"""
        with self._get_connection() as conn:
            conn.execute(
                """
                UPDATE users 
                SET login_attempts = login_attempts + 1
                WHERE username = ?
            """,
                (username,),
            )

            # Verifica se deve bloquear (5 tentativas falhas = 30min bloqueio)
            cursor = conn.execute(
                "SELECT login_attempts FROM users WHERE username = ?", (username,)
            )
            attempts = cursor.fetchone()[0]

            if attempts >= 5:
                lock_until = datetime.now() + timedelta(minutes=30)  # noqa: F841
                conn.execute(
                    """
                    UPDATE users 
                    SET locked_until = ?
                    WHERE username = ?
                """,
                    (lock_until.isoformat(), username),
                )

                logger.warning(f"Usuário {username} bloqueado por 30min após {attempts} tentativas")

    def update_user(
        self,
        username: str,
        password: Optional[str] = None,
        role: Optional[str] = None,
        disabled: Optional[bool] = None,
    ) -> bool:
        """
        Atualiza dados do usuário

        Args:
            username: Usuário a atualizar
            password: Nova senha (opcional)
            role: Novo role (opcional)
            disabled: Novo status (opcional)

        Returns:
            True se atualizado com sucesso
        """
        updates = []
        params = []

        if password is not None:
            salt = self._generate_salt()
            hashed = self._hash_password(password, salt)
            updates.append("hashed_password = ?")
            params.append(hashed)
            updates.append("salt = ?")
            params.append(salt)

        if role is not None:
            updates.append("role = ?")
            params.append(role)

        if disabled is not None:
            updates.append("disabled = ?")
            params.append(int(disabled))

        if not updates:
            return False

        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(username)

        with self._get_connection() as conn:
            cursor = conn.execute(
                f"""
                UPDATE users 
                SET {', '.join(updates)}
                WHERE username = ?
            """,
                params,
            )

            return cursor.rowcount > 0

    def delete_user(self, username: str) -> bool:
        """Remove usuário do sistema"""
        with self._get_connection() as conn:
            cursor = conn.execute("DELETE FROM users WHERE username = ?", (username,))
            return cursor.rowcount > 0

    def list_users(self, include_disabled: bool = False) -> List[Dict[str, Any]]:
        """Lista todos os usuários"""
        with self._get_connection() as conn:
            if include_disabled:
                cursor = conn.execute("""
                    SELECT id, username, role, disabled, created_at, last_login
                    FROM users
                    ORDER BY created_at DESC
                """)
            else:
                cursor = conn.execute("""
                    SELECT id, username, role, disabled, created_at, last_login
                    FROM users WHERE disabled = 0
                    ORDER BY created_at DESC
                """)

            return [
                {
                    "id": row["id"],
                    "username": row["username"],
                    "role": row["role"],
                    "disabled": bool(row["disabled"]),
                    "created_at": row["created_at"],
                    "last_login": row["last_login"],
                }
                for row in cursor.fetchall()
            ]

    def log_audit(
        self,
        action: str,
        username: Optional[str] = None,
        details: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        success: bool = True,
    ):
        """Registra evento de auditoria"""
        with self._get_connection() as conn:
            conn.execute(
                """
                INSERT INTO audit_log 
                (username, action, details, ip_address, user_agent, success)
                VALUES (?, ?, ?, ?, ?, ?)
            """,
                (username, action, details, ip_address, user_agent, int(success)),
            )

    def get_audit_log(
        self, username: Optional[str] = None, action: Optional[str] = None, limit: int = 100
    ) -> List[Dict[str, Any]]:
        """Consulta log de auditoria"""
        query = "SELECT * FROM audit_log WHERE 1=1"
        params = []

        if username:
            query += " AND username = ?"
            params.append(username)

        if action:
            query += " AND action = ?"
            params.append(action)

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def change_admin_password(self, new_password: str) -> bool:
        """
        Altera senha do admin (deve ser feito no primeiro acesso!)

        Returns:
            True se alterado com sucesso
        """
        return self.update_user("admin", password=new_password)

    def get_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas do sistema de auth"""
        with self._get_connection() as conn:
            # Total de usuários
            cursor = conn.execute("SELECT COUNT(*) FROM users")
            total_users = cursor.fetchone()[0]

            # Usuários ativos
            cursor = conn.execute("SELECT COUNT(*) FROM users WHERE disabled = 0")
            active_users = cursor.fetchone()[0]

            # Por role
            cursor = conn.execute("SELECT role, COUNT(*) FROM users GROUP BY role")
            by_role = {row[0]: row[1] for row in cursor.fetchall()}

            # Tentativas de login recentes
            cursor = conn.execute("SELECT SUM(login_attempts) FROM users")
            failed_attempts = cursor.fetchone()[0] or 0

            # Eventos de auditoria (últimas 24h)
            cursor = conn.execute("""
                SELECT COUNT(*) FROM audit_log 
                WHERE created_at > datetime('now', '-1 day')
            """)
            audit_24h = cursor.fetchone()[0]

            return {
                "total_users": total_users,
                "active_users": active_users,
                "by_role": by_role,
                "failed_login_attempts": failed_attempts,
                "audit_events_24h": audit_24h,
                "schema_version": self.CURRENT_SCHEMA_VERSION,
            }

    # ========== OPERAÇÕES: SECRETS ==========

    def create_secret(
        self,
        chave: str,
        valor: str,
        descricao: Optional[str] = None,
        categoria: str = "api",
        criado_por: Optional[str] = None,
        ambiente: str = "development",
        rotacao_em: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """
        Cria um novo secret criptografado

        Args:
            chave: Nome identificador do secret (ex: SHOPEE_API_KEY)
            valor: Valor em texto plano (será cifrado)
            descricao: Descrição do que é este secret
            categoria: Categoria ('api', 'database', 'general')
            criado_por: Username do criador
            ambiente: 'development', 'staging', 'production'
            rotacao_em: Data para expiração/rotacionamento

        Returns:
            Dados do secret criado (sem o valor)
        """
        # Cifra o valor usando hash + salt (simplificado, em produção usar criptografia real)
        salt = self._generate_salt()
        valor_cifrado = self._hash_password(valor, salt)
        ultimos_4 = valor[-4:] if len(valor) >= 4 else valor

        try:
            with self._get_connection() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO secrets 
                    (chave, valor_cifrado, descricao, categoria, ultimos_4, 
                     criado_por, ambiente, rotacao_em)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                    (
                        chave,
                        valor_cifrado,
                        descricao,
                        categoria,
                        ultimos_4,
                        criado_por,
                        ambiente,
                        rotacao_em.isoformat() if rotacao_em else None,
                    ),
                )

                secret_id = cursor.lastrowid

                # Audit log
                self._log_secret_access(conn, chave, "create", criado_por, success=True)

                return {
                    "id": secret_id,
                    "chave": chave,
                    "descricao": descricao,
                    "categoria": categoria,
                    "ultimos_4": ultimos_4,
                    "criado_por": criado_por,
                    "ambiente": ambiente,
                    "rotacao_em": rotacao_em.isoformat() if rotacao_em else None,
                }

        except sqlite3.IntegrityError:
            raise ValueError(f"Secret com chave '{chave}' já existe")

    def get_secret(
        self, chave: str, username: Optional[str] = None, ip_address: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Recupera um secret (valor permanece cifrado - deve ser verificado)

        Args:
            chave: Nome do secret
            username: Quem está acessando (para audit)
            ip_address: IP do solicitante (para audit)

        Returns:
            Dados do secret ou None se não encontrado
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                """
                SELECT id, chave, valor_cifrado, descricao, categoria, ultimos_4,
                       criado_por, ambiente, rotacao_em, created_at, updated_at
                FROM secrets WHERE chave = ?
            """,
                (chave,),
            )

            row = cursor.fetchone()
            if not row:
                self._log_secret_access(conn, chave, "read", username, success=False)
                return None

            # Verifica expiração
            if row["rotacao_em"]:
                rotacao = datetime.fromisoformat(row["rotacao_em"])
                if datetime.now() > rotacao:
                    logger.warning(f"Secret {chave} expirado em {rotacao}")

            self._log_secret_access(conn, chave, "read", username, ip_address, success=True)

            return {
                "id": row["id"],
                "chave": row["chave"],
                "valor_cifrado": row["valor_cifrado"],
                "descricao": row["descricao"],
                "categoria": row["categoria"],
                "ultimos_4": row["ultimos_4"],
                "criado_por": row["criado_por"],
                "ambiente": row["ambiente"],
                "rotacao_em": row["rotacao_em"],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }

    def verify_secret(self, chave: str, valor_tentativa: str) -> bool:
        """
        Verifica se um valor corresponde ao secret armazenado

        Args:
            chave: Nome do secret
            valor_tentativa: Valor a verificar

        Returns:
            True se o valor corresponde
        """
        secret = self.get_secret(chave)
        if not secret:
            return False

        # Re-cria o hash e compara (em produção, usar criptografia reversível)
        # Nota: hash_password é one-way, então guardamos o salt junto
        # Esta é uma implementação simplificada
        return False  # Placeholder - necessita implementação de criptografia reversível

    def update_secret(
        self,
        chave: str,
        novo_valor: Optional[str] = None,
        descricao: Optional[str] = None,
        rotacao_em: Optional[datetime] = None,
        atualizado_por: Optional[str] = None,
    ) -> bool:
        """
        Atualiza um secret existente

        Args:
            chave: Nome do secret
            novo_valor: Novo valor (se None, mantém atual)
            descricao: Nova descrição
            rotacao_em: Nova data de expiração
            atualizado_por: Quem está atualizando

        Returns:
            True se atualizado com sucesso
        """
        updates = []
        params = []

        if novo_valor is not None:
            salt = self._generate_salt()
            valor_cifrado = self._hash_password(novo_valor, salt)
            ultimos_4 = novo_valor[-4:] if len(novo_valor) >= 4 else novo_valor
            updates.extend(["valor_cifrado = ?", "ultimos_4 = ?"])
            params.extend([valor_cifrado, ultimos_4])

        if descricao is not None:
            updates.append("descricao = ?")
            params.append(descricao)

        if rotacao_em is not None:
            updates.append("rotacao_em = ?")
            params.append(rotacao_em.isoformat())

        if not updates:
            return False

        updates.append("updated_at = CURRENT_TIMESTAMP")
        params.append(chave)

        with self._get_connection() as conn:
            cursor = conn.execute(
                f"""
                UPDATE secrets 
                SET {', '.join(updates)}
                WHERE chave = ?
            """,
                params,
            )

            if cursor.rowcount > 0:
                self._log_secret_access(conn, chave, "update", atualizado_por, success=True)
                return True
            return False

    def delete_secret(self, chave: str, deletado_por: Optional[str] = None) -> bool:
        """
        Remove um secret

        Args:
            chave: Nome do secret
            deletado_por: Quem está deletando

        Returns:
            True se removido com sucesso
        """
        with self._get_connection() as conn:
            # Log antes de deletar (porque a FK é ON DELETE CASCADE)
            self._log_secret_access(conn, chave, "delete", deletado_por, success=True)

            cursor = conn.execute("DELETE FROM secrets WHERE chave = ?", (chave,))
            return cursor.rowcount > 0

    def list_secrets(
        self, categoria: Optional[str] = None, ambiente: Optional[str] = None, limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Lista secrets (sem valores)

        Args:
            categoria: Filtrar por categoria
            ambiente: Filtrar por ambiente
            limit: Limite de resultados

        Returns:
            Lista de secrets (sem valores cifrados)
        """
        query = """
            SELECT id, chave, descricao, categoria, ultimos_4,
                   criado_por, ambiente, rotacao_em, created_at, updated_at
            FROM secrets WHERE 1=1
        """
        params = []

        if categoria:
            query += " AND categoria = ?"
            params.append(categoria)

        if ambiente:
            query += " AND ambiente = ?"
            params.append(ambiente)

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def _log_secret_access(
        self,
        conn: sqlite3.Connection,
        secret_chave: str,
        acao: str,
        username: Optional[str] = None,
        ip_address: Optional[str] = None,
        success: bool = True,
    ):
        """Registra acesso a secret no audit log"""
        conn.execute(
            """
            INSERT INTO secrets_audit 
            (secret_chave, acao, username, ip_address, success)
            VALUES (?, ?, ?, ?, ?)
        """,
            (secret_chave, acao, username, ip_address, int(success)),
        )

    def get_secrets_audit_log(
        self, secret_chave: Optional[str] = None, acao: Optional[str] = None, limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        Consulta audit log de secrets

        Args:
            secret_chave: Filtrar por secret específico
            acao: Filtrar por tipo de ação ('read', 'update', 'delete', 'create')
            limit: Limite de resultados
        """
        query = "SELECT * FROM secrets_audit WHERE 1=1"
        params = []

        if secret_chave:
            query += " AND secret_chave = ?"
            params.append(secret_chave)

        if acao:
            query += " AND acao = ?"
            params.append(acao)

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        with self._get_connection() as conn:
            cursor = conn.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

    def get_secrets_stats(self) -> Dict[str, Any]:
        """Retorna estatísticas de secrets"""
        with self._get_connection() as conn:
            # Total por categoria
            cursor = conn.execute("""
                SELECT categoria, COUNT(*) as total 
                FROM secrets 
                GROUP BY categoria
            """)
            por_categoria = {row["categoria"]: row["total"] for row in cursor.fetchall()}

            # Total por ambiente
            cursor = conn.execute("""
                SELECT ambiente, COUNT(*) as total 
                FROM secrets 
                GROUP BY ambiente
            """)
            por_ambiente = {row["ambiente"]: row["total"] for row in cursor.fetchall()}

            # Secrets expirados
            cursor = conn.execute("""
                SELECT COUNT(*) as total 
                FROM secrets 
                WHERE rotacao_em < datetime('now')
            """)
            expirados = cursor.fetchone()["total"]

            # Acessos nas últimas 24h
            cursor = conn.execute("""
                SELECT COUNT(*) as total 
                FROM secrets_audit 
                WHERE created_at > datetime('now', '-1 day')
            """)
            acessos_24h = cursor.fetchone()["total"]

            return {
                "total_secrets": sum(por_categoria.values()),
                "por_categoria": por_categoria,
                "por_ambiente": por_ambiente,
                "expirados": expirados,
                "acessos_24h": acessos_24h,
            }


# Singleton para uso global
_auth_db_instance = None


def get_auth_db(db_path: Optional[Path] = None) -> AuthDatabase:
    """Retorna instância singleton do database de auth"""
    global _auth_db_instance
    if _auth_db_instance is None:
        _auth_db_instance = AuthDatabase(db_path)
    return _auth_db_instance


def reset_auth_db():
    """Reset singleton (útil para testes)"""
    global _auth_db_instance
    _auth_db_instance = None
