import os
import platform
import random
import resource
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path


def oracle(data):
    parts = []
    start = 0
    for end in range(1, len(data) + 1):
        if end == len(data) or data[end] != data[start]:
            parts.append(chr(data[start]) + str(end - start))
            start = end
    return ''.join(parts).encode()


def runs(rng, lengths, letters=b'abc'):
    chunks = []
    index = 0
    for length in lengths:
        index = (index + rng.randrange(1, len(letters))) % len(letters)
        chunks.append(letters[index:index + 1] * length)
    return b''.join(chunks)


def cases():
    rng = random.Random(8892)
    alphabet = b'abcdefghijklmnopqrstuvwxyz'
    yield 'single', b'q'
    yield 'public-aaabbc', b'aaabbc'
    yield 'public-abcd', b'abcd'
    yield 'public-ten', b'z' * 10
    yield 'uniform', b'f' * 900000
    yield 'alternating', b'ab' * 102500
    yield 'alphabet', (alphabet * 7693)[:200000]
    yield 'partial', b'aabccc' * 100 + b'aabc'
    yield 'merge', b'aba' * 100 + b'a'
    yield 'broken', b'ab' * 500 + b'b'
    yield 'random-ab', bytes(rng.choices(b'ab', k=378000))
    yield 'random-az', bytes(rng.choices(alphabet, k=212000))

    lengths = rng.choices(range(1, 5), k=197000) + [100, 54068]
    q, r = divmod(900000 - sum(lengths), 58)
    lengths.extend(q + (i < r) for i in range(58))
    rng.shuffle(lengths)
    yield 'mixed', runs(rng, lengths, alphabet)

    edges = [8, 9, 10, 11, 98, 99, 100, 101, 998, 999, 1000, 1001,
             9998, 9999, 10000, 10001, 99999, 100000]
    lengths = rng.choices(range(1, 7), k=186000)
    gap = 900000 - 10 - sum(edges) - sum(lengths)
    assert 0 <= gap <= len(lengths)
    for i in range(gap):
        lengths[i] += 1
    lengths.extend(edges)
    rng.shuffle(lengths)
    yield 'digits', runs(rng, lengths + [10], alphabet)

    lengths = rng.choices(range(1, 11), weights=range(10, 0, -1), k=188000)
    gap = sum(lengths) - 704791
    for i, n in enumerate(lengths):
        if gap == 0:
            break
        if n > 1:
            lengths[i] -= 1
            gap -= 1
    rng.shuffle(lengths)
    yield 'ternary', runs(rng, lengths)
    lengths = rng.choices(range(1, 18), weights=[2 ** i for i in range(16, -1, -1)],
                          k=200000)
    yield 'halving', runs(rng, lengths, b'xyz')[:393000]


def cpu():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def main():
    repeats = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    print(platform.python_version(), repeats, 'runs, child CPU ms')
    print('| Case | Bytes | Min | Median |')
    print('|---|---:|---:|---:|')
    with tempfile.TemporaryDirectory() as tmp:
        src, dst = Path(tmp, 'in'), Path(tmp, 'out')
        src.mkdir()
        dst.mkdir()
        env = dict(os.environ, MAKEFUN_INPUT_DIR=str(src), MAKEFUN_OUTPUT_DIR=str(dst))
        cmd = [sys.executable, '-P', '-s', str(Path(__file__).with_name('main.py'))]
        for index, (name, data) in enumerate(cases()):
            expected = oracle(data)
            times = []
            for trial in range(repeats):
                ending = (b'', b'\n', b'\r\n')[(index + trial) % 3]
                (src / 'case.in').write_bytes(data + ending)
                output = dst / 'case.out'
                output.write_bytes(b'')
                start = cpu()
                subprocess.run(cmd, env=env, check=True)
                times.append((cpu() - start) * 1000)
                if output.read_bytes() != expected:
                    raise AssertionError((name, trial))
            print(f'| {name} | {len(data)} | {min(times):.3f} | {statistics.median(times):.3f} |')


if __name__ == '__main__':
    main()
