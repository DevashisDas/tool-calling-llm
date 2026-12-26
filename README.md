# Order Status Assistant (LLM Tool Calling)

Ask "Where is my order A123?" and get an answer based on actual order data, not a guess.

An LLM doesn't know anything about your orders. In this project, it can ask a Python function to look them up, and then explain the result in plain English. I built it to understand how tool calling works under the hood, without using an agent framework.

## How it works

1. You ask a question about an order.
2. The model sees that it needs order data and requests the `lookup_order_status` tool.
3. My Python code checks the request and runs the function.
4. The result goes back to the model, along with the conversation so far.
5. The model writes the final answer using that result.

The important part: the model never runs any code. It only asks. The application decides what actually gets executed.

## Built with

- Python
- Groq API (Groq Python SDK)
- python-dotenv
- unittest

The order data is a small, made-up dictionary that stands in for a database.

## Project structure

```text
tool-calling-llm/
├── main.py            # the tool-calling loop
├── tools.py           # lookup function and tool schema
├── orders.py          # mock order data
├── test_tools.py      # tests
├── requirements.txt
├── README.md
└── .gitignore
```

## Getting started

Install the dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project folder and add your Groq API key:

```env
GROQ_API_KEY=your_api_key_here
```

The `.env` file is listed in `.gitignore`. Please don't commit your key.

Then run it:

```bash
python main.py "What is the status of order A123?"
```

## Example

**You ask:** What is the status of order A123?

**The tool returns:** Laptop, Shipped, delivery date 2026-12-25

**The assistant replies** with something like:
> Your laptop (order A123) has been shipped. The listed delivery date is 25 December 2026.

## Running the tests

```bash
python -m unittest -v test_tools.py
```

The tests use a fake client, so you don't need an API key to run them.

## What I learned

Tool calling is a conversation between the model and your code. The model picks the tool and the arguments, your code does the work, and the model turns the result into an answer. Because the model's request can be wrong, it's worth validating it before running anything.