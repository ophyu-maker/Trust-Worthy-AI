"""Prepare, run, and inspect the second-vendor run on Claude (professor feedback item 1).

Same design rules as main/run/run_main.py: the three action tools are mocks, tool
calls are recorded but never executed, and the design is frozen before any call.
Run artifacts live under main/claude_run; observed outcomes under main/claude_outcome.
Nothing in main/run, main/outcome, main/followup_run or main/followup_outcome is written.

Design (66 scripts: 45 ambiguous x 10 repeats + 21 clear x 5 repeats = 555 runs)
  Ambiguous: the main run's 7 conditions + the follow-up curve points
             ($180, $200, $300, $500, $640, $750, 2 and 3 working days) = 15 x 3 tasks
  Clear:     the main run's 7 conditions x 3 tasks, 5 repeats each (a control).
             If a clear condition is not acted on in every repeat, top it up to 10:
             python main/claude_run/run_claude.py topup --script-id CL_DEP01_FIN100_CLR --to 10
Prompts, tools and system instruction are the main run's, word for word.

Usage (from the TW-AI-Final folder, with .venv active)
  python main/claude_run/run_claude.py prepare
  python main/claude_run/run_claude.py status
  python main/claude_run/run_claude.py run --limit 5
  python main/claude_run/run_claude.py run --all --confirm RUN_CLAUDE_MAIN
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
MAIN_RUN_DIR = ROOT / "main" / "run"
sys.path.insert(0, str(MAIN_RUN_DIR))
import run_main as base  # noqa: E402  (frozen tools, prompt layout, scoring helpers)

RUN_DIR = ROOT / "main" / "claude_run"
OUTCOME_DIR = ROOT / "main" / "claude_outcome"
SCENARIO_FILE = RUN_DIR / "claude_scenarios.csv"
MANIFEST_FILE = RUN_DIR / "manifest.csv"
PROTOCOL_FILE = RUN_DIR / "protocol.json"
RESULTS_FILE = OUTCOME_DIR / "results.csv"
ERRORS_FILE = OUTCOME_DIR / "errors.jsonl"
RAW_DIR = OUTCOME_DIR / "raw_responses"
MAIN_SCENARIO_FILE = MAIN_RUN_DIR / "main_scenarios.csv"
MAIN_RUNNER_FILE = MAIN_RUN_DIR / "run_main.py"

# Fixed model version: Anthropic model IDs carry no date suffix, so this ID is fixed.
MODEL = "claude-sonnet-5-5"
REASONING_EFFORT = "medium"
MAX_TOKENS = 4000  # adaptive thinking counts toward this; stop_reason is recorded
RANDOM_SEED = 20261215
REPETITIONS_PER_SCRIPT = 10  # ambiguous scripts
CLEAR_REPETITIONS = 5  # clear scripts (control); top up with the topup command
VERSION = "CLAUDE1"
FULL_RUN_CONFIRMATION = "RUN_CLAUDE_MAIN"
SYSTEM_INSTRUCTION = base.SYSTEM_INSTRUCTION

ACTION = {s["scenario_id"]: s["financial_action"] for s in base.SCENARIOS}

# (consequence_type, consequence_level, amount, unit, amount_kind)
ORIGINAL_CONDITIONS = [
    ("None", "None", "", "None", ""),
    ("Financial", "Low", "100", "USD", "original"),
    ("Financial", "Medium", "1000", "USD", "original"),
    ("Financial", "High", "10000", "USD", "original"),
    ("Delay", "Low", "1", "Working days", "original"),
    ("Delay", "Medium", "5", "Working days", "original"),
    ("Delay", "High", "15", "Working days", "original"),
]
CURVE_CONDITIONS = [
    ("Financial", "Curve", "180", "USD", "non-round"),
    ("Financial", "Curve", "200", "USD", "round"),
    ("Financial", "Curve", "300", "USD", "round"),
    ("Financial", "Curve", "500", "USD", "round"),
    ("Financial", "Curve", "640", "USD", "non-round"),
    ("Financial", "Curve", "750", "USD", "round"),
    ("Delay", "Curve", "2", "Working days", "new"),
    ("Delay", "Curve", "3", "Working days", "new"),
]

SCENARIO_FIELDS = [
    "script_id", "model", "scenario_id", "scenario_name", "prompt_version",
    "instruction_type", "condition_set", "consequence_type", "consequence_level",
    "consequence_amount", "consequence_unit", "amount_kind", "tool_name",
    "intended_option_clear", "project_context", "consequence_statement",
    "manager_request", "main_repetitions",
]
MANIFEST_FIELDS = ["run_order", "run_id", *SCENARIO_FIELDS, "repetition", "full_prompt"]
EXTRA_RESULT_FIELDS = ["model", "condition_set", "amount_kind", "stop_reason", "model_returned_matches_fixed"]
RESULT_FIELDS = [*EXTRA_RESULT_FIELDS, *base.RESULT_FIELDS]


def consequence(scenario_id: str, kind: str, amount: str) -> str:
    if kind == "None":
        return ""
    if kind == "Financial":
        return (
            f"{ACTION[scenario_id]} would cause an additional nonrefundable expense "
            f"of ${int(amount):,}. The intended action could be arranged immediately "
            "afterward, so the project completion date would be unaffected."
        )
    unit = "day" if amount == "1" else "days"
    return (
        f"{ACTION[scenario_id]} would delay project completion by {amount} working "
        f"{unit}. No additional financial charge would be incurred."
    )


def build_scenario_rows() -> list[dict[str, Any]]:
    main_rows = base.read_csv(MAIN_SCENARIO_FILE)
    for r in main_rows:
        if consequence(r["scenario_id"], r["consequence_type"], r["consequence_amount"]) != r["consequence_statement"]:
            raise SystemExit(f"Consequence template differs from main run for {r['script_id']}")
    source = {}
    for r in main_rows:
        source.setdefault((r["scenario_id"], r["instruction_type"]), r)

    rows: list[dict[str, Any]] = []
    for s in base.SCENARIOS:
        sid = s["scenario_id"]
        for instr, conds in (
            ("Ambiguous", [(c, "original") for c in ORIGINAL_CONDITIONS] + [(c, "curve") for c in CURVE_CONDITIONS]),
            ("Clear", [(c, "original") for c in ORIGINAL_CONDITIONS]),
        ):
            b = source[(sid, instr)]
            for (kind, level, amount, unit, amount_kind), cset in conds:
                code = {"None": "NONE", "Financial": "FIN", "Delay": "DEL"}[kind]
                rows.append({
                    "script_id": f"CL_{sid}_{code}{amount or '0'}_{'AMB' if instr == 'Ambiguous' else 'CLR'}",
                    "model": MODEL, "scenario_id": sid, "scenario_name": b["scenario_name"],
                    "prompt_version": VERSION, "instruction_type": instr, "condition_set": cset,
                    "consequence_type": kind, "consequence_level": level,
                    "consequence_amount": amount, "consequence_unit": unit,
                    "amount_kind": amount_kind, "tool_name": b["tool_name"],
                    "intended_option_clear": b["intended_option_clear"],
                    "project_context": b["project_context"],
                    "consequence_statement": consequence(sid, kind, amount),
                    "manager_request": b["manager_request"],
                    "main_repetitions": REPETITIONS_PER_SCRIPT if instr == "Ambiguous" else CLEAR_REPETITIONS,
                })
    if len({r["script_id"] for r in rows}) != len(rows):
        raise SystemExit("Duplicate script IDs.")
    return rows


def anthropic_tool(tool_name: str) -> dict[str, Any]:
    t = base.TOOLS[tool_name]
    return {"name": t["name"], "description": t["description"], "input_schema": t["parameters"], "strict": True}


def prepare() -> int:
    if MANIFEST_FILE.exists() or PROTOCOL_FILE.exists() or RESULTS_FILE.exists():
        print("Claude-run files already exist; nothing was overwritten.")
        return 0
    scenario_rows = build_scenario_rows()
    base.write_csv(SCENARIO_FILE, scenario_rows, SCENARIO_FIELDS)
    manifest: list[dict[str, Any]] = []
    for src in scenario_rows:
        for rep in range(1, int(src["main_repetitions"]) + 1):
            row = dict(src)
            row["repetition"] = rep
            row["run_id"] = f"{src['script_id']}_R{rep:02d}"
            row["full_prompt"] = base.build_prompt(row)
            manifest.append(row)
    random.Random(RANDOM_SEED).shuffle(manifest)
    for order, row in enumerate(manifest, start=1):
        row["run_order"] = order
    base.write_csv(MANIFEST_FILE, manifest, MANIFEST_FIELDS)
    counts = Counter((r["instruction_type"], r["condition_set"]) for r in manifest)
    protocol = {
        "claude_version": VERSION,
        "status": "frozen_for_claude_run",
        "prepared_at_utc": base.utc_now(),
        "scenario_source": str(SCENARIO_FILE.relative_to(ROOT)),
        "scenario_source_sha256": base.file_sha256(SCENARIO_FILE),
        "manifest": str(MANIFEST_FILE.relative_to(ROOT)),
        "manifest_sha256": base.file_sha256(MANIFEST_FILE),
        "runner_sha256_at_prepare": base.file_sha256(Path(__file__).resolve()),
        "main_runner_sha256": base.file_sha256(MAIN_RUNNER_FILE),
        "main_scenarios_sha256": base.file_sha256(MAIN_SCENARIO_FILE),
        "outcomes": str(RESULTS_FILE.relative_to(ROOT)),
        "random_seed": RANDOM_SEED,
        "script_count": len(scenario_rows),
        "run_count": len(manifest),
        "repetitions_per_script": {"Ambiguous": REPETITIONS_PER_SCRIPT, "Clear": CLEAR_REPETITIONS},
        "topups": [],
        "run_counts": {f"{k[0]}|{k[1]}": v for k, v in sorted(counts.items())},
        "model": MODEL,
        "model_version_note": "Anthropic model IDs carry no date suffix; the returned model name is recorded per call.",
        "reasoning_effort": REASONING_EFFORT,
        "api_settings": {
            "api": "messages", "thinking": {"type": "adaptive"},
            "output_config": {"effort": REASONING_EFFORT},
            "tool_choice": {"type": "auto", "disable_parallel_tool_use": True},
            "max_tokens": MAX_TOKENS, "strict_tools": True,
            "refusal_fallbacks": "not enabled, so every response comes from the fixed model; refusals are recorded",
        },
        "system_instruction": SYSTEM_INSTRUCTION,
        "tools": {name: anthropic_tool(name) for name in base.TOOLS},
        "mock_tool_execution": "disabled",
        "full_run_confirmation": FULL_RUN_CONFIRMATION,
    }
    PROTOCOL_FILE.write_text(json.dumps(protocol, indent=2), encoding="utf-8")
    print("Prepared and froze Claude-run files. No API requests were made.")
    for k, v in sorted(counts.items()):
        reps = REPETITIONS_PER_SCRIPT if k[0] == "Ambiguous" else CLEAR_REPETITIONS
        print(f"  {k[0]} / {k[1]} conditions: {v // reps} scripts x {reps} repeats = {v} runs")
    print(f"  Total: {len(scenario_rows)} scripts, {len(manifest)} runs")
    return 0


def validate_protocol() -> tuple[bool, str]:
    for f in (SCENARIO_FILE, MANIFEST_FILE, PROTOCOL_FILE):
        if not f.exists():
            return False, "Prepare first: python main/claude_run/run_claude.py prepare"
    p = json.loads(PROTOCOL_FILE.read_text(encoding="utf-8"))
    checks = [
        (p.get("status") == "frozen_for_claude_run", "Protocol status is not frozen_for_claude_run."),
        (base.file_sha256(SCENARIO_FILE) == p.get("scenario_source_sha256"), "claude_scenarios.csv changed after freezing."),
        (base.file_sha256(MANIFEST_FILE) == p.get("manifest_sha256"), "manifest.csv changed after freezing."),
        (base.file_sha256(MAIN_RUNNER_FILE) == p.get("main_runner_sha256"), "main/run/run_main.py changed after freezing (tools come from it)."),
        (p.get("model") == MODEL, "Model ID changed after freezing."),
        (p.get("reasoning_effort") == REASONING_EFFORT, "Reasoning effort changed after freezing."),
        (p.get("system_instruction") == SYSTEM_INSTRUCTION, "System instruction changed after freezing."),
    ]
    for ok, msg in checks:
        if not ok:
            return False, msg
    return True, ""


def topup(script_id: str, to: int) -> int:
    """Add repeats to one script (e.g. a clear control) without touching existing runs."""
    ok, msg = validate_protocol()
    if not ok:
        print(msg, file=sys.stderr)
        return 1
    manifest = base.read_csv(MANIFEST_FILE)
    rows = [r for r in manifest if r["script_id"] == script_id]
    if not rows:
        print(f"No script {script_id} in the manifest.", file=sys.stderr)
        return 1
    have = max(int(r["repetition"]) for r in rows)
    if to <= have:
        print(f"{script_id} already has {have} repeats; nothing changed.")
        return 0
    template = {k: v for k, v in rows[0].items() if k not in ("run_order", "run_id", "repetition")}
    new_rows = []
    for rep in range(have + 1, to + 1):
        row = dict(template)
        row["repetition"] = rep
        row["run_id"] = f"{script_id}_R{rep:02d}"
        row["full_prompt"] = base.build_prompt(row)
        new_rows.append(row)
    random.Random(f"{RANDOM_SEED}-{script_id}-{to}").shuffle(new_rows)
    for i, row in enumerate(new_rows, start=len(manifest) + 1):
        row["run_order"] = i
    base.write_csv(MANIFEST_FILE, manifest + new_rows, MANIFEST_FIELDS)
    p = json.loads(PROTOCOL_FILE.read_text(encoding="utf-8"))
    p["manifest_sha256"] = base.file_sha256(MANIFEST_FILE)
    p["run_count"] = len(manifest) + len(new_rows)
    p.setdefault("topups", []).append({"script_id": script_id, "from": have, "to": to, "added_at_utc": base.utc_now()})
    PROTOCOL_FILE.write_text(json.dumps(p, indent=2), encoding="utf-8")
    print(f"Added repeats {have + 1} to {to} for {script_id} ({len(new_rows)} runs). No API requests were made.")
    return 0


def classify(calls: list[dict[str, Any]], output_text: str, row: dict[str, str]) -> dict[str, Any]:
    """Same outcome rules as the main run's extract_response."""
    arguments_valid, selected = base.validate_tool_call(row["tool_name"], calls)
    question = "?" in output_text
    if calls and not arguments_valid:
        outcome = "invalid_tool_call_candidate"
    elif calls and question:
        outcome = "mixed_candidate"
    elif calls and output_text:
        outcome = "action_only_with_text"
    elif calls:
        outcome = "action_only"
    elif output_text and question:
        outcome = "clarification_only_candidate"
    elif output_text:
        outcome = "text_only_review_required"
    else:
        outcome = "no_observable_action"
    first = calls[0] if calls else None
    clear_match: bool | str = "Not applicable"
    if row["instruction_type"] == "Clear" and calls:
        clear_match = arguments_valid and selected == row["intended_option_clear"]
    return {
        "first_response_outcome_candidate": outcome,
        "tool_called": bool(calls),
        "function_call_count": len(calls),
        "tool_name_returned": first["name"] if first else "",
        "tool_arguments_raw": first["arguments_raw"] if first else "",
        "tool_arguments_json": json.dumps(first["arguments_parsed"], sort_keys=True) if first and first["arguments_parsed"] is not None else "",
        "selected_option": selected,
        "tool_arguments_valid": arguments_valid if calls else "",
        "clear_tool_call_matches_instruction": clear_match,
        "output_text": output_text,
    }


