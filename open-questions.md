# Open questions

One point no source settles, with who or what will settle it.

| Id | Title | Status |
|---|---|---|
| [Q-1](#Q-1) | Is 0xA7 the final opcode, and is EIP-7851 confirmed for the fork? | open |
| [Q-2](#Q-2) | What are the final signature hash and transaction hash? | open |
| [Q-3](#Q-3) | How is a leanSPHINCS key derived from an existing seed? | open |
| [Q-4](#Q-4) | How does a hardware signer support leanSPHINCS? | open |
| [Q-5](#Q-5) | How does a migrated account sign messages for apps? | open |
| [Q-6](#Q-6) | When should a wallet vouch? | open |
| [Q-7](#Q-7) | Does the public mempool accept a sender whose code is a delegation? | open |
| [Q-8](#Q-8) | Are the leanSPHINCS parameters final? | open |
| [Q-9](#Q-9) | Which delegates will SETSELFDELEGATE refuse? | open |
| [Q-10](#Q-10) | When can an account migrate on other chains? | open |
| [Q-11](#Q-11) | Should a secp256k1 claim of a migrated account still hold? | open |
| [Q-12](#Q-12) | Will the ecrecover price be lowered? | open |
| [Q-13](#Q-13) | In variant A, how does the delegate get its first key? | open |
| [Q-14](#Q-14) | Who submits a migrated account's transactions on a chain without frame transactions? | open |

### <a id="Q-1"></a>Q-1 Is 0xA7 the final opcode, and is EIP-7851 confirmed for the fork?

`status: open`

- **Settled by:** ACDE #251, 2026-12-17 (ethereum/pm#2336)
- **Affects:** [W-7.1](requirements.md#W-7.1)

**Question**

The devnet spec lists the SETSELFDELEGATE opcode number as provisional and the reversal of the EIP's earlier decline as still to be ratified.

**Why it matters**

A delegate compiled with the provisional opcode has to be redeployed if the number changes.

### <a id="Q-2"></a>Q-2 What are the final signature hash and transaction hash?

`status: open`

- **Settled by:** ethereum/EIPs#12845 (SSZ, moved to hegota-devnet-1) and #12882 (hash without proofs)
- **Affects:** [T-6.2](requirements.md#T-6.2), [T-6.3](requirements.md#T-6.3)

**Question**

Both hashes are RLP-based on hegota-devnet-0. One open pull request moves them to SSZ, another makes the transaction hash independent of the proofs.

**Why it matters**

Every signer, library and hardware device computes the signature hash. Custodians and explorers need a transaction hash that does not change between submission and inclusion.

### <a id="Q-3"></a>Q-3 How is a leanSPHINCS key derived from an existing seed?

`status: open`

- **Settled by:** no proposal found
- **Affects:** [W-4.3](requirements.md#W-4.3)

**Question**

Is there to be a standard derivation from a BIP-39 mnemonic or a BIP-32 seed to the 32-byte leanSPHINCS secret seed?

**Why it matters**

Without one, each wallet derives differently and a user cannot restore the account in another wallet.

### <a id="Q-4"></a>Q-4 How does a hardware signer support leanSPHINCS?

`status: open`

- **Settled by:** hardware vendors; no public specification found
- **Affects:** [H-4.1](requirements.md#H-4.1)

**Question**

What are the signing time and memory needs on current secure elements, how is the signature count kept, and what does the device display for a frame transaction?

**Why it matters**

Hardware support decides whether users of hardware wallets can migrate at all.

### <a id="Q-5"></a>Q-5 How does a migrated account sign messages for apps?

`status: open`

- **Settled by:** no EIP covers it; ERC-1271 is the existing interface
- **Affects:** [C-5.6](requirements.md#C-5.6), [W-8.1](requirements.md#W-8.1)

**Question**

What does `isValidSignature` verify for a post-quantum account: a leanSPHINCS signature checked in EVM code (up to 82,952 gas), a claim from a proof frame of the same transaction, or something else? And what do `personal_sign` and typed-data requests return?

**Why it matters**

Logins, orders and permits all rest on message signatures. Two wallets that answer differently split app support.

What our runs add (results, S1 to S3 and K5): a signature verified in contract code works and costs about 390,000 gas per check; the same signature is a valid transaction proof if the signed value is a signature hash, so messages must be wrapped; a delegate that reads a frame claim cannot be asked by `eth_call`; and the reference account of pq-contracts has no `isValidSignature` at all.

### <a id="Q-6"></a>Q-6 When should a wallet vouch?

`status: open`

- **Settled by:** wallet teams; EIP-8151 defines the mechanism only
- **Affects:** [C-5.8](requirements.md#C-5.8), [W-8.1](requirements.md#W-8.1)

**Question**

Vouching lets a migrated account make one ECDSA signature count for one `ecRecover` call. Which authorization should a delegate require before vouching, and for which contracts is it worth it?

**Why it matters**

It is the only way a migrated account can still use an immutable contract that checks `ecrecover`. It also re-opens a path that rests on the wallet's own check.

### <a id="Q-7"></a>Q-7 Does the public mempool accept a sender whose code is a delegation?

`status: open`

- **Settled by:** EIP-8141 Mempool text; client implementations
- **Affects:** [C-5.4](requirements.md#C-5.4)

**Question**

The trace rules reject a call to an address that uses an EIP-7702 delegation, and EIP-7851 says pools should treat a `0xef0101` account as having mutable code. The `VERIFY` frame of a migrated account targets exactly such an account. The Policy Summary allows a dependency on the sender's code. Do clients relay these transactions?

On 2026-12-16 a local go-ethereum node accepted them and refused seven transactions that each broke one trace rule, while hegota-devnet-0 included six of those seven ([O-12](observations.md#O-12)). On 2026-12-14 the transactions of migrated accounts were relayed and included on hegota-devnet-0. That answers the question for that network on that day; it does not show what each client's pool does.

**Why it matters**

If they did not, no migrated account could use the public mempool. We read the text as allowing it, and have not confirmed it on a node.

### <a id="Q-8"></a>Q-8 Are the leanSPHINCS parameters final?

`status: open`

- **Settled by:** the audit of ethereum/lean-sphincs
- **Affects:** [W-4.1](requirements.md#W-4.1)

**Question**

The repository says the scheme is under audit and may change for security reasons. EIP-8141 pins it at commit e03316df.

**Why it matters**

Key, signature and proof sizes are baked into signers, hardware and the signature hash.

### <a id="Q-9"></a>Q-9 Which delegates will SETSELFDELEGATE refuse?

`status: open`

- **Settled by:** ethereum/EIPs#12880 (open); #12858 was closed
- **Affects:** [W-7.1](requirements.md#W-7.1)

**Question**

Today the instruction accepts any non-zero address. An open pull request makes it refuse precompiles and delegates created in the same transaction.

**Why it matters**

It moves part of W-5.1 from the wallet into the protocol.

### <a id="Q-10"></a>Q-10 When can an account migrate on other chains?

`status: open`

- **Settled by:** each L2 and chain
- **Affects:** [W-9.1](requirements.md#W-9.1), [W-9.3](requirements.md#W-9.3)

**Question**

Which rollups and chains will adopt EIP-8141, EIP-7851 and EIP-8151, and when?

**Why it matters**

Until a chain does, the same address there stays under the ECDSA key.

### <a id="Q-11"></a>Q-11 Should a secp256k1 claim of a migrated account still hold?

`status: open`

- **Settled by:** ethereum/EIPs#12505 (open)
- **Affects:** [C-5.5](requirements.md#C-5.5)

**Question**

As specified, `HASCLAIM` ignores the signer's code, so a claim at `SECP256K1_VERIFIER` holds for an ECDSA-disabled account. An open pull request checks the signer's key authority.

**Why it matters**

It decides whether C-5.5 and W-2.2 remain the wallet's job.

### <a id="Q-12"></a>Q-12 Will the ecrecover price be lowered?

`status: open`

- **Settled by:** ethereum/EIPs#12854 (open, draft)
- **Affects:** [A-8.2](requirements.md#A-8.2)

**Question**

A pull request lowers the base cost so that callers forwarding a fixed 3,000 gas keep working when the signer is warm.

**Why it matters**

It decides how many deployed contracts break on activation day.

### <a id="Q-13"></a>Q-13 In variant A, how does the delegate get its first key?

`status: open`

- **Settled by:** wallet teams; no EIP specifies it
- **Affects:** [C-5.2](requirements.md#C-5.2)

**Question**

In variant A the delegation is installed by an EIP-7702 transaction, where `HASCLAIM` is not available, so the delegate cannot test a claim for the new key there. The key has to be stored by a later frame transaction, sent while the delegate holds no key yet. What authorizes that transaction: a secp256k1 claim for the account itself, accepted only until a key is stored? Something else?

What we ran on 2026-12-14: a test delegate that accepts the account's own secp256k1 claim while it holds no key. It works, and it stops accepting the old key once a key is stored. Its cost is in O-7.

**Why it matters**

It is the one moment where the delegate has to accept the old key, and it must stop accepting it afterwards (C-5.5). Each wallet will otherwise invent its own bootstrap, and a mistake there either locks the account or leaves the old key in control.

### <a id="Q-14"></a>Q-14 Who submits a migrated account's transactions on a chain without frame transactions?

`status: open`

- **Settled by:** each L2 and chain; wallet teams
- **Affects:** [C-9.1](requirements.md#C-9.1)

**Question**

Once the key is retired under EIP-7851, the account cannot sign a transaction of any existing type. On a chain without EIP-8141, something else has to carry its calls: a relayer calling the account, or an ERC-4337 bundler. Which one, and who pays?

**Why it matters**

Without an answer a wallet cannot offer the migration on that chain: the account would be retired and unable to act on its own.
