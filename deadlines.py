#!/usr/bin/env python3
"""deadlines — named deadline tracker. Storage: ~/.deadlines.txt"""

import sys
import os
import datetime

DEADLINES_FILE = os.path.expanduser("~/.deadlines.txt")
DONE_FILE = os.path.expanduser("~/.deadlines-done.txt")

RED = "\033[31m"
YELLOW = "\033[33m"
GREEN = "\033[32m"
CYAN = "\033[36m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"


def _no_color():
    return not sys.stdout.isatty() or os.environ.get("NO_COLOR")


def _c(code, text):
    if _no_color():
        return text
    return f"{code}{text}{RESET}"


def parse_date(s):
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    # "May 20 2026" / "May 20, 2026"
    s2 = s.replace(",", "")
    for fmt in ("%b %d %Y", "%B %d %Y"):
        try:
            return datetime.datetime.strptime(s2, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date format: {s!r}  (try YYYY-MM-DD)")


def load_deadlines():
    if not os.path.exists(DEADLINES_FILE):
        return []
    items = []
    with open(DEADLINES_FILE) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                continue
            try:
                items.append((datetime.date.fromisoformat(parts[0]), parts[1]))
            except ValueError:
                continue
    return sorted(items)


def save_deadlines(items):
    with open(DEADLINES_FILE, "w") as f:
        for date, name in sorted(items):
            f.write(f"{date.isoformat()} {name}\n")


def days_label(delta):
    if delta < 0:
        return _c(RED, f"overdue {abs(delta)}d")
    if delta == 0:
        return _c(RED + BOLD, "TODAY")
    if delta == 1:
        return _c(YELLOW, "tomorrow")
    if delta <= 7:
        return _c(YELLOW, f"in {delta}d")
    if delta <= 30:
        return _c(CYAN, f"in {delta}d")
    return _c(GREEN, f"in {delta}d")


def fmt_row(date, name, today):
    delta = (date - today).days
    label = days_label(delta)
    return f"  {_c(DIM, date.isoformat())}  {name:<42}  {label}"


# ── commands ─────────────────────────────────────────────────────────────────

def cmd_add(args):
    if len(args) < 2:
        sys.exit("Usage: deadlines add \"name\" DATE\n  e.g. deadlines add \"ship v2\" 2026-06-01")
    date_str = args[-1]
    name = " ".join(args[:-1]).strip("\"'")
    if not name:
        sys.exit("Error: name cannot be empty")
    try:
        date = parse_date(date_str)
    except ValueError as e:
        sys.exit(f"Error: {e}")
    items = load_deadlines()
    items.append((date, name))
    save_deadlines(items)
    delta = (date - datetime.date.today()).days
    if delta < 0:
        note = f"(overdue by {abs(delta)} days)"
    elif delta == 0:
        note = "(DUE TODAY)"
    else:
        note = f"(in {delta} days)"
    print(f"Added: {name}  [{date.isoformat()}]  {note}")


def cmd_list(_args):
    items = load_deadlines()
    if not items:
        print("No deadlines tracked. Add one:\n  deadlines add \"name\" YYYY-MM-DD")
        return
    today = datetime.date.today()
    print(f"All deadlines  ({len(items)} total):")
    for date, name in items:
        print(fmt_row(date, name, today))


def cmd_soon(args):
    n = 7
    if args:
        try:
            n = int(args[0])
        except ValueError:
            sys.exit(f"Error: expected a number, got {args[0]!r}")
    items = load_deadlines()
    today = datetime.date.today()
    due = [(d, nm) for d, nm in items if 0 <= (d - today).days <= n]
    if not due:
        print(f"Nothing due in the next {n} day{'s' if n != 1 else ''}.")
        return
    plural = "s" if len(due) != 1 else ""
    print(f"Due in the next {n} day{'s' if n != 1 else ''}  ({len(due)} deadline{plural}):")
    for date, name in due:
        print(fmt_row(date, name, today))


def cmd_overdue(_args):
    items = load_deadlines()
    today = datetime.date.today()
    past = [(d, nm) for d, nm in items if (d - today).days < 0]
    if not past:
        print("Nothing overdue.")
        return
    plural = "s" if len(past) != 1 else ""
    print(f"Overdue  ({len(past)} deadline{plural}):")
    for date, name in past:
        print(fmt_row(date, name, today))


def cmd_done(args):
    if not args:
        sys.exit("Usage: deadlines done \"name\"")
    query = " ".join(args).strip("\"'").lower()
    items = load_deadlines()
    matches = [(i, d, nm) for i, (d, nm) in enumerate(items) if query in nm.lower()]
    if not matches:
        sys.exit(f"No deadline matching: {query!r}")
    if len(matches) > 1:
        print("Multiple matches — be more specific:")
        for _, date, nm in matches:
            print(f"  {date.isoformat()} {nm}")
        sys.exit(1)
    idx, date, name = matches[0]
    items.pop(idx)
    save_deadlines(items)
    with open(DONE_FILE, "a") as f:
        f.write(f"{datetime.date.today().isoformat()} DONE {date.isoformat()} {name}\n")
    print(f"Done: {name}  [{date.isoformat()}]")


def cmd_rm(args):
    if not args:
        sys.exit("Usage: deadlines rm \"name\"")
    query = " ".join(args).strip("\"'").lower()
    items = load_deadlines()
    matches = [(i, d, nm) for i, (d, nm) in enumerate(items) if query in nm.lower()]
    if not matches:
        sys.exit(f"No deadline matching: {query!r}")
    if len(matches) > 1:
        print("Multiple matches — be more specific:")
        for _, date, nm in matches:
            print(f"  {date.isoformat()} {nm}")
        sys.exit(1)
    idx, date, name = matches[0]
    items.pop(idx)
    save_deadlines(items)
    print(f"Removed: {name}  [{date.isoformat()}]")


def usage():
    print("""\
deadlines — named deadline tracker

Usage:
  deadlines                        Show upcoming (next 7 days)
  deadlines add "name" DATE        Add a deadline
  deadlines list                   List all deadlines
  deadlines --soon [N]             Due within N days (default: 7)
  deadlines --overdue              Show past-due deadlines
  deadlines done "name"            Mark complete (logged to ~/.deadlines-done.txt)
  deadlines rm "name"              Remove a deadline

Date formats accepted:
  YYYY-MM-DD     2026-05-20
  MM/DD/YYYY     05/20/2026
  Mon DD YYYY    May 20 2026

Storage: ~/.deadlines.txt  (plain text, one deadline per line)
""")


COMMANDS = {
    "add": cmd_add,
    "list": cmd_list,
    "--soon": cmd_soon,
    "--overdue": cmd_overdue,
    "done": cmd_done,
    "rm": cmd_rm,
}


def cmd_default():
    items = load_deadlines()
    today = datetime.date.today()
    overdue = [(d, nm) for d, nm in items if (d - today).days < 0]
    soon = [(d, nm) for d, nm in items if 0 <= (d - today).days <= 7]
    if not overdue and not soon:
        total = len(items)
        if total:
            next_date, next_name = items[0]
            delta = (next_date - today).days
            print(f"Nothing due in the next 7 days. Next: {next_name} ({days_label(delta)})")
        else:
            print("No deadlines tracked. Add one:\n  deadlines add \"name\" YYYY-MM-DD")
        return
    if overdue:
        plural = "s" if len(overdue) != 1 else ""
        print(_c(RED + BOLD, f"Overdue ({len(overdue)} deadline{plural}):"))
        for date, name in overdue:
            print(fmt_row(date, name, today))
        if soon:
            print()
    if soon:
        plural = "s" if len(soon) != 1 else ""
        print(f"Due in the next 7 days ({len(soon)} deadline{plural}):")
        for date, name in soon:
            print(fmt_row(date, name, today))


def main():
    args = sys.argv[1:]
    if not args:
        cmd_default()
        return
    if args[0] in ("-h", "--help", "help"):
        usage()
        return
    cmd = args[0]
    if cmd not in COMMANDS:
        print(f"Unknown command: {cmd!r}", file=sys.stderr)
        usage()
        sys.exit(1)
    COMMANDS[cmd](args[1:])


if __name__ == "__main__":
    main()
