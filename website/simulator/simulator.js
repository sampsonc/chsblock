// Educational Blockchain Simulator - Interactive JavaScript
// Implements real blockchain concepts in the browser

// Global State
let blockchain = [];
let wallets = {};
let mempool = [];
let utxoSet = {};
let currentModule = 'wallet';
let moduleProgress = {
    wallet: false,
    transactions: false,
    mining: false,
    explorer: false,
    network: false
};

// Blockchain Configuration
const GENESIS_REWARD = 1000;
const MINING_REWARD = 50;
const MINING_DIFFICULTY = 4; // Number of leading zeros required
const BLOCK_SIZE_LIMIT = 10; // Max transactions per block

// Initialize Simulator
document.addEventListener('DOMContentLoaded', function() {
    initializeSimulator();
    setupEventListeners();
    createGenesisBlock();
    console.log('🎓 Educational Blockchain Simulator Loaded');
});

// =============================================================================
// CORE BLOCKCHAIN IMPLEMENTATION
// =============================================================================

// Simple Cryptographic Functions (Educational - not production secure)
function generateKeyPair() {
    // In real implementation, this would use proper ECDSA
    const privateKey = generateRandomHex(64);
    const publicKey = generateRandomHex(66); // Compressed public key format
    const address = generateRandomHex(40);   // Bitcoin-style address

    return {
        privateKey: privateKey,
        publicKey: publicKey,
        address: address
    };
}

function generateRandomHex(length) {
    const chars = '0123456789abcdef';
    let result = '';
    for (let i = 0; i < length; i++) {
        result += chars[Math.floor(Math.random() * chars.length)];
    }
    return result;
}

function hashData(data) {
    // Educational hash function (not cryptographically secure)
    let hash = 0;
    const str = JSON.stringify(data);
    for (let i = 0; i < str.length; i++) {
        const char = str.charCodeAt(i);
        hash = ((hash << 5) - hash) + char;
        hash = hash & hash; // Convert to 32-bit integer
    }
    return Math.abs(hash).toString(16).padStart(16, '0');
}

function mineBlock(blockData, difficulty = MINING_DIFFICULTY) {
    let nonce = 0;
    let hash;
    const target = '0'.repeat(difficulty);

    do {
        nonce++;
        const dataWithNonce = { ...blockData, nonce };
        hash = hashData(dataWithNonce);
    } while (!hash.startsWith(target));

    return { ...blockData, nonce, hash };
}

// UTXO Management
function createUTXO(txHash, outputIndex, amount, address) {
    const utxoId = `${txHash}:${outputIndex}`;
    utxoSet[utxoId] = {
        amount: amount,
        address: address,
        spent: false
    };
    return utxoId;
}

function spendUTXO(utxoId) {
    if (utxoSet[utxoId]) {
        utxoSet[utxoId].spent = true;
    }
}

function getWalletBalance(address) {
    let balance = 0;
    for (const [utxoId, utxo] of Object.entries(utxoSet)) {
        if (utxo.address === address && !utxo.spent) {
            balance += utxo.amount;
        }
    }
    return balance;
}

function getWalletUTXOs(address) {
    const utxos = [];
    for (const [utxoId, utxo] of Object.entries(utxoSet)) {
        if (utxo.address === address && !utxo.spent) {
            utxos.push({ id: utxoId, ...utxo });
        }
    }
    return utxos;
}

// Genesis Block
function createGenesisBlock() {
    const genesisTransaction = {
        txId: 'genesis_tx',
        inputs: [],
        outputs: [
            { address: 'genesis_pool', amount: 10000 } // Initial coin supply
        ],
        timestamp: Date.now(),
        type: 'genesis'
    };

    const genesisBlock = {
        index: 0,
        timestamp: Date.now(),
        transactions: [genesisTransaction],
        previousHash: '0000000000000000',
        hash: hashData({ index: 0, timestamp: Date.now(), transactions: [genesisTransaction], previousHash: '0000000000000000' }),
        nonce: 0
    };

    blockchain.push(genesisBlock);

    // Create initial UTXO
    createUTXO(genesisTransaction.txId, 0, 10000, 'genesis_pool');

    updateBlockchainDisplay();
    console.log('🌱 Genesis block created');
}

