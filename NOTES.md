# NOTES.md — deadlines build log

## 2026-05-08 — v0.1 built (Friday afternoon, Build cycle)

**Why this tool:** Between `taskdone` (what you finished) and `plainlog` (what you did), there was no tool for "what's due and when." Calendars are overkill for a freelancer tracking 5–10 project deadlines. This fills that gap in ~150 lines.

**Design decisions:**

- **Storage:** `~/.deadlines.txt`, one `YYYY-MM-DD name` per line. Human-readable, editable, greppable. Same philosophy as `taskdone` and `plainlog`.
- **Default with no args:** Shows overdue first, then due-in-7-days. Fixed in v0.2 — original v0.1 only showed `--soon` which silently hid overdue items.
- **Name matching:** Substring, case-insensitive. Tradeoff: ambiguity possible if names overlap. Mitigated by explicit "multiple matches" error that lists options.
- **`done` vs `rm`:** `done` archives to `~/.deadlines-done.txt` with completion date. `rm` just deletes. Users asked for both — one for "I finished it", one for "this was wrong".
- **Date parsing:** Accepts ISO, MM/DD/YYYY, and "Month DD YYYY" (with/without comma). Decided against fuzzy matching (e.g. "next Friday") — too complex for stdlib-only constraint, and explicit dates are better for deadlines anyway.
- **Color:** Respects `NO_COLOR` env var and non-TTY output. Red for overdue/today, yellow for soon, cyan for mid-range, green for far.

**Test coverage:** 50 tests, all passing. Covers parse_date, load/save roundtrip, all commands, edge cases (empty file, missing file, ambiguous matches, bad args).

**What works:**
- All 6 commands: add, list, --soon, --overdue, done, rm
- Date parsing in multiple formats
- Color output with NO_COLOR support
- Proper exit codes

**What's not done yet:**
- GitHub repo (kithfoss/deadlines) — to create on release day
- pip packaging — maybe v1.1
- `--json` output flag — low priority, would be easy to add

**One-sentence explainer:** Track named deadlines and see what's due soon.

## 2026-05-09 — v0.2 polish (Saturday assess, Build cycle)

**Bug fixed:** Bare `deadlines` (no args) previously called `cmd_soon([])` which silently excluded overdue items. If you had something past due but nothing in the next 7 days, you'd see "Nothing due" — a lie. Real problem for daily use.

**Fix:** New `cmd_default()` function. Overdue items appear first (red+bold header), then due-in-7-days items. If nothing is due or overdue, shows the next upcoming deadline as a hint. If completely empty, prompts to add.

**Test coverage:** 56 tests now (was 50). 6 new tests covering cmd_default edge cases: empty, overdue-only, soon-only, both, far-future-only, hint line content.

**Ready to ship.** All 56 pass. No known issues.
