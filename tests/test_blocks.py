"""
Tests for block structure and validation.

These tests verify that blocks correctly group transactions, maintain
chain integrity, and provide efficient verification mechanisms.
"""

import pytest
import time
from typing import Dict

from blocks.header import BlockHeader, create_genesis_header, mine_header
from blocks.block import Block, create_genesis_block, create_block_from_mempool
from transactions.transaction import Transaction, TxInput, TxOutput
from transactions.mempool import Mempool
from crypto.signatures import generate_keypair, sign_message
from crypto.merkle import MerkleTree


class TestBlockHeader:
    """Test block header functionality."""

    def test_header_creation(self):
        """Test basic header creation."""
        header = BlockHeader(
            previous_hash="a" * 64,
            merkle_root="b" * 64,
            timestamp=time.time(),
            difficulty=3,
            nonce=12345,
            height=1
        )

        assert header.previous_hash == "a" * 64
        assert header.merkle_root == "b" * 64
        assert header.difficulty == 3
        assert header.nonce == 12345
        assert header.height == 1

    def test_genesis_header_creation(self):
        """Test creating genesis block header."""
        genesis = create_genesis_header(difficulty=4)

        assert genesis.previous_hash == "0" * 64
        assert genesis.difficulty == 4
        assert genesis.height == 0

    def test_header_hash_calculation(self):
        """Test that header hashing is deterministic."""
        header = BlockHeader(
            previous_hash="a" * 64,
            merkle_root="b" * 64,
            timestamp=1234567890.0,
            difficulty=3,
            nonce=12345
        )

        hash1 = header.calculate_hash()
        hash2 = header.calculate_hash()

        assert hash1 == hash2
        assert len(hash1) == 64
        assert all(c in '0123456789abcdef' for c in hash1)

    def test_proof_of_work_validation(self):
        """Test proof-of-work validation."""
        header = BlockHeader(
            previous_hash="a" * 64,
            merkle_root="b" * 64,
            timestamp=time.time(),
            difficulty=2,
            nonce=0
        )

        # Should not satisfy difficulty initially
        assert not header.satisfies_difficulty()

        # Mine to find valid nonce
        mined_header = mine_header(header, max_attempts=100000)
        assert mined_header.satisfies_difficulty()

    def test_header_succession_validation(self):
        """Test header succession validation."""
        # Create first header
        header1 = BlockHeader(
            previous_hash="0" * 64,
            merkle_root="a" * 64,
            timestamp=1000.0,
            difficulty=3,
            nonce=100,
            height=0
        )

        # Create valid successor
        header2 = BlockHeader(
            previous_hash=header1.calculate_hash(),
            merkle_root="b" * 64,
            timestamp=2000.0,  # Later timestamp
            difficulty=3,
            nonce=200,
            height=1  # Next height
        )

        assert header2.is_valid_successor(header1)

        # Test invalid cases
        # Wrong previous hash
        header_wrong_prev = BlockHeader(
            previous_hash="wrong" + "0" * 59,
            merkle_root="b" * 64,
            timestamp=2000.0,
            difficulty=3,
            nonce=200,
            height=1
        )
        assert not header_wrong_prev.is_valid_successor(header1)

        # Wrong timestamp (not advancing)
        header_wrong_time = BlockHeader(
            previous_hash=header1.calculate_hash(),
            merkle_root="b" * 64,
            timestamp=500.0,  # Earlier timestamp!
            difficulty=3,
            nonce=200,
            height=1
        )
        assert not header_wrong_time.is_valid_successor(header1)

    def test_header_serialization(self):
        """Test header serialization and deserialization."""
        original = BlockHeader(
            previous_hash="a" * 64,
            merkle_root="b" * 64,
            timestamp=1234567890.0,
            difficulty=3,
            nonce=12345,
            height=1
        )

        data = original.to_dict()
        restored = BlockHeader.from_dict(data)

        assert restored.previous_hash == original.previous_hash
        assert restored.merkle_root == original.merkle_root
        assert restored.timestamp == original.timestamp
        assert restored.difficulty == original.difficulty
        assert restored.nonce == original.nonce
        assert restored.height == original.height

        # Hashes should match
        assert restored.calculate_hash() == original.calculate_hash()


