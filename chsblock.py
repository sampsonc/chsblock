#!/usr/bin/env python3
"""
Educational Blockchain CLI Entry Point

Main command-line interface for the educational blockchain system.
Provides comprehensive tools for learning blockchain concepts.

Usage:
    python chsblock.py [COMMAND] [OPTIONS]

    or if installed:
    chsblock [COMMAND] [OPTIONS]

Examples:
    python chsblock.py init                    # Initialize blockchain
    python chsblock.py wallet create alice     # Create wallet
    python chsblock.py mining start --wallet alice
    python chsblock.py explorer blocks         # Browse blockchain
    python chsblock.py demo full-blockchain    # Educational demo
"""

import sys
import os
from pathlib import Path

# Add project root to Python path for imports
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from cli.main import cli


def main():
    """Main entry point for the CLI."""
    try:
        cli()
    except KeyboardInterrupt:
        print("\n👋 Goodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        if os.environ.get('DEBUG'):
            raise
        sys.exit(1)


if __name__ == '__main__':
    main()