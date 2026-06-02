"""
Wallet management CLI commands.

Provides comprehensive wallet functionality:
- Create and manage wallets
- Check balances and transaction history
- Send and receive transactions
- Import/export wallet data
"""

import click
import os
import json
from pathlib import Path
from typing import Dict, List, Optional

from crypto.signatures import generate_keypair, PrivateKey, PublicKey
from transactions.transaction import create_transaction_helper, TxOutput
from cli.blockchain_state import BlockchainState, WalletNotFoundError


class WalletManager:
    """Manages wallet storage and operations."""

    def __init__(self, data_dir: str):
        """Initialize wallet manager."""
        self.data_dir = Path(data_dir)
        self.wallets_dir = self.data_dir / 'wallets'
        self.wallets_dir.mkdir(parents=True, exist_ok=True)

    def create_wallet(self, name: str, force: bool = False) -> Dict:
        """Create a new wallet."""
        wallet_file = self.wallets_dir / f"{name}.json"

        if wallet_file.exists() and not force:
            raise ValueError(f"Wallet '{name}' already exists. Use --force to overwrite.")

        # Generate keypair
        private_key, public_key = generate_keypair()
        address = public_key.to_address()

        # Wallet data
        wallet_data = {
            'name': name,
            'address': address,
            'private_key_hex': private_key.to_hex(),
            'public_key_hex': public_key.to_hex(),
            'created_at': str(Path().absolute()),
            'version': '1.0'
        }

        # Save wallet
        with open(wallet_file, 'w') as f:
            json.dump(wallet_data, f, indent=2)

        return wallet_data

    def load_wallet(self, name: str) -> Dict:
        """Load wallet data."""
        wallet_file = self.wallets_dir / f"{name}.json"

        if not wallet_file.exists():
            raise WalletNotFoundError(f"Wallet '{name}' not found")

        with open(wallet_file, 'r') as f:
            return json.load(f)

    def list_wallets(self) -> List[str]:
        """List all available wallets."""
        if not self.wallets_dir.exists():
            return []

        return [f.stem for f in self.wallets_dir.glob('*.json')]

    def delete_wallet(self, name: str):
        """Delete a wallet."""
        wallet_file = self.wallets_dir / f"{name}.json"

        if not wallet_file.exists():
            raise WalletNotFoundError(f"Wallet '{name}' not found")

        wallet_file.unlink()

    def get_private_key(self, name: str) -> PrivateKey:
        """Get private key for wallet."""
        wallet_data = self.load_wallet(name)
        return PrivateKey.from_hex(wallet_data['private_key_hex'])

    def get_public_key(self, name: str) -> PublicKey:
        """Get public key for wallet."""
        wallet_data = self.load_wallet(name)
        return PublicKey.from_hex(wallet_data['public_key_hex'])


@click.group(name='wallet')
@click.pass_context
def wallet_group(ctx):
    """Wallet management commands."""
    pass


@wallet_group.command('create')
@click.argument('name')
@click.option('--force', is_flag=True, help='Overwrite existing wallet')
@click.option('--genesis', is_flag=True, help='Add to genesis block with initial coins')
@click.option('--amount', default=1000, help='Initial coins for genesis wallet')
@click.pass_context
def create_wallet(ctx, name, force, genesis, amount):
    """Create a new wallet."""
    data_dir = ctx.obj['data_dir']
    verbose = ctx.obj['verbose']

    try:
        wallet_manager = WalletManager(data_dir)
        wallet_data = wallet_manager.create_wallet(name, force=force)

        click.echo(f"💰 Created wallet '{name}'")
        click.echo(f"📍 Address: {wallet_data['address']}")

        if verbose:
            click.echo(f"🔐 Private Key: {wallet_data['private_key_hex'][:16]}...")
            click.echo(f"🔑 Public Key: {wallet_data['public_key_hex'][:16]}...")

        # Add to genesis if requested
        if genesis:
            state = BlockchainState(data_dir)
            if state.blockchain_exists():
                click.echo("⚠️  Blockchain already exists, cannot add to genesis")
            else:
                initial_wallets = [(name, wallet_data['address'], amount)]
                if state.create_genesis_if_needed(initial_wallets):
                    click.echo(f"🌱 Added {amount} coins to genesis block")

        click.echo("\n💡 Next steps:")
        click.echo(f"  • Check balance: chsblock wallet balance {name}")
        click.echo(f"  • Send coins: chsblock wallet send {name} <amount> <address>")

    except ValueError as e:
        click.echo(f"❌ {e}")
    except Exception as e:
        click.echo(f"❌ Error creating wallet: {e}")


@wallet_group.command('list')
@click.pass_context
def list_wallets(ctx):
    """List all wallets."""
    data_dir = ctx.obj['data_dir']

    wallet_manager = WalletManager(data_dir)
    wallets = wallet_manager.list_wallets()

    if not wallets:
        click.echo("📭 No wallets found.")
        click.echo("💡 Create one with: chsblock wallet create <name>")
        return

    click.echo("💰 Available Wallets:")
    click.echo("=" * 40)

    for wallet_name in wallets:
        try:
            wallet_data = wallet_manager.load_wallet(wallet_name)
            click.echo(f"• {wallet_name}")
            click.echo(f"  📍 {wallet_data['address']}")
        except Exception:
            click.echo(f"• {wallet_name} (⚠️  corrupted)")


