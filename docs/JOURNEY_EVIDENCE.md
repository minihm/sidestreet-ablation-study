# Journey evidence: how the retrieval layers separated

*Archaeology of `place_intel_recon` (branch `feature/mobile-layout`, HEAD `24926fd`). Gathered 2026-10-11, read-only. This file records only what a commit, file or log shows. Where nothing was found it says "no evidence found". It contains no narrative and no claims about quality.*

---

## Caveat: read this before using any number below

Benchmark score movement between engine versions was later shown to fall within single-run noise. **Do not cite a score change as evidence that a separation improved quality.** Scores and result diffs appear here only to locate *when* behaviour changed. Several commit messages quoted below state score gains, for example "golden 29%→78.5%", "new best" and "Eval stable at 39/40". They are quoted because they are the record. They are not findings.

A noise reference from the stored logs supports the same caution. Between adjacent golden_v4 runs where no separation landed, 39 to 58 of 200 queries already had **zero overlap in their top 3** (v2.6.16→17: 42, 17→18: 58, 18→19: 39, 26→27: 39, 27→28: 48). Result churn on a single query is therefore weak evidence on its own.

---

## Provenance notes that affect every date below

1. **Version labels and commits do not line up.** Engine versions v2.6.16 to v2.6.20 and v2.6.22 to v2.6.25 have no commit of their own. `ENGINE_VERSION` in the committed `api/server.py` reads:
   | commit | commit time (PDT) | ENGINE_VERSION in file | version named in message |
   |---|---|---|---|
   | 805119d | 2026-07-11 22:27 | v2.6.15 | v2.6.15 |
   | b0bc49e | 2026-07-13 00:00 | v2.6.21 | v2.6.21 |
   | df14bbe | 2026-07-13 19:55 | v2.6.21 | (none) |
   | 22fd09a | 2026-07-13 20:03 | **v2.6.27** | (none) |
   | 4089fb3 | 2026-07-13 23:49 | v2.6.27 | **v2.6.26** |
   | 5e90e64 | 2026-07-14 01:33 | v2.6.27 | v2.6.27 |

   So 22fd09a already carries a version string that a *later* commit's message claims. Commits from 2026-07-13 onward were snapshots of a working tree that had already moved ahead.
2. **Eval logs are dated only by file mtime.** `scripts/eval/results/*.log` carry no timestamp inside. Mtimes: v2.6.19 = 07-12 22:10, v2.6.21 = 07-13 00:34, v2.6.23 = 07-13 03:28, v2.6.26 = 07-13 22:37, v2.6.27 = 07-14 01:54. An mtime can change if a file is copied, so these are weak.
3. **Several commits bundle unrelated work that their messages do not mention.** Most important: efbe16d introduced name lookup *and* embedding-based semantic scoring, and its message mentions neither (see table, row 4).
4. **Untracked or ignored sources.** `docs/sprints/`, `evals/`, `logs/`, `scripts/eval/results/`, `scripts/eval/runs/`, `data/eval/runs/` and `reports/*.md` are not in git history. Their dates come from headers inside the files or from mtimes, not from commits.

---

## 1. Layer chronology from git

Files implementing retrieval: `api/server.py` (L1 prompt, guards, L3) and `scripts/query_engine.py` (L2 SQL, expansion, content search). Dates are commit dates (PDT).

