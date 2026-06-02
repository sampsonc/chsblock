"""
Mining control CLI commands.

Provides comprehensive mining management:
- Start and stop mining operations
- Monitor mining status and statistics
- Configure mining parameters
- Manage multiple miners
"""

import click
import time
import threading
from typing import Dict, List, Optional

from mining.miner import Miner, MiningPool
from mining.difficulty import DifficultyAdjuster
from cli.blockchain_state import BlockchainState
from cli.wallet import WalletManager


class MiningController:
    """Controls mining operations for the CLI."""

    def __init__(self, data_dir: str):
        """Initialize mining controller."""
        self.data_dir = data_dir
        self.state = BlockchainState(data_dir)
        self.wallet_manager = WalletManager(data_dir)

        # Mining state
        self.mining_active = False
        self.mining_thread: Optional[threading.Thread] = None
        self.stop_mining = False
        self.mining_pool: Optional[MiningPool] = None
        self.miners: List[Miner] = []

    def create_miner(self, name: str, wallet_name: str, hash_rate: float = 100.0,
                    efficiency: float = 1.0, message: str = "") -> Miner:
        """Create a new miner."""
        try:
            wallet_data = self.wallet_manager.load_wallet(wallet_name)
            address = wallet_data['address']

            miner = Miner(
                name=name,
                address=address,
                hash_rate=hash_rate,
                efficiency=efficiency,
                message=message or f"{name} mining for education!"
            )

            return miner
        except Exception as e:
            raise ValueError(f"Failed to create miner: {e}")

    def start_mining(self, miner_configs: List[Dict], auto_mine: bool = True):
        """Start mining with configured miners."""
        if self.mining_active:
            raise ValueError("Mining already active")

        # Create miners
        self.miners = []
        for config in miner_configs:
            miner = self.create_miner(
                name=config['name'],
                wallet_name=config['wallet'],
                hash_rate=config.get('hash_rate', 100.0),
                efficiency=config.get('efficiency', 1.0),
                message=config.get('message', '')
            )
            self.miners.append(miner)

        # Create mining pool
        blockchain = self.state.load_blockchain()
        mempool = self.state.load_mempool()
        self.mining_pool = MiningPool(self.miners, blockchain, mempool)

        # Start mining thread
        self.mining_active = True
        self.stop_mining = False

        if auto_mine:
            self.mining_thread = threading.Thread(
                target=self._mining_loop,
                daemon=True
            )
            self.mining_thread.start()

    def stop_mining_operations(self):
        """Stop all mining operations."""
        self.mining_active = False
        self.stop_mining = True

        if self.mining_thread and self.mining_thread.is_alive():
            self.mining_thread.join(timeout=5)

        self.mining_thread = None
        self.mining_pool = None

    def _mining_loop(self):
        """Main mining loop (runs in background thread)."""
        while self.mining_active and not self.stop_mining:
            try:
                # Mine next block
                result = self.mining_pool.mine_next_block(max_time=30.0)

                if result and result.success:
                    # Save updated blockchain and mempool
                    self.state.save_blockchain()
                    self.state.save_mempool()

                    print(f"🎉 Block {result.block.header.height} mined by {result.miner_name}!")
                else:
                    print("⏱️  Mining attempt timed out, trying again...")

                # Brief pause before next attempt
                time.sleep(1)

            except Exception as e:
                print(f"❌ Mining error: {e}")
                time.sleep(5)

    def get_status(self) -> Dict:
        """Get mining status and statistics."""
        status = {
            'mining_active': self.mining_active,
            'miner_count': len(self.miners),
            'total_hash_rate': sum(miner.hash_rate for miner in self.miners),
            'miners': []
        }

        # Add individual miner stats
        for miner in self.miners:
            miner_status = miner.get_status()
            status['miners'].append(miner_status)

        # Add pool stats if available
        if self.mining_pool:
            pool_stats = self.mining_pool.get_pool_statistics()
            status['pool_stats'] = pool_stats

        return status


@click.group(name='mining')
@click.pass_context
def mining_group(ctx):
    """Mining control commands."""
    pass


