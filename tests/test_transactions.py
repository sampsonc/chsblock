"""
Tests for the transaction system.

These tests verify transaction creation, validation, and mempool
functionality, demonstrating UTXO model concepts.
"""

import pytest
import time
from typing import Dict

from crypto.signatures import generate_keypair, sign_message
from transactions.transaction import Transaction, TxInput, TxOutput
from transactions.mempool import Mempool


class TestTransactionComponents:
    """Test individual transaction components."""

    def test_tx_output_creation(self):
        """Test creating transaction outputs."""
        output = TxOutput(amount=100, recipient_address="alice123")

        assert output.amount == 100
        assert output.recipient_address == "alice123"

        # Test serialization
        data = output.to_dict()
        assert data['amount'] == 100
        assert data['recipient_address'] == "alice123"

        # Test deserialization
        restored = TxOutput.from_dict(data)
        assert restored.amount == output.amount
        assert restored.recipient_address == output.recipient_address

    def test_tx_output_invalid_amount(self):
        """Test that invalid amounts are rejected."""
        with pytest.raises(ValueError):
            TxOutput(amount=0, recipient_address="alice123")

        with pytest.raises(ValueError):
            TxOutput(amount=-10, recipient_address="alice123")

    def test_tx_input_creation(self):
        """Test creating transaction inputs."""
        signature = b"dummy_signature"
        public_key_hex = "dummy_public_key"

        input_ref = TxInput(
            previous_tx_hash="abc123",
            output_index=0,
            signature=signature,
            public_key_hex=public_key_hex
        )

        assert input_ref.previous_tx_hash == "abc123"
        assert input_ref.output_index == 0
        assert input_ref.signature == signature
        assert input_ref.public_key_hex == public_key_hex

        # Test serialization
        data = input_ref.to_dict()
        assert data['signature'] == signature.hex()

        # Test deserialization
        restored = TxInput.from_dict(data)
        assert restored.previous_tx_hash == input_ref.previous_tx_hash
        assert restored.signature == input_ref.signature


class TestTransactionCreation:
    """Test transaction creation and basic functionality."""

    def setup_method(self):
        """Set up test data."""
        # Create test keypairs
        self.alice_private, self.alice_public = generate_keypair()
        self.bob_private, self.bob_public = generate_keypair()
        self.charlie_private, self.charlie_public = generate_keypair()

        self.alice_address = self.alice_public.to_address()
        self.bob_address = self.bob_public.to_address()
        self.charlie_address = self.charlie_public.to_address()

    def test_transaction_creation(self):
        """Test basic transaction creation."""
        # Create a simple transaction
        outputs = [
            TxOutput(amount=50, recipient_address=self.bob_address),
            TxOutput(amount=30, recipient_address=self.charlie_address)
        ]

        # Create dummy input (we'll test real signatures later)
        dummy_signature = b"dummy"
        inputs = [
            TxInput(
                previous_tx_hash="genesis",
                output_index=0,
                signature=dummy_signature,
                public_key_hex=self.alice_public.to_hex()
            )
        ]

        tx = Transaction(inputs=inputs, outputs=outputs)

        assert len(tx.inputs) == 1
        assert len(tx.outputs) == 2
        assert tx.tx_hash is not None
        assert len(tx.tx_hash) == 64  # SHA-256 hash is 64 hex characters

    def test_transaction_hash_deterministic(self):
        """Test that transaction hashes are deterministic."""
        outputs = [TxOutput(amount=100, recipient_address=self.bob_address)]
        inputs = [TxInput("genesis", 0, b"sig", self.alice_public.to_hex())]

        tx1 = Transaction(inputs=inputs, outputs=outputs, timestamp=1234567890)
        tx2 = Transaction(inputs=inputs, outputs=outputs, timestamp=1234567890)

        assert tx1.tx_hash == tx2.tx_hash

    def test_transaction_serialization(self):
        """Test transaction serialization and deserialization."""
        outputs = [TxOutput(amount=100, recipient_address=self.bob_address)]
        inputs = [TxInput("genesis", 0, b"signature", self.alice_public.to_hex())]

        original = Transaction(inputs=inputs, outputs=outputs)
        data = original.to_dict()

        restored = Transaction.from_dict(data)

        assert restored.tx_hash == original.tx_hash
        assert len(restored.inputs) == len(original.inputs)
        assert len(restored.outputs) == len(original.outputs)
        assert restored.timestamp == original.timestamp


