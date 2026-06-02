"""
Network simulation CLI commands.

Provides educational network simulation:
- Multi-node blockchain simulation
- Consensus demonstration
- Network partition scenarios
- Fork resolution examples
"""

import click
import os
import json
import shutil
from pathlib import Path
from typing import List, Dict, Optional

from cli.blockchain_state import BlockchainState
from cli.wallet import WalletManager
from cli.mining import MiningController


class NetworkNode:
    """Represents a blockchain network node."""

    def __init__(self, name: str, data_dir: str):
        """Initialize network node."""
        self.name = name
        self.node_dir = Path(data_dir) / f"node_{name}"
        self.node_dir.mkdir(parents=True, exist_ok=True)

        # Node components
        self.state = BlockchainState(str(self.node_dir))
        self.wallet_manager = WalletManager(str(self.node_dir))
        self.mining_controller = MiningController(str(self.node_dir))

    def get_status(self) -> Dict:
        """Get node status."""
        if not self.state.blockchain_exists():
            return {
                'name': self.name,
                'status': 'uninitialized',
                'blocks': 0,
                'height': -1
            }

        blockchain = self.state.load_blockchain()
        return {
            'name': self.name,
            'status': 'active',
            'blocks': len(blockchain.blocks),
            'height': blockchain.height,
            'latest_hash': blockchain.blocks[-1].block_hash[:16] + '...' if blockchain.blocks else None,
            'utxo_count': len(blockchain.utxo_set.utxos),
            'total_supply': sum(utxo.amount for utxo in blockchain.utxo_set.utxos.values())
        }

    def sync_from(self, other_node: 'NetworkNode'):
        """Sync blockchain from another node."""
        if not other_node.state.blockchain_exists():
            return False

        # Copy blockchain files
        other_blockchain_file = other_node.state.blockchain_file
        if other_blockchain_file.exists():
            shutil.copy2(other_blockchain_file, self.state.blockchain_file)
            return True

        return False


class NetworkSimulator:
    """Simulates a blockchain network with multiple nodes."""

    def __init__(self, data_dir: str):
        """Initialize network simulator."""
        self.network_dir = Path(data_dir) / "network"
        self.network_dir.mkdir(parents=True, exist_ok=True)
        self.nodes: Dict[str, NetworkNode] = {}

    def create_node(self, name: str) -> NetworkNode:
        """Create a new network node."""
        node = NetworkNode(name, str(self.network_dir))
        self.nodes[name] = node
        return node

    def get_node(self, name: str) -> Optional[NetworkNode]:
        """Get a node by name."""
        return self.nodes.get(name)

    def list_nodes(self) -> List[str]:
        """List all node names."""
        return list(self.nodes.keys())

    def sync_network(self, source_node: str):
        """Sync all nodes from a source node."""
        if source_node not in self.nodes:
            return False

        source = self.nodes[source_node]
        synced_count = 0

        for name, node in self.nodes.items():
            if name != source_node:
                if node.sync_from(source):
                    synced_count += 1

        return synced_count

    def create_fork_scenario(self, node_a: str, node_b: str):
        """Create a fork scenario between two nodes."""
        # This would involve creating different blocks on each node
        # For educational purposes, we'll simulate this
        pass


@click.group(name='network')
@click.pass_context
def network_group(ctx):
    """Network simulation commands."""
    pass


@network_group.command('create')
@click.argument('node_name')
@click.option('--genesis', is_flag=True, help='Create genesis block')
@click.option('--sync-from', help='Sync from existing node')
@click.pass_context
def create_node(ctx, node_name, genesis, sync_from):
    """Create a new network node."""
    data_dir = ctx.obj['data_dir']

    try:
        simulator = NetworkSimulator(data_dir)
        node = simulator.create_node(node_name)

        click.echo(f"🌐 Created network node '{node_name}'")
        click.echo(f"📁 Node directory: {node.node_dir}")

        if sync_from:
            source_node = simulator.get_node(sync_from)
            if source_node and node.sync_from(source_node):
                click.echo(f"🔄 Synced blockchain from '{sync_from}'")
            else:
                click.echo(f"⚠️  Could not sync from '{sync_from}'")

        elif genesis:
            # Create genesis block for this node
            from transactions.transaction import TxOutput

            # Create a default wallet for this node
            wallet_data = node.wallet_manager.create_wallet(node_name, force=True)

            initial_utxos = [TxOutput(1000, wallet_data['address'])]
            node.state.create_genesis_if_needed([(node_name, wallet_data['address'], 1000)])

            click.echo(f"🌱 Created genesis block")
            click.echo(f"💰 Initial balance: 1000 coins")

        status = node.get_status()
        click.echo(f"📊 Node status: {status['status']}")
        click.echo(f"📦 Blocks: {status['blocks']}")

    except Exception as e:
        click.echo(f"❌ Error creating node: {e}")


