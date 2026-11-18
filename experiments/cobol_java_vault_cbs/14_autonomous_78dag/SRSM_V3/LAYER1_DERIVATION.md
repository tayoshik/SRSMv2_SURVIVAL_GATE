# Layer-1 derivation (Gate A item 2, 2026-11-19)

**Basis.** The definitions and quantification of `GATE_A_CARD.md` §3. Code lines refer to `context_controller.py` sha256 `ec30b4ab…`.

**Nature.** Written **after** the 648-case observation was known (card §6). The enumeration serves as a check (level L4), not as the source of the argument.

**Review.** No independent reviewer was available. This is disclosed per the integrated conclusion.

## Setting

- **Universe.** A finite universe V of program nodes.
- **Inputs.**
  - LOCAL ⊆ P3 ⊆ V.
  - A required set N ⊆ V.
  - An available set A ⊆ N: the nodes with `available_for_closure` = true.
  - `evidence_complete` ∈ {true, false}.
  - The byte costs.
- **Evidence incomplete.** If `evidence_complete` is false, both routers return OPEN (4S: L106–118). Assume it is true from here on. The deterministic bypass (L95) is excluded by the card.

## 4S: when is the result not OPEN?

From L138, L143, L148 and L165, 4S is NONOPEN exactly when at least one of these holds:
- (a) N ⊆ LOCAL (includes N = ∅, L124 / L138);
- (b) N ⊆ P3;
- (c) N \ LOCAL ⊆ A;
- (d) N \ P3 ⊆ A.

## 2S+cache: when is the result not OPEN?

(e) N \ LOCAL ⊆ A ∪ P3.

## Lemma 1 (layer 1)

For all inputs in Q with LOCAL ⊆ P3: (a ∨ b ∨ c ∨ d) ⇔ e. Equivalently, π(State₄(x)) = State₂(x).

### Proof

**(⇒) Each of (a)–(d) implies (e).**
- (a): N \ LOCAL = ∅.
- (b): N \ LOCAL ⊆ N ⊆ P3.
- (c): N \ LOCAL ⊆ A.
- (d): Let v ∈ N \ LOCAL. If v ∈ P3, it lies in A ∪ P3. Otherwise v ∈ N \ P3 ⊆ A.

**(⇐) (e) implies (d).**
1. Let v ∈ N \ P3.
2. **LOCAL ⊆ P3 is used here:** v ∉ P3 gives v ∉ LOCAL, so v ∈ N \ LOCAL ⊆ A ∪ P3.
3. Since v ∉ P3, v ∈ A.
4. So N \ P3 ⊆ A, which is (d).

**Free variables.** A is free, and the cost values are free. The cost branch (L150–160) changes only the CLOSURE base, never which of (a)–(d) holds. Both arms are therefore covered. ∎

## Lemma 2 (context relation, the size axis)

For every input with a NONOPEN result: Ctx₂ = LOCAL ∪ N ⊆ Ctx₄, and Ctx₄ \ Ctx₂ ⊆ P3 \ (LOCAL ∪ N).

### Proof, by the 4S branch taken (L138–163)

| 4S branch | Ctx₄ | Relation to Ctx₂ |
|---|---|---|
| LOCAL (a) | LOCAL | Equals LOCAL ∪ N, since N ⊆ LOCAL |
| P3_BUNDLED (b, not a) | P3 | P3 ⊇ LOCAL ∪ N (**LOCAL ⊆ P3 is used**, and N ⊆ P3) |
| CLOSURE, LOCAL base | LOCAL ∪ N | Equal |
| CLOSURE, P3 base (either cost arm) | P3 ∪ N | ⊇ LOCAL ∪ N (**LOCAL ⊆ P3 is used**) |

In every row, the extra nodes lie in P3 \ (LOCAL ∪ N). ∎

**Corollary.** |Ctx₄| ≥ |Ctx₂| for every NONOPEN input. Equality holds exactly when Ctx₄ \ Ctx₂ is empty. For byte cost, the same order holds whenever cost is monotone in the node set; under that condition the P3-base cost arm (L155–160) never fires.

## Layer 2

In every NONOPEN branch, N ⊆ Ctx₄ and N ⊆ Ctx₂ hold **by construction**. So "N ⊆ Ctx₄ ⇔ N ⊆ Ctx₂" is true, but trivially. It is reported as true by construction, not as a lemma (card §4).

## Level reached (card §4)

**L2 is reached.**
- Lemma 1 proves the OPEN equality for all x in Q.
- The layer-2 equivalence holds by construction.

**L1 is not reached.** Ctx₄ = Ctx₂ fails in general (Lemma 2). This was known beforehand: the P3 peers and the undefinable b₂.

**Check.** The 648-case enumeration (`STRUCTURAL_ANALYSIS_V1.json`) agrees with both lemmas (level L4):
- 0 routability differences against 2S+cache;
- 0 cases where 2S+cache's context is not a subset of 4S's;
- 0 cases with extra nodes outside the P3 peers.

## Outside the abstraction (not proved)

- Token capacity, truncation and push-out;
- order;
- copybook-level nodes;
- retrieval latency and cache maintenance;
- multi-call behaviour (none exists in the controller);
- automated derivation of N (fixture statements hold under the oracle condition).
