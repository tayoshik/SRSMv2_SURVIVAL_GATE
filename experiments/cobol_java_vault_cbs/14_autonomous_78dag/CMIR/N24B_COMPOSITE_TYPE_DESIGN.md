# N24B — Composite/Group/OCCURS/REDEFINES Representation Design

Extends the CMIR delta (`CMIR_DAG_EXTENSION_DELTA.md`), never touching
frozen v0.1. Designed against **all real examples in the corpus**,
inspected before writing any schema (per B02) - not invented ahead of
evidence.

## 1. Real evidence this design is built from (B01/B02)

- **119 group-header field instances** (76 unique names across
  programs), nesting depth 0 (62), 1 (55), 2 (2) - dots in `fq_name`.
  No depth > 2 observed.
- **2 real group-level OCCURS** (array-of-record, not array-of-scalar):
  `CTR-RECORD.CTR-ACCOUNT-INFO.CTR-ACCOUNTS OCCURS 10` and
  `WS-WATCH-LIST.WS-WATCH-TABLE.WS-WATCH-ITEM OCCURS 5` (itself
  containing 2 STRING subfields, `WS-WATCH-NAME`/`WS-WATCH-LST`).
- **This is exactly why N21's `WS-WATCH-NAME(WS-IDX)` failed**: real
  usage indexes the ENCLOSING array (`WS-WATCH-ITEM`) and then selects a
  subfield (`WS-WATCH-NAME`) of the indexed element - not a flat
  `ARRAYNAME(index)` pattern N20/N21's scalar `array_names` set can
  resolve. Confirmed by direct inspection, not inferred.
- **4 real REDEFINES**, two distinct shapes:
  - group-redefines-group-with-OCCURS: `WS-HOLIDAY-ENTRY REDEFINES
    WS-HOLIDAYS` (33 literal `FILLER VALUE <date>` constants,
    reinterpreted as an indexable `OCCURS 33` array of the same bytes -
    a real, principled COBOL idiom: initialize by literal, access by
    index).
  - scalar-redefined-by-group: `WS-NEXT-STMT-PARTS REDEFINES
    WS-NEXT-STMT-DATE` (one 8-digit `PIC 9(8)` date reinterpreted as 3
    sub-fields YYYY/MM/DD over the same 8 digits).
- **OCCURS DEPENDING ON (ODO)**: 0 occurrences, verified by exhaustive
  grep across `src/*.cob` and `copybooks/*.cpy`. Per B01: **`ODO = OPEN
  / NOT_REQUIRED_BY_CURRENT_CORPUS`** - not designed for, not invented.
- **Qualified names (`OF`/`IN`)**: 0 occurrences in source syntax
  (matches N09's earlier finding of 0 bare-name collisions within any
  single program - qualification was never syntactically needed).
  `fq_name` (already computed by N09 for every field) already serves as
  the internal qualified representation B01 requires; no new source
  syntax needs modeling.
- **Illegal-combination check**: 0 real fields combine 88-level+OCCURS,
  REDEFINES+OCCURS, or 88-level+REDEFINES - checked exhaustively before
  writing the validator rules in section 4, so those rules are
  confirmed not to reject anything real.

## 2. Minimum compatible extension (B02 - extend, don't replace)

Four new CMIR productions, added to the existing delta:

```
group_decl     ::= "GROUP" NAME ("REDEFINES" NAME)? ("OCCURS" INT)? member*
                    "END_GROUP"
member         ::= var_decl | array_decl | const88_decl | group_decl
qualified_ref  ::= NAME ("." NAME)*      -- internal only; matches fq_name,
                                              no new source syntax since 0 real
                                              qualification exists
array_of_group_ref ::= "ARRAY_GROUP_REF" NAME "INDEX" operand "FIELD" NAME
                    -- resolves e.g. WS-WATCH-NAME(WS-IDX) to: index into the
                       enclosing OCCURS group, then select the named subfield
overlay        ::= "OVERLAYS" NAME         -- attached to group_decl/var_decl;
                    records same-bytes-as relationship distinct from a
                    normal REDEFINES-as-independent-field misreading
```

