![make.fun bounty](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)
![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/lih186452-droid/makefun-rle-fast/rank.svg)
![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/lih186452-droid/makefun-rle-fast/reward.svg)
[make.fun bounty](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

# Fastest Run-Length Encoder

Run `python3 -P -s main.py`. The encoder reads the sole `<id>.in` in
`MAKEFUN_INPUT_DIR` (default `/input`) and writes `<id>.out` in
`MAKEFUN_OUTPUT_DIR` (default `/output`). It accepts LF, CRLF or no line
ending. Each run includes its decimal count, so `aaabbc` becomes `a3b2c1`.

## Approach

For inputs up to 64 bytes, itertools.groupby avoids building a token table.
For larger inputs, a bounded search for the first 32 bytes suggests a period.
A single repeated letter is verified by counting it across the entire input.
For other periods, the block must end with a different letter than it starts
with, and the reconstructed copies plus partial tail must match every byte.
Then the encoder can repeat the encoded block and encode the tail separately.

All other inputs use one byte scan. An extra byte outside the alphabet ends
the last run. A table supplies strings for counts 1 through 32. Larger counts
use decimal conversion on demand. The encoder joins the tokens once.
Worst-case time and space are linear in input size.

## Local benchmark

`python3 -P -s bench.py` runs seven fresh processes per synthetic case and
checks every output against an independent index-based encoder. The table
shows child user plus system CPU time in milliseconds on Python 3.12.3,
including startup and I/O. No null control was subtracted. Python 3.13 and
the competition runner were unavailable for this measurement.

| Case | Bytes | Min | Median |
|---|---:|---:|---:|
| single | 1 | 34.976 | 36.485 |
| public-aaabbc | 6 | 35.361 | 43.278 |
| public-abcd | 4 | 33.885 | 36.493 |
| public-ten | 10 | 35.354 | 36.469 |
| uniform | 900000 | 38.211 | 41.627 |
| alternating | 205000 | 37.788 | 39.935 |
| alphabet | 200000 | 38.502 | 41.422 |
| partial | 604 | 35.197 | 36.732 |
| merge | 301 | 35.183 | 36.120 |
| broken | 1001 | 35.271 | 37.658 |
| random-ab | 378000 | 64.979 | 65.539 |
| random-az | 212000 | 56.204 | 58.032 |
| mixed | 900000 | 90.143 | 91.683 |
| digits | 900000 | 93.645 | 97.850 |
| ternary | 704791 | 77.451 | 80.686 |
| halving | 393000 | 65.408 | 66.046 |

Counting the uniform byte avoids allocating a full repeated copy. Its median
fell from 51.118 to 41.627 ms across runs. Startup also varied, and the
unchanged digit-boundary scan went from 93.309 to 97.850 ms. These comparisons
do not isolate the effect of the change.
