"""
Tests for complete blockchain functionality.

These tests verify the full blockchain system including UTXO management,
consensus rules, and the integration of all components working together.
"""

import pytest
import time
from typing import Dict

from blockchain.chain import Blockchain, BlockchainError, InvalidBlockError
from blockchain.utxo import UTXOSet, create_utxo_set_from_genesis
from blockchain.consensus import ConsensusRules
from blocks.block import Block, create_genesis_block
from transactions.transaction import Transaction, TxInput, TxOutput
from transactions.mempool import Mempool
from crypto.signatures import generate_keypair, sign_message


class TestUTXOSet:
    """Test UTXO set functionality."""

    def setup_method(self):
        """Set up test data."""
        self.utxo_set = UTXOSet()

        # Create test outputs
        self.alice_private, self.alice_public = generate_keypair()
        self.bob_private, self.bob_public = generate_keypair()

        self.alice_address = self.alice_public.to_address()
        self.bob_address = self.bob_public.to_address()

    def test_utxo_set_creation(self):
        """Test creating empty UTXO set."""
        assert len(self.utxo_set) == 0
        assert self.utxo_set.get_total_supply() == 0

    def test_add_and_get_utxo(self):
        """Test adding and retrieving UTXOs."""
        output = TxOutput(amount=100, recipient_address=self.alice_address)

        self.utxo_set.add_utxo("tx_hash", 0, output)

        assert len(self.utxo_set) == 1
        assert self.utxo_set.has_utxo("tx_hash", 0)

        retrieved = self.utxo_set.get_utxo("tx_hash", 0)
        assert retrieved is not None
        assert retrieved.amount == 100
        assert retrieved.recipient_address == self.alice_address

    def test_remove_utxo(self):
        """Test removing UTXOs."""
        output = TxOutput(amount=50, recipient_address=self.bob_address)

        self.utxo_set.add_utxo("tx_hash", 0, output)
        assert len(self.utxo_set) == 1

        removed = self.utxo_set.remove_utxo("tx_hash", 0)
        assert removed is not None
        assert removed.amount == 50
        assert len(self.utxo_set) == 0

        # Try to remove non-existent UTXO
        removed_again = self.utxo_set.remove_utxo("tx_hash", 0)
        assert removed_again is None

    def test_balance_calculation(self):
        """Test balance calculation for addresses."""
        # Add multiple UTXOs for Alice
        self.utxo_set.add_utxo("tx1", 0, TxOutput(100, self.alice_address))
        self.utxo_set.add_utxo("tx2", 0, TxOutput(200, self.alice_address))
        self.utxo_set.add_utxo("tx3", 0, TxOutput(150, self.bob_address))

        alice_balance = self.utxo_set.get_balance(self.alice_address)
        bob_balance = self.utxo_set.get_balance(self.bob_address)

        assert alice_balance == 300
        assert bob_balance == 150

    def test_utxo_set_statistics(self):
        """Test UTXO set statistics."""
        # Add some UTXOs
        self.utxo_set.add_utxo("tx1", 0, TxOutput(100, self.alice_address))
        self.utxo_set.add_utxo("tx1", 1, TxOutput(200, self.bob_address))

        stats = self.utxo_set.get_statistics()

        assert stats['total_utxos'] == 2
        assert stats['total_value'] == 300
        assert stats['unique_addresses'] == 2
        assert stats['average_utxo_value'] == 150

    def test_utxo_set_copy(self):
        """Test UTXO set copying."""
        self.utxo_set.add_utxo("tx1", 0, TxOutput(100, self.alice_address))

        copied = self.utxo_set.copy()

        assert len(copied) == len(self.utxo_set)
        assert copied.get_total_supply() == self.utxo_set.get_total_supply()

        # Modify original, copy should be unchanged
        self.utxo_set.add_utxo("tx2", 0, TxOutput(50, self.bob_address))

        assert len(copied) == 1
        assert len(self.utxo_set) == 2


