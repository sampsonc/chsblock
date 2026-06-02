"""
Encoding and decoding utilities for the educational blockchain.

This module provides functions for converting between different data
representations commonly used in blockchain systems.
"""

import re
from typing import Union


def bytes_to_hex(data: bytes) -> str:
    """
    Convert bytes to hexadecimal string.

    Args:
        data: Bytes to convert

    Returns:
        Lowercase hexadecimal string
    """
    return data.hex()


def hex_to_bytes(hex_string: str) -> bytes:
    """
    Convert hexadecimal string to bytes.

    Args:
        hex_string: Hexadecimal string (with or without '0x' prefix)

    Returns:
        Bytes object

    Raises:
        ValueError: If hex_string is not valid hexadecimal
    """
    # Remove '0x' prefix if present
    if hex_string.startswith('0x'):
        hex_string = hex_string[2:]

    # Validate hex string
    if not is_valid_hex(hex_string):
        raise ValueError(f"Invalid hexadecimal string: {hex_string}")

    return bytes.fromhex(hex_string)


def is_valid_hex(hex_string: str) -> bool:
    """
    Check if a string is valid hexadecimal.

    Args:
        hex_string: String to validate

    Returns:
        True if valid hexadecimal
    """
    # Remove '0x' prefix if present
    if hex_string.startswith('0x'):
        hex_string = hex_string[2:]

    # Check if string contains only hex characters
    return bool(re.match(r'^[0-9a-fA-F]*$', hex_string))


def format_hash_display(hash_hex: str, truncate_length: int = 8) -> str:
    """
    Format a hash for display purposes.

    Args:
        hash_hex: Full hash as hexadecimal string
        truncate_length: Number of characters to show from start and end

    Returns:
        Formatted string like "abcd1234...wxyz9876"
    """
    if len(hash_hex) <= truncate_length * 2:
        return hash_hex

    start = hash_hex[:truncate_length]
    end = hash_hex[-truncate_length:]
    return f"{start}...{end}"