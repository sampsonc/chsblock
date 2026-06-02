"""
Block structure for the educational blockchain.

This module implements blockchain blocks that group transactions together:
- Block headers with metadata and proof-of-work
- Transaction inclusion and merkle tree verification
- Block validation and chain linkage
- Immutable chain history through hash linking
"""

from .header import BlockHeader
from .block import Block

__all__ = ['BlockHeader', 'Block']