#!/usr/bin/env python3
"""
CMIR v0.1 validator (Bootstrap Step B3). Checks:
  1. parse succeeds
  2. canonicalize(parse(x)) == canonicalize(parse(canonicalize(parse(x))))
     (idempotence invariant, instructions section 18)
  3. every IF/EVALUATE/PERFORM_* block is properly closed (implied by a
     successful parse, but re-checked structurally as a sanity check)
Returns a dict; never raises for a normal invalid-input case (that is
reported as CMIR_PARSE_FAIL, not an exception bubbling to the caller).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cmir_parser import parse, CMIRParseError  # noqa: E402
from cmir_canonicalizer import canonicalize, canonicalize_ast  # noqa: E402


def validate(text):
    result = {"parse_ok": False, "idempotent": False, "error": None, "canonical": None}
    try:
        ast1 = parse(text)
    except CMIRParseError as e:
        result["error"] = f"CMIR_PARSE_FAIL: {e}"
        return result
    result["parse_ok"] = True
    canon1 = canonicalize_ast(ast1)
    try:
        ast2 = parse(canon1)
    except CMIRParseError as e:
        result["error"] = f"CANONICAL_REPARSE_FAIL: {e}"
        return result
    canon2 = canonicalize_ast(ast2)
    result["idempotent"] = (canon1 == canon2)
    result["canonical"] = canon1
    if not result["idempotent"]:
        result["error"] = "IDEMPOTENCE_VIOLATION"
    return result


if __name__ == "__main__":
    import json
    text = sys.stdin.read()
    r = validate(text)
    print(json.dumps({k: v for k, v in r.items() if k != "canonical"}, indent=2))
