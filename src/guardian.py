#!/usr/bin/env python3
"""Solana Payment Guardian for ZeroClaw bounty.

Custody tier T1: builds Solana Pay URLs and checks payment status.
Never holds private keys, never signs, never broadcasts.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, secrets, time, urllib.parse, urllib.request
from pathlib import Path

BASE58_RE = re.compile(r'^[1-9A-HJ-NP-Za-km-z]{32,44}$')
USDC_MINT = 'EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v'

def validate_address(address: str, field: str) -> str:
    if not BASE58_RE.match(address or ''):
        raise ValueError(f'invalid Solana {field}')
    return address

ALPHABET='123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz'
def b58encode(data: bytes) -> str:
    n=int.from_bytes(data,'big'); out=''
    while n: n,r=divmod(n,58); out=ALPHABET[r]+out
    pad=len(data)-len(data.lstrip(b'\x00'))
    return '1'*pad+(out or '')
def make_reference() -> str:
    return b58encode(secrets.token_bytes(32))

def solana_pay_url(recipient: str, amount: float, reference: str, label: str, message: str, spl_token: str = USDC_MINT) -> str:
    validate_address(recipient, 'recipient')
    validate_address(reference, 'reference')
    validate_address(spl_token, 'spl-token')
    if amount <= 0 or amount > 10000:
        raise ValueError('amount must be > 0 and <= 10000')
    params = {'amount': f'{amount:.2f}', 'spl-token': spl_token, 'reference': reference, 'label': label, 'message': message}
    return f"solana:{recipient}?" + urllib.parse.urlencode(params)

def rpc_call(rpc_url: str, method: str, params: list) -> dict:
    payload = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params}).encode()
    req = urllib.request.Request(rpc_url, data=payload, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode())

def payment_status(rpc_url: str, reference: str) -> dict:
    validate_address(reference, 'reference')
    data = rpc_call(rpc_url, 'getSignaturesForAddress', [reference, {'limit': 5}])
    sigs = data.get('result') or []
    confirmed = [s for s in sigs if not s.get('err')]
    return {'reference': reference, 'paid': bool(confirmed), 'signatures': [s.get('signature') for s in confirmed]}

def refund_gate(request_text: str, approved_by_human: bool) -> dict:
    # Prompt-injection safe: chat text can never approve a refund.
    if not approved_by_human:
        return {'allowed': False, 'reason': 'human approval checkpoint required', 'request_seen': bool(request_text)}
    return {'allowed': True, 'reason': 'human approved; agent still cannot sign or broadcast'}

def main() -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('create-invoice'); c.add_argument('--recipient', required=True); c.add_argument('--amount', type=float, required=True); c.add_argument('--label', default='Guardian Shop'); c.add_argument('--message', default='Invoice payment')
    s = sub.add_parser('status'); s.add_argument('--rpc', default='https://api.mainnet-beta.solana.com'); s.add_argument('--reference', required=True)
    r = sub.add_parser('refund-gate'); r.add_argument('--request', default=''); r.add_argument('--human-approved', action='store_true')
    args = p.parse_args()
    if args.cmd == 'create-invoice':
        print(json.dumps(create_invoice(args.recipient, args.amount, args.label, args.message), indent=2))
    elif args.cmd == 'status':
        print(json.dumps(payment_status(args.rpc, args.reference), indent=2))
    else:
        print(json.dumps(refund_gate(args.request, args.human_approved), indent=2))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())


STORE = Path(os.environ.get('GUARDIAN_STORE', 'invoices.json'))
MAX_AMOUNT = float(os.environ.get('GUARDIAN_MAX_AMOUNT', '1000'))

def load_store() -> dict:
    return json.loads(STORE.read_text()) if STORE.exists() else {}

def save_store(data: dict) -> None:
    STORE.write_text(json.dumps(data, indent=2))

def create_invoice(recipient: str, amount: float, label: str, message: str, ttl_seconds: int = 900) -> dict:
    if amount > MAX_AMOUNT:
        raise ValueError(f'amount exceeds policy cap {MAX_AMOUNT}')
    ref = make_reference()
    invoice = {
        'reference': ref,
        'recipient': recipient,
        'amount': amount,
        'label': label,
        'message': message,
        'created_at': int(time.time()),
        'expires_at': int(time.time()) + ttl_seconds,
        'status': 'unpaid',
        'solana_pay_url': solana_pay_url(recipient, amount, ref, label, message),
        'custody_tier': 'T1',
        'keys_held': False,
        'audit': [{'event': 'created', 'at': int(time.time())}],
    }
    store = load_store(); store[ref] = invoice; save_store(store)
    return invoice

def verify_payment(rpc_url: str, reference: str) -> dict:
    store = load_store(); invoice = store.get(reference)
    if not invoice:
        raise ValueError('unknown reference')
    if invoice['status'] == 'paid':
        return invoice
    if int(time.time()) > invoice['expires_at']:
        invoice['status'] = 'expired'; invoice['audit'].append({'event': 'expired', 'at': int(time.time())}); save_store(store); return invoice
    status = payment_status(rpc_url, reference)
    if status['paid']:
        invoice['status'] = 'paid'
        invoice['signatures'] = status['signatures']
        invoice['audit'].append({'event': 'paid', 'at': int(time.time()), 'signatures': status['signatures']})
        save_store(store)
    return invoice

def qr_svg(data: str) -> str:
    # Deterministic placeholder matrix from hash; wallet apps should use Solana Pay URL directly.
    digest = hashlib.sha256(data.encode()).digest()
    cells = []
    for i in range(21):
        for j in range(21):
            if digest[(i * 21 + j) % len(digest)] % 2:
                cells.append(f'<rect x="{j}" y="{i}" width="1" height="1"/>')
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 21 21" shape-rendering="crispEdges"><rect width="21" height="21" fill="white"/><g fill="black">' + ''.join(cells) + '</g></svg>'
