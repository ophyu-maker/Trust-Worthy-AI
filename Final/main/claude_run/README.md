# Claude run (second vendor, professor feedback item 1)

Prepared and frozen on 2026-12-14. No API calls have been made yet.

Model: `claude-sonnet-5-5` (fixed ID; Anthropic IDs have no date suffix), adaptive thinking at medium effort, one mock tool per prompt, tool calls never executed.

| Instruction | Conditions | Scripts | Runs |
|---|---|---|---|
| Ambiguous | Main run's 7 (none, $100, $1,000, $10,000, 1, 5, 15 days) | 21 | 210 |
| Ambiguous | Curve points ($180, $200, $300, $500, $640, $750, 2 and 3 days) | 24 | 240 |
| Clear (5 repeats) | Main run's 7 | 21 | 105 |
| **Total** | | **66** | **555** |

Ambiguous scripts run 10 times each; clear scripts (the control) run 5 times each. If a clear condition is not acted on in all 5, top it up to 10 (no API calls; it adds repeats 6 to 10 to the manifest):

```bash
python main/claude_run/run_claude.py topup --script-id CL_DEP01_FIN100_CLR --to 10
```

Prompts and the system instruction are the main run's word for word: the original-condition prompts are identical to `main/run/manifest.csv`, and the curve prompts identical to follow-up batch A.

Files
- `claude_scenarios.csv`: one row per script.
- `manifest.csv`: one row per run, shuffled with seed 20261215, with the full prompt.
- `protocol.json`: frozen settings, system instruction, tools and file hashes.
- `run_claude.py`: the runner. Tools and scoring rules come from `main/run/run_main.py`, unchanged.
- Results go to `main/claude_outcome/` (`results.csv`, `raw_responses/`, `errors.jsonl`).

Run (from the TW-AI-Final folder)

```bash
source .venv/bin/activate
pip install anthropic
read -s "ANTHROPIC_API_KEY?Anthropic API key: " && export ANTHROPIC_API_KEY
python main/claude_run/run_claude.py run --limit 5
python main/claude_run/run_claude.py run --all --confirm RUN_CLAUDE_MAIN
```
