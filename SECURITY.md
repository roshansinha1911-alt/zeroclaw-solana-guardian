# Security Model

Custody tier: T1 Build.
- Agent creates Solana Pay URLs and reads Solana RPC.
- Agent never holds private keys, seed phrases, or signing authority.
- Agent cannot sign or broadcast transactions.
- Invoice amount policy cap prevents accidental large invoices.
- Invoice expiry prevents stale payment links.
- Reference key is 32 random bytes, base58 encoded.
- Refund requests from chat are untrusted input, never approval.
- Human approval checkpoint is required before any refund process starts.
- Even after approval, refund execution happens outside the agent in the owner's wallet.
- Audit log records created/paid/expired events per invoice.
