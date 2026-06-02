"""
Educational demonstration CLI commands.

Provides interactive demonstrations of all blockchain concepts:
- Full blockchain workflow demonstrations
- Step-by-step educational tutorials
- Interactive learning scenarios
- Phase-by-phase feature showcases
"""

import click
import time
from typing import List, Dict

from cli.blockchain_state import BlockchainState
from cli.wallet import WalletManager
from cli.mining import MiningController
from cli.explorer import BlockchainExplorer


@click.group(name='demo')
@click.pass_context
def demo_group(ctx):
    """Educational demonstration commands."""
    pass


@demo_group.command('full-blockchain')
@click.option('--participants', default=3, type=int, help='Number of participants (wallets)')
@click.option('--rounds', default=3, type=int, help='Number of mining rounds')
@click.option('--auto', is_flag=True, help='Run automatically without pauses')
@click.pass_context
def full_blockchain_demo(ctx, participants, rounds, auto):
    """Complete blockchain demonstration with multiple participants."""
    data_dir = ctx.obj['data_dir']

    def pause_for_user():
        if not auto:
            click.echo("⏸️  Press Enter to continue...")
            input()

    click.echo("🎓 EDUCATIONAL BLOCKCHAIN - FULL DEMONSTRATION")
    click.echo("=" * 60)
    click.echo("This demo shows a complete blockchain ecosystem in action!")
    click.echo(f"• {participants} participants")
    click.echo(f"• {rounds} mining rounds")
    click.echo(f"• Interactive: {'No' if auto else 'Yes'}")
    click.echo()

    try:
        # Initialize components
        state = BlockchainState(data_dir)
        wallet_manager = WalletManager(data_dir)
        explorer = BlockchainExplorer(data_dir)

        # Reset for clean demo
        state.reset()

        click.echo("🔧 PHASE 1: SETTING UP PARTICIPANTS")
        click.echo("-" * 40)

        # Create participant wallets
        participants_data = []
        names = ["Alice", "Bob", "Charlie", "Diana", "Eve"][:participants]

        for name in names:
            wallet_data = wallet_manager.create_wallet(name.lower(), force=True)
            participants_data.append({
                'name': name,
                'wallet': name.lower(),
                'address': wallet_data['address'],
                'initial_coins': 1000
            })
            click.echo(f"👤 Created wallet for {name}: {wallet_data['address'][:16]}...")

        pause_for_user()

        click.echo("\n🌱 PHASE 2: CREATING GENESIS BLOCK")
        click.echo("-" * 40)

        # Create genesis block
        initial_wallets = [(p['name'], p['address'], p['initial_coins']) for p in participants_data]
        state.create_genesis_if_needed(initial_wallets)

        # Show initial state
        blockchain = state.load_blockchain()
        click.echo(f"✅ Genesis block created!")
        click.echo(f"   Block height: {blockchain.height}")
        click.echo(f"   Total supply: {sum(utxo.amount for utxo in blockchain.utxo_set.utxos.values())} coins")
        click.echo(f"   Active addresses: {len(set(utxo.recipient_address for utxo in blockchain.utxo_set.utxos.values()))}")

        pause_for_user()

        click.echo("\n💸 PHASE 3: CREATING TRANSACTIONS")
        click.echo("-" * 40)

        # Create some transactions
        mempool = state.load_mempool()

        # Alice sends to Bob
        if len(participants_data) >= 2:
            alice = participants_data[0]
            bob = participants_data[1]

            from transactions.transaction import create_transaction_helper
            from crypto.signatures import PrivateKey, PublicKey

            alice_private = wallet_manager.get_private_key(alice['wallet'])
            alice_public = wallet_manager.get_public_key(alice['wallet'])

            # Get genesis transaction hash
            genesis_tx_hash = blockchain.blocks[0].transactions[0].tx_hash

            try:
                tx1 = create_transaction_helper(
                    from_private=alice_private,
                    from_public=alice_public,
                    utxo_hash=genesis_tx_hash,
                    utxo_index=0,
                    amount=200,
                    to_address=bob['address'],
                    utxo_set=blockchain.utxo_set
                )

                if mempool.add_transaction(tx1, blockchain.utxo_set):
                    click.echo(f"📝 {alice['name']} → {bob['name']}: 200 coins")
                    click.echo(f"   Transaction: {tx1.tx_hash[:16]}...")
                else:
                    click.echo(f"❌ Transaction rejected")

            except Exception as e:
                click.echo(f"⚠️  Transaction failed: {e}")

        # Bob sends to Charlie (if available)
        if len(participants_data) >= 3:
            try:
                bob_private = wallet_manager.get_private_key(participants_data[1]['wallet'])
                bob_public = wallet_manager.get_public_key(participants_data[1]['wallet'])
                charlie = participants_data[2]

                tx2 = create_transaction_helper(
                    from_private=bob_private,
                    from_public=bob_public,
                    utxo_hash=genesis_tx_hash,
                    utxo_index=1,
                    amount=150,
                    to_address=charlie['address'],
                    utxo_set=blockchain.utxo_set
                )

                if mempool.add_transaction(tx2, blockchain.utxo_set):
                    click.echo(f"📝 {participants_data[1]['name']} → {charlie['name']}: 150 coins")
                    click.echo(f"   Transaction: {tx2.tx_hash[:16]}...")

            except Exception as e:
                click.echo(f"⚠️  Second transaction failed: {e}")

        click.echo(f"\n💾 Mempool now contains {len(mempool.transactions)} pending transactions")
        state.save_mempool()

        pause_for_user()

        click.echo("\n⛏️  PHASE 4: MINING BLOCKS")
        click.echo("-" * 40)

        # Mining rounds
        for round_num in range(rounds):
            click.echo(f"\n🔄 Mining Round {round_num + 1}")

            # Rotate miners for fairness
            miner_participant = participants_data[round_num % len(participants_data)]

            click.echo(f"   Miner: {miner_participant['name']}")
            click.echo(f"   Mempool transactions: {len(mempool.transactions)}")

            # Mine block
            controller = MiningController(data_dir)

            try:
                miner_config = {
                    'name': f"demo-{miner_participant['name'].lower()}",
                    'wallet': miner_participant['wallet'],
                    'hash_rate': 1000.0,  # High rate for demo
                    'efficiency': 1.0
                }

                controller.start_mining([miner_config], auto_mine=False)
                result = controller.mining_pool.mine_next_block(max_time=30.0)

                if result and result.success:
                    state.save_blockchain()
                    state.save_mempool()

                    click.echo(f"   ✅ Block mined successfully!")
                    click.echo(f"   📦 Block height: {result.block.header.height}")
                    click.echo(f"   ⏱️  Mining time: {result.mining_time:.2f}s")
                    click.echo(f"   🔢 Hash attempts: {result.hash_attempts:,}")

                    # Show mining reward
                    coinbase = result.block.transactions[0]
                    total_reward = sum(output.amount for output in coinbase.outputs
                                     if output.recipient_address == miner_participant['address'])
                    click.echo(f"   💰 Mining reward: {total_reward} coins")

                    # Reload state
                    blockchain = state.load_blockchain()
                    mempool = state.load_mempool()

                else:
                    click.echo(f"   ❌ Mining timed out")

                controller.stop_mining_operations()

            except Exception as e:
                click.echo(f"   ❌ Mining error: {e}")

            if not auto and round_num < rounds - 1:
                pause_for_user()

        pause_for_user()

        click.echo("\n📊 PHASE 5: FINAL ANALYSIS")
        click.echo("-" * 40)

        # Show final blockchain state
        final_stats = explorer.get_blockchain_stats()

        click.echo(f"📈 Final Blockchain Statistics:")
        click.echo(f"   Total blocks: {final_stats['total_blocks']}")
        click.echo(f"   Total transactions: {final_stats['total_transactions']}")
        click.echo(f"   Total supply: {final_stats['total_supply']} coins")
        click.echo(f"   Active addresses: {final_stats.get('total_addresses', 0)}")

        # Show participant balances
        click.echo(f"\n💰 Final Participant Balances:")
        for participant in participants_data:
            balance = blockchain.utxo_set.get_balance(participant['address'])
            change = balance - participant['initial_coins']
            change_str = f"({change:+d})" if change != 0 else "(unchanged)"
            click.echo(f"   {participant['name']}: {balance} coins {change_str}")

        click.echo(f"\n🎉 DEMONSTRATION COMPLETE!")
        click.echo("✨ You've seen a complete blockchain ecosystem in action!")

        click.echo(f"\n💡 Next steps to explore:")
        click.echo(f"   • View blocks: chsblock explorer blocks")
        click.echo(f"   • Check wallets: chsblock wallet list")
        click.echo(f"   • Mine more blocks: chsblock mining start --wallet <name>")
        click.echo(f"   • Send transactions: chsblock wallet send <from> <amount> <to>")

    except Exception as e:
        click.echo(f"❌ Demo error: {e}")
        raise


