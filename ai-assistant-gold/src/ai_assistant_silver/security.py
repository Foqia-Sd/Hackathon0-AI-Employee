"""
Security and Privacy module for the Silver-tier Functional AI Assistant
Implements credential storage, encryption, access controls, and audit verification
"""

import logging
import hashlib
import secrets
from enum import Enum
from typing import Dict, Optional, Any, List
from datetime import datetime
import json


class Permission(str, Enum):
    """User permissions"""
    READ = "read"
    WRITE = "write"
    DELETE = "delete"
    ADMIN = "admin"


class UserRole(str, Enum):
    """User roles with permissions"""
    VIEWER = "viewer"          # Read-only access
    EDITOR = "editor"          # Read and write
    ADMIN = "admin"            # Full access
    GUEST = "guest"            # Limited read access


class CredentialSecurityLevel(str, Enum):
    """Security levels for credential storage"""
    OS_KEYCHAIN = "os_keychain"    # OS-level secure storage
    ENCRYPTED_FILE = "encrypted_file"  # Encrypted file storage
    MEMORY_ONLY = "memory_only"    # RAM only (least secure)


class CredentialManager:
    """Manages secure storage of credentials"""

    def __init__(self, security_level: CredentialSecurityLevel = CredentialSecurityLevel.ENCRYPTED_FILE):
        self.logger = logging.getLogger(__name__)
        self.security_level = security_level
        self.credentials: Dict[str, Dict[str, Any]] = {}

    def store_credential(self, service: str, username: str, password: str, metadata: Optional[Dict] = None) -> bool:
        """Store credential securely"""
        try:
            if self.security_level == CredentialSecurityLevel.OS_KEYCHAIN:
                return self._store_in_keychain(service, username, password)
            elif self.security_level == CredentialSecurityLevel.ENCRYPTED_FILE:
                return self._store_encrypted(service, username, password, metadata)
            else:
                return self._store_in_memory(service, username, password, metadata)
        except Exception as error:
            self.logger.error(f"Failed to store credential: {str(error)}")
            return False

    def retrieve_credential(self, service: str, username: str) -> Optional[str]:
        """Retrieve stored credential"""
        try:
            if self.security_level == CredentialSecurityLevel.OS_KEYCHAIN:
                return self._retrieve_from_keychain(service, username)
            elif self.security_level == CredentialSecurityLevel.ENCRYPTED_FILE:
                return self._retrieve_encrypted(service, username)
            else:
                return self._retrieve_from_memory(service, username)
        except Exception as error:
            self.logger.error(f"Failed to retrieve credential: {str(error)}")
            return None

    def _store_in_keychain(self, service: str, username: str, password: str) -> bool:
        """Store in OS keychain (macOS/Windows/Linux)"""
        try:
            import keyring
            keyring.set_password(service, username, password)
            self.logger.info(f"Credential stored in keychain for {service}/{username}")
            return True
        except ImportError:
            self.logger.warning("keyring module not available, falling back to encrypted file storage")
            return self._store_encrypted(service, username, password)

    def _retrieve_from_keychain(self, service: str, username: str) -> Optional[str]:
        """Retrieve from OS keychain"""
        try:
            import keyring
            return keyring.get_password(service, username)
        except ImportError:
            return self._retrieve_encrypted(service, username)

    def _store_encrypted(self, service: str, username: str, password: str, metadata: Optional[Dict] = None) -> bool:
        """Store encrypted credential"""
        try:
            from cryptography.fernet import Fernet
            import os

            # Use a derived key from service name (in production, use proper key management)
            key = self._derive_key(service)
            cipher = Fernet(key)
            encrypted = cipher.encrypt(password.encode())

            self.credentials[f"{service}:{username}"] = {
                "encrypted_password": encrypted.decode(),
                "metadata": metadata or {},
                "stored_at": datetime.now().isoformat()
            }

            self.logger.info(f"Credential stored encrypted for {service}/{username}")
            return True
        except Exception as error:
            self.logger.error(f"Encryption failed: {str(error)}")
            return False

    def _retrieve_encrypted(self, service: str, username: str) -> Optional[str]:
        """Retrieve encrypted credential"""
        try:
            from cryptography.fernet import Fernet

            key = f"{service}:{username}"
            if key not in self.credentials:
                return None

            stored = self.credentials[key]
            cipher_key = self._derive_key(service)
            cipher = Fernet(cipher_key)
            encrypted = stored["encrypted_password"].encode()
            decrypted = cipher.decrypt(encrypted)

            return decrypted.decode()
        except Exception as error:
            self.logger.error(f"Decryption failed: {str(error)}")
            return None

    def _store_in_memory(self, service: str, username: str, password: str, metadata: Optional[Dict] = None) -> bool:
        """Store credential in memory (least secure)"""
        self.credentials[f"{service}:{username}"] = {
            "password": password,
            "metadata": metadata or {},
            "stored_at": datetime.now().isoformat()
        }
        self.logger.warning("Credential stored in memory - NOT SECURE")
        return True

    def _retrieve_from_memory(self, service: str, username: str) -> Optional[str]:
        """Retrieve credential from memory"""
        key = f"{service}:{username}"
        if key not in self.credentials:
            return None
        return self.credentials[key].get("password")

    def _derive_key(self, service: str) -> bytes:
        """Derive encryption key from service name"""
        from cryptography.fernet import Fernet
        import base64

        # In production, use proper key derivation (PBKDF2, etc.)
        hash_obj = hashlib.sha256(service.encode())
        key_bytes = hash_obj.digest()
        encoded_key = base64.urlsafe_b64encode(key_bytes)
        return encoded_key