`group_decl` directly represents a PIC-less header with ordered
`member*` children - this is the core fix for the 119 group instances
N20 could only mark `OPEN`. Nesting to depth 2 is handled by `group_decl`
containing `group_decl` (recursion), matching the real max depth
observed - no depth limit is hard-coded, but no real case exceeds 2.

## 3. Required semantic contract fields (B03)

Every `group_decl`/member carries, at minimum:

```
{ "node_id": <stable>, "src_id": <N07 file-level id>, "name": <bare>,
  "fq_name": <qualified path>, "parent": <fq_name or null>,
  "child_order": [<fq_name>, ...], "pic": <if scalar, else null>,
  "occurs": <int or null>, "redefines": <target fq_name or null>,
  "overlay_kind": "SCALAR_TABLE_INIT" | "SCALAR_REINTERPRET" | null,
  "source_span": {"file": ..., "start_line": ..., "end_line": ...} }
```

`overlay_kind` records REDEFINES *intent* (distinguishing the two real
shapes in section 1) without yet claiming runtime alias semantics - see
section 5/B06.

## 4. Node-kind distinction and validator rules (B04)

Four distinct kinds, never conflated:

```
SCALAR        - has pic, no occurs, no redefines, level != 88
GROUP         - pic is null, has member* children
ARRAY         - has occurs (scalar array_decl OR group_decl with occurs -
                the array element type is either kind)
REDEFINED_VIEW - has redefines set (the overlay target), regardless of
                whether the view itself is SCALAR or GROUP
```

Validator rules (all confirmed to reject 0 real fields, per section 1's
check):

```
V1: a field with level==88 (condition-name) MUST NOT also have occurs
    or redefines set.
V2: a field with redefines set MUST NOT also have occurs set directly
    on itself (an OCCURS belongs to the overlaid GROUP's own member,
    not doubly to the REDEFINES declaration) - the 2 real cases put
    OCCURS on a MEMBER of the redefining group, not on the REDEFINES
    line itself; verified against both real examples in section 1.
V3: array_of_group_ref's INDEX operand must resolve within the
    enclosing OCCURS bound where staticaly determinable; out-of-range
    literal indices are a validator error, not a runtime concern.
```

## 5. OCCURS re-verification (B05) and REDEFINES three-tier evidence (B06)

See `n24b_composite_type_mapper.py` and its output
`N24B_composite_mapping.json` for the actual re-run. Summary:

- **OCCURS**: both real group-OCCURS cases (`CTR-ACCOUNTS`,
  `WS-WATCH-ITEM`) now parse/canonicalize/validate as `group_decl` with
  `occurs` set - representable. The two real STATEMENT-LEVEL usages
  (`WS-WATCH-NAME(WS-IDX)`, `WS-WATCH-LST(WS-IDX)` as MOVE/FUNCTION-arg
  operands) are mapped via the new `array_of_group_ref` production -
  **this is a schema-level representability claim, not yet a full
  statement-parser integration** (N21/N22 would need to be extended to
  emit `array_of_group_ref` for this exact pattern; not done in N24B,
  tracked as a follow-up, not silently claimed done).
- **REDEFINES three-tier evidence, per field:**
  1. *Syntactically represented*: YES, all 4 (the `redefines` field
     already existed since N20).
  2. *Storage relation represented*: YES, all 4, via the new `overlay`
     production and `overlay_kind` classification (section 1's two
     shapes) - this is new in N24B.
  3. *Runtime alias semantics verified*: **NO, for all 4** - no Java
     emission strategy has been designed or tested (that is Phase G's
     concern, N37-42). Explicitly left `OPEN_REDEFINES_RUNTIME_SEMANTICS`
     per instructions, not marked CLOSED.

## 6. ODO disposition (B01)

```
ODO = OPEN / NOT_REQUIRED_BY_CURRENT_CORPUS
```

0 real occurrences (exhaustive grep, section 1). No grammar was added
for it. If a future corpus (real-module scale-out, Phase L) contains a
real ODO case, this must be revisited then - not designed speculatively
now.
