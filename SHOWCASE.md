# Showcase Draft — Solana Payment Guardian

What it does: A ZeroClaw agent creates Solana Pay USDC invoices in chat, watches the reference key via Solana RPC, announces payment with signature, and gates refunds behind human approval.

Who it's for: Small shops, creators and freelancers who want USDC payment confirmation without giving an AI agent a hot wallet.

ZeroClaw features: Skill, SOP cron polling, human approval checkpoint, memory for recipient/thresholds, chat channel.

Custody tier: T1. No private keys held. Agent builds Solana Pay URLs and reads RPC only. It cannot sign or broadcast.

Threat model: Prompt injection refund attempt fails closed. Customer text is never approval. Refund execution stays outside agent after human approval.

Reproduce:
1. Clone repo
2. Run invoice command from README
3. Pay QR/URL from any Solana wallet
4. Run status command with reference
5. Try refund injection; gate blocks it

Video script (under 3 min):
- Phone chat: "charge table 4, 25 USDC"
- Agent returns Solana Pay URL/QR
- Wallet pays
- Terminal status shows paid signature
- Customer tries refund injection
- Agent blocks, asks human approval
