"""
ECDSA digital signatures for the educational blockchain.

Digital signatures provide authentication and non-repudiation in blockchain
systems. They prove that a transaction was created by the owner of a private
key without revealing the private key itself.

This module demonstrates:
- Public/private key generation using ECDSA with secp256k1 curve
- Message signing with private keys
- Signature verification with public keys
- Key serialization and deserialization
"""

import os
import hashlib
from typing import Tuple, Union
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature, decode_dss_signature, Prehashed


class PrivateKey:
    """
    Wrapper for ECDSA private key with educational methods.

    A private key is a randomly generated 256-bit number that must be
    kept secret. It's used to sign transactions and prove ownership.
    """

    def __init__(self, key: ec.EllipticCurvePrivateKey):
        self._key = key
        print(f"[CRYPTO] Private key created (keep this secret!)")

    def sign(self, message: Union[str, bytes]) -> bytes:
        """
        Sign a message with this private key.

        Args:
            message: Message to sign

        Returns:
            DER-encoded signature
        """
        if isinstance(message, str):
            message = message.encode('utf-8')

        # Hash the message before signing
        message_hash = hashlib.sha256(message).digest()

        signature = self._key.sign(message_hash, ec.ECDSA(Prehashed(hashes.SHA256())))

        print(f"[CRYPTO] Signed {len(message)} byte message")
        print(f"[CRYPTO] Signature length: {len(signature)} bytes")

        return signature

    def get_public_key(self) -> 'PublicKey':
        """Get the corresponding public key."""
        public_key = self._key.public_key()
        return PublicKey(public_key)

    def to_hex(self) -> str:
        """
        Export private key as hexadecimal string.

        WARNING: This exposes the private key! Only use for educational purposes.
        """
        private_bytes = self._key.private_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )
        print(f"[CRYPTO] ⚠️  WARNING: Private key exported as hex (keep secret!)")
        return private_bytes.hex()


class PublicKey:
    """
    Wrapper for ECDSA public key with educational methods.

    A public key is derived from a private key and can be shared freely.
    It's used to verify signatures and serves as a wallet address.
    """

    def __init__(self, key: ec.EllipticCurvePublicKey):
        self._key = key
        print(f"[CRYPTO] Public key created (safe to share)")

    def verify(self, signature: bytes, message: Union[str, bytes]) -> bool:
        """
        Verify a signature against a message.

        Args:
            signature: DER-encoded signature to verify
            message: Original message that was signed

        Returns:
            True if signature is valid
        """
        if isinstance(message, str):
            message = message.encode('utf-8')

        try:
            # Hash the message
            message_hash = hashlib.sha256(message).digest()

            # Verify signature
            self._key.verify(signature, message_hash, ec.ECDSA(Prehashed(hashes.SHA256())))

            print(f"[CRYPTO] ✓ Signature verification: VALID")
            return True

        except Exception as e:
            print(f"[CRYPTO] ✗ Signature verification: INVALID ({e})")
            return False

    def to_address(self) -> str:
        """
        Generate a wallet address from this public key.

        In Bitcoin-like systems, addresses are derived from public keys
        through hashing and encoding. This is a simplified version.

        Returns:
            Address as hexadecimal string
        """
        # Serialize public key
        public_bytes = self._key.public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        # Hash the public key (simplified address generation)
        address_hash = hashlib.sha256(public_bytes).digest()
        address = address_hash.hex()[:40]  # Take first 40 chars for readability

        print(f"[CRYPTO] Generated address: {address}")
        return address

    def to_hex(self) -> str:
        """Export public key as hexadecimal string."""
        public_bytes = self._key.public_bytes(
            encoding=serialization.Encoding.DER,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )
        return public_bytes.hex()


def generate_keypair() -> Tuple[PrivateKey, PublicKey]:
    """
    Generate a new ECDSA key pair using the secp256k1 curve.

    secp256k1 is the same elliptic curve used by Bitcoin. It provides
    excellent security with efficient computation.

    Returns:
        Tuple of (private_key, public_key)

    Example:
        >>> private_key, public_key = generate_keypair()
        >>> address = public_key.to_address()
        >>> print(f"New wallet address: {address}")
    """
    print(f"[CRYPTO] Generating new ECDSA keypair using secp256k1...")

    # Generate private key using secp256k1 curve
    private_key = ec.generate_private_key(ec.SECP256K1())

    # Derive public key
    public_key = private_key.public_key()

    print(f"[CRYPTO] ✓ Keypair generated successfully")

    return PrivateKey(private_key), PublicKey(public_key)


def sign_message(private_key: PrivateKey, message: Union[str, bytes]) -> bytes:
    """
    Sign a message with a private key.

    This is a convenience function that wraps the PrivateKey.sign method
    with additional educational logging.

    Args:
        private_key: Private key to sign with
        message: Message to sign

    Returns:
        DER-encoded signature
    """
    if isinstance(message, str):
        print(f"[CRYPTO] Signing message: '{message}'")
    else:
        print(f"[CRYPTO] Signing {len(message)} bytes of binary data")

    signature = private_key.sign(message)
    print(f"[CRYPTO] Message signed successfully")

    return signature


def verify_signature(public_key: PublicKey, message: Union[str, bytes], signature: bytes) -> bool:
    """
    Verify a signature against a message and public key.

    This is a convenience function that wraps the PublicKey.verify method
    with additional educational logging.

    Args:
        public_key: Public key to verify against
        message: Original message that was signed
        signature: Signature to verify

    Returns:
        True if signature is valid

    Example:
        >>> private_key, public_key = generate_keypair()
        >>> signature = sign_message(private_key, "Hello, Blockchain!")
        >>> is_valid = verify_signature(public_key, "Hello, Blockchain!", signature)
        >>> print(f"Signature valid: {is_valid}")
    """
    print(f"[CRYPTO] Verifying signature...")

    result = public_key.verify(signature, message)

    if result:
        print(f"[CRYPTO] ✓ Signature verification completed: AUTHENTIC")
    else:
        print(f"[CRYPTO] ✗ Signature verification completed: FORGED/INVALID")

    return result


def load_private_key_from_hex(hex_string: str) -> PrivateKey:
    """
    Load a private key from a hexadecimal string.

    Args:
        hex_string: Private key as hex string

    Returns:
        PrivateKey object

    Note:
        This is for educational purposes. In production systems,
        private keys should be stored securely (encrypted, hardware wallets, etc.)
    """
    print(f"[CRYPTO] Loading private key from hex string...")

    private_bytes = bytes.fromhex(hex_string)
    private_key = serialization.load_der_private_key(private_bytes, password=None)

    print(f"[CRYPTO] ✓ Private key loaded successfully")

    return PrivateKey(private_key)


def load_public_key_from_hex(hex_string: str) -> PublicKey:
    """
    Load a public key from a hexadecimal string.

    Args:
        hex_string: Public key as hex string

    Returns:
        PublicKey object
    """
    print(f"[CRYPTO] Loading public key from hex string...")

    public_bytes = bytes.fromhex(hex_string)
    public_key = serialization.load_der_public_key(public_bytes)

    print(f"[CRYPTO] ✓ Public key loaded successfully")

    return PublicKey(public_key)