// =============================================================================
// WALLET MODULE
// =============================================================================

function createWallet() {
    const keyPair = generateKeyPair();
    const walletName = document.getElementById('wallet-name').value || `Wallet${Object.keys(wallets).length + 1}`;

    if (wallets[walletName]) {
        showNotification('Wallet name already exists!', 'error');
        return;
    }

    wallets[walletName] = {
        name: walletName,
        ...keyPair,
        balance: 0,
        transactions: []
    };

    // Give the first wallet some coins for demo purposes
    if (Object.keys(wallets).length === 1) {
        giveInitialCoins(keyPair.address, 100);
    }

    updateWalletDisplay();
    updateWalletSelectors();
    showNotification(`Wallet "${walletName}" created successfully!`, 'success');

    // Clear form
    document.getElementById('wallet-name').value = '';

    // Show generated keys
    displayGeneratedKeys(keyPair);

    console.log(`👛 Wallet created: ${walletName}`);
}

function giveInitialCoins(address, amount) {
    // Create a transaction from genesis pool
    const txId = generateRandomHex(32);
    const transaction = {
        txId: txId,
        inputs: [{ utxoId: 'genesis_tx:0', amount: amount }],
        outputs: [
            { address: address, amount: amount },
            { address: 'genesis_pool', amount: 10000 - amount } // Change back to pool
        ],
        timestamp: Date.now(),
        type: 'initial_distribution'
    };

    // Spend genesis UTXO and create new ones
    spendUTXO('genesis_tx:0');
    createUTXO(txId, 0, amount, address);
    createUTXO(txId, 1, 10000 - amount, 'genesis_pool');
}

function displayGeneratedKeys(keyPair) {
    const addressElement = document.querySelector('#wallet-address .key-text');
    const publicKeyElement = document.querySelector('#public-key .key-text');
    const privateKeyElement = document.querySelector('#private-key-text');

    if (addressElement) addressElement.textContent = keyPair.address;
    if (publicKeyElement) publicKeyElement.textContent = keyPair.publicKey;
    if (privateKeyElement) privateKeyElement.textContent = keyPair.privateKey;
}