class TestMerkleTree:
    """Test merkle tree functionality."""

    def test_merkle_tree_creation(self):
        """Test creating merkle tree."""
        data = ["tx1", "tx2", "tx3", "tx4"]
        tree = MerkleTree(data)

        assert tree.get_root_hash() is not None
        assert len(tree.get_root_hash()) == 64

        # Tree info should be correct
        info = tree.get_tree_info()
        assert info['leaf_count'] == 4
        assert info['root_hash'] == tree.get_root_hash()

    def test_merkle_tree_odd_count(self):
        """Test merkle tree with odd number of items."""
        data = ["tx1", "tx2", "tx3"]  # Odd count
        tree = MerkleTree(data)

        assert tree.get_root_hash() is not None
        info = tree.get_tree_info()
        assert info['leaf_count'] == 3

    def test_merkle_inclusion_proof(self):
        """Test merkle inclusion proof generation and verification."""
        data = ["tx1", "tx2", "tx3", "tx4"]
        tree = MerkleTree(data)

        # Get proof for tx2
        proof = tree.get_inclusion_proof("tx2")
        assert proof is not None

        # Verify the proof
        is_valid = tree.verify_inclusion_proof("tx2", proof, tree.get_root_hash())
        assert is_valid

        # Verify proof for non-existent data fails
        proof_invalid = tree.get_inclusion_proof("tx_nonexistent")
        assert proof_invalid is None

    def test_merkle_tree_empty_data(self):
        """Test that empty data raises error."""
        with pytest.raises(ValueError):
            MerkleTree([])