class TestConsensusRules:
    """Test consensus rules functionality."""

    def setup_method(self):
        """Set up test data."""
        self.consensus = ConsensusRules(min_difficulty=1, max_difficulty=5)

    def test_consensus_rules_initialization(self):
        """Test consensus rules initialization."""
        assert self.consensus.min_difficulty == 1
        assert self.consensus.max_difficulty == 5

    def test_longest_chain_selection(self):
        """Test longest chain rule."""
        # Create mock blocks for testing
        block1 = self.create_mock_block(height=0, difficulty=2)
        block2 = self.create_mock_block(height=1, difficulty=2)
        block3 = self.create_mock_block(height=2, difficulty=2)

        chain_a = [block1, block2]
        chain_b = [block1, block2, block3]

        best = self.consensus.select_best_chain(chain_a, chain_b)
        assert best == chain_b  # Longer chain wins

    def test_cumulative_work_selection(self):
        """Test cumulative work comparison for equal length chains."""
        block1 = self.create_mock_block(height=0, difficulty=2)
        block2a = self.create_mock_block(height=1, difficulty=3)
        block2b = self.create_mock_block(height=1, difficulty=1)

        chain_a = [block1, block2a]  # Total work: 2 + 3 = 5
        chain_b = [block1, block2b]  # Total work: 2 + 1 = 3

        best = self.consensus.select_best_chain(chain_a, chain_b)
        assert best == chain_a  # Higher work wins

    def create_mock_block(self, height: int, difficulty: int) -> Block:
        """Create a mock block for testing."""
        from blocks.header import BlockHeader
        from transactions.transaction import Transaction

        # Create a minimal transaction
        alice_private, alice_public = generate_keypair()
        bob_address = generate_keypair()[1].to_address()

        timestamp = time.time()
        outputs = [TxOutput(amount=100, recipient_address=bob_address)]
        temp_input = TxInput("test", 0, b"temp", alice_public.to_hex())
        temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
        message = temp_tx.get_message_to_sign(0)
        signature = sign_message(alice_private, message)
        final_input = TxInput("test", 0, signature, alice_public.to_hex())
        tx = Transaction([final_input], outputs, timestamp=timestamp)

        # Create block
        block = Block(
            transactions=[tx],
            previous_hash="0" * 64,
            difficulty=difficulty,
            height=height
        )

        return block


