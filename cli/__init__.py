"""
Command-line interface for the educational blockchain.

This module provides a comprehensive CLI for interacting with the blockchain:
- Wallet management (create, balance, send, receive)
- Mining operations (start, stop, status)
- Blockchain exploration (blocks, transactions, statistics)
- Educational tools and demonstrations
- Network simulation features
"""

from cli.main import cli
from cli.wallet import WalletManager
from cli.explorer import BlockchainExplorer
from cli.mining import MiningController

__all__ = [
    'cli',
    'WalletManager',
    'BlockchainExplorer',
    'MiningController'
]