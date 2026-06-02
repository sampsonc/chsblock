#!/usr/bin/env python3
"""
Educational Blockchain - Transaction System Demo

This demo showcases the UTXO model, transaction signing, validation,
and mempool functionality. Run this to see how blockchain transactions work!

Usage:
    python examples/demo_transactions.py
"""

import sys
import os
import time

# Add parent directory to path to import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crypto.signatures import generate_keypair, sign_message
from transactions.transaction import Transaction, TxInput, TxOutput
from transactions.mempool import Mempool


def setup_test_scenario():
    """Set up a test scenario with wallets and initial UTXOs."""
    print("=" * 60)
    print("SETTING UP TEST SCENARIO")
    print("=" * 60)

    # Create wallets for our users
    print("\n1. Creating Wallets")
    print("-" * 40)

    alice_private, alice_public = generate_keypair()
    bob_private, bob_public = generate_keypair()
    charlie_private, charlie_public = generate_keypair()
    dave_private, dave_public = generate_keypair()

    alice_address = alice_public.to_address()
    bob_address = bob_public.to_address()
    charlie_address = charlie_public.to_address()
    dave_address = dave_public.to_address()

    print(f"Alice's address:   {alice_address}")
    print(f"Bob's address:     {bob_address}")
    print(f"Charlie's address: {charlie_address}")
    print(f"Dave's address:    {dave_address}")

    # Create initial UTXO set (like a genesis block gave everyone some coins)
    print(f"\n2. Creating Initial UTXO Set (Genesis Block)")
    print("-" * 40)

    utxo_set = {
        "genesis:0": TxOutput(amount=1000, recipient_address=alice_address),   # Alice starts with 1000
        "genesis:1": TxOutput(amount=500, recipient_address=bob_address),     # Bob starts with 500
        "genesis:2": TxOutput(amount=300, recipient_address=charlie_address), # Charlie starts with 300
    }

    for utxo_key, utxo in utxo_set.items():
        owner = "Alice" if utxo.recipient_address == alice_address else \
                "Bob" if utxo.recipient_address == bob_address else \
                "Charlie" if utxo.recipient_address == charlie_address else "Unknown"
        print(f"{utxo_key}: {utxo.amount} coins → {owner}")

    return {
        'wallets': {
            'alice': (alice_private, alice_public, alice_address),
            'bob': (bob_private, bob_public, bob_address),
            'charlie': (charlie_private, charlie_public, charlie_address),
            'dave': (dave_private, dave_public, dave_address)
        },
        'utxo_set': utxo_set
    }


def create_signed_transaction(from_wallet, to_address: str, amount: int,
                             utxo_key: str, utxo_set: dict) -> Transaction:
    """Helper function to create a properly signed transaction."""
    from_private, from_public, from_address = from_wallet

    # Parse UTXO reference
    tx_hash, output_index = utxo_key.split(':')
    output_index = int(output_index)

    # Get the UTXO being spent
    utxo = utxo_set[utxo_key]
    input_amount = utxo.amount

    # Create outputs
    outputs = [TxOutput(amount=amount, recipient_address=to_address)]

    # Add change output if needed
    change = input_amount - amount
    if change > 0:
        outputs.append(TxOutput(amount=change, recipient_address=from_address))
        print(f"[DEMO] Adding change output: {change} back to sender")

    # Use fixed timestamp for consistency
    timestamp = time.time()

    # Create temporary transaction to get signing message
    temp_input = TxInput(
        previous_tx_hash=tx_hash,
        output_index=output_index,
        signature=b"temporary",
        public_key_hex=from_public.to_hex()
    )

    temp_tx = Transaction(inputs=[temp_input], outputs=outputs, timestamp=timestamp)
    message_to_sign = temp_tx.get_message_to_sign(0)

    print(f"[DEMO] Signing transaction message...")

    # Sign the message
    signature = sign_message(from_private, message_to_sign)

    # Create final transaction with real signature
    final_input = TxInput(
        previous_tx_hash=tx_hash,
        output_index=output_index,
        signature=signature,
        public_key_hex=from_public.to_hex()
    )

    final_tx = Transaction(inputs=[final_input], outputs=outputs, timestamp=timestamp)

    print(f"[DEMO] Created transaction {final_tx.tx_hash[:8]}...")

    return final_tx