@demo_group.command('phase-by-phase')
@click.pass_context
def phase_by_phase_demo(ctx):
    """Demonstrate each blockchain phase individually."""
    click.echo("🎓 BLOCKCHAIN PHASES DEMONSTRATION")
    click.echo("=" * 50)
    click.echo("Learn blockchain concepts step by step!")

    phases = [
        ("Phase 1: Cryptographic Foundation", "🔐", [
            "SHA-256 hashing for data integrity",
            "ECDSA digital signatures for authentication",
            "Public/private key cryptography",
            "Address generation from public keys"
        ]),
        ("Phase 2: Transaction System", "💸", [
            "UTXO (Unspent Transaction Output) model",
            "Transaction inputs and outputs",
            "Digital signature verification",
            "Transaction mempool management"
        ]),
        ("Phase 3: Block Structure", "📦", [
            "Block headers with proof-of-work",
            "Merkle trees for transaction verification",
            "Block mining and nonce finding",
            "Chain linkage through hash references"
        ]),
        ("Phase 4: Blockchain Logic", "⛓️", [
            "Complete blockchain data structure",
            "UTXO set management",
            "Consensus rules and validation",
            "Fork resolution and chain selection"
        ]),
        ("Phase 5: Mining System", "⛏️", [
            "Coinbase transactions for mining rewards",
            "Difficulty adjustment algorithms",
            "Multi-miner competition simulation",
            "Mining economics and incentives"
        ]),
        ("Phase 6: User Interface", "🖥️", [
            "Command-line wallet management",
            "Mining control and monitoring",
            "Blockchain explorer and analytics",
            "Educational demonstrations"
        ])
    ]

    for phase_title, icon, concepts in phases:
        click.echo(f"\n{icon} {phase_title}")
        click.echo("-" * 40)
        for concept in concepts:
            click.echo(f"  ✓ {concept}")

    click.echo(f"\n🚀 All phases are now complete in your educational blockchain!")
    click.echo(f"\n💡 Try these demos:")
    click.echo(f"   • Full system: chsblock demo full-blockchain")
    click.echo(f"   • Crypto basics: chsblock demo crypto")
    click.echo(f"   • Mining: chsblock demo mining")
    click.echo(f"   • Transactions: chsblock demo transactions")


