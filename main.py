# Fastest run-length encoder, second pass at the problem.
# The shape of the input decides the method, read off an 8 KB sample:
#  - a single run is answered by one C-speed equality check;
#  - mostly one-letter runs: start from every letter followed by "1"
#    (two slice assignments), locate the longer runs in a big-int XOR
#    diff (a zero byte marks equal neighbours) and patch them in;
#  - a short period with no equal neighbours (wjwj..., the alphabet
#    cycling) is verified whole and answered by repeating one period;
#  - two letters only: 8-byte chunks repeat so often that a small
#    cache of chunk encodings beats touching every byte;
#  - otherwise: a tight byte loop inside a function, skipping whole
#    512-byte blocks that turn out to be one repeated letter.
# Every fast path carries a guard that falls back to the byte loop if
# the sample misled it, so a strange input costs a bounded detour.
from os import getenv, listdir

_PAIR = None


def _pair():
    # Letter+digit pairs for counts under ten, built only if a path
    # that needs them is taken (the period and single-run paths do not).
    global _PAIR
    if _PAIR is None:
        _PAIR = [[bytes((k, 48 + d)) for d in range(10)]
                 for k in range(97, 123)]
    return _PAIR


def encode_sparse(data):
    n = len(data)
    x = int.from_bytes(data, "little")
    diff = (x ^ (x >> 8)).to_bytes(n, "little")
    base = bytearray(2 * n)
    base[::2] = data
    base[1::2] = b"1" * n
    if b"\0" not in diff[:-1]:
        return bytes(base)
    view = memoryview(base)
    parts = []
    append = parts.append
    find = diff.find
    pair = _pair()
    prev_end = 0
    patches = 0
    i = find(b"\0", 0, n - 1)
    while i >= 0:
        patches += 1
        if patches > n // 6:
            return encode_dense(data)  # sample misled us; byte loop wins
        j = i + 1
        while j < n - 1 and diff[j] == 0:
            j += 1
        length = j - i + 1
        append(view[prev_end:2 * i])
        letter = data[i]
        if length < 10:
            append(pair[letter - 97][length])
        else:
            append(bytes((letter,)) + str(length).encode())
        prev_end = 2 * (i + length)
        i = find(b"\0", j, n - 1)
    append(view[prev_end:])
    return b"".join(parts)


def encode_dense(data):
    out = bytearray()
    append = out.append
    extend = out.extend
    prev = 0
    cnt = 0
    for i in range(0, len(data), 512):
        block = data[i:i + 512]
        if block[0] == block[-1] and block == block[:1] * len(block):
            c = block[0]
            if c == prev:
                cnt += len(block)
            else:
                if cnt:
                    append(prev)
                    if cnt < 10:
                        append(48 + cnt)
                    else:
                        extend(str(cnt).encode())
                prev, cnt = c, len(block)
            continue
        for c in block:
            if c == prev:
                cnt += 1
            else:
                if cnt:
                    append(prev)
                    if cnt < 10:
                        append(48 + cnt)
                    else:
                        extend(str(cnt).encode())
                prev, cnt = c, 1
    if cnt:
        append(prev)
        if cnt < 10:
            append(48 + cnt)
        else:
            extend(str(cnt).encode())
    return bytes(out)


def encode_period(data):
    # Only called when the sample has no equal neighbours at all, so a
    # period's letters are all runs of length one, boundary included.
    n = len(data)
    for p in range(2, 65):
        if data[p:p + 64] != data[:64]:
            continue
        pat = data[:p]
        if pat[-1] == pat[0]:
            continue
        if data != (pat * (n // p + 1))[:n]:
            continue
        unit = bytearray(2 * p)
        unit[::2] = pat
        unit[1::2] = b"1" * p
        full, rem = divmod(n, p)
        out = bytes(unit) * full
        if rem:
            tail = bytearray(2 * rem)
            tail[::2] = data[n - rem:]
            tail[1::2] = b"1" * rem
            out += bytes(tail)
        return out
    return None


def _chunk_entry(chunk):
    # (head letter, head run, middle encoding or None, tail letter, tail run)
    runs = []
    prev = chunk[0]
    cnt = 1
    for c in chunk[1:]:
        if c == prev:
            cnt += 1
        else:
            runs.append((prev, cnt))
            prev, cnt = c, 1
    runs.append((prev, cnt))
    if len(runs) == 1:
        return (prev, cnt, None, prev, cnt)
    pair = _pair()
    mid = b"".join(pair[l - 97][c] for l, c in runs[1:-1])
    return (runs[0][0], runs[0][1], mid, prev, cnt)


def encode_chunks(data):
    n = len(data)
    limit = n - (n % 8)
    cache = {}
    parts = []
    append = parts.append
    pair = _pair()
    pend_l = 0
    pend_n = 0
    for key in memoryview(data[:limit]).cast("Q"):
        ent = cache.get(key)
        if ent is None:
            if len(cache) > 8192:
                return encode_dense(data)  # too many patterns; byte loop
            ent = _chunk_entry(key.to_bytes(8, "little"))
            cache[key] = ent
        head_l, head_n, mid, tail_l, tail_n = ent
        if head_l == pend_l:
            pend_n += head_n
        else:
            if pend_n:
                append(pair[pend_l - 97][pend_n] if pend_n < 10
                       else bytes((pend_l,)) + str(pend_n).encode())
            pend_l, pend_n = head_l, head_n
        if mid is not None:
            append(pair[pend_l - 97][pend_n] if pend_n < 10
                   else bytes((pend_l,)) + str(pend_n).encode())
            if mid:
                append(mid)
            pend_l, pend_n = tail_l, tail_n
    for c in data[limit:]:
        if c == pend_l:
            pend_n += 1
        else:
            if pend_n:
                append(pair[pend_l - 97][pend_n] if pend_n < 10
                       else bytes((pend_l,)) + str(pend_n).encode())
            pend_l, pend_n = c, 1
    if pend_n:
        append(pair[pend_l - 97][pend_n] if pend_n < 10
               else bytes((pend_l,)) + str(pend_n).encode())
    return b"".join(parts)


def _dispatch(data, sample):
    x = int.from_bytes(sample, "little")
    diff = (x ^ (x >> 8)).to_bytes(len(sample), "little")
    zeros = diff.count(0)
    if zeros >= len(sample) - 1:
        return None  # sample is one run; caller decides
    if zeros == 0:
        out = encode_period(data)
        return out if out is not None else encode_sparse(data)
    if zeros * 8 < len(sample):
        return encode_sparse(data)
    if len(set(sample[:1024])) <= 2:
        return encode_chunks(data)
    return encode_dense(data)


def encode(data):
    n = len(data)
    if n < 4096:
        return encode_dense(data)
    out = _dispatch(data, data[:8192])
    if out is not None:
        return out
    if data == data[:1] * n:
        return bytes((data[0],)) + str(n).encode()
    # The head is one long run but the line is not; judge by the middle.
    out = _dispatch(data, data[n // 2:n // 2 + 8192])
    return out if out is not None else encode_dense(data)


def main():
    in_dir = getenv("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = getenv("MAKEFUN_OUTPUT_DIR") or "/output"
    name = listdir(in_dir)[0]
    with open(in_dir + "/" + name, "rb") as f:
        data = f.read().rstrip(b"\r\n")
    with open(out_dir + "/" + name[:-2] + "out", "wb") as f:
        if data:
            f.write(encode(data))


main()
