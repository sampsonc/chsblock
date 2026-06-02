// Educational Blockchain - Main JavaScript

// Global state
let currentTab = 'wallet';
let animationInterval;

// DOM Content Loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeNavigation();
    initializeSimulatorTabs();
    initializeAnimations();
    initializeScrollEffects();

    console.log('🎓 Educational Blockchain Website Loaded');
});

// Navigation Functions
function initializeNavigation() {
    const navToggle = document.querySelector('.nav-toggle');
    const navMenu = document.querySelector('.nav-menu');

    if (navToggle && navMenu) {
        navToggle.addEventListener('click', () => {
            navMenu.classList.toggle('active');
            navToggle.classList.toggle('active');
        });
    }

    // Smooth scrolling for navigation links
    const navLinks = document.querySelectorAll('.nav-link');
    navLinks.forEach(link => {
        link.addEventListener('click', (e) => {
            const href = link.getAttribute('href');
            if (href.startsWith('#')) {
                e.preventDefault();
                const target = document.querySelector(href);
                if (target) {
                    target.scrollIntoView({ behavior: 'smooth' });
                    // Close mobile menu if open
                    navMenu.classList.remove('active');
                    navToggle.classList.remove('active');
                }
            }
        });
    });
}

// Simulator Tab Functions
function initializeSimulatorTabs() {
    const tabButtons = document.querySelectorAll('.tab-button');
    const tabContents = document.querySelectorAll('.tab-content');

    tabButtons.forEach(button => {
        button.addEventListener('click', () => {
            const tabName = button.getAttribute('data-tab');
            switchTab(tabName);
        });
    });
}

function switchTab(tabName) {
    // Remove active class from all buttons and contents
    document.querySelectorAll('.tab-button').forEach(btn => btn.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(content => content.classList.remove('active'));

    // Add active class to selected button and content
    const activeButton = document.querySelector(`[data-tab="${tabName}"]`);
    const activeContent = document.querySelector(`#${tabName}-tab`);

    if (activeButton && activeContent) {
        activeButton.classList.add('active');
        activeContent.classList.add('active');
        currentTab = tabName;
    }
}

// Animation Functions
function initializeAnimations() {
    startBlockchainAnimation();
    initializeCounters();
}

function startBlockchainAnimation() {
    const miningBlock = document.getElementById('block-1');
    const futureBlock = document.getElementById('block-2');

    if (!miningBlock || !futureBlock) return;

    let step = 0;
    const steps = [
        { duration: 3000, action: 'mining' },
        { duration: 1000, action: 'complete' },
        { duration: 2000, action: 'next' },
        { duration: 1000, action: 'reset' }
    ];

    function animate() {
        const currentStep = steps[step % steps.length];

        switch (currentStep.action) {
            case 'mining':
                miningBlock.classList.add('mining');
                updateMiningIndicator();
                break;
            case 'complete':
                miningBlock.classList.remove('mining');
                miningBlock.querySelector('.hash').textContent = '0000def...';
                miningBlock.querySelector('.mining-indicator').style.display = 'none';
                miningBlock.style.borderColor = '#10b981';
                miningBlock.style.background = '#dcfce7';
                break;
            case 'next':
                futureBlock.classList.remove('future');
                futureBlock.classList.add('mining');
                futureBlock.querySelector('.hash').textContent = '????...';
                futureBlock.innerHTML = `
                    <div class="block-header">Block #2</div>
                    <div class="block-content">
                        <div class="hash">????...</div>
                        <div class="mining-indicator">
                            <i class="fas fa-pickaxe"></i>
                            Mining...
                        </div>
                    </div>
                `;
                break;
            case 'reset':
                miningBlock.classList.add('mining');
                miningBlock.style.borderColor = '#f59e0b';
                miningBlock.style.background = '#fef3c7';
                miningBlock.querySelector('.mining-indicator').style.display = 'block';
                futureBlock.classList.add('future');
                futureBlock.classList.remove('mining');
                futureBlock.innerHTML = `
                    <div class="block-header">Block #2</div>
                    <div class="block-content">
                        <div class="hash">????...</div>
                    </div>
                `;
                break;
        }

        step++;
        setTimeout(animate, currentStep.duration);
    }

    animate();
}

function updateMiningIndicator() {
    const indicators = document.querySelectorAll('.mining-indicator');
    indicators.forEach(indicator => {
        const dots = ['', '.', '..', '...'];
        let dotIndex = 0;

        const interval = setInterval(() => {
            const text = indicator.querySelector('i').nextSibling;
            if (text) {
                text.textContent = `Mining${dots[dotIndex % dots.length]}`;
                dotIndex++;
            }

            if (!indicator.closest('.mining')) {
                clearInterval(interval);
            }
        }, 500);
    });
}

function initializeCounters() {
    const stats = document.querySelectorAll('.stat-number');

    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                animateCounter(entry.target);
                observer.unobserve(entry.target);
            }
        });
    });

    stats.forEach(stat => observer.observe(stat));
}