@network_group.command('list')
@click.pass_context
def list_nodes(ctx):
    """List all network nodes."""
    data_dir = ctx.obj['data_dir']

    try:
        simulator = NetworkSimulator(data_dir)

        # Find existing nodes
        network_dir = Path(data_dir) / "network"
        if not network_dir.exists():
            click.echo("📭 No network nodes found.")
            return

        node_dirs = [d for d in network_dir.iterdir() if d.is_dir() and d.name.startswith('node_')]

        if not node_dirs:
            click.echo("📭 No network nodes found.")
            return

        click.echo("🌐 NETWORK NODES")
        click.echo("=" * 50)

        for node_dir in node_dirs:
            node_name = node_dir.name.replace('node_', '')
            node = simulator.create_node(node_name)  # Load existing node
            status = node.get_status()

            status_icon = "🟢" if status['status'] == 'active' else "⚪"
            click.echo(f"{status_icon} {status['name']}")
            click.echo(f"   Status: {status['status']}")
            click.echo(f"   Blocks: {status['blocks']}")
            click.echo(f"   Height: {status['height']}")

            if status.get('latest_hash'):
                click.echo(f"   Latest: {status['latest_hash']}")

    except Exception as e:
        click.echo(f"❌ Error listing nodes: {e}")


@network_group.command('status')
@click.argument('node_name', required=False)
@click.pass_context
def node_status(ctx, node_name):
    """Show status of network node(s)."""
    data_dir = ctx.obj['data_dir']

    try:
        simulator = NetworkSimulator(data_dir)
        network_dir = Path(data_dir) / "network"

        if node_name:
            # Show specific node
            node_dir = network_dir / f"node_{node_name}"
            if not node_dir.exists():
                click.echo(f"❌ Node '{node_name}' not found.")
                return

            node = simulator.create_node(node_name)
            status = node.get_status()

            click.echo(f"🌐 NODE STATUS: {node_name}")
            click.echo("=" * 30)
            click.echo(f"Status: {status['status']}")
            click.echo(f"Blocks: {status['blocks']}")
            click.echo(f"Height: {status['height']}")

            if status.get('latest_hash'):
                click.echo(f"Latest Hash: {status['latest_hash']}")
                click.echo(f"UTXOs: {status['utxo_count']}")
                click.echo(f"Total Supply: {status['total_supply']} coins")

        else:
            # Show all nodes
            if not network_dir.exists():
                click.echo("📭 No network found.")
                return

            node_dirs = [d for d in network_dir.iterdir() if d.is_dir() and d.name.startswith('node_')]

            if not node_dirs:
                click.echo("📭 No nodes in network.")
                return

            click.echo("🌐 NETWORK STATUS")
            click.echo("=" * 40)

            consensus = True
            latest_hashes = set()

            for node_dir in node_dirs:
                node_name = node_dir.name.replace('node_', '')
                node = simulator.create_node(node_name)
                status = node.get_status()

                status_icon = "🟢" if status['status'] == 'active' else "⚪"
                click.echo(f"{status_icon} {node_name}: {status['blocks']} blocks")

                if status.get('latest_hash'):
                    latest_hashes.add(status['latest_hash'])

            # Check consensus
            if len(latest_hashes) > 1:
                click.echo(f"\n⚠️  Network fork detected! ({len(latest_hashes)} different chains)")
                consensus = False
            elif len(latest_hashes) == 1:
                click.echo(f"\n✅ Network consensus achieved")

            click.echo(f"📊 Consensus: {'Yes' if consensus else 'No'}")

    except Exception as e:
        click.echo(f"❌ Error getting node status: {e}")


