# wasp-devnet-0

The first devnet of the Wasp fork.

### Metadata

* Chain ID: `655271796`
* Network ID: `655271796`
* Consensus: proof of work, Etchash ([ECIP-1099](https://ecips.ethereumclassic.org/ECIPs/ecip-1099)) from block 0.
* Genesis:
  * Hash: `0x4ae796ad25dfc961be00469749ee356b1433acdde5d13e6b0befa019514663e8`
  * Timestamp: `1797638400` (2026-12-19 00:00:00 UTC)
  * Difficulty: `0x1000000` (16,777,216)
  * Gas limit: `0x7a1200` (8,000,000)
  * Extra data: `wasp-devnet-0` in ASCII
  * Accounts: none. The miners receive the block rewards.
* Fork identifier (EIP-2124): `0x3e50e531` up to block 99, `0x259dae6b` from block 100.
* Fixtures: [`tests-wasp-devnet@v0.0.0`](https://github.com/classix-dev/ethereum-classic-execution-specs/releases/tag/tests-wasp-devnet%40v0.0.0), from the branch `devnets/wasp/0` of the Ethereum Classic execution specs.

### Forks

| Fork | Block |
| --- | ---: |
| Frontier to Spiral | 0 |
| Wasp | 100 |

Wasp activates at block 100, not at block 0, so that the devnet also runs the transition from Spiral to Wasp: block 99 has no base fee and block 100 has a base fee of 0, and the gas limit is not doubled at block 100.

Other parameters:

* Monetary policy ([ECIP-1017](https://ecips.ethereumclassic.org/ECIPs/ecip-1017)): eras of 5,000,000 blocks.
* Difficulty bomb: none, as Defuse Difficulty Bomb is active from block 0.

### Difficulty

The genesis difficulty is above the minimum of 131,072 so that the first blocks are not found almost at once. The difficulty adjustment of Atlantis raises the difficulty by at most 1/2048 of the parent difficulty per block, so a chain that starts far below the difficulty its miners can sustain produces several thousand blocks faster than the target of about 13 seconds before it catches up. It lowers the difficulty by up to 99/2048 per block when blocks are slow, so a start that is too high corrects itself within a few dozen blocks. The genesis difficulty is therefore set at the hash rate expected of the miners times 13 seconds, rounded up: `0x1000000` corresponds to about 1.3 MH/s.

### Files

* [`metadata/genesis.json`](metadata/genesis.json): the genesis block and the fork blocks, in the [Ethereum Classic genesis file format](https://github.com/etc-clients#ethereum-classic-genesis-file-format), with the key `waspBlock` for the Wasp fork.
* [`metadata/enodes.txt`](metadata/enodes.txt): the bootnodes, one enode URL per line.

## License

CC0 1.0 Universal. See [`LICENSE`](../LICENSE).
