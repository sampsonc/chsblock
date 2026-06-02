"""
Blockchain state management for CLI operations.

Handles loading, saving, and querying blockchain state from persistent storage.
"""

import os
import json
import pickle
from typing import Optional, Dict, List
from pathlib import Path

from blockchain.chain import Blockchain
from transactions.mempool import Mempool
from mining.miner import Miner, MiningPool


class BlockchainState:
    """Manages blockchain state persistence for CLI operations."""

    def __init__(self, data_dir: str):
        """
        Initialize blockchain state manager.

        Args:
            data_dir: Directory for storing blockchain data
        """
        self.data_dir = Path(data_dir)
        self.blockchain_file = self.data_dir / 'blockchain.pkl'
        self.mempool_file = self.data_dir / 'mempool.pkl'
        self.miners_file = self.data_dir / 'miners.json'
        self.config_file = self.data_dir / 'config.json'

        # Runtime state
        self._blockchain: Optional[Blockchain] = None
        self._mempool: Optional[Mempool] = None
        self._miners: List[Miner] = []
        self._mining_pool: Optional[MiningPool] = None

    def blockchain_exists(self) -> bool:
        """Check if blockchain exists."""
        return self.blockchain_file.exists()

    def load_blockchain(self) -> Blockchain:
        """Load blockchain from storage or create new one."""
        if self._blockchain is not None:
            return self._blockchain

        if self.blockchain_file.exists():
            try:
                with open(self.blockchain_file, 'rb') as f:
                    self._blockchain = pickle.load(f)
                print(f"📦 Loaded blockchain with {len(self._blockchain.blocks)} blocks")
            except Exception as e:
                print(f"⚠️  Error loading blockchain: {e}")
                print("🆕 Creating new blockchain...")
                self._blockchain = Blockchain()
        else:
            self._blockchain = Blockchain()

        return self._blockchain

    def save_blockchain(self):
        """Save blockchain to storage."""
        if self._blockchain is None:
            return

        try:
            # Ensure directory exists
            self.data_dir.mkdir(parents=True, exist_ok=True)

            with open(self.blockchain_file, 'wb') as f:
                pickle.dump(self._blockchain, f)
            print(f"💾 Saved blockchain with {len(self._blockchain.blocks)} blocks")
        except Exception as e:
            print(f"❌ Error saving blockchain: {e}")

    def load_mempool(self) -> Mempool:
        """Load mempool from storage or create new one."""
        if self._mempool is not None:
            return self._mempool

        if self.mempool_file.exists():
            try:
                with open(self.mempool_file, 'rb') as f:
                    self._mempool = pickle.load(f)
                print(f"📦 Loaded mempool with {len(self._mempool.transactions)} transactions")
            except Exception as e:
                print(f"⚠️  Error loading mempool: {e}")
                print("🆕 Creating new mempool...")
                self._mempool = Mempool()
        else:
            self._mempool = Mempool()

        return self._mempool

    def save_mempool(self):
        """Save mempool to storage."""
        if self._mempool is None:
            return

        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            with open(self.mempool_file, 'wb') as f:
                pickle.dump(self._mempool, f)
            print(f"💾 Saved mempool with {len(self._mempool.transactions)} transactions")
        except Exception as e:
            print(f"❌ Error saving mempool: {e}")

    def load_config(self) -> Dict:
        """Load configuration from storage."""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            except Exception:
                pass

        # Default configuration
        return {
            'mining_active': False,
            'auto_mine': False,
            'default_difficulty': 2,
            'verbose_logging': True
        }

    def save_config(self, config: Dict):
        """Save configuration to storage."""
        try:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
        except Exception as e:
            print(f"❌ Error saving config: {e}")

    def get_status(self) -> Dict:
        """Get comprehensive blockchain status."""
        blockchain = self.load_blockchain()
        mempool = self.load_mempool()
        config = self.load_config()

        # Calculate statistics
        total_transactions = sum(len(block.transactions) for block in blockchain.blocks)
        current_difficulty = blockchain.blocks[-1].header.difficulty if blockchain.blocks else 1

        return {
            'height': blockchain.height,
            'total_blocks': len(blockchain.blocks),
            'total_transactions': total_transactions,
            'mempool_transactions': len(mempool.transactions),
            'mining_active': config.get('mining_active', False),
            'utxo_count': len(blockchain.utxo_set.utxos),
            'total_supply': sum(utxo.amount for utxo in blockchain.utxo_set.utxos.values()),
            'current_difficulty': current_difficulty,
            'latest_block_hash': blockchain.blocks[-1].block_hash[:16] + '...' if blockchain.blocks else None
        }

    def create_genesis_if_needed(self, initial_wallets: List[tuple]) -> bool:
        """
        Create genesis block if blockchain is empty.

        Args:
            initial_wallets: List of (name, address, amount) tuples

        Returns:
            True if genesis was created
        """
        blockchain = self.load_blockchain()

        if blockchain.blocks:
            return False  # Genesis already exists

        from transactions.transaction import TxOutput

        # Create initial UTXOs
        initial_utxos = [
            TxOutput(amount, address) for _, address, amount in initial_wallets
        ]

        if initial_utxos:
            print(f"🌱 Creating genesis block with {len(initial_utxos)} initial allocations...")
            genesis_block = blockchain.create_genesis_block(initial_utxos, difficulty=1)
            self.save_blockchain()
            print("✅ Genesis block created!")
            return True

        return False

    def reset(self):
        """Reset all blockchain state."""
        files_to_remove = [
            self.blockchain_file,
            self.mempool_file,
            self.miners_file,
            self.config_file
        ]

        for file_path in files_to_remove:
            if file_path.exists():
                file_path.unlink()

        # Clear runtime state
        self._blockchain = None
        self._mempool = None
        self._miners = []
        self._mining_pool = None

        print("🧹 Blockchain state reset!")


class CLIError(Exception):
    """Base exception for CLI errors."""
    pass


class BlockchainNotFoundError(CLIError):
    """Raised when blockchain is not found."""
    pass


class WalletNotFoundError(CLIError):
    """Raised when wallet is not found."""
    pass