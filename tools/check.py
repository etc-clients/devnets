"""Check the genesis files of the Ethereum Classic devnets.

    python3 tools/check.py

For every devnet, a directory named <fork>-devnet-<n>, it checks that metadata/genesis.json has
the chain identifier of the devnet's name, follows the rules that make every
client load it the same way, and that its genesis hash and fork identifiers
are the ones the devnet's README gives.

Needs Python 3.10 or later and pycryptodome (for Keccak-256).
"""

import json
import sys
import zlib
from pathlib import Path
from random import Random

from Crypto.Hash import keccak

ROOT = Path(__file__).resolve().parent.parent

# The fork keys of the format, in the order of the forks.
FORK_KEYS = [
    "homesteadBlock", "gasRepriceBlock", "dieHardBlock", "gothamBlock",
    "defuseDifficultyBombBlock", "atlantisBlock", "aghartaBlock",
    "phoenixBlock", "thanosBlock", "magnetoBlock", "mystiqueBlock",
    "spiralBlock", "waspBlock",
]

MINIMUM_DIFFICULTY = 0x20000
MINIMUM_GAS_LIMIT = 0x1388
MAXIMUM_EXTRA_DATA = 32
BOMB_PERIOD = 100000

EMPTY_TRIE = bytes.fromhex(
    "56e81f171bcc55a6ff8345e692c0f86e5b48e01b996cadc001622fb5e363b421")
EMPTY_CODE = bytes.fromhex(
    "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")


class Invalid(Exception):
    pass


# Encoding


def k256(data):
    h = keccak.new(digest_bits=256)
    h.update(data)
    return h.digest()


def rlp(item):
    if isinstance(item, list):
        body = b"".join(rlp(i) for i in item)
        return _length(len(body), 0xC0) + body
    if len(item) == 1 and item[0] < 0x80:
        return item
    return _length(len(item), 0x80) + item


def _length(n, offset):
    if n < 56:
        return bytes([offset + n])
    b = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([offset + 55 + len(b)]) + b


def quantity(value):
    """An integer from a JSON number, a decimal string or a 0x string."""
    if isinstance(value, int):
        return value
    return int(value, 16) if value.startswith("0x") else int(value)


def be(n):
    return n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""


def data(value, size=None):
    s = value[2:] if value.startswith("0x") else value
    b = bytes.fromhex("0" * (len(s) % 2) + s)
    if size is not None:
        if len(b) > size:
            raise Invalid(f"{value} is longer than {size} bytes")
        b = b.rjust(size, b"\0")
    return b


# State root


def _hex_prefix(nibbles, leaf):
    flag = 2 if leaf else 0
    if len(nibbles) % 2:
        nibbles = [flag + 1] + nibbles
    else:
        nibbles = [flag, 0] + nibbles
    return bytes(nibbles[i] * 16 + nibbles[i + 1] for i in range(0, len(nibbles), 2))


def _node(items, depth):
    if len(items) == 1:
        key, value = items[0]
        return [_hex_prefix(key[depth:], True), value]
    prefix = 0
    first = items[0][0]
    while all(depth + prefix < len(k) and k[depth + prefix] == first[depth + prefix] for k, _ in items):
        prefix += 1
    if prefix:
        child = _node(items, depth + prefix)
        return [_hex_prefix(first[depth:depth + prefix], False), _reference(child)]
    branch = [b""] * 17
    for nibble in range(16):
        group = [(k, v) for k, v in items if k[depth] == nibble]
        if group:
            branch[nibble] = _reference(_node(group, depth + 1))
    return branch


def _reference(node):
    encoded = rlp(node)
    return node if len(encoded) < 32 else k256(encoded)


def state_root(alloc):
    items = []
    for address, account in alloc.items():
        extra = set(account) - {"balance"}
        if extra:
            raise Invalid(f"alloc {address}: only balance is supported, not {sorted(extra)}")
        key = k256(data(address, 20))
        nibbles = [n for b in key for n in (b >> 4, b & 15)]
        value = rlp([b"", be(quantity(account["balance"])), EMPTY_TRIE, EMPTY_CODE])
        items.append((nibbles, value))
    if not items:
        return EMPTY_TRIE
    items.sort()
    return k256(rlp(_node(items, 0)))


# Genesis hash and fork identifiers


