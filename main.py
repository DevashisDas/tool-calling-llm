
import os
import sys
import json
import re

from dotenv import load_dotenv
from groq import Groq, RateLimitError

from tools import (
    lookup_order_status,
    classify_ticket_category,
    check_refund_eligibility
)


# ==========================================
# 1. CONFIGURATION
# ==========================================

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("GROQ_API_KEY not found in .env file")

client = Groq(api_key=api_key)

MODEL = "openai/gpt-oss-120b"
MAX_TOOL_ROUNDS = 5


# ==========================================
# 2. TOOL SCHEMAS
# ==========================================

tool_schemas = [
    {
        "type": "function",
        "function": {
            "name": "lookup_order_status",
            "description": (
                "Look up customer order status using order ID. "
                "Use only when actual order status is relevant."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"}
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "classify_ticket_category",
            "description": (
                "Classify a support ticket into billing, shipping, "
                "bug, or other. Always use this tool."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"}
                },
                "required": ["text"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "check_refund_eligibility",
            "description": (
                "Check whether an order is eligible for a new refund "
                "request under the mock 30-day policy. "
                "This does not check an already-issued refund's status."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string"}
                },
                "required": ["order_id"]
            }
        }
    }
]


# ==========================================
# 3. AVAILABLE FUNCTIONS
# ==========================================

available_functions = {
    "lookup_order_status": lookup_order_status,
    "classify_ticket_category": classify_ticket_category,
    "check_refund_eligibility": check_refund_eligibility
}


# ==========================================
# 4. RESPONSE VALIDATION
# ==========================================

def validate_reply(reply: str) -> str:

    if not isinstance(reply, str) or not reply.strip():
        return (
            "Thank you for reaching out. "
            "We could not generate a verified response. "
            "Please contact the appropriate support team."
        )

    reply_lower = reply.lower()

    warranty_claims = [
        "12 months",
        "12 month",
        "one year",
        "two years",
        "manufacturing defects",
        "accidental damage",
        "normal wear and tear"
    ]

    support_hour_claims = [
        "monday through friday",
        "monday to friday",
        "9:00 am",
        "9 am",
        "5:00 pm",
        "5 pm",
        "business hours",
        "support hours"
    ]

    unsupported_actions = [
        "forwarded your request",
        "forwarded your inquiry",
        "flagged this issue",
        "logged this issue",
        "logged this as",
        "our technical team will investigate",
        "technical team has been alerted",
        "finance team will review",
        "refunds team",
        "we'll investigate",
        "we will investigate",
        "open an investigation",
        "carrier investigation",
        "begin processing your refund",
        "start processing your refund",
        "confirmation email shortly",
        "we'll keep you updated",
        "we will keep you updated"
    ]

    has_placeholder = bool(
        re.search(r"\[[^\]]+\]", reply)
    )

    has_unsupported_warranty = (
        "warranty" in reply_lower
        and any(
            claim in reply_lower
            for claim in warranty_claims
        )
    )

    has_unsupported_support_hours = (
        any(
            phrase in reply_lower
            for phrase in [
                "support",
                "customer service",
                "customer support"
            ]
        )
        and any(
            claim in reply_lower
            for claim in support_hour_claims
        )
    )

    has_unsupported_action = any(
        claim in reply_lower
        for claim in unsupported_actions
    )

    if (
        has_placeholder
        or has_unsupported_warranty
        or has_unsupported_support_hours
        or has_unsupported_action
    ):
        return (
            "Thank you for reaching out. "
            "Our current system does not contain enough "
            "verified information to confirm this request. "
            "Please contact the appropriate support team "
            "for accurate information."
        )

    # Keep delivery dates neutral and grammatically correct.
    reply = re.sub(
        r"\bis scheduled for delivery on\b",
        "has a recorded delivery date of",
        reply,
        flags=re.IGNORECASE
    )

    return reply


# ==========================================
# 5. SYSTEM PROMPT
# ==========================================

SYSTEM_PROMPT = (
    "You are a customer support triage agent. "

    "Always classify the ticket using "
    "classify_ticket_category. "

    "TOOL USAGE RULES: "

    "Use lookup_order_status only when actual order status "
    "is relevant. "

    "Use check_refund_eligibility only when the customer "
    "asks whether a new refund request is eligible. "

    "Do NOT use check_refund_eligibility to check an already "
    "processed refund, refund transaction, or bank transfer "
    "status. No available tool can check actual refund status. "

    "Do NOT claim that a refund, cancellation, investigation, "
    "escalation, or notification has been completed. "
    "No available tool performs these actions. "

    "STRICT FACTUAL ACCURACY: "

    "Use only information present in the ticket or returned "
    "by available tools. "

    "Never invent warranty duration, support hours, company "
    "policies, delivery promises, processing times, or team actions. "

    "Treat order dates as dates recorded in the system. "
    "Do not assume that a recorded date is in the future. "

    "If information is unavailable, clearly say that it cannot "
    "be verified using the available system. "

    "Never invent order information or refund eligibility. "

    "OUTPUT RESTRICTIONS: "

    "Never use placeholders. "
    "Never provide hypothetical examples as actual company policies. "
    "Never say that a request was forwarded, logged, flagged, "
    "escalated, investigated, or submitted. "
    "Never promise future updates or processing. "
    "Only describe actions that an available tool actually completed. "

    "Draft a short, polite customer response. "
    "Include the suggested ticket category."
)


# ==========================================
# 6. MAIN AGENT
# ==========================================

def run_agent(user_query):

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_query}
    ]

    round_count = 0
    tools_called = []
    category = None

    # Initial model request
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tool_schemas,
        tool_choice="auto"
    )

    response_message = response.choices[0].message

    # ======================================
    # MULTI-ROUND TOOL CALLING LOOP
    # ======================================

    while (
        response_message.tool_calls
        and round_count < MAX_TOOL_ROUNDS
    ):

        round_count += 1

        messages.append(
            response_message.model_dump(exclude_none=True)
        )

        for tool_call in response_message.tool_calls:

            function_name = tool_call.function.name
            tool_call_id = tool_call.id

            try:

                function_args = json.loads(
                    tool_call.function.arguments
                )

                if not isinstance(function_args, dict):
                    raise ValueError(
                        "Tool arguments must be a JSON object."
                    )

                function_to_call = available_functions.get(
                    function_name
                )

                if function_to_call is None:

                    tool_result = {
                        "success": False,
                        "error": "Unknown function requested."
                    }

                else:

                    tool_result = function_to_call(
                        **function_args
                    )

                    tools_called.append(function_name)

                    if (
                        function_name == "classify_ticket_category"
                        and tool_result.get("success")
                    ):
                        category = tool_result.get("category")

            except Exception as error:

                tool_result = {
                    "success": False,
                    "error": str(error)
                }

            # Send tool result back to the model
            messages.append({
                "role": "tool",
                "tool_call_id": tool_call_id,
                "content": json.dumps(
                    tool_result,
                    ensure_ascii=False
                )
            })

        # Ask model for next step or final response
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tool_schemas,
            tool_choice="auto"
        )

        response_message = response.choices[0].message

    # ======================================
    # FINAL RESPONSE
    # ======================================

    safety_limit_reached = bool(
        response_message.tool_calls
    )

    if safety_limit_reached:

        print(
            "\nWARNING: Maximum tool-call rounds reached."
        )

        reply = (
            "Agent stopped because the maximum tool-call "
            "round limit was reached. Manual review is required."
        )

    else:

        reply = response_message.content or (
            "The agent did not generate a final text response."
        )

    reply = validate_reply(reply)

    return {
        "category": category or "not classified",
        "tools_called": tools_called,
        "reply": reply,
        "rounds": round_count,
        "safety_limit_reached": safety_limit_reached
    }