class TestTransactionSigning:
    """Test transaction signing and validation."""

    def setup_method(self):
        """Set up test scenario with UTXO."""
        # Create keypairs
        self.alice_private, self.alice_public = generate_keypair()
        self.bob_private, self.bob_public = generate_keypair()

        self.alice_address = self.alice_public.to_address()
        self.bob_address = self.bob_public.to_address()

        # Create a genesis UTXO for Alice
        self.genesis_tx_hash = "genesis_transaction_hash"
        self.alice_utxo = TxOutput(amount=100, recipient_address=self.alice_address)

        # Create UTXO set
        self.utxo_set = {
            f"{self.genesis_tx_hash}:0": self.alice_utxo
        }

    def create_signed_transaction(self, from_private, from_public, amount: int,
                                  to_address: str, change_amount: int = 0) -> Transaction:
        """Helper to create a properly signed transaction."""
        outputs = [TxOutput(amount=amount, recipient_address=to_address)]

        # Add change output if needed
        if change_amount > 0:
            from_address = from_public.to_address()
            outputs.append(TxOutput(amount=change_amount, recipient_address=from_address))

        # Use a fixed timestamp to ensure consistency
        timestamp = time.time()

        # Create unsigned transaction to get message to sign
        temp_input = TxInput(
            previous_tx_hash=self.genesis_tx_hash,
            output_index=0,
            signature=b"temp",  # Will be replaced
            public_key_hex=from_public.to_hex()
        )

        temp_tx = Transaction(inputs=[temp_input], outputs=outputs, timestamp=timestamp)
        message = temp_tx.get_message_to_sign(0)

        # Sign the message
        signature = sign_message(from_private, message)

        # Create final transaction with real signature
        final_input = TxInput(
            previous_tx_hash=self.genesis_tx_hash,
            output_index=0,
            signature=signature,
            public_key_hex=from_public.to_hex()
        )

        return Transaction(inputs=[final_input], outputs=outputs, timestamp=timestamp)

    def test_valid_transaction_signature(self):
        """Test that valid signatures are accepted."""
        # Alice sends 60 to Bob, keeps 40 as change
        tx = self.create_signed_transaction(
            self.alice_private, self.alice_public,
            amount=60, to_address=self.bob_address, change_amount=40
        )

        # Validate the transaction
        assert tx.is_valid(self.utxo_set)

    def test_invalid_signature_rejected(self):
        """Test that invalid signatures are rejected."""
        # Create transaction but sign with wrong key
        outputs = [TxOutput(amount=50, recipient_address=self.bob_address)]

        # Sign with Bob's key instead of Alice's
        temp_input = TxInput(self.genesis_tx_hash, 0, b"temp", self.alice_public.to_hex())
        temp_tx = Transaction([temp_input], outputs)
        message = temp_tx.get_message_to_sign(0)

        wrong_signature = sign_message(self.bob_private, message)  # Wrong key!

        # Create transaction with wrong signature
        input_ref = TxInput(
            previous_tx_hash=self.genesis_tx_hash,
            output_index=0,
            signature=wrong_signature,
            public_key_hex=self.alice_public.to_hex()
        )

        tx = Transaction([input_ref], outputs)

        # Should be rejected
        assert not tx.is_valid(self.utxo_set)

    def test_insufficient_funds_rejected(self):
        """Test that transactions with insufficient funds are rejected."""
        # Try to spend more than Alice has
        tx = self.create_signed_transaction(
            self.alice_private, self.alice_public,
            amount=150, to_address=self.bob_address  # Alice only has 100!
        )

        # Should be rejected due to insufficient funds
        assert not tx.is_valid(self.utxo_set)

    def test_transaction_fees(self):
        """Test transaction fee calculation."""
        # Alice sends 70 to Bob (30 becomes fee)
        tx = self.create_signed_transaction(
            self.alice_private, self.alice_public,
            amount=70, to_address=self.bob_address
        )

        fee = tx.calculate_fee(self.utxo_set)
        assert fee == 30  # 100 input - 70 output = 30 fee

        assert tx.is_valid(self.utxo_set)