| # | Date | Commit | Layer | What changed (from the diff) | Commit message (quoted) |
|---|---|---|---|---|---|
| 1 | 2026-06-19 | f9b2989 | Occasion labels + strict filter | Hardcoded occasion-label list `CONTEXT_COLS` in `query_engine.py` (§3). `search_venues(context=…)` requires one label column: `filters = [f"{col} IS NOT NULL", f"{conf_col} >= {min_conf}", "is_queryable = TRUE"]`, with `min_conf=0.3`, and orders by that column. **The strict filter-on-label is already present in the first commit.** | "Context fitness scores (CF) for 10 tourist/social/solo contexts" |
| 2 | 2026-06-20 | 44eb24d | Query interpretation (first LLM stage) | `/search/intent`: `_INTENT_SYSTEM` asks Haiku to "pick the single best match" from the context list. The output `{context, neighborhood, explanation}` feeds straight into `search_venues(context=…)`. Unknown or failed parses fall back to `tourist_anchor`. | "POST /search/intent: calls claude-haiku-4-5 to parse natural language → {context, neighborhood, explanation} then runs venue search inline" / "Graceful fallback to tourist_anchor if Claude parse fails" |
| 3 | 2026-06-25 | efbe16d | Interpretation: multi-label | L1 returns a weighted `contexts` array (max 2). The secondary context runs a parallel search. The strict filter changes from `IS NOT NULL` to `{col} > 0.0` plus conf, with OR-of-labels gates for composite contexts. | "Multi-context routing: LLM extracts weighted contexts array (max 2). Secondary context runs a parallel venue search" |
| 4 | 2026-06-25 | efbe16d (same) | **Name matching appears** / **semantic scoring appears** | First `lookup_by_name()`. `_is_name_query` fires on 1–3 word queries with no "search" words; matched venues are pinned ahead of the context search. Also first `semantic_query` and `_embed_query()` (nomic-embed-text cosine similarity, used as one term in hybrid scoring). Both arrive in one commit. **Name and semantic matching are introduced together; neither is mentioned in the message.** | (no mention; message is quoted in row 3) |
| 5 | 2026-06-25 | 8f01827 | Label blending inside the strict filter | The upscale branch gates on `(cf_date_early > 0.0 OR cf_date_escalation > 0.0)`. The hidden-gem branch adds a SQL label gate `cf_tourist_anchor < 0.5`. | "Blend cf_date_early + cf_date_escalation*0.80 (fine dining scores 0.95 escalation but only 0.3 date_early)… Quince/Benu/Gary Danko now surface in top 7 vs. never appearing before" |
| 6 | 2026-07-01 | 5b74b8a | Interpretation: venue type separated from occasion | L1 extracts `venue_type` (12-value closed vocabulary) and `seating_pref` as separate slots, and Python derives `entity_type` from `venue_type`. The occasion label is still extracted. | "Python derives entity_type deterministically from venue_type via a lookup table, eliminating the core failure mode where \"outdoor\" seating preference was being confused with \"activity\" venue type" |
| 7 | 2026-07-03 | 29fbcd6 | First explicit bypass of the strict filter | 3-tier "CF-bypass" in `query_engine.py` for categories with no label scores. | "3-tier CF-bypass (text+CF → text-only by rating → unfiltered) for niche categories (juice_shop, poke, acai) with no CF scores" |
| 8 | 2026-07-10 | b2e2604 | **Discovery pull (expansion passes)** | `search_venues_expanded()`: 7 progressive passes (primary → keyword_relaxed → nbhd_adjacent → geo_widened → context_widened → cluster_member → edge_walk). Each result carries a `_match.reason` trace. | "Expansion layer: progressive discovery + per-venue match trace" |
| 9 | 2026-07-10 | 318a1e8 | Name matching named as its own layer (L0) | Eval harness gains L0 detection and a `_l0_name_match` checker. `golden_queries_v3.md` adds 30 L0 name-lookup tests. `_TOURIST_REQUIRED` and `_TOURIST_FORWARD` server guards are removed in favour of L1 prompt rules. | "run_eval.py L0 detection + _l0_name_match checker… (170 discovery + 30 L0 name-lookup tests)" / "removed brittle _TOURIST_REQUIRED + _TOURIST_FORWARD guards" |
| 10 | 2026-07-10 | 37d2a50 | L0 trigger widened | `_is_name_query` threshold goes from 3 to 5 words. A `_NAME_NOISE_WORDS` strip is added, plus plus→+ and and→& substitution, with a two-pass fallback. | "v2.6.1: L0 name trigger expanded (3→5 words, noise-word strip, plus→+ substitution)" |
| 11 | 2026-07-13 00:00 | b0bc49e | **Strict filter removed (default path)** | The default branch `base_filters = [f"{col} > 0.0", f"{conf_col} >= {min_conf}", …]` becomes `base_filters = ["is_queryable = TRUE"]` with the comment `# GD-2: broad gate`. The `conf >= min_conf` term is dropped from the upscale branch, whose OR-of-labels gate stays. Two-pass retrieval is added (CF-ranked half + intrinsic-ranked half). | "CF occasion scores (cf_date_early etc.) were the dominant ranking signal (70-78%)… New venues with strong intrinsic attributes but no CF history were gated out of results." |
| 12 | 2026-07-13 19:55 | df14bbe | **Discovery pull (content-native injection)** | CNS-4 block after L2 SQL: embeds the query, scans `cu_embeddings` for venues **not** in the SQL pool, and injects the top 30 before L3. It bypasses the `rating_count>=20` quality gate. | "embeds query, scans cu_embeddings for venues NOT in SQL pool, injects top-30 content matches before L3 scoring. Bypasses quality gate (rating_count>=20)" |
| 13 | 2026-07-13 20:03 | 22fd09a | **Interpretation stops emitting the label directly** | The L1 output field changes from `context` to `occasion_hint` (coarse: dining/drinking/work/social/activity/discover). A new `_OCCASION_TO_CONTEXT` dict maps it back to a label for SQL path selection, with `dining → local_discover`. Comment in the diff: "occasion_hint drives L3; context drives SQL path selection." | "Three structural fixes to stop occasion labels from warping food searches… CF labels still exist as blended ranking signals (18-30% weight) but no longer gate retrieval or select which CF column to use for food." |
| 14 | 2026-07-13 23:49 | 4089fb3 | Labels leave ranking | CF is removed from SQL ORDER BY and from the L3 formulas. | "CF removed from SQL ORDER BY (else branch → quality-only: intrinsic+rating) and from L3 formulas entirely. CF scores remain in DB for display context labels only." |
| 15 | 2026-07-14 01:33 | 5e90e64 | **Strict filter removed (remaining branches)** | All remaining label gates come out of `base_filters`: the activity_mix, family_friendly and weather_indoor `IS NOT NULL` OR-gates, the upscale `(cf_date_early > 0.0 OR cf_date_escalation > 0.0)` gate, hidden_gem `cf_tourist_anchor < 0.5` and anti_tourist `cf_tourist_anchor < 0.75`. What remains: `base_filters = ["is_queryable = TRUE"]`. | "SQL retrieval now uses hard constraints only (is_queryable, entity_type, neighborhood). All intent preferences moved to L3 score multipliers" / "CF scores fully removed from SQL base_filters" |
| 16 | 2026-07-17 | 677a120 | **Semantic matching as a separate parallel stage** | `search_by_content()` and `/search/content`. `content_discovery=true` runs content search in parallel with intent and returns `boosted` and `novel` sets. | "categorical correctness of intent results is never altered" |
| 17 | 2026-08-08 | 3598250 | **Label removed from interpretation schema; name vs semantic split decided in L1** | The `occasion_hint` prompt section and `_OCCASION_TO_CONTEXT` are deleted. L1 now emits `ranking_primary`, `type_list` and `name_entities`. L0 routing is set by L1 (`ranking_primary="l0"`), and the prompt states `"something like Nopa" → ranking_primary="content", name_entities=["Nopa"]  (NOT l0)`. `_NAME_NOISE_WORDS` is removed. `ENGINE_VERSION = "v2.7.0"   # GD-2: CF removal complete`. | "Remove _NAME_NOISE_WORDS heuristic dict; replaced by L1-guided name_entities" / "Similarity queries: exclude reference entity from its own results (bars like Trick Dog no longer returns Trick Dog at rank 1)" |

