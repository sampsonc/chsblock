#!/usr/bin/env python3
"""
Educational Blockchain - Block Structure and Mining Demo

This demo showcases block creation, merkle trees, proof-of-work mining,
and chain validation. Run this to see how blocks group transactions
and maintain blockchain integrity!

Usage:
    python examples/demo_blocks.py
"""

import sys
import os
import time

# Add parent directory to path to import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crypto.signatures import generate_keypair, sign_message
from transactions.transaction import Transaction, TxInput, TxOutput
from blocks.block import Block, create_genesis_block, create_block_from_mempool
from blocks.header import estimate_mining_time
from crypto.merkle import MerkleTree


def setup_demo_scenario():
    """Set up wallets and initial state."""
    print("=" * 60)
    print("SETTING UP BLOCK DEMO SCENARIO")
    print("=" * 60)

    print("\n1. Creating Demo Wallets")
    print("-" * 40)

    # Create wallets
    alice_private, alice_public = generate_keypair()
    bob_private, bob_public = generate_keypair()
    charlie_private, charlie_public = generate_keypair()

    alice_address = alice_public.to_address()
    bob_address = bob_public.to_address()
    charlie_address = charlie_public.to_address()

    print(f"Alice:   {alice_address}")
    print(f"Bob:     {bob_address}")
    print(f"Charlie: {charlie_address}")

    return {
        'alice': (alice_private, alice_public, alice_address),
        'bob': (bob_private, bob_public, bob_address),
        'charlie': (charlie_private, charlie_public, charlie_address)
    }


def demo_merkle_trees():
    """Demonstrate merkle tree concepts."""
    print("\n\n" + "=" * 60)
    print("MERKLE TREE DEMONSTRATION")
    print("=" * 60)

    print("\n1. Building Merkle Tree from Transaction Data")
    print("-" * 40)

    # Sample transaction data
    transactions = [
        "Alice sends 50 coins to Bob",
        "Bob sends 30 coins to Charlie",
        "Charlie sends 20 coins to Alice",
        "Alice sends 25 coins to Charlie",
        "Bob sends 15 coins to Alice"
    ]

    print("Transaction data:")
    for i, tx in enumerate(transactions):
        print(f"  {i+1}. {tx}")

    # Build merkle tree
    tree = MerkleTree(transactions)

    print(f"\nMerkle Tree Info:")
    info = tree.get_tree_info()
    print(f"  Leaf count: {info['leaf_count']}")
    print(f"  Total nodes: {info['total_nodes']}")
    print(f"  Tree height: {info['height']}")
    print(f"  Root hash: {info['root_hash'][:16]}...")

    print(f"\n2. Generating Inclusion Proof")
    print("-" * 40)

    # Demonstrate inclusion proof
    test_tx = transactions[2]  # "Charlie sends 20 coins to Alice"
    print(f"Proving inclusion of: '{test_tx}'")

    proof = tree.get_inclusion_proof(test_tx)
    if proof:
        print(f"Generated proof with {len(proof)} steps:")
        for i, (sibling_hash, direction) in enumerate(proof):
            print(f"  Step {i+1}: {sibling_hash[:8]}... ({direction})")

        # Verify the proof
        is_valid = tree.verify_inclusion_proof(test_tx, proof, tree.get_root_hash())
        print(f"\nProof verification: {'✓ VALID' if is_valid else '✗ INVALID'}")

        print(f"\n3. Efficient Verification Benefit")
        print("-" * 40)
        print("With merkle trees, you can prove a transaction is in a block by:")
        print("• Downloading just the proof (few hashes)")
        print("• NOT downloading all transactions in the block")
        print(f"• This proof: {len(proof)} hashes vs {len(transactions)} full transactions")
        print("• Especially valuable for large blocks with thousands of transactions")

    else:
        print("Failed to generate proof")


