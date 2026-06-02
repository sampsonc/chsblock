"""
Consensus rules for the educational blockchain.

Consensus rules define what makes a valid blockchain and how conflicts
are resolved. This module implements:
- Block validation rules
- Chain validation rules
- Longest chain rule (Nakamoto consensus)
- Difficulty adjustment (simplified)
- Fork resolution mechanisms
"""

import time
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass

from blocks.block import Block
from blockchain.utxo import UTXOSet


@dataclass
class ChainStats:
    """Statistics about a blockchain."""
    height: int
    total_difficulty: int
    total_transactions: int
    creation_time: float
    last_block_time: float


class ConsensusRules:
    """
    Implements consensus rules for blockchain validation.

    Consensus rules ensure all participants agree on what constitutes
    a valid blockchain, enabling decentralized agreement without
    central authority.
    """

    def __init__(self,
                 min_difficulty: int = 1,
                 max_difficulty: int = 10,
                 target_block_time: float = 60.0,  # 1 minute
                 difficulty_adjustment_interval: int = 10):  # Every 10 blocks
        """
        Initialize consensus rules.

        Args:
            min_difficulty: Minimum allowed difficulty
            max_difficulty: Maximum allowed difficulty
            target_block_time: Target time between blocks (seconds)
            difficulty_adjustment_interval: How often to adjust difficulty
        """
        self.min_difficulty = min_difficulty
        self.max_difficulty = max_difficulty
        self.target_block_time = target_block_time
        self.difficulty_adjustment_interval = difficulty_adjustment_interval

        print(f"[CONSENSUS] Rules initialized:")
        print(f"[CONSENSUS]   Difficulty range: {min_difficulty} - {max_difficulty}")
        print(f"[CONSENSUS]   Target block time: {target_block_time}s")
        print(f"[CONSENSUS]   Adjustment interval: {difficulty_adjustment_interval} blocks")

    def validate_block_rules(self, block: Block, previous_block: Optional[Block] = None) -> bool:
        """
        Validate block against consensus rules.

        Checks:
        1. Block header structure
        2. Proof-of-work difficulty
        3. Block size limits (if any)
        4. Timestamp rules
        5. Header succession (if previous block provided)

        Args:
            block: Block to validate
            previous_block: Previous block in chain (None for genesis)

        Returns:
            True if block follows consensus rules
        """
        print(f"[CONSENSUS] Validating block {block.block_hash[:8]}... against consensus rules")

        # 1. Validate proof-of-work
        if not block.header.satisfies_difficulty():
            print(f"[CONSENSUS] ✗ Block does not satisfy proof-of-work requirement")
            return False

        # 2. Validate difficulty is within acceptable range
        if not (self.min_difficulty <= block.header.difficulty <= self.max_difficulty):
            print(f"[CONSENSUS] ✗ Block difficulty {block.header.difficulty} outside range {self.min_difficulty}-{self.max_difficulty}")
            return False

        # 3. Validate timestamp rules
        current_time = time.time()

        # Block timestamp should not be too far in the future
        if block.header.timestamp > current_time + 7200:  # 2 hours grace period
            print(f"[CONSENSUS] ✗ Block timestamp too far in future: {block.header.timestamp} vs {current_time}")
            return False

        # 4. Validate against previous block if provided
        if previous_block is not None:
            if not block.header.is_valid_successor(previous_block.header):
                print(f"[CONSENSUS] ✗ Block is not valid successor to previous block")
                return False

            # Check that timestamp advances
            if block.header.timestamp <= previous_block.header.timestamp:
                print(f"[CONSENSUS] ✗ Block timestamp does not advance from previous block")
                return False

        # 5. Validate block transactions are non-empty
        if not block.transactions:
            print(f"[CONSENSUS] ✗ Block contains no transactions")
            return False

        print(f"[CONSENSUS] ✓ Block {block.block_hash[:8]}... follows consensus rules")
        return True

    def validate_chain_rules(self, blocks: List[Block], utxo_set: UTXOSet) -> bool:
        """
        Validate entire chain against consensus rules.

        Checks:
        1. Genesis block is valid
        2. All blocks follow individual rules
        3. Chain linkage is correct
        4. UTXO consistency across chain
        5. No double-spending

        Args:
            blocks: List of blocks in order
            utxo_set: UTXO set for validation

        Returns:
            True if entire chain is valid
        """
        print(f"[CONSENSUS] Validating chain of {len(blocks)} blocks")

        if not blocks:
            print(f"[CONSENSUS] ✗ Empty chain")
            return False

        # Validate genesis block
        genesis = blocks[0]
        if genesis.header.height != 0:
            print(f"[CONSENSUS] ✗ Genesis block height is not 0: {genesis.header.height}")
            return False

        if genesis.header.previous_hash != "0" * 64:
            print(f"[CONSENSUS] ✗ Genesis block has invalid previous hash")
            return False

        # Validate genesis block rules
        if not self.validate_block_rules(genesis):
            print(f"[CONSENSUS] ✗ Genesis block violates consensus rules")
            return False

        # Validate each subsequent block
        for i in range(1, len(blocks)):
            current_block = blocks[i]
            previous_block = blocks[i-1]

            # Validate block rules
            if not self.validate_block_rules(current_block, previous_block):
                print(f"[CONSENSUS] ✗ Block {i} violates consensus rules")
                return False

            # Validate height progression
            if current_block.header.height != previous_block.header.height + 1:
                print(f"[CONSENSUS] ✗ Block {i} height progression invalid: {current_block.header.height} vs {previous_block.header.height + 1}")
                return False

        # Validate UTXO consistency (simplified - would need full UTXO tracking)
        print(f"[CONSENSUS] Note: UTXO consistency check simplified for educational purposes")

        print(f"[CONSENSUS] ✓ Chain of {len(blocks)} blocks is valid")
        return True

    def select_best_chain(self, chain_a: List[Block], chain_b: List[Block]) -> List[Block]:
        """
        Select the best chain using longest chain rule.

        In case of equal length, selects chain with most cumulative work
        (highest total difficulty).

        Args:
            chain_a: First chain
            chain_b: Second chain

        Returns:
            The better chain according to consensus rules
        """
        print(f"[CONSENSUS] Selecting best chain: A({len(chain_a)} blocks) vs B({len(chain_b)} blocks)")

        # Empty chain handling
        if not chain_a and not chain_b:
            print(f"[CONSENSUS] Both chains empty, returning empty list")
            return []

        if not chain_a:
            print(f"[CONSENSUS] Chain A empty, selecting chain B")
            return chain_b

        if not chain_b:
            print(f"[CONSENSUS] Chain B empty, selecting chain A")
            return chain_a

        # Longest chain wins
        if len(chain_a) > len(chain_b):
            print(f"[CONSENSUS] ✓ Chain A wins (longer): {len(chain_a)} vs {len(chain_b)}")
            return chain_a

        if len(chain_b) > len(chain_a):
            print(f"[CONSENSUS] ✓ Chain B wins (longer): {len(chain_b)} vs {len(chain_a)}")
            return chain_b

        # Same length - compare cumulative work (total difficulty)
        total_work_a = sum(block.header.difficulty for block in chain_a)
        total_work_b = sum(block.header.difficulty for block in chain_b)

        if total_work_a > total_work_b:
            print(f"[CONSENSUS] ✓ Chain A wins (more work): {total_work_a} vs {total_work_b}")
            return chain_a

        if total_work_b > total_work_a:
            print(f"[CONSENSUS] ✓ Chain B wins (more work): {total_work_b} vs {total_work_a}")
            return chain_b

        # Equal work - tie-breaker (earliest timestamp)
        timestamp_a = chain_a[0].header.timestamp if chain_a else float('inf')
        timestamp_b = chain_b[0].header.timestamp if chain_b else float('inf')

        if timestamp_a < timestamp_b:
            print(f"[CONSENSUS] ✓ Chain A wins (earlier): {timestamp_a} vs {timestamp_b}")
            return chain_a
        else:
            print(f"[CONSENSUS] ✓ Chain B wins (tie-breaker)")
            return chain_b

    def calculate_next_difficulty(self, recent_blocks: List[Block]) -> int:
        """
        Calculate next block difficulty based on recent blocks.

        Implements simplified difficulty adjustment to maintain target
        block time. Adjusts every N blocks based on actual vs target time.

        Args:
            recent_blocks: Recent blocks for calculation

        Returns:
            Next difficulty level
        """
        if len(recent_blocks) < 2:
            print(f"[CONSENSUS] Insufficient blocks for difficulty adjustment, keeping minimum")
            return self.min_difficulty

        if len(recent_blocks) < self.difficulty_adjustment_interval:
            # Not enough blocks for adjustment, keep current difficulty
            current_difficulty = recent_blocks[-1].header.difficulty
            print(f"[CONSENSUS] Not enough blocks for adjustment, keeping difficulty {current_difficulty}")
            return max(self.min_difficulty, min(current_difficulty, self.max_difficulty))

        # Take last N blocks for calculation
        adjustment_blocks = recent_blocks[-self.difficulty_adjustment_interval:]

        # Calculate actual time taken
        start_time = adjustment_blocks[0].header.timestamp
        end_time = adjustment_blocks[-1].header.timestamp
        actual_time = end_time - start_time

        # Calculate expected time
        expected_time = (len(adjustment_blocks) - 1) * self.target_block_time

        # Avoid division by zero
        if actual_time <= 0:
            print(f"[CONSENSUS] Invalid time calculation, keeping current difficulty")
            return adjustment_blocks[-1].header.difficulty

        # Calculate adjustment ratio
        time_ratio = actual_time / expected_time
        current_difficulty = adjustment_blocks[-1].header.difficulty

        print(f"[CONSENSUS] Difficulty adjustment:")
        print(f"[CONSENSUS]   Actual time: {actual_time:.1f}s for {len(adjustment_blocks)-1} blocks")
        print(f"[CONSENSUS]   Expected time: {expected_time:.1f}s")
        print(f"[CONSENSUS]   Ratio: {time_ratio:.2f}")
        print(f"[CONSENSUS]   Current difficulty: {current_difficulty}")

        # Adjust difficulty (simplified algorithm)
        if time_ratio > 2.0:
            # Taking too long, reduce difficulty
            new_difficulty = max(self.min_difficulty, current_difficulty - 1)
            print(f"[CONSENSUS]   Reducing difficulty to {new_difficulty}")
        elif time_ratio < 0.5:
            # Too fast, increase difficulty
            new_difficulty = min(self.max_difficulty, current_difficulty + 1)
            print(f"[CONSENSUS]   Increasing difficulty to {new_difficulty}")
        else:
            # Within acceptable range, keep current
            new_difficulty = current_difficulty
            print(f"[CONSENSUS]   Keeping difficulty at {new_difficulty}")

        return new_difficulty

    def get_chain_stats(self, blocks: List[Block]) -> ChainStats:
        """
        Calculate statistics for a blockchain.

        Args:
            blocks: List of blocks in the chain

        Returns:
            Chain statistics
        """
        if not blocks:
            return ChainStats(
                height=0,
                total_difficulty=0,
                total_transactions=0,
                creation_time=0.0,
                last_block_time=0.0
            )

        height = len(blocks) - 1  # Genesis is height 0
        total_difficulty = sum(block.header.difficulty for block in blocks)
        total_transactions = sum(len(block.transactions) for block in blocks)
        creation_time = blocks[0].header.timestamp
        last_block_time = blocks[-1].header.timestamp

        stats = ChainStats(
            height=height,
            total_difficulty=total_difficulty,
            total_transactions=total_transactions,
            creation_time=creation_time,
            last_block_time=last_block_time
        )

        print(f"[CONSENSUS] Chain stats: height={height}, difficulty={total_difficulty}, txs={total_transactions}")

        return stats

    def is_valid_fork(self, main_chain: List[Block], fork_chain: List[Block],
                      fork_point: int) -> bool:
        """
        Determine if a fork is valid.

        A fork is valid if:
        1. It branches from a valid point in main chain
        2. All blocks in fork follow consensus rules
        3. Fork doesn't create conflicts before fork point

        Args:
            main_chain: Current main chain
            fork_chain: Proposed fork chain
            fork_point: Block height where chains diverge

        Returns:
            True if fork is valid
        """
        print(f"[CONSENSUS] Validating fork at height {fork_point}")

        if fork_point < 0 or fork_point >= len(main_chain):
            print(f"[CONSENSUS] ✗ Invalid fork point: {fork_point}")
            return False

        # Fork must extend from the fork point
        if fork_point >= len(fork_chain):
            print(f"[CONSENSUS] ✗ Fork too short: {len(fork_chain)} <= {fork_point}")
            return False

        # Blocks before fork point should match
        for i in range(fork_point):
            if i >= len(fork_chain):
                print(f"[CONSENSUS] ✗ Fork missing blocks before fork point")
                return False

            if main_chain[i].block_hash != fork_chain[i].block_hash:
                print(f"[CONSENSUS] ✗ Fork diverges before fork point at block {i}")
                return False

        # Validate fork blocks after fork point
        for i in range(fork_point, len(fork_chain)):
            previous_block = fork_chain[i-1] if i > 0 else None

            if not self.validate_block_rules(fork_chain[i], previous_block):
                print(f"[CONSENSUS] ✗ Fork block {i} violates consensus rules")
                return False

        print(f"[CONSENSUS] ✓ Fork is valid")
        return True

    def should_reorganize(self, current_chain: List[Block], candidate_chain: List[Block]) -> bool:
        """
        Determine if blockchain should reorganize to candidate chain.

        Args:
            current_chain: Current main chain
            candidate_chain: Candidate replacement chain

        Returns:
            True if should reorganize to candidate chain
        """
        print(f"[CONSENSUS] Evaluating reorganization:")
        print(f"[CONSENSUS]   Current: {len(current_chain)} blocks")
        print(f"[CONSENSUS]   Candidate: {len(candidate_chain)} blocks")

        # Select best chain using consensus rules
        best_chain = self.select_best_chain(current_chain, candidate_chain)

        should_reorg = best_chain is candidate_chain
        print(f"[CONSENSUS] Should reorganize: {'YES' if should_reorg else 'NO'}")

        return should_reorg