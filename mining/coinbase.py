"""
Coinbase transaction implementation for mining rewards.

Coinbase transactions are special transactions that:
1. Create new coins as mining rewards (no inputs)
2. Include block height for uniqueness
3. Allow custom messages from miners
4. Distribute mining rewards to miner addresses

These are the only transactions that can create new coins in the system.
"""

import time
from typing import List, Optional
from dataclasses import dataclass

from transactions.transaction import Transaction, TxInput, TxOutput
from crypto.hashing import hash_sha256


@dataclass
class BlockReward:
    """Represents mining reward structure."""
    base_reward: int          # Base mining reward amount
    transaction_fees: int     # Sum of fees from transactions in block
    total_reward: int         # Total reward (base + fees)


class CoinbaseTransaction(Transaction):
    """
    Special transaction that creates new coins as mining rewards.

    Coinbase transactions are unique because:
    - They have no inputs (create money from nothing)
    - They include block height for uniqueness
    - They can include arbitrary messages
    - They distribute mining rewards
    """

    def __init__(self, block_height: int, reward_outputs: List[TxOutput],
                 miner_message: str = "", timestamp: Optional[float] = None):
        """
        Create coinbase transaction.

        Args:
            block_height: Height of block being mined (ensures uniqueness)
            reward_outputs: Where mining rewards go
            miner_message: Optional message from miner
            timestamp: Transaction timestamp (current time if None)
        """
        # Coinbase transactions have no inputs (create money from nothing)
        inputs = []

        # Use provided timestamp or current time
        if timestamp is None:
            timestamp = time.time()

        # Store coinbase-specific data
        self.block_height = block_height
        self.miner_message = miner_message

        # Initialize as normal transaction but with no inputs
        super().__init__(inputs, reward_outputs, timestamp)

        # Recalculate hash including coinbase data
        self.tx_hash = self._calculate_coinbase_hash()

        print(f"[MINING] Created coinbase transaction for block {block_height}")
        print(f"[MINING]   Total reward: {sum(output.amount for output in reward_outputs)} coins")
        print(f"[MINING]   Miner message: '{miner_message}'")
        if len(reward_outputs) > 1:
            print(f"[MINING]   Reward split among {len(reward_outputs)} recipients")

    def _calculate_coinbase_hash(self) -> str:
        """
        Calculate hash for coinbase transaction.

        Includes block height and miner message to ensure uniqueness.
        """
        # Build coinbase-specific hash data
        hash_data = f"coinbase:{self.block_height}:{self.miner_message}:"

        # Add outputs data
        for output in self.outputs:
            hash_data += f"{output.amount}:{output.recipient_address}:"

        # Add timestamp
        hash_data += str(self.timestamp)

        # Hash the complete data
        hash_bytes = hash_sha256(hash_data.encode())
        return hash_bytes.hex()

    def is_coinbase(self) -> bool:
        """Check if transaction is coinbase."""
        return True

    def validate_coinbase(self, expected_block_height: int, expected_reward: int) -> bool:
        """
        Validate coinbase transaction.

        Args:
            expected_block_height: Block height this coinbase should be for
            expected_reward: Expected total reward amount

        Returns:
            True if coinbase is valid
        """
        print(f"[MINING] Validating coinbase transaction...")

        # Check block height matches
        if self.block_height != expected_block_height:
            print(f"[MINING] ✗ Block height mismatch: {self.block_height} != {expected_block_height}")
            return False
        print(f"[MINING] ✓ Block height correct: {expected_block_height}")

        # Check no inputs (coinbase creates money from nothing)
        if self.inputs:
            print(f"[MINING] ✗ Coinbase transaction has inputs (should have none)")
            return False
        print(f"[MINING] ✓ No inputs (coins created from nothing)")

        # Check reward amount
        total_output = sum(output.amount for output in self.outputs)
        if total_output != expected_reward:
            print(f"[MINING] ✗ Reward amount mismatch: {total_output} != {expected_reward}")
            return False
        print(f"[MINING] ✓ Reward amount correct: {expected_reward} coins")

        print(f"[MINING] ✓ Coinbase transaction valid")
        return True

    def get_coinbase_info(self) -> dict:
        """Get coinbase transaction information."""
        total_reward = sum(output.amount for output in self.outputs)
        return {
            'block_height': self.block_height,
            'miner_message': self.miner_message,
            'total_reward': total_reward,
            'recipient_count': len(self.outputs),
            'recipients': [(output.recipient_address, output.amount) for output in self.outputs]
        }


def create_coinbase_transaction(block_height: int, miner_address: str,
                              base_reward: int, transaction_fees: int = 0,
                              miner_message: str = "",
                              reward_split: Optional[List[tuple]] = None) -> CoinbaseTransaction:
    """
    Create coinbase transaction for mining reward.

    Args:
        block_height: Height of block being mined
        miner_address: Address to receive mining reward
        base_reward: Base mining reward amount
        transaction_fees: Additional fees from transactions
        miner_message: Optional message from miner
        reward_split: Optional list of (address, percentage) for reward sharing

    Returns:
        CoinbaseTransaction with appropriate rewards
    """
    total_reward = base_reward + transaction_fees

    print(f"[MINING] Creating coinbase for block {block_height}")
    print(f"[MINING]   Base reward: {base_reward} coins")
    print(f"[MINING]   Transaction fees: {transaction_fees} coins")
    print(f"[MINING]   Total reward: {total_reward} coins")

    # Create reward outputs
    if reward_split:
        # Split reward among multiple recipients
        reward_outputs = []
        remaining_reward = total_reward

        for address, percentage in reward_split[:-1]:  # All but last
            amount = int(total_reward * percentage / 100)
            reward_outputs.append(TxOutput(amount, address))
            remaining_reward -= amount

        # Last recipient gets remaining (handles rounding)
        final_address = reward_split[-1][0]
        reward_outputs.append(TxOutput(remaining_reward, final_address))

        print(f"[MINING]   Reward split among {len(reward_split)} recipients")
    else:
        # Single recipient (typical case)
        reward_outputs = [TxOutput(total_reward, miner_address)]

    # Create coinbase transaction
    coinbase = CoinbaseTransaction(
        block_height=block_height,
        reward_outputs=reward_outputs,
        miner_message=miner_message
    )

    return coinbase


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

    if halvings > 0:
        print(f"[MINING] Block {block_height}: {halvings} halving(s) occurred")
        print(f"[MINING] Reward reduced to {current_reward} coins")

    return current_reward