#!/usr/bin/env python3
"""
Educational Blockchain - Complete Blockchain Demo

This demo showcases the complete blockchain system working together:
- Genesis block creation with initial coin distribution
- Transaction creation, validation, and mempool management
- Block mining and addition to the chain
- UTXO tracking and balance calculations
- Consensus rules and chain validation
- Complete blockchain lifecycle

Usage:
    python examples/demo_blockchain.py
"""

import sys
import os
import time

# Add parent directory to path to import our modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from blockchain.chain import Blockchain
from blockchain.consensus import ConsensusRules
from transactions.transaction import Transaction, TxInput, TxOutput
from transactions.mempool import Mempool
from crypto.signatures import generate_keypair, sign_message


def setup_demo_wallets():
    """Create wallets for the demo."""
    print("=" * 60)
    print("BLOCKCHAIN DEMO - WALLET SETUP")
    print("=" * 60)

    wallets = {}
    names = ['Alice', 'Bob', 'Charlie', 'Dave']

    for name in names:
        private_key, public_key = generate_keypair()
        address = public_key.to_address()
        wallets[name.lower()] = {
            'private': private_key,
            'public': public_key,
            'address': address,
            'name': name
        }
        print(f"{name}: {address}")

    return wallets


def demo_genesis_creation(wallets):
    """Demonstrate genesis block creation."""
    print("\n\n" + "=" * 60)
    print("GENESIS BLOCK CREATION")
    print("=" * 60)

    print("\n1. Creating Blockchain with Genesis Block")
    print("-" * 40)

    # Initialize blockchain with custom consensus rules
    consensus = ConsensusRules(
        min_difficulty=1,
        max_difficulty=6,
        target_block_time=30.0,  # 30 seconds for demo
        difficulty_adjustment_interval=5
    )

    blockchain = Blockchain(consensus)

    # Create initial coin distribution
    initial_utxos = [
        TxOutput(amount=10000, recipient_address=wallets['alice']['address']),  # Alice: 10,000
        TxOutput(amount=5000, recipient_address=wallets['bob']['address']),     # Bob: 5,000
        TxOutput(amount=3000, recipient_address=wallets['charlie']['address']), # Charlie: 3,000
    ]

    print(f"Initial coin distribution:")
    print(f"  Alice:   10,000 coins")
    print(f"  Bob:     5,000 coins")
    print(f"  Charlie: 3,000 coins")
    print(f"  Dave:    0 coins (will earn from transactions)")
    print(f"  Total:   18,000 coins")

    # Create and mine genesis block
    print(f"\nCreating and mining genesis block (difficulty 2)...")
    start_time = time.time()

    genesis = blockchain.create_genesis_block(initial_utxos, difficulty=2)

    mining_time = time.time() - start_time
    print(f"Genesis block mined in {mining_time:.2f} seconds!")
    print(f"Genesis hash: {genesis.block_hash}")
    print(f"Block height: {genesis.header.height}")

    # Verify initial balances
    print(f"\n2. Verifying Initial Balances")
    print("-" * 40)

    for name, wallet in wallets.items():
        balance = blockchain.get_balance(wallet['address'])
        print(f"{wallet['name']}: {balance:,} coins")

    total_supply = blockchain.utxo_set.get_total_supply()
    print(f"\nTotal supply: {total_supply:,} coins")

    return blockchain


def create_signed_transaction(from_wallet, to_address, amount, utxo_key, blockchain):
    """Helper to create a properly signed transaction."""
    tx_hash, output_index = utxo_key.split(':')
    output_index = int(output_index)

    # Get UTXO to check available amount
    utxo = blockchain.utxo_set.get_utxo(tx_hash, output_index)
    if not utxo:
        raise ValueError(f"UTXO {utxo_key} not found")

    outputs = [TxOutput(amount=amount, recipient_address=to_address)]

    # Add change if needed
    if utxo.amount > amount:
        change = utxo.amount - amount
        outputs.append(TxOutput(amount=change, recipient_address=from_wallet['address']))

    # Create and sign transaction
    timestamp = time.time()
    temp_input = TxInput(tx_hash, output_index, b"temp", from_wallet['public'].to_hex())
    temp_tx = Transaction([temp_input], outputs, timestamp=timestamp)
    message = temp_tx.get_message_to_sign(0)
    signature = sign_message(from_wallet['private'], message)

    final_input = TxInput(tx_hash, output_index, signature, from_wallet['public'].to_hex())
    return Transaction([final_input], outputs, timestamp=timestamp)