**Residue at HEAD:** `api/server.py:5211` still reads `occasion_hint` with the comment "occasion_hint is not in L1 output schema so always None". The field is bypassed rather than deleted. `docs/RETRIEVAL_ARCHITECTURE.md:398` says "`_OCCASION_TO_CONTEXT` mapping was removed."

### Ambiguous ordering (flagged)

- **A1. When the strict filter was added: no evidence found.** It exists in the first commit (f9b2989). Nothing in git shows it being written. `reports/*.md` (Sprint 0, mtimes 2026-06-18) predate git but contain no code.
- **A2. Name matching vs semantic matching.** Both first appear in efbe16d, so git gives no order between them. Their *functional* split runs from 318a1e8 (L0 as an eval layer), through 37d2a50 (heuristic trigger) and 677a120 (content search as a separate stage), to 3598250 (L1 decides l0 vs content). Each step is datable; no single "split commit" exists.
- **A3. `_OCCASION_TO_CONTEXT` origin.** The 22fd09a message says "dining → local_discover (was date_early)", but the dict does not exist in 22fd09a's parent. It is *created* in the 22fd09a diff, beside comments labelled "GD-5". The earlier `date_early` state of the map was never committed.
- **A4. The occasion_hint switch predates its commit.** The golden_v4 **v2.6.23** log (mtime 2026-07-13 03:28) already shows L1 emitting occasion_hint values: `L1 HAIKU: ctx=drinking … L1 FINAL: ctx=date_escalation` (G1). The **v2.6.21** log (mtime 00:34) still shows `L1 HAIKU: ctx=date_escalation`. The change therefore ran in the working tree about 16 h before 22fd09a committed it, and before df14bbe, which committed earlier but carries an older version string.
- **A5. Strict-filter removal: the plan predates the commit.** The untracked `docs/sprints/GD-2_BROAD_RETRIEVAL.md` is headed "Date: 2026-07-12, Engine: v2.6.17 → v2.6.18" and specifies exactly the b0bc49e change (`base_filters = ["is_queryable = TRUE"]`). Whether the change first ran at v2.6.18 locally or only at v2.6.21 cannot be told from git.
- **A6. 4089fb3 vs 5e90e64.** Labels left ORDER BY (4089fb3) before the last label gates left WHERE (5e90e64), 1 h 44 m apart. The ENGINE_VERSION strings (both v2.6.27) do not separate them.