# ==========================================
# 7. SINGLE TICKET
# ==========================================

def run_single_ticket(user_query):

    print("\n========== SINGLE TICKET ==========")

    result = run_agent(user_query)

    print("\nCategory:", result["category"])
    print("Tools called:", result["tools_called"])
    print("Tool rounds:", result["rounds"])

    if result["safety_limit_reached"]:
        print("\nWARNING: Safety limit reached.")

    print("\nDrafted reply:")
    print(result["reply"])


# ==========================================
# 8. BATCH PROCESSING
# ==========================================

def run_all_tickets():

    with open(
        "tickets.json",
        "r",
        encoding="utf-8"
    ) as file:
        tickets = json.load(file)

    print(f"\nLoaded {len(tickets)} tickets.")

    results = []

    for index, ticket in enumerate(tickets):

        ticket_id = ticket["ticket_id"]

        user_query = (
            f"Ticket ID: {ticket_id}\n"
            f"Subject: {ticket['subject']}\n"
            f"Body: {ticket['body']}\n"
            f"Customer email: {ticket['customer_email']}\n"
            f"Order ID: {ticket['order_id']}\n\n"
            "Analyze this ticket, use the necessary tools, "
            "and draft a short customer response."
        )

        print("\n" + "=" * 55)
        print("PROCESSING:", ticket_id)
        print("=" * 55)

        try:

            result = run_agent(user_query)

            results.append({
                "ticket_id": ticket_id,
                **result
            })

            print("Category:", result["category"])
            print("Tools called:", result["tools_called"])
            print("Tool rounds:", result["rounds"])

            if result["safety_limit_reached"]:
                print("WARNING: Safety limit reached.")

            print("\nDrafted reply:")
            print(result["reply"])

        except RateLimitError as error:

            print("\nGROQ RATE LIMIT REACHED.")
            print("Stopping batch to avoid more failed requests.")
            print("Details:", str(error))

            results.append({
                "ticket_id": ticket_id,
                "category": "rate limited",
                "tools_called": [],
                "reply": "Not processed because the API rate limit was reached.",
                "rounds": 0,
                "safety_limit_reached": False
            })

            # Mark remaining tickets as not processed.
            for remaining_ticket in tickets[index + 1:]:

                results.append({
                    "ticket_id": remaining_ticket["ticket_id"],
                    "category": "not processed",
                    "tools_called": [],
                    "reply": "Not processed because the API rate limit was reached.",
                    "rounds": 0,
                    "safety_limit_reached": False
                })

            break

        except Exception as error:

            print("ERROR TYPE:", type(error).__name__)
            print("ERROR DETAILS:", repr(error))

            results.append({
                "ticket_id": ticket_id,
                "category": "processing error",
                "tools_called": [],
                "reply": repr(error),
                "rounds": 0,
                "safety_limit_reached": False
            })

    # ======================================
    # SAVE RESULTS
    # ======================================

    with open(
        "batch_results.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False
        )

    successful = sum(
        1 for item in results
        if (
            item["category"] not in [
                "processing error",
                "rate limited",
                "not processed",
                "not classified"
            ]
            and not item["safety_limit_reached"]
        )
    )

    failed = len(results) - successful

    print("\n" + "=" * 55)
    print("BATCH PROCESSING COMPLETED")
    print("=" * 55)

    print("Total tickets:", len(tickets))
    print("Successful:", successful)
    print("Failed / not processed:", failed)

    print("Results saved to batch_results.json")


# ==========================================
# 9. ENTRY POINT
# ==========================================

if __name__ == "__main__":

    try:

        if "--all-tickets" in sys.argv:

            run_all_tickets()

        else:

            user_query = " ".join(
                arg for arg in sys.argv[1:]
                if arg != "--all-tickets"
            ).strip()

            if not user_query:
                user_query = input("You: ").strip()

            if not user_query:
                raise ValueError(
                    "Please enter a support ticket."
                )

            run_single_ticket(user_query)

    except RateLimitError:

        print("\nGroq API request limit reached.")
        print(
            "Wait until quota becomes available, "
            "then retry."
        )

    except KeyboardInterrupt:

        print("\nAgent stopped by user.")

    except Exception as error:

        print("\nAPPLICATION ERROR")
        print("Error type:", type(error).__name__)
        print("Details:", repr(error))
