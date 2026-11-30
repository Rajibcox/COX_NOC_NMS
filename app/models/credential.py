"""
Credential Model — Encrypted Credential References (Phase 2)

Implements encrypted credential storage for device authentication.
Supports SNMP v1/v2c/v3, SSH, RouterOS API, REST API, and other methods.

CRITICAL: Secrets are never stored in plaintext. All secrets are stored
encrypted in encrypted_secret_blob, never in source code or logs.

CRITICAL: SQLAlchemy 2.0 dependency. Pure-Python fallback provided.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID, uuid4


class CredentialType:
    """Credential type constants."""
    SNMP_V1 = "snmp_v1"
    SNMP_V2C = "snmp_v2c"
    SNMP_V3 = "snmp_v3"
    SSH_PASSWORD = "ssh_password"
    SSH_KEY = "ssh_key"
    ROUTEROS_API = "routeros_api"
    REST_API_TOKEN = "rest_api_token"
    NETCONF = "netconf"

    ALL = [
        SNMP_V1, SNMP_V2C, SNMP_V3,
        SSH_PASSWORD, SSH_KEY,
        ROUTEROS_API, REST_API_TOKEN, NETCONF,
    ]


class Credential:
    """
    Encrypted credential reference for device authentication.

    Attributes:
        id: UUID — primary key
        organization_id: UUID — FK → organizations (tenant isolation)
        name: str — human-readable credential name
        credential_type: str — one of CredentialType values
        vendor: str — target vendor (MikroTik, Huawei, Generic, etc.)
        model_filter: Optional[str] — regex pattern for matching devices
        config: Dict[str, Any] — non-secret configuration (version, port, etc.)
        encrypted_secret_blob: bytes — encrypted secret storage
        key_identifier: str — reference to encryption key used
        is_active: bool
        created_at: datetime
        updated_at: datetime

    SECURITY NOTE:
        - encrypted_secret_blob contains the actual secret (password, community string, etc.)
        - key_identifier references the encryption key (stored separately, never in code)
        - Never expose secrets in logs, browser responses, exports, or ordinary queries
        - Use service layer methods to decrypt credentials only when needed for monitoring
    """

    def __init__(
        self,
        name: str,
        organization_id: UUID,
        credential_type: str,
        vendor: str,
        config: Optional[Dict[str, Any]] = None,
        encrypted_secret_blob: Optional[bytes] = None,
        key_identifier: Optional[str] = None,
        model_filter: Optional[str] = None,
        is_active: bool = True,
    ):
        if credential_type not in CredentialType.ALL:
            raise ValueError(f"Invalid credential type: {credential_type}")

        self.id = uuid4()
        self.name = name
        self.organization_id = organization_id
        self.credential_type = credential_type
        self.vendor = vendor
        self.model_filter = model_filter
        self.config = config or {}
        self.encrypted_secret_blob = encrypted_secret_blob
        self.key_identifier = key_identifier
        self.is_active = is_active
        self.created_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()

    def to_dict(self, include_secrets: bool = False) -> Dict[str, Any]:
        """
        Serialize credential to dictionary.

        Args:
            include_secrets: If True, include decrypted secret (DANGEROUS — only for
                             immediate use, never for API responses).
        """
        data = {
            "id": str(self.id),
            "name": self.name,
            "organization_id": str(self.organization_id),
            "credential_type": self.credential_type,
            "vendor": self.vendor,
            "model_filter": self.model_filter,
            "config": self.config,
            "key_identifier": self.key_identifier,
            "is_active": self.is_active,
            "has_secret": self.encrypted_secret_blob is not None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

        # NEVER include decrypted secret in normal responses
        if include_secrets:
            data["secret_decrypted"] = "<decrypted at service layer>"  # Placeholder

        return data

    def __repr__(self) -> str:
        return f"<Credential id={self.id} name={self.name} type={self.credential_type} vendor={self.vendor}>"


# ─── Credential CRUD (Pure-Python Fallback) ──────────────────────────────

class CredentialCRUD:
    """Pure-Python Credential CRUD operations — in-memory storage fallback."""

    def __init__(self):
        self._credentials: dict = {}  # id -> Credential
        self._name_index: dict = {}  # name within org -> credential_id

    def create(
        self,
        name: str,
        organization_id: UUID,
        credential_type: str,
        vendor: str,
        config: Optional[Dict[str, Any]] = None,
        encrypted_secret_blob: Optional[bytes] = None,
        key_identifier: Optional[str] = None,
        model_filter: Optional[str] = None,
        is_active: bool = True,
    ) -> Credential:
        """Create a new credential."""
        credential = Credential(
            name=name, organization_id=organization_id,
            credential_type=credential_type, vendor=vendor,
            config=config, encrypted_secret_blob=encrypted_secret_blob,
            key_identifier=key_identifier, model_filter=model_filter,
            is_active=is_active,
        )
        self._credentials[credential.id] = credential
        key = (str(organization_id), name)
        self._name_index[key] = credential.id
        return credential

    def get_by_id(self, credential_id: UUID) -> Optional[Credential]:
        return self._credentials.get(credential_id)

    def get_by_name(self, name: str, organization_id: UUID) -> Optional[Credential]:
        key = (str(organization_id), name)
        cid = self._name_index.get(key)
        if cid:
            return self._credentials.get(cid)
        return None

    def list_by_organization(
        self,
        organization_id: UUID,
        credential_type: Optional[str] = None,
        vendor: Optional[str] = None,
        is_active: Optional[bool] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Credential]:
        results = []
        for cred in self._credentials.values():
            if str(cred.organization_id) != str(organization_id):
                continue
            if credential_type and cred.credential_type != credential_type:
                continue
            if vendor and cred.vendor.lower() != vendor.lower():
                continue
            if is_active is not None and cred.is_active != is_active:
                continue
            results.append(cred)

        results.sort(key=lambda c: c.created_at, reverse=True)
        return results[offset:offset + limit]

    def update(self, credential_id: UUID, **updates) -> Optional[Credential]:
        cred = self._credentials.get(credential_id)
        if cred is None:
            return None

        allowed_fields = {
            "name", "vendor", "config", "encrypted_secret_blob",
            "key_identifier", "model_filter", "is_active",
        }
        for key, value in updates.items():
            if key in allowed_fields:
                if key == "name":
                    old_key = (str(cred.organization_id), cred.name)
                    self._name_index.pop(old_key, None)
                    cred.name = value
                    new_key = (str(cred.organization_id), cred.name)
                    self._name_index[new_key] = credential_id
                setattr(cred, key, value)

        cred.updated_at = datetime.utcnow()
        return cred

    def delete(self, credential_id: UUID) -> bool:
        cred = self._credentials.pop(credential_id, None)
        if cred is None:
            return False
        key = (str(cred.organization_id), cred.name)
        self._name_index.pop(key, None)
        return True


# ─── SQLAlchemy Migration Path (Documentation) ────────────────────────────
#
# class Credential(Base):
#     __tablename__ = "credentials"
#
#     id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
#     organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
#     name = Column(String(255), nullable=False)
#     credential_type = Column(String(50), nullable=False, index=True)
#     vendor = Column(String(100), nullable=False)
#     model_filter = Column(String(255), nullable=True)
#     config = Column(JSON, default=dict)  # non-secret config
#     encrypted_secret_blob = Column(LargeBinary, nullable=True)  # encrypted secret
#     key_identifier = Column(String(255), nullable=True)  # encryption key reference
#     is_active = Column(Boolean, default=True)
#     created_at = Column(DateTime(timezone=True), server_default=func.now())
#     updated_at = Column(DateTime(timezone=True), onupdate=func.now())
#
#     # Tenant isolation index
#     __table_args__ = (
#         Index("ix_credentials_org_type", "organization_id", "credential_type"),
#     )


# ─── End of Credential Model ─────────────────────────────────────────────
