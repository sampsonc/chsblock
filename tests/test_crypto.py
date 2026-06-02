"""
Tests for cryptographic primitives.

These tests verify that our hashing and digital signature implementations
work correctly and demonstrate the core concepts to learners.
"""

import pytest
from crypto.hashing import (
    hash_sha256, double_sha256, hash_to_hex, merkle_root, verify_proof_of_work
)
from crypto.signatures import (
    generate_keypair, sign_message, verify_signature, PrivateKey, PublicKey,
    load_private_key_from_hex, load_public_key_from_hex
)


class TestHashing:
    """Test cases for SHA-256 hashing functions."""

    def test_hash_sha256_string(self):
        """Test hashing a simple string."""
        message = "Hello, Blockchain!"
        result = hash_sha256(message)

        # SHA-256 always produces 32 bytes
        assert len(result) == 32
        assert isinstance(result, bytes)

        # Same input should always produce same hash
        result2 = hash_sha256(message)
        assert result == result2

    def test_hash_sha256_bytes(self):
        """Test hashing bytes directly."""
        data = b"Binary data for blockchain"
        result = hash_sha256(data)

        assert len(result) == 32
        assert isinstance(result, bytes)

    def test_hash_sha256_empty(self):
        """Test hashing empty input."""
        empty_string = ""
        empty_bytes = b""

        result1 = hash_sha256(empty_string)
        result2 = hash_sha256(empty_bytes)

        assert result1 == result2
        assert len(result1) == 32

    def test_double_sha256(self):
        """Test double SHA-256 hashing."""
        message = "Bitcoin uses double SHA-256"
        result = double_sha256(message)

        # Should be different from single SHA-256
        single_hash = hash_sha256(message)
        assert result != single_hash
        assert len(result) == 32

    def test_hash_to_hex(self):
        """Test hexadecimal hash output."""
        message = "Convert to hex"
        hex_result = hash_to_hex(message)

        # Hex string should be 64 characters (32 bytes * 2)
        assert len(hex_result) == 64
        assert isinstance(hex_result, str)

        # Should contain only hex characters
        assert all(c in '0123456789abcdef' for c in hex_result)

    def test_merkle_root_single_hash(self):
        """Test merkle root with a single hash."""
        single_hash = hash_sha256("single transaction")
        result = merkle_root([single_hash])

        # With one hash, merkle root is the hash itself
        assert result == single_hash

    def test_merkle_root_two_hashes(self):
        """Test merkle root with two hashes."""
        hash1 = hash_sha256("transaction 1")
        hash2 = hash_sha256("transaction 2")

        result = merkle_root([hash1, hash2])

        # Result should be hash of the concatenated hashes
        expected = hash_sha256(hash1 + hash2)
        assert result == expected

    def test_merkle_root_odd_number(self):
        """Test merkle root with odd number of hashes."""
        hashes = [
            hash_sha256("tx1"),
            hash_sha256("tx2"),
            hash_sha256("tx3")
        ]

        result = merkle_root(hashes)
        assert len(result) == 32

        # Should handle odd number by duplicating last hash

    def test_merkle_root_empty_list(self):
        """Test merkle root with empty list."""
        with pytest.raises(ValueError):
            merkle_root([])

    def test_proof_of_work_verification(self):
        """Test proof of work verification."""
        # Valid proof of work (starts with zeros)
        valid_hash = "000abc123def456789"
        assert verify_proof_of_work(valid_hash, 3) is True
        assert verify_proof_of_work(valid_hash, 2) is True
        assert verify_proof_of_work(valid_hash, 4) is False

        # Invalid proof of work
        invalid_hash = "123abc456def789012"
        assert verify_proof_of_work(invalid_hash, 1) is False


class TestDigitalSignatures:
    """Test cases for ECDSA digital signatures."""

    def test_keypair_generation(self):
        """Test generating a new keypair."""
        private_key, public_key = generate_keypair()

        assert isinstance(private_key, PrivateKey)
        assert isinstance(public_key, PublicKey)

        # Each generation should produce different keys
        private_key2, public_key2 = generate_keypair()
        assert private_key.to_hex() != private_key2.to_hex()
        assert public_key.to_hex() != public_key2.to_hex()

    def test_sign_and_verify_string(self):
        """Test signing and verifying a string message."""
        private_key, public_key = generate_keypair()
        message = "This is a blockchain transaction"

        # Sign the message
        signature = sign_message(private_key, message)
        assert isinstance(signature, bytes)
        assert len(signature) > 0

        # Verify the signature
        is_valid = verify_signature(public_key, message, signature)
        assert is_valid is True

    def test_sign_and_verify_bytes(self):
        """Test signing and verifying binary data."""
        private_key, public_key = generate_keypair()
        data = b"Binary transaction data"

        signature = private_key.sign(data)
        is_valid = public_key.verify(signature, data)
        assert is_valid is True

    def test_invalid_signature_verification(self):
        """Test that invalid signatures are rejected."""
        private_key1, public_key1 = generate_keypair()
        private_key2, public_key2 = generate_keypair()

        message = "Original message"
        tampered_message = "Tampered message"

        signature = sign_message(private_key1, message)

        # Wrong message should fail verification
        assert verify_signature(public_key1, tampered_message, signature) is False

        # Wrong public key should fail verification
        assert verify_signature(public_key2, message, signature) is False

        # Corrupted signature should fail
        corrupted_signature = signature[:-1] + b'\x00'
        assert verify_signature(public_key1, message, corrupted_signature) is False

    def test_address_generation(self):
        """Test wallet address generation from public key."""
        private_key, public_key = generate_keypair()
        address = public_key.to_address()

        assert isinstance(address, str)
        assert len(address) == 40  # Our simplified address format
        assert all(c in '0123456789abcdef' for c in address)

        # Same public key should always generate same address
        address2 = public_key.to_address()
        assert address == address2

        # Different public keys should generate different addresses
        _, public_key2 = generate_keypair()
        address2 = public_key2.to_address()
        assert address != address2

    def test_key_serialization(self):
        """Test key export and import."""
        private_key, public_key = generate_keypair()

        # Export keys
        private_hex = private_key.to_hex()
        public_hex = public_key.to_hex()

        assert isinstance(private_hex, str)
        assert isinstance(public_hex, str)
        assert len(private_hex) > 0
        assert len(public_hex) > 0

        # Import keys
        loaded_private = load_private_key_from_hex(private_hex)
        loaded_public = load_public_key_from_hex(public_hex)

        # Test that loaded keys work the same
        message = "Test message for loaded keys"
        signature = loaded_private.sign(message)
        is_valid = loaded_public.verify(signature, message)
        assert is_valid is True

    def test_comprehensive_signing_workflow(self):
        """Test complete signing workflow demonstrating blockchain concepts."""
        # Create wallet (Alice)
        alice_private, alice_public = generate_keypair()
        alice_address = alice_public.to_address()

        # Create transaction message
        transaction_data = f"Send 10 coins from {alice_address} to Bob's address"

        # Alice signs the transaction
        signature = sign_message(alice_private, transaction_data)

        # Network verifies Alice's signature
        is_valid = verify_signature(alice_public, transaction_data, signature)
        assert is_valid is True

        # Demonstrate that tampering is detected
        tampered_data = f"Send 100 coins from {alice_address} to Bob's address"
        tampered_valid = verify_signature(alice_public, tampered_data, signature)
        assert tampered_valid is False

        print("✓ Alice can sign transactions")
        print("✓ Network can verify Alice's signatures")
        print("✓ Tampering is detected and rejected")