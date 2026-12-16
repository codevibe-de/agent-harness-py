"""Stage 1: send one prompt to Claude and print the answer.

    uv run harness "what is an agent harness?"

Authentication comes from ANTHROPIC_API_KEY, or from an `ant auth login`
profile -- the zero-argument client picks up either.
"""

import argparse

import anthropic
from anthropic.lib.credentials import WorkloadIdentityError


def main() -> None:
    parser = argparse.ArgumentParser(prog="harness")
    parser.add_argument("prompt", nargs="+", help="the prompt to send")
    parser.add_argument("--model", default="claude-opus-5-5", help="model id")
    parser.add_argument("--max-tokens", type=int, default=16000, help="max_tokens per request")
    args = parser.parse_args()

    try:
        run(args.model, args.max_tokens, " ".join(args.prompt))
    except (WorkloadIdentityError, anthropic.CredentialsError) as err:
        if "must include 'refresh_token'" in str(err):
            message = (
                "Your Anthropic login is missing a refresh token. "
                "Run `ant auth login`, then retry your prompt.\n"
                "If this happens again, set ANTHROPIC_API_KEY to an Anthropic API key."
            )
        else:
            message = f"Could not load Anthropic credentials. {err}"
        parser.exit(1, f"harness: {message}\n")
    except TypeError as err:
        # The SDK reports an unconfigured client with a plain TypeError.
        if "Could not resolve authentication method" not in str(err):
            raise
        parser.exit(1, "harness: No Anthropic credentials found. Run `ant auth login` or set ANTHROPIC_API_KEY.\n")
    except anthropic.AuthenticationError:
        parser.exit(
            1,
            "harness: Anthropic rejected your credentials. "
            "Check your API key or sign in again with `ant auth login`.\n",
        )
    except anthropic.APIError as err:
        parser.exit(1, f"harness: {err}\n")


def run(model: str, max_tokens: int, prompt: str) -> None:
    client = anthropic.Anthropic()

    # One request: a model, a token limit and a single user message. That is
    # the whole contract with the Messages API.
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": prompt}],
    )

    # The answer is a list of content blocks, not a string. For now we only
    # care about the text ones.
    for block in response.content:
        if block.type == "text":
            print(block.text)

    print(f"\nstop_reason={response.stop_reason} · "
          f"in={response.usage.input_tokens} out={response.usage.output_tokens} tokens")
