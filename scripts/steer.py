#!/usr/bin/env python3
"""Deliver one instruction to an explicitly identified active Telnyx call."""

import argparse
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid


API_ROOT = "https://api.telnyx.com/v2"


class OperatorError(Exception):
    """Report a safe operational error without echoing provider or input text."""


def uuid_string(value):
    try:
        return str(uuid.UUID(value))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected a UUID") from exc


def request(key, path, payload=None):
    headers = {"Authorization": f"Bearer {key}", "Accept": "application/json"}
    body = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(payload).encode()
    req = urllib.request.Request(f"{API_ROOT}/{path}", data=body, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=12) as result:
            envelope = json.load(result)
    except urllib.error.HTTPError as exc:
        raise OperatorError(f"Telnyx returned HTTP {exc.code}; reconcile call state") from exc
    except (OSError, ValueError) as exc:
        raise OperatorError("Telnyx response is unavailable; reconcile before retrying") from exc
    if not isinstance(envelope, dict) or envelope.get("errors"):
        raise OperatorError("Telnyx returned an error or unexpected response; reconcile call state")
    return envelope.get("data")


def steer(key, app, session, leg, command_id, mode, instruction):
    calls = request(key, f"connections/{app}/active_calls")
    if not isinstance(calls, list) or not all(isinstance(call, dict) for call in calls):
        raise OperatorError("Active call inventory was not verified")
    matches = [
        call for call in calls
        if call.get("call_session_id") == session and call.get("call_leg_id") == leg
    ]
    if len(matches) != 1:
        raise OperatorError("Session and leg do not identify exactly one active call")
    control_id = matches[0].get("call_control_id")
    if not isinstance(control_id, str) or not control_id:
        raise OperatorError("Matching active call lacks a call-control ID")

    result = request(
        key,
        f"calls/{urllib.parse.quote(control_id, safe='')}/actions/ai_assistant_add_messages",
        {
            "command_id": command_id,
            "trigger_response": mode == "now",
            "messages": [{"role": "system", "content": instruction}],
        },
    )
    if not isinstance(result, dict) or result.get("result") != "ok":
        raise OperatorError("Injection acknowledgement is unclear; check the transcript before retrying")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", required=True, help="numeric TeXML application ID")
    parser.add_argument("--session", required=True, type=uuid_string)
    parser.add_argument("--leg", required=True, type=uuid_string)
    parser.add_argument("--command-id", required=True, type=uuid_string)
    parser.add_argument("--mode", choices=["next", "now"], default="next")
    args = parser.parse_args()
    if not args.app.isascii() or not args.app.isdecimal():
        parser.error("--app must be a numeric TeXML application ID")
    if sys.stdin.isatty():
        parser.error("provide the single instruction on stdin")
    instruction = sys.stdin.read(4001).strip()
    if not 1 <= len(instruction) <= 4000:
        parser.error("provide a nonempty instruction of at most 4000 characters")
    key = os.environ.get("TELNYX_API_KEY")
    if not key:
        parser.error("TELNYX_API_KEY is unavailable in the authorized environment")
    try:
        steer(key, args.app, args.session, args.leg, args.command_id, args.mode, instruction)
    except OperatorError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print("Telnyx accepted the instruction. Verify the spoken result in the conversation.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