---

## 2. Forcing examples

Three strong candidates, followed by weaker ones.

### F1. Name matching (L0): "Bloodhound bar sf" / "Flour plus Water restaurant"

- **Source:** `scripts/eval/runs/golden_v3_v2.6.0_20260711.jsonl` vs `golden_v3_v2.6.1_20260711.jsonl`, records 179, 181, 186, 196. These queries entered the benchmark with `golden_queries_v3.md` in 318a1e8 as `[L0:…]` tests.
- **Bad output (v2.6.0, stored `full_results.top_venues`, top 3):**
  - `"Flour plus Water restaurant"` → Boulevard, The Treasury, Bar Sprezzatura (`l0_pass: false`)
  - `"Bloodhound bar sf"` → Trick Dog, Barbara Pinseria & Cocktail Bar, True Laurel (`l0_pass: false`, L1 ctx `date_escalation`)
  - `"bloodhound sf soma bar"` → Trick Dog, True Laurel, Wildhawk (`l0_pass: false`)
  - `"is trik dog still open in the mission"` → ABV, Foreign Cinema, Casements Bar (`l0_pass: false`)
- **v2.6.1:** Flour + Water, Bloodhound, Bloodhound and Trick Dog at rank 1 respectively (`l0_pass: true`).
- **Precedes:** 37d2a50 (2026-07-10 20:54), whose message names this case: "so \"Bloodhound bar sf\" → lookup \"bloodhound\" → finds Bloodhound… so \"flour plus water\" finds \"Flour + Water\"."
- **What it shows:** a name query was routed through occasion-label retrieval and returned other bars with the same label. That is the motivation on record for strengthening L0 ahead of L1–L3.

### F2. Occasion label decides the venue class even when interpretation is right

- **Source:** `data/eval/runs/2026-06-23_0857/` and `2026-06-25_post-fixes/` (`results.jsonl`, `grades.jsonl`, `report.md`). These are untracked; the dates come from report headers.
- **Cases where the L1 parse succeeded** (explanation present, not the fallback), but the single label pulled the wrong class of venue:
  - 2026-06-23_0857, `"Kid-friendly dinner restaurant that's also good enough for adults?"` → `family_friendly`. Stored explanation: "User is looking for a dinner restaurant that accommodates both children and adults…". Top results: Presidio Tunnel Tops, Randall Museum, California Academy of Sciences, California Academy of Sciences. Grader note: "received only parks, museums, and a playground with zero restaurants".
  - 2026-06-23_0857, `"Cheap late night food in SF — what do broke people eat after midnight?"` → `solo_grounding`. Stored explanation: "User is looking for affordable late-night food options…". Top results: Japanese Tea Garden, Golden Gate Pavilion, Golden Gate View Point, Asian Art Museum.
  - 2026-06-25_post-fixes (generated 2026-06-26 04:25 UTC = 06-25 21:25 PDT), same query → `weather_pivot_indoor`. Stored explanation: "Budget-friendly late-night eats across SF open after midnight — tacos, kebabs, pizza, ramen, delis." Top results: California Academy of Sciences, Kimball Natural History Museum, de Young Museum, Wonderland SF. Grader note: "Catastrophic mismatch — query asks for late-night cheap food but returns museums that close in the afternoon."
  - 2026-06-25_post-fixes, `"Somewhere I can eat alone at the bar and have a great dinner?"` → `solo_grounding`. Stored explanation: "Solo-friendly dinner spots with excellent food and a comfortable bar atmosphere…". Top results: Fuchsia Dell, Pier 24 Photography, San Francisco Museum of Craft and Design, Picasso Exhibition at the de Young Museum. Grader note: "Complete mismatch — no restaurants or bars returned for a solo dinner query, only museums and scenic spots."
