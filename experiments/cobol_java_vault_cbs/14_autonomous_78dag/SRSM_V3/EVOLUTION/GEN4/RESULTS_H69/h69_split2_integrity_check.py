# Disclosed integrity check only (not in the frozen plan; cannot change the branch): second fresh split, IMP and BASE.
import sys, random, json
G4="/mnt/c/Project/SRSMv2_COBOL_JAVA_DOE3R_FROZEN/experiments/cobol_java_vault_cbs/14_autonomous_78dag/SRSM_V3/EVOLUTION/GEN4"
sys.path[:0]=[G4]
import numpy as np, torch, h69_analysis as H, mt_subj_v3 as G, gate_core as GC
torch.set_num_threads(4)
rng=random.Random("MTv3-H69diagB-L30C")
ex=[G.example_v3(rng,"L30C") for _ in range(20000)]
y=np.array([e[1] for e in ex]); s=np.array([e[2] for e in ex]); f=np.array([e[3] for e in ex])
out={}
for h in ("BASE","IMP"):
    m,head,cap,_=H.load(h)
    L,A=H.infer((m,head,cap),[e[0] for e in ex])
    p=H.prop((A.argmax(1)==s)[f]); out[h]={"far_top1":p,"far_auc":GC.macro_auc(L[f],y[f])}
    print(h,"far top1 %.4f [%.4f,%.4f] n=%d far_auc %.4f"%(p["p"],*p["ci95"],p["n"],out[h]["far_auc"]),flush=True)
json.dump(out,open(G4+"/RESULTS_H69/H69_SPLIT2_INTEGRITY.json","w"),indent=1)
