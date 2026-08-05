"""
Cognito Authentication Module
Handles JWT validation and user identity extraction
"""

import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from functools import lru_cache

import httpx
from jose import jwt, JWTError
from jose.exceptions import JWTClaimsError

from src.app.config import get_settings

logger = logging.getLogger(__name__)


class CognitoAuth:
    """Handles Cognito JWT validation and user identity"""

    def __init__(self):
        self.settings = get_settings()
        self.jwks_url = (
            f"https://cognito-idp.{self.settings.cognito_region}.amazonaws.com/"
            f"{self.settings.cognito_user_pool_id}/.well-known/jwks.json"
        )
        self.issuer = (
            f"https://cognito-idp.{self.settings.cognito_region}.amazonaws.com/"
            f"{self.settings.cognito_user_pool_id}"
        )
        self._jwks_cache: Optional[Dict[str, Any]] = None
        self._cache_timestamp: Optional[datetime] = None

    @lru_cache(maxsize=1)
    def _get_jwks(self) -> Dict[str, Any]:
        """
        Fetch JWKS (JSON Web Key Set) from Cognito

        Why needed:
        - Cognito signs JWTs with private keys
        - Public keys available at JWKS endpoint
        - We need public key to verify JWT signature

        Caching:
        - Keys don't change frequently
        - Reduces network calls

        Returns:
            Dict containing public keys
        """
        try:
            with httpx.Client() as client:
                response = client.get(self.jwks_url, timeout=5.0)
                response.raise_for_status()
                return response.json()
        except Exception as e:
            logger.error(f"Failed to fetch JWKS: {e}")
            raise

    def _get_signing_key(self, token: str) -> Dict[str, Any]:
        """
        Extract signing key ID from JWT header and get public key

        JWT structure:
        - Header: contains key ID (kid)
        - Payload: contains user claims
        - Signature: cryptographic signature

        Process:
        1. Decode JWT header (without verification)
        2. Extract kid from header
        3. Find matching key in JWKS
        4. Return public key for verification
        """
        try:
            # Decode header only (don't verify yet)
            headers = jwt.get_unverified_header(token)
            kid = headers["kid"]

            jwks = self._get_jwks()

            # Find key with matching kid
            for key in jwks["keys"]:
                if key["kid"] == kid:
                    return key

            raise ValueError(f"Key ID {kid} not found in JWKS")

        except Exception as e:
            logger.error(f"Failed to get signing key: {e}")
            raise

    def validate_token(self, token: str) -> Dict[str, Any]:
        """
        Validate JWT token from Cognito

        Validation steps:
        1. Extract signing key
        2. Verify signature (proves it came from Cognito)
        3. Check issuer (must be our User Pool)
        4. Check audience (must be our app)
        5. Check expiration (must not be expired)

        Args:
            token: JWT token from Authorization header

        Returns:
            Decoded token claims (user info)

        Raises:
            JWTError: If token invalid or expired
        """
        try:
            # Get public key for signature verification
            key = self._get_signing_key(token)

            # Verify signature and claims
            payload = jwt.decode(
                token,
                key,
                algorithms=[self.settings.jwt_algorithm],
                audience=self.settings.cognito_client_id,
                issuer=self.issuer,
            )

            logger.debug(f"Token validated for user: {payload.get('email')}")
            return payload

        except JWTError as e:
            logger.warning(f"JWT validation failed: {e}")
            raise
        except JWTClaimsError as e:
            logger.warning(f"JWT claims validation failed: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error validating token: {e}")
            raise

    def extract_user_info(self, claims: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract user information from JWT claims

        JWT contains:
        {
            "sub": "user-id",
            "email": "user@example.com",
            "custom:tenant_id": "coffee-corner",
            "custom:role": "TENANT_ADMIN",
            "exp": 1234567890,
            "iss": "https://cognito-idp..."
        }

        Args:
            claims: Decoded JWT claims

        Returns:
            Structured user info
        """
        return {
            "user_id": claims.get("sub"),
            "email": claims.get("email"),
            "tenant_id": claims.get("custom:tenant_id"),
            "role": claims.get("custom:role"),
            "store_name": claims.get("custom:store_name"),
            "verified": claims.get("email_verified", False),
        }


# Singleton instance
_cognito_auth: Optional[CognitoAuth] = None


def get_cognito_auth() -> CognitoAuth:
    """Get or create Cognito auth instance"""
    global _cognito_auth
    if _cognito_auth is None:
        _cognito_auth = CognitoAuth()
    return _cognito_auth
