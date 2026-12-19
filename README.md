# Ethereum Classic devnets

This repository holds the configuration of the Ethereum Classic development networks (devnets), one directory per devnet. Every client loads them in the [Ethereum Classic genesis file format](https://github.com/etc-clients#ethereum-classic-genesis-file-format), specified on the home page of the etc-clients organization.

| Path | Contents |
| --- | --- |
| `<devnet>/` | One devnet: a README with its parameters, and `metadata/` with its files. |
| [`tools/check.py`](tools/check.py) | The check of every genesis file of the repository, run by CI on every push. |

## Devnets

A devnet is named `<fork>-devnet-<n>`, numbered from 0. Its fixtures are the pre-release of the [Ethereum Classic execution specs](https://github.com/classix-dev/ethereum-classic-execution-specs) whose tag is `tests-<fork>-devnet@v<n>.<minor>.<patch>`, made from the branch `devnets/<fork>/<n>` of that repository.

## Chain identifiers

Each devnet has a chain identifier of its own, so that the nodes of two devnets do not connect to each other and a transaction signed for one is not valid on another. The identifier is `65` followed by seven digits drawn from the name of the devnet:

```python
from random import Random
chain_id = int("65" + str(Random(name).randrange(1000000, 9999999)))
```

The result has nine digits and fits in a signed 32-bit integer. The network identifier is the chain identifier. Before an identifier is used, check that no network in the public registry of chain identifiers ([chainid.network](https://chainid.network/chains.json)) has it as chain or network identifier.

## Files of a devnet

`<devnet>/metadata/` holds:

- `genesis.json`: the genesis block and the activation blocks of the forks, in the [Ethereum Classic genesis file format](https://github.com/etc-clients#ethereum-classic-genesis-file-format);
- `enodes.txt`: the bootnodes, one enode URL per line, once the devnet runs.

## Checks

`genesis.json` is written by hand. [`tools/check.py`](tools/check.py) checks, for every devnet, that its genesis hash and fork identifiers are the ones in the devnet's README, that it has the chain identifier of the devnet's name, and that it follows the conditions under which every client gives the same chain from it:

- the fork keys are set in the order of the fork table, without gaps, and none is lower than the one before;
- `gothamBlock` is set when `dieHardBlock` is, and `gothamBlock - dieHardBlock` is a multiple of 100,000;
- `ecip1017EraRounds` is 2 or above, and `gothamBlock` is at most `ecip1017EraRounds + 1`;
- `difficulty` is at least `0x20000`, `gasLimit` at least `0x1388`, and `extraData` at most 32 bytes.

Run it with:

```sh
pip install pycryptodome
python3 tools/check.py
```

## License

CC0 1.0 Universal. See [`LICENSE`](./LICENSE).
