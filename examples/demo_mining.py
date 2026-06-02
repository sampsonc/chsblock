"""
Educational demonstration of Phase 5: Advanced Mining System.

This demo showcases:
1. Coinbase transaction creation for mining rewards
2. Difficulty adjustment algorithms in action
3. Multi-miner competition simulation
4. Mining performance analysis
5. Complete mining ecosystem operation

Run with: python examples/demo_mining.py
"""

import time
import sys
import os
from typing import List

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crypto.signatures import generate_keypair
from transactions.transaction import TxOutput, create_transaction_helper
from transactions.mempool import Mempool
from blockchain.chain import Blockchain
from blockchain.consensus import ConsensusRules
from mining.coinbase import create_coinbase_transaction, calculate_block_reward
from mining.difficulty import DifficultyAdjuster
from mining.miner import Miner, MiningPool
from mining.rewards import BlockReward, calculate_total_fees


def print_banner(title: str):
    """Print a decorative banner."""
    print(f"\n{'=' * 60}")
    print(f"{title.upper()}")
    print(f"{'=' * 60}")


def print_section(title: str):
    """Print a section header."""
    print(f"\n{title}")
    print("-" * 40)


def demo_coinbase_transactions():
    """Demonstrate coinbase transaction creation and validation."""
    print_banner("Phase 5 Demo - Coinbase Transactions")

    # Create test miner address
    miner_private, miner_public = generate_keypair()
    miner_address = miner_public.to_address()

    print_section("1. Basic Coinbase Transaction")

    # Create basic coinbase
    coinbase = create_coinbase_transaction(
        block_height=100,
        miner_address=miner_address,
        base_reward=50,
        transaction_fees=5,
        miner_message="Mining for education! 🎓⛏️"
    )

    print(f"Coinbase transaction created:")
    print(f"  Block height: {coinbase.block_height}")
    print(f"  Miner message: '{coinbase.miner_message}'")
    print(f"  Total reward: {sum(output.amount for output in coinbase.outputs)} coins")
    print(f"  Transaction hash: {coinbase.tx_hash[:16]}...")

    # Validate coinbase
    is_valid = coinbase.validate_coinbase(expected_block_height=100, expected_reward=55)
    print(f"  Validation result: {'✓ Valid' if is_valid else '✗ Invalid'}")

    print_section("2. Reward Splitting Among Pool Members")

    # Create pool coinbase with reward splitting
    pool_split = [
        (miner_address, 70),    # Pool operator: 70%
        ("pool_member_1", 20),  # Member 1: 20%
        ("pool_member_2", 10)   # Member 2: 10%
    ]

    pool_coinbase = create_coinbase_transaction(
        block_height=101,
        miner_address="dummy",  # Not used with reward_split
        base_reward=100,
        transaction_fees=20,
        miner_message="Pool mining demo",
        reward_split=pool_split
    )

    print(f"Pool coinbase with reward splitting:")
    print(f"  Total reward: {sum(output.amount for output in pool_coinbase.outputs)} coins")
    print(f"  Number of recipients: {len(pool_coinbase.outputs)}")
    for i, output in enumerate(pool_coinbase.outputs):
        percentage = (output.amount / 120) * 100
        print(f"    Recipient {i+1}: {output.amount} coins ({percentage:.1f}%)")

    print_section("3. Block Reward Halving Demonstration")

    print("Bitcoin-style reward halving schedule:")
    test_heights = [0, 100000, 210000, 420000, 630000, 840000]
    for height in test_heights:
        reward = calculate_block_reward(height)
        halving_number = height // 210000
        print(f"  Block {height:7}: {reward:2} coins (halving #{halving_number})")


def demo_difficulty_adjustment():
    """Demonstrate difficulty adjustment algorithms."""
    print_banner("Difficulty Adjustment Algorithms")

    # Create difficulty adjuster
    adjuster = DifficultyAdjuster(
        target_block_time=60.0,  # 1 minute
        adjustment_interval=5,   # Adjust every 5 blocks
        min_difficulty=1,
        max_difficulty=10
    )

    print_section("1. Simulating Network Hash Rate Changes")

    # Simulate blocks with different timing patterns
    scenarios = [
        ("Normal timing", [55, 62, 58, 61, 59]),     # Close to 60s target
        ("Too fast (more miners)", [30, 35, 28, 32, 31]),  # Half target time
        ("Too slow (miners leave)", [120, 115, 125, 118, 122])  # Double target time
    ]

    for scenario_name, block_intervals in scenarios:
        print(f"\nScenario: {scenario_name}")

        # Create mock blocks with these intervals
        blocks = []
        base_time = time.time()
        current_time = base_time

        for interval in block_intervals:
            current_time += interval
            mock_block = type('MockBlock', (), {
                'header': type('MockHeader', (), {
                    'timestamp': current_time,
                    'difficulty': 4  # Starting difficulty
                })()
            })()
            blocks.append(mock_block)

        # Calculate difficulty adjustment
        metrics = adjuster.calculate_new_difficulty(blocks, current_difficulty=4)

        print(f"  Average block time: {metrics.actual_average_time:.1f}s (target: {metrics.target_block_time}s)")
        print(f"  Time ratio: {metrics.time_ratio:.3f}")
        print(f"  Difficulty change: {metrics.current_difficulty} → {metrics.new_difficulty}")

        if metrics.new_difficulty > metrics.current_difficulty:
            print(f"  ↗ Difficulty increased (blocks too fast)")
        elif metrics.new_difficulty < metrics.current_difficulty:
            print(f"  ↘ Difficulty decreased (blocks too slow)")
        else:
            print(f"  → Difficulty unchanged")

    print_section("2. Mining Time Estimation")

    print("Estimated mining times for different scenarios:")
    hash_rates = [100, 1000, 10000]  # H/s
    difficulties = [1, 3, 5]

    print(f"{'Hash Rate':<10} {'Difficulty':<10} {'Est. Time':<15}")
    print("-" * 35)

    for hash_rate in hash_rates:
        for difficulty in difficulties:
            est_time = adjuster.estimate_mining_time(difficulty, hash_rate)
            print(f"{hash_rate:<10} {difficulty:<10} {est_time:<15.1f}s")


