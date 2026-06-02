"""
SHA-256 hashing utilities for the educational blockchain.

This module demonstrates how cryptographic hashing provides data integrity
and immutability in blockchain systems. Every block hash depends on all
previous block data, creating an immutable chain.
"""

import hashlib
from typing import Union, List


def hash_sha256(data: Union[str, bytes]) -> bytes:
    """
    Calculate SHA-256 hash of input data.

    This is the core hashing function used throughout the blockchain:
    - Block headers are hashed to create unique block identifiers
    - Transaction data is hashed for merkle tree construction
    - Digital signature schemes rely on hashing for security

    Args:
        data: String or bytes to hash

    Returns:
        32-byte SHA-256 hash

    Example:
        >>> hash_result = hash_sha256("Hello, Blockchain!")
        >>> print(f"Hash length: {len(hash_result)} bytes")
        Hash length: 32 bytes
    """
    if isinstance(data, str):
        data = data.encode('utf-8')

    # Create SHA-256 hash object and compute digest
    hasher = hashlib.sha256()
    hasher.update(data)
    result = hasher.digest()

    print(f"[CRYPTO] Hashing {len(data)} bytes with SHA-256")
    print(f"[CRYPTO] Result: {result.hex()[:16]}... (truncated)")

    return result


def double_sha256(data: Union[str, bytes]) -> bytes:
    """
    Calculate double SHA-256 hash (SHA-256 of SHA-256).

    Bitcoin and many cryptocurrencies use double SHA-256 for additional
    security against length extension attacks. This is used for:
    - Block header hashing
    - Transaction ID generation

    Args:
        data: String or bytes to hash

    Returns:
        32-byte double SHA-256 hash
    """
    if isinstance(data, str):
        data = data.encode('utf-8')

    # First SHA-256
    first_hash = hash_sha256(data)
    # Second SHA-256
    second_hash = hash_sha256(first_hash)

    print(f"[CRYPTO] Double SHA-256 applied to {len(data)} bytes")

    return second_hash


def hash_to_hex(data: Union[str, bytes]) -> str:
    """
    Calculate SHA-256 hash and return as hexadecimal string.

    This is the most common format for displaying hashes in blockchain
    systems - human-readable hexadecimal representation.

    Args:
        data: String or bytes to hash

    Returns:
        64-character hexadecimal string
    """
    hash_bytes = hash_sha256(data)
    hex_string = hash_bytes.hex()

    print(f"[CRYPTO] Hash as hex: {hex_string}")

    return hex_string


def merkle_root(hashes: List[bytes]) -> bytes:
    """
    Calculate merkle root from a list of hashes.

    A merkle tree allows efficient verification that a transaction
    is included in a block without downloading the entire block.
    The root hash represents all transactions in the block.

    Args:
        hashes: List of SHA-256 hashes (leaf nodes)

    Returns:
        Merkle root hash

    Raises:
        ValueError: If hashes list is empty
    """
    if not hashes:
        raise ValueError("Cannot calculate merkle root of empty list")

    if len(hashes) == 1:
        return hashes[0]

    print(f"[CRYPTO] Calculating merkle root for {len(hashes)} hashes")

    # Build merkle tree bottom-up
    current_level = hashes.copy()

    while len(current_level) > 1:
        next_level = []

        # Process pairs of hashes
        for i in range(0, len(current_level), 2):
            left = current_level[i]

            # If odd number of hashes, duplicate the last one
            if i + 1 < len(current_level):
                right = current_level[i + 1]
            else:
                right = left
                print(f"[CRYPTO] Duplicating hash for odd count: {left.hex()[:8]}...")

            # Combine left and right hashes
            combined = left + right
            parent_hash = hash_sha256(combined)
            next_level.append(parent_hash)

            print(f"[CRYPTO] Combined {left.hex()[:8]}... + {right.hex()[:8]}... = {parent_hash.hex()[:8]}...")

        current_level = next_level
        print(f"[CRYPTO] Level completed, {len(current_level)} hashes remaining")

    root = current_level[0]
    print(f"[CRYPTO] Merkle root: {root.hex()}")

    return root


def verify_proof_of_work(block_hash: str, difficulty: int) -> bool:
    """
    Verify that a block hash satisfies the proof-of-work difficulty requirement.

    Proof of work requires finding a hash that starts with a certain number
    of zero bits. This is computationally expensive to find but easy to verify.

    Args:
        block_hash: Block hash as hexadecimal string
        difficulty: Required number of leading zeros

    Returns:
        True if hash meets difficulty requirement
    """
    required_zeros = '0' * difficulty
    meets_requirement = block_hash.startswith(required_zeros)

    print(f"[CRYPTO] Verifying PoW: {block_hash[:16]}... vs target {'0' * difficulty}")
    print(f"[CRYPTO] Difficulty {difficulty}: {'✓ VALID' if meets_requirement else '✗ INVALID'}")

    return meets_requirement