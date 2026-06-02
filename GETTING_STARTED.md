# Getting Started with Educational Blockchain

Welcome to your journey into blockchain and cryptocurrency technology! This guide will get you up and running with a complete blockchain system in minutes.

## 🎯 Learning Path

### Option 1: Quick Demo (5 minutes)
Jump right into a complete blockchain demonstration:

```bash
# Install and run the full demo
pip install -r requirements.txt
python chsblock.py demo full-blockchain --auto
```

### Option 2: Step-by-Step Learning (30 minutes)
Learn each concept progressively:

```bash
# Learn blockchain phases one by one
python chsblock.py demo phase-by-phase

# Deep dive into specific concepts
python chsblock.py demo crypto
python chsblock.py demo transactions  
python chsblock.py demo mining
```

### Option 3: Hands-On Exploration (60+ minutes)
Build and operate your own blockchain:

```bash
# Set up your blockchain
python chsblock.py init
python chsblock.py wallet create alice --genesis --amount 1000

# Start mining and exploring
python chsblock.py mining start --wallet alice --background
python chsblock.py explorer blocks
```

## 🏃‍♀️ Quick Start

### Prerequisites
- Python 3.9 or higher (`python --version`)
- pip package manager

### Installation
```bash
# 1. Navigate to the project directory
cd chsblock

# 2. Install dependencies
pip install -r requirements.txt

# 3. Verify installation
python chsblock.py version
```

### Your First Blockchain Experience
```bash
# Run the complete educational demonstration
python chsblock.py demo full-blockchain

# This demo will:
# ✓ Create multiple participant wallets
# ✓ Initialize a genesis block with coin distribution
# ✓ Create and broadcast transactions
# ✓ Mine blocks with proof-of-work
# ✓ Demonstrate mining competition
# ✓ Show final blockchain analytics
```

## 🎓 Learning Modules

### Module 1: Cryptographic Foundations
```bash
python chsblock.py demo crypto
```
**Learn:** Hash functions, digital signatures, public/private keys, addresses

### Module 2: Digital Money
```bash
python chsblock.py demo transactions
```
**Learn:** UTXO model, transaction validation, digital signatures, double-spending

### Module 3: Proof-of-Work Mining
```bash
python chsblock.py demo mining --create-wallet
```
**Learn:** Mining algorithms, difficulty adjustment, block rewards, consensus

### Module 4: Complete Blockchain
```bash
python chsblock.py demo full-blockchain --participants 4 --rounds 5
```
**Learn:** Multi-participant ecosystems, economic incentives, network effects

## 🛠️ Hands-On Workshop

### Workshop 1: Create Your First Wallet
```bash
# Create a personal wallet
python chsblock.py wallet create yourname --genesis --amount 1000

# Check your balance
python chsblock.py wallet balance yourname

# View your wallet details
python chsblock.py wallet info yourname
```

### Workshop 2: Send Your First Transaction
```bash
# Create a recipient wallet
python chsblock.py wallet create friend

# Send money to your friend
python chsblock.py wallet send yourname 100 $(python chsblock.py wallet info friend | grep Address | cut -d: -f2 | tr -d ' ')

# Mine a block to confirm the transaction
python chsblock.py mining mine-block --wallet yourname
```

### Workshop 3: Explore the Blockchain
```bash
# View all blocks
python chsblock.py explorer blocks

# Look at a specific block
python chsblock.py explorer block 1

# Check blockchain statistics
python chsblock.py explorer stats

# Search for transactions
python chsblock.py explorer search yourname
```

### Workshop 4: Mining Competition
```bash
# Create multiple miners
python chsblock.py wallet create miner1 
python chsblock.py wallet create miner2

# Start mining competition (in separate terminals)
python chsblock.py mining start --wallet miner1 &
python chsblock.py mining start --wallet miner2 &

# Monitor mining status
python chsblock.py mining status --detailed
```

## 🌐 Advanced Scenarios

### Network Simulation
```bash
# Create multiple blockchain nodes
python chsblock.py network create alice --genesis
python chsblock.py network create bob --sync-from alice

# Demonstrate fork resolution
python chsblock.py network demo-fork --node-a alice --node-b bob
```

### Economic Simulation
```bash
# Create economy with multiple participants
python chsblock.py demo full-blockchain --participants 6 --rounds 10

# Analyze economic distribution
python chsblock.py explorer stats
```

## 🔍 Troubleshooting

### Common Issues

**"No blockchain found" error:**
```bash
# Initialize blockchain first
python chsblock.py init
```

**"Wallet not found" error:**
```bash
# Create wallet first
python chsblock.py wallet create <name>
```

**Mining takes too long:**
```bash
# Check difficulty
python chsblock.py mining difficulty

# Mine with timeout
python chsblock.py mining mine-block --wallet <name> --timeout 60
```

**Permission errors:**
```bash
# Make sure CLI is executable
chmod +x chsblock.py

# Check Python version
python --version  # Should be 3.9+
```

### Getting Help

```bash
# General help
python chsblock.py --help

# Command-specific help
python chsblock.py wallet --help
python chsblock.py mining --help
python chsblock.py explorer --help

# Verbose output for debugging
python chsblock.py --verbose <command>
```

## 📚 Next Steps

After completing the getting started activities:

1. **Read the [Instructional Manual](INSTRUCTIONAL_MANUAL.md)** for deep technical understanding
2. **Explore the code** starting with `crypto/` and working through each phase
3. **Run the test suite** with `python -m pytest tests/ -v` to see comprehensive examples
4. **Modify and experiment** - this is an educational tool, break things and learn!

## 🎯 Learning Objectives Check

By the end of this getting started guide, you should understand:

- ✅ How to create and manage cryptocurrency wallets
- ✅ How transactions work in a UTXO-based system
- ✅ How proof-of-work mining secures the blockchain
- ✅ How blocks chain together to create immutable history
- ✅ How mining incentives drive network security
- ✅ How consensus emerges in decentralized networks

## 🤔 What's Next?

**For Learners:**
- Dive deeper into the [Instructional Manual](INSTRUCTIONAL_MANUAL.md)
- Experiment with different scenarios and parameters
- Read the source code to understand implementation details

**For Educators:**
- Use the CLI demos in classroom settings
- Modify parameters to demonstrate different scenarios
- Create custom workshops using the CLI commands

**For Developers:**
- Examine the modular architecture for clean separation of concerns
- Study the test suite for comprehensive examples
- Use this as a reference for blockchain concepts

---

**Ready to become a blockchain expert? Start with:**
```bash
python chsblock.py demo full-blockchain
```

**Happy learning! 🚀⛓️**