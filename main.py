import argparse
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from call_function import available_functions, call_function
from prompts import system_prompt


def main() -> None:
    load_dotenv()
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY environment variable not set")

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )
    parser = argparse.ArgumentParser(description="Chatbot")
    parser.add_argument("user_prompt", type=str, help="User prompt")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    args = parser.parse_args()
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": args.user_prompt},
    ]
    generate_content(client, messages, args)


def generate_content(client: OpenAI, messages: list, args: argparse.Namespace) -> None:
    response = client.chat.completions.create(
        model="openrouter/free",
        messages=messages,
        tools=available_functions,  # pyright: ignore[reportArgumentType]
    )
    if not response.usage:
        raise RuntimeError("API response appears to be malformed")

    message = response.choices[0].message

    if args.verbose:
        print(f"User prompt: {args.user_prompt}")
        print("Prompt tokens:", response.usage.prompt_tokens)
        print("Response tokens:", response.usage.completion_tokens)

    if message.tool_calls:
        for tool_call in message.tool_calls:
            function_args = json.loads(tool_call.function.arguments or "{}")  # pyright: ignore[reportAttributeAccessIssue]
            result_message = call_function(tool_call, args.verbose)
            if len(result_message["content"]) == 0:
                raise Exception("function content is empty")
            if args.verbose:
                print(f"-> {result_message['content']}")
            print(f"Calling function: {tool_call.function.name}({function_args})")  # pyright: ignore[reportAttributeAccessIssue]
    else:
        print(message.content)


if __name__ == "__main__":
    main()