class DataEncryption:
    """Encrypts and decrypts sensitive data"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def encrypt_data(self, data: str, key: Optional[str] = None) -> Optional[str]:
        """Encrypt sensitive data"""
        try:
            from cryptography.fernet import Fernet
            import base64

            if not key:
                key = self._generate_key()

            cipher = Fernet(key)
            encrypted = cipher.encrypt(data.encode())
            return encrypted.decode()
        except Exception as error:
            self.logger.error(f"Encryption failed: {str(error)}")
            return None

    def decrypt_data(self, encrypted_data: str, key: str) -> Optional[str]:
        """Decrypt sensitive data"""
        try:
            from cryptography.fernet import Fernet

            cipher = Fernet(key)
            decrypted = cipher.decrypt(encrypted_data.encode())
            return decrypted.decode()
        except Exception as error:
            self.logger.error(f"Decryption failed: {str(error)}")
            return None

    def _generate_key(self) -> str:
        """Generate a new encryption key"""
        from cryptography.fernet import Fernet
        return Fernet.generate_key().decode()


class AccessControl:
    """Manages user access controls and permissions"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.users: Dict[str, Dict[str, Any]] = {}
        self.role_permissions: Dict[UserRole, List[Permission]] = {
            UserRole.GUEST: [Permission.READ],
            UserRole.VIEWER: [Permission.READ],
            UserRole.EDITOR: [Permission.READ, Permission.WRITE],
            UserRole.ADMIN: [Permission.READ, Permission.WRITE, Permission.DELETE, Permission.ADMIN]
        }

    def create_user(self, user_id: str, username: str, role: UserRole) -> bool:
        """Create a user with specified role"""
        try:
            self.users[user_id] = {
                "username": username,
                "role": role,
                "permissions": self.role_permissions[role],
                "created_at": datetime.now().isoformat(),
                "last_login": None
            }
            self.logger.info(f"User created: {user_id} with role {role.value}")
            return True
        except Exception as error:
            self.logger.error(f"User creation failed: {str(error)}")
            return False

    def has_permission(self, user_id: str, permission: Permission) -> bool:
        """Check if user has specified permission"""
        if user_id not in self.users:
            return False
        return permission in self.users[user_id]["permissions"]

    def grant_permission(self, user_id: str, permission: Permission) -> bool:
        """Grant permission to user"""
        if user_id not in self.users:
            return False
        if permission not in self.users[user_id]["permissions"]:
            self.users[user_id]["permissions"].append(permission)
            self.logger.info(f"Permission {permission.value} granted to {user_id}")
            return True
        return True

    def revoke_permission(self, user_id: str, permission: Permission) -> bool:
        """Revoke permission from user"""
        if user_id not in self.users:
            return False
        if permission in self.users[user_id]["permissions"]:
            self.users[user_id]["permissions"].remove(permission)
            self.logger.info(f"Permission {permission.value} revoked from {user_id}")
            return True
        return True

    def record_login(self, user_id: str) -> bool:
        """Record user login"""
        if user_id not in self.users:
            return False
        self.users[user_id]["last_login"] = datetime.now().isoformat()
        return True


class AuditTrailSecurity:
    """Verifies and maintains audit trail integrity"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.audit_entries: List[Dict[str, Any]] = []

    def log_action(self, user_id: str, action: str, resource: str, result: str, metadata: Optional[Dict] = None) -> str:
        """Log a security audit entry"""
        import uuid

        entry = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat(),
            "user_id": user_id,
            "action": action,
            "resource": resource,
            "result": result,
            "metadata": metadata or {},
            "hash": None  # Will be computed below
        }

        # Compute hash for integrity verification
        entry_str = json.dumps(entry, sort_keys=True)
        entry["hash"] = hashlib.sha256(entry_str.encode()).hexdigest()

        self.audit_entries.append(entry)
        self.logger.info(f"Audit logged: {user_id} - {action} on {resource}: {result}")
        return entry["id"]

    def verify_integrity(self) -> bool:
        """Verify audit trail integrity"""
        for entry in self.audit_entries:
            stored_hash = entry.pop("hash", None)
            entry_str = json.dumps(entry, sort_keys=True)
            computed_hash = hashlib.sha256(entry_str.encode()).hexdigest()

            if stored_hash != computed_hash:
                self.logger.error(f"Integrity check failed for audit entry {entry['id']}")
                return False

        return True

    def get_audit_trail(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get audit trail, optionally filtered by user"""
        if user_id:
            return [e for e in self.audit_entries if e["user_id"] == user_id]
        return self.audit_entries

    def get_action_history(self, resource: str) -> List[Dict[str, Any]]:
        """Get all actions on a specific resource"""
        return [e for e in self.audit_entries if e["resource"] == resource]
