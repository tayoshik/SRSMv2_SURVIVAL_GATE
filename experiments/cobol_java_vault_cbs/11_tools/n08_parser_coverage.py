#!/usr/bin/env python3
"""N08 - Lexer/Parser Coverage. Runs the existing restricted COBOL->CMIR
extractor (built for the 100-pair synthetic dataset) against the 24 REAL
VAULT-CBS production programs to honestly measure how much of real-world
COBOL it covers. Expected result, stated up front: LOW coverage, because
that parser has no FILE SECTION/COPY-expansion/paragraph/CALL/STRING/
SORT support at all - it was never built for programs like these. This
node's job is to measure and record that gap precisely (per-program,
per-construct), not to silently declare success or pretend otherwise."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from generate_reference_cmir import extract_cmir, CMIRExtractError  # noqa: E402

BASE = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/01_cobol_original/cobol-banking-system-main")
OUT = Path("/mnt/c/Project/SRSMv2_COBOL_JAVA_TRIAL/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SOURCE_MANIFEST/N08_parser_coverage.json")

DIVISION_RE = re.compile(r"^\s*(IDENTIFICATION|ENVIRONMENT|DATA|PROCEDURE)\s+DIVISION", re.IGNORECASE | re.MULTILINE)
FEATURE_PATTERNS = {
    "COPY": r"^\s*COPY\s+", "FILE_SECTION": r"^\s*FILE\s+SECTION",
    "SELECT_ASSIGN": r"^\s*SELECT\s+\S+\s+ASSIGN", "OPEN_STMT": r"^\s*OPEN\s+",
    "READ_STMT": r"^\s*READ\s+", "WRITE_STMT": r"^\s*WRITE\s+", "CLOSE_STMT": r"^\s*CLOSE\s+",
    "CALL_STMT": r"^\s*CALL\s+", "STRING_STMT": r"^\s*STRING\s+", "UNSTRING_STMT": r"^\s*UNSTRING\s+",
    "SORT_STMT": r"^\s*SORT\s+", "PARAGRAPH_PERFORM": r"^\s*PERFORM\s+[A-Za-z0-9-]+\s*\.?\s*$",
    "SECTION_HEADER": r"^\s*[A-Za-z0-9-]+\s+SECTION\s*\.", "88_LEVEL": r"^\s*88\s+",
    "REDEFINES": r"\bREDEFINES\b", "PIC_V9": r"PIC(?:TURE)?\s+S?9\([0-9]+\)V9",
    "LINKAGE_SECTION": r"^\s*LINKAGE\s+SECTION", "USING_CLAUSE": r"PROCEDURE\s+DIVISION\s+USING",
}


def scan_features(text):
    found = {}
    for name, pat in FEATURE_PATTERNS.items():
        n = len(re.findall(pat, text, re.IGNORECASE | re.MULTILINE))
        if n:
            found[name] = n
    return found


def main():
    programs = sorted((BASE / "src").glob("*.cob"))
    results = []
    for p in programs:
        text = p.read_text(encoding="utf-8", errors="replace")
        divisions_present = DIVISION_RE.findall(text)
        features = scan_features(text)
        entry = {"file": p.name, "divisions_present": divisions_present, "features_detected": features}
        try:
            cmir_text, ast = extract_cmir(text)
            entry["parse_result"] = "SUCCESS"
            entry["cmir_len"] = len(cmir_text)
        except CMIRExtractError as e:
            entry["parse_result"] = "UNSUPPORTED"
            entry["error"] = str(e)
        except Exception as e:
            entry["parse_result"] = "CRASH"
            entry["error"] = f"{type(e).__name__}: {e}"
        results.append(entry)

    n_success = sum(1 for r in results if r["parse_result"] == "SUCCESS")
    n_unsupported = sum(1 for r in results if r["parse_result"] == "UNSUPPORTED")
    n_crash = sum(1 for r in results if r["parse_result"] == "CRASH")

    # aggregate which features co-occur with failure, to prioritize what a real front-end needs next
    feature_failure_counts = {}
    for r in results:
        if r["parse_result"] != "SUCCESS":
            for feat in r["features_detected"]:
                feature_failure_counts[feat] = feature_failure_counts.get(feat, 0) + 1

    manifest = {
        "node": "N08",
        "parser_under_test": "generate_reference_cmir.py (built for the 100-pair SYNTHETIC dataset, not for real production COBOL)",
        "programs_tested": len(results),
        "parse_success": n_success,
        "parse_unsupported": n_unsupported,
        "parse_crash": n_crash,
        "coverage_rate": round(n_success / len(results), 4) if results else 0,
        "expected_finding": "LOW coverage - stated in this script's own docstring before running. Not a bug: this parser has zero COPY-expansion, FILE SECTION, paragraph-PERFORM, CALL, STRING/UNSTRING, or SORT support.",
        "feature_frequency_among_failures": dict(sorted(feature_failure_counts.items(), key=lambda kv: -kv[1])),
        "per_program": results,
        "acceptance": "CLOSED - real coverage measured and recorded per program with per-construct feature detection, no result silently assumed. Unsupported constructs become OPEN items feeding a later real-front-end-build decision, not force-fixed here.",
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    json.dump(manifest, open(OUT, "w", encoding="utf-8"), indent=2)
    print(f"parse_success={n_success}/{len(results)} unsupported={n_unsupported} crash={n_crash}")
    print("feature_frequency_among_failures:", json.dumps(manifest["feature_frequency_among_failures"], indent=2))
    print("wrote:", OUT)


if __name__ == "__main__":
    main()
