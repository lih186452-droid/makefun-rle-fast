import os


def encode(data):
    size = len(data)
    if size >= 64:
        period = data.find(data[:32], 1, 96)
        if period > 0:
            block = data[:period]
            copies, tail = divmod(size, period)
            if data == block * copies + block[:tail]:
                if period == 1:
                    return block + str(size).encode()
                # Repetition is safe only when adjacent blocks cannot merge.
                if block[-1] != block[0]:
                    return scan(block) * copies + scan(block[:tail])
    return scan(data)


def scan(data):
    if not data:
        return b''
    if len(data) < 65:
        from itertools import groupby
        return ''.join(k + str(len(list(g))) for k, g in groupby(data.decode())).encode()
    tokens = [None] * 97 + [[chr(k) + str(n) for n in range(33)]
                            for k in range(97, 123)]
    out = []
    prev = data[0]
    count = 0
    # A non-letter flushes the final run without a second formatting path.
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


src = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
dst = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
name, = os.listdir(src)
with open(os.path.join(src, name), "rb") as stream:
    data = stream.read().rstrip(b"\r\n")
with open(os.path.join(dst, name[:-3] + ".out"), "wb") as stream:
    stream.write(encode(data))
