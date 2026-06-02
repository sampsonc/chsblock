"""
Tests for the CLI interface functionality.

Tests Phase 6 CLI functionality including:
- CLI command execution
- Wallet management commands
- Mining control commands
- Blockchain explorer commands
- Demo functionality
"""

import unittest
import tempfile
import shutil
import os
from pathlib import Path
from click.testing import CliRunner

# Add project root to path
import sys
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from cli.main import cli
from cli.blockchain_state import BlockchainState
from cli.wallet import WalletManager


class TestCLIBasicFunctionality(unittest.TestCase):
    """Test basic CLI functionality."""

    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp()
        self.runner = CliRunner()

    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_cli_help(self):
        """Test CLI help command."""
        result = self.runner.invoke(cli, ['--help'])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('Educational Blockchain CLI', result.output)

    def test_version_command(self):
        """Test version command."""
        result = self.runner.invoke(cli, ['version'])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('Educational Blockchain v1.0.0', result.output)
        self.assertIn('Phase 6: User Interface & CLI', result.output)

    def test_init_command(self):
        """Test blockchain initialization."""
        result = self.runner.invoke(cli, ['--data-dir', self.test_dir, 'init'])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('Blockchain initialized successfully', result.output)

        # Check that directories were created
        self.assertTrue(Path(self.test_dir, 'wallets').exists())

    def test_status_command_no_blockchain(self):
        """Test status command without blockchain."""
        result = self.runner.invoke(cli, ['--data-dir', self.test_dir, 'status'])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('No blockchain found', result.output)


class TestWalletCLI(unittest.TestCase):
    """Test wallet CLI commands."""

    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp()
        self.runner = CliRunner()

    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_wallet_create(self):
        """Test wallet creation."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'create', 'testwallet'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Created wallet 'testwallet'", result.output)
        self.assertIn("Address:", result.output)

        # Verify wallet file was created
        wallet_file = Path(self.test_dir, 'wallets', 'testwallet.json')
        self.assertTrue(wallet_file.exists())

    def test_wallet_list_empty(self):
        """Test wallet list with no wallets."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'list'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('No wallets found', result.output)

    def test_wallet_list_with_wallets(self):
        """Test wallet list with existing wallets."""
        # Create a wallet first
        self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'create', 'testwallet'
        ])

        # List wallets
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'list'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('testwallet', result.output)

    def test_wallet_info(self):
        """Test wallet info command."""
        # Create a wallet first
        self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'create', 'testwallet'
        ])

        # Get wallet info
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'info', 'testwallet'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('Wallet: testwallet', result.output)
        self.assertIn('Address:', result.output)

    def test_wallet_info_nonexistent(self):
        """Test wallet info for non-existent wallet."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'info', 'nonexistent'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('not found', result.output)

    def test_wallet_balance_no_blockchain(self):
        """Test wallet balance without blockchain."""
        # Create a wallet first
        self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'create', 'testwallet'
        ])

        # Check balance
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'balance', 'testwallet'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('No blockchain found', result.output)


class TestMiningCLI(unittest.TestCase):
    """Test mining CLI commands."""

    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp()
        self.runner = CliRunner()

    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_mining_start_no_blockchain(self):
        """Test mining start without blockchain."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'mining', 'start', '--wallet', 'testwallet'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('No blockchain found', result.output)

    def test_mining_start_no_wallet(self):
        """Test mining start without wallet."""
        # Initialize blockchain first
        self.runner.invoke(cli, ['--data-dir', self.test_dir, 'init'])

        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'mining', 'start', '--wallet', 'nonexistent'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('not found', result.output)

    def test_mining_difficulty_no_blockchain(self):
        """Test mining difficulty without blockchain."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'mining', 'difficulty'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('No blockchain found', result.output)


class TestExplorerCLI(unittest.TestCase):
    """Test explorer CLI commands."""

    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp()
        self.runner = CliRunner()

    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_explorer_blocks_empty(self):
        """Test explorer blocks with no blockchain."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'explorer', 'blocks'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('No blocks in blockchain', result.output)

    def test_explorer_stats_empty(self):
        """Test explorer stats with no blockchain."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'explorer', 'stats'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('No blocks in blockchain', result.output)

    def test_explorer_search_empty(self):
        """Test explorer search with no blockchain."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'explorer', 'search', '123'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('No results found', result.output)


class TestDemoCLI(unittest.TestCase):
    """Test demo CLI commands."""

    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp()
        self.runner = CliRunner()

    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_demo_crypto(self):
        """Test crypto demonstration."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'demo', 'crypto'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('CRYPTOGRAPHIC FOUNDATIONS DEMO', result.output)
        self.assertIn('Private key:', result.output)
        self.assertIn('Public key:', result.output)
        self.assertIn('Address:', result.output)

    def test_demo_phase_by_phase(self):
        """Test phase-by-phase demonstration."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'demo', 'phase-by-phase'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('BLOCKCHAIN PHASES DEMONSTRATION', result.output)
        self.assertIn('Phase 1: Cryptographic Foundation', result.output)
        self.assertIn('Phase 6: User Interface', result.output)

    def test_demo_transactions(self):
        """Test transactions demonstration."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'demo', 'transactions'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('TRANSACTION SYSTEM DEMO', result.output)


class TestIntegratedCLI(unittest.TestCase):
    """Test integrated CLI workflow."""

    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp()
        self.runner = CliRunner()

    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_complete_workflow(self):
        """Test complete CLI workflow."""
        # 1. Initialize blockchain
        result = self.runner.invoke(cli, ['--data-dir', self.test_dir, 'init'])
        self.assertEqual(result.exit_code, 0)

        # 2. Create wallet with genesis
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'create', 'alice', '--genesis'
        ])
        self.assertEqual(result.exit_code, 0)

        # 3. Check status
        result = self.runner.invoke(cli, ['--data-dir', self.test_dir, 'status'])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('Total Blocks: 1', result.output)

        # 4. Check wallet balance
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'wallet', 'balance', 'alice'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('1000 coins', result.output)

        # 5. View blocks
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'explorer', 'blocks'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('Block #0', result.output)

        # 6. View blockchain stats
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'explorer', 'stats'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('Total Blocks: 1', result.output)
        self.assertIn('Total Supply: 1000', result.output)


class TestNetworkCLI(unittest.TestCase):
    """Test network simulation CLI commands."""

    def setUp(self):
        """Set up test environment."""
        self.test_dir = tempfile.mkdtemp()
        self.runner = CliRunner()

    def tearDown(self):
        """Clean up test environment."""
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_network_create_node(self):
        """Test network node creation."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'network', 'create', 'testnode', '--genesis'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Created network node 'testnode'", result.output)

    def test_network_list_empty(self):
        """Test network list with no nodes."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'network', 'list'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('No network nodes found', result.output)

    def test_network_status_empty(self):
        """Test network status with no network."""
        result = self.runner.invoke(cli, [
            '--data-dir', self.test_dir,
            'network', 'status'
        ])
        self.assertEqual(result.exit_code, 0)
        self.assertIn('No network found', result.output)


if __name__ == '__main__':
    # Run all CLI tests
    unittest.main(verbosity=2)