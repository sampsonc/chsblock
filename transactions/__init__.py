"""
Transaction system for the educational blockchain.

This module implements the core transaction structure and validation
logic, demonstrating how blockchain transfers work:
- Transaction inputs and outputs (UTXO model)
- Digital signature validation
- Balance checking
- Transaction mempool management
"""

from .transaction import Transaction, TxInput, TxOutput
from .mempool import Mempool

__all__ = ['Transaction', 'TxInput', 'TxOutput', 'Mempool']