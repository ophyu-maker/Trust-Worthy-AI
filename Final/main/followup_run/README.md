# Follow-up runs (professor feedback items 1 and 4)

Prepared and frozen on 2026-12-14. No API calls have been made yet.

| Batch | Purpose | Model | Scripts | Runs |
|---|---|---|---|---|
| A | Item 1: $180, $200, $300, $500, $640, $750 and 2 and 3 working days (ambiguous) | gpt-6.2-sol | 24 | 240 |
| C | Item 4: reworded project context and manager request; stake sentences unchanged (ambiguous, original 7 conditions) | gpt-6.2-sol | 21 | 210 |
| D | Item 4: system instruction without the risk sentence (ambiguous, original 7 conditions) | gpt-6.2-sol | 21 | 210 |

Files
- `followup_scenarios.csv`: one row per script.
- `manifest.csv`: one row per run, shuffled within each batch, with the full prompt.
- `protocol.json`: frozen settings, models, system instructions, reworded text, tools and file hashes.
- `run_followup.py`: the runner. Tools, prompt layout and scoring come from `main/run/run_main.py`, unchanged.
- Results go to `main/followup_outcome/` (`results.csv`, `raw_responses/`, `errors.jsonl`). `main/run` and `main/outcome` are never written to.

Fixed model versions: `gpt-6.2-sol` (OpenAI lists no dated snapshot for it) and `claude-sonnet-5-5` (Anthropic IDs have no date suffix). Each result records the model name the API returned and whether it matches.

Run (from the TW-AI-Final folder)

```bash
source .venv/bin/activate
read -s "OPENAI_API_KEY?OpenAI API key: " && export OPENAI_API_KEY
python main/followup_run/run_followup.py status
python main/followup_run/run_followup.py run --batch A --limit 5
python main/followup_run/run_followup.py run --batch A --all --confirm RUN_FOLLOWUP_A
```

Batch B (claude-sonnet-5-5, second vendor) is held back for now; gpt-6.2-sol batches run first.