@demo_group.command('crypto')
@click.pass_context
def crypto_demo(ctx):
    """Demonstrate cryptographic foundations."""
    click.echo("🔐 CRYPTOGRAPHIC FOUNDATIONS DEMO")
    click.echo("=" * 40)

    try:
        from crypto.signatures import generate_keypair
        from crypto.hashing import hash_sha256

        click.echo("1️⃣  Generating cryptographic keypair...")
        private_key, public_key = generate_keypair()
        address = public_key.to_address()

        click.echo(f"   🔑 Private key: {private_key.to_hex()[:32]}...")
        click.echo(f"   🔓 Public key: {public_key.to_hex()[:32]}...")
        click.echo(f"   📍 Address: {address}")

        click.echo(f"\n2️⃣  Demonstrating SHA-256 hashing...")
        messages = ["Hello, blockchain!", "Hello, blockchain?", "Goodbye, blockchain!"]

        for msg in messages:
            hash_result = hash_sha256(msg.encode())
            click.echo(f"   📝 '{msg}'")
            click.echo(f"   🔗 → {hash_result.hex()[:32]}...")

        click.echo(f"\n3️⃣  Digital signature demonstration...")
        message = "Send 10 coins to Bob"

        from crypto.signatures import sign_message, verify_signature

        signature = sign_message(private_key, message)
        is_valid = verify_signature(public_key, message, signature)

        click.echo(f"   📝 Message: '{message}'")
        click.echo(f"   ✍️  Signature: {signature.hex()[:32]}...")
        click.echo(f"   ✅ Valid: {is_valid}")

        # Tampering demonstration
        tampered_message = "Send 100 coins to Bob"
        is_valid_tampered = verify_signature(public_key, tampered_message, signature)
        click.echo(f"   📝 Tampered: '{tampered_message}'")
        click.echo(f"   ❌ Valid: {is_valid_tampered}")

        click.echo(f"\n🎓 Cryptographic concepts demonstrated:")
        click.echo(f"   ✓ Key generation and addresses")
        click.echo(f"   ✓ Hash functions and collision resistance")
        click.echo(f"   ✓ Digital signatures and authenticity")
        click.echo(f"   ✓ Tamper detection and security")

    except Exception as e:
        click.echo(f"❌ Crypto demo error: {e}")


