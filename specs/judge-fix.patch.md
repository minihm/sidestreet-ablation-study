# Judge defect: the fix, as three changes

*Defect measured at `place_intel_recon` commit `24926fd`. Applied and verified on the study working copy at `place_intel_recon_studycopy`, branch `study/judge-fix`. Not applied to the product repo, which stays frozen. See `DESIGN_INPUTS.md` section 1.*

The default-to-pass is three layers deep. Each layer's default looks locally reasonable in isolation.

**Which layers actually did damage, stated precisely, because the first version of this note overstated it.** Layers 1 and 2 are the active defect: they produce `quality = 3`, a real scored value, which enters the L4b average and counts as an L4b pass. Layer 3 is real but latent: the harness computes `l4b_scored = [r for r in ok if r["l4b"] is not None]` and takes both numerator and denominator from that list, so an unscored query was dropped from the metric rather than counted as a pass. It is still wrong and still worth fixing, because it is what makes an unscored query invisible, and it would bite the moment `l4b_pass` is read anywhere else.

**What was not affected.** `overall_pass = l1_pass and l3_pass and (l0_score is None or l0_score >= 1.0)`. L4b has never been part of the overall pass criterion, so the 39/40 family of figures was never inflated by this defect. That is a separate problem, covered in `DESIGN_INPUTS.md` section 3.

## Change 1: `api/server.py`, `_run_l4b_eval` (lines 596-616)

Two edits. Raise the cap, and stop swallowing the failure.

```python
         resp = ai_client.messages.create(
             model="claude-haiku-4-5-20251001",
-            max_tokens=400,
+            max_tokens=1200,
             system=_L4B_SYSTEM,
             messages=[
                 {"role": "user", "content": user_msg},
                 {"role": "assistant", "content": "{"},
             ],
             timeout=8.0,
         )
         elapsed_ms = int((_time.monotonic() - _t0) * 1000)
+        if resp.stop_reason == "max_tokens":
+            return {"quality": None, "results": [], "adjustment_hint": None,
+                    "error": "truncated at max_tokens", "_ms": elapsed_ms}
         raw = "{" + resp.content[0].text.strip()
         result = json.loads(raw)
         result["_ms"] = elapsed_ms
         return result
-    except Exception:
-        return {"quality": 3, "results": [], "adjustment_hint": None, "_ms": 0}
+    except Exception as e:
+        return {"quality": None, "results": [], "adjustment_hint": None,
+                "error": f"{type(e).__name__}: {e}", "_ms": 0}
```

`max_tokens=1200` is sized from measurement, not guessed. At 15 venues the judge emits 383 to 466 output tokens (8 samples), so the 400 cap sits at roughly the median requirement, which is why truncation ran at 4 of 8. 1200 gives 2.6x headroom over the observed maximum. Worst-case added cost is $0.00033 per query.

The explicit `stop_reason` check matters independently of the cap. Truncated JSON usually fails to parse, but it can parse when the cut lands on a boundary, which yields a well-formed object with results silently dropped. Checking `stop_reason` catches that case; catching the parse error does not.

## Change 2: `api/server.py`, judge collection (lines 5163-5183)

```python
         try:
             _l4b_raw = _l4b_future.result(timeout=6.0)
-            l4b_quality = int(_l4b_raw.get("quality") or 3)
+            _q = _l4b_raw.get("quality")
+            l4b_quality = int(_q) if _q is not None else None
             l4b_signal = {
                 "quality": l4b_quality,
                 "results": _l4b_raw.get("results") or [],
                 "adjustment_hint": _l4b_raw.get("adjustment_hint"),
+                "error": _l4b_raw.get("error"),
             }
```

and in the outer handler, replace the silent `l4b_signal = None` so a collection timeout is distinguishable from a judge that was never asked:

```python
         except Exception as e:
-            l4b_quality = None
-            l4b_signal = None
+            l4b_quality = None
+            l4b_signal = {"quality": None, "results": [], "adjustment_hint": None,
+                          "error": f"collection failed: {type(e).__name__}"}
```

`or 3` is the second default. It fires on `None` and would also fire on a genuine `0`. Change 1 alone does not help while this line stands, because it rewrites the surfaced `None` straight back to a passing 3.

## Change 3: `scripts/eval_v27.py`, pass rule (line 474)

```python
-        l4b_pass = l4b_quality is None or l4b_quality >= 3
+        l4b_pass = l4b_quality is not None and l4b_quality >= 3
```

This is the third default. It does not currently count an unscored query as a pass, because the aggregate takes both numerator and denominator from `l4b_scored`, which excludes unscored rows. What it does is make the exclusion silent. Fixing the rule, and adding the unscored line below, is what makes a failing judge visible in the scorecard instead of quietly shrinking the denominator.

The aggregate block gains an explicit line, since fixes 1 and 2 turn silent fallbacks into unscored rows and those must not vanish:

```python
+    l4b_unscored = [r for r in ok if r["l4b"] is None]
+    print(f"  L4b UNSCORED      : {len(l4b_unscored)}/{total}"
+          + (f"  <-- judge failed, not counted as pass" if l4b_unscored else ""))
+    for r in l4b_unscored:
+        print(f"      [{r['id']:02}] {r['query'][:44]:46} {r.get('l4b_error') or 'no eval_signal in response'}")
```

## Verification: run, and what came back

Not checkable by exit code, per `PIECE_STARTUP.md` section 2. All three checks were run against the study copy on port 8766, with the frozen build on 8765 as the control.

**1. Same 8 queries at n=15, both builds, live.** Counting responses that are indistinguishable from the fallback, meaning `quality == 3` with no `adjustment_hint` and no error:

| Build | Suspicious or unscored |
|---|---|
| Frozen `24926fd` (port 8765) | **3 of 8** |
| Fixed study copy (port 8766) | **0 of 8** |

The three frozen fallbacks scored 4, 2 and 4 once the judge could actually answer. One of them, `"live music tonight"`, moves from a fallback 3 that passed to a real 2 that fails. That is the defect inflating a pass rate, caught in a single query.

**2. Fault injection.** `max_tokens` forced to 5 so every judge call truncates. The API returned `quality: None` with `error: "truncated at max_tokens"` on all three test queries, and the harness reported:

```
  L4b UNSCORED      : 3/3  <-- judge failed, not counted as pass
      [01] cocktail bars in soma          truncated at max_tokens
      [02] ramen places mission           truncated at max_tokens
      [03] wine bars hayes valley         truncated at max_tokens
```

Fault reverted, server restored to the fixed build, confirmed zero fault-injection lines remaining.

**3. Full 40 on the fixed build**, reported in `DESIGN_INPUTS.md` section 2 once M2 re-measures the noise floor.

Note from check 2: `Overall pass` still read 3/3 with the judge fully broken, which is correct given that `overall_pass` excludes L4b, and is worth knowing before anyone reads an overall pass rate as an answer-quality figure.

## What this costs the historical record

Every L4b number produced before the fix carries the defect, including the three runs in `PROBES.md` and all 59 stored runs under `scripts/eval/runs/`. The rate rises with result-set size, so numbers taken at `--n 5` carry it lightly (1 of 8 measured) and anything taken at larger result sets carries it heavily (4 of 8 at n=15). Historical L4b figures are a floor on the failure rate, not a measurement of quality.
