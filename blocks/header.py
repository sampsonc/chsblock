"""
Block header implementation for the educational blockchain.

Block headers contain metadata about blocks and provide the foundation
for blockchain immutability through hash chaining. Each header includes:
- Link to previous block (creates the chain)
- Merkle root of all transactions (efficient verification)
- Timestamp and proof-of-work data
"""

import time
import json
from typing import Dict, Any, Optional
from dataclasses import dataclass

from crypto.hashing import hash_to_hex


@dataclass
class BlockHeader:
    """
    Block header containing block metadata.

    The block header is the compact representation of a block that gets
    hashed to create the block's unique identifier. It contains:
    - previous_hash: Links this block to its predecessor
    - merkle_root: Root of merkle tree of all transactions
    - timestamp: When the block was created
    - difficulty: Proof-of-work difficulty target
    - nonce: Mining nonce used to satisfy proof-of-work
    """

    # Hash of the previous block (creates the chain)
    previous_hash: str

    # Root of merkle tree containing all transactions
    merkle_root: str

    # Unix timestamp when block was created
    timestamp: float

    # Proof-of-work difficulty (number of leading zeros required)
    difficulty: int

    # Mining nonce used to satisfy proof-of-work requirement
    nonce: int

    # Optional block height for easier navigation
    height: Optional[int] = None

    def __post_init__(self):
        """Validate header fields after construction."""
        if self.difficulty < 0:
            raise ValueError("Difficulty must be non-negative")

        if self.nonce < 0:
            raise ValueError("Nonce must be non-negative")

        if not self.previous_hash:
            # Genesis block can have empty previous hash
            self.previous_hash = "0" * 64

        if len(self.previous_hash) != 64:
            raise ValueError("Previous hash must be 64 hexadecimal characters")

        if len(self.merkle_root) != 64:
            raise ValueError("Merkle root must be 64 hexadecimal characters")

        print(f"[BLOCK] Created header with difficulty {self.difficulty}")

    def calculate_hash(self) -> str:
        """
        Calculate the hash of this block header.

        This hash serves as the block's unique identifier and must
        satisfy the proof-of-work difficulty requirement to be valid.

        Returns:
            64-character hexadecimal hash string
        """
        # Create deterministic representation
        header_data = {
            'previous_hash': self.previous_hash,
            'merkle_root': self.merkle_root,
            'timestamp': self.timestamp,
            'difficulty': self.difficulty,
            'nonce': self.nonce
        }

        # Convert to JSON and hash
        json_str = json.dumps(header_data, sort_keys=True, separators=(',', ':'))
        block_hash = hash_to_hex(json_str)

        print(f"[BLOCK] Header hash: {block_hash[:16]}...")

        return block_hash

    def satisfies_difficulty(self) -> bool:
        """
        Check if this header satisfies the proof-of-work difficulty.

        Proof-of-work requires the block hash to start with a certain
        number of zero bits, making it computationally expensive to find
        but trivial to verify.

        Returns:
            True if hash meets difficulty requirement
        """
        block_hash = self.calculate_hash()
        required_zeros = '0' * self.difficulty
        satisfies = block_hash.startswith(required_zeros)

        print(f"[BLOCK] PoW check: {block_hash[:16]}... vs {'0' * self.difficulty}")
        print(f"[BLOCK] Difficulty {self.difficulty}: {'✓ SATISFIED' if satisfies else '✗ NOT SATISFIED'}")

        return satisfies

    def is_valid_successor(self, previous_header: 'BlockHeader') -> bool:
        """
        Check if this header is a valid successor to the previous header.

        Validates:
        1. Previous hash matches previous block's hash
        2. Timestamp is after previous block
        3. Height increases correctly (if provided)

        Args:
            previous_header: The previous block header

        Returns:
            True if this header correctly follows the previous one
        """
        print(f"[BLOCK] Validating header succession...")

        # Check previous hash linkage
        expected_previous_hash = previous_header.calculate_hash()
        if self.previous_hash != expected_previous_hash:
            print(f"[BLOCK] ✗ Previous hash mismatch")
            print(f"[BLOCK]   Expected: {expected_previous_hash}")
            print(f"[BLOCK]   Got: {self.previous_hash}")
            return False

        # Check timestamp ordering
        if self.timestamp <= previous_header.timestamp:
            print(f"[BLOCK] ✗ Timestamp not advancing")
            print(f"[BLOCK]   Previous: {previous_header.timestamp}")
            print(f"[BLOCK]   Current: {self.timestamp}")
            return False

        # Check height if provided
        if self.height is not None and previous_header.height is not None:
            if self.height != previous_header.height + 1:
                print(f"[BLOCK] ✗ Height not incremented correctly")
                print(f"[BLOCK]   Previous height: {previous_header.height}")
                print(f"[BLOCK]   Current height: {self.height}")
                return False

        print(f"[BLOCK] ✓ Header is valid successor")
        return True

    def to_dict(self) -> Dict[str, Any]:
        """Convert header to dictionary for serialization."""
        return {
            'previous_hash': self.previous_hash,
            'merkle_root': self.merkle_root,
            'timestamp': self.timestamp,
            'difficulty': self.difficulty,
            'nonce': self.nonce,
            'height': self.height
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BlockHeader':
        """Create header from dictionary."""
        return cls(
            previous_hash=data['previous_hash'],
            merkle_root=data['merkle_root'],
            timestamp=data['timestamp'],
            difficulty=data['difficulty'],
            nonce=data['nonce'],
            height=data.get('height')
        )

    def __str__(self) -> str:
        """Human-readable header summary."""
        hash_preview = self.calculate_hash()[:8]
        return f"BlockHeader(hash={hash_preview}..., height={self.height}, difficulty={self.difficulty})"

    def __repr__(self) -> str:
        return self.__str__()


def create_genesis_header(difficulty: int = 4) -> BlockHeader:
    """
    Create the genesis block header (first block in the chain).

    The genesis block is special because it has no previous block to
    reference. It's the foundation of the entire blockchain.

    Args:
        difficulty: Proof-of-work difficulty for genesis block

    Returns:
        Genesis block header
    """
    print(f"[BLOCK] Creating genesis block header...")

    # Genesis block uses all zeros for previous hash
    genesis_header = BlockHeader(
        previous_hash="0" * 64,
        merkle_root="0" * 64,  # Will be updated with actual merkle root
        timestamp=time.time(),
        difficulty=difficulty,
        nonce=0,
        height=0
    )

    print(f"[BLOCK] ✓ Genesis header created")
    return genesis_header


def mine_header(header: BlockHeader, max_attempts: int = 1000000) -> BlockHeader:
    """
    Mine a block header by finding a nonce that satisfies the difficulty.

    This simulates the proof-of-work mining process where miners try
    different nonces until they find one that makes the block hash
    start with the required number of zeros.

    Args:
        header: Header to mine (nonce will be modified)
        max_attempts: Maximum number of nonces to try

    Returns:
        Mined header with valid nonce, or original if unsuccessful

    Raises:
        RuntimeError: If mining fails after max_attempts
    """
    print(f"[BLOCK] Mining header with difficulty {header.difficulty}...")
    print(f"[BLOCK] Target: {'0' * header.difficulty}{'?' * (64 - header.difficulty)}")

    original_nonce = header.nonce

    for attempt in range(max_attempts):
        header.nonce = original_nonce + attempt

        if header.satisfies_difficulty():
            print(f"[BLOCK] ✓ BLOCK MINED!")
            print(f"[BLOCK] Found nonce: {header.nonce}")
            print(f"[BLOCK] Attempts: {attempt + 1}")
            return header

        # Progress update every 10,000 attempts
        if attempt > 0 and attempt % 10000 == 0:
            current_hash = header.calculate_hash()
            print(f"[BLOCK] Tried {attempt:,} nonces, current: {current_hash[:16]}...")

    # Mining failed
    header.nonce = original_nonce
    raise RuntimeError(f"Failed to mine block after {max_attempts:,} attempts. Try reducing difficulty.")

def estimate_mining_time(difficulty: int, attempts_per_second: int = 100000) -> float:
    """
    Estimate mining time for a given difficulty.

    Args:
        difficulty: Number of leading zeros required
        attempts_per_second: Hash rate estimate

    Returns:
        Estimated time in seconds
    """
    # Each zero bit halves the probability of success
    expected_attempts = 16 ** difficulty  # 16^n for hexadecimal
    estimated_seconds = expected_attempts / attempts_per_second

    print(f"[BLOCK] Difficulty {difficulty} estimate:")
    print(f"[BLOCK]   Expected attempts: {expected_attempts:,}")
    print(f"[BLOCK]   Estimated time: {estimated_seconds:.2f} seconds")

    return estimated_seconds