from datetime import datetime, timedelta, timezone
import hashlib
import json
import secrets

from cryptography.fernet import Fernet
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

from configurations.container import Container
from configurations.google_auth_config import GoogleAuthConfig
from service.mongo_service import MongoService
from exceptions.custom_exceptions import AuthenticationError


class GoogleAuth:

    SCOPES = (
        "openid",
        "https://www.googleapis.com/auth/userinfo.email",
        "https://www.googleapis.com/auth/gmail.readonly",
        "https://www.googleapis.com/auth/gmail.compose",
        "https://www.googleapis.com/auth/calendar.readonly",
    )

    SESSION_TTL = timedelta(days=30)

    def __init__(self):
        self.config = Container().resolve(GoogleAuthConfig)
        self.mongo_client = MongoService()
        self.fernet = Fernet(self.config.token_encryption_key.encode())

    # ------------------------------------------------------------------
    # Encryption
    # ------------------------------------------------------------------

    def encrypt_credentials(self, creds: Credentials) -> bytes:
        payload = {
            "token": creds.token,
            "refresh_token": creds.refresh_token,
            "token_uri": creds.token_uri,
            "client_id": creds.client_id,
            "client_secret": creds.client_secret,
            "scopes": creds.scopes,
        }

        return self.fernet.encrypt(json.dumps(payload).encode())

    def decrypt_credentials(self, blob: bytes) -> Credentials:
        payload = json.loads(self.fernet.decrypt(blob).decode())
        return Credentials(**payload)

    # ------------------------------------------------------------------
    # Google Credentials
    # ------------------------------------------------------------------

    def store_credentials(self, user_id: str, creds: Credentials) -> None:
        self.mongo_client.save_google_credentials(
            user_id=user_id,
            encrypted_blob=self.encrypt_credentials(creds),
            updated_at=datetime.now(timezone.utc),
        )

    def get_google_credentials(self, user_id: str) -> Credentials:

        doc = self.mongo_client.get_google_credentials(user_id)

        if doc is None:
            raise AuthenticationError(
                f"No Google credentials found for user '{user_id}'."
            )

        creds = self.decrypt_credentials(doc["encrypted_blob"])

        if creds.expired and creds.refresh_token:
            creds.refresh(Request())
            self.store_credentials(user_id, creds)

        if not creds.valid:
            raise AuthenticationError(
                "Google credentials are invalid or could not be refreshed."
            )

        return creds

    # ------------------------------------------------------------------
    # Sessions
    # ------------------------------------------------------------------

    def create_session(self, user_id: str) -> str:

        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()

        now = datetime.now(timezone.utc)

        self.mongo_client.create_session(
            {
                "user_id": user_id,
                "token_hash": token_hash,
                "created_at": now,
                "expires_at": now + self.SESSION_TTL,
            }
        )

        return raw_token

    def resolve_session(self, token: str) -> str:

        token_hash = hashlib.sha256(token.encode()).hexdigest()

        doc = self.mongo_client.get_session(token_hash)

        if doc is None:
            raise AuthenticationError(
                "Invalid or expired session token."
            )

        expires_at = doc["expires_at"]

        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)

        if expires_at < datetime.now(timezone.utc):
            raise AuthenticationError(
                "Session token has expired."
            )

        return doc["user_id"]





