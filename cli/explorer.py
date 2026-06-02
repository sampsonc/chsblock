"""
Blockchain explorer CLI commands.

Provides comprehensive blockchain inspection tools:
- Browse blocks and transactions
- Search and filter blockchain data
- View statistics and analytics
- Examine UTXO sets and balances
"""

import click
import json
from typing import Dict, List, Optional
from datetime import datetime

from cli.blockchain_state import BlockchainState


class BlockchainExplorer:
    """Explores and analyzes blockchain data."""

    def __init__(self, data_dir: str):
        """Initialize blockchain explorer."""
        self.state = BlockchainState(data_dir)

    def get_block_info(self, block_identifier) -> Optional[Dict]:
        """Get block information by height or hash."""
        blockchain = self.state.load_blockchain()

        if not blockchain.blocks:
            return None

        # Find block by height or hash
        target_block = None

        try:
            # Try as height first
            height = int(block_identifier)
            if 0 <= height < len(blockchain.blocks):
                target_block = blockchain.blocks[height]
        except ValueError:
            # Try as hash
            for block in blockchain.blocks:
                if block.block_hash.startswith(block_identifier):
                    target_block = block
                    break

        if not target_block:
            return None

        # Build block info
        block_info = {
            'height': target_block.header.height or blockchain.blocks.index(target_block),
            'hash': target_block.block_hash,
            'previous_hash': target_block.header.previous_hash,
            'timestamp': target_block.header.timestamp,
            'difficulty': target_block.header.difficulty,
            'nonce': target_block.header.nonce,
            'merkle_root': target_block.header.merkle_root,
            'transaction_count': len(target_block.transactions),
            'transactions': []
        }

        # Add transaction details
        for tx in target_block.transactions:
            tx_info = {
                'hash': tx.tx_hash,
                'inputs': len(tx.inputs),
                'outputs': len(tx.outputs),
                'timestamp': tx.timestamp,
                'is_coinbase': hasattr(tx, 'is_coinbase') and tx.is_coinbase(),
                'total_output': sum(output.amount for output in tx.outputs)
            }

            # Add coinbase specific info
            if tx_info['is_coinbase']:
                coinbase_info = tx.get_coinbase_info()
                tx_info['block_height'] = coinbase_info['block_height']
                tx_info['miner_message'] = coinbase_info['miner_message']
                tx_info['reward'] = coinbase_info['total_reward']

            block_info['transactions'].append(tx_info)

        return block_info

    def get_transaction_info(self, tx_hash: str) -> Optional[Dict]:
        """Get transaction information by hash."""
        blockchain = self.state.load_blockchain()

        # Find transaction
        target_tx = None
        target_block = None

        for block in blockchain.blocks:
            for tx in block.transactions:
                if tx.tx_hash.startswith(tx_hash):
                    target_tx = tx
                    target_block = block
                    break
            if target_tx:
                break

        if not target_tx:
            return None

        # Build transaction info
        tx_info = {
            'hash': target_tx.tx_hash,
            'block_height': target_block.header.height or blockchain.blocks.index(target_block),
            'block_hash': target_block.block_hash,
            'timestamp': target_tx.timestamp,
            'inputs': [],
            'outputs': [],
            'is_coinbase': hasattr(target_tx, 'is_coinbase') and target_tx.is_coinbase(),
            'total_input': 0,
            'total_output': sum(output.amount for output in target_tx.outputs)
        }

        # Add input details
        for tx_input in target_tx.inputs:
            input_info = {
                'previous_tx_hash': tx_input.previous_tx_hash,
                'output_index': tx_input.output_index,
                'public_key': tx_input.public_key_hex[:16] + '...'
            }

            # Try to find the referenced output amount
            for prev_block in blockchain.blocks:
                for prev_tx in prev_block.transactions:
                    if prev_tx.tx_hash == tx_input.previous_tx_hash:
                        if tx_input.output_index < len(prev_tx.outputs):
                            prev_output = prev_tx.outputs[tx_input.output_index]
                            input_info['amount'] = prev_output.amount
                            input_info['from_address'] = prev_output.recipient_address
                            tx_info['total_input'] += prev_output.amount
                        break

            tx_info['inputs'].append(input_info)

        # Add output details
        for i, output in enumerate(target_tx.outputs):
            output_info = {
                'index': i,
                'amount': output.amount,
                'recipient_address': output.recipient_address
            }
            tx_info['outputs'].append(output_info)

        # Calculate fee
        if not tx_info['is_coinbase']:
            tx_info['fee'] = tx_info['total_input'] - tx_info['total_output']

        # Add coinbase specific info
        if tx_info['is_coinbase']:
            coinbase_info = target_tx.get_coinbase_info()
            tx_info['coinbase'] = coinbase_info

        return tx_info

    def get_blockchain_stats(self) -> Dict:
        """Get comprehensive blockchain statistics."""
        blockchain = self.state.load_blockchain()
        mempool = self.state.load_mempool()

        if not blockchain.blocks:
            return {'error': 'No blocks in blockchain'}

        # Basic stats
        stats = {
            'total_blocks': len(blockchain.blocks),
            'current_height': blockchain.height,
            'total_transactions': sum(len(block.transactions) for block in blockchain.blocks),
            'current_difficulty': blockchain.blocks[-1].header.difficulty,
            'mempool_transactions': len(mempool.transactions),
            'utxo_count': len(blockchain.utxo_set.utxos),
            'total_supply': sum(utxo.amount for utxo in blockchain.utxo_set.utxos.values())
        }

        # Calculate block times
        if len(blockchain.blocks) > 1:
            block_times = []
            for i in range(1, len(blockchain.blocks)):
                time_diff = blockchain.blocks[i].header.timestamp - blockchain.blocks[i-1].header.timestamp
                block_times.append(time_diff)

            stats['average_block_time'] = sum(block_times) / len(block_times)
            stats['latest_block_time'] = block_times[-1] if block_times else 0
            stats['min_block_time'] = min(block_times)
            stats['max_block_time'] = max(block_times)

        # Address statistics
        address_balances = {}
        for utxo in blockchain.utxo_set.utxos.values():
            address = utxo.recipient_address
            address_balances[address] = address_balances.get(address, 0) + utxo.amount

        if address_balances:
            stats['richest_address'] = max(address_balances.items(), key=lambda x: x[1])
            stats['total_addresses'] = len(address_balances)
            stats['average_balance'] = stats['total_supply'] / len(address_balances)

        # Recent block info
        latest_block = blockchain.blocks[-1]
        stats['latest_block'] = {
            'height': latest_block.header.height or len(blockchain.blocks) - 1,
            'hash': latest_block.block_hash[:16] + '...',
            'timestamp': latest_block.header.timestamp,
            'transactions': len(latest_block.transactions),
            'difficulty': latest_block.header.difficulty
        }

        return stats