function animateCounter(element) {
    const target = parseInt(element.textContent.replace(/\D/g, ''));
    const suffix = element.textContent.replace(/[\d,]/g, '');
    let current = 0;
    const increment = target / 50;
    const timer = setInterval(() => {
        current += increment;
        if (current >= target) {
            element.textContent = target.toLocaleString() + suffix;
            clearInterval(timer);
        } else {
            element.textContent = Math.floor(current).toLocaleString() + suffix;
        }
    }, 50);
}

// Scroll Effects
function initializeScrollEffects() {
    // Navbar scroll effect
    window.addEventListener('scroll', () => {
        const navbar = document.querySelector('.navbar');
        if (window.scrollY > 100) {
            navbar.style.background = 'rgba(255, 255, 255, 0.98)';
            navbar.style.boxShadow = '0 2px 20px rgba(0, 0, 0, 0.1)';
        } else {
            navbar.style.background = 'rgba(255, 255, 255, 0.95)';
            navbar.style.boxShadow = 'none';
        }
    });

    // Parallax effect for hero section
    window.addEventListener('scroll', () => {
        const scrolled = window.pageYOffset;
        const hero = document.querySelector('.hero');
        if (hero) {
            hero.style.transform = `translateY(${scrolled * 0.5}px)`;
        }
    });

    // Fade in animation for cards
    const cards = document.querySelectorAll('.feature-card, .phase, .download-card');
    const cardObserver = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.opacity = '1';
                entry.target.style.transform = 'translateY(0)';
            }
        });
    }, { threshold: 0.1 });

    cards.forEach(card => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        card.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
        cardObserver.observe(card);
    });
}

