"""
Complete blockchain implementation for the educational blockchain.

This module implements the full blockchain data structure that manages:
- Chain storage and block ordering
- UTXO set tracking across blocks
- Chain validation and consensus rules
- Blockchain reorganization and fork handling
- Longest chain rule implementation
"""

from .chain import Blockchain
from .utxo import UTXOSet
from .consensus import ConsensusRules

__all__ = ['Blockchain', 'UTXOSet', 'ConsensusRules']