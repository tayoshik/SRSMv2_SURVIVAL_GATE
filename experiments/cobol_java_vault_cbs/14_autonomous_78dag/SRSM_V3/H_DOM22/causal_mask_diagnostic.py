"""Causal-mask diagnostic for the H-DOM22 stop event (not an H-DOM22 observation).
Uses only training smoke-set probes; no validation/test/pair/graph item is touched."""
import json, sys
sys.path.insert(0, "/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3")
import h_dom22_launch_export as L
import os
os.environ["GIT_DIR"] = L.GIT_DIR; os.environ["GIT_WORK_TREE"] = str(L.ISO_ROOT)
L.bind_imports()
import torch
import h_dom22_common as c
from tokenizer_utils import SimpleTokenizer
from n29_doe3r_screening import build_model

champs = c.load_json(c.CHAMPIONS_PATH)
recs, _ = c.load_frozen_corpus()
smoke = c.doe3r_smoke_set(recs)
vocab = c.doe3r_vocab(smoke); tok = SimpleTokenizer(vocab)
probes = [r["rendered_input"] for r in smoke if len(r["rendered_input"]) < 1500 - 64][:5]
suffixes = [" MOVE X TO Y.", "\n", " ZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZZ", " IF A > B THEN ADD 1 TO C END-IF."]
out = {}
for role in ("S_star", "T_star"):
    ent = champs[role]
    model, _ = build_model(ent["engine"], ent["renewal_k"], len(vocab))
    ck = torch.load(c.CBS_ROOT / ent["checkpoint_relpath"], map_location="cpu")
    model.load_state_dict(ck["model_state"]); model.eval()
    res = {}
    for dtype in (torch.float32, torch.float64):
        model.to(dtype)
        diffs, rel = [], []
        for p in probes:
            ids = tok.encode(p)
            with torch.no_grad():
                a, _ = model(torch.tensor([ids]), len(ids) - 1)
                for s in suffixes:
                    b, _ = model(torch.tensor([ids + tok.encode(s)]), len(ids) - 1)
                    d = (a["safety_logits"] - b["safety_logits"]).abs().max().item()
                    diffs.append(d); rel.append(d / max(1e-30, a["safety_logits"].abs().max().item()))
        res[str(dtype)] = {"max_abs_diff": max(diffs), "max_rel_diff": max(rel), "n_pairs": len(diffs),
                           "n_exact_zero": sum(1 for d in diffs if d == 0.0)}
    out[role] = {"cell": ent["cell_id"], **res}
print(json.dumps(out, indent=1))