def genesis_hash(genesis):
    zero32 = "0x" + "00" * 32
    mix = genesis.get("mixhash", zero32)
    fields = [
        data(genesis.get("parentHash", zero32), 32),
        k256(rlp([])),
        data(genesis.get("coinbase", "0x" + "00" * 20), 20),
        state_root(genesis.get("alloc", {})),
        EMPTY_TRIE,
        EMPTY_TRIE,
        b"\0" * 256,
        be(quantity(genesis["difficulty"])),
        b"",
        be(quantity(genesis["gasLimit"])),
        b"",
        be(quantity(genesis.get("timestamp", "0x0"))),
        data(genesis.get("extraData", "0x")),
        data(mix, 32),
        data(genesis.get("nonce", "0x0"), 8),
    ]
    if genesis["config"].get("waspBlock") == 0:
        fields.append(be(quantity(genesis.get("baseFeePerGas", "0x0"))))
    return k256(rlp(fields))


def fork_ids(hash_, config):
    """[(first block, fork hash)] as in EIP-2124."""
    blocks = sorted({config[k] for k in FORK_KEYS if config.get(k)})
    crc = zlib.crc32(hash_)
    out = [(0, crc)]
    for block in blocks:
        crc = zlib.crc32(block.to_bytes(8, "big"), crc)
        out.append((block, crc))
    return out


def chain_id(name):
    return int("65" + str(Random(name).randrange(1000000, 9999999)))


def check_rules(config, difficulty, gas_limit, extra_data):
    """The rules a genesis file must follow for every client to load it the same way."""
    absent = None
    previous = None
    for key in FORK_KEYS:
        if key not in config:
            absent = absent or key
            continue
        block = config[key]
        if absent:
            raise Invalid(f"{key} is set but {absent}, of an earlier fork, is not")
        if previous and block < config[previous]:
            raise Invalid(f"{key} ({block}) is lower than {previous} ({config[previous]})")
        previous = key
    rounds = config.get("ecip1017EraRounds", 5000000)
    if rounds < 2:
        raise Invalid("ecip1017EraRounds is below 2")
    if "dieHardBlock" in config:
        if "gothamBlock" not in config:
            raise Invalid("dieHardBlock is set but gothamBlock is not")
        if (config["gothamBlock"] - config["dieHardBlock"]) % BOMB_PERIOD:
            raise Invalid(f"gothamBlock - dieHardBlock is not a multiple of {BOMB_PERIOD}")
    if config.get("gothamBlock", 0) > rounds + 1:
        raise Invalid("gothamBlock is above ecip1017EraRounds + 1")
    if difficulty < MINIMUM_DIFFICULTY:
        raise Invalid(f"difficulty is below {MINIMUM_DIFFICULTY:#x}")
    if gas_limit < MINIMUM_GAS_LIMIT:
        raise Invalid(f"gas limit is below {MINIMUM_GAS_LIMIT:#x}")
    if len(extra_data) > MAXIMUM_EXTRA_DATA:
        raise Invalid(f"extra data is longer than {MAXIMUM_EXTRA_DATA} bytes")


# Checks


def documented(readme, genesis):
    """Errors if the README of a file lacks its genesis hash or a fork identifier."""
    text = readme.read_text()
    hash_ = genesis_hash(genesis)
    errors = []
    if "0x" + hash_.hex() not in text:
        errors.append(f"{readme}: genesis hash 0x{hash_.hex()} is missing")
    for block, crc in fork_ids(hash_, genesis["config"]):
        if f"0x{crc:08x}" not in text:
            errors.append(f"{readme}: fork identifier 0x{crc:08x} (from block {block}) is missing")
    return errors


def rule_values(genesis):
    config = genesis["config"]
    check_rules(
        {k: v for k, v in config.items() if k in FORK_KEYS or k == "ecip1017EraRounds"},
        quantity(genesis["difficulty"]),
        quantity(genesis["gasLimit"]),
        data(genesis.get("extraData", "0x")),
    )


def check():
    errors = []
    for directory in sorted(d for d in ROOT.glob("*-devnet-*") if d.is_dir()):
        name = directory.name
        path = directory / "metadata" / "genesis.json"
        genesis = json.loads(path.read_text())
        config = genesis["config"]
        if config.get("chainId") != chain_id(name):
            errors.append(f"{path}: chainId is {config.get('chainId')}, the name gives {chain_id(name)}")
        if config.get("networkId", config.get("chainId")) != config.get("chainId"):
            errors.append(f"{path}: networkId differs from chainId")
        try:
            rule_values(genesis)
        except Invalid as e:
            errors.append(f"{path}: {e}")
        errors += documented(directory / "README.md", genesis)
    for error in errors:
        print(error, file=sys.stderr)
    if not errors:
        print("every devnet checks")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(check())