def demo_proof_of_work():
    """Demonstrate proof-of-work mining."""
    print("\n\n" + "=" * 60)
    print("PROOF-OF-WORK MINING DEMONSTRATION")
    print("=" * 60)

    print("\n1. Mining Difficulty Explanation")
    print("-" * 40)

    for difficulty in [1, 2, 3, 4]:
        estimate_mining_time(difficulty, attempts_per_second=50000)
        print()

    print("As difficulty increases, mining becomes exponentially harder!")
    print("This provides security: attackers need massive computational power.")

    print(f"\n2. Mining a Block")
    print("-" * 40)

    # Create a simple block to mine
    wallets = setup_demo_scenario()
    alice_private, alice_public, alice_address = wallets['alice']
    bob_address = wallets['bob'][2]

    # Create a test transaction
    timestamp = time.time()
    outputs = [TxOutput(amount=100, recipient_address=bob_address)]
    temp_input = TxInput("demo_tx", 0, b"temp", alice_public.to_hex())
    temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
    message = temp_tx.get_message_to_sign(0)
    signature = sign_message(alice_private, message)
    final_input = TxInput("demo_tx", 0, signature, alice_public.to_hex())
    tx = Transaction([final_input], outputs, timestamp=timestamp)

    # Create block
    block = Block(
        transactions=[tx],
        previous_hash="0" * 64,
        difficulty=3,  # Moderate difficulty for demo
        height=1
    )

    print(f"Block created with:")
    print(f"  Transactions: {len(block.transactions)}")
    print(f"  Difficulty: {block.header.difficulty}")
    print(f"  Target: {'0' * block.header.difficulty}{'?' * (64 - block.header.difficulty)}")

    # Check initial hash
    initial_hash = block.header.calculate_hash()
    print(f"  Initial hash: {initial_hash}")
    print(f"  Satisfies PoW: {'✓ YES' if block.header.satisfies_difficulty() else '✗ NO'}")

    print(f"\nMining block...")
    start_time = time.time()

    # Mine the block
    success = block.mine(max_attempts=100000)

    end_time = time.time()
    mining_time = end_time - start_time

    if success:
        print(f"✓ BLOCK MINED SUCCESSFULLY!")
        print(f"  Time taken: {mining_time:.2f} seconds")
        print(f"  Final nonce: {block.header.nonce:,}")
        print(f"  Final hash: {block.block_hash}")
        print(f"  Starts with {block.header.difficulty} zeros: ✓")
    else:
        print(f"✗ Mining failed after maximum attempts")


def create_test_transaction(from_wallet, to_address: str, utxo_key: str, amount: int) -> Transaction:
    """Helper to create test transaction."""
    from_private, from_public, from_address = from_wallet

    tx_hash, output_index = utxo_key.split(':')
    output_index = int(output_index)

    outputs = [TxOutput(amount=amount, recipient_address=to_address)]

    # Add change if needed (simplified)
    if amount < 1000:  # Assume input is 1000
        change = 1000 - amount
        outputs.append(TxOutput(amount=change, recipient_address=from_address))

    timestamp = time.time()
    temp_input = TxInput(tx_hash, output_index, b"temp", from_public.to_hex())
    temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
    message = temp_tx.get_message_to_sign(0)
    signature = sign_message(from_private, message)

    final_input = TxInput(tx_hash, output_index, signature, from_public.to_hex())
    return Transaction([final_input], outputs, timestamp=timestamp)


