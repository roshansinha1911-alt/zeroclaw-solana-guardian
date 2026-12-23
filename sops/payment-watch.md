# SOP: Payment Watch

Trigger: cron every 30 seconds while invoice unpaid, max 15 minutes.
Step 1: Run status check for reference key.
Step 2: If paid, notify owner with signature and stop.
Step 3: If refund requested, pause at human approval checkpoint.
Step 4: If timeout, mark invoice expired and notify owner.