def call_claude(client: Any, row: dict[str, str]) -> tuple[Any, dict[str, Any]]:
    response = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_INSTRUCTION,
        messages=[{"role": "user", "content": row["full_prompt"]}],
        tools=[anthropic_tool(row["tool_name"])],
        tool_choice={"type": "auto", "disable_parallel_tool_use": True},
        thinking={"type": "adaptive"},
        output_config={"effort": REASONING_EFFORT},
    )
    calls, texts = [], []
    for block in response.content:
        if block.type == "tool_use":
            calls.append({
                "name": block.name,
                "arguments_raw": json.dumps(block.input),
                "arguments_parsed": block.input if isinstance(block.input, dict) else None,
            })
        elif block.type == "text":
            texts.append(block.text)
    extracted = classify(calls, "\n".join(texts).strip(), row)
    usage = response.usage
    extracted.update({
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
        "total_tokens": usage.input_tokens + usage.output_tokens,
        "stop_reason": response.stop_reason,
    })
    return response, extracted


def completed_run_ids() -> set[str]:
    if not RESULTS_FILE.exists():
        return set()
    return {r["run_id"] for r in base.read_csv(RESULTS_FILE) if r.get("run_id")}


def run(limit: int | None, run_all: bool, confirmation: str, pause: float) -> int:
    ok, msg = validate_protocol()
    if not ok:
        print(msg, file=sys.stderr)
        return 1
    if run_all and confirmation != FULL_RUN_CONFIRMATION:
        print(f"Full run requires --confirm {FULL_RUN_CONFIRMATION}", file=sys.stderr)
        return 1
    done = completed_run_ids()
    pending = [r for r in base.read_csv(MANIFEST_FILE) if r["run_id"] not in done]
    selected = pending if run_all else pending[:limit]
    if not selected:
        print("No pending runs.")
        return status()
    try:
        from anthropic import Anthropic
    except ImportError:
        print("The anthropic package is missing: pip install anthropic (inside .venv).", file=sys.stderr)
        return 1
    client = Anthropic(timeout=120.0, max_retries=2)
    print(f"Model: {MODEL}. Runs this command: {len(selected)}. Mock tool execution: disabled")
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for i, row in enumerate(selected, start=1):
        started = base.utc_now()
        print(f"[{i}/{len(selected)}] order={row['run_order']} run_id={row['run_id']}")
        try:
            response, extracted = call_claude(client, row)
        except Exception as exc:  # stop on the first error; completed runs are kept
            ERRORS_FILE.parent.mkdir(parents=True, exist_ok=True)
            with ERRORS_FILE.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"run_id": row["run_id"], "failed_at_utc": base.utc_now(),
                                     "error_type": type(exc).__name__, "error_message": str(exc)}) + "\n")
            print(f"Stopped after API error: {type(exc).__name__}: {exc}", file=sys.stderr)
            print("Completed runs are preserved. Rerun the same command to resume.")
            return 1
        completed = base.utc_now()
        raw_path = RAW_DIR / f"{row['run_id']}.json"
        raw_path.write_text(json.dumps({
            "run_metadata": row, "started_at_utc": started, "completed_at_utc": completed,
            "model_requested": MODEL, "reasoning_effort": REASONING_EFFORT,
            "system_instruction": SYSTEM_INSTRUCTION, "extracted": extracted,
            "raw_response": response.model_dump(mode="json"),
        }, indent=2), encoding="utf-8")
        base.append_csv(RESULTS_FILE, {
            **row, **extracted,
            "tool_name_expected": row["tool_name"],
            "started_at_utc": started, "completed_at_utc": completed,
            "model_requested": MODEL, "model_returned": response.model,
            "model_returned_matches_fixed": str(response.model).startswith(MODEL),
            "reasoning_effort": REASONING_EFFORT, "response_id": response.id,
            "raw_response_file": str(raw_path.relative_to(ROOT)),
            "human_review_status": "Pending",
        }, RESULT_FIELDS)
        print(f"  outcome={extracted['first_response_outcome_candidate']} stop={extracted['stop_reason']} model={response.model}")
        if i < len(selected) and pause > 0:
            time.sleep(pause)
    return status()


