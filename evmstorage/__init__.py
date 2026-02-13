"""EVM storage slot calculator for smart contract auditing."""

from .storage import (
    mapping_slot,
    array_slot,
    array_element_slot,
    pack_types,
    reverse_lookup,
)

__version__ = "0.1.0"
__all__ = [
    "mapping_slot",
    "array_slot", 
    "array_element_slot",
    "pack_types",
    "reverse_lookup",
]
