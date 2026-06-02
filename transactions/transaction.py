"""
Transaction structure and validation for the educational blockchain.

This module implements the core transaction system using the UTXO
(Unspent Transaction Output) model, similar to Bitcoin. Each transaction
consumes previous outputs and creates new outputs.

Key concepts demonstrated:
- Transaction inputs reference previous outputs
- Digital signatures prove ownership
- Transaction outputs specify new ownership
- Balance is calculated from unspent outputs
"""

import time
import json
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, asdict

from crypto.hashing import hash_sha256, hash_to_hex
from crypto.signatures import PublicKey, verify_signature


@dataclass
class TxInput:
    """
    Transaction input - references a previous transaction output.

    In the UTXO model, you can only spend money that was previously
    sent to you. Each input points to a specific output from a previous
    transaction and provides a signature proving you own it.
    """
    # Hash of the transaction containing the output being spent
    previous_tx_hash: str

    # Index of the output being spent in that transaction
    output_index: int

    # Digital signature proving ownership of the referenced output
    signature: bytes

    # Public key of the spender (derived address must match output)
    public_key_hex: str

    def __post_init__(self):
        print(f"[TX] Created input spending {self.previous_tx_hash[:8]}...:{self.output_index}")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'previous_tx_hash': self.previous_tx_hash,
            'output_index': self.output_index,
            'signature': self.signature.hex(),
            'public_key_hex': self.public_key_hex
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TxInput':
        """Create from dictionary."""
        return cls(
            previous_tx_hash=data['previous_tx_hash'],
            output_index=data['output_index'],
            signature=bytes.fromhex(data['signature']),
            public_key_hex=data['public_key_hex']
        )


@dataclass
class TxOutput:
    """
    Transaction output - specifies amount and recipient.

    Outputs define where money is going and how much. The recipient
    is specified by their address (derived from their public key).
    """
    # Amount being sent (in smallest units, like satoshis)
    amount: int

    # Address of the recipient (derived from their public key)
    recipient_address: str

    def __post_init__(self):
        if self.amount <= 0:
            raise ValueError("Transaction amount must be positive")
        print(f"[TX] Created output: {self.amount} to {self.recipient_address[:8]}...")

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'amount': self.amount,
            'recipient_address': self.recipient_address
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'TxOutput':
        """Create from dictionary."""
        return cls(
            amount=data['amount'],
            recipient_address=data['recipient_address']
        )


