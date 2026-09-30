# SRSM-v3 artifacts

- `SRSM_V3_ARCHITECTURE.md`: evidence-bounded architecture and operating policy.
- `context_query.schema.json`: machine-readable input contract.
- `context_controller.py`: deterministic LOCAL/P3_BUNDLED/CLOSURE/OPEN router.
- `validation_scenarios.jsonl`: frozen scenarios derived from D079, D080, D082, and D084.
- `test_context_controller.py`: routing, OPEN, safety, and validation checks.
- `ROADMAP.json`: overlay work plan; the top-level 79-node DAG is unchanged.

Run the checks from this directory:

```powershell
py -3 -m unittest -v test_context_controller.py
```

Run one query:

```powershell
py -3 context_controller.py query.json --output route.json
```
