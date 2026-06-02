"""
Block implementation for the educational blockchain.

A block is a collection of transactions with a header that provides:
- Immutable linkage to previous blocks via hash chaining
- Efficient transaction verification via merkle trees
- Proof-of-work consensus mechanism
- Tamper-evident transaction history
"""

import time
import json
from typing import List, Optional, Dict, Any, Set

from .header import BlockHeader, create_genesis_header, mine_header
from transactions.transaction import Transaction, TxOutput
from crypto.merkle import MerkleTree, create_transaction_merkle_tree, quick_merkle_root


class Block:
    """
    A blockchain block containing transactions and metadata.

    Each block consists of:
    - Header: Metadata including previous hash, merkle root, timestamp, etc.
    - Transactions: List of valid transactions included in this block
    - Block hash: Unique identifier computed from header

    Blocks are linked together through hash references in headers,
    creating an immutable chain of transaction history.
    """

    def __init__(self, transactions: List[Transaction], previous_hash: str,
                 difficulty: int = 4, height: Optional[int] = None,
                 timestamp: Optional[float] = None):
        """
        Create a new block with the given transactions.

        Args:
            transactions: List of transactions to include
            previous_hash: Hash of the previous block
            difficulty: Proof-of-work difficulty
            height: Block height in the chain (optional)
            timestamp: Block creation time (defaults to current time)

        Raises:
            ValueError: If transactions list is empty or invalid
        """
        if not transactions:
            raise ValueError("Block must contain at least one transaction")

        print(f"[BLOCK] Creating block with {len(transactions)} transactions")

        self.transactions = transactions
        self.transaction_merkle_tree = self._build_merkle_tree()
        self.header = self._create_header(
            previous_hash=previous_hash,
            difficulty=difficulty,
            height=height,
            timestamp=timestamp or time.time()
        )

        # Block hash is the hash of the header
        self.block_hash = self.header.calculate_hash()

        print(f"[BLOCK] Block created: {self.block_hash[:8]}...")
        print(f"[BLOCK] Height: {height}, Transactions: {len(transactions)}")

    def _build_merkle_tree(self) -> MerkleTree:
        """Build merkle tree from transactions."""
        print(f"[BLOCK] Building merkle tree for transactions...")

        # Use transaction hashes as merkle tree data
        tx_hashes = [tx.tx_hash for tx in self.transactions]
        merkle_tree = MerkleTree(tx_hashes)

        print(f"[BLOCK] Merkle tree built with root: {merkle_tree.get_root_hash()[:8]}...")

        return merkle_tree

    def _create_header(self, previous_hash: str, difficulty: int,
                      height: Optional[int], timestamp: float) -> BlockHeader:
        """Create block header with merkle root from transactions."""
        merkle_root = self.transaction_merkle_tree.get_root_hash()

        header = BlockHeader(
            previous_hash=previous_hash,
            merkle_root=merkle_root,
            timestamp=timestamp,
            difficulty=difficulty,
            nonce=0,  # Will be set during mining
            height=height
        )

        print(f"[BLOCK] Header created with merkle root: {merkle_root[:8]}...")

        return header

    def get_transaction_inclusion_proof(self, tx_hash: str) -> Optional[List]:
        """
        Get merkle inclusion proof for a transaction.

        This allows efficient verification that a transaction is included
        in this block without downloading all transactions.

        Args:
            tx_hash: Hash of transaction to prove inclusion for

        Returns:
            Merkle proof if transaction is in block, None otherwise
        """
        print(f"[BLOCK] Generating inclusion proof for transaction {tx_hash[:8]}...")

        proof = self.transaction_merkle_tree.get_inclusion_proof(tx_hash)

        if proof:
            print(f"[BLOCK] ✓ Generated proof with {len(proof)} steps")
        else:
            print(f"[BLOCK] ✗ Transaction not found in block")

        return proof

    def verify_transaction_inclusion(self, tx_hash: str, proof: List) -> bool:
        """
        Verify that a transaction is included in this block using a merkle proof.

        Args:
            tx_hash: Transaction hash to verify
            proof: Merkle inclusion proof

        Returns:
            True if transaction is proven to be in this block
        """
        print(f"[BLOCK] Verifying inclusion of transaction {tx_hash[:8]}...")

        return self.transaction_merkle_tree.verify_inclusion_proof(
            tx_hash, proof, self.header.merkle_root
        )

    def validate_transactions(self, utxo_set: Dict[str, TxOutput]) -> bool:
        """
        Validate all transactions in this block.

        Checks that each transaction:
        1. Has valid signatures
        2. References existing UTXOs
        3. Has sufficient input amounts
        4. Doesn't double-spend within the block

        Args:
            utxo_set: Available unspent transaction outputs

        Returns:
            True if all transactions are valid
        """
        print(f"[BLOCK] Validating {len(self.transactions)} transactions...")

        # Track UTXOs spent within this block to detect intra-block double spending
        spent_in_block: Set[str] = set()

        # Create working UTXO set (copy to avoid modifying original)
        working_utxo_set = utxo_set.copy()

        for i, tx in enumerate(self.transactions):
            print(f"[BLOCK] Validating transaction {i+1}/{len(self.transactions)}: {tx.tx_hash[:8]}...")

            # Check for intra-block double spending
            for tx_input in tx.inputs:
                utxo_key = f"{tx_input.previous_tx_hash}:{tx_input.output_index}"

                if utxo_key in spent_in_block:
                    print(f"[BLOCK] ✗ Double spend within block: {utxo_key}")
                    return False

                spent_in_block.add(utxo_key)

            # Validate transaction against current UTXO set
            if not tx.is_valid(working_utxo_set):
                print(f"[BLOCK] ✗ Invalid transaction: {tx.tx_hash[:8]}...")
                return False

            # Update working UTXO set for next transaction
            self._apply_transaction_to_utxo_set(tx, working_utxo_set)

        print(f"[BLOCK] ✓ All transactions valid")
        return True

    def _apply_transaction_to_utxo_set(self, tx: Transaction, utxo_set: Dict[str, TxOutput]):
        """
        Apply a transaction to the UTXO set.

        Removes spent outputs and adds new outputs.

        Args:
            tx: Transaction to apply
            utxo_set: UTXO set to modify
        """
        # Remove spent UTXOs
        for tx_input in tx.inputs:
            utxo_key = f"{tx_input.previous_tx_hash}:{tx_input.output_index}"
            if utxo_key in utxo_set:
                del utxo_set[utxo_key]

        # Add new UTXOs
        for i, tx_output in enumerate(tx.outputs):
            new_utxo_key = f"{tx.tx_hash}:{i}"
            utxo_set[new_utxo_key] = tx_output

    def calculate_total_fees(self, utxo_set: Dict[str, TxOutput]) -> int:
        """
        Calculate total transaction fees in this block.

        Fees are the difference between total inputs and total outputs
        across all transactions. Miners collect these as rewards.

        Args:
            utxo_set: UTXO set to calculate input values

        Returns:
            Total fees in the block
        """
        print(f"[BLOCK] Calculating total fees...")

        total_fees = 0

        for tx in self.transactions:
            try:
                fee = tx.calculate_fee(utxo_set)
                total_fees += fee
            except Exception as e:
                print(f"[BLOCK] Warning: Could not calculate fee for {tx.tx_hash[:8]}...: {e}")

        print(f"[BLOCK] Total fees: {total_fees}")
        return total_fees

    def mine(self, max_attempts: int = 1000000) -> bool:
        """
        Mine this block by finding a nonce that satisfies the proof-of-work.

        Updates the block's header with a valid nonce and recalculates
        the block hash. This is the computationally expensive operation
        that secures the blockchain.

        Args:
            max_attempts: Maximum mining attempts before giving up

        Returns:
            True if mining was successful

        Raises:
            RuntimeError: If mining fails after max_attempts
        """
        print(f"[BLOCK] Mining block with difficulty {self.header.difficulty}...")

        try:
            # Mine the header (finds valid nonce)
            mined_header = mine_header(self.header, max_attempts)

            # Update block with mined header
            self.header = mined_header
            self.block_hash = self.header.calculate_hash()

            print(f"[BLOCK] ✓ Block successfully mined!")
            print(f"[BLOCK] Block hash: {self.block_hash}")
            print(f"[BLOCK] Nonce: {self.header.nonce}")

            return True

        except RuntimeError as e:
            print(f"[BLOCK] ✗ Mining failed: {e}")
            return False

    def is_valid(self, previous_block: Optional['Block'], utxo_set: Dict[str, TxOutput]) -> bool:
        """
        Perform complete block validation.

        Validates:
        1. Block header structure and proof-of-work
        2. Header linkage to previous block
        3. Merkle root matches transactions
        4. All transactions are valid
        5. No double-spending within block

        Args:
            previous_block: Previous block in the chain (None for genesis)
            utxo_set: Available UTXOs for transaction validation

        Returns:
            True if block is completely valid
        """
        print(f"[BLOCK] Validating block {self.block_hash[:8]}...")

        # Validate proof-of-work
        if not self.header.satisfies_difficulty():
            print(f"[BLOCK] ✗ Proof-of-work not satisfied")
            return False

        # Validate header linkage (except for genesis block)
        if previous_block is not None:
            if not self.header.is_valid_successor(previous_block.header):
                print(f"[BLOCK] ✗ Invalid header succession")
                return False

        # Validate merkle root
        calculated_merkle_root = quick_merkle_root([tx.tx_hash for tx in self.transactions])
        if self.header.merkle_root != calculated_merkle_root:
            print(f"[BLOCK] ✗ Merkle root mismatch")
            print(f"[BLOCK]   Header: {self.header.merkle_root}")
            print(f"[BLOCK]   Calculated: {calculated_merkle_root}")
            return False

        # Validate all transactions
        if not self.validate_transactions(utxo_set):
            print(f"[BLOCK] ✗ Transaction validation failed")
            return False

        print(f"[BLOCK] ✓ Block {self.block_hash[:8]}... is VALID")
        return True

    def get_block_info(self) -> Dict[str, Any]:
        """Get detailed information about this block."""
        total_tx_amount = sum(
            sum(output.amount for output in tx.outputs)
            for tx in self.transactions
        )

        merkle_info = self.transaction_merkle_tree.get_tree_info()

        return {
            'block_hash': self.block_hash,
            'height': self.header.height,
            'timestamp': self.header.timestamp,
            'difficulty': self.header.difficulty,
            'nonce': self.header.nonce,
            'previous_hash': self.header.previous_hash,
            'merkle_root': self.header.merkle_root,
            'transaction_count': len(self.transactions),
            'total_transaction_amount': total_tx_amount,
            'merkle_tree_height': merkle_info['height'],
            'merkle_tree_nodes': merkle_info['total_nodes']
        }

    def to_dict(self) -> Dict[str, Any]:
        """Convert block to dictionary for serialization."""
        return {
            'header': self.header.to_dict(),
            'transactions': [tx.to_dict() for tx in self.transactions],
            'block_hash': self.block_hash
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Block':
        """Create block from dictionary."""
        header_data = data['header']
        tx_data = data['transactions']

        # Reconstruct transactions
        transactions = [Transaction.from_dict(tx_dict) for tx_dict in tx_data]

        # Create block with reconstructed data
        block = cls.__new__(cls)  # Create instance without calling __init__

        block.transactions = transactions
        block.transaction_merkle_tree = block._build_merkle_tree()
        block.header = BlockHeader.from_dict(header_data)
        block.block_hash = data['block_hash']

        # Verify hash matches
        calculated_hash = block.header.calculate_hash()
        if calculated_hash != block.block_hash:
            raise ValueError("Block hash mismatch during deserialization")

        return block

    def __str__(self) -> str:
        """Human-readable block summary."""
        return (f"Block(hash={self.block_hash[:8]}..., height={self.header.height}, "
                f"txs={len(self.transactions)}, difficulty={self.header.difficulty})")

    def __repr__(self) -> str:
        return self.__str__()


def create_genesis_block(initial_utxos: List[TxOutput], difficulty: int = 4) -> Block:
    """
    Create the genesis block (first block in the blockchain).

    The genesis block is special because:
    1. It has no previous block to reference
    2. It creates the initial UTXO distribution
    3. It establishes the blockchain's foundation

    Args:
        initial_utxos: Initial coin distribution
        difficulty: Proof-of-work difficulty

    Returns:
        Genesis block ready to be mined
    """
    print(f"[BLOCK] Creating genesis block with {len(initial_utxos)} initial UTXOs...")

    # Create a special genesis transaction that creates initial UTXOs
    from transactions.transaction import TxInput

    # Genesis transaction has no real inputs (coins created from nothing)
    genesis_inputs = [TxInput(
        previous_tx_hash="0" * 64,  # No previous transaction
        output_index=0,
        signature=b"genesis",  # Special genesis signature
        public_key_hex="0" * 128  # No real public key needed
    )]

    # Import here to avoid circular dependency
    from transactions.transaction import Transaction

    genesis_tx = Transaction(
        inputs=genesis_inputs,
        outputs=initial_utxos,
        timestamp=time.time()
    )

    print(f"[BLOCK] Genesis transaction created: {genesis_tx.tx_hash[:8]}...")

    # Create genesis block
    genesis_block = Block(
        transactions=[genesis_tx],
        previous_hash="0" * 64,  # No previous block
        difficulty=difficulty,
        height=0,
        timestamp=genesis_tx.timestamp
    )

    print(f"[BLOCK] ✓ Genesis block created: {genesis_block.block_hash[:8]}...")

    return genesis_block


def create_block_from_mempool(mempool, previous_block: Block, max_transactions: int = 10,
                             utxo_set: Optional[Dict[str, TxOutput]] = None) -> Block:
    """
    Create a new block by selecting transactions from the mempool.

    Simulates how miners create blocks by:
    1. Selecting high-fee transactions from mempool
    2. Validating selected transactions
    3. Creating block with proper header linkage

    Args:
        mempool: Mempool containing pending transactions
        previous_block: Previous block in the chain
        max_transactions: Maximum transactions to include
        utxo_set: Current UTXO set for validation

    Returns:
        New block ready to be mined

    Raises:
        ValueError: If no valid transactions available
    """
    print(f"[BLOCK] Creating block from mempool...")
    print(f"[BLOCK] Previous block: {previous_block.block_hash[:8]}...")

    # Select transactions from mempool (miners typically choose high-fee transactions)
    if utxo_set:
        selected_transactions = mempool.get_transactions_by_fee(utxo_set, max_transactions)
    else:
        # Fall back to age-based selection if no UTXO set provided
        selected_transactions = mempool.get_transactions_by_age(max_transactions)

    if not selected_transactions:
        raise ValueError("No valid transactions available in mempool")

    print(f"[BLOCK] Selected {len(selected_transactions)} transactions")

    # Create block
    new_height = (previous_block.header.height or 0) + 1
    block = Block(
        transactions=selected_transactions,
        previous_hash=previous_block.block_hash,
        difficulty=previous_block.header.difficulty,  # Keep same difficulty for now
        height=new_height
    )

    print(f"[BLOCK] Block created at height {new_height}")

    return block