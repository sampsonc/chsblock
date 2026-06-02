"""
Memory pool (mempool) for pending transactions.

The mempool stores transactions that have been submitted to the network
but haven't been included in a block yet. Miners select transactions
from the mempool when creating new blocks.

Key concepts demonstrated:
- Transaction queue management
- Fee-based transaction prioritization
- Double-spending prevention
- Invalid transaction handling
"""

from typing import List, Dict, Set, Optional
from collections import defaultdict
import time

from .transaction import Transaction, TxOutput


class Mempool:
    """
    Memory pool for managing pending transactions.

    The mempool acts as a waiting area for transactions. It validates
    incoming transactions and provides methods for miners to select
    transactions for inclusion in blocks.
    """

    def __init__(self):
        # Dictionary mapping tx_hash -> Transaction
        self.pending_transactions: Dict[str, Transaction] = {}

        # Track which UTXOs are being spent by pending transactions
        # Maps "tx_hash:output_index" -> spending_tx_hash
        self.spent_utxos: Dict[str, str] = {}

        # Track when transactions were added (for age-based prioritization)
        self.transaction_timestamps: Dict[str, float] = {}

        print("[MEMPOOL] Initialized empty mempool")

    def add_transaction(self, transaction: Transaction, utxo_set: Dict[str, TxOutput]) -> bool:
        """
        Add a transaction to the mempool after validation.

        Args:
            transaction: Transaction to add
            utxo_set: Current UTXO set for validation

        Returns:
            True if transaction was added, False if rejected

        Note:
            The UTXO set passed should include confirmed UTXOs but
            exclude any UTXOs spent by transactions already in the mempool.
        """
        tx_hash = transaction.tx_hash

        print(f"[MEMPOOL] Adding transaction {tx_hash[:8]}...")

        # Check if transaction already exists
        if tx_hash in self.pending_transactions:
            print(f"[MEMPOOL] ✗ Transaction already in mempool")
            return False

        # Create effective UTXO set (excluding spent UTXOs from pending transactions)
        effective_utxo_set = self._get_effective_utxo_set(utxo_set)

        # Validate the transaction
        if not transaction.is_valid(effective_utxo_set):
            print(f"[MEMPOOL] ✗ Transaction validation failed")
            return False

        # Check for double-spending
        for input_ref in transaction.inputs:
            utxo_key = f"{input_ref.previous_tx_hash}:{input_ref.output_index}"

            if utxo_key in self.spent_utxos:
                existing_tx = self.spent_utxos[utxo_key]
                print(f"[MEMPOOL] ✗ Double spend detected!")
                print(f"[MEMPOOL]   UTXO {utxo_key} already spent by {existing_tx[:8]}...")
                return False

        # Add transaction to mempool
        self.pending_transactions[tx_hash] = transaction
        self.transaction_timestamps[tx_hash] = time.time()

        # Mark UTXOs as spent
        for input_ref in transaction.inputs:
            utxo_key = f"{input_ref.previous_tx_hash}:{input_ref.output_index}"
            self.spent_utxos[utxo_key] = tx_hash

        print(f"[MEMPOOL] ✓ Added transaction {tx_hash[:8]}... to mempool")
        print(f"[MEMPOOL] Mempool now contains {len(self.pending_transactions)} transactions")

        return True

    def _get_effective_utxo_set(self, base_utxo_set: Dict[str, TxOutput]) -> Dict[str, TxOutput]:
        """
        Create effective UTXO set excluding UTXOs spent by pending transactions.

        Args:
            base_utxo_set: Base UTXO set from confirmed transactions

        Returns:
            UTXO set with spent UTXOs removed
        """
        effective_utxo_set = base_utxo_set.copy()

        # Remove UTXOs that are spent by pending transactions
        for spent_utxo in self.spent_utxos.keys():
            if spent_utxo in effective_utxo_set:
                del effective_utxo_set[spent_utxo]

        return effective_utxo_set

    def remove_transaction(self, tx_hash: str) -> Optional[Transaction]:
        """
        Remove a transaction from the mempool.

        This is called when a transaction is included in a block
        or when it becomes invalid.

        Args:
            tx_hash: Hash of transaction to remove

        Returns:
            Removed transaction, or None if not found
        """
        if tx_hash not in self.pending_transactions:
            print(f"[MEMPOOL] Transaction {tx_hash[:8]}... not in mempool")
            return None

        transaction = self.pending_transactions[tx_hash]

        # Remove transaction
        del self.pending_transactions[tx_hash]
        del self.transaction_timestamps[tx_hash]

        # Free up the UTXOs
        for input_ref in transaction.inputs:
            utxo_key = f"{input_ref.previous_tx_hash}:{input_ref.output_index}"
            if utxo_key in self.spent_utxos and self.spent_utxos[utxo_key] == tx_hash:
                del self.spent_utxos[utxo_key]

        print(f"[MEMPOOL] Removed transaction {tx_hash[:8]}... from mempool")
        print(f"[MEMPOOL] Mempool now contains {len(self.pending_transactions)} transactions")

        return transaction

    def get_transactions_by_fee(self, utxo_set: Dict[str, TxOutput],
                                max_transactions: Optional[int] = None) -> List[Transaction]:
        """
        Get transactions sorted by fee per byte (highest first).

        Miners typically prioritize transactions with higher fees
        to maximize their rewards.

        Args:
            utxo_set: UTXO set to calculate transaction fees
            max_transactions: Maximum number of transactions to return

        Returns:
            List of transactions sorted by fee (highest first)
        """
        if not self.pending_transactions:
            return []

        print(f"[MEMPOOL] Selecting transactions by fee priority...")

        transactions_with_fees = []

        for tx_hash, transaction in self.pending_transactions.items():
            try:
                # Calculate fee for this transaction using the base UTXO set
                # (not the effective one, since we need the UTXOs this transaction spends)
                fee = transaction.calculate_fee(utxo_set)

                # Estimate transaction size (simplified)
                tx_size = len(transaction.inputs) * 150 + len(transaction.outputs) * 50

                # Calculate fee per byte
                fee_per_byte = fee / tx_size if tx_size > 0 else 0

                transactions_with_fees.append((transaction, fee, fee_per_byte))

            except Exception as e:
                print(f"[MEMPOOL] Error calculating fee for {tx_hash[:8]}...: {e}")
                # Skip transactions we can't calculate fees for

        # Sort by fee per byte (highest first)
        transactions_with_fees.sort(key=lambda x: x[2], reverse=True)

        # Extract just the transactions
        sorted_transactions = [tx for tx, fee, fee_per_byte in transactions_with_fees]

        # Apply limit if specified
        if max_transactions is not None:
            sorted_transactions = sorted_transactions[:max_transactions]

        print(f"[MEMPOOL] Selected {len(sorted_transactions)} transactions by fee priority")

        return sorted_transactions

    def get_transactions_by_age(self, max_transactions: Optional[int] = None) -> List[Transaction]:
        """
        Get transactions sorted by age (oldest first).

        Some systems prioritize older transactions to prevent
        starvation of low-fee transactions.

        Args:
            max_transactions: Maximum number of transactions to return

        Returns:
            List of transactions sorted by age (oldest first)
        """
        if not self.pending_transactions:
            return []

        print(f"[MEMPOOL] Selecting transactions by age priority...")

        # Sort by timestamp (oldest first)
        sorted_tx_hashes = sorted(
            self.transaction_timestamps.keys(),
            key=lambda tx_hash: self.transaction_timestamps[tx_hash]
        )

        transactions = [self.pending_transactions[tx_hash] for tx_hash in sorted_tx_hashes]

        # Apply limit if specified
        if max_transactions is not None:
            transactions = transactions[:max_transactions]

        print(f"[MEMPOOL] Selected {len(transactions)} transactions by age priority")

        return transactions

    def get_transaction(self, tx_hash: str) -> Optional[Transaction]:
        """
        Get a specific transaction from the mempool.

        Args:
            tx_hash: Transaction hash

        Returns:
            Transaction if found, None otherwise
        """
        return self.pending_transactions.get(tx_hash)

    def has_transaction(self, tx_hash: str) -> bool:
        """
        Check if a transaction is in the mempool.

        Args:
            tx_hash: Transaction hash

        Returns:
            True if transaction is in mempool
        """
        return tx_hash in self.pending_transactions

    def is_utxo_spent(self, tx_hash: str, output_index: int) -> bool:
        """
        Check if a UTXO is being spent by a pending transaction.

        Args:
            tx_hash: Transaction hash containing the output
            output_index: Output index

        Returns:
            True if UTXO is being spent by a pending transaction
        """
        utxo_key = f"{tx_hash}:{output_index}"
        return utxo_key in self.spent_utxos

    def clear(self) -> int:
        """
        Clear all pending transactions.

        Returns:
            Number of transactions removed
        """
        count = len(self.pending_transactions)

        self.pending_transactions.clear()
        self.spent_utxos.clear()
        self.transaction_timestamps.clear()

        print(f"[MEMPOOL] Cleared {count} transactions from mempool")

        return count

    def get_stats(self) -> Dict[str, any]:
        """
        Get mempool statistics.

        Returns:
            Dictionary with mempool statistics
        """
        if not self.pending_transactions:
            return {
                'transaction_count': 0,
                'oldest_transaction_age': 0,
                'spent_utxos': 0
            }

        current_time = time.time()
        oldest_timestamp = min(self.transaction_timestamps.values())
        oldest_age = current_time - oldest_timestamp

        return {
            'transaction_count': len(self.pending_transactions),
            'oldest_transaction_age': oldest_age,
            'spent_utxos': len(self.spent_utxos),
            'average_inputs_per_tx': sum(len(tx.inputs) for tx in self.pending_transactions.values()) / len(self.pending_transactions),
            'average_outputs_per_tx': sum(len(tx.outputs) for tx in self.pending_transactions.values()) / len(self.pending_transactions)
        }

    def __len__(self) -> int:
        """Return number of pending transactions."""
        return len(self.pending_transactions)

    def __str__(self) -> str:
        """Human-readable mempool summary."""
        return f"Mempool({len(self.pending_transactions)} transactions, {len(self.spent_utxos)} spent UTXOs)"

    def __repr__(self) -> str:
        return self.__str__()