- **Caution on the same run:** in 2026-06-23_0857, 111 of 200 responses were the parse-failure fallback (`"Showing top SF picks (intent parsing unavailable)."`, context forced to `tourist_anchor`). The "worst 10" there, such as `"Best dinner spot in SF that's not too touristy for a date?"` → Painted Ladies and Golden Gate viewpoints, are fallback cases. **They are not label-assignment evidence.** Only the parse-succeeded cases above qualify.
- **Precedes:** 5b74b8a (2026-07-01, venue_type/entity_type separated from the occasion slot) and b0bc49e and 5e90e64 (label gate removed). bd971cc (2026-06-30) names one of these query IDs: "Spot eval results: parent_with_kids__dinner_date 2.33→4.33". Its fix was a type exclusion *within* the label era ("family_friendly + dinner time now excludes breakfast/bakery/coffee google types"), not a separation. **No stored record links these cases directly to 5b74b8a**, whose message names "outdoor" seating confusion. For that specific failure (outdoor dinner → activity), no stored output was found.

### F3. Discovery pull / label removal: P19 music queries, The Fillmore

- **Benchmark addition:** the P19 persona ("Art/Culture Scene Insider", 22 queries) first appears in `golden_queries_v4.md`, committed in 805119d (2026-07-11). It has 0 occurrences in v3. Two days later df14bbe's message names it: "CNS-4: Content-native pool expansion + P19 music venue fix".
- **Stored outputs** (`scripts/eval/results/golden_v4_v26{19,21,23,26}_run.log`, L3 top 3), query G172 `"indie rock show in sf this friday"`:
  - v2.6.19: Red Window, The Halfway Club, Bix
  - v2.6.21: Starbelly, The Third Floor, Red Window
  - v2.6.23: Caffe Trieste, Starbelly, Horsefeather
  - v2.6.26: **The Fillmore** (`cf=0.252`, pass `[primary]`), The Knockout, **August Hall** (`cf=0.252`)
  
  G165 `"diy music venue or warehouse show in sf"`: at v2.6.23 the top 3 are La Palma Mexicatessen, Taqueria Castillo and Tang Bar. At v2.6.26 they are Madrone Art Bar, The Fillmore and Bix.
  
  G89 `"where should we eat before a show at the fillmore"`: The Fillmore is absent from the top 3 at v2.6.19, v2.6.21 and v2.6.23, and appears at v2.6.26.
- **Commit statement:** df14bbe: "The Fillmore, Chapel, Rickshaw Stop, Cafe du Nord, August Hall, Bimbo's, The Knockout, The Masonic all surface in top 20 for live music queries via ★CNS content match — previously invisible (no Google data)."
- **Precedes / located between:** behaviour changed between the v2.6.23 log (mtime 07-13 03:28) and the v2.6.26 log (mtime 07-13 22:37). That window contains df14bbe (CNS-4 injection), 22fd09a (occasion_hint) and 4089fb3 (CF out of ranking). **The logs cannot attribute the change to one of the three.** The `cf=0.252` values show these venues held low label scores when they surfaced.

### Weaker candidates (recorded, not recommended)