class TestBlockchain:
    """Test complete blockchain functionality."""

    def setup_method(self):
        """Set up test blockchain."""
        self.blockchain = Blockchain()

        # Create test wallets
        self.alice_private, self.alice_public = generate_keypair()
        self.bob_private, self.bob_public = generate_keypair()
        self.charlie_private, self.charlie_public = generate_keypair()

        self.alice_address = self.alice_public.to_address()
        self.bob_address = self.bob_public.to_address()
        self.charlie_address = self.charlie_public.to_address()

    def test_blockchain_initialization(self):
        """Test blockchain initialization."""
        assert len(self.blockchain) == 0
        assert self.blockchain.height == -1
        assert self.blockchain.best_block_hash is None
        assert self.blockchain.genesis_hash is None

    def test_genesis_block_creation(self):
        """Test creating genesis block."""
        initial_utxos = [
            TxOutput(amount=1000, recipient_address=self.alice_address),
            TxOutput(amount=500, recipient_address=self.bob_address)
        ]

        genesis = self.blockchain.create_genesis_block(initial_utxos, difficulty=1)

        assert len(self.blockchain) == 1
        assert self.blockchain.height == 0
        assert self.blockchain.genesis_hash == genesis.block_hash
        assert self.blockchain.best_block_hash == genesis.block_hash

        # Check UTXO set was initialized
        alice_balance = self.blockchain.get_balance(self.alice_address)
        bob_balance = self.blockchain.get_balance(self.bob_address)

        assert alice_balance == 1000
        assert bob_balance == 500

    def test_duplicate_genesis_error(self):
        """Test that adding duplicate genesis fails."""
        initial_utxos = [TxOutput(amount=1000, recipient_address=self.alice_address)]

        self.blockchain.create_genesis_block(initial_utxos, difficulty=1)

        with pytest.raises(BlockchainError):
            self.blockchain.create_genesis_block(initial_utxos, difficulty=1)

    def create_valid_transaction(self, from_private, from_public, utxo_key: str,
                                amount: int, to_address: str) -> Transaction:
        """Create a valid signed transaction for testing."""
        tx_hash, output_index = utxo_key.split(':')
        output_index = int(output_index)

        # Get UTXO to calculate change
        utxo = self.blockchain.utxo_set.get_utxo(tx_hash, output_index)
        if not utxo:
            raise ValueError(f"UTXO {utxo_key} not found")

        outputs = [TxOutput(amount=amount, recipient_address=to_address)]

        # Add change output if needed
        if utxo.amount > amount:
            change = utxo.amount - amount
            from_address = from_public.to_address()
            outputs.append(TxOutput(amount=change, recipient_address=from_address))

        timestamp = time.time()
        temp_input = TxInput(tx_hash, output_index, b"temp", from_public.to_hex())
        temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
        message = temp_tx.get_message_to_sign(0)
        signature = sign_message(from_private, message)

        final_input = TxInput(tx_hash, output_index, signature, from_public.to_hex())
        return Transaction([final_input], outputs, timestamp=timestamp)

    def test_block_addition(self):
        """Test adding blocks to the blockchain."""
        # Create genesis
        initial_utxos = [TxOutput(amount=1000, recipient_address=self.alice_address)]
        genesis = self.blockchain.create_genesis_block(initial_utxos, difficulty=1)

        # Create transaction
        genesis_tx = genesis.transactions[0]
        utxo_key = f"{genesis_tx.tx_hash}:0"

        tx = self.create_valid_transaction(
            self.alice_private, self.alice_public,
            utxo_key, 600, self.bob_address
        )

        # Create block
        block = Block(
            transactions=[tx],
            previous_hash=genesis.block_hash,
            difficulty=1,
            height=1
        )

        # Mine and add block
        block.mine()
        self.blockchain.add_block(block)

        assert len(self.blockchain) == 2
        assert self.blockchain.height == 1
        assert self.blockchain.best_block_hash == block.block_hash

        # Check balance updates
        alice_balance = self.blockchain.get_balance(self.alice_address)
        bob_balance = self.blockchain.get_balance(self.bob_address)

        assert alice_balance == 400  # 1000 - 600
        assert bob_balance == 600

    def test_invalid_block_rejection(self):
        """Test that invalid blocks are rejected."""
        # Create genesis
        initial_utxos = [TxOutput(amount=1000, recipient_address=self.alice_address)]
        self.blockchain.create_genesis_block(initial_utxos, difficulty=1)

        # Create invalid transaction manually (referencing non-existent UTXO)
        outputs = [TxOutput(amount=100, recipient_address=self.bob_address)]
        timestamp = time.time()
        temp_input = TxInput("fake_utxo", 0, b"temp", self.alice_public.to_hex())
        temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
        message = temp_tx.get_message_to_sign(0)
        signature = sign_message(self.alice_private, message)
        final_input = TxInput("fake_utxo", 0, signature, self.alice_public.to_hex())
        invalid_tx = Transaction([final_input], outputs, timestamp=timestamp)

        invalid_block = Block(
            transactions=[invalid_tx],
            previous_hash="a" * 64,  # Valid format but wrong hash
            difficulty=1,
            height=5  # Wrong height!
        )

        with pytest.raises(InvalidBlockError):
            self.blockchain.add_block(invalid_block)

    def test_transaction_validation(self):
        """Test transaction validation."""
        # Create genesis
        initial_utxos = [TxOutput(amount=1000, recipient_address=self.alice_address)]
        genesis = self.blockchain.create_genesis_block(initial_utxos, difficulty=1)

        # Create valid transaction
        genesis_tx = genesis.transactions[0]
        utxo_key = f"{genesis_tx.tx_hash}:0"

        valid_tx = self.create_valid_transaction(
            self.alice_private, self.alice_public,
            utxo_key, 500, self.bob_address
        )

        assert self.blockchain.validate_transaction(valid_tx)

        # Create invalid transaction manually (spending non-existent UTXO)
        outputs = [TxOutput(amount=100, recipient_address=self.bob_address)]
        timestamp = time.time()
        temp_input = TxInput("fake_utxo", 0, b"temp", self.alice_public.to_hex())
        temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
        message = temp_tx.get_message_to_sign(0)
        signature = sign_message(self.alice_private, message)
        final_input = TxInput("fake_utxo", 0, signature, self.alice_public.to_hex())
        invalid_tx = Transaction([final_input], outputs, timestamp=timestamp)

        assert not self.blockchain.validate_transaction(invalid_tx)

    def test_blockchain_from_mempool(self):
        """Test creating blocks from mempool."""
        # Create genesis
        initial_utxos = [TxOutput(amount=1000, recipient_address=self.alice_address)]
        genesis = self.blockchain.create_genesis_block(initial_utxos, difficulty=1)

        # Create mempool and add transaction
        mempool = Mempool()
        genesis_tx = genesis.transactions[0]
        utxo_key = f"{genesis_tx.tx_hash}:0"

        tx = self.create_valid_transaction(
            self.alice_private, self.alice_public,
            utxo_key, 700, self.bob_address
        )

        mempool.add_transaction(tx, self.blockchain.utxo_set.utxos)

        # Create block from mempool
        block = self.blockchain.create_block_from_mempool(mempool)

        assert len(block.transactions) == 1
        assert block.transactions[0].tx_hash == tx.tx_hash
        assert block.header.height == 1

    def test_blockchain_info(self):
        """Test blockchain information retrieval."""
        # Empty blockchain
        info = self.blockchain.get_blockchain_info()
        assert info['height'] == -1
        assert info['total_supply'] == 0

        # Add genesis
        initial_utxos = [TxOutput(amount=1000, recipient_address=self.alice_address)]
        self.blockchain.create_genesis_block(initial_utxos, difficulty=2)

        info = self.blockchain.get_blockchain_info()
        assert info['height'] == 0
        assert info['total_supply'] == 1000
        assert info['current_difficulty'] == 2
        assert info['total_utxos'] == 1

    def test_chain_validation(self):
        """Test complete chain validation."""
        # Create genesis
        initial_utxos = [TxOutput(amount=1000, recipient_address=self.alice_address)]
        self.blockchain.create_genesis_block(initial_utxos, difficulty=1)

        # Add some blocks
        for i in range(3):
            # This is a simplified test - in reality each block would
            # need proper transactions spending previous UTXOs
            pass

        # Validate entire chain
        assert self.blockchain.validate_entire_chain()

    def test_blockchain_export_import(self):
        """Test blockchain export and import."""
        # Create blockchain with genesis
        initial_utxos = [TxOutput(amount=1000, recipient_address=self.alice_address)]
        self.blockchain.create_genesis_block(initial_utxos, difficulty=1)

        # Export
        exported = self.blockchain.export_chain()

        # Import into new blockchain
        imported_blockchain = Blockchain.import_chain(exported)

        assert len(imported_blockchain) == len(self.blockchain)
        assert imported_blockchain.height == self.blockchain.height
        assert imported_blockchain.genesis_hash == self.blockchain.genesis_hash
        assert imported_blockchain.utxo_set.get_total_supply() == self.blockchain.utxo_set.get_total_supply()

        # Verify balances match
        alice_balance_original = self.blockchain.get_balance(self.alice_address)
        alice_balance_imported = imported_blockchain.get_balance(self.alice_address)
        assert alice_balance_original == alice_balance_imported



