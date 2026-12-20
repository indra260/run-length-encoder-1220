# Fastest run-length encoder.
# Strategy, chosen per input from a small sample:
#  - one single run: answered by a C-speed equality check;
#  - mostly one-letter runs: build the letter+"1" interleaving with slice
#    assignment, find the few longer runs via a big-int XOR diff (zero bytes
#    mark equal neighbours), and patch those runs in;
#  - otherwise: a tight byte loop in a function (fast locals), skipping
#    whole 512-byte blocks that are a single repeated letter.
from os import listdir


def encode(data):
    if data == data[:1] * len(data):
        return bytes((data[0],)) + str(len(data)).encode()
    sample = data[:16384]
    x = int.from_bytes(sample, "little")
    diff = (x ^ (x >> 8)).to_bytes(len(sample), "little")
    if diff.count(0) * 8 < len(sample):
        return encode_sparse(data)
    return encode_dense(data)


def encode_sparse(data):
    # Runs of length > 1 are rare: start from every letter followed by "1".
    x = int.from_bytes(data, "little")
    diff = (x ^ (x >> 8)).to_bytes(len(data), "little")
    if diff.count(0) * 4 > len(data):
        return encode_dense(data)  # sample misled us; fall back
    base = bytearray(2 * len(data))
    base[::2] = data
    base[1::2] = b"1" * len(data)
    if b"\0" not in diff[:-1]:
        return base
    pair = [[bytes((k,)) + str(n).encode() for n in range(65)]
            for k in range(97, 123)]
    view = memoryview(base)
    parts = []
    append = parts.append
    prev_end = 0
    pos = []
    i = diff.find(b"\0", 0, len(data) - 1)
    while i >= 0:
        pos.append(i)
        i = diff.find(b"\0", i + 1, len(data) - 1)
    start = last = pos[0]
    for p in pos[1:]:
        if p == last + 1:
            last = p
        else:
            length = last - start + 2
            append(view[prev_end:2 * start])
            if length < 65:
                append(pair[data[start] - 97][length])
            else:
                append(bytes((data[start],)) + str(length).encode())
            prev_end = 2 * (start + length)
            start = last = p
    length = last - start + 2
    append(view[prev_end:2 * start])
    if length < 65:
        append(pair[data[start] - 97][length])
    else:
        append(bytes((data[start],)) + str(length).encode())
    append(view[2 * (start + length):])
    return b"".join(parts)


def encode_dense(data):
    out = bytearray()
    append = out.append
    extend = out.extend
    prev = 0
    n = 0
    for i in range(0, len(data), 512):
        block = data[i:i + 512]
        if block == block[:1] * len(block):
            c = block[0]
            if c == prev:
                n += len(block)
            else:
                if n:
                    append(prev)
                    if n < 10:
                        append(48 + n)
                    else:
                        extend(str(n).encode())
                prev = c
                n = len(block)
            continue
        for c in block:
            if c != prev:
                if n:
                    append(prev)
                    if n < 10:
                        append(48 + n)
                    else:
                        extend(str(n).encode())
                prev = c
                n = 1
            else:
                n += 1
    if n:
        append(prev)
        if n < 10:
            append(48 + n)
        else:
            extend(str(n).encode())
    return out


def main():
    name = listdir("/input")[0]
    with open("/input/" + name, "rb") as f:
        data = f.read().rstrip(b"\r\n")
    with open("/output/" + name[:-2] + "out", "wb") as f:
        if data:
            f.write(encode(data))


main()
