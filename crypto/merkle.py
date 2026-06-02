"""
Merkle tree implementation for efficient transaction verification.

Merkle trees allow efficient verification that a transaction is included
in a block without downloading the entire block. They provide:
- Compact representation of large datasets
- Efficient inclusion proofs
- Tamper detection for any single transaction
"""

import math
from typing import List, Optional, Tuple, Dict, Any
from dataclasses import dataclass

from .hashing import hash_sha256, hash_to_hex


@dataclass
class MerkleNode:
    """
    A node in the merkle tree.

    Each node contains:
    - hash: The hash value for this node
    - left: Left child node (None for leaves)
    - right: Right child node (None for leaves)
    - data: Original data (only for leaf nodes)
    """
    hash: str
    left: Optional['MerkleNode'] = None
    right: Optional['MerkleNode'] = None
    data: Optional[str] = None  # Original data for leaf nodes

    def is_leaf(self) -> bool:
        """Check if this is a leaf node."""
        return self.left is None and self.right is None

    def __str__(self) -> str:
        if self.is_leaf():
            return f"Leaf({self.hash[:8]}...)"
        return f"Node({self.hash[:8]}...)"


class MerkleTree:
    """
    Merkle tree for efficient verification of large datasets.

    The merkle tree is a binary tree where:
    - Leaf nodes contain hashes of data items
    - Internal nodes contain hashes of their children
    - Root represents the entire dataset with a single hash
    """

    def __init__(self, data_items: List[str]):
        """
        Build a merkle tree from data items.

        Args:
            data_items: List of data to include in tree (e.g., transaction hashes)

        Raises:
            ValueError: If data_items is empty
        """
        if not data_items:
            raise ValueError("Cannot create merkle tree with empty data")

        print(f"[MERKLE] Building tree for {len(data_items)} items")

        self.data_items = data_items.copy()
        self.leaves = self._create_leaf_nodes(data_items)
        self.root = self._build_tree(self.leaves)

        print(f"[MERKLE] Tree built with root: {self.root.hash[:16]}...")

    def _create_leaf_nodes(self, data_items: List[str]) -> List[MerkleNode]:
        """Create leaf nodes from data items."""
        leaves = []

        for i, data in enumerate(data_items):
            # Hash the data to create leaf node
            data_hash = hash_to_hex(data)
            leaf = MerkleNode(hash=data_hash, data=data)
            leaves.append(leaf)

            print(f"[MERKLE] Leaf {i}: {data[:20]}... → {data_hash[:8]}...")

        return leaves

    def _build_tree(self, nodes: List[MerkleNode]) -> MerkleNode:
        """
        Recursively build the merkle tree bottom-up.

        Args:
            nodes: Current level nodes

        Returns:
            Root node of the tree
        """
        if len(nodes) == 1:
            return nodes[0]

        print(f"[MERKLE] Building level with {len(nodes)} nodes")

        next_level = []

        # Process pairs of nodes
        for i in range(0, len(nodes), 2):
            left = nodes[i]

            # Handle odd number of nodes by duplicating the last one
            if i + 1 < len(nodes):
                right = nodes[i + 1]
            else:
                right = left  # Duplicate last node
                print(f"[MERKLE] Duplicating node for odd count: {left.hash[:8]}...")

            # Create parent node by hashing children
            combined_hash = left.hash + right.hash
            parent_hash = hash_to_hex(combined_hash)
            parent = MerkleNode(hash=parent_hash, left=left, right=right)

            next_level.append(parent)

            print(f"[MERKLE] Combined {left.hash[:8]}... + {right.hash[:8]}... = {parent_hash[:8]}...")

        # Recursively build the next level
        return self._build_tree(next_level)

    def get_root_hash(self) -> str:
        """Get the merkle root hash."""
        return self.root.hash

    def get_inclusion_proof(self, data_item: str) -> Optional[List[Tuple[str, str]]]:
        """
        Generate an inclusion proof for a data item.

        An inclusion proof is a list of sibling hashes that allows
        verification that a data item is included in the tree without
        downloading the entire tree.

        Args:
            data_item: Data item to prove inclusion for

        Returns:
            List of (hash, direction) tuples where direction is 'left' or 'right'
            None if data item is not in tree

        Example proof verification:
            current_hash = hash(data_item)
            for sibling_hash, direction in proof:
                if direction == 'left':
                    current_hash = hash(sibling_hash + current_hash)
                else:
                    current_hash = hash(current_hash + sibling_hash)
            assert current_hash == merkle_root
        """
        # Find the leaf containing this data item
        target_leaf = None
        target_index = None

        for i, leaf in enumerate(self.leaves):
            if leaf.data == data_item:
                target_leaf = leaf
                target_index = i
                break

        if target_leaf is None:
            print(f"[MERKLE] Data item not found in tree")
            return None

        print(f"[MERKLE] Generating inclusion proof for item {target_index}")

        # Generate proof by walking up the tree
        proof = []
        current_node = target_leaf
        current_index = target_index

        # Walk up from leaf to root
        while current_node != self.root:
            parent = self._find_parent(current_node)
            if parent is None:
                break

            # Determine if current node is left or right child
            is_left_child = (parent.left == current_node)

            if is_left_child:
                # Current node is left child, sibling is right
                sibling = parent.right
                direction = 'right'
            else:
                # Current node is right child, sibling is left
                sibling = parent.left
                direction = 'left'

            proof.append((sibling.hash, direction))

            print(f"[MERKLE] Proof step: {sibling.hash[:8]}... ({direction})")

            current_node = parent
            current_index //= 2

        print(f"[MERKLE] Generated proof with {len(proof)} steps")
        return proof

    def _find_parent(self, node: MerkleNode) -> Optional[MerkleNode]:
        """Find the parent of a given node."""
        return self._find_parent_recursive(self.root, node)

    def _find_parent_recursive(self, current: MerkleNode, target: MerkleNode) -> Optional[MerkleNode]:
        """Recursively find parent of target node."""
        if current.is_leaf():
            return None

        # Check if current node is the parent
        if current.left == target or current.right == target:
            return current

        # Recursively search children
        if current.left:
            result = self._find_parent_recursive(current.left, target)
            if result:
                return result

        if current.right:
            result = self._find_parent_recursive(current.right, target)
            if result:
                return result

        return None

    def verify_inclusion_proof(self, data_item: str, proof: List[Tuple[str, str]],
                               expected_root: str) -> bool:
        """
        Verify an inclusion proof for a data item.

        Args:
            data_item: The data item being verified
            proof: List of (sibling_hash, direction) tuples
            expected_root: The expected merkle root

        Returns:
            True if proof is valid
        """
        print(f"[MERKLE] Verifying inclusion proof for: {data_item[:20]}...")

        # Start with hash of the data item
        current_hash = hash_to_hex(data_item)

        print(f"[MERKLE] Starting hash: {current_hash[:8]}...")

        # Apply each proof step
        for i, (sibling_hash, direction) in enumerate(proof):
            if direction == 'left':
                # Sibling is left, current is right
                combined = sibling_hash + current_hash
                print(f"[MERKLE] Step {i}: {sibling_hash[:8]}... + {current_hash[:8]}... (sibling left)")
            else:
                # Sibling is right, current is left
                combined = current_hash + sibling_hash
                print(f"[MERKLE] Step {i}: {current_hash[:8]}... + {sibling_hash[:8]}... (sibling right)")

            current_hash = hash_to_hex(combined)
            print(f"[MERKLE]   Result: {current_hash[:8]}...")

        # Check if computed root matches expected
        matches = current_hash == expected_root

        print(f"[MERKLE] Computed root: {current_hash}")
        print(f"[MERKLE] Expected root: {expected_root}")
        print(f"[MERKLE] Proof valid: {'✓ YES' if matches else '✗ NO'}")

        return matches

    def get_tree_info(self) -> Dict[str, Any]:
        """Get information about the tree structure."""
        height = self._calculate_height(self.root)
        leaf_count = len(self.leaves)
        total_nodes = self._count_nodes(self.root)

        return {
            'leaf_count': leaf_count,
            'total_nodes': total_nodes,
            'height': height,
            'root_hash': self.root.hash
        }

    def _calculate_height(self, node: Optional[MerkleNode]) -> int:
        """Calculate height of tree from given node."""
        if node is None or node.is_leaf():
            return 0

        left_height = self._calculate_height(node.left)
        right_height = self._calculate_height(node.right)

        return 1 + max(left_height, right_height)

    def _count_nodes(self, node: Optional[MerkleNode]) -> int:
        """Count total nodes in tree from given node."""
        if node is None:
            return 0

        if node.is_leaf():
            return 1

        left_count = self._count_nodes(node.left)
        right_count = self._count_nodes(node.right)

        return 1 + left_count + right_count

    def visualize(self, max_width: int = 80) -> str:
        """
        Create ASCII visualization of the tree.

        Args:
            max_width: Maximum width for visualization

        Returns:
            ASCII art representation of the tree
        """
        lines = []
        lines.append("Merkle Tree Visualization:")
        lines.append("=" * 40)

        self._visualize_node(self.root, "", True, lines)

        lines.append("=" * 40)
        lines.append(f"Root Hash: {self.root.hash}")

        return "\n".join(lines)

    def _visualize_node(self, node: Optional[MerkleNode], prefix: str,
                       is_last: bool, lines: List[str]):
        """Recursively build tree visualization."""
        if node is None:
            return

        # Add current node
        connector = "└── " if is_last else "├── "
        node_repr = f"{node.hash[:8]}..." + (f" (data: {node.data[:10]}...)" if node.data else "")
        lines.append(prefix + connector + node_repr)

        # Add children
        if not node.is_leaf():
            child_prefix = prefix + ("    " if is_last else "│   ")

            # Add left child
            if node.left:
                self._visualize_node(node.left, child_prefix, node.right is None, lines)

            # Add right child
            if node.right:
                self._visualize_node(node.right, child_prefix, True, lines)