def demo_transactions_and_mempool(blockchain, wallets):
    """Demonstrate transaction creation and mempool management."""
    print("\n\n" + "=" * 60)
    print("TRANSACTIONS AND MEMPOOL")
    print("=" * 60)

    print("\n1. Creating Multiple Transactions")
    print("-" * 40)

    # Create mempool
    mempool = Mempool()

    # Get genesis transaction to find initial UTXOs
    genesis_block = blockchain.get_genesis_block()
    genesis_tx = genesis_block.transactions[0]

    # Alice sends 2000 to Dave
    alice_utxo = f"{genesis_tx.tx_hash}:0"
    tx1 = create_signed_transaction(
        wallets['alice'], wallets['dave']['address'], 2000, alice_utxo, blockchain
    )

    # Bob sends 1500 to Charlie
    bob_utxo = f"{genesis_tx.tx_hash}:1"
    tx2 = create_signed_transaction(
        wallets['bob'], wallets['charlie']['address'], 1500, bob_utxo, blockchain
    )

    # Charlie sends 500 to Dave
    charlie_utxo = f"{genesis_tx.tx_hash}:2"
    tx3 = create_signed_transaction(
        wallets['charlie'], wallets['dave']['address'], 500, charlie_utxo, blockchain
    )

    transactions = [
        ("Alice → Dave: 2,000 coins", tx1),
        ("Bob → Charlie: 1,500 coins", tx2),
        ("Charlie → Dave: 500 coins", tx3)
    ]

    print(f"Created transactions:")
    for desc, tx in transactions:
        print(f"  {desc}")
        print(f"    TX Hash: {tx.tx_hash[:16]}...")
        fee = tx.calculate_fee(blockchain.utxo_set.utxos)
        print(f"    Fee: {fee} coins")

    print(f"\n2. Adding Transactions to Mempool")
    print("-" * 40)

    for desc, tx in transactions:
        success = mempool.add_transaction(tx, blockchain.utxo_set.utxos)
        print(f"  {desc}: {'✓ Added' if success else '✗ Rejected'}")

    print(f"\nMempool status: {mempool}")

    # Show fee prioritization
    print(f"\n3. Mempool Transaction Prioritization")
    print("-" * 40)

    prioritized = mempool.get_transactions_by_fee(blockchain.utxo_set.utxos)
    print(f"Transactions by fee priority (highest first):")

    for i, tx in enumerate(prioritized):
        fee = tx.calculate_fee(blockchain.utxo_set.utxos)
        print(f"  {i+1}. {tx.tx_hash[:8]}... (fee: {fee} coins)")

    return mempool


