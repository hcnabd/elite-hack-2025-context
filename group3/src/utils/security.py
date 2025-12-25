"""
===========================================
Security Manager - Sécurité et chiffrement
===========================================
Gestion sécurisée des clés API, tokens, et données sensibles
"""

import os
import base64
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import json

from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from loguru import logger

from ..config import settings


class EncryptionLevel(str, Enum):
    """Niveaux de chiffrement"""
    STANDARD = "standard"  # AES-128
    HIGH = "high"          # AES-256
    MAXIMUM = "maximum"    # Double chiffrement


class TokenType(str, Enum):
    """Types de tokens"""
    ACCESS = "access"
    REFRESH = "refresh"
    API_KEY = "api_key"
    SESSION = "session"
    NEGOTIATION = "negotiation"


@dataclass
class EncryptedData:
    """Données chiffrées"""
    ciphertext: bytes
    salt: bytes
    level: EncryptionLevel
    timestamp: datetime


@dataclass
class TokenData:
    """Données de token"""
    token: str
    token_type: TokenType
    expires_at: datetime
    metadata: Dict[str, Any]


class SecurityManager:
    """
    Gestionnaire de sécurité centralisé
    Chiffrement, tokens, audit
    """
    
    def __init__(self):
        self.master_key = self._get_or_create_master_key()
        self._fernet = self._create_fernet()
        self._token_cache: Dict[str, TokenData] = {}
        
    def _get_or_create_master_key(self) -> bytes:
        """Récupère ou génère la clé maître"""
        key_env = settings.ENCRYPTION_KEY or os.environ.get("RIBIF_MASTER_KEY")
        
        if key_env:
            # Dériver une clé de 32 bytes depuis la clé fournie
            return self._derive_key(key_env.encode(), b"ribif_master_salt")
        else:
            # Générer une clé pour le développement
            logger.warning("Using auto-generated encryption key (dev mode)")
            return Fernet.generate_key()
    
    def _derive_key(
        self,
        password: bytes,
        salt: bytes,
        iterations: int = 480000
    ) -> bytes:
        """Dérive une clé depuis un mot de passe"""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=iterations
        )
        return base64.urlsafe_b64encode(kdf.derive(password))
    
    def _create_fernet(self) -> Fernet:
        """Crée l'instance Fernet pour chiffrement"""
        return Fernet(self.master_key)
    
    # === Chiffrement / Déchiffrement ===
    
    def encrypt(
        self,
        data: str,
        level: EncryptionLevel = EncryptionLevel.STANDARD
    ) -> EncryptedData:
        """
        Chiffre des données
        
        Args:
            data: Données à chiffrer
            level: Niveau de chiffrement
            
        Returns:
            EncryptedData avec les données chiffrées
        """
        salt = secrets.token_bytes(16)
        data_bytes = data.encode('utf-8')
        
        if level == EncryptionLevel.MAXIMUM:
            # Double chiffrement
            first_pass = self._fernet.encrypt(data_bytes)
            ciphertext = self._fernet.encrypt(first_pass)
        else:
            ciphertext = self._fernet.encrypt(data_bytes)
        
        return EncryptedData(
            ciphertext=ciphertext,
            salt=salt,
            level=level,
            timestamp=datetime.now()
        )
    
    def decrypt(self, encrypted: EncryptedData) -> str:
        """
        Déchiffre des données
        
        Args:
            encrypted: Données chiffrées
            
        Returns:
            Données déchiffrées en texte clair
        """
        try:
            if encrypted.level == EncryptionLevel.MAXIMUM:
                # Double déchiffrement
                first_pass = self._fernet.decrypt(encrypted.ciphertext)
                plaintext = self._fernet.decrypt(first_pass)
            else:
                plaintext = self._fernet.decrypt(encrypted.ciphertext)
            
            return plaintext.decode('utf-8')
            
        except Exception as e:
            logger.error(f"Decryption error: {e}")
            raise ValueError("Failed to decrypt data")
    
    def encrypt_dict(
        self,
        data: Dict[str, Any],
        level: EncryptionLevel = EncryptionLevel.STANDARD
    ) -> str:
        """Chiffre un dictionnaire en base64"""
        json_data = json.dumps(data, default=str)
        encrypted = self.encrypt(json_data, level)
        
        # Combiner ciphertext + salt + level pour stockage
        combined = {
            "c": base64.b64encode(encrypted.ciphertext).decode(),
            "s": base64.b64encode(encrypted.salt).decode(),
            "l": encrypted.level.value
        }
        return base64.b64encode(json.dumps(combined).encode()).decode()
    
    def decrypt_dict(self, encrypted_str: str) -> Dict[str, Any]:
        """Déchiffre une chaîne en dictionnaire"""
        try:
            combined = json.loads(base64.b64decode(encrypted_str))
            
            encrypted = EncryptedData(
                ciphertext=base64.b64decode(combined["c"]),
                salt=base64.b64decode(combined["s"]),
                level=EncryptionLevel(combined["l"]),
                timestamp=datetime.now()
            )
            
            decrypted = self.decrypt(encrypted)
            return json.loads(decrypted)
            
        except Exception as e:
            logger.error(f"Dict decryption error: {e}")
            raise ValueError("Failed to decrypt data")
    
    # === Gestion des tokens ===
    
    def generate_token(
        self,
        token_type: TokenType = TokenType.ACCESS,
        expires_in_hours: int = 24,
        metadata: Optional[Dict[str, Any]] = None
    ) -> TokenData:
        """
        Génère un token sécurisé
        
        Args:
            token_type: Type de token
            expires_in_hours: Durée de validité
            metadata: Métadonnées à associer
            
        Returns:
            TokenData avec le token généré
        """
        token = secrets.token_urlsafe(32)
        expires_at = datetime.now() + timedelta(hours=expires_in_hours)
        
        token_data = TokenData(
            token=token,
            token_type=token_type,
            expires_at=expires_at,
            metadata=metadata or {}
        )
        
        # Cache en mémoire
        self._token_cache[token] = token_data
        
        return token_data
    
    def validate_token(self, token: str) -> Tuple[bool, Optional[TokenData]]:
        """
        Valide un token
        
        Returns:
            (is_valid, token_data)
        """
        if token not in self._token_cache:
            return False, None
        
        token_data = self._token_cache[token]
        
        if datetime.now() > token_data.expires_at:
            # Token expiré - le supprimer
            del self._token_cache[token]
            return False, None
        
        return True, token_data
    
    def revoke_token(self, token: str) -> bool:
        """Révoque un token"""
        if token in self._token_cache:
            del self._token_cache[token]
            return True
        return False
    
    def generate_api_key(self, prefix: str = "ribif") -> str:
        """Génère une clé API"""
        key = secrets.token_urlsafe(32)
        return f"{prefix}_{key}"
    
    # === Hachage ===
    
    def hash_password(self, password: str) -> str:
        """Hache un mot de passe"""
        salt = secrets.token_hex(16)
        hashed = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode(),
            salt.encode(),
            100000
        )
        return f"{salt}${base64.b64encode(hashed).decode()}"
    
    def verify_password(self, password: str, hashed: str) -> bool:
        """Vérifie un mot de passe"""
        try:
            salt, stored_hash = hashed.split('$')
            computed = hashlib.pbkdf2_hmac(
                'sha256',
                password.encode(),
                salt.encode(),
                100000
            )
            return base64.b64encode(computed).decode() == stored_hash
        except Exception:
            return False
    
    def hash_data(self, data: str) -> str:
        """Calcule un hash SHA-256"""
        return hashlib.sha256(data.encode()).hexdigest()
    
    # === Sécurisation des données sensibles ===
    
    def mask_sensitive(self, data: str, visible_chars: int = 4) -> str:
        """Masque les données sensibles (cartes, etc.)"""
        if len(data) <= visible_chars * 2:
            return "*" * len(data)
        return data[:visible_chars] + "*" * (len(data) - visible_chars * 2) + data[-visible_chars:]
    
    def sanitize_for_logging(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Nettoie les données sensibles avant logging"""
        sensitive_keys = [
            "password", "token", "api_key", "secret", "key",
            "credit_card", "card_number", "cvv", "ssn"
        ]
        
        sanitized = {}
        for key, value in data.items():
            if any(sk in key.lower() for sk in sensitive_keys):
                if isinstance(value, str):
                    sanitized[key] = self.mask_sensitive(value)
                else:
                    sanitized[key] = "[REDACTED]"
            elif isinstance(value, dict):
                sanitized[key] = self.sanitize_for_logging(value)
            else:
                sanitized[key] = value
        
        return sanitized
    
    # === Audit ===
    
    def log_security_event(
        self,
        event_type: str,
        details: Dict[str, Any],
        severity: str = "info"
    ):
        """Log un événement de sécurité"""
        sanitized = self.sanitize_for_logging(details)
        
        event = {
            "timestamp": datetime.now().isoformat(),
            "event_type": event_type,
            "severity": severity,
            "details": sanitized
        }
        
        if severity == "critical":
            logger.critical(f"SECURITY: {event}")
        elif severity == "warning":
            logger.warning(f"SECURITY: {event}")
        else:
            logger.info(f"SECURITY: {event}")


# === Singleton et fonctions utilitaires ===

_security_manager: Optional[SecurityManager] = None


def get_security_manager() -> SecurityManager:
    """Récupère l'instance singleton"""
    global _security_manager
    if _security_manager is None:
        _security_manager = SecurityManager()
    return _security_manager


def encrypt_data(data: str, level: str = "standard") -> str:
    """Fonction utilitaire pour chiffrement"""
    manager = get_security_manager()
    encrypted = manager.encrypt(data, EncryptionLevel(level))
    return base64.b64encode(encrypted.ciphertext).decode()


def decrypt_data(ciphertext: str, level: str = "standard") -> str:
    """Fonction utilitaire pour déchiffrement"""
    manager = get_security_manager()
    encrypted = EncryptedData(
        ciphertext=base64.b64decode(ciphertext),
        salt=b"",
        level=EncryptionLevel(level),
        timestamp=datetime.now()
    )
    return manager.decrypt(encrypted)


def generate_secure_token() -> str:
    """Génère un token sécurisé"""
    return secrets.token_urlsafe(32)


def hash_value(value: str) -> str:
    """Calcule un hash SHA-256"""
    return hashlib.sha256(value.encode()).hexdigest()
