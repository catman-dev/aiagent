import argparse
import os
import re
import time

from google import genai
from google.genai import types

from call_function import available_functions, call_function
from prompts import system_prompt


MAX_ITERS = 20
MAX_RETRIES_PER_CALL = 6


def main():
    parser = argparse.ArgumentParser(description="AI Code Assistant")
    parser.add_argument("user_prompt", type=str)
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set")

    client = genai.Client(api_key=api_key)

    messages = [
        types.Content(
            role="user",
            parts=[types.Part(text=args.user_prompt)],
        )
    ]

    run_agent_loop(client, messages, args.verbose)


def _extract_retry_seconds(err_text):
    m = re.search(r"Please retry in ([0-9]+(?:\.[0-9]+)?)s", err_text)
    if not m:
        return None
    try:
        return float(m.group(1))
    except Exception:
        return None


def _generate_content_with_retry(client, messages, verbose):
    last_err = None
    for attempt in range(1, MAX_RETRIES_PER_CALL + 1):
        try:
            return client.models.generate_content(
                model="gemini-2.5-flash",
                contents=messages,
                config=types.GenerateContentConfig(
                    tools=[available_functions],
                    system_instruction=system_prompt,
                ),
            )
        except Exception as e:
            last_err = e
            txt = str(e)
            is_429 = ("429" in txt) or ("RESOURCE_EXHAUSTED" in txt)
            if not is_429:
                raise

            wait_s = _extract_retry_seconds(txt)
            if wait_s is None:
                wait_s = min(2 ** (attempt - 1), 60)

            wait_s = max(1.0, min(float(wait_s), 120.0))

            if verbose:
                print(f"Rate limited (429). Retrying in {wait_s:.1f}s (attempt {attempt}/{MAX_RETRIES_PER_CALL})")

            time.sleep(wait_s)

    raise last_err


def run_agent_loop(client, messages, verbose):
    for _ in range(MAX_ITERS):
        response = _generate_content_with_retry(client, messages, verbose)

        if not response.candidates:
            raise RuntimeError("No candidates returned from model")

        for candidate in response.candidates:
            if candidate.content:
                messages.append(candidate.content)

        function_calls = response.function_calls
        if not function_calls:
            print("Final response:")
            print(response.text)
            return

        function_responses = []
        for function_call in function_calls:
            if verbose:
                print(f" - Calling function: {function_call.name}")

            result = call_function(function_call, verbose)

            if (
                not result.parts
                or not result.parts[0].function_response
                or not result.parts[0].function_response.response
            ):
                raise RuntimeError("Invalid function response")

            if verbose:
                print(f"-> {result.parts[0].function_response.response}")

            function_responses.append(result.parts[0])

        messages.append(types.Content(role="user", parts=function_responses))

    print("Agent failed to finish within iteration limit")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