function updateWalletDisplay() {
    const walletList = document.getElementById('wallet-list');
    if (!walletList) return;

    walletList.innerHTML = '';

    if (Object.keys(wallets).length === 0) {
        walletList.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-wallet"></i>
                <p>No wallets created yet</p>
                <small>Create your first wallet to get started</small>
            </div>
        `;
        return;
    }

    for (const [name, wallet] of Object.entries(wallets)) {
        const balance = getWalletBalance(wallet.address);
        wallets[name].balance = balance; // Update stored balance

        const walletElement = document.createElement('div');
        walletElement.className = 'wallet-item';
        walletElement.innerHTML = `
            <div class="wallet-header">
                <h4>${name}</h4>
                <span class="wallet-balance">${balance} CHS</span>
            </div>
            <div class="wallet-details">
                <div class="wallet-address">
                    <small>Address: ${wallet.address.substring(0, 20)}...</small>
                    <button class="copy-btn" onclick="copyToClipboard('${wallet.address}')">
                        <i class="fas fa-copy"></i>
                    </button>
                </div>
                <div class="wallet-actions">
                    <button class="btn btn-small" onclick="selectWalletForTransaction('${name}')">
                        Send Money
                    </button>
                    <button class="btn btn-small btn-secondary" onclick="viewWalletDetails('${name}')">
                        Details
                    </button>
                </div>
            </div>
        `;
        walletList.appendChild(walletElement);
    }
}

function updateWalletSelectors() {
    const selectors = document.querySelectorAll('#from-wallet, #mining-wallet');

    selectors.forEach(selector => {
        if (!selector) return;

        const currentValue = selector.value;
        selector.innerHTML = '<option value="">Select a wallet</option>';

        for (const name of Object.keys(wallets)) {
            const option = document.createElement('option');
            option.value = name;
            option.textContent = `${name} (${wallets[name].balance} CHS)`;
            selector.appendChild(option);
        }

        selector.value = currentValue;
    });
}

function selectWalletForTransaction(walletName) {
    switchModule('transactions');
    const fromWallet = document.getElementById('from-wallet');
    if (fromWallet) {
        fromWallet.value = walletName;
    }
}

function viewWalletDetails(walletName) {
    const wallet = wallets[walletName];
    const utxos = getWalletUTXOs(wallet.address);

    showModal('Wallet Details', `
        <div class="wallet-details-modal">
            <h4>${walletName}</h4>
            <div class="detail-row">
                <strong>Address:</strong>
                <code>${wallet.address}</code>
                <button class="copy-btn" onclick="copyToClipboard('${wallet.address}')">
                    <i class="fas fa-copy"></i>
                </button>
            </div>
            <div class="detail-row">
                <strong>Balance:</strong> ${wallet.balance} CHS
            </div>
            <div class="detail-row">
                <strong>UTXOs:</strong> ${utxos.length}
            </div>
            <div class="utxo-list">
                ${utxos.map(utxo => `
                    <div class="utxo-item">
                        <code>${utxo.id}</code>: ${utxo.amount} CHS
                    </div>
                `).join('')}
            </div>
        </div>
    `);
}

// =============================================================================
// TRANSACTION MODULE
// =============================================================================

function sendTransaction() {
    const fromWalletName = document.getElementById('from-wallet').value;
    const toAddress = document.getElementById('to-address').value;
    const amount = parseFloat(document.getElementById('amount').value);

    // Validation
    if (!fromWalletName) {
        showNotification('Please select a sender wallet', 'error');
        return;
    }

    if (!toAddress) {
        showNotification('Please enter recipient address', 'error');
        return;
    }

    if (!amount || amount <= 0) {
        showNotification('Please enter a valid amount', 'error');
        return;
    }

    const fromWallet = wallets[fromWalletName];
    const senderBalance = getWalletBalance(fromWallet.address);

    if (amount > senderBalance) {
        showNotification(`Insufficient balance. Available: ${senderBalance} CHS`, 'error');
        return;
    }

    // Create transaction
    const utxos = getWalletUTXOs(fromWallet.address);
    let inputAmount = 0;
    const inputs = [];

    // Select UTXOs to cover the amount (simple selection)
    for (const utxo of utxos) {
        inputs.push({ utxoId: utxo.id, amount: utxo.amount });
        inputAmount += utxo.amount;
        if (inputAmount >= amount) break;
    }

    const changeAmount = inputAmount - amount;
    const txId = generateRandomHex(32);

    const transaction = {
        txId: txId,
        inputs: inputs,
        outputs: [
            { address: toAddress, amount: amount },
            ...(changeAmount > 0 ? [{ address: fromWallet.address, amount: changeAmount }] : [])
        ],
        timestamp: Date.now(),
        signature: `sig_${generateRandomHex(64)}`, // Educational signature
        type: 'transfer'
    };

    // Add to mempool
    mempool.push(transaction);

    // Update display
    updateMempoolDisplay();
    updateTransactionHistory();

    showNotification(`Transaction of ${amount} CHS sent to ${toAddress.substring(0, 10)}...`, 'success');

    // Clear form
    document.getElementById('to-address').value = '';
    document.getElementById('amount').value = '';

    console.log(`💸 Transaction created: ${amount} CHS`);
}

function fillRecipientAddress() {
    const walletNames = Object.keys(wallets);
    if (walletNames.length < 2) {
        showNotification('Create another wallet first to send money to', 'info');
        return;
    }

    const fromWalletName = document.getElementById('from-wallet').value;
    const availableWallets = walletNames.filter(name => name !== fromWalletName);

    if (availableWallets.length === 0) {
        showNotification('No other wallets available', 'info');
        return;
    }

    const selectedWallet = availableWallets[0];
    const toAddressInput = document.getElementById('to-address');
    if (toAddressInput) {
        toAddressInput.value = wallets[selectedWallet].address;
    }
}

function updateMempoolDisplay() {
    const mempoolList = document.getElementById('mempool-list');
    if (!mempoolList) return;

    mempoolList.innerHTML = '';

    if (mempool.length === 0) {
        mempoolList.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-clock"></i>
                <p>No pending transactions</p>
                <small>Send a transaction to see it here</small>
            </div>
        `;
        return;
    }

    mempool.forEach((tx, index) => {
        const txElement = document.createElement('div');
        txElement.className = 'mempool-item';
        txElement.innerHTML = `
            <div class="transaction-summary">
                <div class="tx-id">${tx.txId.substring(0, 16)}...</div>
                <div class="tx-amount">${tx.outputs[0].amount} CHS</div>
                <div class="tx-status">Pending</div>
            </div>
            <div class="tx-details">
                <small>To: ${tx.outputs[0].address.substring(0, 20)}...</small>
                <small>Fee: ${tx.inputs.reduce((sum, inp) => sum + inp.amount, 0) - tx.outputs.reduce((sum, out) => sum + out.amount, 0)} CHS</small>
            </div>
        `;
        mempoolList.appendChild(txElement);
    });
}

