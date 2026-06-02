"""
Miner implementation for competitive mining simulation.

Implements realistic mining behavior including:
- Individual miners with different hash rates
- Mining competition between multiple miners
- Performance tracking and statistics
- Educational mining process visualization
"""

import time
import random
import threading
from typing import List, Optional, Dict, Callable
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, Future

from blocks.block import Block
from blocks.header import BlockHeader, mine_header
from transactions.transaction import Transaction
from transactions.mempool import Mempool
from mining.coinbase import create_coinbase_transaction, calculate_block_reward
from mining.difficulty import DifficultyAdjuster
from blockchain.chain import Blockchain


@dataclass
class MiningResult:
    """Result of mining attempt."""
    success: bool
    miner_name: str
    block: Optional[Block]
    mining_time: float
    hash_attempts: int
    hash_rate: float


@dataclass
class MinerStats:
    """Statistics for a miner."""
    blocks_mined: int
    total_hash_attempts: int
    total_mining_time: float
    total_rewards: int
    average_hash_rate: float


class Miner:
    """
    Individual miner that competes to find valid blocks.

    Simulates realistic mining behavior with configurable hash rate,
    mining strategy, and performance characteristics.
    """

    def __init__(self, name: str, address: str, hash_rate: float,
                 message: str = "", efficiency: float = 1.0):
        """
        Initialize miner.

        Args:
            name: Miner identifier
            address: Address to receive mining rewards
            hash_rate: Hashes per second capability
            message: Message to include in coinbase transactions
            efficiency: Mining efficiency factor (0.0 - 1.0+)
        """
        self.name = name
        self.address = address
        self.base_hash_rate = hash_rate
        self.message = message
        self.efficiency = efficiency

        # Mining statistics
        self.stats = MinerStats(
            blocks_mined=0,
            total_hash_attempts=0,
            total_mining_time=0.0,
            total_rewards=0,
            average_hash_rate=0.0
        )

        # Mining state
        self.is_mining = False
        self.current_block: Optional[Block] = None
        self.mining_start_time = 0.0

        print(f"[MINER] {self.name} initialized:")
        print(f"[MINER]   Address: {self.address}")
        print(f"[MINER]   Hash rate: {self.hash_rate:.1f} H/s")
        print(f"[MINER]   Efficiency: {self.efficiency:.1%}")
        if self.message:
            print(f"[MINER]   Message: '{self.message}'")

    @property
    def hash_rate(self) -> float:
        """Get effective hash rate (base rate * efficiency)."""
        return self.base_hash_rate * self.efficiency

    def create_mining_block(self, blockchain: Blockchain, mempool: Mempool,
                          max_transactions: int = 10) -> Block:
        """
        Create block to mine from mempool transactions.

        Args:
            blockchain: Current blockchain
            mempool: Pending transactions
            max_transactions: Maximum transactions per block

        Returns:
            Block ready for mining
        """
        print(f"[MINER] {self.name} creating block...")

        # Get current blockchain state
        latest_block = blockchain.get_latest_block()
        next_height = blockchain.height + 1
        previous_hash = latest_block.block_hash if latest_block else "0" * 64

        # Calculate mining reward
        base_reward = calculate_block_reward(next_height)

        # Select transactions from mempool
        selected_transactions = []
        total_fees = 0

        # Get highest-fee transactions that fit
        for tx in mempool.get_transactions_by_fee(blockchain.utxo_set):
            if len(selected_transactions) >= max_transactions:
                break

            # Validate transaction against current UTXO set
            if blockchain.validate_transaction(tx, blockchain.utxo_set):
                fee = tx.calculate_fee(blockchain.utxo_set)
                selected_transactions.append(tx)
                total_fees += fee

        print(f"[MINER]   Selected {len(selected_transactions)} transactions")
        print(f"[MINER]   Total fees: {total_fees} coins")
        print(f"[MINER]   Base reward: {base_reward} coins")

        # Create coinbase transaction
        coinbase = create_coinbase_transaction(
            block_height=next_height,
            miner_address=self.address,
            base_reward=base_reward,
            transaction_fees=total_fees,
            miner_message=self.message
        )

        # All transactions including coinbase
        all_transactions = [coinbase] + selected_transactions

        # Get difficulty for this block
        difficulty = blockchain.consensus.calculate_next_difficulty(blockchain.blocks)

        # Create block
        block = Block(
            transactions=all_transactions,
            previous_hash=previous_hash,
            difficulty=difficulty,
            height=next_height
        )

        return block

    def mine_block(self, block: Block, max_time: float = 300.0) -> MiningResult:
        """
        Mine a single block.

        Args:
            block: Block to mine
            max_time: Maximum mining time in seconds

        Returns:
            MiningResult with mining outcome
        """
        print(f"[MINER] {self.name} starting to mine block {block.header.height}...")
        print(f"[MINER]   Difficulty: {block.header.difficulty}")
        print(f"[MINER]   Target: {'0' * block.header.difficulty}...")

        start_time = time.time()
        self.is_mining = True
        self.current_block = block
        self.mining_start_time = start_time

        # Calculate max attempts based on time limit and hash rate
        max_attempts = int(max_time * self.hash_rate)

        try:
            # Mine the block header
            mined_header = mine_header(block.header, max_attempts)
            end_time = time.time()

            # Update block with mined header
            block.header = mined_header
            block.block_hash = mined_header.calculate_hash()

            mining_time = end_time - start_time
            hash_attempts = mined_header.nonce + 1  # nonce starts at 0
            actual_hash_rate = hash_attempts / mining_time if mining_time > 0 else 0

            # Update statistics
            self.stats.blocks_mined += 1
            self.stats.total_hash_attempts += hash_attempts
            self.stats.total_mining_time += mining_time

            # Calculate reward
            reward = sum(output.amount for output in block.transactions[0].outputs
                        if output.recipient_address == self.address)
            self.stats.total_rewards += reward

            # Update average hash rate
            if self.stats.total_mining_time > 0:
                self.stats.average_hash_rate = (
                    self.stats.total_hash_attempts / self.stats.total_mining_time
                )

            print(f"[MINER] ✓ {self.name} MINED BLOCK {block.header.height}!")
            print(f"[MINER]   Mining time: {mining_time:.2f}s")
            print(f"[MINER]   Hash attempts: {hash_attempts:,}")
            print(f"[MINER]   Hash rate: {actual_hash_rate:.1f} H/s")
            print(f"[MINER]   Nonce: {mined_header.nonce}")
            print(f"[MINER]   Reward: {reward} coins")

            return MiningResult(
                success=True,
                miner_name=self.name,
                block=block,
                mining_time=mining_time,
                hash_attempts=hash_attempts,
                hash_rate=actual_hash_rate
            )

        except RuntimeError as e:
            # Mining failed (time/attempt limit reached)
            end_time = time.time()
            mining_time = end_time - start_time
            hash_attempts = max_attempts
            actual_hash_rate = hash_attempts / mining_time if mining_time > 0 else 0

            self.stats.total_hash_attempts += hash_attempts
            self.stats.total_mining_time += mining_time

            if self.stats.total_mining_time > 0:
                self.stats.average_hash_rate = (
                    self.stats.total_hash_attempts / self.stats.total_mining_time
                )

            print(f"[MINER] ✗ {self.name} failed to mine block {block.header.height}")
            print(f"[MINER]   Time limit: {mining_time:.2f}s")
            print(f"[MINER]   Hash attempts: {hash_attempts:,}")

            return MiningResult(
                success=False,
                miner_name=self.name,
                block=None,
                mining_time=mining_time,
                hash_attempts=hash_attempts,
                hash_rate=actual_hash_rate
            )

        finally:
            self.is_mining = False
            self.current_block = None

    def get_status(self) -> dict:
        """Get current miner status."""
        status = {
            'name': self.name,
            'address': self.address,
            'hash_rate': self.hash_rate,
            'efficiency': self.efficiency,
            'is_mining': self.is_mining,
            'stats': self.stats
        }

        if self.is_mining and self.current_block:
            mining_duration = time.time() - self.mining_start_time
            status['current_mining'] = {
                'block_height': self.current_block.header.height,
                'difficulty': self.current_block.header.difficulty,
                'mining_duration': mining_duration
            }

        return status


