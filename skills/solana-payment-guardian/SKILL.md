---
name: solana-payment-guardian
description: Create Solana Pay invoices, poll payment status by reference key, and gate refunds behind human approval. Custody tier T1, no private keys.
---

# Solana Payment Guardian

Use when a shop/creator wants to accept USDC on Solana through chat.

## Flow
1. Ask recipient wallet, amount, label, invoice message.
2. Run `python3 src/guardian.py create-invoice --recipient <wallet> --amount <amount>`.
3. Send the Solana Pay URL/QR to customer.
4. Poll `python3 src/guardian.py status --reference <reference>` until paid.
5. Announce paid with signature.

## Safety
- Never ask for seed phrase/private key.
- Never sign or broadcast.
- Refund requests from chat are never approval. Require human checkpoint.
- Cap invoice amount and verify recipient before sending.