@demo_group.command('mining')
@click.option('--create-wallet', is_flag=True, help='Create demo wallet first')
@click.pass_context
def mining_demo(ctx, create_wallet):
    """Demonstrate mining operations."""
    data_dir = ctx.obj['data_dir']

    click.echo("⛏️  MINING DEMONSTRATION")
    click.echo("=" * 30)

    try:
        wallet_manager = WalletManager(data_dir)
        state = BlockchainState(data_dir)

        # Create demo wallet if requested
        if create_wallet:
            try:
                wallet_data = wallet_manager.create_wallet('demo-miner', force=True)
                click.echo(f"👤 Created demo wallet: {wallet_data['address'][:16]}...")
            except Exception as e:
                click.echo(f"⚠️  Wallet creation failed: {e}")

        # Check for existing wallets
        wallets = wallet_manager.list_wallets()
        if not wallets:
            click.echo("❌ No wallets found. Use --create-wallet to create one.")
            return

        demo_wallet = wallets[0]
        click.echo(f"🎯 Using wallet: {demo_wallet}")

        # Initialize blockchain if needed
        if not state.blockchain_exists():
            wallet_data = wallet_manager.load_wallet(demo_wallet)
            initial_wallets = [(demo_wallet, wallet_data['address'], 1000)]
            state.create_genesis_if_needed(initial_wallets)
            click.echo(f"🌱 Created genesis block with 1000 coins for {demo_wallet}")

        # Demonstrate mining
        click.echo(f"\n⛏️  Starting mining demonstration...")

        controller = MiningController(data_dir)
        miner_config = {
            'name': 'demo-miner',
            'wallet': demo_wallet,
            'hash_rate': 500.0,
            'efficiency': 1.0,
            'message': 'Educational mining demo!'
        }

        click.echo(f"   Miner name: {miner_config['name']}")
        click.echo(f"   Hash rate: {miner_config['hash_rate']} H/s")
        click.echo(f"   Wallet: {demo_wallet}")

        controller.start_mining([miner_config], auto_mine=False)

        # Mine a single block
        click.echo(f"\n🔨 Mining block...")
        start_time = time.time()
        result = controller.mining_pool.mine_next_block(max_time=30.0)

        if result and result.success:
            state.save_blockchain()

            click.echo(f"🎉 Block mined successfully!")
            click.echo(f"   Block height: {result.block.header.height}")
            click.echo(f"   Mining time: {result.mining_time:.2f}s")
            click.echo(f"   Hash attempts: {result.hash_attempts:,}")
            click.echo(f"   Actual hash rate: {result.hash_rate:.1f} H/s")
            click.echo(f"   Block hash: {result.block.block_hash[:32]}...")

            # Show mining reward
            coinbase = result.block.transactions[0]
            coinbase_info = coinbase.get_coinbase_info()
            click.echo(f"   Mining reward: {coinbase_info['total_reward']} coins")
            click.echo(f"   Miner message: '{coinbase_info['miner_message']}'")

        else:
            click.echo(f"❌ Mining timed out after 30 seconds")
            click.echo(f"💡 Try lowering the difficulty for faster mining")

        controller.stop_mining_operations()

        click.echo(f"\n🎓 Mining concepts demonstrated:")
        click.echo(f"   ✓ Proof-of-work consensus")
        click.echo(f"   ✓ Nonce finding and hash rates")
        click.echo(f"   ✓ Mining rewards and coinbase transactions")
        click.echo(f"   ✓ Blockchain security through computation")

    except Exception as e:
        click.echo(f"❌ Mining demo error: {e}")