def create_transaction_merkle_tree(transactions: List[object]) -> MerkleTree:
    """
    Create a merkle tree from a list of transactions.

    Args:
        transactions: List of transaction objects with tx_hash attribute

    Returns:
        MerkleTree built from transaction hashes

    Raises:
        ValueError: If transactions list is empty
    """
    if not transactions:
        raise ValueError("Cannot create merkle tree with no transactions")

    print(f"[MERKLE] Creating transaction merkle tree for {len(transactions)} transactions")

    # Extract transaction hashes
    tx_hashes = [tx.tx_hash for tx in transactions]

    # Build merkle tree
    tree = MerkleTree(tx_hashes)

    print(f"[MERKLE] Transaction merkle tree complete")

    return tree


def quick_merkle_root(data_items: List[str]) -> str:
    """
    Quick calculation of merkle root without building full tree.

    This is the same algorithm as the full tree but optimized for
    when you only need the root hash (like for block headers).

    Args:
        data_items: List of data items to hash

    Returns:
        Merkle root hash as hexadecimal string
    """
    if not data_items:
        raise ValueError("Cannot calculate merkle root of empty list")

    # Start with hashes of all data items
    current_level = [hash_to_hex(item) for item in data_items]

    print(f"[MERKLE] Quick root calculation for {len(data_items)} items")

    while len(current_level) > 1:
        next_level = []

        # Process pairs
        for i in range(0, len(current_level), 2):
            left = current_level[i]

            # Handle odd number by duplicating last
            if i + 1 < len(current_level):
                right = current_level[i + 1]
            else:
                right = left

            # Combine and hash
            combined = left + right
            parent_hash = hash_to_hex(combined)
            next_level.append(parent_hash)

        current_level = next_level

    root = current_level[0]
    print(f"[MERKLE] Quick root: {root}")

    return root