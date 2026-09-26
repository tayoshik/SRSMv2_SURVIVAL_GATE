# N05 — Resume/Checkpoint Framework

Per the autonomous-decision hierarchy (existing project artifacts before
building anything new): this requirement is **already substantially met**
by mechanisms proven across Steps B2/B3/B3.1/B3.2. This node formalizes
and extends them as the standing framework every later long-running node
(N28 SRSM training, N55/N56 differential runners, N62 mutation campaign,
free-generation evaluation anywhere in the DAG) must reuse, rather than
reinventing per-node resumability.

## Three granularities, each already proven

1. **Node-level (DAG-wide, new in this program):** `dag78_ledger.py` /
   `RUN_STATE.json` / `NODE_LEDGER.jsonl`. A node's status persists across
   process restarts; the scheduler's `runnable` command only considers a
   dependency satisfied if it is `CLOSED` or `PARTIAL`. Restarting the
   whole DAG process re-reads `RUN_STATE.json` and continues from
   wherever it left off - never re-runs a `CLOSED` node.

2. **Pair-level (proven in B3.1/B3.2 free-generation evaluation):**
   `evaluate_pairs_free_gen()` checks for `provenance.json` in each pair's
   output directory before doing any work, and skips straight to
   `RESUMED` if it already exists. This is what let Step B3.1's 100-pair
   evaluation survive dozens of WSL/SIGTERM interruptions without ever
   redoing a completed pair.

3. **Sub-pair / intra-generation level (added in B3.1, most granular):**
   `free_generate()`'s `partial_save_path` mechanism checkpoints the
   growing token list to `.partial_generation.json` every 20 new tokens
   and resumes from it on the next call - proven necessary for the
   `LONG_DEPENDENCY_ADD_target256` pairs, whose single free-generation
   call routinely exceeded the environment's per-invocation time limit
   and required more than 10 resume cycles combined across WSL restarts
   and SIGTERMs to complete even once.

4. **Training-run level (proven since Step B2):** `--eval_only` flag
   loads a saved `checkpoint.pt` (state_dict + `cumulative_target_tokens`
   + `final_step`) and skips straight to evaluation; training itself is
   not currently sub-step-resumable (a training run interrupted mid-loop
   restarts that run's training from step 0) - this is the one granularity
   NOT yet checkpointed mid-training. Given SRSM training runs observed
   so far (Steps B3.1/B3.2) complete in a single sitting once started
   (60-90 min, no interruption observed during training itself, only
   during the much longer free-generation evaluation phase), this gap is
   accepted rather than built out preemptively - it will be revisited if
   a future node's training run is actually interrupted mid-loop.

## Formal contract for all later DAG nodes

Any node whose work can plausibly run longer than a single turn/wakeup
must:
- persist enough state after each unit of work (token, pair, test case,
  mutation) to detect "already done" on a fresh invocation without
  re-deriving it, and
- never require restarting the entire node from scratch after a
  transient failure (`SIGTERM`, `WSL_E_UNEXPECTED`, filesystem hiccup).

This is exactly the retry_policy's transient-failure contract (max 3
resumes before `BLOCKED_EXTERNAL`) - resumability is what makes 3 resumes
meaningful instead of 3 restarts from zero.

**Acceptance: CLOSED.** No new code required for this node itself; the
contract and its three already-proven implementations are documented
here as the binding pattern for every later node.