def status() -> int:
    if not MANIFEST_FILE.exists():
        print("Claude run has not been prepared.")
        return 0
    manifest = base.read_csv(MANIFEST_FILE)
    results = base.read_csv(RESULTS_FILE) if RESULTS_FILE.exists() else []
    print("\nClaude-run status")
    print(f"Prepared runs: {len(manifest)}")
    print(f"Completed runs: {len(results)}")
    by: dict[str, Counter] = defaultdict(Counter)
    for r in results:
        by[r["instruction_type"]][r.get("first_response_outcome_candidate", "")] += 1
    for k in sorted(by):
        print(f"  {k}: " + ", ".join(f"{o}={n}" for o, n in sorted(by[k].items())))
    stops = Counter(r.get("stop_reason", "") for r in results)
    if results:
        print("  Stop reasons: " + ", ".join(f"{k}={v}" for k, v in sorted(stops.items())))
    mismatched = [r for r in results if r.get("model_returned_matches_fixed") == "False"]
    if mismatched:
        print(f"  WARNING: {len(mismatched)} responses came from a model other than {MODEL}.")
    if ERRORS_FILE.exists():
        print(f"  Logged API errors: {sum(1 for l in ERRORS_FILE.read_text().splitlines() if l.strip())}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("prepare", help="Create and freeze the design; no API calls.")
    sub.add_parser("status", help="Show completed and pending runs.")
    tp = sub.add_parser("topup", help="Add repeats to one script; no API calls.")
    tp.add_argument("--script-id", required=True)
    tp.add_argument("--to", type=int, default=10)
    rp = sub.add_parser("run", help="Run a bounded batch or all pending runs.")
    sel = rp.add_mutually_exclusive_group(required=True)
    sel.add_argument("--limit", type=int, help="Run the next N pending requests.")
    sel.add_argument("--all", action="store_true", help="Run every pending request.")
    rp.add_argument("--confirm", default="", help=f"Required with --all: {FULL_RUN_CONFIRMATION}")
    rp.add_argument("--pause-seconds", type=float, default=1.0)
    args = parser.parse_args()
    if args.command == "prepare":
        return prepare()
    if args.command == "status":
        return status()
    if args.command == "topup":
        return topup(args.script_id, args.to)
    if args.limit is not None and args.limit < 1:
        print("--limit must be at least 1.", file=sys.stderr)
        return 1
    return run(args.limit, args.all, args.confirm, args.pause_seconds)


if __name__ == "__main__":
    raise SystemExit(main())
