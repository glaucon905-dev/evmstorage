# evmstorage

EVM storage slot calculator for smart contract auditing.

Calculate storage slots for mappings, arrays, and packed structs. Essential for verifying storage layouts, debugging storage collisions, and understanding where data lives on-chain.

## Installation

```bash
pip install evmstorage
```

Or install from source:

```bash
git clone https://github.com/glaucon905-dev/evmstorage
cd evmstorage
pip install -e .
```

## Usage

### Mapping Slots

Calculate the storage slot for a mapping key:

```bash
# mapping(address => uint256) balances at slot 0
evmstorage mapping 0 0x742d35Cc6634C0532925a3b844Bc9e7595f8

# mapping(uint256 => bytes32) data at slot 5
evmstorage mapping 5 42

# Hex slot input
evmstorage mapping 0x1 0xdead
```

### Nested Mappings

Calculate slots for nested mappings like `mapping(address => mapping(address => uint256))`:

```bash
# allowance[alice][bob] at slot 1
evmstorage nested 1 0xAliceAddress 0xBobAddress
```

### Dynamic Arrays

Calculate where dynamic array elements are stored:

```bash
# Get base slot where array elements start
evmstorage array 3

# Get slot for specific element
evmstorage array 3 0     # element[0]
evmstorage array 3 5     # element[5]

# For arrays of structs (2 slots per element)
evmstorage array 3 5 --size 2
```

### Packed Struct Layout

Calculate how types pack into storage slots:

```bash
evmstorage pack uint128 uint128 address
# Output:
# Packed storage layout:
# ------------------------------------------------------------
# Type            Slot   Offset   Size  
# ------------------------------------------------------------
# uint128         0      0        16    
# uint128         0      16       16    
# address         1      0        20    
# ------------------------------------------------------------
# Total slots used: 2

evmstorage pack bool uint8 address uint256
```

### Reverse Lookup

Find what produces a specific storage slot hash:

```bash
evmstorage reverse 0x405787fa12a823e0f2b7631cc41b3ba8828b3321ca811111fa75cd3aa3bb5ace

# Expand search range
evmstorage reverse 0x... --max-slot 500 --max-key 10000
```

## Python API

```python
from evmstorage import mapping_slot, array_slot, pack_types, reverse_lookup

# Mapping slot calculation
slot = mapping_slot(base_slot=0, key="0x742d35Cc...")
print(hex(slot))

# Array element slot
from evmstorage import array_element_slot
slot = array_element_slot(base_slot=3, index=5, element_size=1)

# Pack types
layout = pack_types(["uint128", "uint128", "address"])
for typ, slot, offset, size in layout:
    print(f"{typ}: slot {slot}, offset {offset}")

# Reverse lookup
results = reverse_lookup("0x405787fa...", max_slot=100, max_key=1000)
```

## Storage Layout Reference

### Mappings

```
slot(mapping[key]) = keccak256(key ++ slot)
```

Where `++` is concatenation and both values are padded to 32 bytes.

### Dynamic Arrays

```
array.length stored at: slot
array[i] stored at: keccak256(slot) + i
```

### Packed Storage

Solidity packs multiple small types into a single 32-byte slot when possible:
- Types are packed right-to-left within a slot
- If a type doesn't fit in remaining space, it starts a new slot
- Dynamic types (string, bytes, mapping) always use a full slot

## License

MIT
