# Evidence record: the client voice writer, through 2026-12-01

Template: `plan/EVIDENCE_TEMPLATE.md`. Per-run numbers: `evals/voice/runs.jsonl` (one line per run, no names; written by
`rules/voice_scorecard.py`). Reference set: `evals/voice/reference_manifest.json` (the private gold rows' shape and hash).

```
Skill: 1 (account for every load), its wording layer      Increment: the model writer, its gates, the reader's gate
Branch / merge: do/client-voice (on do/sender-wording, on main d225d55); not merged

1. What was built
   - rules/client_voice.py: the writer (cites fact ids, never types a figure), code checks, the cold reader as two
     admins by majority of three, Felix's six measures, one rewrite; the gold-row gate (calibrate); rows a capped run
     doesn't reach keep their latest words (fill_unreached); two-part picture fixes ride on each upload choice
   - --voice, --voice-keep (several folders, newest first) on rules/import_account.py
   - rules/voice_scorecard.py: a scorecard line per run and the reference manifest (C1 observe, C3 pins)
   - rules/ftp_files.py: NUL bytes read the same on every Python (a 3.9 machine read L12's sales file as empty)

2. Hard gates (tests)
   - Client voice tests 18/18; FTP files PASS; rule output PASS; golden set 533/533 plain and --strict; path gate;
     charter lint 0; read guard PASS; foundation PASS; import account 0 failures
   - Gold-row gate: the reader passes 21 of 21 gold rows as both admins (2026-12-01)

3. Evidence kind
   - Fixture: the tests above (constructed)
   - Real output: the fourteen saved client reads of 2026-11-19 (no new live read); runs 11-30v, 11-30w, 12-01a,
     12-01b (assembled, no model call) and 12-01c
   - Graded: by model gates only (cold reader, six measures). No person has graded a page row yet

4. Judgment and experience
   - Judgment: Kylor read the gold rows twice ("so much better", 2026-11-30); he has not read a written page
   - Experience: the pages are private (Kylor only); nothing reaches a client (charter)

5. Exceptions
   - 16 of 51 rows still fail on 12-01c: 4 picture rows rewritten today (the ten-year admin doesn't know the FTP
     site; a gold-row call for Kylor) and 12 on L11 to L14 not reached (cap 200k)
   - The cold reader is a model and noisy: on the same gold rows one row flipped between runs
   - The judge isn't calibrated against Kylor's own pass/fail on page rows (Felix's WP03 step)
   - L2's picture Details speak of the FTP folder where the row's fix is the catalog system's picture link

6. State after this increment
   - Built: yes   Validated on real output: in part (model gates on real saved reads; no person graded)   Accepted: no

7. What's next
   - Kylor reads 12-01c and decides how picture rows speak of the FTP site (gold rows G11, G12); the gate reruns; then,
     on his yes, the 16 rows (about 150k to 200k); his marks on rows become the judge's calibration set
```

## The runs so far (from `evals/voice/runs.jsonl`)

| Run | Rows passing | Model tokens | What changed |
|---|---|---|---|
| 11-30v | 17 of 51 | 503k (+15k calibration) | first full run |
| 11-30w | 29 of 51 | 297k | failed rows only; reader by majority |
| gold gate | 21 of 21 gold rows | about 108k, three runs | reader sees Details; two gold rows fixed |
| 12-01a | 32 of the 35 rows on L1 to L9 | 172k (cap 160k, checked before a call) | failed rows on L1 to L9 rewritten |
| 12-01b | 33 of 51 | 0 | the page: newest words per row |
| 12-01c | 35 of 51 | 191k (cap 200k) | the 18 rows; stopped before L11's cold read; picture rows still fail on "FTP site" |
