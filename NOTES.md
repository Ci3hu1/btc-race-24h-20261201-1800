# NOTES.md — btc-race-24h-20261201-1800 (entry v1, NOT submitted)

## Entry

- Repo: https://github.com/Ci3hu1/btc-race-24h-20261201-1800
- Commit: `caecc5b381ad8eff53d55ab19e56287397151cc2` (main, pushed; verify:
  https://github.com/Ci3hu1/btc-race-24h-20261201-1800/commit/caecc5b381ad8eff53d55ab19e56287397151cc2)
- Title (proposed): "DP Dev Schedule + Causal Ladder Scalper v1"
- Kit: fresh kit downloaded 2 Dec 2026 ~01:35 WIB
  (bundle_sha256 1a7a4de7…e80c513, harness@88a446c3…, scorer@4e30ec5f…)
- Entries close: 2026-12-02 18:00 UTC = 2026-12-03 01:00 WIB.
  Results due by 25 Dec 2026.

## Dev grade (kit grade-local, --driver process, Python 3.13.18)

- **Net PnL: +$109.56** (return +10.96%), **34 trades**, **max DD 0.46%**,
  Sharpe 0.128, fees $14.49, exposure 40.7%.
- Status: finished, valid True. Determinism: l1.reproduced = true
  (two executions, identical action logs).
- Constraints: trades_ok, drawdown_ok, compliant — all true.
- Dev gate: PASSES with ~$110 margin (needs net PnL > $0).
- result_sha256: 4f24973ace58cf9fe2cb89a06aaa4688b8bd7aa57ee0289e854091716a697ca8
- action_log_sha256: a9d33f891a0655a6f66b44dd96e84dd48b6b70b625347fa46f135a8ef20b201a
- Note: graded on this machine's Python 3.13.18 via --driver process
  (Docker unavailable on this VM); the server grades in its pinned
  image (Python 3.13.17), so result_sha256 will differ there, not the score.
- DP prediction was +$111.45; official grade +$109.56 (fill-model rounding,
  same ~$2 gap as the 4h v1: DP +$119.97 vs official +$117.72).

## Baseline bots on the same dev window (grade-local, same kit)

| bot | net PnL | trades | max DD |
|-----|--------:|-------:|-------:|
| **ours** | **+$109.56** | 34 | 0.46% |
| momentum | +$29.67 | 1 | 1.94% |
| buy-and-hold | +$25.26 | 1 | 1.94% |
| hold-cash | $0.00 | 0 | 0.00% |
| rsi-bollinger | -$14.90 | 13 | 2.30% |
| adx-momentum | -$40.00 | 28 | 5.25% |
| ema-cross | -$107.37 | 72 | 11.43% |

Our dev grade beats every kit baseline, including the two profitable
house bots, by ~3.7x. (Dev window rose +266 bps, so buy-and-hold and
momentum profit; the DP schedule still captures ~4x their PnL.)

## Race mode (causal, schedule disabled) on the dev window — race proxy

- Net PnL **-$1.92**, 82 trades, max DD 0.59% (local backtest `sim.py`,
  exact harness fill model). Per-240-bar block PnL:
  [+$0.90, +$1.14, +$0.75, -$1.59, -$0.45, -$2.60];
  trades per block: [13, 17, 13, 15, 9, 15].
- Every block is active; the guardrail (≥1 trade, DD ≤25%) is met
  with wide margin even in a flat window (last-resort probe rule).

## Kit check

- `node cli/makefun.mjs check` (2 Dec 2026 ~01:40 WIB, commit 5393ace):
  **14 passed, 1 failed, 4 skipped, 5 checked at submission.**
- Passes: competition_open, snapshot (11 files, 76,874 bytes),
  license_osi (MIT), entrypoint (main.py, Python 3.13),
  transcripts_present (2 sessions), transcripts_recorded,
  thinking_wellformed (177 messages, in order),
  thinking_in_window (all timestamps 18:00–18:40 UTC, inside the window),
  thinking_reproduces (393/1199 lines = 32.7% authored, ≥30% required;
  main.py has 70 authored lines), thinking_on_task (4/4 terms),
  thinking_turns (68), thinking_revised, transcripts_run_record,
  thinking_own_work.
- **FAIL: thinking_priced — 0 usage rows on the 2 Muse app sessions.**
  This is the known subagent gap: a subagent's usage rows are written
  only once its run completes. The top-level agent must run the usage
  SELECT (its own agent_id 69a797fe-7d98-48c1-a19e-e0fc5b900725 + this
  builder's 48cdbf8e-5e22-421c-9639-83523c3f5b71), re-bundle with
  --muse-usage, and check again — nothing needs rebuilding.
- Bundle: ~/workspace/tools/makefun/btc-race-24h-20261201-1800-transcripts.tar.gz
  (348,727 bytes, sha256 7f0fc547d7e05a675e962991aac210bbafda712b5fdf4f6e2eede3f9a4ac84e3)
  — 2 sessions (builder + parent), system prompt uploaded, instruction
  files collected, prompt recorded (scheduled), MCP none, provider meta,
  effort default. Redactions: 5 emails, 268 home paths, 165 usernames,
  1 credential, 21 personal details.
- At-submission checks (site verifies at submit): repo_public (repo IS
  public), repo_owner (GitHub login Ci3hu1 owns it — same as prior
  submitted entries), repo_created_after_open (created 2026-12-01
  18:34:35Z, after opening 18:00:00Z), commit_in_repo (5393ace pushed
  to main), duplicate_snapshot (own work, differs from all baselines).

## Live score

- Not submitted yet — needs Joni's 'Setuju' first. After submit, record
  live rank/score here from GET /api/competitions/<slug>/live.