def demo_basic_transaction(scenario):
    """Demonstrate basic transaction creation and validation."""
    print("\n\n" + "=" * 60)
    print("BASIC TRANSACTION DEMONSTRATION")
    print("=" * 60)

    wallets = scenario['wallets']
    utxo_set = scenario['utxo_set']

    print("\n1. Alice sends 300 coins to Dave")
    print("-" * 40)

    # Alice sends 300 to Dave
    alice_wallet = wallets['alice']
    dave_address = wallets['dave'][2]

    tx = create_signed_transaction(
        from_wallet=alice_wallet,
        to_address=dave_address,
        amount=300,
        utxo_key="genesis:0",
        utxo_set=utxo_set
    )

    print(f"Transaction hash: {tx.tx_hash}")
    print(f"Inputs: {len(tx.inputs)}")
    print(f"Outputs: {len(tx.outputs)}")

    # Calculate fee
    fee = tx.calculate_fee(utxo_set)
    print(f"Transaction fee: {fee} coins")

    # Validate the transaction
    print(f"\n2. Validating Transaction")
    print("-" * 40)

    is_valid = tx.is_valid(utxo_set)
    print(f"Transaction valid: {'✓ YES' if is_valid else '✗ NO'}")

    if is_valid:
        print("✓ All signatures are valid")
        print("✓ Sufficient funds available")
        print("✓ No double spending detected")

    return tx


def demo_transaction_validation(scenario):
    """Demonstrate transaction validation edge cases."""
    print("\n\n" + "=" * 60)
    print("TRANSACTION VALIDATION DEMONSTRATION")
    print("=" * 60)

    wallets = scenario['wallets']
    utxo_set = scenario['utxo_set']

    print("\n1. Testing Insufficient Funds")
    print("-" * 40)

    try:
        # Bob tries to send more than he has
        bob_wallet = wallets['bob']
        charlie_address = wallets['charlie'][2]

        # Bob has 500, tries to send 600
        invalid_tx = create_signed_transaction(
            from_wallet=bob_wallet,
            to_address=charlie_address,
            amount=600,  # More than Bob's 500!
            utxo_key="genesis:1",
            utxo_set=utxo_set
        )

        is_valid = invalid_tx.is_valid(utxo_set)
        print(f"Overspend transaction valid: {'✓ YES' if is_valid else '✗ NO (as expected)'}")

    except Exception as e:
        print(f"Error creating overspend transaction: {e}")

    print(f"\n2. Testing Invalid Signature")
    print("-" * 40)

    # Create a transaction but with wrong signature
    alice_private, alice_public, alice_address = wallets['alice']
    bob_private, bob_public, bob_address = wallets['bob']
    dave_address = wallets['dave'][2]

    # Create outputs
    outputs = [TxOutput(amount=200, recipient_address=dave_address)]

    # Create input with Alice's UTXO but Bob's signature (wrong!)
    temp_input = TxInput("genesis", 0, b"temp", alice_public.to_hex())
    temp_tx = Transaction([temp_input], outputs)
    message = temp_tx.get_message_to_sign(0)

    # Sign with BOB's key instead of Alice's (this should fail)
    wrong_signature = sign_message(bob_private, message)

    forged_input = TxInput(
        previous_tx_hash="genesis",
        output_index=0,
        signature=wrong_signature,
        public_key_hex=alice_public.to_hex()
    )

    forged_tx = Transaction([forged_input], outputs)
    is_valid = forged_tx.is_valid(utxo_set)

    print(f"Forged signature transaction valid: {'✓ YES' if is_valid else '✗ NO (as expected)'}")


def demo_mempool(scenario):
    """Demonstrate mempool functionality."""
    print("\n\n" + "=" * 60)
    print("MEMPOOL DEMONSTRATION")
    print("=" * 60)

    wallets = scenario['wallets']
    utxo_set = scenario['utxo_set']
    mempool = Mempool()

    print("\n1. Adding Valid Transactions to Mempool")
    print("-" * 40)

    # Create several transactions
    transactions = []

    # Alice → Dave: 250 coins (fee: 750)
    tx1 = create_signed_transaction(
        from_wallet=wallets['alice'],
        to_address=wallets['dave'][2],
        amount=250,
        utxo_key="genesis:0",
        utxo_set=utxo_set
    )
    transactions.append(("Alice→Dave (high fee)", tx1))

    # Bob → Charlie: 400 coins (fee: 100)
    tx2 = create_signed_transaction(
        from_wallet=wallets['bob'],
        to_address=wallets['charlie'][2],
        amount=400,
        utxo_key="genesis:1",
        utxo_set=utxo_set
    )
    transactions.append(("Bob→Charlie (low fee)", tx2))

    # Charlie → Dave: 250 coins (fee: 50)
    tx3 = create_signed_transaction(
        from_wallet=wallets['charlie'],
        to_address=wallets['dave'][2],
        amount=250,
        utxo_key="genesis:2",
        utxo_set=utxo_set
    )
    transactions.append(("Charlie→Dave (lower fee)", tx3))

    # Add transactions to mempool
    for desc, tx in transactions:
        success = mempool.add_transaction(tx, utxo_set)
        print(f"Added {desc}: {'✓' if success else '✗'}")

    print(f"\nMempool stats: {mempool}")

    print(f"\n2. Fee-based Transaction Prioritization")
    print("-" * 40)

    prioritized = mempool.get_transactions_by_fee(utxo_set, max_transactions=3)

    print("Transactions ordered by fee (highest first):")
    for i, tx in enumerate(prioritized):
        fee = tx.calculate_fee(utxo_set)
        print(f"{i+1}. {tx.tx_hash[:8]}... (fee: {fee} coins)")

    print(f"\n3. Age-based Transaction Prioritization")
    print("-" * 40)

    by_age = mempool.get_transactions_by_age()

    print("Transactions ordered by age (oldest first):")
    for i, tx in enumerate(by_age):
        print(f"{i+1}. {tx.tx_hash[:8]}...")

    print(f"\n4. Testing Double-spend Prevention")
    print("-" * 40)

    # Try to create another transaction spending Alice's UTXO
    try:
        double_spend_tx = create_signed_transaction(
            from_wallet=wallets['alice'],
            to_address=wallets['bob'][2],
            amount=100,
            utxo_key="genesis:0",  # Same UTXO as tx1!
            utxo_set=utxo_set
        )

        success = mempool.add_transaction(double_spend_tx, utxo_set)
        print(f"Double-spend transaction added: {'✓ YES' if success else '✗ NO (prevented!)'}")

    except Exception as e:
        print(f"Double-spend prevented: {e}")

    return mempool


