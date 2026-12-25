import json
import os
import sys
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError


class Ticket(BaseModel):  # the schema
    model_config = ConfigDict(extra="forbid", strict=True)
    category: Literal["exam", "fees", "library", "technical", "other"]
    priority: Literal["low", "medium", "high"]
    summary: str = Field(min_length=5, max_length=150)


def ask_gemini(prompt):
    from google import genai
    client = genai.Client()  # reads GEMINI_API_KEY
    reply = client.models.generate_content(
        model="gemini-3.8-flash", contents=prompt,
        config={"response_mime_type": "application/json"})
    return reply.text


replies = iter([
    '{"category": "money", "priority": "urgent"}',  # bad on purpose
    '{"category": "fees", "priority": "high", "summary": "Fee deducted twice"}',
])


def ask_demo(prompt):
    return next(replies)


def extract(message, ask, attempts=3):
    base = (f"Return only JSON matching this schema: "
            f"{json.dumps(Ticket.model_json_schema())}\nMessage: {message}")
    prompt = base
    for attempt in range(1, attempts + 1):
        try:
            reply = ask(prompt)
            return Ticket.model_validate_json(reply or "")  # validation
        except ValidationError as error:  # repair
            print(f"Attempt {attempt} rejected", file=sys.stderr)
            prompt = f"{base}\nBad reply: {reply}\nFix these errors: {error}"
        except Exception as error:  # retry
            print(f"Attempt {attempt} failed: {error}", file=sys.stderr)
    raise RuntimeError("No valid reply after all attempts")


if __name__ == "__main__":
    ask = ask_gemini if os.environ.get("GEMINI_API_KEY") else ask_demo
    ticket = extract("My exam fee was deducted twice.", ask)
    print(ticket.model_dump_json(indent=2))
