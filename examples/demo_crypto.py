#!/usr/bin/env python3
"""
Educational Blockchain - Cryptographic Primitives Demo

This demo script showcases the fundamental cryptographic building blocks
used in blockchain systems. Run this to see the concepts in action!

Usage:
    python examples/demo_crypto.py
"""

import sys
import os

# Add parent directory to path to import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crypto.hashing import hash_sha256, double_sha256, hash_to_hex, merkle_root, verify_proof_of_work
from crypto.signatures import generate_keypair, sign_message, verify_signature


def demo_hashing():
    """Demonstrate cryptographic hashing concepts."""
    print("=" * 60)
    print("CRYPTOGRAPHIC HASHING DEMONSTRATION")
    print("=" * 60)

    # Basic hashing
    print("\n1. Basic SHA-256 Hashing")
    print("-" * 40)
    message = "Hello, Blockchain!"
    hash_result = hash_to_hex(message)
    print(f"Message: '{message}'")
    print(f"SHA-256: {hash_result}")

    # Show deterministic nature
    print(f"Same message again: {hash_to_hex(message)}")
    print("Notice: Same input always produces the same hash!")

    # Show avalanche effect
    print(f"\nSlightly different: {hash_to_hex('Hello, Blockchain?')}")
    print("Notice: Small change completely changes the hash!")

    # Double hashing (like Bitcoin)
    print(f"\n2. Double SHA-256 (Bitcoin-style)")
    print("-" * 40)
    double_hash = double_sha256(message).hex()
    print(f"Double SHA-256: {double_hash}")

    # Merkle tree demonstration
    print(f"\n3. Merkle Tree Construction")
    print("-" * 40)
    transactions = [
        "Alice sends 10 coins to Bob",
        "Bob sends 5 coins to Charlie",
        "Charlie sends 3 coins to Alice",
        "Dave sends 7 coins to Eve"
    ]

    transaction_hashes = []
    for i, tx in enumerate(transactions):
        tx_hash = hash_sha256(tx)
        transaction_hashes.append(tx_hash)
        print(f"Transaction {i+1}: {tx}")
        print(f"  Hash: {tx_hash.hex()[:16]}...")

    root = merkle_root(transaction_hashes)
    print(f"\nMerkle Root: {root.hex()}")
    print("This single hash represents ALL transactions in the block!")


def demo_digital_signatures():
    """Demonstrate digital signature concepts."""
    print("\n\n" + "=" * 60)
    print("DIGITAL SIGNATURES DEMONSTRATION")
    print("=" * 60)

    # Generate Alice's wallet
    print("\n1. Creating Alice's Wallet")
    print("-" * 40)
    alice_private, alice_public = generate_keypair()
    alice_address = alice_public.to_address()
    print(f"Alice's address: {alice_address}")

    # Generate Bob's wallet
    print(f"\n2. Creating Bob's Wallet")
    print("-" * 40)
    bob_private, bob_public = generate_keypair()
    bob_address = bob_public.to_address()
    print(f"Bob's address: {bob_address}")

    # Alice creates a transaction
    print(f"\n3. Alice Creates a Transaction")
    print("-" * 40)
    transaction = f"Send 10 coins from {alice_address} to {bob_address}"
    print(f"Transaction: {transaction}")

    # Alice signs the transaction
    print(f"\n4. Alice Signs the Transaction")
    print("-" * 40)
    signature = sign_message(alice_private, transaction)
    print(f"Signature created: {len(signature)} bytes")

    # Network verifies Alice's signature
    print(f"\n5. Network Verifies Signature")
    print("-" * 40)
    is_valid = verify_signature(alice_public, transaction, signature)
    print(f"Signature valid: {is_valid}")
    print("The network can prove Alice authorized this transaction!")

    # Demonstrate tampering detection
    print(f"\n6. Detecting Tampering")
    print("-" * 40)
    tampered_transaction = f"Send 100 coins from {alice_address} to {bob_address}"
    print(f"Tampered transaction: {tampered_transaction}")
    is_tampered_valid = verify_signature(alice_public, tampered_transaction, signature)
    print(f"Tampered signature valid: {is_tampered_valid}")
    print("Tampering detected! The signature doesn't match.")

    # Demonstrate identity verification
    print(f"\n7. Identity Verification")
    print("-" * 40)
    print("Can Bob use Alice's signature? Let's see...")
    bob_tries_signature = verify_signature(bob_public, transaction, signature)
    print(f"Bob's public key with Alice's signature: {bob_tries_signature}")
    print("Bob cannot forge Alice's signature!")


def demo_proof_of_work():
    """Demonstrate proof of work concepts."""
    print("\n\n" + "=" * 60)
    print("PROOF OF WORK DEMONSTRATION")
    print("=" * 60)

    # Simulate mining
    print("\n1. Mining Simulation")
    print("-" * 40)

    block_data = "Block containing: Alice->Bob: 10 coins, Bob->Charlie: 5 coins"
    difficulty = 3  # Require 3 leading zeros

    print(f"Block data: {block_data}")
    print(f"Difficulty: {difficulty} (need {difficulty} leading zeros)")

    # Try different nonces until we find a valid hash
    nonce = 0
    while True:
        candidate = f"{block_data}:{nonce}"
        hash_result = hash_to_hex(candidate)

        if hash_result.startswith('0' * difficulty):
            print(f"\n✓ BLOCK MINED!")
            print(f"Nonce found: {nonce}")
            print(f"Valid hash: {hash_result}")
            print(f"Attempts required: {nonce + 1}")
            break

        if nonce % 10000 == 0:
            print(f"Tried nonce {nonce}, hash: {hash_result[:16]}...")

        nonce += 1

        # Safety limit for demo
        if nonce > 100000:
            print("Stopping demo at 100,000 attempts...")
            break

    # Verify the proof of work
    print(f"\n2. Proof Verification")
    print("-" * 40)
    verification = verify_proof_of_work(hash_result, difficulty)
    print(f"Proof of work valid: {verification}")
    print("Anyone can quickly verify the work was done!")


def main():
    """Run all demonstrations."""
    print("🔗 EDUCATIONAL BLOCKCHAIN - CRYPTOGRAPHIC FOUNDATION")
    print("This demo shows the building blocks that make blockchains secure!")

    try:
        demo_hashing()
        demo_digital_signatures()
        demo_proof_of_work()

        print("\n\n" + "=" * 60)
        print("DEMONSTRATION COMPLETE!")
        print("=" * 60)
        print("You've seen the core cryptographic concepts:")
        print("✓ Hashing - Data integrity and immutability")
        print("✓ Digital Signatures - Authentication and authorization")
        print("✓ Merkle Trees - Efficient transaction verification")
        print("✓ Proof of Work - Consensus and spam prevention")
        print("\nThese primitives combine to create secure, decentralized systems!")

    except ImportError as e:
        print(f"Error importing modules: {e}")
        print("Make sure you've installed dependencies: pip install -r requirements.txt")
    except Exception as e:
        print(f"Demo error: {e}")


if __name__ == "__main__":
    main()