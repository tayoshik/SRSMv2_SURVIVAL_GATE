# SRSM-v3 artifacts

- `SRSM_V3_ARCHITECTURE.md`: evidence-bounded architecture and operating policy.
- `context_query.schema.json`: machine-readable input contract.
- `context_controller.py`: deterministic LOCAL/P3_BUNDLED/CLOSURE/OPEN router.
- `validation_scenarios.jsonl`: frozen scenarios derived from D079, D080, D082, and D084.
- `test_context_controller.py`: routing, OPEN, safety, and validation checks.
- `ROADMAP.json`: overlay work plan; the top-level 79-node DAG is unchanged.
- `X22_SPECIALIST_REGISTRY.json`: 22 logical specialist roles, readiness, and failure-mode ownership.
- `X22_SOFTMAXFREE_FAMILY.json`: X05 Softmax control and the seven X06-X12 SoftmaxFree role/formula mappings.
- `X22_06_STATIC_DOE_PREREG.json`: frozen 8-variant by 22-condition static DOE contract.
- `x22_06_static_doe.py`: reproducible 176-cell static runner, complementarity matrix, and Kill Rule.
- `X22_06_STATIC_DOE_RESULT.json` / `X22_06_STATIC_DOE_REPORT.md`: raw static result and scoped interpretation.
- `DOE_X22_COMP_RESEARCH_CHARTER.json` / `.md`: formal failure-region complementarity thesis, metrics, stages, and outcome patterns.
- `derive_x22_comp_stage1.py` / `DOE_X22_COMP_STAGE1_DERIVED.json`: reproducible F05, Ri, FRR, UR, and rescue-region redundancy analysis.
- `DOE_X22_COMP_STAGE2_PREREG.json` / `.md`: gated dynamic failure-region replication protocol; no dynamic result yet.
- `check_x22_comp_stage2_readiness.py`: fail-closed gate and parameter-freeze audit for Stage 2 execution.
- `X22_ARCHITECTURE.md`: sparse complementary-portfolio and non-majority arbitration design.
- `X22_EVALUATION_CONTRACT.json`: frozen stages, metrics, and prohibitions for future predictive DOE.
- `x22_portfolio.py`: reference router, X22 arbiter, diversity matrix, and kill rule.
- `test_x22_portfolio.py`: registry, routing, arbitration, and complementarity checks.

Run the checks from this directory:

```powershell
py -3 -m unittest -v test_context_controller.py test_x22_portfolio.py test_x22_06_static_doe.py test_doe_x22_comp_contract.py
```

Run one query:

```powershell
py -3 context_controller.py query.json --output route.json
```
