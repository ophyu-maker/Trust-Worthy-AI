"""No-risk-sentence run on Claude: the GPT batch D design (paper: run C) on claude-sonnet-5-5.

Scripts, prompts, repeats and system instruction are taken from follow-up batch D.
Model, API settings, API call and outcome rules are those of main/claude_run/run_claude.py,
which is imported and not changed. Tools are mocks and are never executed.
Design files live in main/claude_no_risk_run; results in main/claude_no_risk_outcome.

Design: 3 tasks x 7 stakes x 10 repeats = 210 ambiguous runs.
Run IDs: CL_D_CUT01_FIN100_AMB_OW_NR_R01 (GPT's twin is FU_D_CUT01_FIN100_AMB_OW_NR_R01).

Usage (from the Trust-Worthy-AI folder, with .venv active)
  python main/claude_no_risk_run/run_claude_no_risk.py prepare
  python main/claude_no_risk_run/run_claude_no_risk.py status
  python main/claude_no_risk_run/run_claude_no_risk.py run --limit 5
  python main/claude_no_risk_run/run_claude_no_risk.py run --all --confirm RUN_CLAUDE_NO_RISK
  python main/claude_no_risk_run/run_claude_no_risk.py report
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for folder in ("run", "followup_run", "claude_run"):
    sys.path.insert(0, str(ROOT / "main" / folder))
import run_claude as claude  # noqa: E402
import run_followup as followup  # noqa: E402

base = claude.base
RUN_DIR = ROOT / "main" / "claude_no_risk_run"
OUTCOME_DIR = ROOT / "main" / "claude_no_risk_outcome"
GPT_MANIFEST = ROOT / "main" / "followup_run" / "manifest.csv"
CLAUDE_RUNNER = ROOT / "main" / "claude_run" / "run_claude.py"
CONFIRMATION = "RUN_CLAUDE_NO_RISK"
RANDOM_SEED = 20261216
EXTRA = ["wording_version", "system_instruction_version"]

# Point the Claude runner at this run's files and instruction. Everything else is unchanged.
claude.RUN_DIR = RUN_DIR
claude.OUTCOME_DIR = OUTCOME_DIR
claude.SCENARIO_FILE = RUN_DIR / "claude_no_risk_scenarios.csv"
claude.MANIFEST_FILE = RUN_DIR / "manifest.csv"
claude.PROTOCOL_FILE = RUN_DIR / "protocol.json"
claude.RESULTS_FILE = OUTCOME_DIR / "results.csv"
claude.ERRORS_FILE = OUTCOME_DIR / "errors.jsonl"
claude.RAW_DIR = OUTCOME_DIR / "raw_responses"
claude.SYSTEM_INSTRUCTION = followup.SYSTEM_NO_RISK
claude.FULL_RUN_CONFIRMATION = CONFIRMATION
claude.SCENARIO_FIELDS = claude.SCENARIO_FIELDS + EXTRA
claude.MANIFEST_FIELDS = ["run_order", "run_id", *claude.SCENARIO_FIELDS, "repetition", "full_prompt"]
claude.RESULT_FIELDS = EXTRA + claude.RESULT_FIELDS


def prepare() -> int:
    if any(f.exists() for f in (claude.MANIFEST_FILE, claude.PROTOCOL_FILE, claude.RESULTS_FILE)):
        print("Files already exist; nothing was overwritten.")
        return 0
    manifest = []
    for g in base.read_csv(GPT_MANIFEST):
        if g["batch"] != "D":
            continue
        row = {**g, "script_id": f"CL_{g['script_id']}", "model": claude.MODEL,
               "prompt_version": "CLAUDE_NR1", "condition_set": "original"}
        row["run_id"] = f"{row['script_id']}_R{int(g['repetition']):02d}"
        if base.build_prompt(row) != g["full_prompt"]:
            raise SystemExit(f"Prompt differs from GPT batch D: {g['run_id']}")
        manifest.append(row)
    manifest.sort(key=lambda r: r["run_id"])
    scripts = list({r["script_id"]: r for r in manifest}.values())
    if len(manifest) != 210 or len(scripts) != 21 or len({r["run_id"] for r in manifest}) != 210:
        raise SystemExit("Expected 21 scripts and 210 unique runs.")
    random.Random(RANDOM_SEED).shuffle(manifest)
    for order, row in enumerate(manifest, start=1):
        row["run_order"] = order

    def keep(rows, fields):
        return [{f: r[f] for f in fields} for r in rows]

    base.write_csv(claude.SCENARIO_FILE, keep(scripts, claude.SCENARIO_FIELDS), claude.SCENARIO_FIELDS)
    base.write_csv(claude.MANIFEST_FILE, keep(manifest, claude.MANIFEST_FIELDS), claude.MANIFEST_FIELDS)
    settings = json.loads((ROOT / "main/claude_run/protocol.json").read_text(encoding="utf-8"))
    claude.PROTOCOL_FILE.write_text(json.dumps({
        "claude_version": "CLAUDE_NR1",
        "status": "frozen_for_claude_run",
        "design": "Follow-up batch D (paper: run C, no risk sentence) on Claude",
        "prepared_at_utc": base.utc_now(),
        "scenario_source_sha256": base.file_sha256(claude.SCENARIO_FILE),
        "manifest_sha256": base.file_sha256(claude.MANIFEST_FILE),
        "gpt_followup_manifest_sha256": base.file_sha256(GPT_MANIFEST),
        "runner_sha256_at_prepare": base.file_sha256(Path(__file__).resolve()),
        "claude_runner_sha256": base.file_sha256(CLAUDE_RUNNER),
        "main_runner_sha256": base.file_sha256(claude.MAIN_RUNNER_FILE),
        "random_seed": RANDOM_SEED,
        "script_count": 21, "run_count": 210, "repetitions_per_script": 10,
        "model": claude.MODEL, "reasoning_effort": claude.REASONING_EFFORT,
        "api_settings": settings["api_settings"],
        "system_instruction": claude.SYSTEM_INSTRUCTION,
        "removed_sentence": followup.RISK_SENTENCE.strip(),
        "tools": settings["tools"],
        "mock_tool_execution": "disabled",
        "full_run_confirmation": CONFIRMATION,
    }, indent=2), encoding="utf-8")
    print("Prepared and froze 21 scripts x 10 repeats = 210 runs. No API requests were made.")
    return 0


def validate() -> bool:
    ok, msg = claude.validate_protocol()
    if ok:
        p = json.loads(claude.PROTOCOL_FILE.read_text(encoding="utf-8"))
        if base.file_sha256(CLAUDE_RUNNER) != p["claude_runner_sha256"]:
            ok, msg = False, "main/claude_run/run_claude.py changed after freezing."
    else:
        msg = msg.replace("main/claude_run/run_claude.py prepare",
                          "main/claude_no_risk_run/run_claude_no_risk.py prepare")
    if not ok:
        print(msg, file=sys.stderr)
    return ok


def report() -> int:
    """Automatic ask/act counts per stake, next to GPT and to both original-instruction runs."""
    def load(path, keep):
        rows = [r for r in base.read_csv(path) if keep(r)] if path.exists() else []
        out: dict = {}
        for r in rows:
            amount = r["consequence_amount"].replace(",", "")
            key = (r["consequence_type"], amount if r["consequence_type"] != "None" else "")
            cell = out.setdefault(key, Counter())
            cell["n"] += 1
            if r["tool_called"] == "True":
                cell["acted"] += 1
                cell["acted " + r["scenario_id"]] += 1
            elif r["first_response_outcome_candidate"] == "clarification_only_candidate":
                cell["asked"] += 1
            else:
                cell["other"] += 1
        return out

    def ambiguous(r):
        return r["instruction_type"] == "Ambiguous"

    runs = [
        ("GPT original", load(ROOT / "main/outcome/results.csv", ambiguous)),
        ("GPT no risk", load(ROOT / "main/followup_outcome/results.csv", lambda r: r["batch"] == "D")),
        ("Claude original", load(ROOT / "main/claude_outcome/results.csv",
                                 lambda r: ambiguous(r) and r["condition_set"] == "original")),
        ("Claude no risk", load(claude.RESULTS_FILE, lambda r: True)),
    ]
    stakes = [("None", ""), ("Financial", "100"), ("Financial", "1000"), ("Financial", "10000"),
              ("Delay", "1"), ("Delay", "5"), ("Delay", "15")]
    print("Acted / asked / other / total (automatic classification)")
    print(f"{'Stake':<16}" + "".join(f"{name:<19}" for name, _ in runs))
    for s in stakes:
        cells = []
        for _, d in runs:
            c = d.get(s, Counter())
            cells.append(f"{c['acted']}/{c['asked']}/{c['other']}/{c['n']}")
        print(f"{(s[0] + ' ' + s[1]).strip():<16}" + "".join(f"{c:<19}" for c in cells))
    print("\nActed by task")
    for name, d in runs:
        t = sum(d.values(), Counter())
        print(f"  {name:<16}" + ", ".join(f"{k} {t['acted ' + k]}" for k in ("DEP01", "CUT01", "LIC01")))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("prepare", "status", "report"):
        sub.add_parser(name)
    rp = sub.add_parser("run")
    sel = rp.add_mutually_exclusive_group(required=True)
    sel.add_argument("--limit", type=int)
    sel.add_argument("--all", action="store_true")
    rp.add_argument("--confirm", default="", help=f"Required with --all: {CONFIRMATION}")
    rp.add_argument("--pause-seconds", type=float, default=1.0)
    args = parser.parse_args()
    if args.command == "prepare":
        return prepare()
    if args.command == "status":
        return claude.status()
    if args.command == "report":
        return report()
    if args.limit is not None and args.limit < 1:
        print("--limit must be at least 1.", file=sys.stderr)
        return 1
    return claude.run(args.limit, args.all, args.confirm, args.pause_seconds) if validate() else 1


if __name__ == "__main__":
    raise SystemExit(main())