class TestBlock:
    """Test block creation and validation."""

    def setup_method(self):
        """Set up test data."""
        # Create test keypairs
        self.alice_private, self.alice_public = generate_keypair()
        self.bob_private, self.bob_public = generate_keypair()

        self.alice_address = self.alice_public.to_address()
        self.bob_address = self.bob_public.to_address()

        # Create test transactions
        self.test_transactions = self.create_test_transactions()

    def create_test_transactions(self) -> list:
        """Create some test transactions for block testing."""
        transactions = []

        # Create a few test transactions
        for i in range(3):
            outputs = [TxOutput(amount=50 + i * 10, recipient_address=self.bob_address)]

            # Create signed transaction (simplified for testing)
            timestamp = time.time()
            temp_input = TxInput(f"test_tx_{i}", 0, b"temp", self.alice_public.to_hex())
            temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
            message = temp_tx.get_message_to_sign(0)
            signature = sign_message(self.alice_private, message)

            final_input = TxInput(f"test_tx_{i}", 0, signature, self.alice_public.to_hex())
            tx = Transaction([final_input], outputs, timestamp=timestamp)

            transactions.append(tx)

        return transactions

    def test_block_creation(self):
        """Test basic block creation."""
        block = Block(
            transactions=self.test_transactions,
            previous_hash="a" * 64,
            difficulty=2,
            height=1
        )

        assert len(block.transactions) == 3
        assert block.header.previous_hash == "a" * 64
        assert block.header.difficulty == 2
        assert block.header.height == 1
        assert block.block_hash is not None

    def test_block_empty_transactions_error(self):
        """Test that empty transaction list raises error."""
        with pytest.raises(ValueError):
            Block(
                transactions=[],
                previous_hash="a" * 64,
                difficulty=2
            )

    def test_block_merkle_tree_integration(self):
        """Test that block correctly integrates merkle tree."""
        block = Block(
            transactions=self.test_transactions,
            previous_hash="a" * 64,
            difficulty=2
        )

        # Merkle root in header should match tree root
        tree_root = block.transaction_merkle_tree.get_root_hash()
        assert block.header.merkle_root == tree_root

        # Should be able to get inclusion proofs
        tx_hash = self.test_transactions[0].tx_hash
        proof = block.get_transaction_inclusion_proof(tx_hash)
        assert proof is not None

        # Should be able to verify inclusion
        is_included = block.verify_transaction_inclusion(tx_hash, proof)
        assert is_included

    def test_block_transaction_validation(self):
        """Test block transaction validation."""
        # Create UTXO set for test transactions
        utxo_set = {}
        for i, tx in enumerate(self.test_transactions):
            # Create UTXOs that the transactions can spend
            utxo_key = f"test_tx_{i}:0"
            utxo_set[utxo_key] = TxOutput(amount=100, recipient_address=self.alice_address)

        block = Block(
            transactions=self.test_transactions,
            previous_hash="a" * 64,
            difficulty=2
        )

        # Block should validate transactions correctly
        is_valid = block.validate_transactions(utxo_set)
        assert is_valid

    def test_block_mining(self):
        """Test block mining process."""
        block = Block(
            transactions=self.test_transactions,
            previous_hash="a" * 64,
            difficulty=3,  # Higher difficulty to ensure initial hash doesn't satisfy
            height=1
        )

        # Record initial nonce
        initial_nonce = block.header.nonce

        # Mine the block
        success = block.mine(max_attempts=100000)
        assert success

        # Block should now satisfy difficulty
        assert block.header.satisfies_difficulty()

        # Nonce should have changed during mining
        assert block.header.nonce > initial_nonce

    def test_block_validation_complete(self):
        """Test complete block validation."""
        # Create simple UTXO set
        utxo_set = {}
        for i, tx in enumerate(self.test_transactions):
            utxo_key = f"test_tx_{i}:0"
            utxo_set[utxo_key] = TxOutput(amount=100, recipient_address=self.alice_address)

        # Create a previous block first
        prev_transactions = [self.test_transactions[0]]  # Just one transaction
        previous_block = Block(
            transactions=prev_transactions,
            previous_hash="0" * 64,
            difficulty=1,
            height=0
        )
        previous_block.mine(max_attempts=100000)

        # Create and mine block with correct previous hash
        block = Block(
            transactions=self.test_transactions,
            previous_hash=previous_block.block_hash,  # Correct reference from start
            difficulty=1,
            height=1
        )

        # Mine block
        block.mine(max_attempts=100000)

        # Block should be valid
        is_valid = block.is_valid(previous_block, utxo_set)
        assert is_valid

    def test_block_serialization(self):
        """Test block serialization and deserialization."""
        original = Block(
            transactions=self.test_transactions,
            previous_hash="a" * 64,
            difficulty=2,
            height=1
        )

        data = original.to_dict()
        restored = Block.from_dict(data)

        assert restored.block_hash == original.block_hash
        assert len(restored.transactions) == len(original.transactions)
        assert restored.header.previous_hash == original.header.previous_hash
        assert restored.header.difficulty == original.header.difficulty

    def test_genesis_block_creation(self):
        """Test genesis block creation."""
        initial_utxos = [
            TxOutput(amount=1000, recipient_address=self.alice_address),
            TxOutput(amount=500, recipient_address=self.bob_address)
        ]

        genesis = create_genesis_block(initial_utxos, difficulty=2)

        assert genesis.header.height == 0
        assert genesis.header.previous_hash == "0" * 64
        assert len(genesis.transactions) == 1  # Genesis transaction

        # Genesis transaction should create the initial UTXOs
        genesis_tx = genesis.transactions[0]
        assert len(genesis_tx.outputs) == 2
        assert genesis_tx.outputs[0].amount == 1000
        assert genesis_tx.outputs[1].amount == 500