def demo_multi_miner_competition():
    """Demonstrate competitive mining between multiple miners."""
    print_banner("Multi-Miner Competition")

    # Set up blockchain
    blockchain = Blockchain(ConsensusRules())

    # Create test wallets
    alice_private, alice_public = generate_keypair()
    alice_address = alice_public.to_address()

    bob_private, bob_public = generate_keypair()
    bob_address = bob_public.to_address()

    charlie_private, charlie_public = generate_keypair()
    charlie_address = charlie_public.to_address()

    print_section("1. Setting Up Mining Operation")

    # Create genesis block
    initial_utxos = [
        TxOutput(1000, alice_address),
        TxOutput(1000, bob_address),
        TxOutput(1000, charlie_address)
    ]
    genesis_block = blockchain.create_genesis_block(initial_utxos, difficulty=2)
    print(f"Genesis block created with {len(initial_utxos)} initial UTXOs")

    # Create miners with different capabilities
    miners = [
        Miner("Alice", alice_address, hash_rate=100.0, message="Alice's educational mining!", efficiency=1.0),
        Miner("Bob", bob_address, hash_rate=150.0, message="Bob mines efficiently", efficiency=1.2),
        Miner("Charlie", charlie_address, hash_rate=80.0, message="Charlie's slow but steady", efficiency=0.8),
        Miner("Diana", "diana_address", hash_rate=200.0, message="Diana's fast mining rig", efficiency=1.1)
    ]

    print(f"Created {len(miners)} miners:")
    for miner in miners:
        print(f"  {miner.name}: {miner.hash_rate:.1f} H/s (efficiency: {miner.efficiency:.1%})")

    # Create mining pool
    mempool = Mempool()
    mining_pool = MiningPool(miners, blockchain, mempool)

    print_section("2. Adding Transactions to Mempool")

    # Get genesis transaction hash for creating valid transactions
    genesis_block = blockchain.blocks[0]
    genesis_tx_hash = genesis_block.transactions[0].tx_hash

    # Create some transactions for the mempool
    tx1 = create_transaction_helper(
        from_private=alice_private,
        from_public=alice_public,
        utxo_hash=genesis_tx_hash,
        utxo_index=0,
        amount=100,
        to_address=bob_address,
        utxo_set=blockchain.utxo_set
    )

    tx2 = create_transaction_helper(
        from_private=bob_private,
        from_public=bob_public,
        utxo_hash=genesis_tx_hash,
        utxo_index=1,
        amount=200,
        to_address=charlie_address,
        utxo_set=blockchain.utxo_set
    )

    mempool.add_transaction(tx1, blockchain.utxo_set)
    mempool.add_transaction(tx2, blockchain.utxo_set)

    print(f"Added {len(mempool.transactions)} transactions to mempool")
    total_fees = calculate_total_fees(mempool.transactions.values(), blockchain.utxo_set)
    print(f"Total transaction fees available: {total_fees} coins")

    print_section("3. Mining Competition")

    # Mine several blocks to see competition
    competition_results = []

    for round_num in range(3):
        print(f"\nMining Round {round_num + 1}:")
        print(f"  Blockchain height: {blockchain.height}")
        print(f"  Mempool transactions: {len(mempool.transactions)}")

        # Start mining competition
        result = mining_pool.mine_next_block(max_time=30.0)  # Shorter time for demo

        if result and result.success:
            print(f"  🏆 Winner: {result.miner_name}")
            print(f"  ⏱️ Mining time: {result.mining_time:.2f}s")
            print(f"  🔢 Hash attempts: {result.hash_attempts:,}")
            print(f"  ⚡ Hash rate: {result.hash_rate:.1f} H/s")
            print(f"  💰 Block reward: {sum(output.amount for output in result.block.transactions[0].outputs)} coins")

            competition_results.append(result)
        else:
            print(f"  ❌ No winner (time limit reached)")
            break

        # Add a new transaction for the next round
        if round_num < 2:  # Don't add transaction after last round
            try:
                # Create transaction from charlie using available UTXOs
                if round_num == 0:
                    # Use genesis UTXO
                    utxo_hash = genesis_tx_hash
                    utxo_index = 2
                else:
                    # Try to find a suitable UTXO for charlie
                    utxo_hash = genesis_tx_hash
                    utxo_index = 2

                new_tx = create_transaction_helper(
                    from_private=charlie_private,
                    from_public=charlie_public,
                    utxo_hash=utxo_hash,
                    utxo_index=utxo_index,
                    amount=50,
                    to_address=alice_address,
                    utxo_set=blockchain.utxo_set
                )

                if mempool.add_transaction(new_tx, blockchain.utxo_set):
                    print(f"  📝 Added new transaction for next round")
                else:
                    print(f"  ⚠️ Transaction rejected by mempool")
            except Exception as e:
                print(f"  ⚠️ Could not create new transaction: {e}")

    print_section("4. Mining Statistics Analysis")

    # Show overall pool statistics
    pool_stats = mining_pool.get_pool_statistics()

    print(f"Pool Performance Summary:")
    print(f"  Total blocks mined: {pool_stats['total_blocks_mined']}")
    print(f"  Total mining time: {pool_stats['total_mining_time']:.2f}s")
    print(f"  Average block time: {pool_stats['average_block_time']:.2f}s")
    print(f"  Combined hash rate: {pool_stats['total_hash_rate']:.1f} H/s")

    print(f"\nMiner Win Distribution:")
    for miner_name, wins in pool_stats['miner_wins'].items():
        win_pct = pool_stats['win_percentages'].get(miner_name, 0)
        miner = next(m for m in miners if m.name == miner_name)
        hash_share = (miner.hash_rate / pool_stats['total_hash_rate']) * 100
        print(f"  {miner_name}: {wins} wins ({win_pct:.1f}%) | Hash share: {hash_share:.1f}%")

    print(f"\nIndividual Miner Statistics:")
    for miner in miners:
        stats = miner.stats
        print(f"  {miner.name}:")
        print(f"    Blocks mined: {stats.blocks_mined}")
        print(f"    Total rewards: {stats.total_rewards} coins")
        print(f"    Hash attempts: {stats.total_hash_attempts:,}")
        print(f"    Average hash rate: {stats.average_hash_rate:.1f} H/s")


