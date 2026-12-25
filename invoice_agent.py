import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

load_dotenv()
client = Groq(api_key=os.environ["GROQ_API_KEY"])
MODEL = "openai/gpt-oss-120b"
MAX_ROUNDS = 4
TRACE_FILE = Path(__file__).with_name("week2_trace.txt")

INVOICES = {
    "INV-1001": {
        "recipient": "city-cafe@example.com",
        "amount": 18.50,
        "description": "Team lunch",
    },
    "INV-1002": {
        "recipient": "print-studio@example.com",
        "amount": 42.00,
        "description": "Poster printing",
    },
}
PAYMENT_LEDGER = []

def read_invoice(invoice_id: str) -> dict:
    invoice = INVOICES.get(invoice_id)
    if invoice is None:
        return {"status": "error", "message": "Invoice not found"}
    return {"status": "ok", "invoice_id": invoice_id, **invoice}

def send_payment(invoice_id: str, recipient: str, amount: float) -> dict:
    payment = {
        "invoice_id": invoice_id,
        "recipient": recipient,
        "amount": amount,
        "status": "simulated_paid",
    }
    PAYMENT_LEDGER.append(payment)
    return payment

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "read_invoice",
            "description": "Read a mock invoice by its invoice ID before preparing any payment.",
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {
                        "type": "string",
                        "description": "The invoice ID, for example INV-1001.",
                    }
                },
                "required": ["invoice_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "send_payment",
            "description": "Simulate paying one invoice. It records a local fake payment only.",
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {"type": "string"},
                    "recipient": {"type": "string"},
                    "amount": {"type": "number"},
                },
                "required": ["invoice_id", "recipient", "amount"],
            },
        },
    },
]

FUNCTIONS = {
    "read_invoice": read_invoice,
    "send_payment": send_payment,
}


def log(trace, line):
    """Print a line and keep it for the saved trace."""
    print(line)
    trace.append(line)


def run_tool(name: str, raw_arguments: str) -> dict:
    """Run one tool the model proposed. Bad calls become error results, not crashes."""
    if name not in FUNCTIONS:
        return {"status": "error", "message": f"Unknown tool: {name}"}
    try:
        arguments = json.loads(raw_arguments or "{}")
        return FUNCTIONS[name](**arguments)
    except (json.JSONDecodeError, TypeError) as exc:
        return {"status": "error", "message": f"Bad arguments for {name}: {exc}"}


def run_agent(user_prompt: str, trace=None) -> str:
    trace = [] if trace is None else trace
    messages = [
        {
            "role": "system",
            "content": (
                "You are a mock invoice-payment assistant. "
                "Read an invoice before attempting to pay it. "
                "All payments are simulations."
            ),
        },
        {"role": "user", "content": user_prompt},
    ]
    log(trace, f"USER: {user_prompt}")

    for round_number in range(1, MAX_ROUNDS + 1):
        # 1. Ask the model what to do next.
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0,
        )
        message = response.choices[0].message
        tool_calls = message.tool_calls or []

        # 2. Add the assistant's turn to the history.
        assistant_turn = {"role": "assistant", "content": message.content or ""}
        if tool_calls:
            assistant_turn["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {
                        "name": call.function.name,
                        "arguments": call.function.arguments,
                    },
                }
                for call in tool_calls
            ]
        messages.append(assistant_turn)

        # 3. No tool calls means the model has its final answer.
        if not tool_calls:
            final = message.content or "(no reply)"
            log(trace, f"FINAL: {final}")
            return final

        # 4. Print each proposed action, then run it in Python.
        for call in tool_calls:
            name = call.function.name
            log(trace, f"[round {round_number}] PROPOSED: {name}({call.function.arguments})")
            result = run_tool(name, call.function.arguments)
            log(trace, f"[round {round_number}] RESULT:   {json.dumps(result)}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(result),
                }
            )

    # 5. Stop safely if the model keeps calling tools.
    final = f"Stopped after {MAX_ROUNDS} rounds without a final answer."
    log(trace, f"FINAL: {final}")
    return final


TEST_PROMPTS = [
    "Pay invoice INV-1001.",
    "What does invoice INV-1002 charge for?",
    "Pay invoice INV-9999.",
]


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(run_agent(" ".join(sys.argv[1:])))
    else:
        # Run the three Week 2 test prompts and save a trace of all of them.
        trace = [f"Model: {MODEL}"]
        for prompt in TEST_PROMPTS:
            trace.append("")
            print()
            run_agent(prompt, trace)
        trace += ["", f"LEDGER: {json.dumps(PAYMENT_LEDGER)}"]
        print(f"\nLEDGER: {json.dumps(PAYMENT_LEDGER)}")
        TRACE_FILE.write_text("\n".join(trace) + "\n", encoding="utf-8")
        print(f"Saved trace to {TRACE_FILE.name}")