@wallet_group.command('info')
@click.argument('name')
@click.option('--show-keys', is_flag=True, help='Show private and public keys')
@click.pass_context
def wallet_info(ctx, name, show_keys):
    """Show wallet information."""
    data_dir = ctx.obj['data_dir']

    try:
        wallet_manager = WalletManager(data_dir)
        wallet_data = wallet_manager.load_wallet(name)

        click.echo(f"💰 Wallet: {name}")
        click.echo("=" * 40)
        click.echo(f"Address: {wallet_data['address']}")

        if show_keys:
            click.echo(f"Private Key: {wallet_data['private_key_hex']}")
            click.echo(f"Public Key: {wallet_data['public_key_hex']}")

        # Get balance
        state = BlockchainState(data_dir)
        if state.blockchain_exists():
            blockchain = state.load_blockchain()
            balance = blockchain.utxo_set.get_balance(wallet_data['address'])
            click.echo(f"Balance: {balance} coins")

            # Get UTXOs
            utxos = [(utxo_id, utxo) for utxo_id, utxo in blockchain.utxo_set.utxos.items()
                    if utxo.recipient_address == wallet_data['address']]

            if utxos:
                click.echo(f"\nUTXOs ({len(utxos)}):")
                for utxo_id, utxo in utxos:
                    click.echo(f"  • {utxo_id}: {utxo.amount} coins")
        else:
            click.echo("Balance: Unknown (no blockchain found)")

    except WalletNotFoundError as e:
        click.echo(f"❌ {e}")
    except Exception as e:
        click.echo(f"❌ Error loading wallet: {e}")


@wallet_group.command('balance')
@click.argument('name')
@click.option('--detailed', is_flag=True, help='Show detailed UTXO breakdown')
@click.pass_context
def wallet_balance(ctx, name, detailed):
    """Check wallet balance."""
    data_dir = ctx.obj['data_dir']

    try:
        wallet_manager = WalletManager(data_dir)
        wallet_data = wallet_manager.load_wallet(name)
        address = wallet_data['address']

        state = BlockchainState(data_dir)
        if not state.blockchain_exists():
            click.echo("❌ No blockchain found. Run 'chsblock init' first.")
            return

        blockchain = state.load_blockchain()
        balance = blockchain.utxo_set.get_balance(address)

        click.echo(f"💰 {name} Balance: {balance} coins")

        if detailed:
            utxos = [(utxo_id, utxo) for utxo_id, utxo in blockchain.utxo_set.utxos.items()
                    if utxo.recipient_address == address]

            if utxos:
                click.echo(f"\n📝 UTXOs ({len(utxos)}):")
                for utxo_id, utxo in utxos:
                    tx_hash, output_index = utxo_id.split(':')
                    click.echo(f"  • {tx_hash[:16]}...:{output_index} → {utxo.amount} coins")
            else:
                click.echo("\n📝 No UTXOs found")

    except WalletNotFoundError as e:
        click.echo(f"❌ {e}")
    except Exception as e:
        click.echo(f"❌ Error checking balance: {e}")


@wallet_group.command('send')
@click.argument('from_wallet')
@click.argument('amount', type=int)
@click.argument('to_address')
@click.option('--fee', default=1, help='Transaction fee (default: 1)')
@click.option('--dry-run', is_flag=True, help='Show what would happen without sending')
@click.pass_context
def send_transaction(ctx, from_wallet, amount, to_address, fee, dry_run):
    """Send coins to another address."""
    data_dir = ctx.obj['data_dir']

    try:
        wallet_manager = WalletManager(data_dir)
        wallet_data = wallet_manager.load_wallet(from_wallet)

        state = BlockchainState(data_dir)
        if not state.blockchain_exists():
            click.echo("❌ No blockchain found. Run 'chsblock init' first.")
            return

        blockchain = state.load_blockchain()
        mempool = state.load_mempool()

        # Check balance
        balance = blockchain.utxo_set.get_balance(wallet_data['address'])
        total_needed = amount + fee

        if balance < total_needed:
            click.echo(f"❌ Insufficient funds: {balance} < {total_needed} (amount + fee)")
            return

        # Find suitable UTXO
        suitable_utxo = None
        for utxo_id, utxo in blockchain.utxo_set.utxos.items():
            if utxo.recipient_address == wallet_data['address'] and utxo.amount >= total_needed:
                suitable_utxo = (utxo_id, utxo)
                break

        if not suitable_utxo:
            click.echo("❌ No suitable UTXO found (need UTXO selection algorithm)")
            return

        utxo_id, utxo = suitable_utxo
        tx_hash, output_index = utxo_id.split(':')

        if dry_run:
            click.echo("🔍 DRY RUN - Transaction Preview:")
            click.echo("=" * 40)
            click.echo(f"From: {from_wallet} ({wallet_data['address'][:16]}...)")
            click.echo(f"To: {to_address[:16]}...")
            click.echo(f"Amount: {amount} coins")
            click.echo(f"Fee: {fee} coins")
            click.echo(f"Change: {utxo.amount - total_needed} coins")
            click.echo(f"Using UTXO: {utxo_id}")
            click.echo("\n💡 Add --confirm to actually send")
            return

        # Create transaction
        private_key = wallet_manager.get_private_key(from_wallet)
        public_key = wallet_manager.get_public_key(from_wallet)

        # Create outputs
        outputs = [TxOutput(amount, to_address)]
        change_amount = utxo.amount - total_needed
        if change_amount > 0:
            outputs.append(TxOutput(change_amount, wallet_data['address']))

        # Create and sign transaction
        tx = create_transaction_helper(
            from_private=private_key,
            from_public=public_key,
            utxo_hash=tx_hash,
            utxo_index=int(output_index),
            amount=amount,
            to_address=to_address,
            utxo_set=blockchain.utxo_set
        )

        # Add to mempool
        if mempool.add_transaction(tx, blockchain.utxo_set):
            state.save_mempool()
            click.echo("✅ Transaction sent successfully!")
            click.echo(f"📄 Transaction ID: {tx.tx_hash}")
            click.echo("💡 Transaction added to mempool. Mine a block to confirm.")
        else:
            click.echo("❌ Transaction rejected by mempool")

    except WalletNotFoundError as e:
        click.echo(f"❌ {e}")
    except Exception as e:
        click.echo(f"❌ Error sending transaction: {e}")


