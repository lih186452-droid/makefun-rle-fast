import os


def small(data):
    from itertools import groupby
    return ''.join(c + str(len(list(g))) for c, g in groupby(data.decode())).encode()


def encode(data):
    size = len(data)
    if size < 65:
        return small(data)
    period = data.find(data[:32], 1, 96)
    if period == 1:
        if data.count(data[0]) == size:
            return data[:1] + str(size).encode()
    elif period > 1 and data[period - 1] != data[0]:
        block = data[:period]
        copies, rem = divmod(size, period)
        tail = block[:rem]
        if block * copies + tail == data:
            return small(block) * copies + small(tail)

    tokens = [None] * 97 + [
        [chr(c) + str(n) for n in range(33)] for c in range(97, 123)
    ]
    result = []
    previous = data[0]
    count = 0
    for byte in data + b'!':
        if byte == previous:
            count += 1
        else:
            try:
                result.append(tokens[previous][count])
            except IndexError:
                result.append(chr(previous) + str(count))
            previous = byte
            count = 1
    return ''.join(result).encode()


def main():
    source = os.environ.get('MAKEFUN_INPUT_DIR', '/input')
    target = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    name, = os.listdir(source)
    with open(os.path.join(source, name), 'rb') as stream:
        data = stream.read().rstrip(b'\r\n')
    with open(os.path.join(target, name[:-3] + '.out'), 'wb') as stream:
        stream.write(encode(data))


if __name__ == '__main__':
    main()