@network_group.command('sync')
@click.option('--source', required=True, help='Source node to sync from')
@click.option('--target', help='Target node (if not specified, syncs all)')
@click.pass_context
def sync_nodes(ctx, source, target):
    """Sync blockchain between nodes."""
    data_dir = ctx.obj['data_dir']

    try:
        simulator = NetworkSimulator(data_dir)
        network_dir = Path(data_dir) / "network"

        # Load source node
        source_dir = network_dir / f"node_{source}"
        if not source_dir.exists():
            click.echo(f"❌ Source node '{source}' not found.")
            return

        source_node = simulator.create_node(source)
        if not source_node.state.blockchain_exists():
            click.echo(f"❌ Source node '{source}' has no blockchain.")
            return

        source_status = source_node.get_status()
        click.echo(f"🔄 Syncing from '{source}' ({source_status['blocks']} blocks)")

        if target:
            # Sync specific target
            target_dir = network_dir / f"node_{target}"
            if not target_dir.exists():
                click.echo(f"❌ Target node '{target}' not found.")
                return

            target_node = simulator.create_node(target)
            if target_node.sync_from(source_node):
                target_status = target_node.get_status()
                click.echo(f"✅ Synced '{target}' → {target_status['blocks']} blocks")
            else:
                click.echo(f"❌ Failed to sync '{target}'")

        else:
            # Sync all nodes
            node_dirs = [d for d in network_dir.iterdir()
                        if d.is_dir() and d.name.startswith('node_') and d.name != f"node_{source}"]

            synced_count = 0
            for node_dir in node_dirs:
                node_name = node_dir.name.replace('node_', '')
                node = simulator.create_node(node_name)

                if node.sync_from(source_node):
                    synced_count += 1
                    click.echo(f"✅ Synced '{node_name}'")
                else:
                    click.echo(f"❌ Failed to sync '{node_name}'")

            click.echo(f"\n📊 Synced {synced_count} nodes")

    except Exception as e:
        click.echo(f"❌ Error syncing nodes: {e}")


@network_group.command('mine')
@click.argument('node_name')
@click.option('--blocks', default=1, type=int, help='Number of blocks to mine')
@click.pass_context
def mine_on_node(ctx, node_name, blocks):
    """Mine blocks on a specific node."""
    data_dir = ctx.obj['data_dir']

    try:
        simulator = NetworkSimulator(data_dir)
        network_dir = Path(data_dir) / "network"

        node_dir = network_dir / f"node_{node_name}"
        if not node_dir.exists():
            click.echo(f"❌ Node '{node_name}' not found.")
            return

        node = simulator.create_node(node_name)
        if not node.state.blockchain_exists():
            click.echo(f"❌ Node '{node_name}' has no blockchain.")
            return

        # Check for wallet
        wallets = node.wallet_manager.list_wallets()
        if not wallets:
            # Create default wallet
            wallet_data = node.wallet_manager.create_wallet(node_name, force=True)
            click.echo(f"👤 Created wallet for {node_name}")
            wallet_name = node_name
        else:
            wallet_name = wallets[0]

        click.echo(f"⛏️  Mining {blocks} block(s) on node '{node_name}'...")

        # Mine blocks
        for i in range(blocks):
            click.echo(f"\n🔨 Mining block {i+1}/{blocks}")

            miner_config = {
                'name': f"{node_name}-miner",
                'wallet': wallet_name,
                'hash_rate': 1000.0,
                'efficiency': 1.0,
                'message': f"Mined by {node_name}"
            }

            node.mining_controller.start_mining([miner_config], auto_mine=False)
            result = node.mining_controller.mining_pool.mine_next_block(max_time=30.0)

            if result and result.success:
                node.state.save_blockchain()
                click.echo(f"   ✅ Block {result.block.header.height} mined!")
                click.echo(f"   ⏱️  Time: {result.mining_time:.2f}s")
            else:
                click.echo(f"   ❌ Mining timed out")
                break

            node.mining_controller.stop_mining_operations()

        # Show final status
        final_status = node.get_status()
        click.echo(f"\n📊 Final status: {final_status['blocks']} blocks")

    except Exception as e:
        click.echo(f"❌ Error mining on node: {e}")


