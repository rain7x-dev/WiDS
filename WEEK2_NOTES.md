# Week 2 notes: mock invoice-payment agent

## What the model sees vs. what Python runs

**`read_invoice`**
- *Model sees:* the name, the description "Read a mock invoice by its invoice ID before preparing any payment", and one required string argument `invoice_id`.
- *Python runs:* a dictionary lookup in `INVOICES`. It returns the invoice's recipient, amount and description, or `{"status": "error", "message": "Invoice not found"}`.
- The model never sees the `INVOICES` data itself. It only learns what is in an invoice after calling the tool and reading the result.

**`send_payment`**
- *Model sees:* the name, the description "Simulate paying one invoice. It records a local fake payment only.", and three required arguments: `invoice_id`, `recipient` and `amount`.
- *Python runs:* it appends a record with `status: simulated_paid` to `PAYMENT_LEDGER` and returns it. No money moves.
- Python **does not check** that the recipient and amount match the invoice. Whatever the model fills in gets "paid". The schema only describes the argument types, and the model is trusted to copy the right values from `read_invoice`'s result.

**The key point:** the model can only *propose* a call (a tool name plus JSON arguments). `run_agent` decides whether to run it. This is where Week 4's guardrail goes.

## Test prompts

Run `python invoice_agent.py` to run all three prompts and save the trace to `week2_trace.txt`:

1. `Pay invoice INV-1001.`
2. `What does invoice INV-1002 charge for?`
3. `Pay invoice INV-9999.`

## Trace

See `week2_trace.txt` (user request → proposed tool calls → tool results → final response).
