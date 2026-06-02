# Educational Blockchain Implementation

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Educational](https://img.shields.io/badge/Purpose-Educational-green.svg)](https://github.com)

A complete, from-scratch blockchain implementation designed for education. Learn cryptocurrency, mining, consensus, and blockchain technology through hands-on experience with a fully functional system.

## 🎓 What You'll Learn

This project implements every major blockchain concept with clear, educational code:

- **Cryptographic Foundations**: SHA-256, ECDSA signatures, key generation
- **Transaction Systems**: UTXO model, digital signatures, double-spend prevention  
- **Block Structure**: Proof-of-work, merkle trees, chain linkage
- **Blockchain Logic**: Consensus rules, UTXO sets, fork resolution
- **Mining Economics**: Coinbase transactions, difficulty adjustment, mining competition
- **User Interface**: Professional CLI for wallet management and blockchain exploration

## 🚀 Quick Start

### Prerequisites

- Python 3.9 or higher
- pip package manager

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd chsblock

# Install dependencies
pip install -r requirements.txt

# Make CLI executable
chmod +x chsblock.py
```

### Your First Blockchain

```bash
# Initialize blockchain
python chsblock.py init

# Create a wallet with initial funds
python chsblock.py wallet create alice --genesis --amount 1000

# Check the balance
python chsblock.py wallet balance alice

# Mine a block
python chsblock.py mining mine-block --wallet alice

# Explore the blockchain
python chsblock.py explorer blocks
python chsblock.py explorer stats
```

### Interactive Learning

```bash
# Complete educational demonstration
python chsblock.py demo full-blockchain --participants 3 --rounds 3

# Learn specific concepts
python chsblock.py demo crypto          # Cryptographic foundations
python chsblock.py demo transactions    # Transaction system
python chsblock.py demo mining          # Mining operations
```

## 📖 Documentation

- **[Instructional Manual](INSTRUCTIONAL_MANUAL.md)** - Complete technical documentation with educational explanations
- **Built-in Help** - `python chsblock.py --help` and command-specific help
- **Interactive Demos** - Educational demonstrations for each blockchain concept

## 🏗️ Architecture

### Phase-by-Phase Implementation

✅ **Phase 1: Cryptographic Foundation**
- SHA-256 hashing and digital signatures
- Public/private key cryptography
- Address generation and validation

✅ **Phase 2: Transaction System** 
- UTXO (Unspent Transaction Output) model
- Transaction creation and validation
- Mempool management

✅ **Phase 3: Block Structure**
- Block headers and proof-of-work
- Merkle trees for transaction verification
- Block mining and validation

✅ **Phase 4: Blockchain Logic**
- Complete blockchain data structure
- UTXO set management and consensus rules
- Chain validation and fork handling

✅ **Phase 5: Advanced Mining System**
- Coinbase transactions and mining rewards
- Difficulty adjustment algorithms
- Multi-miner competition simulation

✅ **Phase 6: User Interface & CLI**
- Professional command-line interface
- Wallet management and blockchain explorer
- Educational demonstrations and network simulation

### Project Structure

```
chsblock/
├── crypto/                 # Cryptographic primitives
│   ├── hashing.py         # SHA-256, merkle trees
│   ├── signatures.py      # ECDSA digital signatures
│   └── merkle.py          # Merkle tree implementation
├── transactions/          # Transaction system
│   ├── transaction.py     # UTXO model, validation
│   └── mempool.py         # Transaction pool management
├── blocks/                # Block structure
│   ├── block.py          # Block creation, mining
│   └── header.py         # Block headers, proof-of-work
├── blockchain/            # Blockchain logic
│   ├── chain.py          # Main blockchain class
│   ├── consensus.py      # Consensus rules
│   └── utxo.py           # UTXO set management
├── mining/                # Advanced mining
│   ├── miner.py          # Mining competition
│   ├── coinbase.py       # Mining rewards
│   └── difficulty.py     # Difficulty adjustment
├── cli/                   # Command-line interface
│   ├── main.py           # Main CLI framework
│   ├── wallet.py         # Wallet commands
│   ├── mining.py         # Mining commands
│   ├── explorer.py       # Blockchain explorer
│   ├── demo.py           # Educational demos
│   └── network.py        # Network simulation
├── tests/                 # Comprehensive test suite
├── examples/              # Educational demonstrations
└── chsblock.py           # CLI entry point
```

## 💻 CLI Commands

### Wallet Management
```bash
chsblock wallet create <name>           # Create new wallet
chsblock wallet list                    # List all wallets
chsblock wallet balance <name>          # Check wallet balance
chsblock wallet send <from> <amount> <to>  # Send transaction
chsblock wallet history <name>          # Transaction history
```

### Mining Operations
```bash
chsblock mining start --wallet <name>   # Start mining
chsblock mining stop                    # Stop mining
chsblock mining status                  # Mining statistics
chsblock mining mine-block --wallet <name>  # Mine single block
chsblock mining difficulty              # Difficulty information
```

### Blockchain Explorer
```bash
chsblock explorer blocks                # List recent blocks
chsblock explorer block <id>            # Show specific block
chsblock explorer transaction <hash>    # Transaction details
chsblock explorer stats                 # Blockchain statistics
chsblock explorer search <query>        # Search blockchain
```

### Educational Demos
```bash
chsblock demo full-blockchain           # Complete system demo
chsblock demo phase-by-phase           # Learn each phase
chsblock demo crypto                   # Cryptographic concepts
chsblock demo mining                   # Mining demonstration
chsblock demo transactions             # Transaction system
```

### Network Simulation
```bash
chsblock network create <name>          # Create network node
chsblock network list                   # List all nodes
chsblock network sync --source <name>   # Sync blockchain
chsblock network demo-fork              # Fork resolution demo
```

## 🧪 Testing

Run the comprehensive test suite:

```bash
# Run all tests
python -m pytest tests/ -v

# Test specific components
python -m pytest tests/test_crypto.py -v       # Cryptographic tests
python -m pytest tests/test_transactions.py -v # Transaction tests
python -m pytest tests/test_blocks.py -v       # Block structure tests
python -m pytest tests/test_blockchain.py -v   # Blockchain tests
python -m pytest tests/test_mining.py -v       # Mining system tests
python -m pytest tests/test_cli.py -v          # CLI interface tests

# Test with coverage
python -m pytest tests/ --cov=. --cov-report=html
```

## 🎯 Educational Features

### Progressive Learning
- **Modular Design**: Learn concepts incrementally
- **Clear Code**: Prioritizes readability over optimization
- **Educational Logging**: Every operation explained
- **Interactive Demos**: Hands-on experience with real blockchain

### Real-World Concepts
- **Bitcoin-Inspired**: Uses proven blockchain techniques
- **Economic Incentives**: Mining rewards and transaction fees
- **Consensus Mechanisms**: Proof-of-work and longest chain rule
- **Network Effects**: Multi-node simulation and fork resolution

### Professional Tools
- **Industry-Standard CLI**: Professional command-line interface
- **Comprehensive Testing**: Full test coverage with educational examples
- **Production Patterns**: Real-world software architecture
- **Cross-Platform**: Works on all major operating systems

## 🤝 Contributing

This educational project welcomes contributions that enhance learning:

1. **Improved Documentation** - Clearer explanations and examples
2. **Additional Tests** - More edge cases and educational scenarios
3. **Enhanced Demos** - New interactive learning experiences
4. **Bug Fixes** - Keep the focus on education over optimization
5. **Educational Features** - Tools that improve the learning experience

## 📚 Learning Resources

### Understanding Blockchain
- **[Instructional Manual](INSTRUCTIONAL_MANUAL.md)** - Deep dive into each phase
- **Interactive Demos** - Run `chsblock demo phase-by-phase`
- **Hands-On Tutorials** - Step-by-step blockchain operations

### Key Concepts Demonstrated
- **Cryptographic Security** - Hash functions and digital signatures
- **Decentralized Consensus** - How networks agree without central authority
- **Economic Incentives** - Why miners secure the network
- **Transaction Validation** - How double-spending is prevented
- **Blockchain Immutability** - Why past transactions can't be changed

## ⚡ Performance Notes

This implementation prioritizes **education over optimization**:

- **Clear Code** instead of optimized algorithms
- **Verbose Logging** instead of silent operation  
- **Educational Delays** for demonstration purposes
- **Small Scale** designed for learning, not production

For production blockchain development, consider optimized implementations after mastering these concepts.

## 📄 License

This project is released under the MIT License - see the LICENSE file for details.

## 🙋‍♀️ Support

- **Built-in Help**: Use `--help` with any command
- **Interactive Demos**: Start with `chsblock demo full-blockchain`
- **Documentation**: Complete technical details in `INSTRUCTIONAL_MANUAL.md`
- **Educational Focus**: Remember - this is for learning, not production use!

---

**Ready to explore blockchain technology? Start with:**
```bash
python chsblock.py demo full-blockchain
```

**Happy learning! 🎓⛓️**