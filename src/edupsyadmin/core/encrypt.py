import base64
import json
import logging
import os
import time
from pathlib import Path
from typing import Final

import keyring
from cryptography.fernet import Fernet, MultiFernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from keyring.errors import KeyringError, PasswordDeleteError
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from edupsyadmin.core.logger import logger

DEFAULT_KDF_ITERATIONS: Final[int] = 600000
OLD_KDF_ITERATIONS: Final[int] = 480000  # Needed for migration


class Encryption:
    """Handles encryption and decryption of data using MultiFernet for key rotation."""

    _fernet: MultiFernet | None = None

    def set_keys(self, keys: list[bytes]) -> None:
        """Initializes the MultiFernet instance with a given list of keys."""
        if not keys:
            raise ValueError("Key list cannot be empty.")
        logger.debug(f"Setting new MultiFernet with {len(keys)} key(s).")
        self._fernet = MultiFernet([Fernet(key) for key in keys])

    @property
    def is_initialized(self) -> bool:
        """Returns whether an encryption key is configured."""
        return self._fernet is not None

    def encrypt(self, data: str) -> str:
        """Encrypts a string using the primary key."""
        if self._fernet is None:
            raise RuntimeError("Encryption keys not set.")
        return self._fernet.encrypt(data.encode("utf-8")).decode("utf-8")

    def decrypt(self, token: str) -> str:
        """Decrypts a token string, trying all available keys."""
        if self._fernet is None:
            raise RuntimeError("Encryption keys not set.")
        token_bytes = token.encode("utf-8")
        return self._fernet.decrypt(token_bytes).decode("utf-8")


def derive_key_from_password(password: str, salt: bytes, iterations: int) -> bytes:
    """Derives an encryption key from a password and salt using PBKDF2."""
    logger.debug(f"Deriving key with {iterations} iterations.")
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    # Fernet key must be 32 url-safe base64-encoded bytes
    return base64.urlsafe_b64encode(kdf.derive(password.encode()))


def check_key_validity(key: bytes | None) -> bool:
    """Checks if a given key is a valid Fernet key."""
    if key is None:
        return False
    try:
        Fernet(key)
    except ValueError, TypeError:
        return False
    else:
        return True


def _get_legacy_keys(uid: str, username: str) -> list[bytes]:
    """
    Retrieves a list of base64-encoded encryption keys from the keyring.

    This uses the legacy format.
    """
    logger.debug(f"Retrieving keys for '{username}' from keyring (legacy format).")
    backend = keyring.get_keyring()
    logger.debug(f"Using keyring backend: '{backend.__class__.__name__}'")
    cred = keyring.get_credential(uid, username)
    key_data = cred.password if cred else None

    if not key_data:
        return []

    try:
        # New format: JSON list of base64-encoded keys
        key_list_str = json.loads(key_data)
        if isinstance(key_list_str, list):
            return [k.encode("utf-8") for k in key_list_str]
    except json.JSONDecodeError, AttributeError:
        # Fallback for old format: single base64-encoded key
        logger.debug(
            "Could not decode as JSON, falling back to legacy single-key format.",
        )
        return [key_data.encode("utf-8")]

    # Handle case where JSON is valid but not a list
    return [key_data.encode("utf-8")]


def _get_keyring_password(
    service: str,
    username: str,
    *,
    debug_enabled: bool,
) -> str | None:
    """Fetch a keyring secret and log lookup duration when debug logging is enabled."""
    if not debug_enabled:
        return keyring.get_password(service, username)
    start = time.perf_counter()
    value = keyring.get_password(service, username)
    logger.debug(
        "Keyring get_password('%s') took %.3fs.",
        service,
        time.perf_counter() - start,
    )
    return value


