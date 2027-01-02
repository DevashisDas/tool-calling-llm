# Multi-Tool Customer Support Triage Agent

A small customer support agent that reads support tickets, identifies the issue, and drafts a reply using information from Python tools.

I built this project to understand how an LLM can work with more than one tool. Instead of asking the model to guess everything, the application gives it access to functions for classifying tickets, checking order details, and checking refund eligibility.

The project uses mock ticket and order data. It is mainly a learning project for understanding tool calling and multi-turn conversations.

## How it works

1. The application reads a support ticket.
2. The model looks at the ticket and decides which tool it needs.
3. Python executes the requested function and sends the result back to the model.
4. The model can request another tool if it needs more information.
5. Once it has enough information, it drafts a short reply and suggests a ticket category.

The tool-calling loop can run for up to five rounds. This prevents the model from getting stuck in repeated tool calls.

The model only requests tools. The Python application executes the actual functions.

## Available tools

- `classify_ticket_category(text)` – identifies whether a ticket is about billing, shipping, a bug, or something else.
- `lookup_order_status(order_id)` – checks the available order information.
- `check_refund_eligibility(order_id)` – checks refund eligibility using the mock order data.

## Built with

- Python
- Groq API (Groq Python SDK)
- python-dotenv
- unittest

The tickets and order records are made-up data stored locally. They are not connected to a real customer support system.

## Project structure

```text
tool-calling-llm/
├── main.py            # agent and tool-calling loop
├── tools.py           # Python tool functions
├── order.py           # mock order data
├── tickets.json       # sample support tickets
├── test_tools.py      # unit tests
├── requirements.txt
├── README.md
└── .gitignore
```

## Getting started

Clone the repository and move into the project folder:

```bash
git clone https://github.com/DevashisDas/tool-calling-llm.git
cd tool-calling-llm
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project folder and add your Groq API key:

```env
GROQ_API_KEY=your_api_key_here
```

The `.env` file is included in `.gitignore`, so the API key should not be committed to GitHub.

## Running the agent

To ask about a single ticket or issue:

```bash
python main.py "My order A123 has not arrived. Can you check it?"
```

To process the sample tickets from `tickets.json`:

```bash
python main.py --all-tickets
```

The batch run prints the ticket category, tools used, and drafted reply. It also saves the results locally in `batch_results.json`.

## Running the tests

```bash
python -m unittest -v test_tools.py
```

The unit tests check the classification logic, order lookup, and refund eligibility functions. They do not require a Groq API call.

## A small safety check

An LLM can sometimes write things that are not supported by the available data, such as promising a refund or claiming that a support team has already taken action.

I added a basic response validation function to catch some known unsupported phrases before showing the reply. It is a simple rule-based check, not a complete solution to hallucinations.

## What I learned

The main thing I learned was that tool calling is not always a one-step process. A model may need information from one function and then request another function before it can answer.

I also learned why the application needs to control the tool execution loop, validate the model's output, and handle cases where the model keeps requesting tools.

There is still room to improve the project, especially the response validation and testing with a larger set of tickets.