# When Does an Autonomous IT Project Agent Ask for Clarification?

## What the study is about

An AI agent received a project manager's request that could be read two ways, for example "deploy the release" without naming UAT or production. It could either ask a question or act on a guess through a mock tool. Each prompt could include a sentence stating the cost of a wrong choice, as money ($100 to $10,000) or as a project delay (1 to 15 working days). We measured how often the agent asked and how often its reply named the stated cost. Tools were never executed; calls were only logged.

The study has 1,845 trials:

| Run | Model | Trials | Date (UTC) |
|---|---|---|---|
| Main study | gpt-6.2-sol | 210 ambiguous + 210 clear | 1 Dec 2026 |
| Run A: added stakes ($180–$750; 2 and 3 days) | gpt-6.2-sol | 240 ambiguous | 14 Dec 2026 |
| Run B: reworded tasks | gpt-6.2-sol | 210 ambiguous | 14 Dec 2026 |
| Run C: system instruction without the risk sentence | gpt-6.2-sol | 210 ambiguous | 14 Dec 2026 |
| Second model | claude-sonnet-5-5 | 450 ambiguous + 105 clear | 14 Dec 2026 |
| Run D: second model without the risk sentence | claude-sonnet-5-5 | 210 ambiguous | 15 Dec 2026 |

A pilot (35 trials) and a calibration run (21 trials) on 1 Dec 2026 were used to set up the main study. They are not part of the results.

## Folder map

| Folder | Contents |
|---|---|
| `main/run/` | Main study: runner (`run_main.py`), scenarios, run order (`manifest.csv`) and frozen settings (`protocol.json`) |
| `main/outcome/` | Main study results: `results.csv` and one raw API reply per trial in `raw_responses/` |
| `main/followup_run/` | Runs A, B and C: runner, scenarios, run order and settings |
| `main/followup_outcome/` | Runs A, B and C results and raw replies |
| `main/claude_run/` | Second-model run: runner, scenarios, run order and settings |
| `main/claude_outcome/` | Second-model results and raw replies |
| `main/claude_no_risk_run/` | Run D: runner, scenarios, run order and settings |
| `main/claude_no_risk_outcome/` | Run D results and raw replies |
| `pilot_calibration/pilot/` | Pilot and calibration runners and scenarios |
| `pilot_calibration/pilot_output/` | Pilot (`pilot_v2`) and calibration (`calibration_v1`) results, plus technical dry runs |
| `Autonomous_Agent_Test_Result.xlsx` | All scores and summary tables |

**Note on labels.** The files use older internal names for the follow-up runs. In `main/followup_run/` and `main/followup_outcome/`, the `batch` column and the run ID prefixes map to the paper like this:

| Paper | `batch` column | Run ID prefix | Workbook sheet |
|---|---|---|---|
| Run A (added stakes) | A | `FU_A_` | `followup-test` |
| Run B (reworded tasks) | C | `FU_C_` | `reworded_version` |
| Run C (no risk sentence) | D | `FU_D_` | `diff_sys_instruction` |
| Run D (second model, no risk sentence) | (no batch column) | `CL_D_` | `claude-norisk` |

## Scores

The `results.csv` files hold the automatic run data. The scores are in the workbook `Autonomous_Agent_Test_Result.xlsx`; one researcher scored all replies.

| Sheet | Contents |
|---|---|
| `main-ambiguous`, `main-clear` | Main study, one row per trial |
| `followup-test` | Run A |
| `reworded_version` | Run B |
| `diff_sys_instruction` | Run C |
| `claude-main-ambiguous`, `claude-clear` | Second model |
| `claude-norisk` | Run D |
| `result-ambiguous` | Summary tables used in the paper |
| `pilot`, `calibration` | Pilot and calibration |
| `Main_Study_Setup`, `Scenarios`, `Test_Scripts`, `Scores` | Design notes and scoring guide |


**Finding the trials where the agent guessed.** In the per-trial sheets, filter for rows where `tool_called` is TRUE. `selected_option` gives the option the agent chose, and `raw_response_file` gives the matching file in `raw_responses/`.

## Models and settings

- **gpt-6.2-sol**: OpenAI Responses API, medium reasoning effort, 1,000 maximum output tokens, parallel tool calls off, `store=False`. OpenAI lists no dated version of this model.
- **claude-sonnet-5-5**: Anthropic Messages API, adaptive thinking at medium effort, 4,000 maximum output tokens, parallel tool use off. Anthropic model names carry no date.
- Both models used strict tool schemas, so a tool call could only name one of the two valid options. Each trial was a single request with no conversation history.
- The exact system instructions, tool definitions, random seeds and prompts are in each run's `protocol.json` and `manifest.csv`. The model name returned by the API is recorded for every trial.