// =============================================================================
// MINING MODULE
// =============================================================================

let miningActive = false;
let miningAnimation;

function toggleMining() {
    if (miningActive) {
        stopMining();
    } else {
        startMining();
    }
}

function startMining() {
    const minerWallet = document.getElementById('mining-wallet').value;

    if (!minerWallet) {
        showNotification('Please select a miner wallet', 'error');
        return;
    }

    if (mempool.length === 0) {
        showNotification('No transactions to mine. Send a transaction first.', 'info');
        return;
    }

    miningActive = true;
    updateMiningUI();

    // Simulate mining process
    const miningProgress = document.getElementById('mining-progress');
    const hashAttempts = document.getElementById('hash-attempts');
    const miningStatus = document.getElementById('mining-status');

    if (miningStatus) miningStatus.textContent = 'Mining in progress...';

    let attempts = 0;
    const targetAttempts = Math.random() * 1000 + 500; // Random mining time

    miningAnimation = setInterval(() => {
        attempts++;
        if (hashAttempts) hashAttempts.textContent = attempts;

        const progress = Math.min((attempts / targetAttempts) * 100, 100);
        if (miningProgress) miningProgress.style.width = `${progress}%`;

        if (attempts >= targetAttempts) {
            completeBlock(minerWallet);
        }
    }, 10);

    console.log(`⛏️ Mining started by ${minerWallet}`);
}

function stopMining() {
    miningActive = false;
    if (miningAnimation) {
        clearInterval(miningAnimation);
        miningAnimation = null;
    }

    updateMiningUI();

    const miningStatus = document.getElementById('mining-status');
    if (miningStatus) miningStatus.textContent = 'Mining stopped';

    console.log('⏹️ Mining stopped');
}