def get_keys_from_keyring(uid: str, username: str) -> list[bytes]:
    """
    Retrieves a list of base64-encoded encryption keys from the keyring.

    This functions supports versioned keys (new format) and falls back to
    legacy formats (JSON list or single string) if versioned keys are not found.
    """
    debug_enabled = logger.isEnabledFor(logging.DEBUG)
    total_start = time.perf_counter() if debug_enabled else 0.0
    if debug_enabled:
        backend = keyring.get_keyring()
        logger.debug(
            "Using keyring backend '%s' (resolved in %.3fs).",
            backend.__class__.__name__,
            time.perf_counter() - total_start,
        )

    try:
        count_str = _get_keyring_password(
            f"{uid}_key_count",
            username,
            debug_enabled=debug_enabled,
        )
        if not count_str:
            # Fallback to legacy format
            return _get_legacy_keys(uid, username)

        count = int(count_str)
        keys = []
        for idx in range(count):
            key_str = _get_keyring_password(
                f"{uid}_key_{idx}",
                username,
                debug_enabled=debug_enabled,
            )
            if key_str:
                keys.append(key_str.encode("utf-8"))
    except (KeyringError, ValueError) as e:
        logger.error(f"Error retrieving keys: {e}")
        return []
    else:
        return keys
    finally:
        if debug_enabled:
            logger.debug(
                "Finished get_keys_from_keyring in %.3fs.",
                time.perf_counter() - total_start,
            )


def set_keys_in_keyring(uid: str, username: str, keys: list[bytes]) -> None:
    """
    Stores a list of base64-encoded encryption keys in the keyring.

    Keys are stored with version numbers for better reliability.
    Legacy keys are no longer removed to avoid issues where keyring backends
    might partially match service names.

    :param uid: Application unique identifier
    :param username: Username for keyring storage
    :param keys: List of encryption keys to store
    """
    logger.debug(f"Storing {len(keys)} key(s) for '{username}' in keyring.")

    # 1. Store new keys FIRST (before any deletion)
    # This ensures we never have a state with no keys at all
    keyring.set_password(f"{uid}_key_count", username, str(len(keys)))

    for idx, key in enumerate(keys):
        keyring.set_password(f"{uid}_key_{idx}", username, key.decode("utf-8"))

    logger.debug(f"Successfully stored {len(keys)} new key(s).")

    # 2. Clean up old versioned keys (if we are reducing the number of keys)
    # This happens AFTER new keys are safely stored
    try:
        # Try to find if there are any keys beyond our current count
        # We'll try up to a reasonable maximum (e.g., 10 keys)
        max_keys_to_check = 10
        for idx in range(len(keys), max_keys_to_check):
            try:
                old_key = keyring.get_password(f"{uid}_key_{idx}", username)
                if old_key:
                    keyring.delete_password(f"{uid}_key_{idx}", username)
                    logger.debug(f"Deleted orphaned key at index {idx}")
                else:
                    # No more keys found, we can stop
                    break
            except KeyringError as e:
                logger.debug(f"No key found at index {idx} or error deleting: {e}")
                # Continue trying to clean up remaining keys
                continue

    except KeyringError as e:
        # Non-critical: cleanup failure shouldn't break the operation
        # since new keys are already stored
        logger.warning(f"Error during cleanup of old keys: {e}")


def load_or_create_salt(salt_path: Path) -> bytes:
    """Loads a salt from a file or creates a new one if it doesn't exist."""
    if salt_path.is_file():
        logger.debug(f"Using existing salt from `{salt_path}`")
        return salt_path.read_bytes()
    logger.debug(f"Creating new salt and writing to `{salt_path}`")
    salt = os.urandom(16)

    salt_path.touch(mode=0o600)
    salt_path.write_bytes(salt)
    return salt


def get_salt_from_db(database_url: str) -> bytes:
    """Fetches the salt from the database metadata table."""

    engine = create_engine(database_url)
    with engine.connect() as conn:
        try:
            result = conn.execute(
                text("SELECT value FROM system_metadata WHERE key = 'salt'"),
            ).fetchone()
            if result:
                return bytes.fromhex(result[0])
        except (SQLAlchemyError, ValueError) as e:
            logger.error(f"Error fetching salt from DB: {e}")

    raise RuntimeError(
        "Salt not found in database. Has the database been initialized? "
        "Try running any command that accesses the database first.",
    )


# global encryption instance
encr = Encryption()


def delete_legacy_key_from_keyring(uid: str, username: str) -> None:
    """
    Deletes the legacy, non-versioned key for a given uid and username.

    This function is intended for cleanup after migration to versioned keys.
    It should be used with caution.
    """
    logger.debug(f"Attempting to delete legacy key for '{username}' with uid '{uid}'.")
    try:
        keyring.delete_password(uid, username)
        logger.info(f"Successfully deleted legacy key for '{username}'.")
    except PasswordDeleteError:
        logger.info(f"No legacy key found for '{username}' to delete.")
    except KeyringError as e:
        logger.warning(f"An error occurred while deleting legacy key: {e}")