@network_group.command('demo-fork')
@click.option('--node-a', default='alice', help='First node name')
@click.option('--node-b', default='bob', help='Second node name')
@click.pass_context
def demo_fork_resolution(ctx, node_a, node_b):
    """Demonstrate fork creation and resolution."""
    data_dir = ctx.obj['data_dir']

    click.echo("🍴 FORK RESOLUTION DEMONSTRATION")
    click.echo("=" * 40)

    try:
        simulator = NetworkSimulator(data_dir)

        click.echo("1️⃣  Setting up two nodes...")

        # Create nodes
        for node_name in [node_a, node_b]:
            node = simulator.create_node(node_name)

            # Create wallet and genesis if needed
            if not node.state.blockchain_exists():
                wallet_data = node.wallet_manager.create_wallet(node_name, force=True)
                initial_wallets = [(node_name, wallet_data['address'], 1000)]
                node.state.create_genesis_if_needed(initial_wallets)

        # Sync nodes initially
        node_a_obj = simulator.get_node(node_a)
        node_b_obj = simulator.get_node(node_b)
        node_b_obj.sync_from(node_a_obj)

        click.echo(f"   ✅ Created and synced nodes '{node_a}' and '{node_b}'")

        click.echo(f"\n2️⃣  Creating fork by mining on separate nodes...")

        # Mine on node A
        click.echo(f"   🔨 Mining on {node_a}...")
        wallets_a = node_a_obj.wallet_manager.list_wallets()
        miner_config_a = {
            'name': f"{node_a}-miner",
            'wallet': wallets_a[0],
            'hash_rate': 1000.0,
            'efficiency': 1.0,
            'message': f"Fork A by {node_a}"
        }

        node_a_obj.mining_controller.start_mining([miner_config_a], auto_mine=False)
        result_a = node_a_obj.mining_controller.mining_pool.mine_next_block(max_time=30.0)
        node_a_obj.mining_controller.stop_mining_operations()

        if result_a and result_a.success:
            node_a_obj.state.save_blockchain()
            click.echo(f"   ✅ {node_a} mined block: {result_a.block.block_hash[:16]}...")

        # Mine on node B (creating fork)
        click.echo(f"   🔨 Mining on {node_b}...")
        wallets_b = node_b_obj.wallet_manager.list_wallets()
        miner_config_b = {
            'name': f"{node_b}-miner",
            'wallet': wallets_b[0],
            'hash_rate': 1000.0,
            'efficiency': 1.0,
            'message': f"Fork B by {node_b}"
        }

        node_b_obj.mining_controller.start_mining([miner_config_b], auto_mine=False)
        result_b = node_b_obj.mining_controller.mining_pool.mine_next_block(max_time=30.0)
        node_b_obj.mining_controller.stop_mining_operations()

        if result_b and result_b.success:
            node_b_obj.state.save_blockchain()
            click.echo(f"   ✅ {node_b} mined block: {result_b.block.block_hash[:16]}...")

        click.echo(f"\n3️⃣  Checking for fork...")

        status_a = node_a_obj.get_status()
        status_b = node_b_obj.get_status()

        if status_a.get('latest_hash') != status_b.get('latest_hash'):
            click.echo(f"   🍴 Fork detected!")
            click.echo(f"   {node_a}: {status_a.get('latest_hash')}")
            click.echo(f"   {node_b}: {status_b.get('latest_hash')}")

            click.echo(f"\n4️⃣  Demonstrating resolution (longest chain wins)...")

            # Mine additional block on A to make it longer
            click.echo(f"   🔨 {node_a} mines another block to win...")

            node_a_obj.mining_controller.start_mining([miner_config_a], auto_mine=False)
            result_a2 = node_a_obj.mining_controller.mining_pool.mine_next_block(max_time=30.0)
            node_a_obj.mining_controller.stop_mining_operations()

            if result_a2 and result_a2.success:
                node_a_obj.state.save_blockchain()
                click.echo(f"   ✅ {node_a} chain is now longer!")

                # Sync B from A (resolution)
                click.echo(f"   🔄 {node_b} adopts longer chain...")
                node_b_obj.sync_from(node_a_obj)

                final_status_a = node_a_obj.get_status()
                final_status_b = node_b_obj.get_status()

                if final_status_a.get('latest_hash') == final_status_b.get('latest_hash'):
                    click.echo(f"   ✅ Fork resolved! Both nodes on same chain.")
                    click.echo(f"   Winner: {node_a} (longest chain rule)")
                else:
                    click.echo(f"   ❌ Fork not resolved")
            else:
                click.echo(f"   ❌ Additional mining failed")
        else:
            click.echo(f"   ℹ️  No fork created (same block hashes)")

        click.echo(f"\n🎓 Fork resolution concepts demonstrated:")
        click.echo(f"   ✓ Network partitions create forks")
        click.echo(f"   ✓ Longest chain rule resolves conflicts")
        click.echo(f"   ✓ Nodes automatically adopt longer chains")
        click.echo(f"   ✓ Consensus emerges without central authority")

    except Exception as e:
        click.echo(f"❌ Fork demo error: {e}")


@network_group.command('reset')
@click.option('--confirm', is_flag=True, help='Confirm network reset')
@click.pass_context
def reset_network(ctx, confirm):
    """Reset entire network simulation."""
    if not confirm:
        click.echo("⚠️  This will delete all network nodes and data.")
        click.echo("💡 Add --confirm to proceed")
        return

    data_dir = ctx.obj['data_dir']
    network_dir = Path(data_dir) / "network"

    if network_dir.exists():
        shutil.rmtree(network_dir)
        click.echo("🧹 Network reset complete!")
    else:
        click.echo("ℹ️  No network to reset.")


if __name__ == '__main__':
    network_group()