function completeBlock(minerWallet) {
    stopMining();

    // Select transactions from mempool
    const selectedTxs = mempool.splice(0, Math.min(BLOCK_SIZE_LIMIT, mempool.length));

    // Create coinbase transaction
    const coinbaseTx = {
        txId: generateRandomHex(32),
        inputs: [],
        outputs: [{ address: wallets[minerWallet].address, amount: MINING_REWARD }],
        timestamp: Date.now(),
        type: 'coinbase'
    };

    // Create new block
    const blockData = {
        index: blockchain.length,
        timestamp: Date.now(),
        transactions: [coinbaseTx, ...selectedTxs],
        previousHash: blockchain[blockchain.length - 1].hash
    };

    // Mine the block (find valid hash)
    const minedBlock = mineBlock(blockData);
    blockchain.push(minedBlock);

    // Process transactions (update UTXO set)
    processTransactions([coinbaseTx, ...selectedTxs]);

    // Update displays
    updateBlockchainDisplay();
    updateMempoolDisplay();
    updateWalletDisplay();
    updateMiningStats();

    showNotification(`Block #${minedBlock.index} mined successfully! Reward: ${MINING_REWARD} CHS`, 'success');

    const miningStatus = document.getElementById('mining-status');
    if (miningStatus) miningStatus.textContent = `Block #${minedBlock.index} mined! 🎉`;

    console.log(`🎉 Block #${minedBlock.index} mined by ${minerWallet}`);
}

function processTransactions(transactions) {
    transactions.forEach(tx => {
        // Spend input UTXOs
        tx.inputs.forEach(input => {
            if (input.utxoId) {
                spendUTXO(input.utxoId);
            }
        });

        // Create output UTXOs
        tx.outputs.forEach((output, index) => {
            createUTXO(tx.txId, index, output.amount, output.address);
        });
    });
}

function updateMiningUI() {
    const toggleBtn = document.getElementById('toggle-mining');
    const miningIndicator = document.getElementById('mining-indicator');

    if (toggleBtn) {
        toggleBtn.innerHTML = miningActive
            ? '<i class="fas fa-stop"></i> Stop Mining'
            : '<i class="fas fa-play"></i> Start Mining';
        toggleBtn.className = miningActive
            ? 'btn btn-danger'
            : 'btn btn-primary';
    }

    if (miningIndicator) {
        miningIndicator.className = `mining-indicator ${miningActive ? 'active' : ''}`;
        miningIndicator.innerHTML = miningActive
            ? '<i class="fas fa-circle"></i> Mining Active'
            : '<i class="fas fa-circle"></i> Mining Idle';
    }
}

function updateMiningStats() {
    const statsElements = {
        'total-blocks': blockchain.length,
        'total-transactions': blockchain.reduce((sum, block) => sum + block.transactions.length, 0),
        'current-difficulty': MINING_DIFFICULTY,
        'mempool-size': mempool.length
    };

    for (const [elementId, value] of Object.entries(statsElements)) {
        const element = document.getElementById(elementId);
        if (element) element.textContent = value;
    }
}

// =============================================================================
// EXPLORER MODULE
// =============================================================================

function updateBlockchainDisplay() {
    const blockList = document.getElementById('block-list');
    if (!blockList) return;

    blockList.innerHTML = '';

    blockchain.forEach((block, index) => {
        const blockElement = document.createElement('div');
        blockElement.className = 'block-item';
        blockElement.innerHTML = `
            <div class="block-header">
                <h4>Block #${block.index}</h4>
                <span class="block-hash">${block.hash.substring(0, 16)}...</span>
            </div>
            <div class="block-details">
                <div class="block-stat">
                    <span>Transactions:</span>
                    <span>${block.transactions.length}</span>
                </div>
                <div class="block-stat">
                    <span>Timestamp:</span>
                    <span>${new Date(block.timestamp).toLocaleString()}</span>
                </div>
                <div class="block-stat">
                    <span>Previous Hash:</span>
                    <span>${block.previousHash.substring(0, 16)}...</span>
                </div>
            </div>
            <button class="btn btn-small" onclick="viewBlockDetails(${index})">
                View Details
            </button>
        `;
        blockList.appendChild(blockElement);
    });

    updateMiningStats();
}

