"""CLI interface for evmstorage."""

import click
from . import storage


def format_slot(slot: int) -> str:
    """Format a slot number for display."""
    return f"Decimal: {slot}\nHex:     0x{slot:064x}"


@click.group()
@click.version_option()
def cli():
    """EVM storage slot calculator for smart contract auditing.
    
    Calculate storage slots for mappings, arrays, and packed structs.
    Supports both decimal and hex inputs.
    """
    pass


@cli.command()
@click.argument("slot")
@click.argument("key")
def mapping(slot: str, key: str):
    """Calculate storage slot for a mapping key.
    
    SLOT: The base storage slot of the mapping (decimal or hex)
    KEY: The mapping key (address, number, or hex bytes)
    
    \b
    Examples:
        evmstorage mapping 0 0x742d35Cc6634C0532925a3b844Bc9e7595f8
        evmstorage mapping 5 42
        evmstorage mapping 0x1 0xdead
    """
    base_slot = storage.parse_int(slot)
    result = storage.mapping_slot(base_slot, key)
    
    click.echo(f"Mapping slot calculation:")
    click.echo(f"  Base slot: {base_slot} (0x{base_slot:x})")
    click.echo(f"  Key: {key}")
    click.echo(f"\nResult slot:")
    click.echo(format_slot(result))


@cli.command()
@click.argument("slot")
@click.argument("index", required=False, default=None)
@click.option("--size", "-s", default=1, help="Element size in slots (default: 1)")
def array(slot: str, index: str, size: int):
    """Calculate storage slot for dynamic array elements.
    
    SLOT: The base storage slot of the array (decimal or hex)
    INDEX: Optional - specific element index to calculate
    
    \b
    Examples:
        evmstorage array 3           # Get array base slot
        evmstorage array 3 0         # Get slot for element 0
        evmstorage array 3 5 --size 2  # Element 5 of struct array (2 slots each)
    """
    base_slot = storage.parse_int(slot)
    array_base = storage.array_slot(base_slot)
    
    click.echo(f"Dynamic array at slot {base_slot} (0x{base_slot:x}):")
    click.echo(f"  Length stored at: slot {base_slot}")
    click.echo(f"\nElements start at:")
    click.echo(format_slot(array_base))
    
    if index is not None:
        idx = storage.parse_int(index)
        element_slot = storage.array_element_slot(base_slot, idx, size)
        click.echo(f"\nElement [{idx}] (size={size} slots) at:")
        click.echo(format_slot(element_slot))


@cli.command()
@click.argument("types", nargs=-1, required=True)
def pack(types: tuple):
    """Calculate packed struct storage layout.
    
    TYPES: Space-separated list of Solidity types
    
    \b
    Examples:
        evmstorage pack uint128 uint128 address
        evmstorage pack bool uint8 address uint256
        evmstorage pack bytes32 uint64 uint64 uint64 uint64
    """
    try:
        layout = storage.pack_types(list(types))
    except ValueError as e:
        raise click.ClickException(str(e))
    
    click.echo("Packed storage layout:")
    click.echo("-" * 60)
    click.echo(f"{'Type':<15} {'Slot':<6} {'Offset':<8} {'Size':<6}")
    click.echo("-" * 60)
    
    for typ, slot, offset, size in layout:
        click.echo(f"{typ:<15} {slot:<6} {offset:<8} {size:<6}")
    
    # Summary
    max_slot = max(s for _, s, _, _ in layout)
    click.echo("-" * 60)
    click.echo(f"Total slots used: {max_slot + 1}")


@cli.command()
@click.argument("hash")
@click.option("--max-slot", "-s", default=100, help="Max slot to search (default: 100)")
@click.option("--max-key", "-k", default=1000, help="Max numeric key to search (default: 1000)")
def reverse(hash: str, max_slot: int, max_key: int):
    """Reverse lookup - find what produces a storage slot hash.
    
    HASH: The keccak256 hash to search for (hex)
    
    Brute forces common patterns to find:
    - Array base slots (keccak256(slot))
    - Mapping entries (keccak256(key . slot))
    
    \b
    Example:
        evmstorage reverse 0x405787fa12a823e0f2b7631cc41b3ba8828b3321ca811111fa75cd3aa3bb5ace
    """
    click.echo(f"Searching for hash: {hash}")
    click.echo(f"Checking slots 0-{max_slot}, keys 0-{max_key}...")
    click.echo()
    
    results = storage.reverse_lookup(hash, max_slot, max_key)
    
    if not results:
        click.echo("No matches found.")
        click.echo("\nTips:")
        click.echo("  - Try increasing --max-slot or --max-key")
        click.echo("  - The hash might be from a nested mapping")
        click.echo("  - The key might be a large number or address")
    else:
        click.echo(f"Found {len(results)} match(es):\n")
        for r in results:
            click.echo(f"  Type: {r['type']}")
            click.echo(f"  {r['description']}")
            if "key" in r:
                click.echo(f"  Key: {r['key']}")
            click.echo()


@cli.command()
@click.argument("slot")
@click.argument("key1")
@click.argument("key2")
def nested(slot: str, key1: str, key2: str):
    """Calculate slot for nested mapping (e.g., mapping(a => mapping(b => v))).
    
    SLOT: Base storage slot
    KEY1: First (outer) mapping key  
    KEY2: Second (inner) mapping key
    
    \b
    Example:
        evmstorage nested 0 0xAlice 0xBob  # allowance[Alice][Bob]
    """
    base_slot = storage.parse_int(slot)
    
    # First level: keccak256(key1 . slot)
    intermediate = storage.mapping_slot(base_slot, key1)
    
    # Second level: keccak256(key2 . intermediate)
    result = storage.mapping_slot(intermediate, key2)
    
    click.echo(f"Nested mapping calculation:")
    click.echo(f"  Base slot: {base_slot} (0x{base_slot:x})")
    click.echo(f"  Key1: {key1}")
    click.echo(f"  Key2: {key2}")
    click.echo(f"\nIntermediate slot (mapping[key1]):")
    click.echo(f"  0x{intermediate:064x}")
    click.echo(f"\nFinal slot (mapping[key1][key2]):")
    click.echo(format_slot(result))


if __name__ == "__main__":
    cli()
