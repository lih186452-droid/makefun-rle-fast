"""Run from the entry directory. Pass --quick to skip candidate timings."""
import os
import random
import resource
import subprocess
import sys
from itertools import groupby
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import process_time


def cases():
    rng = random.Random(452)

    def runs(lengths, alphabet):
        last = -1
        result = bytearray()
        for n in lengths:
            k = rng.choice(alphabet)
            while k == last:
                k = rng.choice(alphabet)
            result.extend(bytes([k]) * n)
            last = k
        return bytes(result)

    def fit(count, total, limit):
        sizes = rng.choices(range(1, limit + 1), k=count)
        diff = total - sum(sizes)
        while diff:
            i = rng.randrange(count)
            change = min(limit - sizes[i], max(1 - sizes[i], diff))
            sizes[i] += change
            diff -= change
        return sizes

    abc = b'abcdefghijklmnopqrstuvwxyz'
    yield 'single', b'q'
    yield 'uniform', b'f' * 900000
    yield 'alternate', b'ab' * 102500
    yield 'alphabet', (abc * 7700)[:200000]
    yield 'binary', bytes(rng.choices(b'ab', k=378000))
    yield 'random', bytes(rng.choices(abc, k=212000))
    sizes = rng.choices(range(1, 5), k=197000) + [100, 54068]
    rest = 900000 - sum(sizes)
    sizes += [rest // 58 + (i < rest % 58) for i in range(58)]
    rng.shuffle(sizes)
    yield 'mixed', runs(sizes, abc)
    edges = [8, 9, 10, 11, 98, 99, 100, 101, 998, 999, 1000, 1001,
             9998, 9999, 10000, 10001, 99999, 100000]
    sizes = fit(186000, 900000 - sum(edges) - 10, 8) + edges
    rng.shuffle(sizes)
    yield 'digits', runs(sizes + [10], abc)
    yield 'ternary', runs(fit(188000, 704791, 10), b'abc')
    sizes = [i for i in range(1, 18) for _ in range(196500 >> i)]
    sizes += [1] * (393000 - sum(sizes))
    rng.shuffle(sizes)
    yield 'halving', runs(sizes, b'xyz')
    yield 'aaabbc', b'aaabbc'
    yield 'abcd', b'abcd'
    yield 'ten', b'z' * 10


def oracle(data):
    out = bytearray()
    prev = data[0]
    count = 0
    for k in data:
        if k != prev:
            out.append(prev)
            out.extend(str(count).encode())
            prev, count = k, 0
        count += 1
    return bytes(out) + bytes([prev]) + str(count).encode()


def reference(data):
    return ''.join(k + str(len(list(g))) for k, g in groupby(data.decode())).encode()


def grouped(data):
    return ''.join(chr(k) + str(len(list(g))) for k, g in groupby(data)).encode()


def table(data, width=21):
    tokens = [None] * 97 + [[chr(k) + str(n) for n in range(width)]
                            for k in range(97, 123)]
    out = []
    prev = data[0]
    count = 0
    for k in data + b'!':
        if k == prev:
            count += 1
        else:
            try:
                out.append(tokens[prev][count])
            except IndexError:
                out.append(chr(prev) + str(count))
            prev, count = k, 1
    return ''.join(out).encode()


def bulk(data):
    if data[:64] == data[:1] * 64 and data == data[:1] * len(data):
        return data[:1] + str(len(data)).encode()
    size = len(data)
    x = int.from_bytes(data, 'little')
    delta = (x ^ (x << 8)).to_bytes(size + 1, 'little')
    mask = delta.translate(b'\0' + b'\xff' * 255)
    letters = (x & int.from_bytes(mask, 'little')).to_bytes(size, 'little').replace(b'\0', b'')
    if len(letters) == size:
        out = bytearray(b'1') * (size * 2)
        out[::2] = data
        return out
    counts = list(map(len, mask[1:-1].split(b'\xff')))
    longest = max(counts)
    if longest > 30:
        tokens = [None] * 97 + [[chr(k) + str(n + 1) for n in range(20)]
                                for k in range(97, 123)]
        out = []
        for k, n in zip(letters, counts):
            try:
                out.append(tokens[k][n])
            except IndexError:
                out.append(chr(k) + str(n + 1))
        return ''.join(out).encode()
    out = bytearray(len(letters) * 2)
    out[::2] = letters
    out[1::2] = bytearray(counts).translate(bytes(range(49, 256)) + bytes(49))
    for n in range(9, longest + 1):
        out = out.replace(bytes([49 + n]), str(n + 1).encode())
    return out


def compact(data):
    size = len(data)
    x = int.from_bytes(data, 'little')
    delta = (x ^ (x << 8)).to_bytes(size + 1, 'little')
    mask = delta.translate(b'\0' + b'\xff' * 255)
    letters = (x & int.from_bytes(mask, 'little')).to_bytes(size, 'little').translate(None, b'\0')
    try:
        counts = bytearray(map(len, mask[1:-1].split(b'\xff')))
    except ValueError:
        return table(data)
    longest = max(counts)
    if longest > 30:
        return table(data)
    out = bytearray(len(letters) * 2)
    out[::2] = letters
    out[1::2] = counts.translate(bytes(range(49, 256)) + bytes(49))
    for n in range(9, longest + 1):
        out = out.replace(bytes([49 + n]), str(n + 1).encode())
    return out


def hybrid(data):
    size = len(data)
    if size < 64:
        return oracle(data)
    period = data.find(data[:32], 1, 96)
    if period > 0:
        block = data[:period]
        copies, tail = divmod(size, period)
        if data == block * copies + block[:tail]:
            if period == 1:
                return block + str(size).encode()
            if block[-1] != block[0]:
                return oracle(block) * copies + (oracle(block[:tail]) if tail else b'')
    tokens = [None] * 97 + [[chr(k) + str(n) for n in range(21)]
                            for k in range(97, 123)]
    out = []
    prev = data[0]
    count = 0
    for k in data + b'!':
        if k == prev:
            count += 1
        else:
            if count < 21:
                out.append(tokens[prev][count])
            else:
                out.append(chr(prev) + str(count))
            prev, count = k, 1
    return ''.join(out).encode()


def flat(data):
    tokens = [bytes([k]) + str(n).encode() for k in range(97, 123) for n in range(64)]
    out = []
    prev = data[0]
    count = 0
    for k in data + b'!':
        if k == prev:
            count += 1
        else:
            out.append(tokens[(prev-97)*64+count] if count < 64 else bytes([prev])+str(count).encode())
            prev, count = k, 1
    return b''.join(out)


def buffers(data, mode='join'):
    tokens = [None] * 97 + [[bytes([k]) + str(n).encode() for n in range(21)]
                            for k in range(97, 123)]
    if mode == 'slice':
        out = bytearray(2 * len(data))
        pos = 0
        def add(token):
            nonlocal pos
            end = pos + len(token)
            out[pos:end] = token
            pos = end
    elif mode == 'extend':
        out = bytearray()
        add = out.extend
    else:
        out = []
        add = out.append
    prev = data[0]
    count = 0
    for k in data + b'!':
        if k == prev:
            count += 1
        else:
            try:
                add(tokens[prev][count])
            except IndexError:
                add(bytes([prev]) + str(count).encode())
            prev, count = k, 1
    if mode == 'slice':
        return out[:pos]
    return out if mode == 'extend' else b''.join(out)


def child_cpu():
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    return usage.ru_utime + usage.ru_stime


def measure(fn, clock):
    fn()
    times = []
    for _ in range(5):
        start = clock()
        fn()
        times.append((clock() - start) * 1000)
    return min(times), median(times)


def main():
    options = [reference, grouped, oracle, table, bulk, compact]
    if '--quick' in sys.argv:
        options = []
    elif '--bulk' in sys.argv:
        options = [table, bulk, compact]
    if '--variants' in sys.argv:
        options = [table, hybrid, flat, buffers, lambda d: buffers(d, 'extend'),
                   lambda d: buffers(d, 'slice'), lambda d: table(d, 33), lambda d: table(d, 65)]
        print('variants: table hybrid flat join extend slice table32 table64')
    print(sys.version.split()[0], 'CPU ms')
    print('case bytes min median', *(fn.__name__ for fn in options))
    totals = [0.] * (2 + len(options))
    with TemporaryDirectory() as src, TemporaryDirectory() as dst:
        env = dict(os.environ, MAKEFUN_INPUT_DIR=src, MAKEFUN_OUTPUT_DIR=dst)
        target = Path(dst, 'test.42.out')

        def run():
            target.unlink(missing_ok=True)
            subprocess.run(['python3', '-P', '-s', 'main.py'], env=env, check=True)
            assert target.read_bytes() in (expected, expected + b'\n'), label

        for i, (label, data) in enumerate(cases()):
            if '--variants' in sys.argv and i not in (2, 4, 6, 8):
                continue
            expected = oracle(data)
            Path(src, 'test.42.in').write_bytes(data + [b'\n', b'\r\n', b''][i % 3])
            row = list(measure(run, child_cpu))
            for fn in options:
                assert fn(data) == expected, (fn, label)
                row.append(measure(lambda: fn(data), process_time)[1])
            print(label, len(data), *(f'{t:.3f}' for t in row), flush=True)
            if i < 10:
                totals = [a + b for a, b in zip(totals, row)]
    print('workload total', *(f'{t:.3f}' for t in totals))


if __name__ == '__main__':
    main()