@click.group(name='explorer')
@click.pass_context
def explorer_group(ctx):
    """Blockchain exploration commands."""
    pass


@explorer_group.command('blocks')
@click.option('--limit', default=10, type=int, help='Number of blocks to show')
@click.option('--start', default=None, type=int, help='Starting block height')
@click.option('--reverse', is_flag=True, help='Show newest blocks first')
@click.pass_context
def list_blocks(ctx, limit, start, reverse):
    """List blockchain blocks."""
    data_dir = ctx.obj['data_dir']

    try:
        explorer = BlockchainExplorer(data_dir)
        blockchain = explorer.state.load_blockchain()

        if not blockchain.blocks:
            click.echo("📭 No blocks in blockchain.")
            return

        # Determine block range
        total_blocks = len(blockchain.blocks)
        if start is None:
            start = total_blocks - limit if reverse else 0
        else:
            start = max(0, min(start, total_blocks - 1))

        end = min(start + limit, total_blocks)
        if reverse and start is None:
            blocks_to_show = list(reversed(blockchain.blocks[-limit:]))
        else:
            blocks_to_show = blockchain.blocks[start:end]
            if reverse:
                blocks_to_show = list(reversed(blocks_to_show))

        click.echo("🔗 BLOCKCHAIN BLOCKS")
        click.echo("=" * 60)

        for block in blocks_to_show:
            height = block.header.height or blockchain.blocks.index(block)
            timestamp = datetime.fromtimestamp(block.header.timestamp)

            click.echo(f"📦 Block #{height}")
            click.echo(f"   Hash: {block.block_hash[:32]}...")
            click.echo(f"   Time: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
            click.echo(f"   Txs: {len(block.transactions)} | Difficulty: {block.header.difficulty}")

            # Show coinbase info
            if block.transactions:
                coinbase = block.transactions[0]
                if hasattr(coinbase, 'is_coinbase') and coinbase.is_coinbase():
                    coinbase_info = coinbase.get_coinbase_info()
                    if coinbase_info['miner_message']:
                        click.echo(f"   Miner: \"{coinbase_info['miner_message']}\"")

        if total_blocks > limit:
            click.echo(f"\n... showing {len(blocks_to_show)} of {total_blocks} blocks")

    except Exception as e:
        click.echo(f"❌ Error listing blocks: {e}")


@explorer_group.command('block')
@click.argument('block_id')
@click.option('--transactions', is_flag=True, help='Show transaction details')
@click.pass_context
def show_block(ctx, block_id, transactions):
    """Show detailed block information."""
    data_dir = ctx.obj['data_dir']

    try:
        explorer = BlockchainExplorer(data_dir)
        block_info = explorer.get_block_info(block_id)

        if not block_info:
            click.echo(f"❌ Block '{block_id}' not found.")
            return

        # Block header info
        timestamp = datetime.fromtimestamp(block_info['timestamp'])

        click.echo("📦 BLOCK DETAILS")
        click.echo("=" * 50)
        click.echo(f"Height: {block_info['height']}")
        click.echo(f"Hash: {block_info['hash']}")
        click.echo(f"Previous: {block_info['previous_hash'][:32]}...")
        click.echo(f"Timestamp: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        click.echo(f"Difficulty: {block_info['difficulty']}")
        click.echo(f"Nonce: {block_info['nonce']}")
        click.echo(f"Merkle Root: {block_info['merkle_root'][:32]}...")
        click.echo(f"Transactions: {block_info['transaction_count']}")

        # Transaction summary
        click.echo(f"\n📄 TRANSACTIONS ({block_info['transaction_count']}):")
        for i, tx in enumerate(block_info['transactions']):
            icon = "🪙" if tx['is_coinbase'] else "💸"
            click.echo(f"{icon} {i+1}. {tx['hash'][:16]}... ({tx['total_output']} coins)")

            if tx['is_coinbase'] and 'miner_message' in tx:
                if tx['miner_message']:
                    click.echo(f"     Message: \"{tx['miner_message']}\"")

        # Detailed transaction info if requested
        if transactions:
            click.echo("\n🔍 TRANSACTION DETAILS:")
            for i, tx in enumerate(block_info['transactions']):
                click.echo(f"\n--- Transaction {i+1} ---")
                click.echo(f"Hash: {tx['hash']}")
                click.echo(f"Inputs: {tx['inputs']} | Outputs: {tx['outputs']}")
                click.echo(f"Total: {tx['total_output']} coins")

                if tx['is_coinbase']:
                    click.echo("Type: Coinbase (Mining Reward)")
                    if 'reward' in tx:
                        click.echo(f"Reward: {tx['reward']} coins")

    except Exception as e:
        click.echo(f"❌ Error showing block: {e}")


@explorer_group.command('transaction')
@click.argument('tx_hash')
@click.pass_context
def show_transaction(ctx, tx_hash):
    """Show detailed transaction information."""
    data_dir = ctx.obj['data_dir']

    try:
        explorer = BlockchainExplorer(data_dir)
        tx_info = explorer.get_transaction_info(tx_hash)

        if not tx_info:
            click.echo(f"❌ Transaction '{tx_hash}' not found.")
            return

        timestamp = datetime.fromtimestamp(tx_info['timestamp'])

        click.echo("💸 TRANSACTION DETAILS")
        click.echo("=" * 50)
        click.echo(f"Hash: {tx_info['hash']}")
        click.echo(f"Block: #{tx_info['block_height']} ({tx_info['block_hash'][:16]}...)")
        click.echo(f"Timestamp: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")

        if tx_info['is_coinbase']:
            click.echo("Type: Coinbase (Mining Reward)")
            coinbase_info = tx_info.get('coinbase', {})
            click.echo(f"Block Height: {coinbase_info.get('block_height', 'Unknown')}")
            if coinbase_info.get('miner_message'):
                click.echo(f"Miner Message: \"{coinbase_info['miner_message']}\"")
            click.echo(f"Total Reward: {tx_info['total_output']} coins")
        else:
            click.echo("Type: Regular Transaction")
            click.echo(f"Input Total: {tx_info['total_input']} coins")
            click.echo(f"Output Total: {tx_info['total_output']} coins")
            click.echo(f"Fee: {tx_info.get('fee', 0)} coins")

        # Show inputs
        if tx_info['inputs'] and not tx_info['is_coinbase']:
            click.echo(f"\n📥 INPUTS ({len(tx_info['inputs'])}):")
            for i, inp in enumerate(tx_info['inputs']):
                amount_str = f" ({inp['amount']} coins)" if 'amount' in inp else ""
                from_str = f" from {inp['from_address'][:16]}..." if 'from_address' in inp else ""
                click.echo(f"  {i+1}. {inp['previous_tx_hash'][:16]}...:{inp['output_index']}{amount_str}{from_str}")

        # Show outputs
        click.echo(f"\n📤 OUTPUTS ({len(tx_info['outputs'])}):")
        for output in tx_info['outputs']:
            click.echo(f"  {output['index']+1}. {output['amount']} coins → {output['recipient_address'][:16]}...")

    except Exception as e:
        click.echo(f"❌ Error showing transaction: {e}")


@explorer_group.command('stats')
@click.option('--format', type=click.Choice(['text', 'json']), default='text')
@click.pass_context
def blockchain_stats(ctx, format):
    """Show blockchain statistics."""
    data_dir = ctx.obj['data_dir']

    try:
        explorer = BlockchainExplorer(data_dir)
        stats = explorer.get_blockchain_stats()

        if 'error' in stats:
            click.echo(f"❌ {stats['error']}")
            return

        if format == 'json':
            click.echo(json.dumps(stats, indent=2, default=str))
            return

        # Text format
        click.echo("📊 BLOCKCHAIN STATISTICS")
        click.echo("=" * 50)

        # Basic stats
        click.echo(f"Total Blocks: {stats['total_blocks']}")
        click.echo(f"Current Height: {stats['current_height']}")
        click.echo(f"Total Transactions: {stats['total_transactions']}")
        click.echo(f"Current Difficulty: {stats['current_difficulty']}")
        click.echo(f"Mempool Transactions: {stats['mempool_transactions']}")

        # UTXO stats
        click.echo(f"\n💰 UTXO STATISTICS:")
        click.echo(f"Total UTXOs: {stats['utxo_count']}")
        click.echo(f"Total Supply: {stats['total_supply']} coins")

        if 'total_addresses' in stats:
            click.echo(f"Active Addresses: {stats['total_addresses']}")
            click.echo(f"Average Balance: {stats['average_balance']:.2f} coins")

        if 'richest_address' in stats:
            richest_addr, richest_balance = stats['richest_address']
            click.echo(f"Richest Address: {richest_addr[:16]}... ({richest_balance} coins)")

        # Block timing stats
        if 'average_block_time' in stats:
            click.echo(f"\n⏱️  BLOCK TIMING:")
            click.echo(f"Average Block Time: {stats['average_block_time']:.2f}s")
            click.echo(f"Latest Block Time: {stats['latest_block_time']:.2f}s")
            click.echo(f"Min Block Time: {stats['min_block_time']:.2f}s")
            click.echo(f"Max Block Time: {stats['max_block_time']:.2f}s")

        # Latest block
        latest = stats['latest_block']
        latest_time = datetime.fromtimestamp(latest['timestamp'])
        click.echo(f"\n📦 LATEST BLOCK:")
        click.echo(f"Height: {latest['height']}")
        click.echo(f"Hash: {latest['hash']}")
        click.echo(f"Time: {latest_time.strftime('%Y-%m-%d %H:%M:%S')}")
        click.echo(f"Transactions: {latest['transactions']}")

    except Exception as e:
        click.echo(f"❌ Error getting blockchain stats: {e}")


@explorer_group.command('search')
@click.argument('query')
@click.option('--type', type=click.Choice(['auto', 'block', 'transaction', 'address']), default='auto')
@click.pass_context
def search_blockchain(ctx, query, type):
    """Search blockchain data."""
    data_dir = ctx.obj['data_dir']

    try:
        explorer = BlockchainExplorer(data_dir)
        blockchain = explorer.state.load_blockchain()

        results = []

        # Auto-detect or search by type
        if type in ['auto', 'block']:
            # Search blocks by height or hash
            block_info = explorer.get_block_info(query)
            if block_info:
                results.append(('block', block_info))

        if type in ['auto', 'transaction']:
            # Search transactions by hash
            tx_info = explorer.get_transaction_info(query)
            if tx_info:
                results.append(('transaction', tx_info))

        if type in ['auto', 'address']:
            # Search for transactions involving this address
            matching_txs = []
            for block in blockchain.blocks:
                for tx in block.transactions:
                    # Check outputs
                    for output in tx.outputs:
                        if output.recipient_address.startswith(query):
                            matching_txs.append((tx, block, 'output'))

                    # Check inputs (by looking up referenced outputs)
                    for tx_input in tx.inputs:
                        # Find referenced output
                        for prev_block in blockchain.blocks:
                            for prev_tx in prev_block.transactions:
                                if prev_tx.tx_hash == tx_input.previous_tx_hash:
                                    if tx_input.output_index < len(prev_tx.outputs):
                                        prev_output = prev_tx.outputs[tx_input.output_index]
                                        if prev_output.recipient_address.startswith(query):
                                            matching_txs.append((tx, block, 'input'))

            if matching_txs:
                results.append(('address', {
                    'address': query,
                    'transactions': matching_txs[:10]  # Limit to 10 results
                }))

        # Display results
        if not results:
            click.echo(f"🔍 No results found for '{query}'")
            click.echo("💡 Try a block height, hash, transaction hash, or address")
            return

        click.echo(f"🔍 SEARCH RESULTS FOR '{query}'")
        click.echo("=" * 50)

        for result_type, data in results:
            if result_type == 'block':
                timestamp = datetime.fromtimestamp(data['timestamp'])
                click.echo(f"📦 Block #{data['height']}")
                click.echo(f"   Hash: {data['hash'][:32]}...")
                click.echo(f"   Time: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                click.echo(f"   Transactions: {data['transaction_count']}")

            elif result_type == 'transaction':
                timestamp = datetime.fromtimestamp(data['timestamp'])
                tx_type = "Coinbase" if data['is_coinbase'] else "Regular"
                click.echo(f"💸 Transaction ({tx_type})")
                click.echo(f"   Hash: {data['hash'][:32]}...")
                click.echo(f"   Block: #{data['block_height']}")
                click.echo(f"   Time: {timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                click.echo(f"   Amount: {data['total_output']} coins")

            elif result_type == 'address':
                click.echo(f"📍 Address: {data['address'][:32]}...")
                click.echo(f"   Found in {len(data['transactions'])} transactions:")

                for tx, block, direction in data['transactions'][:5]:
                    height = block.header.height or blockchain.blocks.index(block)
                    direction_icon = "📥" if direction == 'output' else "📤"
                    click.echo(f"   {direction_icon} Block #{height}: {tx.tx_hash[:16]}...")

                if len(data['transactions']) > 5:
                    click.echo(f"   ... and {len(data['transactions']) - 5} more")

    except Exception as e:
        click.echo(f"❌ Error searching blockchain: {e}")


if __name__ == '__main__':
    explorer_group()