function viewBlockDetails(blockIndex) {
    const block = blockchain[blockIndex];

    const transactionList = block.transactions.map(tx => `
        <div class="transaction-detail">
            <strong>TX ID:</strong> ${tx.txId}<br>
            <strong>Type:</strong> ${tx.type}<br>
            <strong>Outputs:</strong> ${tx.outputs.map(out =>
                `${out.amount} CHS → ${out.address.substring(0, 20)}...`
            ).join(', ')}
        </div>
    `).join('');

    showModal(`Block #${block.index} Details`, `
        <div class="block-details-modal">
            <div class="detail-row">
                <strong>Block Hash:</strong>
                <code>${block.hash}</code>
            </div>
            <div class="detail-row">
                <strong>Previous Hash:</strong>
                <code>${block.previousHash}</code>
            </div>
            <div class="detail-row">
                <strong>Timestamp:</strong> ${new Date(block.timestamp).toLocaleString()}
            </div>
            <div class="detail-row">
                <strong>Nonce:</strong> ${block.nonce || 'N/A'}
            </div>
            <div class="detail-row">
                <strong>Transactions (${block.transactions.length}):</strong>
            </div>
            <div class="transaction-list">
                ${transactionList}
            </div>
        </div>
    `);
}

function updateTransactionHistory() {
    const txHistory = document.getElementById('transaction-history');
    if (!txHistory) return;

    const allTransactions = [];
    blockchain.forEach(block => {
        block.transactions.forEach(tx => {
            allTransactions.push({ ...tx, blockIndex: block.index });
        });
    });

    txHistory.innerHTML = '';

    if (allTransactions.length === 0) {
        txHistory.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-history"></i>
                <p>No transactions yet</p>
                <small>Mine some blocks to see transaction history</small>
            </div>
        `;
        return;
    }

    allTransactions.reverse().forEach(tx => {
        const txElement = document.createElement('div');
        txElement.className = 'transaction-item';
        txElement.innerHTML = `
            <div class="tx-summary">
                <div class="tx-type">${tx.type.toUpperCase()}</div>
                <div class="tx-amount">${tx.outputs.reduce((sum, out) => sum + out.amount, 0)} CHS</div>
                <div class="tx-block">Block #${tx.blockIndex}</div>
            </div>
            <div class="tx-details">
                <div class="tx-id">${tx.txId.substring(0, 32)}...</div>
                <div class="tx-time">${new Date(tx.timestamp).toLocaleString()}</div>
            </div>
        `;
        txHistory.appendChild(txElement);
    });
}

// =============================================================================
// NETWORK MODULE (Simplified)
// =============================================================================

let networkNodes = {
    'Node A': { blocks: [], consensus: true },
    'Node B': { blocks: [], consensus: true },
    'Node C': { blocks: [], consensus: true }
};

function createFork() {
    // Simulate a network fork by giving different nodes different blocks
    const forkBlock = {
        index: blockchain.length,
        timestamp: Date.now(),
        transactions: [{
            txId: 'fork_tx_' + generateRandomHex(16),
            inputs: [],
            outputs: [{ address: 'fork_address', amount: 25 }],
            type: 'fork_test'
        }],
        previousHash: blockchain[blockchain.length - 1].hash,
        hash: generateRandomHex(16) + '0000' // Fake valid hash
    };

    networkNodes['Node B'].blocks = [...blockchain, forkBlock];
    networkNodes['Node A'].blocks = [...blockchain];
    networkNodes['Node C'].blocks = [...blockchain];

    updateNetworkDisplay();
    showNotification('Network fork created! Node B has a different chain.', 'info');

    console.log('🍴 Network fork created');
}

function resolveConsensus() {
    // Implement longest chain rule
    const chainLengths = Object.entries(networkNodes).map(([name, node]) => ({
        name,
        length: node.blocks.length
    }));

    const longestChain = chainLengths.reduce((max, current) =>
        current.length > max.length ? current : max
    );

    // All nodes adopt the longest chain
    const winningChain = networkNodes[longestChain.name].blocks;
    Object.keys(networkNodes).forEach(nodeName => {
        networkNodes[nodeName].blocks = [...winningChain];
        networkNodes[nodeName].consensus = true;
    });

    updateNetworkDisplay();
    showNotification(`Consensus resolved! All nodes adopted ${longestChain.name}'s chain.`, 'success');

    console.log(`✅ Consensus resolved: ${longestChain.name} won`);
}

function updateNetworkDisplay() {
    const networkStatus = document.getElementById('network-status');
    if (!networkStatus) return;

    networkStatus.innerHTML = '';

    Object.entries(networkNodes).forEach(([name, node]) => {
        const nodeElement = document.createElement('div');
        nodeElement.className = 'network-node';
        nodeElement.innerHTML = `
            <h4>${name}</h4>
            <div class="node-stats">
                <div>Blocks: ${node.blocks.length}</div>
                <div>Consensus: ${node.consensus ? '✅' : '❌'}</div>
            </div>
            <div class="node-chain">
                Latest: ${node.blocks.length > 0 ?
                    node.blocks[node.blocks.length - 1].hash.substring(0, 16) + '...' :
                    'No blocks'
                }
            </div>
        `;
        networkStatus.appendChild(nodeElement);
    });
}

// =============================================================================
// UI HELPER FUNCTIONS
// =============================================================================

function initializeSimulator() {
    // Set up module navigation
    const moduleItems = document.querySelectorAll('.module-item');
    moduleItems.forEach(item => {
        item.addEventListener('click', () => {
            const module = item.dataset.module;
            switchModule(module);
        });
    });

    // Initialize displays
    updateWalletDisplay();
    updateWalletSelectors();
    updateMempoolDisplay();
    updateBlockchainDisplay();
    updateNetworkDisplay();
}

function setupEventListeners() {
    // Wallet module
    const createWalletBtn = document.getElementById('create-wallet-btn');
    if (createWalletBtn) {
        createWalletBtn.addEventListener('click', createWallet);
    }

    // Transaction module
    const sendTransactionBtn = document.getElementById('send-transaction-btn');
    if (sendTransactionBtn) {
        sendTransactionBtn.addEventListener('click', sendTransaction);
    }

    // Mining module
    const toggleMiningBtn = document.getElementById('toggle-mining');
    if (toggleMiningBtn) {
        toggleMiningBtn.addEventListener('click', toggleMining);
    }

    // Network module
    const createForkBtn = document.getElementById('create-fork-btn');
    const resolveConsensusBtn = document.getElementById('resolve-consensus-btn');

    if (createForkBtn) {
        createForkBtn.addEventListener('click', createFork);
    }

    if (resolveConsensusBtn) {
        resolveConsensusBtn.addEventListener('click', resolveConsensus);
    }

    // Help and reset buttons
    const resetBtn = document.getElementById('reset-simulator');
    const helpBtn = document.getElementById('help-button');

    if (resetBtn) {
        resetBtn.addEventListener('click', resetSimulator);
    }

    if (helpBtn) {
        helpBtn.addEventListener('click', showHelpModal);
    }
}

function switchModule(moduleName) {
    // Update sidebar
    document.querySelectorAll('.module-item').forEach(item => {
        item.classList.remove('active');
    });

    const activeItem = document.querySelector(`[data-module="${moduleName}"]`);
    if (activeItem) {
        activeItem.classList.add('active');
    }

    // Update main content
    document.querySelectorAll('.module-section').forEach(section => {
        section.style.display = 'none';
    });

    const activeSection = document.getElementById(`${moduleName}-module`);
    if (activeSection) {
        activeSection.style.display = 'block';
    }

    currentModule = moduleName;
    console.log(`📚 Switched to ${moduleName} module`);
}

function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <div class="notification-content">
            <span>${message}</span>
            <button class="notification-close" onclick="this.parentElement.parentElement.remove()">
                &times;
            </button>
        </div>
    `;

    document.body.appendChild(notification);

    // Auto remove after 5 seconds
    setTimeout(() => {
        if (notification.parentNode) {
            notification.remove();
        }
    }, 5000);
}

function showModal(title, content) {
    const modal = document.createElement('div');
    modal.className = 'modal-overlay';
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h3>${title}</h3>
                <button class="modal-close" onclick="this.closest('.modal-overlay').remove()">
                    &times;
                </button>
            </div>
            <div class="modal-body">
                ${content}
            </div>
        </div>
    `;

    document.body.appendChild(modal);
}