class Transaction:
    """
    A blockchain transaction representing a transfer of value.

    Transactions follow the UTXO model:
    1. Inputs reference previous transaction outputs
    2. Inputs are "spent" and can never be used again
    3. Outputs create new unspent amounts for recipients
    4. Total input amount must equal total output amount (minus fees)
    """

    def __init__(self, inputs: List[TxInput], outputs: List[TxOutput],
                 timestamp: Optional[float] = None):
        """
        Create a new transaction.

        Args:
            inputs: List of transaction inputs (what's being spent)
            outputs: List of transaction outputs (where money is going)
            timestamp: Unix timestamp (defaults to current time)
        """
        self.inputs = inputs
        self.outputs = outputs
        self.timestamp = timestamp or time.time()
        self.tx_hash = self._calculate_hash()

        print(f"[TX] Created transaction {self.tx_hash[:8]}...")
        print(f"[TX] Inputs: {len(inputs)}, Outputs: {len(outputs)}")

    def _calculate_hash(self) -> str:
        """
        Calculate unique hash for this transaction.

        The transaction hash serves as its unique identifier and is
        used to reference this transaction from future inputs.
        """
        # Create deterministic representation
        tx_data = {
            'inputs': [inp.to_dict() for inp in self.inputs],
            'outputs': [out.to_dict() for out in self.outputs],
            'timestamp': self.timestamp
        }

        # Convert to JSON and hash
        json_str = json.dumps(tx_data, sort_keys=True, separators=(',', ':'))
        return hash_to_hex(json_str)

    def get_message_to_sign(self, input_index: int) -> str:
        """
        Create the message that should be signed for a specific input.

        For security, we don't sign the entire transaction (which would
        include signatures). Instead, we sign just the spending intent
        without the signature data.

        Args:
            input_index: Index of the input being signed

        Returns:
            Message string to be signed
        """
        if input_index >= len(self.inputs):
            raise IndexError(f"Input index {input_index} out of range")

        input_to_sign = self.inputs[input_index]

        # Message includes what we're spending and where money is going
        message_data = {
            'spending': {
                'tx_hash': input_to_sign.previous_tx_hash,
                'output_index': input_to_sign.output_index
            },
            'outputs': [out.to_dict() for out in self.outputs],
            'timestamp': self.timestamp
        }

        return json.dumps(message_data, sort_keys=True, separators=(',', ':'))

    def calculate_input_amount(self, utxo_set: Dict[str, TxOutput]) -> int:
        """
        Calculate total amount from all inputs using the UTXO set.

        Args:
            utxo_set: Dictionary mapping "tx_hash:output_index" -> TxOutput

        Returns:
            Total input amount

        Raises:
            ValueError: If any input references non-existent UTXO
        """
        total_input = 0

        for input_ref in self.inputs:
            utxo_key = f"{input_ref.previous_tx_hash}:{input_ref.output_index}"

            if utxo_key not in utxo_set:
                raise ValueError(f"UTXO not found: {utxo_key}")

            utxo = utxo_set[utxo_key]
            total_input += utxo.amount

            print(f"[TX] Input {utxo_key}: {utxo.amount} units")

        print(f"[TX] Total input amount: {total_input}")
        return total_input

    def calculate_output_amount(self) -> int:
        """Calculate total amount being sent to recipients."""
        total_output = sum(output.amount for output in self.outputs)
        print(f"[TX] Total output amount: {total_output}")
        return total_output

    def calculate_fee(self, utxo_set: Dict[str, TxOutput]) -> int:
        """
        Calculate transaction fee.

        Fee = Total Input Amount - Total Output Amount
        Miners collect fees as incentive to include transactions.

        Args:
            utxo_set: UTXO set to calculate input amounts

        Returns:
            Transaction fee
        """
        input_total = self.calculate_input_amount(utxo_set)
        output_total = self.calculate_output_amount()
        fee = input_total - output_total

        print(f"[TX] Transaction fee: {fee}")
        return fee

    def validate_signatures(self, utxo_set: Dict[str, TxOutput]) -> bool:
        """
        Validate all input signatures.

        For each input, we verify:
        1. The signature was created with the claimed public key
        2. The public key corresponds to the address that owns the UTXO

        Args:
            utxo_set: UTXO set to verify ownership

        Returns:
            True if all signatures are valid
        """
        print(f"[TX] Validating {len(self.inputs)} input signatures...")

        for i, input_ref in enumerate(self.inputs):
            # Get the UTXO being spent
            utxo_key = f"{input_ref.previous_tx_hash}:{input_ref.output_index}"

            if utxo_key not in utxo_set:
                print(f"[TX] ✗ UTXO not found: {utxo_key}")
                return False

            utxo = utxo_set[utxo_key]

            # Load public key and verify it owns the UTXO
            try:
                from crypto.signatures import load_public_key_from_hex
                public_key = load_public_key_from_hex(input_ref.public_key_hex)
                expected_address = public_key.to_address()

                if expected_address != utxo.recipient_address:
                    print(f"[TX] ✗ Address mismatch for input {i}")
                    print(f"[TX]   Expected: {utxo.recipient_address}")
                    print(f"[TX]   Got: {expected_address}")
                    return False

                # Verify signature
                message = self.get_message_to_sign(i)
                is_valid = verify_signature(public_key, message, input_ref.signature)

                if not is_valid:
                    print(f"[TX] ✗ Invalid signature for input {i}")
                    return False

                print(f"[TX] ✓ Input {i} signature valid")

            except Exception as e:
                print(f"[TX] ✗ Error validating input {i}: {e}")
                return False

        print(f"[TX] ✓ All signatures valid")
        return True

    def validate_amounts(self, utxo_set: Dict[str, TxOutput]) -> bool:
        """
        Validate transaction amounts.

        Checks:
        1. All outputs have positive amounts
        2. Total input >= total output (fee can be zero or positive)
        3. No integer overflow

        Args:
            utxo_set: UTXO set to calculate input amounts

        Returns:
            True if amounts are valid
        """
        print(f"[TX] Validating transaction amounts...")

        # Check output amounts are positive
        for i, output in enumerate(self.outputs):
            if output.amount <= 0:
                print(f"[TX] ✗ Output {i} has non-positive amount: {output.amount}")
                return False

        try:
            input_total = self.calculate_input_amount(utxo_set)
            output_total = self.calculate_output_amount()

            if input_total < output_total:
                print(f"[TX] ✗ Insufficient funds: {input_total} < {output_total}")
                return False

            fee = input_total - output_total
            if fee < 0:
                print(f"[TX] ✗ Negative fee: {fee}")
                return False

            print(f"[TX] ✓ Amounts valid (fee: {fee})")
            return True

        except Exception as e:
            print(f"[TX] ✗ Error validating amounts: {e}")
            return False

    def is_valid(self, utxo_set: Dict[str, TxOutput]) -> bool:
        """
        Perform complete transaction validation.

        Args:
            utxo_set: UTXO set for validation

        Returns:
            True if transaction is completely valid
        """
        print(f"[TX] Validating transaction {self.tx_hash[:8]}...")

        # Check basic structure
        if not self.inputs:
            print(f"[TX] ✗ No inputs")
            return False

        if not self.outputs:
            print(f"[TX] ✗ No outputs")
            return False

        # Validate amounts
        if not self.validate_amounts(utxo_set):
            return False

        # Validate signatures
        if not self.validate_signatures(utxo_set):
            return False

        print(f"[TX] ✓ Transaction {self.tx_hash[:8]}... is VALID")
        return True

    def to_dict(self) -> Dict[str, Any]:
        """Convert transaction to dictionary for serialization."""
        return {
            'tx_hash': self.tx_hash,
            'inputs': [inp.to_dict() for inp in self.inputs],
            'outputs': [out.to_dict() for out in self.outputs],
            'timestamp': self.timestamp
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Transaction':
        """Create transaction from dictionary."""
        inputs = [TxInput.from_dict(inp_data) for inp_data in data['inputs']]
        outputs = [TxOutput.from_dict(out_data) for out_data in data['outputs']]

        tx = cls(inputs, outputs, data['timestamp'])

        # Verify hash matches
        if tx.tx_hash != data['tx_hash']:
            raise ValueError("Transaction hash mismatch")

        return tx

    def __str__(self) -> str:
        """Human-readable transaction summary."""
        return f"Transaction({self.tx_hash[:8]}..., inputs={len(self.inputs)}, outputs={len(self.outputs)})"

    def __repr__(self) -> str:
        return self.__str__()


def create_transaction_helper(from_private, from_public, utxo_hash: str, utxo_index: int,
                            amount: int, to_address: str, utxo_set) -> Transaction:
    """
    Helper function to create and sign a transaction.

    Args:
        from_private: Private key for signing
        from_public: Public key of sender
        utxo_hash: Hash of transaction containing UTXO to spend
        utxo_index: Index of UTXO in that transaction
        amount: Amount to send
        to_address: Recipient address
        utxo_set: UTXO set for validation

    Returns:
        Signed transaction ready to broadcast
    """
    from crypto.signatures import sign_message

    # Create output
    output = TxOutput(amount, to_address)

    # Use fixed timestamp for consistency
    timestamp = time.time()

    # Create temporary transaction to get signing message
    temp_input = TxInput(utxo_hash, utxo_index, b"temp", from_public.to_hex())
    temp_tx = Transaction([temp_input], [output], timestamp)

    # Get message to sign and sign it
    message = temp_tx.get_message_to_sign(0)
    signature = sign_message(from_private, message)

    # Create final transaction with real signature
    final_input = TxInput(utxo_hash, utxo_index, signature, from_public.to_hex())
    return Transaction([final_input], [output], timestamp)