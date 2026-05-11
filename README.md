# deadlines

Track named deadlines and see what's due soon.

Todo lists don't have dates. Calendars don't have project context. `deadlines` is the minimal gap-filler: one command to add a named deadline, one command to see what's coming.

## Install

```sh
bash install.sh
```

Creates a symlink at `/usr/local/bin/deadlines`. Requires sudo.

## Usage

```sh
# Add a deadline
deadlines add "submit quarterly report" 2026-06-15
deadlines add "ship v2" May 30 2026

# Daily check — shows overdue first, then due in next 7 days
deadlines

# See what's coming up (next N days)
deadlines --soon 14

# See everything
deadlines list

# See overdue items
deadlines --overdue

# Mark done (logged to ~/.deadlines-done.txt)
deadlines done "quarterly report"

# Remove without logging
deadlines rm "old thing"
```

## Date formats

```
2026-05-20
05/20/2026
May 20 2026
May 20, 2026
```

## Storage

Plain text. One deadline per line in `~/.deadlines.txt`:

```
2026-05-20 launch feature X
2026-06-15 submit quarterly report
```

Edit it directly if you want. Easy to back up, easy to read without the tool.

Completed deadlines are logged to `~/.deadlines-done.txt` with the date you marked them done.

## Requirements

Python 3.6+, stdlib only. No dependencies.

## Earn model

Free.

## Limitations

- No recurring deadlines
- No categories or tags
- No notifications (not the point — use a calendar for that)
- Name matching is substring, case-insensitive — be specific if you have similar-named deadlines