function copyToClipboard(text) {
    if (navigator.clipboard) {
        navigator.clipboard.writeText(text);
        showNotification('Copied to clipboard!', 'success');
    } else {
        // Fallback for older browsers
        const textArea = document.createElement('textarea');
        textArea.value = text;
        document.body.appendChild(textArea);
        textArea.select();
        document.execCommand('copy');
        document.body.removeChild(textArea);
        showNotification('Copied to clipboard!', 'success');
    }
}

function togglePrivateKey() {
    const privateKeyElement = document.getElementById('private-key-text');
    const toggleButton = document.querySelector('.reveal-btn i');

    if (privateKeyElement.classList.contains('blurred')) {
        privateKeyElement.classList.remove('blurred');
        toggleButton.className = 'fas fa-eye-slash';
    } else {
        privateKeyElement.classList.add('blurred');
        toggleButton.className = 'fas fa-eye';
    }
}

function resetSimulator() {
    if (confirm('Are you sure you want to reset the entire simulator? This will delete all wallets, transactions, and blocks.')) {
        // Reset all global state
        blockchain.length = 0;
        wallets = {};
        mempool.length = 0;
        utxoSet = {};
        currentModule = 'wallet';
        moduleProgress = {
            wallet: false,
            transactions: false,
            mining: false,
            explorer: false,
            network: false
        };

        // Stop mining if active
        if (miningActive) {
            stopMining();
        }

        // Recreate genesis block
        createGenesisBlock();

        // Update all displays
        updateWalletDisplay();
        updateWalletSelectors();
        updateMempoolDisplay();
        updateBlockchainDisplay();
        updateNetworkDisplay();
        updateMiningUI();

        // Switch to wallet module
        switchModule('wallet');

        showNotification('Simulator reset successfully!', 'success');
        console.log('🔄 Simulator reset');
    }
}

