"""Core EVM storage slot calculation logic."""

from typing import Optional, List, Tuple
from web3 import Web3

# Type sizes in bytes
TYPE_SIZES = {
    "bool": 1,
    "uint8": 1, "int8": 1,
    "uint16": 2, "int16": 2,
    "uint24": 3, "int24": 3,
    "uint32": 4, "int32": 4,
    "uint40": 5, "int40": 5,
    "uint48": 6, "int48": 6,
    "uint56": 7, "int56": 7,
    "uint64": 8, "int64": 8,
    "uint72": 9, "int72": 9,
    "uint80": 10, "int80": 10,
    "uint88": 11, "int88": 11,
    "uint96": 12, "int96": 12,
    "uint104": 13, "int104": 13,
    "uint112": 14, "int112": 14,
    "uint120": 15, "int120": 15,
    "uint128": 16, "int128": 16,
    "uint136": 17, "int136": 17,
    "uint144": 18, "int144": 18,
    "uint152": 19, "int152": 19,
    "uint160": 20, "int160": 20,
    "uint168": 21, "int168": 21,
    "uint176": 22, "int176": 22,
    "uint184": 23, "int184": 23,
    "uint192": 24, "int192": 24,
    "uint200": 25, "int200": 25,
    "uint208": 26, "int208": 26,
    "uint216": 27, "int216": 27,
    "uint224": 28, "int224": 28,
    "uint232": 29, "int232": 29,
    "uint240": 30, "int240": 30,
    "uint248": 31, "int248": 31,
    "uint256": 32, "int256": 32,
    "uint": 32, "int": 32,
    "address": 20,
    "bytes1": 1, "bytes2": 2, "bytes3": 3, "bytes4": 4,
    "bytes5": 5, "bytes6": 6, "bytes7": 7, "bytes8": 8,
    "bytes9": 9, "bytes10": 10, "bytes11": 11, "bytes12": 12,
    "bytes13": 13, "bytes14": 14, "bytes15": 15, "bytes16": 16,
    "bytes17": 17, "bytes18": 18, "bytes19": 19, "bytes20": 20,
    "bytes21": 21, "bytes22": 22, "bytes23": 23, "bytes24": 24,
    "bytes25": 25, "bytes26": 26, "bytes27": 27, "bytes28": 28,
    "bytes29": 29, "bytes30": 30, "bytes31": 31, "bytes32": 32,
}

def parse_int(value: str) -> int:
    """Parse a value that could be decimal or hex."""
    value = value.strip()
    if value.startswith("0x") or value.startswith("0X"):
        return int(value, 16)
    return int(value)


def to_bytes32(value: int) -> bytes:
    """Convert an integer to 32-byte representation."""
    return value.to_bytes(32, byteorder="big")


def keccak256(data: bytes) -> bytes:
    """Compute keccak256 hash."""
    return Web3.keccak(data)


def mapping_slot(base_slot: int, key: str) -> int:
    """
    Calculate storage slot for a mapping key.
    
    For mapping(keyType => valueType) at slot s:
    slot = keccak256(key . s)
    
    Where key is left-padded to 32 bytes and s is the slot number.
    """
    # Parse key - could be address, number, or bytes
    key = key.strip()
    
    if key.startswith("0x") or key.startswith("0X"):
        # Hex value - could be address or bytes
        hex_part = key[2:]
        # Check if it's valid hex
        try:
            int(hex_part, 16)  # Validate hex
            key_bytes = bytes.fromhex(hex_part.zfill(64))
        except ValueError:
            # Not valid hex - treat as string, left-pad to 32 bytes
            raw = key.encode()
            if len(raw) > 32:
                raise ValueError(f"String key too long (max 32 bytes): {key}")
            key_bytes = raw.rjust(32, b'\x00')
    else:
        # Try numeric first
        try:
            key_int = int(key)
            key_bytes = to_bytes32(key_int)
        except ValueError:
            # String key - left-pad to 32 bytes
            raw = key.encode()
            if len(raw) > 32:
                raise ValueError(f"String key too long (max 32 bytes): {key}")
            key_bytes = raw.rjust(32, b'\x00')
    
    # Concatenate key and slot
    slot_bytes = to_bytes32(base_slot)
    data = key_bytes + slot_bytes
    
    # Hash to get resulting slot
    result = keccak256(data)
    return int.from_bytes(result, byteorder="big")


