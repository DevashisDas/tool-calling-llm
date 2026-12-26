
import os
import sys
import json

from dotenv import load_dotenv
from groq import Groq

from tools import lookup_order_status


# 1. Load environment variables
load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")


# 2. Initialize Groq client
client = Groq(api_key=api_key)

MODEL = "openai/gpt-oss-120b"


# 3. Define the tool schema
tools = [
    {
        "type": "function",
        "function": {
            "name": "lookup_order_status",
            "description": (
                "Look up the status and details of a customer "
                "order using its order ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": (
                            "The customer's order ID, "
                            "for example A123."
                        )
                    }
                },
                "required": ["order_id"]
            }
        }
    }
]


# 4. Map available functions
available_functions = {
    "lookup_order_status": lookup_order_status
}


# 5. Get user input
user_query = " ".join(sys.argv[1:]).strip()

if not user_query:
    user_query = input("You: ").strip()

if not user_query:
    raise ValueError("Please enter a question.")


# 6. Create conversation messages
messages = [
    {
        "role": "system",
        "content": (
            "You are a helpful customer support assistant. "
            "Use lookup_order_status whenever a customer asks "
            "about an order. Never invent order information. "
            "Only report details supported by tool results. "
            "If an order is not found, clearly say so. "
            "For unrelated general questions, answer normally."
        )
    },
    {
        "role": "user",
        "content": user_query
    }
]


# 7. Send the first request to the LLM
print("\n========== FIRST LLM REQUEST ==========")

response = client.chat.completions.create(
    model=MODEL,
    messages=messages,
    tools=tools,
    tool_choice="auto"
)

response_message = response.choices[0].message

print("Finish reason:", response.choices[0].finish_reason)


# 8. Check whether the LLM requested a tool
if response_message.tool_calls:

    print("\nTool requested!")

    # Add the assistant's tool-call message to history
    messages.append(
        response_message.model_dump(exclude_none=True)
    )

    # 9. Execute each requested tool
    for tool_call in response_message.tool_calls:

        function_name = tool_call.function.name
        tool_call_id = tool_call.id

        function_args = {}
        tool_result = None

        try:
            # Parse JSON arguments
            function_args = json.loads(
                tool_call.function.arguments
            )

            if not isinstance(function_args, dict):
                raise ValueError(
                    "Tool arguments must be a JSON object."
                )

            # Find the requested Python function
            function_to_call = available_functions.get(
                function_name
            )

            if function_to_call is None:

                tool_result = {
                    "success": False,
                    "error": "Unknown function requested."
                }

            else:
                # Execute the Python function
                tool_result = function_to_call(
                    **function_args
                )

        except (json.JSONDecodeError, TypeError, ValueError) as error:

            tool_result = {
                "success": False,
                "error": f"Invalid tool arguments: {str(error)}"
            }

        # Display tool execution details
        print("\n========== TOOL EXECUTION ==========")
        print("Function:", function_name)
        print("Arguments:", function_args)
        print("Result:", tool_result)

        # 10. Send tool result back to the conversation
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call_id,
                "content": json.dumps(tool_result)
            }
        )

    # 11. Ask the LLM to generate the final answer
    final_response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
        tool_choice="none"
    )

    final_answer = final_response.choices[0].message.content

    print("\n========== FINAL ANSWER ==========")
    print(final_answer)


# 12. Handle normal responses without tool calls
else:

    print("\nNo tool call was requested.")

    print("\n========== LLM RESPONSE ==========")
    print(response_message.content)
