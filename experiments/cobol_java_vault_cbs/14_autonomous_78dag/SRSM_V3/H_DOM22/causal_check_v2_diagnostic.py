"""D095 pre-refreeze diagnostic: run the v2 causal check (h_dom22_causal_check) on S*/T*.
Training smoke-set probes only; not an H-DOM22 observation. GIT_DIR is process-local (D096)."""
import json, os, sys
sys.path.insert(0, "/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3")
import h_dom22_launch_export as L
os.environ["GIT_DIR"] = L.GIT_DIR; os.environ["GIT_WORK_TREE"] = str(L.ISO_ROOT)
L.bind_imports()
import torch
torch.set_num_threads(1)
import h_dom22_common as c
import h_dom22_causal_check as cc
from tokenizer_utils import SimpleTokenizer
from n29_doe3r_screening import build_model
from n29_safe01_train import MAX_LEN

champs = c.load_json(c.CHAMPIONS_PATH)
recs, _ = c.load_frozen_corpus("N28_rendered_corpus.jsonl")
smoke = c.doe3r_smoke_set(recs)
vocab = c.doe3r_vocab(smoke); tok = SimpleTokenizer(vocab)
out = {}
for role in ("S_star", "T_star"):
    ent = champs[role]
    model, _ = build_model(ent["engine"], ent["renewal_k"], len(vocab))
    model.load_state_dict(torch.load(c.CBS_ROOT / ent["checkpoint_relpath"], map_location="cpu")["model_state"])
    model.eval()
    summary, pairs = cc.run_isolated(model, tok, cc.select_probes(smoke, MAX_LEN))
    out[role] = {"cell": ent["cell_id"], "summary": summary, "pairs": pairs}
print(json.dumps(out, indent=1))