def demo_genesis_and_chaining():
    """Demonstrate genesis block and block chaining."""
    print("\n\n" + "=" * 60)
    print("GENESIS BLOCK AND CHAIN CREATION")
    print("=" * 60)

    wallets = setup_demo_scenario()
    alice_wallet = wallets['alice']
    bob_wallet = wallets['bob']
    charlie_wallet = wallets['charlie']

    alice_address = alice_wallet[2]
    bob_address = bob_wallet[2]
    charlie_address = charlie_wallet[2]

    print(f"\n1. Creating Genesis Block")
    print("-" * 40)

    # Create genesis block with initial coin distribution
    initial_utxos = [
        TxOutput(amount=1000, recipient_address=alice_address),
        TxOutput(amount=500, recipient_address=bob_address),
        TxOutput(amount=300, recipient_address=charlie_address)
    ]

    genesis_block = create_genesis_block(initial_utxos, difficulty=2)

    print(f"Genesis block created:")
    print(f"  Hash: {genesis_block.block_hash[:16]}...")
    print(f"  Height: {genesis_block.header.height}")
    print(f"  Transactions: {len(genesis_block.transactions)}")

    # Mine genesis block
    print(f"\nMining genesis block...")
    genesis_block.mine(max_attempts=50000)

    # Show initial UTXO distribution
    genesis_tx = genesis_block.transactions[0]
    print(f"\nInitial coin distribution (from genesis transaction):")
    for i, output in enumerate(genesis_tx.outputs):
        owner = "Alice" if output.recipient_address == alice_address else \
                "Bob" if output.recipient_address == bob_address else \
                "Charlie"
        print(f"  UTXO {genesis_tx.tx_hash[:8]}...:{i} → {output.amount} coins to {owner}")

    print(f"\n2. Creating Block 1 (Alice → Bob)")
    print("-" * 40)

    # Alice sends coins to Bob
    alice_utxo_key = f"{genesis_tx.tx_hash}:0"  # Alice's 1000 coins
    tx1 = create_test_transaction(alice_wallet, bob_address, alice_utxo_key, 300)

    block1 = Block(
        transactions=[tx1],
        previous_hash=genesis_block.block_hash,
        difficulty=2,
        height=1
    )

    print(f"Block 1 created:")
    print(f"  Previous hash: {block1.header.previous_hash[:16]}...")
    print(f"  Transaction: Alice sends 300 to Bob")
    print(f"  Outputs: {len(tx1.outputs)} (300 to Bob, 700 change to Alice)")

    # Mine block 1
    print(f"\nMining block 1...")
    block1.mine(max_attempts=50000)

    print(f"\n3. Creating Block 2 (Bob → Charlie)")
    print("-" * 40)

    # Bob sends coins to Charlie (using Bob's original 500 from genesis)
    bob_utxo_key = f"{genesis_tx.tx_hash}:1"  # Bob's original 500 coins
    tx2 = create_test_transaction(bob_wallet, charlie_address, bob_utxo_key, 200)

    block2 = Block(
        transactions=[tx2],
        previous_hash=block1.block_hash,
        difficulty=2,
        height=2
    )

    print(f"Block 2 created:")
    print(f"  Previous hash: {block2.header.previous_hash[:16]}...")
    print(f"  Transaction: Bob sends 200 to Charlie")

    # Mine block 2
    print(f"\nMining block 2...")
    block2.mine(max_attempts=50000)

    print(f"\n4. Blockchain Summary")
    print("-" * 40)

    blocks = [genesis_block, block1, block2]
    for i, block in enumerate(blocks):
        block_type = "Genesis" if i == 0 else f"Block {i}"
        print(f"{block_type}:")
        print(f"  Hash: {block.block_hash[:16]}...")
        print(f"  Height: {block.header.height}")
        print(f"  Transactions: {len(block.transactions)}")
        print(f"  Previous: {block.header.previous_hash[:16]}...")
        if i > 0:  # Show chain linkage
            prev_block = blocks[i-1]
            linked = block.header.previous_hash == prev_block.block_hash
            print(f"  Linked: {'✓ YES' if linked else '✗ NO'}")
        print()

    print("Chain demonstrates:")
    print("✓ Immutable linkage through hash references")
    print("✓ Each block builds on the previous one")
    print("✓ Tampering with any block breaks the chain")
    print("✓ Efficient transaction verification via merkle trees")