class TestMempool:
    """Test mempool functionality."""

    def setup_method(self):
        """Set up test environment."""
        self.mempool = Mempool()

        # Create test keypairs
        self.alice_private, self.alice_public = generate_keypair()
        self.bob_private, self.bob_public = generate_keypair()
        self.charlie_private, self.charlie_public = generate_keypair()

        self.alice_address = self.alice_public.to_address()
        self.bob_address = self.bob_public.to_address()
        self.charlie_address = self.charlie_public.to_address()

        # Create test UTXO set
        self.utxo_set = {
            "genesis:0": TxOutput(amount=100, recipient_address=self.alice_address),
            "genesis:1": TxOutput(amount=50, recipient_address=self.bob_address)
        }

    def create_valid_transaction(self, from_private, from_public, from_utxo_key: str,
                                amount: int, to_address: str) -> Transaction:
        """Create a valid signed transaction for testing."""
        # Parse UTXO key
        tx_hash, output_index = from_utxo_key.split(':')
        output_index = int(output_index)

        outputs = [TxOutput(amount=amount, recipient_address=to_address)]

        # Use fixed timestamp for consistency
        timestamp = time.time()

        # Create and sign transaction
        temp_input = TxInput(tx_hash, output_index, b"temp", from_public.to_hex())
        temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
        message = temp_tx.get_message_to_sign(0)
        signature = sign_message(from_private, message)

        final_input = TxInput(tx_hash, output_index, signature, from_public.to_hex())
        return Transaction([final_input], outputs, timestamp=timestamp)

    def test_mempool_add_valid_transaction(self):
        """Test adding valid transaction to mempool."""
        tx = self.create_valid_transaction(
            self.alice_private, self.alice_public, "genesis:0",
            80, self.bob_address
        )

        success = self.mempool.add_transaction(tx, self.utxo_set)
        assert success

        assert len(self.mempool) == 1
        assert self.mempool.has_transaction(tx.tx_hash)
        assert self.mempool.get_transaction(tx.tx_hash) == tx

    def test_mempool_reject_invalid_transaction(self):
        """Test that invalid transactions are rejected."""
        # Create transaction spending more than available
        outputs = [TxOutput(amount=150, recipient_address=self.bob_address)]  # Too much!
        inputs = [TxInput("genesis", 0, b"dummy", self.alice_public.to_hex())]
        invalid_tx = Transaction(inputs, outputs)

        success = self.mempool.add_transaction(invalid_tx, self.utxo_set)
        assert not success
        assert len(self.mempool) == 0

    def test_mempool_prevent_double_spending(self):
        """Test that double spending is prevented."""
        # First transaction
        tx1 = self.create_valid_transaction(
            self.alice_private, self.alice_public, "genesis:0",
            50, self.bob_address
        )

        # Second transaction trying to spend the same UTXO
        tx2 = self.create_valid_transaction(
            self.alice_private, self.alice_public, "genesis:0",
            60, self.charlie_address
        )

        # First should succeed
        assert self.mempool.add_transaction(tx1, self.utxo_set)

        # Second should be rejected as double spend
        assert not self.mempool.add_transaction(tx2, self.utxo_set)

        assert len(self.mempool) == 1
        assert self.mempool.has_transaction(tx1.tx_hash)
        assert not self.mempool.has_transaction(tx2.tx_hash)

    def test_mempool_remove_transaction(self):
        """Test removing transactions from mempool."""
        tx = self.create_valid_transaction(
            self.alice_private, self.alice_public, "genesis:0",
            70, self.bob_address
        )

        # Add and then remove
        self.mempool.add_transaction(tx, self.utxo_set)
        assert len(self.mempool) == 1

        removed = self.mempool.remove_transaction(tx.tx_hash)
        assert removed == tx
        assert len(self.mempool) == 0

        # After removal, the UTXO should be available again
        tx2 = self.create_valid_transaction(
            self.alice_private, self.alice_public, "genesis:0",
            60, self.charlie_address
        )
        assert self.mempool.add_transaction(tx2, self.utxo_set)

    def test_mempool_fee_prioritization(self):
        """Test fee-based transaction prioritization."""
        # Create transactions with different fees
        high_fee_tx = self.create_valid_transaction(
            self.alice_private, self.alice_public, "genesis:0",
            50, self.bob_address  # Fee: 100 - 50 = 50
        )

        low_fee_tx = self.create_valid_transaction(
            self.bob_private, self.bob_public, "genesis:1",
            45, self.charlie_address  # Fee: 50 - 45 = 5
        )

        # Add transactions
        self.mempool.add_transaction(low_fee_tx, self.utxo_set)
        self.mempool.add_transaction(high_fee_tx, self.utxo_set)

        # Get transactions by fee priority
        prioritized = self.mempool.get_transactions_by_fee(self.utxo_set)

        assert len(prioritized) == 2
        # High fee transaction should come first
        assert prioritized[0] == high_fee_tx
        assert prioritized[1] == low_fee_tx

    def test_mempool_age_prioritization(self):
        """Test age-based transaction prioritization."""
        # Create first transaction
        tx1 = self.create_valid_transaction(
            self.alice_private, self.alice_public, "genesis:0",
            70, self.bob_address
        )
        self.mempool.add_transaction(tx1, self.utxo_set)

        # Wait a bit
        time.sleep(0.01)

        # Create second transaction
        tx2 = self.create_valid_transaction(
            self.bob_private, self.bob_public, "genesis:1",
            40, self.charlie_address
        )
        self.mempool.add_transaction(tx2, self.utxo_set)

        # Get transactions by age
        by_age = self.mempool.get_transactions_by_age()

        assert len(by_age) == 2
        # Older transaction should come first
        assert by_age[0] == tx1
        assert by_age[1] == tx2

    def test_mempool_stats(self):
        """Test mempool statistics."""
        # Empty mempool
        stats = self.mempool.get_stats()
        assert stats['transaction_count'] == 0

        # Add transactions
        tx1 = self.create_valid_transaction(
            self.alice_private, self.alice_public, "genesis:0",
            70, self.bob_address
        )
        tx2 = self.create_valid_transaction(
            self.bob_private, self.bob_public, "genesis:1",
            40, self.charlie_address
        )

        self.mempool.add_transaction(tx1, self.utxo_set)
        self.mempool.add_transaction(tx2, self.utxo_set)

        stats = self.mempool.get_stats()
        assert stats['transaction_count'] == 2
        assert stats['spent_utxos'] == 2
        assert stats['average_inputs_per_tx'] == 1.0
        assert stats['average_outputs_per_tx'] == 1.0

    def test_mempool_clear(self):
        """Test clearing mempool."""
        tx = self.create_valid_transaction(
            self.alice_private, self.alice_public, "genesis:0",
            70, self.bob_address
        )
        self.mempool.add_transaction(tx, self.utxo_set)

        assert len(self.mempool) == 1

        cleared = self.mempool.clear()
        assert cleared == 1
        assert len(self.mempool) == 0