class TestBlockchain:
    """Test block chaining functionality."""

    def setup_method(self):
        """Set up test blockchain."""
        # Create test keypairs
        self.alice_private, self.alice_public = generate_keypair()
        self.bob_private, self.bob_public = generate_keypair()

        self.alice_address = self.alice_public.to_address()
        self.bob_address = self.bob_public.to_address()

        # Create genesis block
        initial_utxos = [
            TxOutput(amount=1000, recipient_address=self.alice_address)
        ]
        self.genesis_block = create_genesis_block(initial_utxos, difficulty=1)
        self.genesis_block.mine()

    def create_valid_transaction(self, from_private, from_public, utxo_key: str,
                                amount: int, to_address: str) -> Transaction:
        """Create a valid signed transaction for testing."""
        tx_hash, output_index = utxo_key.split(':')
        output_index = int(output_index)

        outputs = [TxOutput(amount=amount, recipient_address=to_address)]

        timestamp = time.time()
        temp_input = TxInput(tx_hash, output_index, b"temp", from_public.to_hex())
        temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
        message = temp_tx.get_message_to_sign(0)
        signature = sign_message(from_private, message)

        final_input = TxInput(tx_hash, output_index, signature, from_public.to_hex())
        return Transaction([final_input], outputs, timestamp=timestamp)

    def test_block_chain_creation(self):
        """Test creating a chain of blocks."""
        # Get genesis UTXO
        genesis_tx = self.genesis_block.transactions[0]
        genesis_utxo_key = f"{genesis_tx.tx_hash}:0"

        # Create transaction spending genesis UTXO
        tx1 = self.create_valid_transaction(
            self.alice_private, self.alice_public,
            genesis_utxo_key, 800, self.bob_address
        )

        # Create block 1
        block1 = Block(
            transactions=[tx1],
            previous_hash=self.genesis_block.block_hash,
            difficulty=1,
            height=1
        )
        block1.mine()

        # Create UTXO set after genesis and block1
        utxo_set = {
            genesis_utxo_key: TxOutput(amount=1000, recipient_address=self.alice_address)
        }

        # Validate block1 against genesis
        assert block1.is_valid(self.genesis_block, utxo_set)

        # Update UTXO set for block1
        del utxo_set[genesis_utxo_key]  # Spent
        utxo_set[f"{tx1.tx_hash}:0"] = TxOutput(amount=800, recipient_address=self.bob_address)

        # Create transaction for block2
        tx2 = self.create_valid_transaction(
            self.bob_private, self.bob_public,
            f"{tx1.tx_hash}:0", 600, self.alice_address
        )

        # Create block 2
        block2 = Block(
            transactions=[tx2],
            previous_hash=block1.block_hash,
            difficulty=1,
            height=2
        )
        block2.mine()

        # Validate block2 against block1
        assert block2.is_valid(block1, utxo_set)

        print("✓ Successfully created and validated 3-block chain")

    def test_mempool_to_block_creation(self):
        """Test creating blocks from mempool."""
        # Create mempool with transactions
        mempool = Mempool()

        # Get genesis UTXO
        genesis_tx = self.genesis_block.transactions[0]
        genesis_utxo_key = f"{genesis_tx.tx_hash}:0"
        genesis_utxo = TxOutput(amount=1000, recipient_address=self.alice_address)

        utxo_set = {genesis_utxo_key: genesis_utxo}

        # Add transaction to mempool
        tx = self.create_valid_transaction(
            self.alice_private, self.alice_public,
            genesis_utxo_key, 700, self.bob_address
        )

        success = mempool.add_transaction(tx, utxo_set)
        assert success

        # Create block from mempool
        new_block = create_block_from_mempool(
            mempool, self.genesis_block,
            max_transactions=10, utxo_set=utxo_set
        )

        assert len(new_block.transactions) == 1
        assert new_block.transactions[0].tx_hash == tx.tx_hash
        assert new_block.header.height == 1

        print("✓ Successfully created block from mempool")