@wallet_group.command('history')
@click.argument('name')
@click.option('--limit', default=10, help='Maximum transactions to show')
@click.pass_context
def wallet_history(ctx, name, limit):
    """Show wallet transaction history."""
    data_dir = ctx.obj['data_dir']

    try:
        wallet_manager = WalletManager(data_dir)
        wallet_data = wallet_manager.load_wallet(name)
        address = wallet_data['address']

        state = BlockchainState(data_dir)
        if not state.blockchain_exists():
            click.echo("❌ No blockchain found.")
            return

        blockchain = state.load_blockchain()

        # Find transactions involving this address
        transactions = []
        for block in blockchain.blocks:
            for tx in block.transactions:
                # Check if transaction involves this address
                involved = False

                # Check outputs (received coins)
                for i, output in enumerate(tx.outputs):
                    if output.recipient_address == address:
                        transactions.append({
                            'type': 'received',
                            'amount': output.amount,
                            'tx_hash': tx.tx_hash,
                            'block_height': block.header.height,
                            'timestamp': tx.timestamp
                        })
                        involved = True

                # Check inputs (spent coins)
                for tx_input in tx.inputs:
                    # Find the output being spent
                    for prev_block in blockchain.blocks:
                        for prev_tx in prev_block.transactions:
                            if prev_tx.tx_hash == tx_input.previous_tx_hash:
                                if tx_input.output_index < len(prev_tx.outputs):
                                    prev_output = prev_tx.outputs[tx_input.output_index]
                                    if prev_output.recipient_address == address:
                                        transactions.append({
                                            'type': 'sent',
                                            'amount': prev_output.amount,
                                            'tx_hash': tx.tx_hash,
                                            'block_height': block.header.height,
                                            'timestamp': tx.timestamp
                                        })
                                        involved = True

        # Sort by timestamp (newest first)
        transactions.sort(key=lambda x: x['timestamp'], reverse=True)

        # Display
        if not transactions:
            click.echo(f"📭 No transactions found for wallet '{name}'")
            return

        click.echo(f"📊 Transaction History for '{name}'")
        click.echo("=" * 60)

        for i, tx in enumerate(transactions[:limit]):
            direction = "📥" if tx['type'] == 'received' else "📤"
            sign = "+" if tx['type'] == 'received' else "-"

            click.echo(f"{direction} {sign}{tx['amount']} coins | Block #{tx['block_height']} | {tx['tx_hash'][:16]}...")

        if len(transactions) > limit:
            click.echo(f"\n... and {len(transactions) - limit} more transactions")

    except WalletNotFoundError as e:
        click.echo(f"❌ {e}")
    except Exception as e:
        click.echo(f"❌ Error loading transaction history: {e}")


@wallet_group.command('delete')
@click.argument('name')
@click.option('--confirm', is_flag=True, help='Confirm deletion')
@click.pass_context
def delete_wallet(ctx, name, confirm):
    """Delete a wallet."""
    if not confirm:
        click.echo(f"⚠️  This will permanently delete wallet '{name}'")
        click.echo("💡 Add --confirm to proceed")
        return

    data_dir = ctx.obj['data_dir']

    try:
        wallet_manager = WalletManager(data_dir)
        wallet_manager.delete_wallet(name)
        click.echo(f"🗑️  Deleted wallet '{name}'")
    except WalletNotFoundError as e:
        click.echo(f"❌ {e}")
    except Exception as e:
        click.echo(f"❌ Error deleting wallet: {e}")


if __name__ == '__main__':
    wallet_group()