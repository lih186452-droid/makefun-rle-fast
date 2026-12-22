![make.fun bounty](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)
![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/lih186452-droid/makefun-rle-fast/rank.svg)
![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/lih186452-droid/makefun-rle-fast/reward.svg)
[make.fun bounty](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

# Fastest Run-Length Encoder

Run `python3 -P -s main.py`. The encoder reads the sole `<id>.in` in
`MAKEFUN_INPUT_DIR` (default `/input`) and writes `<id>.out` in
`MAKEFUN_OUTPUT_DIR` (default `/output`). Each run includes its decimal
length, so `aaabbc` becomes `a3b2c1`. LF and CRLF are stripped.

## Approach

The encoder looks for a repeat of the first 32 bytes within a short prefix.
It verifies the entire input, including any partial final block, before using
the period. A constant line needs only one count. For other periodic lines,
the first and last letters of a block must differ so that runs stay separate
across copies. Otherwise the ordinary scan handles the whole line.

The scan reads integer byte values and appends a cached string for each run
of length 1 through 32. Longer runs use decimal conversion on demand. A
sentinel flushes the last run. One string join and one ASCII-compatible
encoding produce the output. Tiny inputs and verified blocks use `groupby`
to avoid building the table. Time and auxiliary space are both O(n).

## Local benchmark

Run `python3 -P -s bench.py --quick` for subprocess checks, omit `--quick`
to include in-process candidates, or use `--variants` for buffer and table
comparisons on four workloads. The harness generates seeded fixtures at
runtime, checks each answer against a simple byte loop, and runs one warm-up
and five measured repetitions per case.

Local CPython 3.12.3 child CPU milliseconds include startup and file I/O.
The baseline used text `groupby`. Revision one used a 20-count cache and
a uniform-input check. The final column comes from the verified-period
version with a 32-count cache. Totals sum the first ten rows before rounding.

| Workload | Bytes | Baseline median | Revision one median | Final min | Final median |
|---|---:|---:|---:|---:|---:|
| Single | 1 | 46.990 | 38.281 | 36.620 | 39.019 |
| Uniform | 900000 | 73.857 | 41.576 | 40.182 | 41.651 |
| Alternating | 205000 | 172.886 | 56.509 | 38.896 | 39.214 |
| Alphabet | 200000 | 177.716 | 66.568 | 40.819 | 40.872 |
| Random a/b | 378000 | 174.516 | 70.485 | 65.994 | 68.381 |
| Random a–z | 212000 | 186.281 | 61.275 | 55.381 | 57.051 |
| Mixed | 900000 | 191.102 | 102.753 | 98.176 | 99.340 |
| Digit boundaries | 900000 | 169.934 | 88.084 | 88.586 | 95.657 |
| Ternary | 704791 | 178.872 | 79.913 | 76.214 | 77.249 |
| Halving | 393000 | 161.827 | 68.550 | 68.364 | 72.979 |
| **Total** | | **1533.981** | **673.994** | **609.232** | **631.413** |
| aaabbc | 6 | 40.311 | 56.525 | 36.095 | 37.458 |
| abcd | 4 | 38.823 | 38.130 | 35.161 | 37.464 |
| Ten z | 10 | 37.665 | 36.708 | 37.881 | 46.195 |

In the baseline run, sums of in-process medians were 949.4 ms for text
`groupby`, 956.5 ms for bytes `groupby`, 537.3 ms for the plain oracle,
and 292.2 ms for the cached loop. The four-workload comparison favored
the 32-count string table (117.9 ms) over bytes join (141.5 ms), bytearray
extend (140.5 ms), and preallocated slices (354.7 ms).

The full candidate rerun passed all 13 cases and measured 694.790 ms for
the ten subprocess medians, compared with 631.413 ms in the dedicated run.
These are synthetic workloads. Startup varies locally, and the competition
uses Python 3.13 and subtracts a null control.