// Interactive Functions
function openFullSimulator() {
    // Check if we're already on the simulator page
    if (window.location.pathname.includes('simulator.html')) {
        // Already on simulator page, just scroll to top or show message
        window.scrollTo({ top: 0, behavior: 'smooth' });
        showNotification('Welcome to the Interactive Simulator!', 'success');
        return;
    }

    // Create modal overlay for simulator preview
    const modal = document.createElement('div');
    modal.className = 'simulator-modal';
    modal.innerHTML = `
        <div class="modal-content">
            <div class="modal-header">
                <h3>🚀 Interactive Blockchain Simulator</h3>
                <button class="modal-close" onclick="closeSimulatorModal()">&times;</button>
            </div>
            <div class="modal-body">
                <div class="simulator-features">
                    <div class="feature-preview">
                        <i class="fas fa-wallet"></i>
                        <h4>Digital Wallets</h4>
                        <p>Create wallets, manage keys, and track balances in real-time</p>
                    </div>
                    <div class="feature-preview">
                        <i class="fas fa-exchange-alt"></i>
                        <h4>Send Transactions</h4>
                        <p>Create and broadcast transactions with visual validation</p>
                    </div>
                    <div class="feature-preview">
                        <i class="fas fa-pickaxe"></i>
                        <h4>Mine Blocks</h4>
                        <p>Experience proof-of-work mining with real-time hash attempts</p>
                    </div>
                    <div class="feature-preview">
                        <i class="fas fa-link"></i>
                        <h4>Explore Blockchain</h4>
                        <p>Browse blocks, transactions, and understand the complete system</p>
                    </div>
                </div>
                <div class="simulator-options">
                    <button class="btn btn-primary" onclick="launchWebSimulator()">
                        <i class="fas fa-play"></i>
                        Launch Web Simulator
                    </button>
                    <button class="btn btn-secondary" onclick="downloadCLI()">
                        <i class="fas fa-download"></i>
                        Download CLI Tool
                    </button>
                </div>
            </div>
        </div>
    `;

    // Add modal styles
    const modalStyles = `
        .simulator-modal {
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0, 0, 0, 0.8);
            display: flex;
            align-items: center;
            justify-content: center;
            z-index: 10000;
            animation: fadeIn 0.3s ease;
        }

        .modal-content {
            background: white;
            border-radius: 1rem;
            max-width: 600px;
            max-height: 80vh;
            overflow-y: auto;
            box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
        }

        .modal-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 2rem;
            border-bottom: 1px solid #e2e8f0;
        }

        .modal-close {
            background: none;
            border: none;
            font-size: 2rem;
            cursor: pointer;
            color: #64748b;
        }

        .modal-body {
            padding: 2rem;
        }

        .simulator-features {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 1.5rem;
            margin-bottom: 2rem;
        }

        .feature-preview {
            text-align: center;
            padding: 1rem;
            border: 1px solid #e2e8f0;
            border-radius: 0.5rem;
        }

        .feature-preview i {
            font-size: 2rem;
            color: #2563eb;
            margin-bottom: 1rem;
        }

        .feature-preview h4 {
            margin-bottom: 0.5rem;
            color: #1e293b;
        }

        .feature-preview p {
            font-size: 0.875rem;
            color: #64748b;
        }

        .simulator-options {
            display: flex;
            gap: 1rem;
            justify-content: center;
        }

        @media (max-width: 640px) {
            .simulator-features {
                grid-template-columns: 1fr;
            }

            .simulator-options {
                flex-direction: column;
            }
        }
    `;

    // Add styles to head if not already present
    if (!document.getElementById('modal-styles')) {
        const styleElement = document.createElement('style');
        styleElement.id = 'modal-styles';
        styleElement.textContent = modalStyles;
        document.head.appendChild(styleElement);
    }

    document.body.appendChild(modal);
    document.body.style.overflow = 'hidden';

    // Close on escape key
    document.addEventListener('keydown', function(e) {
        if (e.key === 'Escape') {
            closeSimulatorModal();
        }
    });

    // Close on backdrop click
    modal.addEventListener('click', function(e) {
        if (e.target === modal) {
            closeSimulatorModal();
        }
    });
}

function closeSimulatorModal() {
    const modal = document.querySelector('.simulator-modal');
    if (modal) {
        modal.remove();
        document.body.style.overflow = 'auto';
    }
}

function launchWebSimulator() {
    closeSimulatorModal();
    window.open('simulator/index.html', '_blank');
}

function downloadCLI() {
    closeSimulatorModal();
    window.open('https://github.com/sampsonc/chsblock', '_blank');
}

function copyToClipboard(button) {
    const codeBlock = button.parentElement.querySelector('pre code');
    if (codeBlock) {
        const text = codeBlock.textContent;
        navigator.clipboard.writeText(text).then(() => {
            const originalText = button.innerHTML;
            button.innerHTML = '<i class="fas fa-check"></i> Copied!';
            button.style.background = '#10b981';

            setTimeout(() => {
                button.innerHTML = originalText;
                button.style.background = '';
            }, 2000);
        }).catch(err => {
            console.error('Failed to copy text: ', err);
            showNotification('Failed to copy to clipboard', 'error');
        });
    }
}

function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.textContent = message;

    const notificationStyles = `
        .notification {
            position: fixed;
            top: 20px;
            right: 20px;
            padding: 1rem 1.5rem;
            border-radius: 0.5rem;
            color: white;
            font-weight: 500;
            z-index: 10001;
            animation: slideIn 0.3s ease;
        }

        .notification-success { background: #10b981; }
        .notification-error { background: #ef4444; }
        .notification-info { background: #2563eb; }

        @keyframes slideIn {
            from { transform: translateX(100%); opacity: 0; }
            to { transform: translateX(0); opacity: 1; }
        }

        @keyframes slideOut {
            from { transform: translateX(0); opacity: 1; }
            to { transform: translateX(100%); opacity: 0; }
        }
    `;

    if (!document.getElementById('notification-styles')) {
        const styleElement = document.createElement('style');
        styleElement.id = 'notification-styles';
        styleElement.textContent = notificationStyles;
        document.head.appendChild(styleElement);
    }

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.style.animation = 'slideOut 0.3s ease';
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);
}