@mining_group.command('start')
@click.option('--wallet', required=True, help='Wallet to mine for')
@click.option('--name', help='Miner name (defaults to wallet name)')
@click.option('--hash-rate', default=100.0, type=float, help='Hash rate (H/s)')
@click.option('--efficiency', default=1.0, type=float, help='Mining efficiency factor')
@click.option('--message', help='Miner message for coinbase')
@click.option('--background', is_flag=True, help='Run mining in background')
@click.pass_context
def start_mining(ctx, wallet, name, hash_rate, efficiency, message, background):
    """Start mining operation."""
    data_dir = ctx.obj['data_dir']

    try:
        controller = MiningController(data_dir)

        # Check if blockchain exists
        if not controller.state.blockchain_exists():
            click.echo("❌ No blockchain found. Run 'chsblock init' first.")
            return

        # Check if wallet exists
        try:
            controller.wallet_manager.load_wallet(wallet)
        except Exception:
            click.echo(f"❌ Wallet '{wallet}' not found. Create it first.")
            return

        # Configure miner
        miner_config = {
            'name': name or wallet,
            'wallet': wallet,
            'hash_rate': hash_rate,
            'efficiency': efficiency,
            'message': message or f"Mining with {wallet}!"
        }

        click.echo(f"⛏️  Starting mining...")
        click.echo(f"   Miner: {miner_config['name']}")
        click.echo(f"   Wallet: {wallet}")
        click.echo(f"   Hash Rate: {hash_rate} H/s")
        click.echo(f"   Efficiency: {efficiency:.1%}")

        controller.start_mining([miner_config], auto_mine=True)

        if background:
            click.echo("✅ Mining started in background!")
            click.echo("💡 Use 'chsblock mining status' to monitor progress")
        else:
            click.echo("✅ Mining started! Press Ctrl+C to stop...")
            try:
                # Keep the main thread alive
                while controller.mining_active:
                    time.sleep(1)
            except KeyboardInterrupt:
                click.echo("\n⏹️  Stopping mining...")
                controller.stop_mining_operations()
                click.echo("✅ Mining stopped.")

    except Exception as e:
        click.echo(f"❌ Error starting mining: {e}")


@mining_group.command('stop')
@click.pass_context
def stop_mining(ctx):
    """Stop mining operation."""
    data_dir = ctx.obj['data_dir']

    try:
        controller = MiningController(data_dir)

        if not controller.mining_active:
            click.echo("ℹ️  Mining is not currently active.")
            return

        controller.stop_mining_operations()
        click.echo("⏹️  Mining stopped successfully!")

    except Exception as e:
        click.echo(f"❌ Error stopping mining: {e}")


@mining_group.command('status')
@click.option('--detailed', is_flag=True, help='Show detailed mining statistics')
@click.pass_context
def mining_status(ctx, detailed):
    """Show mining status and statistics."""
    data_dir = ctx.obj['data_dir']

    try:
        controller = MiningController(data_dir)
        status = controller.get_status()

        click.echo("⛏️  MINING STATUS")
        click.echo("=" * 40)
        click.echo(f"Mining Active: {'Yes' if status['mining_active'] else 'No'}")
        click.echo(f"Miners: {status['miner_count']}")
        click.echo(f"Total Hash Rate: {status['total_hash_rate']:.1f} H/s")

        if status['miners']:
            click.echo("\n👨‍💻 MINERS:")
            for miner_status in status['miners']:
                mining_indicator = "🟢" if miner_status['is_mining'] else "⚪"
                click.echo(f"{mining_indicator} {miner_status['name']}")
                click.echo(f"   Address: {miner_status['address'][:16]}...")
                click.echo(f"   Hash Rate: {miner_status['hash_rate']:.1f} H/s")
                click.echo(f"   Blocks Mined: {miner_status['stats'].blocks_mined}")
                click.echo(f"   Total Rewards: {miner_status['stats'].total_rewards} coins")

                if detailed:
                    stats = miner_status['stats']
                    click.echo(f"   Hash Attempts: {stats.total_hash_attempts:,}")
                    click.echo(f"   Mining Time: {stats.total_mining_time:.2f}s")
                    click.echo(f"   Avg Hash Rate: {stats.average_hash_rate:.1f} H/s")

        # Show pool statistics
        if detailed and 'pool_stats' in status:
            pool_stats = status['pool_stats']
            click.echo("\n🏊‍♂️ POOL STATISTICS:")
            click.echo(f"Total Blocks Mined: {pool_stats['total_blocks_mined']}")
            click.echo(f"Average Block Time: {pool_stats['average_block_time']:.2f}s")

            if pool_stats['win_percentages']:
                click.echo("\nWin Distribution:")
                for miner_name, percentage in pool_stats['win_percentages'].items():
                    wins = pool_stats['miner_wins'][miner_name]
                    click.echo(f"  {miner_name}: {wins} wins ({percentage:.1f}%)")

    except Exception as e:
        click.echo(f"❌ Error getting mining status: {e}")