class TestBlockchainIntegration:
    """Integration tests for complete blockchain system."""

    def test_complete_blockchain_workflow(self):
        """Test complete workflow from genesis to multi-block chain."""
        # Initialize blockchain
        blockchain = Blockchain()

        # Create wallets
        alice_private, alice_public = generate_keypair()
        bob_private, bob_public = generate_keypair()
        charlie_private, charlie_public = generate_keypair()

        alice_address = alice_public.to_address()
        bob_address = bob_public.to_address()
        charlie_address = charlie_public.to_address()

        # Create genesis block
        initial_utxos = [
            TxOutput(amount=1000, recipient_address=alice_address),
            TxOutput(amount=500, recipient_address=bob_address)
        ]
        genesis = blockchain.create_genesis_block(initial_utxos, difficulty=1)

        # Verify initial state
        assert len(blockchain) == 1
        assert blockchain.get_balance(alice_address) == 1000
        assert blockchain.get_balance(bob_address) == 500
        assert blockchain.get_balance(charlie_address) == 0

        print("✓ Genesis block created and balances verified")

        # Create and mine first transaction block
        genesis_tx = genesis.transactions[0]
        alice_utxo = f"{genesis_tx.tx_hash}:0"

        def create_valid_tx(from_private, from_public, utxo_key, amount, to_addr):
            tx_hash, output_index = utxo_key.split(':')
            outputs = [TxOutput(amount=amount, recipient_address=to_addr)]

            # Add change if needed
            utxo = blockchain.utxo_set.get_utxo(tx_hash, int(output_index))
            if utxo and utxo.amount > amount:
                change = utxo.amount - amount
                outputs.append(TxOutput(amount=change, recipient_address=from_public.to_address()))

            timestamp = time.time()
            temp_input = TxInput(tx_hash, int(output_index), b"temp", from_public.to_hex())
            temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
            message = temp_tx.get_message_to_sign(0)
            signature = sign_message(from_private, message)
            final_input = TxInput(tx_hash, int(output_index), signature, from_public.to_hex())
            return Transaction([final_input], outputs, timestamp=timestamp)

        # Alice sends 300 to Charlie
        tx1 = create_valid_tx(alice_private, alice_public, alice_utxo, 300, charlie_address)

        block1 = Block(
            transactions=[tx1],
            previous_hash=genesis.block_hash,
            difficulty=1,
            height=1
        )
        block1.mine()
        blockchain.add_block(block1)

        # Verify balances after first block
        assert blockchain.get_balance(alice_address) == 700  # 1000 - 300
        assert blockchain.get_balance(bob_address) == 500    # unchanged
        assert blockchain.get_balance(charlie_address) == 300

        print("✓ Block 1 mined and balances updated")

        # Create second block with Bob's transaction
        bob_utxo = f"{genesis_tx.tx_hash}:1"
        tx2 = create_valid_tx(bob_private, bob_public, bob_utxo, 200, alice_address)

        block2 = Block(
            transactions=[tx2],
            previous_hash=block1.block_hash,
            difficulty=1,
            height=2
        )
        block2.mine()
        blockchain.add_block(block2)

        # Verify final balances
        assert blockchain.get_balance(alice_address) == 900  # 700 + 200
        assert blockchain.get_balance(bob_address) == 300    # 500 - 200
        assert blockchain.get_balance(charlie_address) == 300

        print("✓ Block 2 mined and final balances verified")

        # Verify blockchain integrity
        assert len(blockchain) == 3
        assert blockchain.height == 2
        assert blockchain.validate_entire_chain()

        # Verify chain statistics
        info = blockchain.get_blockchain_info()
        assert info['height'] == 2
        assert info['total_transactions'] == 3  # genesis + 2 regular
        assert info['total_supply'] == 1500     # total coins

        print("✓ Complete blockchain workflow successful")
        print(f"   Final state: {blockchain}")
        print(f"   Alice: {blockchain.get_balance(alice_address)}")
        print(f"   Bob: {blockchain.get_balance(bob_address)}")
        print(f"   Charlie: {blockchain.get_balance(charlie_address)}")