// Progressive Enhancement
function enhanceInteractivity() {
    // Add hover effects to blockchain animation
    const blocks = document.querySelectorAll('.block');
    blocks.forEach(block => {
        block.addEventListener('mouseenter', () => {
            if (!block.classList.contains('mining')) {
                block.style.transform = 'scale(1.05) translateY(-2px)';
                block.style.boxShadow = '0 8px 25px rgba(0, 0, 0, 0.15)';
            }
        });

        block.addEventListener('mouseleave', () => {
            if (!block.classList.contains('mining')) {
                block.style.transform = '';
                block.style.boxShadow = '';
            }
        });
    });

    // Add click-to-copy for code blocks
    const codeBlocks = document.querySelectorAll('.code-block');
    codeBlocks.forEach(block => {
        block.style.position = 'relative';
        block.style.cursor = 'pointer';

        const copyButton = document.createElement('button');
        copyButton.innerHTML = '<i class="fas fa-copy"></i>';
        copyButton.className = 'code-copy-btn';
        copyButton.style.cssText = `
            position: absolute;
            top: 0.5rem;
            right: 0.5rem;
            background: rgba(255, 255, 255, 0.1);
            border: none;
            color: white;
            padding: 0.5rem;
            border-radius: 0.25rem;
            cursor: pointer;
            opacity: 0;
            transition: opacity 0.2s ease;
        `;

        block.appendChild(copyButton);

        block.addEventListener('mouseenter', () => {
            copyButton.style.opacity = '1';
        });

        block.addEventListener('mouseleave', () => {
            copyButton.style.opacity = '0';
        });

        copyButton.addEventListener('click', (e) => {
            e.stopPropagation();
            copyToClipboard(copyButton);
        });
    });
}

// Initialize progressive enhancements when DOM is ready
document.addEventListener('DOMContentLoaded', enhanceInteractivity);

// Learning Progress Tracking (localStorage)
class LearningProgress {
    constructor() {
        this.storage_key = 'educational_blockchain_progress';
        this.progress = this.loadProgress();
    }

    loadProgress() {
        try {
            const saved = localStorage.getItem(this.storage_key);
            return saved ? JSON.parse(saved) : {
                phases_completed: [],
                current_phase: 1,
                assessments_passed: [],
                total_time_spent: 0,
                last_activity: null
            };
        } catch (e) {
            return {
                phases_completed: [],
                current_phase: 1,
                assessments_passed: [],
                total_time_spent: 0,
                last_activity: null
            };
        }
    }

    saveProgress() {
        try {
            localStorage.setItem(this.storage_key, JSON.stringify(this.progress));
        } catch (e) {
            console.warn('Could not save learning progress:', e);
        }
    }

    completePhase(phaseNumber) {
        if (!this.progress.phases_completed.includes(phaseNumber)) {
            this.progress.phases_completed.push(phaseNumber);
            this.progress.current_phase = Math.max(this.progress.current_phase, phaseNumber + 1);
            this.progress.last_activity = new Date().toISOString();
            this.saveProgress();
            this.updateUI();

            showNotification(`🎉 Phase ${phaseNumber} completed!`, 'success');
        }
    }

    updateUI() {
        // Update phase indicators
        const phases = document.querySelectorAll('.phase');
        phases.forEach((phase, index) => {
            const phaseNumber = index + 1;
            if (this.progress.phases_completed.includes(phaseNumber)) {
                phase.classList.add('completed');
            }
        });

        // Update progress display if it exists
        const progressDisplay = document.getElementById('learning-progress');
        if (progressDisplay) {
            const completionPercentage = (this.progress.phases_completed.length / 6) * 100;
            progressDisplay.innerHTML = `
                <div class="progress-bar">
                    <div class="progress-fill" style="width: ${completionPercentage}%"></div>
                </div>
                <p>Progress: ${this.progress.phases_completed.length}/6 phases completed</p>
            `;
        }
    }
}

// Initialize learning progress tracking
const learningProgress = new LearningProgress();

// Update UI on page load
document.addEventListener('DOMContentLoaded', () => {
    learningProgress.updateUI();
});

// Export functions for use by other scripts
window.educationalBlockchain = {
    openFullSimulator,
    closeSimulatorModal,
    launchWebSimulator,
    downloadCLI,
    copyToClipboard,
    showNotification,
    switchTab,
    learningProgress
};