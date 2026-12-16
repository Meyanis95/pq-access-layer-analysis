"""Message signatures of a migrated account (open question Q-5): what one leanSPHINCS signature is good for.

    S1   a signature the wallet gives for a 32-byte value is also a transaction proof when that value is a signature hash
    S2   the proof of an included transaction, public on chain, is a valid message signature for that hash
    S3   an isValidSignature that reads a frame claim cannot be asked with eth_call
Uses the verifier and delegate of verified.py. Run after starting a chain (see README.md)."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verified import *
MAGIC = hx(SEL_1271 + bytes(28))
def ask(acct, h, blob):
    try: return rpc("eth_call", [{"to": acct.hex, "data": hx(SEL_1271 + h + w32(0x40) + w32(len(blob)) + blob + bytes(-len(blob) % 32))}, "latest"])
    except RuntimeError as e: return "error: " + str(e)
a = Account("msg"); a.fund(); migrate(a); to = Account("msg-to").addr; bal = lambda: int(rpc("eth_getBalance", [hx(to), "latest"]), 16)
seen = {}
def as_message(sh):   # the wallet is asked to sign 32 bytes "as a message"; it does not know they are a transaction's signature hash
    blob = PK + pq.sign(sh); seen.update(hash=sh, blob=blob, valid=ask(a, sh, blob)); return blob
before = bal(); rc, err = send(frame_tx(a, [pq_frame(KEY, PK), verify_frame(), F.frame(F.SENDER, 0, to, 30_000, 200_000, b"", 1)], [(0, as_message)])[0])
check("S1", "a signature given for a raw 32-byte value is accepted by isValidSignature and, used as a proof, sends the transaction whose hash it was",
      seen["valid"] == MAGIC and rc and statuses(rc) == [1] * 3 and bal() == before + 1, err or "message: %s, transaction: frames %s" % (seen["valid"][:10], statuses(rc)))
check("S2", "after inclusion, the transaction's proof still passes isValidSignature for its signature hash: every transaction publishes one message signature", ask(a, seen["hash"], seen["blob"]) == MAGIC)
h = F.keccak(b"\x19Ethereum Signed Message:\n32" + seen["hash"])
check("S2b", "the same proof is refused for the prefixed form of that hash, as personal_sign would build it", ask(a, h, seen["blob"]).startswith("error"))
# S3: the same delegate, but isValidSignature reads a claim of the frame transaction instead of verifying in code
CLAIM = SRC[:SRC.index("  isvalid:")] + "  isvalid:\n    POP 0x04 CALLDATALOAD 0x00 SLOAD 0x81a3 HASCLAIM ISZERO @fail JUMPI\n    0x1626ba7e 0xe0 SHL 0x00 MSTORE 0x20 0x00 RETURN\n"
D2, _ = deploy(asm(CLAIM)); b = Account("msg-claim"); b.fund()
rc, err = type4(b, SEL_MIGRATE + w32(D2) + PK + pq.sign(F.keccak(w32(CHAIN) + w32(b.addr)))); assert rc and code(b.hex) == "0xef0101" + D2.hex(), err
r = ask(b, F.keccak(b"login"), b""); check("S3", "a delegate whose isValidSignature reads a frame claim cannot answer eth_call: an app that verifies a login off chain gets an error", r.startswith("error"), r[:90])
print("\n%d of %d checks pass" % (sum(r[2] for r in RESULTS), len(RESULTS)))
json.dump([{"id": i, "check": w, "pass": ok, "detail": dd} for i, w, ok, dd in RESULTS], open(os.path.join(HERE, ".cache", "results-message-%d.json" % CHAIN), "w"), indent=1)
