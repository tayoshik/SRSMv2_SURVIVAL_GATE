# EV01 — Architecture Map (source code is the authority)

**Shared skeleton (all arms).** `SafetyGatedSRSM` (`11_tools/n29_safe01_model.py`) with `SRSMConfigPresets.tiny()`:
- d_model 256, 4 layers, 4 heads, d_ff 1024;
- character tokenizer (1 char = 1 position);
- learned absolute position embedding (`model.py`: `nn.Embedding(2048, d_model)`), plus token embedding;
- decision heads: safety (SAFE / NOT_SAFE) and substage (CORRECT / OPEN), plus pointer heads, read at the last position.
- Training objective: the sum of cross-entropies (`n29_safe01_train.training_step`).
- Only `block.attention` differs between arms.

| Component | S\* (`attention.py`, `regularity_monitor.py`, `renewal_kernel.py`, `k41_scaling.py`, `leray_hopf.py`) | SF2 (`SF2/srsm_sf2_attention.py`, v1 `dd5e6bd`) | T_local / T_global (`n29_transformer_control_attention.py`) |
|---|---|---|---|
| Local processing | none explicit: only self + renewal events | causal window w = 16 | causal window 16 / MAX_LEN+1 |
| Regularity | RegularityMonitor: causal *prefix FFT* per position → Q(i), τ(i), laminar = Q ≤ ε\*. Cost O(T²·log T·D) | streaming Q_t = w_g·‖Δh‖² + w_f·‖h − EMA(h)‖²; laminar = sigmoid((ε\* − Q)/σ). EMA is computed as a **dense T×T matrix** | — |
| Event selection | **content-independent**: laminar tokens are events; each query sees the **last k = 16 events** (recency) + self | **learned, query-independent salience** sal_j = ⟨a, h_j⟩·laminar_j; each query takes the top-k (16) most salient far positions outside its window | none (all in window) |
| Remote routing | renewal mask (dense [B,1,T,T] bool, Python loop over events) | top-k over a dense [B,T,T] candidate matrix; far keys get the salience as an additive bias and a **global scalar** far gate sigmoid(far_gate) | dense window mask |
| Positional bias | K41 power-law distance bias | none beyond the absolute embedding | none beyond the absolute embedding |
| Normalization | shifted-L1 (softmax-free) + Leray-Hopf peak cap (η) | shifted-L1 positive channel; peak cap (η = 0.05) | softmax |
| Signed evidence | none | signed channel: raw scores / L1 norm (can be negative), mixed by a learned per-head scalar sigmoid(mix) | none |
| Dual channels | none | positive (shifted-L1) + signed, convex mix per head | none |
| State memory | none | gated linear recurrence m_t = (1 − g_t)m_{t−1} + g_t u_t, g_t = sigmoid(W_g h_t)·laminar_t; computed as a **dense T×T kernel** | none |
| Effective compute | O(T²) masks + O(T² log T·D) FFT | **O(T²)** everywhere: dense scores, mask, EMA, state kernel | O(T²) (T_local masks a dense matrix too) |

## Facts the names do not reveal

1. **No SRSM-family arm is actually sparse in compute.** S\* and SF2 both materialise full T×T score matrices and only *mask* them.
   - The "O(kN)" claim in the S\* docstring describes the *pattern*, not the implementation.
   - At 1443 positions (DOE-N1 smoke, 1 thread, machine under load), median eval latency was T_global 0.53 s, T_local 0.88 s and SF2 4.56 s.
2. **SF2 salience is query-independent.** Every query position ranks far keys by the same scalar ⟨a, h_j⟩, so the top-k set changes only through the causal and window constraints.
   - SF2 cannot pick *different* far evidence for different questions (for example, a different subject) within one layer.
   - Only a later layer, after information has mixed, can change this.
3. **Because the salience is query-independent, top-k is streamable.** The k most salient keys of a prefix can be maintained incrementally (running top-k). An SF2-equivalent forward could therefore cost O(T·(w + k)) instead of O(T²): an untapped cost niche.
4. **The far gate is one global scalar per layer.** The share of far mass does not depend on the query or on local confidence, so there is no "retrieve only when needed" behaviour.
5. **Top-k selection gives no gradient to unselected keys.** A relevant far event is learned only if it is already in the top-k: an exploration bottleneck (compare the SF2 v0 failures on E02, fixed only by initialisation).
6. **S\* has no local window.** Each position sees only itself and the last 16 laminar events, so adjacent-character composition (reading a 6-character event line) depends on those characters being "laminar".