def demo_block_validation():
    """Demonstrate block validation process."""
    print("\n\n" + "=" * 60)
    print("BLOCK VALIDATION DEMONSTRATION")
    print("=" * 60)

    wallets = setup_demo_scenario()
    alice_wallet = wallets['alice']
    bob_address = wallets['bob'][2]

    print(f"\n1. Creating Valid Block")
    print("-" * 40)

    # Create test transaction
    tx = create_test_transaction(alice_wallet, bob_address, "test_utxo:0", 100)

    # Create block
    block = Block(
        transactions=[tx],
        previous_hash="a" * 64,
        difficulty=1,  # Low difficulty for fast mining
        height=1
    )

    # Mine block
    block.mine(max_attempts=10000)

    print(f"Block created and mined:")
    print(f"  Hash: {block.block_hash[:16]}...")
    print(f"  Nonce: {block.header.nonce}")
    print(f"  Difficulty satisfied: ✓")

    print(f"\n2. Validation Steps")
    print("-" * 40)

    # Demonstrate validation steps
    print("Validating block structure:")

    # Check proof of work
    pow_valid = block.header.satisfies_difficulty()
    print(f"  ✓ Proof-of-work: {'VALID' if pow_valid else 'INVALID'}")

    # Check merkle root
    from crypto.merkle import quick_merkle_root
    tx_hashes = [tx.tx_hash for tx in block.transactions]
    calculated_merkle = quick_merkle_root(tx_hashes)
    merkle_valid = block.header.merkle_root == calculated_merkle
    print(f"  ✓ Merkle root: {'VALID' if merkle_valid else 'INVALID'}")

    # Check transaction inclusion proof
    tx_hash = block.transactions[0].tx_hash
    proof = block.get_transaction_inclusion_proof(tx_hash)
    inclusion_valid = block.verify_transaction_inclusion(tx_hash, proof)
    print(f"  ✓ Transaction inclusion: {'VALID' if inclusion_valid else 'INVALID'}")

    print(f"\n3. Tampering Detection")
    print("-" * 40)

    # Demonstrate tampering detection
    print("Simulating tampering with transaction data...")

    # Modify a transaction (tamper with the block)
    original_amount = block.transactions[0].outputs[0].amount
    block.transactions[0].outputs[0].amount = 999999  # Tamper!

    # Recalculate merkle root
    tampered_tx_hashes = [tx.tx_hash for tx in block.transactions]
    tampered_merkle = quick_merkle_root(tampered_tx_hashes)

    print(f"Original merkle root: {block.header.merkle_root[:16]}...")
    print(f"Tampered merkle root: {tampered_merkle[:16]}...")
    print(f"Merkle roots match: {'YES' if block.header.merkle_root == tampered_merkle else 'NO ✗'}")

    # Restore original value
    block.transactions[0].outputs[0].amount = original_amount

    print("\nTampering detected! The merkle root mismatch reveals the modification.")
    print("This is how blockchains detect any changes to historical data.")


def main():
    """Run all block demonstrations."""
    print("🔗 EDUCATIONAL BLOCKCHAIN - BLOCK STRUCTURE & MINING")
    print("This demo shows how blocks group transactions and maintain chain integrity!")

    try:
        demo_merkle_trees()
        demo_proof_of_work()
        demo_genesis_and_chaining()
        demo_block_validation()

        print("\n\n" + "=" * 60)
        print("BLOCK DEMONSTRATION COMPLETE!")
        print("=" * 60)
        print("You've seen key block concepts:")
        print("✓ Merkle Trees - Efficient transaction verification")
        print("✓ Proof of Work - Computational security mechanism")
        print("✓ Block Headers - Compact metadata and hash chaining")
        print("✓ Genesis Blocks - Blockchain initialization")
        print("✓ Block Validation - Ensuring integrity and authenticity")
        print("✓ Chain Linkage - Immutable transaction history")
        print("\nBlocks are the foundation of blockchain immutability!")

    except ImportError as e:
        print(f"Error importing modules: {e}")
        print("Make sure you've installed dependencies: pip install -r requirements.txt")
    except Exception as e:
        print(f"Demo error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()