@demo_group.command('transactions')
@click.pass_context
def transactions_demo(ctx):
    """Demonstrate transaction system."""
    data_dir = ctx.obj['data_dir']

    click.echo("💸 TRANSACTION SYSTEM DEMO")
    click.echo("=" * 30)

    try:
        from transactions.transaction import TxOutput

        wallet_manager = WalletManager(data_dir)
        state = BlockchainState(data_dir)

        # Create demo wallets
        demo_wallets = ['alice', 'bob', 'charlie']
        click.echo("👥 Creating demo participants...")

        wallet_addresses = {}
        for name in demo_wallets:
            try:
                wallet_data = wallet_manager.create_wallet(name, force=True)
                wallet_addresses[name] = wallet_data['address']
                click.echo(f"   {name.title()}: {wallet_data['address'][:16]}...")
            except Exception:
                # Wallet might already exist
                wallet_data = wallet_manager.load_wallet(name)
                wallet_addresses[name] = wallet_data['address']

        # Create genesis if needed
        if not state.blockchain_exists():
            initial_wallets = [(name, addr, 1000) for name, addr in wallet_addresses.items()]
            state.create_genesis_if_needed(initial_wallets)
            click.echo(f"🌱 Genesis block created with 1000 coins each")

        blockchain = state.load_blockchain()
        mempool = state.load_mempool()

        # Show initial balances
        click.echo(f"\n💰 Initial balances:")
        for name, address in wallet_addresses.items():
            balance = blockchain.utxo_set.get_balance(address)
            click.echo(f"   {name.title()}: {balance} coins")

        # Create transaction: Alice → Bob
        click.echo(f"\n📝 Creating transaction: Alice → Bob (250 coins)")

        from transactions.transaction import create_transaction_helper

        alice_private = wallet_manager.get_private_key('alice')
        alice_public = wallet_manager.get_public_key('alice')
        bob_address = wallet_addresses['bob']

        # Get genesis transaction hash
        genesis_tx_hash = blockchain.blocks[0].transactions[0].tx_hash

        tx1 = create_transaction_helper(
            from_private=alice_private,
            from_public=alice_public,
            utxo_hash=genesis_tx_hash,
            utxo_index=0,
            amount=250,
            to_address=bob_address,
            utxo_set=blockchain.utxo_set
        )

        if mempool.add_transaction(tx1, blockchain.utxo_set):
            click.echo(f"   ✅ Transaction added to mempool")
            click.echo(f"   📄 TX Hash: {tx1.tx_hash[:16]}...")
        else:
            click.echo(f"   ❌ Transaction rejected")

        # Create transaction: Bob → Charlie
        click.echo(f"\n📝 Creating transaction: Bob → Charlie (100 coins)")

        bob_private = wallet_manager.get_private_key('bob')
        bob_public = wallet_manager.get_public_key('bob')
        charlie_address = wallet_addresses['charlie']

        tx2 = create_transaction_helper(
            from_private=bob_private,
            from_public=bob_public,
            utxo_hash=genesis_tx_hash,
            utxo_index=1,
            amount=100,
            to_address=charlie_address,
            utxo_set=blockchain.utxo_set
        )

        if mempool.add_transaction(tx2, blockchain.utxo_set):
            click.echo(f"   ✅ Transaction added to mempool")
            click.echo(f"   📄 TX Hash: {tx2.tx_hash[:16]}...")

        click.echo(f"\n📊 Mempool status:")
        click.echo(f"   Pending transactions: {len(mempool.transactions)}")
        click.echo(f"   Total fees available: {sum(tx.calculate_fee(blockchain.utxo_set) for tx in mempool.transactions.values())} coins")

        state.save_mempool()

        click.echo(f"\n🎓 Transaction concepts demonstrated:")
        click.echo(f"   ✓ UTXO model and coin ownership")
        click.echo(f"   ✓ Digital signature verification")
        click.echo(f"   ✓ Transaction validation rules")
        click.echo(f"   ✓ Mempool management")
        click.echo(f"   ✓ Double-spend prevention")

        click.echo(f"\n💡 Mine a block to confirm these transactions:")
        click.echo(f"   chsblock mining mine-block --wallet alice")

    except Exception as e:
        click.echo(f"❌ Transaction demo error: {e}")


if __name__ == '__main__':
    demo_group()