- **"must see in sanfransico 4 days" / "sf bucket list stuff"** (`edge_cases_v1.md` E68 and E74, `KNOWN_ISSUES.md` I-1): "→ local_discover instead of tourist_anchor. Misspelled \"sanfransico\" bypasses the server-side forward rescue because it does exact substring match." This precedes 318a1e8, which removed `_TOURIST_REQUIRED` and `_TOURIST_FORWARD`. It concerns the interpretation layer moving from keyword guards to the prompt, not a layer split. No stored before/after output was checked for these IDs.
- **Step 7 POV simulation** (`logs/step7_pov_simulation_2026-06-25.md`, run 2026-06-25 01:13–01:40 PDT, about 1.5 h before efbe16d). Lists "Single-context routing only | High | Multi-context queries route to 1 context — misses layered intent" as a structural gap, and efbe16d added multi-context routing. Named bad outputs in the same log mostly concern chains ("where do locals eat on a weeknight" → "Starbucks #1"). One concerns type overriding: "best panoramic viewpoints not touristy" → "20 Spot, Starbucks, Toy Soldier, Philz — viewpoint entity_type detected but overridden".
- **SF Public Library and solo_work** (3246d7d, 2026-06-30): "SF Public Libraries had cf_solo_work=0.9 (maximum) causing them to rank ahead of cafes for espresso/pastry queries." No stored query output was found.
- **"chow mein"** (22fd09a): the message gives only the post-fix result ("'chow mein' now → Mister Jiu's #1…"). The query is not in any benchmark file and no pre-fix output is stored.
- **Q01 "date impressive dinner"** (8f01827): "Quince/Benu/Gary Danko now surface in top 7 vs. never appearing before". The query text and the before-output are not stored anywhere found.
- **v2.6.19 → v2.6.21 diff** (bracketing b0bc49e's gate removal): 70 of 200 queries have zero top-3 overlap, against a 39–58 baseline. Example G1 `"bar open after midnight in the mission"`: pool 4 → 13, top 3 True Laurel / The Beehive / Maruya → Trick Dog / Dalva / ABV. No single query stands out above the noise floor, so this is not a forcing example.

### Searched, nothing found

- TODO / FIXME / XXX / HACK comments in `api/server.py` and `scripts/query_engine.py`: **none**.
- Fixture files naming a problem query: **no evidence found**.
- Stored output for 5b74b8a's "outdoor seating confused with activity" failure: **no evidence found**. All stored "outdoor seating" queries in `data/eval/runs/` returned hospitality venues.

---

## 3. Label-era evidence

### The hardcoded label list (f9b2989, `scripts/query_engine.py`, `CONTEXT_COLS`)

There are 11 occasion labels plus 3 sequence roles. The commit message says "10 tourist/social/solo contexts"; `weather_pivot_outdoor` is marked `# micro_spots only`.

- hospitality: `tourist_anchor`, `tourist_buffer`, `date_early`, `date_escalation`, `coworker_hang`, `work_drink`, `solo_work`
- activity: `weather_pivot_indoor`, `weather_pivot_outdoor`, `family_friendly`, `solo_grounding`
- sequence roles: `seq_opener`, `seq_anchor`, `seq_close`

The labels were assigned per venue by an LLM extraction prompt (`scripts/extract_tier_a.py`, f9b2989). Each label gets `{"value": 0.0, "confidence": 0.0, "evidence": ""}`, and the system prompt says "When evidence is thin, say so honestly with confidence ≤ 0.3." That threshold matches the strict filter's `min_conf=0.3`. The hospitality prompt has 7 labels; the activity prompt has 6 (`tourist_anchor`, `tourist_buffer`, `weather_pivot_indoor`, `family_friendly`, `solo_grounding`, `date_early`).

At HEAD the DB (`data/venue_profiles.duckdb`, read-only query) still holds 10 `cf_*` columns. Of 6,462 rows, 2,014 have `cf_solo_work` and 3,821 have `cf_tourist_anchor`. This is the *current* data, not the label-era snapshot.

### Stored assignments

These are reported as found. Whether an assignment is "obviously wrong" is left to the reader.

- `reports/04_context_differentiation_report.md` (Sprint 0, mtime 2026-06-18, file ignored by git), the "Top Venues per Context" section:
  - `tourist_anchor` top 5: Kate's Kitchen 0.85, Brenda's Meat and Three 0.80, Elixir 0.75, **McTeague's Saloon 0.75**, **Aunt Charlie's Lounge 0.75**. The same report's own cell column files McTeague's Saloon and Aunt Charlie's Lounge under `dive_tenderloin`.
  - Coffee shops Sightglass Coffee, Ritual Coffee Roasters, Andytown and Philz Coffee (cell `coffee_mission`) show "—" for every label, `solo_work` included. Under f9b2989's filter (`cf_solo_work IS NOT NULL`), those rows could not be returned for a `solo_work` query.
- HEAD DB: McTeague's Saloon, category `bar`, `cf_tourist_anchor = 0.75`. Every SF Public Library branch row checked has `cf_solo_work = 0.9`, `cf_solo_work_conf = 0.85`. The 3246d7d message quoted in §2 describes their effect.
- `logs/step7_pov_simulation_2026-06-25.md`: "No age-tier in family_friendly | Medium | cf_family_friendly scores toddler playgrounds same as Exploratorium".
- `scripts/eval/KNOWN_ISSUES.md` (I-10, I-4) records the L1 *query-side* label assignment going wrong ("\"sushi omakase to entertain a japanese client\"… → context parsed as `date_escalation` or `date_early` instead of `work_drink`"). These are query-label errors, not venue-label errors.
- `docs/sprints/GD-2_BROAD_RETRIEVAL.md` (untracked, dated 2026-07-12) states the exclusion mechanism: "A bar with no `cf_coworker_hang` score never appears for a coworker query, even if it's a perfect match by text, vibe, and neighborhood." This is stated as an illustration, without a named venue or stored output.

---

## Source index

- Git: `place_intel_recon` commits f9b2989, 44eb24d, efbe16d, 8f01827, a101180, 452729c, bd971cc, cda2a6f, 3246d7d, 5b74b8a, 29fbcd6, b2e2604, 318a1e8, 37d2a50, ee265cd, 805119d, b0bc49e, df14bbe, 22fd09a, 4089fb3, 5e90e64, 677a120, 3598250
- Eval records: `scripts/eval/runs/golden_v3_v2.6.{0,1}_20260711.jsonl`; `scripts/eval/results/golden_v4_v26{16,17,18,19,21,23,26,27,28}_run.log`; `data/eval/runs/2026-06-23_0857/`, `2026-06-23_2249/`, `2026-06-25_post-fixes/`
- Notes: `scripts/eval/KNOWN_ISSUES.md`, `scripts/eval/EVAL_VERSIONING.md`, `docs/sprints/GD-2_BROAD_RETRIEVAL.md`, `logs/step7_pov_simulation_2026-06-25.md`, `reports/04_context_differentiation_report.md`, `docs/RETRIEVAL_ARCHITECTURE.md`
- Benchmarks: `scripts/eval/golden_queries_v3.md` (318a1e8), `golden_queries_v4.md` (805119d), `edge_cases_v1.md` (ee265cd), `scripts/eval_v27.py` (3598250)

---

## Addendum, 2026-10-11: old-vocabulary search at the frozen commit 24926fd

*Gathered 2026-10-11, read-only, against the committed tree of `place_intel_recon` at `24926fd` (187 files) with `git grep`; nothing was checked out. Same rules as the rest of this file: only what the files show.*

**Commands (verbatim):**

```
git grep -n -E 'tourist_anchor|tourist_buffer|date_early|date_escalation|coworker_hang|work_drink|solo_work|weather_pivot_indoor|weather_pivot_outdoor|family_friendly|solo_grounding|seq_opener|seq_anchor|seq_close' 24926fd
git grep -n cf_date_early_conf 24926fd
```

The first pattern covers the 11 occasion labels and 3 sequence roles of `CONTEXT_COLS` (§3). It matches substrings, so `cf_`-prefixed columns, `_family_friendly` and `coworker_hangout` count as hits.

**Word-boundary reruns, same date, same commit:**

```
git grep -nwE 'tourist_anchor|tourist_buffer|date_early|date_escalation|coworker_hang|work_drink|solo_work|weather_pivot_indoor|weather_pivot_outdoor|family_friendly|solo_grounding|seq_opener|seq_anchor|seq_close' 24926fd
git grep -nwE '(cf_)?(tourist_anchor|tourist_buffer|date_early|date_escalation|coworker_hang|work_drink|solo_work|weather_pivot_indoor|weather_pivot_outdoor|family_friendly|solo_grounding|seq_opener|seq_anchor|seq_close)(_conf)?' 24926fd
```

| pattern | files | lines |
|---|---|---|
| substring (first command above) | 54 | 1,802 |
| bare label, word boundaries | 38 | 1,266 |
| label or its `cf_` column, optional `_conf`, word boundaries | **51** | 1,782 |

The bare word-boundary count undercounts: `-w` treats `_` as a word character, so `cf_tourist_anchor` and `cf_date_early_conf` do not match, and 16 files that name the vocabulary only through its `cf_` columns drop out, among them `web/app/venues/[id]/page.tsx`, `web/lib/types.ts` and the seed scripts. The third pattern restores those. The 3 files the substring count adds beyond it are false positives: `scripts/eval/generate_queries.py` and `scripts/eval/print_full_results.py` (`solo_work_spot`) and `web/lib/api.ts` (`coworker_hangout`). **51 is the figure the piece uses.** In the area table below, those 3 fall in `scripts/eval/` (2) and `web/lib/` (1). In `scripts/query_engine.py` the third pattern matches 4 lines (`:540`, `:2890–2892`); the two `_family_friendly` lines below match only as substrings.

**Counts.**

- Files with at least one label, substring pattern: **54 of 187** (51 after removing the 3 false positives above).

  | area | files |
  |---|---|
  | `scripts/` (top level: build, seed, extract, analysis scripts, `query_engine.py`) | 25 |
  | `scripts/eval/` (benchmarks, edge cases, eval harnesses, `KNOWN_ISSUES.md`) | 18 |
  | `scripts/content/` | 4 |
  | `web/` (`app/venues/[id]/page.tsx` 1, `components/` 2, `lib/` 2) | 5 |
  | `docs/` (`RETRIEVAL_ARCHITECTURE.md`) | 1 |
  | `api/` (`server.py`) | 1 |

- `cf_date_early_conf`: **3 files, 8 lines.** `scripts/build_venue_profiles.py:114,259` (column definition and assignment), `scripts/seed_latenight_food.py:51,96,137,178,194` (seed values and column list), `scripts/query_engine.py:540`.

**Line-level reading of `scripts/query_engine.py` (6 lines):**

- `:514` `_family_friendly = _family_signal` and `:535` `+ (" + CASE WHEN google_good_for_children=TRUE THEN 0.15 ELSE 0.0 END" if _family_friendly else "")`. A local variable that carries the old label's name. Its value comes from `_family_signal` and the term it gates reads Google's `good_for_children` field, not `cf_family_friendly`.
- `:540` `conf_col = "cf_date_early_conf"  # kept for schema compat only`. `:741` selects it as `{conf_col} AS score_conf`. `score_conf` is returned in the result dict (`:762`) and printed in a format string (`:3259`). It appears in no `WHERE`, `ORDER BY` or score formula in `query_engine.py`, and `api/server.py` does not reference `score_conf`. The web client types and sets it (`web/lib/types.ts:19`, `web/app/page.tsx`) but does not rank on it.
- `:2890–2892` `pick("seq_opener", …)`, `pick("seq_anchor", …)`, `pick("seq_close", …)` in `micro_spot_itinerary()`. `pick(context, n)` calls `self.search_micro_spots(context, zone=zone, n=…)`. The signature is `search_micro_spots(self, zone=None, n=5)`, so the role string lands in the `zone` slot and `zone=` is passed a second time: the call raises `TypeError` (multiple values for argument `zone`) whenever it runs. Even without that, `search_micro_spots` filters only on `is_active` and `park_zone` and never reads the role. The helper is reachable from `api/server.py:2151`.

**`api/server.py` (1 line):** `:480`, inside a prompt: `BANNED WORDS: CF, local_discover, date_early, date_night, solo_grounding, context_id, scoring, semantic, vector, embedding, null`. An instruction to the model not to say these words.

**Scope.** This establishes that the old vocabulary reaches no filter or score in the retrieval path (`scripts/query_engine.py`, `api/server.py`) at `24926fd`. The build scripts still define and populate `cf_*` columns; their data effects were not traced beyond the columns named above.
