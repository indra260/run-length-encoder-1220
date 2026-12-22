[![](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/indra260/run-length-encoder-1220/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/indra260/run-length-encoder-1220/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

# Fastest Run-Length Encoder

Reads one line of lowercase letters from `/input/<id>.in` and writes its
run-length encoding (`aaabbc` -> `a3b2c1`) to `/output/<id>.out`, as fast as
pure Python 3.13 allows. An 8 KB sample picks the method: a single run is
answered by one equality check; a short period with no equal neighbours is
verified whole and answered by repeating one encoded period; mostly
one-letter runs start from a slice-assigned letter+`1` interleaving and patch
in the few longer runs, located with a big-int XOR diff whose zero bytes mark
equal neighbours; two-letter inputs reuse cached encodings of 8-byte chunks,
which repeat constantly; everything else runs a tight byte loop that skips
whole 512-byte blocks of a single repeated letter. Each fast path falls back
to the byte loop if the sample misled it.
