"""leanSPHINCS for the local runs: the reference signer of ethereum/lean-sphincs (commit e03316df, the one EIP-8141 pins),
with a key and signature cache. The signer is pure Python: about two minutes to generate a key, 20 seconds per signature.
Set LEAN_SPHINCS to a checkout of the repository, or clone it into localnet/.cache/lean-sphincs."""
import os, pickle, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
sys.path.insert(0, os.path.join(os.environ.get("LEAN_SPHINCS", os.path.join(CACHE, "lean-sphincs")), "evm"))
import sphincs
KEYFILE, SIGFILE = os.path.join(CACHE, "pq-key.pickle"), os.path.join(CACHE, "pq-sigs.pickle")
def key():
    if not os.path.exists(KEYFILE):
        t = time.time(); pk, sk = sphincs.keygen(bytes(range(1, 33)), sphincs.STANDARD)
        pickle.dump((pk, sk), open(KEYFILE, "wb")); print("keygen %.0fs" % (time.time() - t), file=sys.stderr)
    return pickle.load(open(KEYFILE, "rb"))
def sign(msg32):
    sigs = pickle.load(open(SIGFILE, "rb")) if os.path.exists(SIGFILE) else {}
    if msg32 not in sigs:
        pk, sk = key(); t = time.time()
        sigs[msg32] = sphincs.sign(sk, msg32 + bytes(4))
        assert sphincs.verify(pk, msg32 + bytes(4), sigs[msg32])
        pickle.dump(sigs, open(SIGFILE, "wb")); print("sign %.0fs" % (time.time() - t), file=sys.stderr)
    return sigs[msg32]
if __name__ == "__main__":
    pk, _ = key(); print("pk", pk.hex(), len(pk)); s = sign(bytes(32)); print("sig bytes", len(s))
