"""
Cryptographic primitives for the educational blockchain.

This module provides the foundational cryptographic building blocks:
- SHA-256 hashing for data integrity
- ECDSA digital signatures for authentication
- Merkle trees for efficient transaction verification
"""

from .hashing import hash_sha256, double_sha256, hash_to_hex
from .signatures import generate_keypair, sign_message, verify_signature, PrivateKey, PublicKey
from .merkle import MerkleTree, create_transaction_merkle_tree, quick_merkle_root

__all__ = [
    'hash_sha256', 'double_sha256', 'hash_to_hex',
    'generate_keypair', 'sign_message', 'verify_signature',
    'PrivateKey', 'PublicKey',
    'MerkleTree', 'create_transaction_merkle_tree', 'quick_merkle_root'
]