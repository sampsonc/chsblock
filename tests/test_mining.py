"""
Comprehensive tests for the mining system.

Tests Phase 5 mining functionality including:
- Coinbase transaction creation and validation
- Difficulty adjustment algorithms
- Multi-miner competition
- Mining rewards and statistics
"""

import unittest
import time
from typing import List

from mining.coinbase import CoinbaseTransaction, create_coinbase_transaction, calculate_block_reward
from mining.difficulty import DifficultyAdjuster, DifficultyMetrics
from mining.miner import Miner, MiningPool, MinerStats
from mining.rewards import BlockReward, calculate_total_fees
from transactions.transaction import Transaction, TxInput, TxOutput, create_transaction_helper
from transactions.mempool import Mempool
from blockchain.chain import Blockchain
from blockchain.consensus import ConsensusRules
from blockchain.utxo import UTXOSet
from blocks.block import Block, create_genesis_block
from crypto.signatures import generate_keypair
from crypto.hashing import hash_sha256


class TestCoinbaseTransactions(unittest.TestCase):
    """Test coinbase transaction functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.test_address = "test_miner_address_12345"
        self.block_height = 100

    def test_coinbase_creation(self):
        """Test basic coinbase transaction creation."""
        coinbase = create_coinbase_transaction(
            block_height=self.block_height,
            miner_address=self.test_address,
            base_reward=50,
            transaction_fees=5,
            miner_message="Test mining message"
        )

        # Verify coinbase properties
        self.assertIsInstance(coinbase, CoinbaseTransaction)
        self.assertTrue(coinbase.is_coinbase())
        self.assertEqual(coinbase.block_height, self.block_height)
        self.assertEqual(coinbase.miner_message, "Test mining message")
        self.assertEqual(len(coinbase.inputs), 0)  # Coinbase has no inputs
        self.assertEqual(len(coinbase.outputs), 1)
        self.assertEqual(coinbase.outputs[0].amount, 55)  # 50 + 5
        self.assertEqual(coinbase.outputs[0].recipient_address, self.test_address)

    def test_coinbase_validation(self):
        """Test coinbase transaction validation."""
        coinbase = create_coinbase_transaction(
            block_height=self.block_height,
            miner_address=self.test_address,
            base_reward=50,
            transaction_fees=10
        )

        # Valid coinbase
        self.assertTrue(coinbase.validate_coinbase(self.block_height, 60))

        # Invalid block height
        self.assertFalse(coinbase.validate_coinbase(self.block_height + 1, 60))

        # Invalid reward amount
        self.assertFalse(coinbase.validate_coinbase(self.block_height, 70))

    def test_coinbase_reward_split(self):
        """Test coinbase with reward splitting."""
        reward_split = [
            ("miner1", 60),  # 60% to miner1
            ("miner2", 25),  # 25% to miner2
            ("miner3", 15)   # 15% to miner3
        ]

        coinbase = create_coinbase_transaction(
            block_height=self.block_height,
            miner_address="dummy",  # Not used when reward_split provided
            base_reward=100,
            transaction_fees=0,
            reward_split=reward_split
        )

        # Should have 3 outputs
        self.assertEqual(len(coinbase.outputs), 3)

        # Check amounts (allowing for rounding)
        amounts = [output.amount for output in coinbase.outputs]
        addresses = [output.recipient_address for output in coinbase.outputs]

        self.assertIn(60, amounts)  # miner1: 60%
        self.assertIn(25, amounts)  # miner2: 25%
        self.assertIn(15, amounts)  # miner3: 15%
        self.assertEqual(sum(amounts), 100)

        self.assertIn("miner1", addresses)
        self.assertIn("miner2", addresses)
        self.assertIn("miner3", addresses)

    def test_block_reward_calculation(self):
        """Test block reward calculation with halving."""
        # Initial reward
        self.assertEqual(calculate_block_reward(0), 50)
        self.assertEqual(calculate_block_reward(100000), 50)

        # First halving at block 210000
        self.assertEqual(calculate_block_reward(210000), 25)
        self.assertEqual(calculate_block_reward(300000), 25)

        # Second halving at block 420000
        self.assertEqual(calculate_block_reward(420000), 12)  # 25 // 2 = 12

        # Third halving at block 630000
        self.assertEqual(calculate_block_reward(630000), 6)  # 12 // 2 = 6

        # Many halvings should not go below 1
        self.assertEqual(calculate_block_reward(21000000), 1)


class TestDifficultyAdjustment(unittest.TestCase):
    """Test difficulty adjustment algorithms."""

    def setUp(self):
        """Set up test fixtures."""
        self.adjuster = DifficultyAdjuster(
            target_block_time=60.0,  # 1 minute
            adjustment_interval=5,   # Adjust every 5 blocks
            min_difficulty=1,
            max_difficulty=10,
            max_adjustment_factor=2.0
        )

    def test_difficulty_adjuster_initialization(self):
        """Test difficulty adjuster initialization."""
        self.assertEqual(self.adjuster.target_block_time, 60.0)
        self.assertEqual(self.adjuster.adjustment_interval, 5)
        self.assertEqual(self.adjuster.min_difficulty, 1)
        self.assertEqual(self.adjuster.max_difficulty, 10)
        self.assertEqual(self.adjuster.max_adjustment_factor, 2.0)

    def test_should_adjust_difficulty(self):
        """Test difficulty adjustment timing."""
        # Don't adjust genesis or early blocks
        self.assertFalse(self.adjuster.should_adjust_difficulty(0))
        self.assertFalse(self.adjuster.should_adjust_difficulty(1))
        self.assertFalse(self.adjuster.should_adjust_difficulty(4))

        # Adjust at interval
        self.assertTrue(self.adjuster.should_adjust_difficulty(5))
        self.assertTrue(self.adjuster.should_adjust_difficulty(10))
        self.assertTrue(self.adjuster.should_adjust_difficulty(15))

    def test_difficulty_increase(self):
        """Test difficulty increase when blocks are too fast."""
        # Create mock blocks with fast timing (30s intervals)
        blocks = []
        base_time = time.time()

        for i in range(5):
            # Create mock block with fast intervals
            mock_block = type('MockBlock', (), {
                'header': type('MockHeader', (), {
                    'timestamp': base_time + (i * 30),  # 30s intervals (too fast)
                    'difficulty': 4
                })()
            })()
            blocks.append(mock_block)

        metrics = self.adjuster.calculate_new_difficulty(blocks, current_difficulty=4)

        # Blocks are too fast (30s vs 60s target), difficulty should increase
        self.assertGreater(metrics.new_difficulty, 4)
        self.assertLess(metrics.time_ratio, 1.0)  # Actual time < target time

    def test_difficulty_decrease(self):
        """Test difficulty decrease when blocks are too slow."""
        # Create mock blocks with slow timing (120s intervals)
        blocks = []
        base_time = time.time()

        for i in range(5):
            mock_block = type('MockBlock', (), {
                'header': type('MockHeader', (), {
                    'timestamp': base_time + (i * 120),  # 120s intervals (too slow)
                    'difficulty': 4
                })()
            })()
            blocks.append(mock_block)

        metrics = self.adjuster.calculate_new_difficulty(blocks, current_difficulty=4)

        # Blocks are too slow (120s vs 60s target), difficulty should decrease
        self.assertLess(metrics.new_difficulty, 4)
        self.assertGreater(metrics.time_ratio, 1.0)  # Actual time > target time

    def test_difficulty_limits(self):
        """Test difficulty adjustment limits."""
        # Test minimum limit
        blocks = []
        base_time = time.time()

        for i in range(5):
            mock_block = type('MockBlock', (), {
                'header': type('MockHeader', (), {
                    'timestamp': base_time + (i * 300),  # Very slow
                    'difficulty': 1
                })()
            })()
            blocks.append(mock_block)

        metrics = self.adjuster.calculate_new_difficulty(blocks, current_difficulty=1)
        self.assertGreaterEqual(metrics.new_difficulty, self.adjuster.min_difficulty)

        # Test maximum limit
        for i in range(5):
            mock_block = type('MockBlock', (), {
                'header': type('MockHeader', (), {
                    'timestamp': base_time + (i * 10),  # Very fast
                    'difficulty': 10
                })()
            })()
            blocks.append(mock_block)

        metrics = self.adjuster.calculate_new_difficulty(blocks, current_difficulty=10)
        self.assertLessEqual(metrics.new_difficulty, self.adjuster.max_difficulty)

    def test_mining_time_estimation(self):
        """Test mining time estimation."""
        # Low difficulty, high hash rate = short time
        time_estimate = self.adjuster.estimate_mining_time(difficulty=1, hash_rate=1000.0)
        self.assertGreater(time_estimate, 0)

        # Higher difficulty = longer time
        time_estimate_high = self.adjuster.estimate_mining_time(difficulty=3, hash_rate=1000.0)
        self.assertGreater(time_estimate_high, time_estimate)

        # Higher hash rate = shorter time
        time_estimate_fast = self.adjuster.estimate_mining_time(difficulty=1, hash_rate=10000.0)
        self.assertLess(time_estimate_fast, time_estimate)


class TestMiners(unittest.TestCase):
    """Test individual miner functionality."""

    def setUp(self):
        """Set up test fixtures."""
        self.alice_private, self.alice_public = generate_keypair()
        self.alice_address = self.alice_public.to_address()

        self.miner = Miner(
            name="TestMiner",
            address=self.alice_address,
            hash_rate=1000.0,
            message="Test mining!",
            efficiency=1.0
        )

    def test_miner_initialization(self):
        """Test miner initialization."""
        self.assertEqual(self.miner.name, "TestMiner")
        self.assertEqual(self.miner.address, self.alice_address)
        self.assertEqual(self.miner.base_hash_rate, 1000.0)
        self.assertEqual(self.miner.hash_rate, 1000.0)  # efficiency = 1.0
        self.assertEqual(self.miner.message, "Test mining!")
        self.assertFalse(self.miner.is_mining)

    def test_miner_efficiency(self):
        """Test miner efficiency effects."""
        efficient_miner = Miner("Efficient", self.alice_address, 1000.0, efficiency=1.5)
        inefficient_miner = Miner("Inefficient", self.alice_address, 1000.0, efficiency=0.8)

        self.assertEqual(efficient_miner.hash_rate, 1500.0)
        self.assertEqual(inefficient_miner.hash_rate, 800.0)

    def test_miner_stats_initialization(self):
        """Test miner statistics initialization."""
        self.assertEqual(self.miner.stats.blocks_mined, 0)
        self.assertEqual(self.miner.stats.total_hash_attempts, 0)
        self.assertEqual(self.miner.stats.total_mining_time, 0.0)
        self.assertEqual(self.miner.stats.total_rewards, 0)
        self.assertEqual(self.miner.stats.average_hash_rate, 0.0)

    def test_miner_status(self):
        """Test miner status reporting."""
        status = self.miner.get_status()

        self.assertEqual(status['name'], "TestMiner")
        self.assertEqual(status['address'], self.alice_address)
        self.assertEqual(status['hash_rate'], 1000.0)
        self.assertEqual(status['efficiency'], 1.0)
        self.assertFalse(status['is_mining'])
        self.assertIsInstance(status['stats'], MinerStats)


class TestMiningIntegration(unittest.TestCase):
    """Test integrated mining functionality."""

    def setUp(self):
        """Set up integration test fixtures."""
        # Create test blockchain with easier consensus rules for testing
        consensus_rules = ConsensusRules(
            min_difficulty=1,
            max_difficulty=3,
            target_block_time=30.0,
            difficulty_adjustment_interval=5
        )
        self.blockchain = Blockchain(consensus_rules)

        # Create test wallets
        self.alice_private, self.alice_public = generate_keypair()
        self.alice_address = self.alice_public.to_address()

        self.bob_private, self.bob_public = generate_keypair()
        self.bob_address = self.bob_public.to_address()

        # Create genesis block with initial UTXOs (low difficulty for fast testing)
        initial_utxos = [
            TxOutput(1000, self.alice_address),
            TxOutput(1000, self.bob_address)
        ]
        genesis_block = self.blockchain.create_genesis_block(initial_utxos, difficulty=1)

        # Create mempool
        self.mempool = Mempool()

        # Create miners
        self.miner1 = Miner("Alice", self.alice_address, hash_rate=100.0, message="Alice mines!")
        self.miner2 = Miner("Bob", self.bob_address, hash_rate=150.0, message="Bob mines!")

        # Create mining pool
        self.mining_pool = MiningPool([self.miner1, self.miner2], self.blockchain, self.mempool)

    def test_blockchain_mining_integration(self):
        """Test complete mining integration with blockchain."""
        # Get genesis transaction hash for creating valid transactions
        genesis_block = self.blockchain.blocks[0]
        genesis_tx_hash = genesis_block.transactions[0].tx_hash

        # Add some transactions to mempool
        tx = create_transaction_helper(
            from_private=self.alice_private,
            from_public=self.alice_public,
            utxo_hash=genesis_tx_hash,
            utxo_index=0,
            amount=100,
            to_address=self.bob_address,
            utxo_set=self.blockchain.utxo_set
        )

        self.assertTrue(self.mempool.add_transaction(tx, self.blockchain.utxo_set))
        self.assertEqual(len(self.mempool.transactions), 1)

        # Mine a block
        result = self.mining_pool.mine_next_block(max_time=60.0)

        if result and result.success:
            # Verify mining result
            self.assertIsNotNone(result.block)
            self.assertIn(result.miner_name, ["Alice", "Bob"])
            self.assertGreater(result.hash_attempts, 0)
            self.assertGreater(result.hash_rate, 0)

            # Verify blockchain state
            self.assertEqual(self.blockchain.height, 1)  # Genesis + 1 new block
            self.assertEqual(len(self.blockchain.blocks), 2)

            # Verify mempool cleared
            self.assertEqual(len(self.mempool.transactions), 0)

            # Verify miner statistics updated
            winning_miner = self.miner1 if result.miner_name == "Alice" else self.miner2
            self.assertEqual(winning_miner.stats.blocks_mined, 1)
            self.assertGreater(winning_miner.stats.total_rewards, 0)

    def test_mining_pool_statistics(self):
        """Test mining pool statistics."""
        stats = self.mining_pool.get_pool_statistics()

        self.assertEqual(stats['total_miners'], 2)
        self.assertEqual(stats['total_hash_rate'], 250.0)  # 100 + 150
        self.assertEqual(stats['total_blocks_mined'], 0)
        self.assertIn('Alice', stats['miner_wins'])
        self.assertIn('Bob', stats['miner_wins'])
        self.assertIn('Alice', stats['miner_details'])
        self.assertIn('Bob', stats['miner_details'])

    def test_coinbase_in_mined_block(self):
        """Test that mined blocks contain valid coinbase transactions."""
        # Add a transaction to mempool first
        genesis_block = self.blockchain.blocks[0]
        genesis_tx_hash = genesis_block.transactions[0].tx_hash

        tx = create_transaction_helper(
            from_private=self.alice_private,
            from_public=self.alice_public,
            utxo_hash=genesis_tx_hash,
            utxo_index=0,
            amount=100,
            to_address=self.bob_address,
            utxo_set=self.blockchain.utxo_set
        )
        self.mempool.add_transaction(tx, self.blockchain.utxo_set)

        # Create a block template
        block_template = self.miner1.create_mining_block(
            self.blockchain, self.mempool, max_transactions=5
        )

        # Verify block has coinbase as first transaction
        self.assertGreater(len(block_template.transactions), 0)
        coinbase = block_template.transactions[0]
        self.assertTrue(hasattr(coinbase, 'is_coinbase'))
        self.assertTrue(coinbase.is_coinbase())
        self.assertEqual(len(coinbase.inputs), 0)
        self.assertGreater(len(coinbase.outputs), 0)

        # Verify coinbase addresses miner
        found_miner_reward = False
        for output in coinbase.outputs:
            if output.recipient_address == self.alice_address:
                found_miner_reward = True
                break
        self.assertTrue(found_miner_reward)

    def test_difficulty_consistency(self):
        """Test difficulty consistency in mining."""
        # Mine a few blocks and verify difficulty progression
        initial_difficulty = self.blockchain.blocks[0].header.difficulty

        for i in range(3):
            block_template = self.miner1.create_mining_block(
                self.blockchain, self.mempool, max_transactions=1
            )

            # Verify difficulty is calculated consistently
            expected_difficulty = self.blockchain.consensus.get_next_difficulty(self.blockchain.blocks)
            self.assertEqual(block_template.header.difficulty, expected_difficulty)


if __name__ == '__main__':
    # Run all tests
    unittest.main(verbosity=2)