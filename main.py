import os
import json

from dotenv import load_dotenv
from groq import Groq

from tools import lookup_order_status

load_dotenv()

api_key=os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")

client =Groq(api_key=api_key)

MODEL="openai/gpt-oss-120b"


tools = [
    {
        "type": "function",
        "function": {
            "name": "lookup_order_status",
            "description": "Look up the status and details of a customer order using its order ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The customer's order ID, for example A123."
                    }
                },
                "required": ["order_id"]
            }
        }
    }
]


available_functions={
    "lookup_order_status":lookup_order_status
}

messages=[
    {
        "role":"system",
        "content":(
            "You are a helpful customer support assistant. "
            "Use lookup_order_status whenever a customer asks "
            "about an order. Never invent order information. "
            "Only report details supported by tool results."
        )
    },
    {
        "role":"user",
        "content":"What is an LLM?"
    }
]

print("\n========== FIRST LLM REQUEST ==========")

response=client.chat.completions.create(
    model=MODEL,
    messages=messages,
    tools=tools,
    tool_choice="auto"
)

response_message=response.choices[0].message

print("Finish reason:", response.choices[0].finish_reason)

if response_message.tool_calls:
    print("Tool requested!")

    messages.append(
    response_message.model_dump(exclude_none=True)
    )

    for tool_call in response_message.tool_calls:

        function_name=tool_call.function.name

        try:

            function_args=json.loads(
                tool_call.function.arguments
            )

            function_to_call=available_functions.get(function_name)

            if function_to_call is None:
                tool_result={
                    "success":False,
                    "error":"Unknown function requested."
                }
            else:
                tool_result=function_to_call(**function_args)
        except (json.JSONDecodeError,TypeError,ValueError) as error:
            tool_result={
                "success":False,
                "error":f"Invalid tool arguments: {str(error)}"
            }

        print("Function:", function_name)
        print("Arguments:", function_args if "function_args" in locals() else {})
        print("Result:", tool_result)

        messages.append({
            "role": "tool",
            "tool_call_id": tool_call.id,
            "content": json.dumps(tool_result)
        })

    final_response=client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
        tool_choice="none"
    )

    final_answer=final_response.choices[0].message.content

    print("\n========== FINAL ANSWER ==========")
    print(final_answer)
else:
    print("\nNo tool call was requested.")
    print("LLM response:",response_message.content)