function showHelpModal() {
    const helpModal = document.getElementById('help-modal');
    if (helpModal) {
        helpModal.style.display = 'flex';
    }
}

function closeHelpModal() {
    const helpModal = document.getElementById('help-modal');
    if (helpModal) {
        helpModal.style.display = 'none';
    }
}

// Module completion functions
function completeWalletModule() {
    if (Object.keys(wallets).length === 0) {
        showNotification('Create at least one wallet to complete this module', 'info');
        return;
    }

    moduleProgress.wallet = true;
    showNotification('Wallet module completed! 🎉', 'success');
    switchModule('transactions');
}

function completeTransactionModule() {
    if (mempool.length === 0 && blockchain.length <= 1) {
        showNotification('Send at least one transaction to complete this module', 'info');
        return;
    }

    moduleProgress.transactions = true;
    showNotification('Transaction module completed! 🎉', 'success');
    switchModule('mining');
}

function completeMiningModule() {
    if (blockchain.length <= 1) {
        showNotification('Mine at least one block to complete this module', 'info');
        return;
    }

    moduleProgress.mining = true;
    showNotification('Mining module completed! 🎉', 'success');
    switchModule('explorer');
}

// Educational tips
function showEducationalTip(concept) {
    const tips = {
        'private-key': 'A private key is a secret number that gives you control over your cryptocurrency. Never share it!',
        'public-key': 'A public key is derived from your private key. It\'s safe to share and used to verify signatures.',
        'utxo': 'UTXO stands for Unspent Transaction Output. It\'s how Bitcoin tracks who owns what.',
        'mining': 'Mining secures the network by finding valid block hashes and processing transactions.',
        'consensus': 'Consensus ensures all network participants agree on the blockchain state.'
    };

    if (tips[concept]) {
        showNotification(tips[concept], 'info');
    }
}

console.log('🎓 Educational Blockchain Simulator Initialized');