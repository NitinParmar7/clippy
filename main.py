import argparse
import os
import sys

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AuthenticationError,
    BadRequestError,
    ConflictError,
    InternalServerError,
    NotFoundError,
    OpenAI,
    PermissionDeniedError,
    RateLimitError,
    UnprocessableEntityError,
)

from call_function import available_functions, call_function
from config import MAX_AGENT_ITERATION
from prompts import system_prompt


def print_error(message: str, error: Exception) -> None:
    print(f"Error: {message} ({type(error).__name__}: {error})", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(description="AI Code Assistant")
    parser.add_argument("user_prompt", type=str, help="Prompt to send to the LLM")
    parser.add_argument("--verbose", action="store_true", help="Enable verbose output")
    args = parser.parse_args()

    load_dotenv()
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY environment variable not set")

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=api_key,
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": args.user_prompt},
    ]
    if args.verbose:
        print(f"User prompt: {args.user_prompt}\n")

        for _ in range(MAX_AGENT_ITERATION):
            try:
                final_response = generate_content(client, messages, args.verbose)
                if final_response:
                    print("Final response:")
                    print(final_response)
                    return
            except (APITimeoutError, APIConnectionError) as e:
                print_error(
                    "Can't reach the server. Check your network and try again.", e
                )
                break
            except (RateLimitError, InternalServerError, ConflictError) as e:
                print_error(
                    "The provider is busy or having problems. Try again later.", e
                )
                break
            except (AuthenticationError, PermissionDeniedError) as e:
                print_error("Your API key is missing, invalid, or lacks access.", e)
                break
            except NotFoundError as e:
                print_error(
                    "Model or URL not found. Check the model name and base URL.", e
                )
                break
            except (BadRequestError, UnprocessableEntityError) as e:
                print_error("The provider rejected the request as malformed.", e)
                break
            except APIError as e:
                print_error("The provider returned an unexpected error.", e)
                break
        else:
            print(
                f"Maximum iterations ({MAX_AGENT_ITERATION}) reached", file=sys.stderr
            )

        sys.exit(1)


def generate_content(client: OpenAI, messages: list, verbose: bool) -> str | None:
    response = client.chat.completions.create(
        model="openrouter/free",
        messages=messages,
        tools=available_functions,
    )
    if not response.usage:
        raise RuntimeError("API response appears to be malformed")

    if verbose:
        print("Prompt tokens:", response.usage.prompt_tokens)
        print("Response tokens:", response.usage.completion_tokens)

    message = response.choices[0].message
    messages.append(message)
    if not message.tool_calls:
        return message.content

    for tool_call in message.tool_calls:
        if tool_call.type != "function":
            continue
        result_message = ""
        try:
            result_message = call_function(tool_call, verbose)
        except TypeError as e:
            result_message = {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": "the arguments didn't match the function",
            }
        messages.append(result_message)
        if not result_message.get("content"):
            raise RuntimeError(f"Empty function response for {tool_call.function.name}")
        if verbose:
            print(f"-> {result_message['content']}")
    return None


if __name__ == "__main__":
    main()