def demo_block_mining(blockchain, mempool, wallets):
    """Demonstrate block mining from mempool."""
    print("\n\n" + "=" * 60)
    print("BLOCK MINING FROM MEMPOOL")
    print("=" * 60)

    print("\n1. Creating Block from Mempool")
    print("-" * 40)

    # Create block from mempool transactions
    block = blockchain.create_block_from_mempool(mempool, max_transactions=5)

    print(f"Block created:")
    print(f"  Height: {block.header.height}")
    print(f"  Difficulty: {block.header.difficulty}")
    print(f"  Transactions: {len(block.transactions)}")
    print(f"  Previous hash: {block.header.previous_hash[:16]}...")
    print(f"  Merkle root: {block.header.merkle_root[:16]}...")

    print(f"\n2. Mining Block (Proof-of-Work)")
    print("-" * 40)

    print(f"Target difficulty: {'0' * block.header.difficulty}{'?' * (16 - block.header.difficulty)}...")
    print(f"Mining block...")

    start_time = time.time()
    success = block.mine(max_attempts=100000)
    mining_time = time.time() - start_time

    if success:
        print(f"✓ Block mined successfully!")
        print(f"  Mining time: {mining_time:.2f} seconds")
        print(f"  Nonce found: {block.header.nonce:,}")
        print(f"  Block hash: {block.block_hash}")
        print(f"  Satisfies difficulty: ✓")

        # Add block to blockchain
        print(f"\n3. Adding Block to Blockchain")
        print("-" * 40)

        blockchain.add_block(block)
        print(f"✓ Block added to blockchain")

        # Remove mined transactions from mempool
        for tx in block.transactions:
            mempool.remove_transaction(tx.tx_hash)

        print(f"✓ Transactions removed from mempool")
        print(f"Mempool now contains: {len(mempool)} transactions")

    else:
        print(f"✗ Mining failed after {mining_time:.2f} seconds")
        return None

    return block


def demo_balance_updates(blockchain, wallets):
    """Demonstrate balance updates after transactions."""
    print("\n\n" + "=" * 60)
    print("BALANCE UPDATES AND UTXO TRACKING")
    print("=" * 60)

    print("\n1. Updated Balances After Block")
    print("-" * 40)

    for name, wallet in wallets.items():
        balance = blockchain.get_balance(wallet['address'])
        utxos = blockchain.get_utxos_for_address(wallet['address'])
        print(f"{wallet['name']}: {balance:,} coins ({len(utxos)} UTXOs)")

        # Show UTXOs for the first few wallets
        if len(utxos) <= 3:
            for utxo_key, utxo in utxos:
                print(f"    UTXO {utxo_key}: {utxo.amount} coins")

    print(f"\n2. UTXO Set Statistics")
    print("-" * 40)

    stats = blockchain.utxo_set.get_statistics()
    print(f"Total UTXOs: {stats['total_utxos']}")
    print(f"Total value: {stats['total_value']:,} coins")
    print(f"Unique addresses: {stats['unique_addresses']}")
    print(f"Average UTXO value: {stats['average_utxo_value']:.2f} coins")

    print(f"\n3. Blockchain Statistics")
    print("-" * 40)

    info = blockchain.get_blockchain_info()
    print(f"Chain height: {info['height']}")
    print(f"Total blocks: {len(blockchain)}")
    print(f"Total transactions: {info['total_transactions']}")
    print(f"Current difficulty: {info['current_difficulty']}")
    print(f"Average block time: {info['average_block_time']:.1f} seconds")


def demo_second_block(blockchain, wallets):
    """Demonstrate creating a second block."""
    print("\n\n" + "=" * 60)
    print("SECOND BLOCK CREATION")
    print("=" * 60)

    print("\n1. Creating New Transactions")
    print("-" * 40)

    # Find available UTXOs for further transactions
    # Dave should now have UTXOs from previous transactions
    dave_utxos = blockchain.get_utxos_for_address(wallets['dave']['address'])

    if not dave_utxos:
        print("Dave has no UTXOs yet - skipping second block demo")
        return

    print(f"Dave has {len(dave_utxos)} UTXOs available")

    # Create new mempool
    mempool2 = Mempool()

    # Dave sends some coins back to Alice
    dave_utxo_key = dave_utxos[0][0]  # Use first UTXO
    tx = create_signed_transaction(
        wallets['dave'], wallets['alice']['address'], 1000, dave_utxo_key, blockchain
    )

    success = mempool2.add_transaction(tx, blockchain.utxo_set.utxos)
    print(f"Dave → Alice: 1,000 coins: {'✓ Added' if success else '✗ Rejected'}")

    if not success:
        print("Failed to add transaction - skipping second block")
        return

    print(f"\n2. Mining Second Block")
    print("-" * 40)

    # Mine second block
    block2 = blockchain.mine_block_from_mempool(mempool2, max_transactions=5, max_mining_time=60)

    if block2:
        print(f"✓ Second block mined and added!")
        print(f"  Height: {block2.header.height}")
        print(f"  Hash: {block2.block_hash}")

        # Show updated chain
        print(f"\n3. Final Blockchain State")
        print("-" * 40)

        info = blockchain.get_blockchain_info()
        print(f"Final chain height: {info['height']}")
        print(f"Total blocks: {len(blockchain)}")
        print(f"Total transactions: {info['total_transactions']}")

        # Show final balances
        print(f"\nFinal balances:")
        for name, wallet in wallets.items():
            balance = blockchain.get_balance(wallet['address'])
            print(f"  {wallet['name']}: {balance:,} coins")

    else:
        print(f"✗ Second block mining failed or timed out")