@mining_group.command('mine-block')
@click.option('--wallet', required=True, help='Wallet to mine for')
@click.option('--timeout', default=60, type=int, help='Mining timeout (seconds)')
@click.pass_context
def mine_single_block(ctx, wallet, timeout):
    """Mine a single block manually."""
    data_dir = ctx.obj['data_dir']

    try:
        controller = MiningController(data_dir)

        # Check prerequisites
        if not controller.state.blockchain_exists():
            click.echo("❌ No blockchain found.")
            return

        try:
            controller.wallet_manager.load_wallet(wallet)
        except Exception:
            click.echo(f"❌ Wallet '{wallet}' not found.")
            return

        # Create temporary miner
        miner_config = {
            'name': f"temp-{wallet}",
            'wallet': wallet,
            'hash_rate': 1000.0,  # High hash rate for single block
            'efficiency': 1.0
        }

        click.echo(f"⛏️  Mining single block with wallet '{wallet}'...")
        click.echo(f"⏱️  Timeout: {timeout} seconds")

        # Start mining
        controller.start_mining([miner_config], auto_mine=False)

        # Mine one block
        result = controller.mining_pool.mine_next_block(max_time=timeout)

        if result and result.success:
            controller.state.save_blockchain()
            controller.state.save_mempool()

            click.echo("🎉 Block mined successfully!")
            click.echo(f"   Block Height: {result.block.header.height}")
            click.echo(f"   Block Hash: {result.block.block_hash[:16]}...")
            click.echo(f"   Mining Time: {result.mining_time:.2f}s")
            click.echo(f"   Hash Attempts: {result.hash_attempts:,}")
            click.echo(f"   Hash Rate: {result.hash_rate:.1f} H/s")

            # Show reward info
            coinbase = result.block.transactions[0]
            total_reward = sum(output.amount for output in coinbase.outputs
                             if output.recipient_address == controller.wallet_manager.load_wallet(wallet)['address'])
            click.echo(f"   Reward: {total_reward} coins")

        else:
            click.echo(f"❌ Mining failed within {timeout} seconds")
            click.echo("💡 Try increasing timeout or lowering difficulty")

        # Clean up
        controller.stop_mining_operations()

    except Exception as e:
        click.echo(f"❌ Error mining block: {e}")


@mining_group.command('difficulty')
@click.option('--adjust', is_flag=True, help='Show difficulty adjustment analysis')
@click.pass_context
def difficulty_info(ctx, adjust):
    """Show current difficulty and adjustment information."""
    data_dir = ctx.obj['data_dir']

    try:
        state = BlockchainState(data_dir)

        if not state.blockchain_exists():
            click.echo("❌ No blockchain found.")
            return

        blockchain = state.load_blockchain()

        if not blockchain.blocks:
            click.echo("❌ No blocks in blockchain.")
            return

        current_difficulty = blockchain.blocks[-1].header.difficulty

        click.echo("🎯 DIFFICULTY INFORMATION")
        click.echo("=" * 40)
        click.echo(f"Current Difficulty: {current_difficulty}")

        # Show recent block times
        if len(blockchain.blocks) > 1:
            recent_times = []
            for i in range(max(1, len(blockchain.blocks) - 5), len(blockchain.blocks)):
                if i < len(blockchain.blocks):
                    current_block = blockchain.blocks[i]
                    prev_block = blockchain.blocks[i-1]
                    block_time = current_block.header.timestamp - prev_block.header.timestamp
                    recent_times.append(block_time)

            if recent_times:
                avg_time = sum(recent_times) / len(recent_times)
                click.echo(f"Recent Avg Block Time: {avg_time:.1f}s")
                click.echo(f"Target Block Time: {blockchain.consensus.target_block_time}s")

                # Show individual recent times
                click.echo("\nRecent Block Times:")
                for i, block_time in enumerate(recent_times[-5:], 1):
                    block_num = len(blockchain.blocks) - len(recent_times) + i
                    click.echo(f"  Block #{block_num}: {block_time:.1f}s")

        if adjust:
            # Show difficulty adjustment analysis
            adjuster = DifficultyAdjuster()
            next_difficulty = adjuster.get_next_difficulty(blockchain.blocks)

            click.echo(f"\nNext Block Difficulty: {next_difficulty}")

            if next_difficulty != current_difficulty:
                change = "increase" if next_difficulty > current_difficulty else "decrease"
                pct_change = abs((next_difficulty - current_difficulty) / current_difficulty) * 100
                click.echo(f"Adjustment: {change} by {pct_change:.1f}%")

            # Show when next adjustment will occur
            blocks_until_adjustment = blockchain.consensus.difficulty_adjustment_interval - (blockchain.height % blockchain.consensus.difficulty_adjustment_interval)
            if blocks_until_adjustment == blockchain.consensus.difficulty_adjustment_interval:
                blocks_until_adjustment = 0

            click.echo(f"Blocks until next adjustment: {blocks_until_adjustment}")

    except Exception as e:
        click.echo(f"❌ Error getting difficulty info: {e}")


if __name__ == '__main__':
    mining_group()