def demo_complete_mining_ecosystem():
    """Demonstrate complete mining ecosystem with all Phase 5 features."""
    print_banner("Complete Mining Ecosystem")

    print_section("Educational Summary")

    print("Phase 5 Mining System Features Demonstrated:")
    print("✓ Coinbase Transactions")
    print("  - Mining reward creation from nothing")
    print("  - Transaction fee collection")
    print("  - Reward splitting for mining pools")
    print("  - Bitcoin-style reward halving")

    print("\n✓ Difficulty Adjustment")
    print("  - Automatic difficulty retargeting")
    print("  - Response to hash rate changes")
    print("  - Mining time estimation")
    print("  - Safety limits and bounds")

    print("\n✓ Multi-Miner Competition")
    print("  - Realistic mining simulation")
    print("  - Different miner capabilities")
    print("  - Performance tracking")
    print("  - Statistical analysis")

    print("\n✓ Complete Integration")
    print("  - Works with existing blockchain")
    print("  - Integrates with mempool")
    print("  - Maintains consensus rules")
    print("  - Educational demonstrations")

    print_section("Key Learning Outcomes")

    print("After Phase 5, you understand:")
    print("• How new coins are created through mining")
    print("• Why transaction fees incentivize miners")
    print("• How difficulty adjustment maintains block times")
    print("• Why mining competition secures the network")
    print("• How mining pools distribute rewards")
    print("• Real-world mining economics and dynamics")

    print_section("Next Steps")

    print("Phase 6 will add:")
    print("• User-friendly wallet interface")
    print("• Command-line mining controls")
    print("• Blockchain explorer tools")
    print("• Advanced mining strategies")

    print("\nYour educational blockchain now has:")
    print("✅ Phase 1: Cryptographic Foundation")
    print("✅ Phase 2: Transaction System")
    print("✅ Phase 3: Block Structure")
    print("✅ Phase 4: Blockchain Logic")
    print("✅ Phase 5: Advanced Mining System ← Just Completed!")
    print("⏳ Phase 6: User Interface (Next)")
    print("⏳ Phase 7: P2P Network Simulation")


def main():
    """Run all mining system demonstrations."""
    print("🔗 EDUCATIONAL BLOCKCHAIN - PHASE 5 MINING DEMO")
    print("This demo showcases the advanced mining system!")

    try:
        demo_coinbase_transactions()
        demo_difficulty_adjustment()
        demo_multi_miner_competition()
        demo_complete_mining_ecosystem()

        print_banner("Demo Complete!")
        print("Phase 5 mining system is fully operational! 🎉⛏️")
        print("\nTry running the tests:")
        print("  python -m pytest tests/test_mining.py -v")

    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user.")
    except Exception as e:
        print(f"\nDemo error: {e}")
        raise


if __name__ == "__main__":
    main()