"""
Mining reward calculation utilities.

Provides functions for calculating mining rewards including:
- Base block rewards with halving
- Transaction fee collection
- Reward distribution among pool members
"""

from typing import List
from transactions.transaction import Transaction
from blockchain.utxo import UTXOSet


def calculate_block_reward(block_height: int, initial_reward: int = 50,
                          halving_interval: int = 210000) -> int:
    """
    Calculate base mining reward for given block height.

    Implements Bitcoin-style reward halving:
    - Starts at initial_reward
    - Halves every halving_interval blocks
    - Minimum reward of 1 coin

    Args:
        block_height: Height of block being mined
        initial_reward: Initial reward amount
        halving_interval: Blocks between reward halvings

    Returns:
        Base reward amount for this block height
    """
    # Calculate number of halvings
    halvings = block_height // halving_interval

    # Calculate current reward (halve for each interval)
    current_reward = initial_reward // (2 ** halvings)

    # Minimum reward of 1 coin
    current_reward = max(current_reward, 1)

    return current_reward


def calculate_total_fees(transactions: List[Transaction], utxo_set: UTXOSet) -> int:
    """
    Calculate total transaction fees for a list of transactions.

    Args:
        transactions: List of transactions (excluding coinbase)
        utxo_set: UTXO set for fee calculation

    Returns:
        Total fees in coins
    """
    total_fees = 0

    for transaction in transactions:
        # Skip coinbase transactions (they don't pay fees)
        if hasattr(transaction, 'is_coinbase') and transaction.is_coinbase():
            continue

        try:
            fee = transaction.calculate_fee(utxo_set)
            total_fees += fee
        except Exception:
            # Invalid transaction - skip
            continue

    return total_fees


class BlockReward:
    """Represents complete block reward information."""

    def __init__(self, block_height: int, base_reward: int,
                 transaction_fees: int):
        """
        Initialize block reward.

        Args:
            block_height: Height of the block
            base_reward: Base mining reward
            transaction_fees: Total transaction fees
        """
        self.block_height = block_height
        self.base_reward = base_reward
        self.transaction_fees = transaction_fees
        self.total_reward = base_reward + transaction_fees

    def __str__(self) -> str:
        return (f"Block {self.block_height} reward: "
                f"{self.total_reward} coins "
                f"({self.base_reward} base + {self.transaction_fees} fees)")

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        return {
            'block_height': self.block_height,
            'base_reward': self.base_reward,
            'transaction_fees': self.transaction_fees,
            'total_reward': self.total_reward
        }