def array_slot(base_slot: int) -> int:
    """
    Calculate storage slot where dynamic array elements begin.
    
    For dynamic array at slot s:
    - slot s stores the array length
    - elements start at keccak256(s)
    """
    slot_bytes = to_bytes32(base_slot)
    result = keccak256(slot_bytes)
    return int.from_bytes(result, byteorder="big")


def array_element_slot(base_slot: int, index: int, element_size: int = 1) -> int:
    """
    Calculate storage slot for a specific array element.
    
    element_size is in storage slots (32 bytes each).
    """
    start = array_slot(base_slot)
    return start + (index * element_size)


def pack_types(types: List[str]) -> List[Tuple[str, int, int, int]]:
    """
    Calculate packed storage layout for a list of types.
    
    Returns list of (type, slot, offset, size) tuples.
    Offset is in bytes from the start of the slot.
    """
    result = []
    current_slot = 0
    current_offset = 0  # bytes used in current slot
    
    for typ in types:
        typ = typ.lower().strip()
        
        # Handle dynamic types that take a full slot
        if typ in ("string", "bytes", "mapping", "array"):
            # These always start a new slot
            if current_offset > 0:
                current_slot += 1
                current_offset = 0
            result.append((typ, current_slot, 0, 32))
            current_slot += 1
            continue
        
        size = TYPE_SIZES.get(typ)
        if size is None:
            raise ValueError(f"Unknown type: {typ}")
        
        # Check if this type fits in the current slot
        if current_offset + size > 32:
            # Start a new slot
            current_slot += 1
            current_offset = 0
        
        result.append((typ, current_slot, current_offset, size))
        current_offset += size
    
    return result


def reverse_lookup(target_hash: str, max_slot: int = 100, max_key: int = 1000) -> List[dict]:
    """
    Brute force search for slot patterns that produce the target hash.
    
    Checks:
    - Direct slots (keccak256(slot)) for array bases
    - Mapping patterns (keccak256(key . slot)) for small keys
    """
    target = target_hash.lower()
    if target.startswith("0x"):
        target = target[2:]
    target = target.zfill(64)
    
    results = []
    
    # Check array base slots
    for slot in range(max_slot):
        slot_bytes = to_bytes32(slot)
        h = keccak256(slot_bytes).hex()
        if h == target:
            results.append({
                "type": "array_base",
                "slot": slot,
                "description": f"Array at slot {slot} starts here"
            })
    
    # Check mapping patterns with small keys
    for slot in range(max_slot):
        for key in range(max_key):
            key_bytes = to_bytes32(key)
            slot_bytes = to_bytes32(slot)
            data = key_bytes + slot_bytes
            h = keccak256(data).hex()
            if h == target:
                results.append({
                    "type": "mapping",
                    "slot": slot,
                    "key": key,
                    "description": f"mapping[{key}] at slot {slot}"
                })
    
    # Check common addresses (zero address, some common ones)
    common_addresses = [
        "0x0000000000000000000000000000000000000000",
        "0x0000000000000000000000000000000000000001",
        "0x0000000000000000000000000000000000000002",
        "0xdead000000000000000000000000000000000000",
    ]
    
    for slot in range(max_slot):
        for addr in common_addresses:
            key_bytes = bytes.fromhex(addr[2:].zfill(64))
            slot_bytes = to_bytes32(slot)
            data = key_bytes + slot_bytes
            h = keccak256(data).hex()
            if h == target:
                results.append({
                    "type": "mapping_address",
                    "slot": slot,
                    "key": addr,
                    "description": f"mapping[{addr}] at slot {slot}"
                })
    
    return results
