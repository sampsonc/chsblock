"""
Difficulty adjustment algorithms for mining.

Implements automatic difficulty adjustment to maintain target block times:
- Monitors actual vs target block times
- Adjusts difficulty up/down to compensate for mining power changes
- Includes safety limits to prevent extreme adjustments
- Educational logging showing why adjustments are made
"""

import time
from typing import List, Optional
from dataclasses import dataclass

from blocks.block import Block


@dataclass
class DifficultyMetrics:
    """Metrics for difficulty analysis."""
    current_difficulty: int
    target_block_time: float
    actual_average_time: float
    time_ratio: float
    adjustment_factor: float
    new_difficulty: int
    blocks_analyzed: int


class DifficultyAdjuster:
    """
    Manages automatic difficulty adjustment to maintain target block times.

    Monitors blockchain timing and adjusts mining difficulty to compensate
    for changes in total mining power, ensuring blocks are found at
    consistent intervals.
    """

    def __init__(self,
                 target_block_time: float = 60.0,    # 1 minute target
                 adjustment_interval: int = 10,       # Adjust every 10 blocks
                 min_difficulty: int = 1,             # Minimum difficulty
                 max_difficulty: int = 20,            # Maximum difficulty
                 max_adjustment_factor: float = 4.0): # Max 4x change per adjustment
        """
        Initialize difficulty adjuster.

        Args:
            target_block_time: Target seconds between blocks
            adjustment_interval: How many blocks between adjustments
            min_difficulty: Minimum allowed difficulty
            max_difficulty: Maximum allowed difficulty
            max_adjustment_factor: Maximum change per adjustment
        """
        self.target_block_time = target_block_time
        self.adjustment_interval = adjustment_interval
        self.min_difficulty = min_difficulty
        self.max_difficulty = max_difficulty
        self.max_adjustment_factor = max_adjustment_factor

        print(f"[DIFFICULTY] Adjuster initialized:")
        print(f"[DIFFICULTY]   Target block time: {target_block_time}s")
        print(f"[DIFFICULTY]   Adjustment interval: {adjustment_interval} blocks")
        print(f"[DIFFICULTY]   Difficulty range: {min_difficulty} - {max_difficulty}")
        print(f"[DIFFICULTY]   Max adjustment: {max_adjustment_factor}x per interval")

    def should_adjust_difficulty(self, block_height: int) -> bool:
        """
        Check if difficulty should be adjusted at this block height.

        Args:
            block_height: Current block height

        Returns:
            True if difficulty adjustment is due
        """
        # Don't adjust genesis block or if interval hasn't passed
        if block_height <= 0:
            return False

        # Adjust every adjustment_interval blocks
        return (block_height % self.adjustment_interval) == 0

    def calculate_new_difficulty(self, recent_blocks: List[Block],
                               current_difficulty: int) -> DifficultyMetrics:
        """
        Calculate new difficulty based on recent block times.

        Args:
            recent_blocks: Recent blocks to analyze (should be adjustment_interval length)
            current_difficulty: Current mining difficulty

        Returns:
            DifficultyMetrics with adjustment details
        """
        print(f"[DIFFICULTY] Analyzing {len(recent_blocks)} recent blocks for adjustment...")

        # Calculate actual average block time
        if len(recent_blocks) < 2:
            print(f"[DIFFICULTY] Not enough blocks for adjustment")
            return DifficultyMetrics(
                current_difficulty=current_difficulty,
                target_block_time=self.target_block_time,
                actual_average_time=0.0,
                time_ratio=1.0,
                adjustment_factor=1.0,
                new_difficulty=current_difficulty,
                blocks_analyzed=len(recent_blocks)
            )

        # Calculate time differences between consecutive blocks
        time_diffs = []
        for i in range(1, len(recent_blocks)):
            time_diff = recent_blocks[i].header.timestamp - recent_blocks[i-1].header.timestamp
            time_diffs.append(time_diff)

        actual_average_time = sum(time_diffs) / len(time_diffs)
        print(f"[DIFFICULTY]   Target time: {self.target_block_time}s")
        print(f"[DIFFICULTY]   Actual average: {actual_average_time:.2f}s")

        # Calculate adjustment ratio
        time_ratio = actual_average_time / self.target_block_time
        print(f"[DIFFICULTY]   Time ratio: {time_ratio:.3f} (1.0 = perfect)")

        # Determine adjustment factor
        if time_ratio > 1.0:
            # Blocks taking too long - decrease difficulty
            adjustment_factor = min(time_ratio, self.max_adjustment_factor)
            print(f"[DIFFICULTY]   Blocks too slow - decreasing difficulty")
        else:
            # Blocks too fast - increase difficulty
            adjustment_factor = max(time_ratio, 1.0 / self.max_adjustment_factor)
            print(f"[DIFFICULTY]   Blocks too fast - increasing difficulty")

        print(f"[DIFFICULTY]   Adjustment factor: {adjustment_factor:.3f}")

        # Calculate new difficulty
        new_difficulty = max(1, int(current_difficulty / adjustment_factor))
        new_difficulty = max(self.min_difficulty, min(self.max_difficulty, new_difficulty))

        print(f"[DIFFICULTY]   Old difficulty: {current_difficulty}")
        print(f"[DIFFICULTY]   New difficulty: {new_difficulty}")

        if new_difficulty != current_difficulty:
            change_pct = ((new_difficulty - current_difficulty) / current_difficulty) * 100
            direction = "increased" if new_difficulty > current_difficulty else "decreased"
            print(f"[DIFFICULTY] ✓ Difficulty {direction} by {abs(change_pct):.1f}%")
        else:
            print(f"[DIFFICULTY] ✓ Difficulty unchanged (within limits)")

        return DifficultyMetrics(
            current_difficulty=current_difficulty,
            target_block_time=self.target_block_time,
            actual_average_time=actual_average_time,
            time_ratio=time_ratio,
            adjustment_factor=adjustment_factor,
            new_difficulty=new_difficulty,
            blocks_analyzed=len(recent_blocks)
        )

    def get_next_difficulty(self, blockchain_blocks: List[Block]) -> int:
        """
        Get difficulty for next block.

        Args:
            blockchain_blocks: Complete blockchain

        Returns:
            Difficulty for next block
        """
        if not blockchain_blocks:
            # Genesis block uses minimum difficulty
            return self.min_difficulty

        current_height = len(blockchain_blocks)
        current_difficulty = blockchain_blocks[-1].header.difficulty

        # Check if adjustment is needed
        if not self.should_adjust_difficulty(current_height):
            return current_difficulty

        # Get recent blocks for analysis
        start_index = max(0, len(blockchain_blocks) - self.adjustment_interval)
        recent_blocks = blockchain_blocks[start_index:]

        # Calculate new difficulty
        metrics = self.calculate_new_difficulty(recent_blocks, current_difficulty)
        return metrics.new_difficulty

    def estimate_mining_time(self, difficulty: int, hash_rate: float) -> float:
        """
        Estimate time to mine a block at given difficulty and hash rate.

        Args:
            difficulty: Mining difficulty (leading zeros required)
            hash_rate: Hashes per second

        Returns:
            Expected time in seconds
        """
        # For difficulty D, we need D leading zeros
        # This means the hash must be less than 16^(64-D) in hex space
        # Probability = 1 / (16^D)
        probability = 1.0 / (16.0 ** difficulty)

        # Expected number of hashes = 1 / probability
        expected_hashes = 1.0 / probability

        # Expected time = expected_hashes / hash_rate
        expected_time = expected_hashes / hash_rate

        return expected_time

    def analyze_blockchain_timing(self, blocks: List[Block]) -> dict:
        """
        Analyze timing statistics for entire blockchain.

        Args:
            blocks: All blocks in blockchain

        Returns:
            Dictionary with timing statistics
        """
        if len(blocks) < 2:
            return {
                'total_blocks': len(blocks),
                'average_time': 0.0,
                'min_time': 0.0,
                'max_time': 0.0,
                'time_variance': 0.0,
                'difficulty_changes': 0
            }

        # Calculate all block intervals
        intervals = []
        difficulty_changes = 0
        prev_difficulty = blocks[0].header.difficulty

        for i in range(1, len(blocks)):
            interval = blocks[i].header.timestamp - blocks[i-1].header.timestamp
            intervals.append(interval)

            if blocks[i].header.difficulty != prev_difficulty:
                difficulty_changes += 1
                prev_difficulty = blocks[i].header.difficulty

        # Calculate statistics
        average_time = sum(intervals) / len(intervals)
        min_time = min(intervals)
        max_time = max(intervals)

        # Calculate variance
        variance = sum((t - average_time) ** 2 for t in intervals) / len(intervals)

        return {
            'total_blocks': len(blocks),
            'average_time': average_time,
            'min_time': min_time,
            'max_time': max_time,
            'time_variance': variance,
            'target_time': self.target_block_time,
            'timing_accuracy': abs(average_time - self.target_block_time) / self.target_block_time,
            'difficulty_changes': difficulty_changes
        }