[![](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/indra260/run-length-encoder-1220/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/indra260/run-length-encoder-1220/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

# Fastest Run-Length Encoder

Reads one line of lowercase letters from `/input/<id>.in` and writes its
run-length encoding (`aaabbc` -> `a3b2c1`) to `/output/<id>.out`, as fast as
pure Python 3.13 allows. The strategy adapts to the input: a single run is
answered by a C-speed equality check; inputs that are mostly one-letter
runs start from a slice-assigned letter+`1` interleaving and patch in the
few longer runs, which are located with a big-int XOR diff whose zero bytes
mark equal neighbours; denser inputs use a tight byte loop that skips whole
512-byte blocks of a single repeated letter.