class MiningPool:
    """
    Manages competitive mining between multiple miners.

    Simulates realistic mining pool or solo mining scenarios with
    multiple miners competing to find the next valid block.
    """

    def __init__(self, miners: List[Miner], blockchain: Blockchain,
                 mempool: Mempool):
        """
        Initialize mining pool.

        Args:
            miners: List of miners to compete
            blockchain: Blockchain to mine on
            mempool: Transaction mempool
        """
        self.miners = miners
        self.blockchain = blockchain
        self.mempool = mempool

        # Pool statistics
        self.total_blocks_mined = 0
        self.total_mining_time = 0.0
        self.miner_wins: Dict[str, int] = {miner.name: 0 for miner in miners}

        total_hash_rate = sum(miner.hash_rate for miner in miners)
        print(f"[POOL] Mining pool initialized:")
        print(f"[POOL]   Miners: {len(miners)}")
        print(f"[POOL]   Total hash rate: {total_hash_rate:.1f} H/s")
        print(f"[POOL]   Miners: {', '.join(miner.name for miner in miners)}")

    def mine_next_block(self, max_time: float = 300.0) -> Optional[MiningResult]:
        """
        Have all miners compete to mine the next block.

        Args:
            max_time: Maximum time for mining competition

        Returns:
            MiningResult of winning miner, or None if no one succeeded
        """
        print(f"\n[POOL] Starting mining competition for block {self.blockchain.height + 1}...")
        print(f"[POOL] {len(self.miners)} miners competing")

        # Each miner creates their own block template
        mining_tasks = []
        with ThreadPoolExecutor(max_workers=len(self.miners)) as executor:
            for miner in self.miners:
                # Create block template for this miner
                block_template = miner.create_mining_block(
                    self.blockchain, self.mempool, max_transactions=10
                )

                # Submit mining task
                future = executor.submit(miner.mine_block, block_template, max_time)
                mining_tasks.append((miner, future))

            # Wait for first successful result
            start_time = time.time()
            winning_result = None

            while time.time() - start_time < max_time:
                for miner, future in mining_tasks:
                    if future.done():
                        try:
                            result = future.result()
                            if result.success:
                                # We have a winner!
                                winning_result = result
                                print(f"[POOL] ✓ {result.miner_name} wins the mining competition!")
                                break
                        except Exception as e:
                            print(f"[POOL] {miner.name} mining error: {e}")

                if winning_result:
                    break

                time.sleep(0.1)  # Brief pause

            # Cancel remaining mining tasks
            for _, future in mining_tasks:
                future.cancel()

        if winning_result:
            # Add winning block to blockchain
            if self.blockchain.add_block(winning_result.block):
                self.total_blocks_mined += 1
                self.total_mining_time += winning_result.mining_time
                self.miner_wins[winning_result.miner_name] += 1

                # Remove mined transactions from mempool
                for tx in winning_result.block.transactions[1:]:  # Skip coinbase
                    self.mempool.remove_transaction(tx.tx_hash)

                print(f"[POOL] ✓ Block {winning_result.block.header.height} added to blockchain")
                return winning_result
            else:
                print(f"[POOL] ✗ Winning block rejected by blockchain validation")
                return None
        else:
            print(f"[POOL] ✗ No miner found valid block within time limit")
            return None

    def get_pool_statistics(self) -> dict:
        """Get comprehensive pool statistics."""
        if not self.miners:
            return {}

        total_hash_rate = sum(miner.hash_rate for miner in self.miners)
        miner_stats = {miner.name: miner.get_status() for miner in self.miners}

        # Calculate win percentages
        win_percentages = {}
        if self.total_blocks_mined > 0:
            for miner_name, wins in self.miner_wins.items():
                win_percentages[miner_name] = (wins / self.total_blocks_mined) * 100

        return {
            'total_miners': len(self.miners),
            'total_hash_rate': total_hash_rate,
            'total_blocks_mined': self.total_blocks_mined,
            'total_mining_time': self.total_mining_time,
            'average_block_time': (
                self.total_mining_time / self.total_blocks_mined
                if self.total_blocks_mined > 0 else 0
            ),
            'miner_wins': self.miner_wins,
            'win_percentages': win_percentages,
            'miner_details': miner_stats
        }