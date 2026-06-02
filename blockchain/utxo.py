"""
UTXO (Unspent Transaction Output) set management for the educational blockchain.

The UTXO set tracks all spendable outputs across the entire blockchain,
providing efficient validation and balance calculations without scanning
the entire chain history.

Key concepts demonstrated:
- UTXO model vs account model
- Efficient transaction validation
- State management across blocks
- Balance calculation without accounts
"""

from typing import Dict, Set, List, Optional, Tuple
import json

from transactions.transaction import Transaction, TxOutput


class UTXOSet:
    """
    Manages the complete set of unspent transaction outputs.

    The UTXO set is the current "state" of the blockchain - it contains
    all outputs that can be spent. This allows for efficient validation
    without scanning the entire blockchain history.
    """

    def __init__(self):
        """Initialize empty UTXO set."""
        # Maps "tx_hash:output_index" -> TxOutput
        self.utxos: Dict[str, TxOutput] = {}

        print("[UTXO] Initialized empty UTXO set")

    def add_utxo(self, tx_hash: str, output_index: int, output: TxOutput) -> None:
        """
        Add a new UTXO to the set.

        Args:
            tx_hash: Transaction hash containing the output
            output_index: Index of output within transaction
            output: The unspent output
        """
        utxo_key = f"{tx_hash}:{output_index}"

        if utxo_key in self.utxos:
            print(f"[UTXO] Warning: UTXO {utxo_key} already exists, overwriting")

        self.utxos[utxo_key] = output
        print(f"[UTXO] Added UTXO {utxo_key}: {output.amount} to {output.recipient_address[:8]}...")

    def remove_utxo(self, tx_hash: str, output_index: int) -> Optional[TxOutput]:
        """
        Remove (spend) a UTXO from the set.

        Args:
            tx_hash: Transaction hash containing the output
            output_index: Index of output within transaction

        Returns:
            The removed UTXO, or None if not found
        """
        utxo_key = f"{tx_hash}:{output_index}"

        if utxo_key not in self.utxos:
            print(f"[UTXO] Warning: Attempted to spend non-existent UTXO {utxo_key}")
            return None

        utxo = self.utxos[utxo_key]
        del self.utxos[utxo_key]

        print(f"[UTXO] Spent UTXO {utxo_key}: {utxo.amount} from {utxo.recipient_address[:8]}...")

        return utxo

    def has_utxo(self, tx_hash: str, output_index: int) -> bool:
        """
        Check if a UTXO exists in the set.

        Args:
            tx_hash: Transaction hash
            output_index: Output index

        Returns:
            True if UTXO exists and is unspent
        """
        utxo_key = f"{tx_hash}:{output_index}"
        return utxo_key in self.utxos

    def get_utxo(self, tx_hash: str, output_index: int) -> Optional[TxOutput]:
        """
        Get a UTXO from the set.

        Args:
            tx_hash: Transaction hash
            output_index: Output index

        Returns:
            The UTXO if it exists, None otherwise
        """
        utxo_key = f"{tx_hash}:{output_index}"
        return self.utxos.get(utxo_key)

    def apply_transaction(self, transaction: Transaction) -> bool:
        """
        Apply a transaction to the UTXO set.

        This removes spent UTXOs (inputs) and adds new UTXOs (outputs).
        Used when adding confirmed transactions to the blockchain.

        Args:
            transaction: Transaction to apply

        Returns:
            True if transaction was applied successfully

        Raises:
            ValueError: If transaction tries to spend non-existent UTXOs
        """
        print(f"[UTXO] Applying transaction {transaction.tx_hash[:8]}...")

        # Verify all inputs exist before making any changes
        for tx_input in transaction.inputs:
            if not self.has_utxo(tx_input.previous_tx_hash, tx_input.output_index):
                error_msg = f"Transaction {transaction.tx_hash[:8]}... references non-existent UTXO {tx_input.previous_tx_hash[:8]}...:{tx_input.output_index}"
                print(f"[UTXO] ✗ {error_msg}")
                raise ValueError(error_msg)

        # Remove spent UTXOs (inputs)
        for tx_input in transaction.inputs:
            self.remove_utxo(tx_input.previous_tx_hash, tx_input.output_index)

        # Add new UTXOs (outputs)
        for i, tx_output in enumerate(transaction.outputs):
            self.add_utxo(transaction.tx_hash, i, tx_output)

        print(f"[UTXO] ✓ Transaction {transaction.tx_hash[:8]}... applied successfully")
        return True

    def validate_transaction(self, transaction: Transaction) -> bool:
        """
        Validate a transaction against the current UTXO set.

        Checks:
        1. All inputs reference existing UTXOs
        2. Input amounts >= output amounts (allowing fees)
        3. No double-spending

        Args:
            transaction: Transaction to validate

        Returns:
            True if transaction is valid against current UTXO set
        """
        print(f"[UTXO] Validating transaction {transaction.tx_hash[:8]}... against UTXO set")

        # Check all inputs exist
        total_input = 0
        for tx_input in transaction.inputs:
            utxo = self.get_utxo(tx_input.previous_tx_hash, tx_input.output_index)
            if utxo is None:
                print(f"[UTXO] ✗ Input references non-existent UTXO: {tx_input.previous_tx_hash[:8]}...:{tx_input.output_index}")
                return False

            total_input += utxo.amount

        # Check amounts balance
        total_output = sum(output.amount for output in transaction.outputs)

        if total_input < total_output:
            print(f"[UTXO] ✗ Insufficient input amount: {total_input} < {total_output}")
            return False

        fee = total_input - total_output
        print(f"[UTXO] ✓ Transaction valid: input={total_input}, output={total_output}, fee={fee}")
        return True

    def get_balance(self, address: str) -> int:
        """
        Calculate balance for an address.

        Sums all UTXOs belonging to the given address.

        Args:
            address: Address to calculate balance for

        Returns:
            Total balance in smallest units
        """
        balance = 0
        utxo_count = 0

        for utxo_key, utxo in self.utxos.items():
            if utxo.recipient_address == address:
                balance += utxo.amount
                utxo_count += 1

        print(f"[UTXO] Address {address[:8]}... balance: {balance} ({utxo_count} UTXOs)")
        return balance

    def get_utxos_for_address(self, address: str) -> List[Tuple[str, TxOutput]]:
        """
        Get all UTXOs for a specific address.

        Args:
            address: Address to find UTXOs for

        Returns:
            List of (utxo_key, utxo_output) tuples
        """
        utxos = []

        for utxo_key, utxo in self.utxos.items():
            if utxo.recipient_address == address:
                utxos.append((utxo_key, utxo))

        print(f"[UTXO] Found {len(utxos)} UTXOs for address {address[:8]}...")
        return utxos

    def get_total_supply(self) -> int:
        """
        Calculate total coin supply.

        Sums all UTXOs to get total coins in circulation.

        Returns:
            Total coin supply
        """
        total = sum(utxo.amount for utxo in self.utxos.values())
        print(f"[UTXO] Total coin supply: {total}")
        return total

    def copy(self) -> 'UTXOSet':
        """
        Create a deep copy of the UTXO set.

        Returns:
            New UTXOSet with same contents
        """
        new_set = UTXOSet()

        for utxo_key, utxo in self.utxos.items():
            tx_hash, output_index = utxo_key.split(':')
            new_set.add_utxo(tx_hash, int(output_index), utxo)

        print(f"[UTXO] Created copy with {len(new_set.utxos)} UTXOs")
        return new_set

    def revert_transaction(self, transaction: Transaction) -> None:
        """
        Revert a transaction (opposite of apply_transaction).

        This adds back spent UTXOs and removes created UTXOs.
        Used during blockchain reorganization.

        Args:
            transaction: Transaction to revert

        Note:
            This requires the original UTXOs to be provided somehow.
            In practice, you'd need to store them or recalculate from chain.
        """
        print(f"[UTXO] Reverting transaction {transaction.tx_hash[:8]}...")

        # Remove UTXOs created by this transaction (outputs)
        for i in range(len(transaction.outputs)):
            self.remove_utxo(transaction.tx_hash, i)

        # Note: Adding back spent UTXOs requires the original UTXOs
        # This is a simplified implementation - production systems
        # would need to track this information
        print(f"[UTXO] ⚠️  Transaction reverted (spent UTXOs not restored - requires original UTXO data)")

    def get_statistics(self) -> Dict[str, any]:
        """
        Get UTXO set statistics.

        Returns:
            Dictionary with UTXO set statistics
        """
        if not self.utxos:
            return {
                'total_utxos': 0,
                'total_value': 0,
                'unique_addresses': 0,
                'average_utxo_value': 0
            }

        total_utxos = len(self.utxos)
        total_value = sum(utxo.amount for utxo in self.utxos.values())
        unique_addresses = len(set(utxo.recipient_address for utxo in self.utxos.values()))
        average_utxo_value = total_value / total_utxos if total_utxos > 0 else 0

        stats = {
            'total_utxos': total_utxos,
            'total_value': total_value,
            'unique_addresses': unique_addresses,
            'average_utxo_value': average_utxo_value
        }

        print(f"[UTXO] Statistics: {stats}")
        return stats

    def to_dict(self) -> Dict[str, any]:
        """
        Convert UTXO set to dictionary for serialization.

        Returns:
            Dictionary representation
        """
        return {
            'utxos': {
                utxo_key: utxo.to_dict()
                for utxo_key, utxo in self.utxos.items()
            }
        }

    @classmethod
    def from_dict(cls, data: Dict[str, any]) -> 'UTXOSet':
        """
        Create UTXO set from dictionary.

        Args:
            data: Dictionary representation

        Returns:
            Reconstructed UTXO set
        """
        utxo_set = cls()

        for utxo_key, utxo_data in data['utxos'].items():
            tx_hash, output_index = utxo_key.split(':')
            utxo = TxOutput.from_dict(utxo_data)
            utxo_set.add_utxo(tx_hash, int(output_index), utxo)

        return utxo_set

    def clear(self) -> int:
        """
        Clear all UTXOs.

        Returns:
            Number of UTXOs removed
        """
        count = len(self.utxos)
        self.utxos.clear()

        print(f"[UTXO] Cleared {count} UTXOs")
        return count

    def __len__(self) -> int:
        """Return number of UTXOs."""
        return len(self.utxos)

    def __contains__(self, utxo_key: str) -> bool:
        """Check if UTXO key exists."""
        return utxo_key in self.utxos

    def __str__(self) -> str:
        """Human-readable UTXO set summary."""
        total_value = sum(utxo.amount for utxo in self.utxos.values())
        unique_addresses = len(set(utxo.recipient_address for utxo in self.utxos.values()))

        return f"UTXOSet({len(self.utxos)} UTXOs, {total_value} total value, {unique_addresses} addresses)"

    def __repr__(self) -> str:
        return self.__str__()


def create_utxo_set_from_genesis(genesis_transaction: Transaction) -> UTXOSet:
    """
    Create initial UTXO set from genesis transaction.

    Args:
        genesis_transaction: The genesis transaction

    Returns:
        UTXO set containing only genesis outputs
    """
    print(f"[UTXO] Creating UTXO set from genesis transaction {genesis_transaction.tx_hash[:8]}...")

    utxo_set = UTXOSet()

    # Add all genesis outputs as UTXOs
    for i, output in enumerate(genesis_transaction.outputs):
        utxo_set.add_utxo(genesis_transaction.tx_hash, i, output)

    print(f"[UTXO] ✓ Genesis UTXO set created with {len(utxo_set)} UTXOs")
    return utxo_set