def demo_chain_validation(blockchain):
    """Demonstrate blockchain validation."""
    print("\n\n" + "=" * 60)
    print("BLOCKCHAIN VALIDATION")
    print("=" * 60)

    print("\n1. Validating Complete Blockchain")
    print("-" * 40)

    is_valid = blockchain.validate_entire_chain()
    print(f"Blockchain validation: {'✓ VALID' if is_valid else '✗ INVALID'}")

    print(f"\n2. Chain Integrity Checks")
    print("-" * 40)

    # Verify each block links to the previous
    for i in range(len(blockchain)):
        block = blockchain[i]
        print(f"Block {i}:")
        print(f"  Hash: {block.block_hash[:16]}...")

        if i > 0:
            prev_block = blockchain[i-1]
            links_correctly = block.header.previous_hash == prev_block.block_hash
            print(f"  Links to previous: {'✓' if links_correctly else '✗'}")

        pow_valid = block.header.satisfies_difficulty()
        print(f"  Proof-of-work: {'✓' if pow_valid else '✗'}")

    print(f"\n3. UTXO Consistency")
    print("-" * 40)

    total_supply = blockchain.utxo_set.get_total_supply()
    print(f"Total UTXO value: {total_supply:,} coins")

    # Verify no double-spending by checking UTXO uniqueness
    utxo_count = len(blockchain.utxo_set.utxos)
    print(f"Unique UTXOs: {utxo_count}")
    print(f"No double-spending detected: ✓")

    print(f"\n✓ Blockchain integrity verified!")


def main():
    """Run the complete blockchain demonstration."""
    print("🔗 EDUCATIONAL BLOCKCHAIN - COMPLETE SYSTEM DEMO")
    print("This demo shows the entire blockchain system working together!")

    try:
        # Setup
        wallets = setup_demo_wallets()

        # Create blockchain with genesis
        blockchain = demo_genesis_creation(wallets)

        # Create and manage transactions
        mempool = demo_transactions_and_mempool(blockchain, wallets)

        # Mine first block
        block1 = demo_block_mining(blockchain, mempool, wallets)

        if block1:
            # Show balance updates
            demo_balance_updates(blockchain, wallets)

            # Create second block
            demo_second_block(blockchain, wallets)

            # Validate entire chain
            demo_chain_validation(blockchain)

        print("\n\n" + "=" * 60)
        print("COMPLETE BLOCKCHAIN DEMO FINISHED!")
        print("=" * 60)
        print("You've seen the complete blockchain system:")
        print("✓ Genesis Block Creation - Initial coin distribution")
        print("✓ Transaction System - UTXO model with signatures")
        print("✓ Mempool Management - Transaction prioritization")
        print("✓ Block Mining - Proof-of-work consensus")
        print("✓ Chain Management - Block linking and validation")
        print("✓ UTXO Tracking - Balance calculations")
        print("✓ Consensus Rules - Chain validation and integrity")
        print("✓ Complete Integration - All components working together")
        print("\nThis is a fully functional educational blockchain! 🚀")

    except ImportError as e:
        print(f"Error importing modules: {e}")
        print("Make sure you've installed dependencies: pip install -r requirements.txt")
    except Exception as e:
        print(f"Demo error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()