"""
Mining module for the educational blockchain.

This module implements advanced mining functionality including:
- Coinbase transactions for mining rewards
- Difficulty adjustment algorithms
- Multi-miner competition simulation
- Mining performance optimization
- Educational mining demonstrations
"""

from mining.coinbase import CoinbaseTransaction, create_coinbase_transaction
from mining.difficulty import DifficultyAdjuster
from mining.miner import Miner, MiningPool
from mining.rewards import BlockReward, calculate_block_reward

__all__ = [
    'CoinbaseTransaction',
    'create_coinbase_transaction',
    'DifficultyAdjuster',
    'Miner',
    'MiningPool',
    'BlockReward',
    'calculate_block_reward'
]