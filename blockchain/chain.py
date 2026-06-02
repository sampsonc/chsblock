"""
Complete blockchain implementation for the educational blockchain.

This is the main blockchain class that manages the entire chain state:
- Block storage and ordering
- UTXO set management
- Chain validation and consensus
- Fork handling and reorganization
- Blockchain querying and statistics

This demonstrates how all previous components work together to create
a complete, functional blockchain system.
"""

import time
from typing import List, Optional, Dict, Tuple, Set
import json

from blocks.block import Block, create_genesis_block
from transactions.transaction import Transaction, TxOutput
from transactions.mempool import Mempool
from blockchain.utxo import UTXOSet, create_utxo_set_from_genesis
from blockchain.consensus import ConsensusRules, ChainStats


class BlockchainError(Exception):
    """Base exception for blockchain errors."""
    pass


class InvalidBlockError(BlockchainError):
    """Raised when an invalid block is added to the chain."""
    pass


class InvalidTransactionError(BlockchainError):
    """Raised when an invalid transaction is processed."""
    pass


class Blockchain:
    """
    Complete blockchain implementation.

    Manages the full blockchain state including:
    - Chain of blocks with proper validation
    - UTXO set for efficient transaction validation
    - Consensus rules and fork handling
    - Integration with mempool for new transactions
    """

    def __init__(self, consensus_rules: Optional[ConsensusRules] = None):
        """
        Initialize blockchain.

        Args:
            consensus_rules: Consensus rules to use (default if None)
        """
        # Blockchain state
        self.blocks: List[Block] = []
        self.utxo_set = UTXOSet()
        self.consensus = consensus_rules or ConsensusRules()

        # Chain metadata
        self.genesis_hash: Optional[str] = None
        self.best_block_hash: Optional[str] = None
        self.height = -1  # -1 means no blocks yet

        # Block index for fast lookup
        self.block_index: Dict[str, Block] = {}  # block_hash -> Block
        self.height_index: Dict[int, str] = {}   # height -> block_hash

        print(f"[BLOCKCHAIN] Initialized empty blockchain")

    def create_genesis_block(self, initial_utxos: List[TxOutput],
                           difficulty: int = 4) -> Block:
        """
        Create and add genesis block to the blockchain.

        Args:
            initial_utxos: Initial coin distribution
            difficulty: Mining difficulty for genesis

        Returns:
            Genesis block

        Raises:
            BlockchainError: If genesis block already exists
        """
        if self.blocks:
            raise BlockchainError("Genesis block already exists")

        print(f"[BLOCKCHAIN] Creating genesis block with {len(initial_utxos)} initial UTXOs...")

        # Create genesis block
        genesis_block = create_genesis_block(initial_utxos, difficulty)

        # Mine the genesis block
        print(f"[BLOCKCHAIN] Mining genesis block...")
        success = genesis_block.mine(max_attempts=1000000)

        if not success:
            raise BlockchainError("Failed to mine genesis block")

        # Add to blockchain
        self._add_block_to_chain(genesis_block, is_genesis=True)

        print(f"[BLOCKCHAIN] ✓ Genesis block created and added: {genesis_block.block_hash[:8]}...")
        return genesis_block

    def add_block(self, block: Block) -> bool:
        """
        Add a new block to the blockchain.

        Validates the block and updates the blockchain state if valid.

        Args:
            block: Block to add

        Returns:
            True if block was added successfully

        Raises:
            InvalidBlockError: If block is invalid
        """
        print(f"[BLOCKCHAIN] Adding block {block.block_hash[:8]}... (height {block.header.height})")

        # Get previous block for validation
        if block.header.height == 0:
            # Genesis block
            if self.blocks:
                raise InvalidBlockError("Genesis block already exists")
            previous_block = None
        else:
            # Regular block
            if not self.blocks:
                raise InvalidBlockError("Cannot add non-genesis block to empty chain")

            if block.header.height != self.height + 1:
                raise InvalidBlockError(f"Invalid block height: {block.header.height}, expected {self.height + 1}")

            previous_block = self.blocks[-1]

        # Validate block
        if not self._validate_block(block, previous_block):
            raise InvalidBlockError("Block validation failed")

        # Add to chain
        self._add_block_to_chain(block)

        print(f"[BLOCKCHAIN] ✓ Block added: {block.block_hash[:8]}... at height {block.header.height}")
        return True

    def _validate_block(self, block: Block, previous_block: Optional[Block]) -> bool:
        """
        Validate a block against the current blockchain state.

        Args:
            block: Block to validate
            previous_block: Previous block in chain

        Returns:
            True if block is valid
        """
        print(f"[BLOCKCHAIN] Validating block {block.block_hash[:8]}...")

        # 1. Validate against consensus rules
        if not self.consensus.validate_block_rules(block, previous_block):
            print(f"[BLOCKCHAIN] ✗ Block violates consensus rules")
            return False

        # 2. Validate against current UTXO set
        if not block.is_valid(previous_block, self.utxo_set.utxos):
            print(f"[BLOCKCHAIN] ✗ Block validation failed against UTXO set")
            return False

        print(f"[BLOCKCHAIN] ✓ Block validation passed")
        return True

    def _add_block_to_chain(self, block: Block, is_genesis: bool = False) -> None:
        """
        Add block to chain and update all indices.

        Args:
            block: Block to add
            is_genesis: Whether this is the genesis block
        """
        # Add to main chain
        self.blocks.append(block)

        # Update indices
        self.block_index[block.block_hash] = block
        self.height_index[block.header.height] = block.block_hash

        # Update chain metadata
        self.height = block.header.height
        self.best_block_hash = block.block_hash

        if is_genesis:
            self.genesis_hash = block.block_hash
            # Initialize UTXO set from genesis transaction
            genesis_tx = block.transactions[0]
            self.utxo_set = create_utxo_set_from_genesis(genesis_tx)
        else:
            # Apply block transactions to UTXO set
            for transaction in block.transactions:
                self.utxo_set.apply_transaction(transaction)

        print(f"[BLOCKCHAIN] Chain updated: height={self.height}, UTXOs={len(self.utxo_set)}")

    def get_block(self, block_hash: str) -> Optional[Block]:
        """
        Get block by hash.

        Args:
            block_hash: Hash of block to retrieve

        Returns:
            Block if found, None otherwise
        """
        return self.block_index.get(block_hash)

    def get_block_by_height(self, height: int) -> Optional[Block]:
        """
        Get block by height.

        Args:
            height: Height of block to retrieve

        Returns:
            Block if found, None otherwise
        """
        block_hash = self.height_index.get(height)
        if block_hash:
            return self.block_index[block_hash]
        return None

    def get_best_block(self) -> Optional[Block]:
        """Get the current best (tip) block."""
        if self.best_block_hash:
            return self.block_index[self.best_block_hash]
        return None

    def get_genesis_block(self) -> Optional[Block]:
        """Get the genesis block."""
        if self.genesis_hash:
            return self.block_index[self.genesis_hash]
        return None

    def has_block(self, block_hash: str) -> bool:
        """Check if blockchain contains a block."""
        return block_hash in self.block_index

    def validate_transaction(self, transaction: Transaction) -> bool:
        """
        Validate a transaction against current blockchain state.

        Args:
            transaction: Transaction to validate

        Returns:
            True if transaction is valid
        """
        print(f"[BLOCKCHAIN] Validating transaction {transaction.tx_hash[:8]}...")

        # Use UTXO set for validation
        if not self.utxo_set.validate_transaction(transaction):
            print(f"[BLOCKCHAIN] ✗ Transaction failed UTXO validation")
            return False

        # Additional validation using transaction's built-in validation
        if not transaction.is_valid(self.utxo_set.utxos):
            print(f"[BLOCKCHAIN] ✗ Transaction failed built-in validation")
            return False

        print(f"[BLOCKCHAIN] ✓ Transaction is valid")
        return True

    def get_balance(self, address: str) -> int:
        """
        Get balance for an address.

        Args:
            address: Address to check balance for

        Returns:
            Balance in smallest units
        """
        return self.utxo_set.get_balance(address)

    def get_utxos_for_address(self, address: str) -> List[Tuple[str, TxOutput]]:
        """
        Get all UTXOs for an address.

        Args:
            address: Address to get UTXOs for

        Returns:
            List of (utxo_key, utxo) tuples
        """
        return self.utxo_set.get_utxos_for_address(address)

    def create_block_from_mempool(self, mempool: Mempool, max_transactions: int = 10) -> Block:
        """
        Create a new block from mempool transactions.

        Args:
            mempool: Mempool containing pending transactions
            max_transactions: Maximum transactions to include

        Returns:
            New block ready for mining

        Raises:
            BlockchainError: If no valid transactions or chain is empty
        """
        if not self.blocks:
            raise BlockchainError("Cannot create block on empty blockchain")

        print(f"[BLOCKCHAIN] Creating block from mempool...")

        # Get best block as previous
        previous_block = self.get_best_block()

        # Select transactions from mempool
        selected_transactions = mempool.get_transactions_by_fee(
            self.utxo_set.utxos, max_transactions
        )

        if not selected_transactions:
            raise BlockchainError("No valid transactions in mempool")

        # Calculate next difficulty
        next_difficulty = self.consensus.calculate_next_difficulty(self.blocks[-10:])

        # Create block
        new_block = Block(
            transactions=selected_transactions,
            previous_hash=previous_block.block_hash,
            difficulty=next_difficulty,
            height=self.height + 1
        )

        print(f"[BLOCKCHAIN] Block created with {len(selected_transactions)} transactions, difficulty {next_difficulty}")

        return new_block

    def mine_block_from_mempool(self, mempool: Mempool, max_transactions: int = 10,
                               max_mining_time: int = 300) -> Optional[Block]:
        """
        Create and mine a block from mempool.

        Args:
            mempool: Mempool containing transactions
            max_transactions: Maximum transactions to include
            max_mining_time: Maximum time to spend mining (seconds)

        Returns:
            Mined block if successful, None if mining failed
        """
        try:
            # Create block
            block = self.create_block_from_mempool(mempool, max_transactions)

            # Mine block
            print(f"[BLOCKCHAIN] Mining block (max time: {max_mining_time}s)...")
            start_time = time.time()

            max_attempts = max_mining_time * 10000  # Rough estimate
            success = block.mine(max_attempts=max_attempts)

            mining_time = time.time() - start_time
            print(f"[BLOCKCHAIN] Mining completed in {mining_time:.2f}s")

            if success:
                # Add to blockchain
                self.add_block(block)

                # Remove mined transactions from mempool
                for transaction in block.transactions:
                    mempool.remove_transaction(transaction.tx_hash)

                return block
            else:
                print(f"[BLOCKCHAIN] ✗ Mining failed after {max_mining_time}s")
                return None

        except Exception as e:
            print(f"[BLOCKCHAIN] ✗ Error mining block: {e}")
            return None

    def get_chain_stats(self) -> ChainStats:
        """Get statistics about the blockchain."""
        return self.consensus.get_chain_stats(self.blocks)

    def get_blockchain_info(self) -> Dict[str, any]:
        """
        Get comprehensive blockchain information.

        Returns:
            Dictionary with blockchain statistics
        """
        if not self.blocks:
            return {
                'height': -1,
                'best_block_hash': None,
                'genesis_hash': None,
                'total_transactions': 0,
                'total_utxos': 0,
                'total_supply': 0,
                'average_block_time': 0,
                'current_difficulty': 0
            }

        stats = self.get_chain_stats()
        utxo_stats = self.utxo_set.get_statistics()

        # Calculate average block time
        if len(self.blocks) > 1:
            time_diff = self.blocks[-1].header.timestamp - self.blocks[0].header.timestamp
            average_block_time = time_diff / (len(self.blocks) - 1)
        else:
            average_block_time = 0

        return {
            'height': self.height,
            'best_block_hash': self.best_block_hash,
            'genesis_hash': self.genesis_hash,
            'total_transactions': stats.total_transactions,
            'total_utxos': utxo_stats['total_utxos'],
            'total_supply': utxo_stats['total_value'],
            'unique_addresses': utxo_stats['unique_addresses'],
            'average_block_time': average_block_time,
            'current_difficulty': self.blocks[-1].header.difficulty if self.blocks else 0,
            'chain_creation_time': stats.creation_time,
            'last_block_time': stats.last_block_time
        }

    def export_chain(self) -> Dict[str, any]:
        """
        Export entire blockchain for serialization.

        Returns:
            Dictionary representation of blockchain
        """
        return {
            'blocks': [block.to_dict() for block in self.blocks],
            'utxo_set': self.utxo_set.to_dict(),
            'metadata': {
                'height': self.height,
                'genesis_hash': self.genesis_hash,
                'best_block_hash': self.best_block_hash
            }
        }

    @classmethod
    def import_chain(cls, data: Dict[str, any],
                    consensus_rules: Optional[ConsensusRules] = None) -> 'Blockchain':
        """
        Import blockchain from serialized data.

        Args:
            data: Serialized blockchain data
            consensus_rules: Consensus rules to use

        Returns:
            Reconstructed blockchain

        Raises:
            BlockchainError: If import fails
        """
        blockchain = cls(consensus_rules)

        try:
            # Import blocks
            for block_data in data['blocks']:
                block = Block.from_dict(block_data)
                blockchain.blocks.append(block)
                blockchain.block_index[block.block_hash] = block
                blockchain.height_index[block.header.height] = block.block_hash

            # Import UTXO set
            blockchain.utxo_set = UTXOSet.from_dict(data['utxo_set'])

            # Import metadata
            metadata = data['metadata']
            blockchain.height = metadata['height']
            blockchain.genesis_hash = metadata['genesis_hash']
            blockchain.best_block_hash = metadata['best_block_hash']

            print(f"[BLOCKCHAIN] Imported chain with {len(blockchain.blocks)} blocks")

            return blockchain

        except Exception as e:
            raise BlockchainError(f"Failed to import blockchain: {e}")

    def validate_entire_chain(self) -> bool:
        """
        Validate the entire blockchain.

        Returns:
            True if entire chain is valid
        """
        print(f"[BLOCKCHAIN] Validating entire chain ({len(self.blocks)} blocks)...")

        if not self.blocks:
            print(f"[BLOCKCHAIN] ✓ Empty chain is valid")
            return True

        # Validate using consensus rules
        if not self.consensus.validate_chain_rules(self.blocks, self.utxo_set):
            print(f"[BLOCKCHAIN] ✗ Chain validation failed")
            return False

        print(f"[BLOCKCHAIN] ✓ Entire chain is valid")
        return True

    def __len__(self) -> int:
        """Return number of blocks in chain."""
        return len(self.blocks)

    def __contains__(self, block_hash: str) -> bool:
        """Check if chain contains a block."""
        return block_hash in self.block_index

    def __getitem__(self, index: int) -> Block:
        """Get block by index."""
        return self.blocks[index]

    def __iter__(self):
        """Iterate over blocks."""
        return iter(self.blocks)

    def __str__(self) -> str:
        """Human-readable blockchain summary."""
        return (f"Blockchain(height={self.height}, blocks={len(self.blocks)}, "
                f"UTXOs={len(self.utxo_set)}, supply={self.utxo_set.get_total_supply()})")

    def __repr__(self) -> str:
        return self.__str__()