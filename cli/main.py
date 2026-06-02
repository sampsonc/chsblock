"""
Main CLI interface for the educational blockchain.

Provides comprehensive command-line tools for:
- Wallet operations
- Mining control
- Blockchain exploration
- Educational demonstrations
"""

import click
import os
import sys
from pathlib import Path

# Add project root to Python path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from cli.wallet import wallet_group
from cli.mining import mining_group
from cli.explorer import explorer_group
from cli.demo import demo_group
from cli.network import network_group


@click.group()
@click.option('--data-dir', default='~/.chsblock', help='Data directory for blockchain files')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose output')
@click.pass_context
def cli(ctx, data_dir, verbose):
    """
    Educational Blockchain CLI

    A comprehensive command-line interface for learning blockchain concepts.
    Explore cryptography, transactions, mining, consensus, and more!

    Examples:
        chsblock wallet create alice
        chsblock mining start
        chsblock explorer blocks
        chsblock demo full-blockchain
    """
    # Ensure context object exists
    ctx.ensure_object(dict)

    # Expand user directory
    data_dir = os.path.expanduser(data_dir)

    # Store global configuration
    ctx.obj['data_dir'] = data_dir
    ctx.obj['verbose'] = verbose

    # Create data directory if it doesn't exist
    os.makedirs(data_dir, exist_ok=True)

    if verbose:
        click.echo(f"💾 Data directory: {data_dir}")


@cli.command()
@click.pass_context
def init(ctx):
    """Initialize a new blockchain in the current directory."""
    data_dir = ctx.obj['data_dir']
    verbose = ctx.obj['verbose']

    blockchain_path = os.path.join(data_dir, 'blockchain.json')
    wallets_path = os.path.join(data_dir, 'wallets')

    if os.path.exists(blockchain_path):
        click.echo("⚠️  Blockchain already exists! Use --force to reinitialize.")
        return

    click.echo("🚀 Initializing educational blockchain...")

    # Create directories
    os.makedirs(wallets_path, exist_ok=True)

    # Initialize empty blockchain
    from blockchain.chain import Blockchain
    blockchain = Blockchain()

    if verbose:
        click.echo(f"📁 Created directories:")
        click.echo(f"   • Blockchain: {blockchain_path}")
        click.echo(f"   • Wallets: {wallets_path}")

    click.echo("✅ Blockchain initialized successfully!")
    click.echo("\nNext steps:")
    click.echo("  1. Create a wallet: chsblock wallet create <name>")
    click.echo("  2. Start mining: chsblock mining start")
    click.echo("  3. Explore blocks: chsblock explorer blocks")


@cli.command()
@click.option('--format', type=click.Choice(['text', 'json']), default='text')
@click.pass_context
def status(ctx, format):
    """Show blockchain status and statistics."""
    from cli.blockchain_state import BlockchainState

    state = BlockchainState(ctx.obj['data_dir'])

    if not state.blockchain_exists():
        click.echo("❌ No blockchain found. Run 'chsblock init' first.")
        return

    stats = state.get_status()

    if format == 'json':
        import json
        click.echo(json.dumps(stats, indent=2))
    else:
        click.echo("📊 BLOCKCHAIN STATUS")
        click.echo("=" * 40)
        click.echo(f"Height: {stats['height']}")
        click.echo(f"Total Blocks: {stats['total_blocks']}")
        click.echo(f"Total Transactions: {stats['total_transactions']}")
        click.echo(f"Mining Active: {'Yes' if stats['mining_active'] else 'No'}")
        click.echo(f"UTXO Count: {stats['utxo_count']}")
        click.echo(f"Total Coin Supply: {stats['total_supply']} coins")
        click.echo(f"Difficulty: {stats['current_difficulty']}")


@cli.command()
def version():
    """Show version information."""
    click.echo("Educational Blockchain v1.0.0")
    click.echo("Phase 6: User Interface & CLI")
    click.echo("")
    click.echo("Features implemented:")
    click.echo("✅ Phase 1: Cryptographic Foundation")
    click.echo("✅ Phase 2: Transaction System")
    click.echo("✅ Phase 3: Block Structure")
    click.echo("✅ Phase 4: Blockchain Logic")
    click.echo("✅ Phase 5: Advanced Mining System")
    click.echo("✅ Phase 6: User Interface & CLI")


# Register command groups
cli.add_command(wallet_group)
cli.add_command(mining_group)
cli.add_command(explorer_group)
cli.add_command(demo_group)
cli.add_command(network_group)


if __name__ == '__main__':
    cli()