def demo_utxo_tracking(scenario, mempool):
    """Demonstrate UTXO tracking and updates."""
    print("\n\n" + "=" * 60)
    print("UTXO TRACKING DEMONSTRATION")
    print("=" * 60)

    print("\n1. Original UTXO Set")
    print("-" * 40)

    utxo_set = scenario['utxo_set']

    for utxo_key, utxo in utxo_set.items():
        is_spent = mempool.is_utxo_spent(*utxo_key.split(':'))
        status = "SPENT" if is_spent else "UNSPENT"
        print(f"{utxo_key}: {utxo.amount} coins → {status}")

    print(f"\n2. Simulating Block Creation")
    print("-" * 40)

    # Get transactions from mempool (miner would do this)
    selected_transactions = mempool.get_transactions_by_fee(utxo_set, max_transactions=2)

    print(f"Miner selects {len(selected_transactions)} transactions for new block:")
    for tx in selected_transactions:
        fee = tx.calculate_fee(utxo_set)
        print(f"  - {tx.tx_hash[:8]}... (fee: {fee})")

    # Simulate processing these transactions (updating UTXO set)
    new_utxo_set = utxo_set.copy()

    for tx in selected_transactions:
        # Remove spent UTXOs
        for input_ref in tx.inputs:
            spent_key = f"{input_ref.previous_tx_hash}:{input_ref.output_index}"
            if spent_key in new_utxo_set:
                del new_utxo_set[spent_key]
                print(f"  Spent UTXO: {spent_key}")

        # Add new UTXOs
        for i, output in enumerate(tx.outputs):
            new_key = f"{tx.tx_hash}:{i}"
            new_utxo_set[new_key] = output
            print(f"  Created UTXO: {new_key} → {output.amount} coins")

        # Remove from mempool
        mempool.remove_transaction(tx.tx_hash)

    print(f"\n3. Updated UTXO Set After Block")
    print("-" * 40)

    for utxo_key, utxo in new_utxo_set.items():
        print(f"{utxo_key}: {utxo.amount} coins")

    print(f"\nMempool after block: {mempool}")


def main():
    """Run all transaction demonstrations."""
    print("🔗 EDUCATIONAL BLOCKCHAIN - TRANSACTION SYSTEM")
    print("This demo shows how blockchain transactions work using the UTXO model!")

    try:
        # Set up test scenario
        scenario = setup_test_scenario()

        # Demonstrate basic transactions
        demo_basic_transaction(scenario)

        # Show validation edge cases
        demo_transaction_validation(scenario)

        # Show mempool functionality
        mempool = demo_mempool(scenario)

        # Show UTXO tracking
        demo_utxo_tracking(scenario, mempool)

        print("\n\n" + "=" * 60)
        print("TRANSACTION DEMONSTRATION COMPLETE!")
        print("=" * 60)
        print("You've seen key transaction concepts:")
        print("✓ UTXO Model - Unspent transaction outputs")
        print("✓ Digital Signatures - Proving ownership")
        print("✓ Transaction Validation - Preventing fraud")
        print("✓ Mempool Management - Pending transaction queue")
        print("✓ Fee Prioritization - Miner incentives")
        print("✓ Double-spend Prevention - Security")
        print("\nThese concepts ensure secure, verifiable value transfer!")

    except ImportError as e:
        print(f"Error importing modules: {e}")
        print("Make sure you've installed dependencies: pip install -r requirements.txt")
    except Exception as e:
        print(f"Demo error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()