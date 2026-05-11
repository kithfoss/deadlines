#!/usr/bin/env python3
"""Tests for deadlines.py"""

import unittest
import os
import sys
import datetime
import tempfile
import io
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(__file__))
import deadlines as dl


class TestParseDate(unittest.TestCase):
    def test_iso(self):
        self.assertEqual(dl.parse_date("2026-05-20"), datetime.date(2026, 5, 20))

    def test_slash_full(self):
        self.assertEqual(dl.parse_date("05/20/2026"), datetime.date(2026, 5, 20))

    def test_slash_short_year(self):
        self.assertEqual(dl.parse_date("05/20/26"), datetime.date(2026, 5, 20))

    def test_month_name_abbr(self):
        self.assertEqual(dl.parse_date("May 20 2026"), datetime.date(2026, 5, 20))

    def test_month_name_full(self):
        self.assertEqual(dl.parse_date("January 1 2027"), datetime.date(2027, 1, 1))

    def test_month_name_with_comma(self):
        self.assertEqual(dl.parse_date("May 20, 2026"), datetime.date(2026, 5, 20))

    def test_invalid_raises(self):
        with self.assertRaises(ValueError):
            dl.parse_date("not-a-date")

    def test_invalid_iso_raises(self):
        with self.assertRaises(ValueError):
            dl.parse_date("2026-13-01")


class TestLoadSave(unittest.TestCase):
    def setUp(self):
        self.tmpfile = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False)
        self.tmpfile.close()
        self.orig = dl.DEADLINES_FILE
        dl.DEADLINES_FILE = self.tmpfile.name

    def tearDown(self):
        dl.DEADLINES_FILE = self.orig
        if os.path.exists(self.tmpfile.name):
            os.unlink(self.tmpfile.name)

    def test_load_empty_file(self):
        open(dl.DEADLINES_FILE, "w").close()
        self.assertEqual(dl.load_deadlines(), [])

    def test_load_missing_file(self):
        os.unlink(dl.DEADLINES_FILE)
        self.assertEqual(dl.load_deadlines(), [])

    def test_save_and_load_roundtrip(self):
        items = [
            (datetime.date(2026, 6, 1), "ship v2"),
            (datetime.date(2026, 5, 15), "submit report"),
        ]
        dl.save_deadlines(items)
        loaded = dl.load_deadlines()
        self.assertEqual(loaded, sorted(items))

    def test_load_skips_blank_lines(self):
        with open(dl.DEADLINES_FILE, "w") as f:
            f.write("\n2026-05-20 test task\n\n")
        items = dl.load_deadlines()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0][1], "test task")

    def test_load_skips_comments(self):
        with open(dl.DEADLINES_FILE, "w") as f:
            f.write("# comment\n2026-05-20 real task\n")
        items = dl.load_deadlines()
        self.assertEqual(len(items), 1)

    def test_load_skips_malformed_lines(self):
        with open(dl.DEADLINES_FILE, "w") as f:
            f.write("not-a-date task name\n2026-05-20 valid task\n")
        items = dl.load_deadlines()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0][1], "valid task")

    def test_save_sorts_by_date(self):
        items = [
            (datetime.date(2026, 12, 1), "late task"),
            (datetime.date(2026, 1, 1), "early task"),
        ]
        dl.save_deadlines(items)
        loaded = dl.load_deadlines()
        self.assertEqual(loaded[0][1], "early task")
        self.assertEqual(loaded[1][1], "late task")

    def test_name_with_spaces(self):
        items = [(datetime.date(2026, 5, 20), "launch the big feature")]
        dl.save_deadlines(items)
        loaded = dl.load_deadlines()
        self.assertEqual(loaded[0][1], "launch the big feature")


class TestDaysLabel(unittest.TestCase):
    def test_overdue(self):
        label = dl.days_label(-5)
        self.assertIn("overdue", label)
        self.assertIn("5", label)

    def test_today(self):
        label = dl.days_label(0)
        self.assertIn("TODAY", label)

    def test_tomorrow(self):
        label = dl.days_label(1)
        self.assertIn("tomorrow", label)

    def test_soon(self):
        label = dl.days_label(3)
        self.assertIn("3d", label)

    def test_medium(self):
        label = dl.days_label(14)
        self.assertIn("14d", label)

    def test_far(self):
        label = dl.days_label(60)
        self.assertIn("60d", label)


class TestCommands(unittest.TestCase):
    def setUp(self):
        self.tmpfile = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False)
        self.tmpfile.close()
        self.donefile = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False)
        self.donefile.close()
        self.orig_dl = dl.DEADLINES_FILE
        self.orig_done = dl.DONE_FILE
        dl.DEADLINES_FILE = self.tmpfile.name
        dl.DONE_FILE = self.donefile.name
        open(dl.DEADLINES_FILE, "w").close()

    def tearDown(self):
        dl.DEADLINES_FILE = self.orig_dl
        dl.DONE_FILE = self.orig_done
        os.unlink(self.tmpfile.name)
        if os.path.exists(self.donefile.name):
            os.unlink(self.donefile.name)

    # ── add ──────────────────────────────────────────────────────────────────

    def test_add_basic(self):
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_add(["ship v2", "2026-06-01"])
        items = dl.load_deadlines()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0][1], "ship v2")

    def test_add_quoted_name(self):
        with patch("sys.stdout", new_callable=io.StringIO):
            dl.cmd_add(['"ship the thing"', "2026-06-01"])
        items = dl.load_deadlines()
        self.assertEqual(items[0][1], "ship the thing")

    def test_add_multiword_name(self):
        with patch("sys.stdout", new_callable=io.StringIO):
            dl.cmd_add(["launch", "feature", "X", "2026-05-20"])
        items = dl.load_deadlines()
        self.assertEqual(items[0][1], "launch feature X")

    def test_add_no_args_exits(self):
        with self.assertRaises(SystemExit):
            dl.cmd_add([])

    def test_add_only_date_exits(self):
        with self.assertRaises(SystemExit):
            dl.cmd_add(["2026-05-20"])

    def test_add_bad_date_exits(self):
        with self.assertRaises(SystemExit):
            dl.cmd_add(["my task", "not-a-date"])

    # ── list ─────────────────────────────────────────────────────────────────

    def test_list_empty(self):
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_list([])
        self.assertIn("No deadlines", out.getvalue())

    def test_list_shows_items(self):
        dl.save_deadlines([(datetime.date(2026, 6, 1), "task one")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_list([])
        self.assertIn("task one", out.getvalue())

    def test_list_count(self):
        dl.save_deadlines([
            (datetime.date(2026, 6, 1), "task one"),
            (datetime.date(2026, 6, 15), "task two"),
        ])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_list([])
        self.assertIn("2 total", out.getvalue())

    # ── soon ─────────────────────────────────────────────────────────────────

    def test_soon_default_empty(self):
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_soon([])
        self.assertIn("Nothing due", out.getvalue())

    def test_soon_finds_near_deadline(self):
        near = datetime.date.today() + datetime.timedelta(days=3)
        dl.save_deadlines([(near, "urgent task")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_soon([])
        self.assertIn("urgent task", out.getvalue())

    def test_soon_excludes_far_deadline(self):
        far = datetime.date.today() + datetime.timedelta(days=30)
        dl.save_deadlines([(far, "distant task")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_soon([])
        self.assertNotIn("distant task", out.getvalue())

    def test_soon_custom_window(self):
        near = datetime.date.today() + datetime.timedelta(days=10)
        dl.save_deadlines([(near, "ten day task")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_soon(["14"])
        self.assertIn("ten day task", out.getvalue())

    def test_soon_excludes_overdue(self):
        past = datetime.date.today() - datetime.timedelta(days=2)
        dl.save_deadlines([(past, "overdue task")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_soon([])
        self.assertNotIn("overdue task", out.getvalue())

    def test_soon_bad_n_exits(self):
        with self.assertRaises(SystemExit):
            dl.cmd_soon(["notanumber"])

    # ── overdue ──────────────────────────────────────────────────────────────

    def test_overdue_nothing(self):
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_overdue([])
        self.assertIn("Nothing overdue", out.getvalue())

    def test_overdue_finds_past(self):
        past = datetime.date.today() - datetime.timedelta(days=5)
        dl.save_deadlines([(past, "missed it")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_overdue([])
        self.assertIn("missed it", out.getvalue())

    def test_overdue_excludes_future(self):
        future = datetime.date.today() + datetime.timedelta(days=5)
        dl.save_deadlines([(future, "not yet")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_overdue([])
        self.assertNotIn("not yet", out.getvalue())

    # ── done ─────────────────────────────────────────────────────────────────

    def test_done_removes_item(self):
        dl.save_deadlines([(datetime.date(2026, 6, 1), "finish project")])
        with patch("sys.stdout", new_callable=io.StringIO):
            dl.cmd_done(["finish project"])
        self.assertEqual(dl.load_deadlines(), [])

    def test_done_writes_archive(self):
        dl.save_deadlines([(datetime.date(2026, 6, 1), "archive me")])
        with patch("sys.stdout", new_callable=io.StringIO):
            dl.cmd_done(["archive me"])
        with open(dl.DONE_FILE) as f:
            content = f.read()
        self.assertIn("archive me", content)
        self.assertIn("DONE", content)

    def test_done_partial_match(self):
        dl.save_deadlines([(datetime.date(2026, 6, 1), "write the report")])
        with patch("sys.stdout", new_callable=io.StringIO):
            dl.cmd_done(["report"])
        self.assertEqual(dl.load_deadlines(), [])

    def test_done_no_match_exits(self):
        dl.save_deadlines([(datetime.date(2026, 6, 1), "something")])
        with self.assertRaises(SystemExit):
            dl.cmd_done(["nothing matches this"])

    def test_done_ambiguous_exits(self):
        dl.save_deadlines([
            (datetime.date(2026, 6, 1), "report v1"),
            (datetime.date(2026, 6, 15), "report v2"),
        ])
        with self.assertRaises(SystemExit):
            dl.cmd_done(["report"])

    def test_done_no_args_exits(self):
        with self.assertRaises(SystemExit):
            dl.cmd_done([])

    # ── rm ───────────────────────────────────────────────────────────────────

    def test_rm_removes_item(self):
        dl.save_deadlines([(datetime.date(2026, 6, 1), "delete me")])
        with patch("sys.stdout", new_callable=io.StringIO):
            dl.cmd_rm(["delete me"])
        self.assertEqual(dl.load_deadlines(), [])

    def test_rm_does_not_archive(self):
        open(dl.DONE_FILE, "w").close()
        dl.save_deadlines([(datetime.date(2026, 6, 1), "delete me")])
        with patch("sys.stdout", new_callable=io.StringIO):
            dl.cmd_rm(["delete me"])
        with open(dl.DONE_FILE) as f:
            self.assertEqual(f.read(), "")

    def test_rm_no_match_exits(self):
        dl.save_deadlines([(datetime.date(2026, 6, 1), "something")])
        with self.assertRaises(SystemExit):
            dl.cmd_rm(["nonexistent"])

    def test_rm_no_args_exits(self):
        with self.assertRaises(SystemExit):
            dl.cmd_rm([])


class TestCmdDefault(unittest.TestCase):
    def setUp(self):
        self.tmpfile = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False)
        self.tmpfile.close()
        self.orig = dl.DEADLINES_FILE
        dl.DEADLINES_FILE = self.tmpfile.name
        open(dl.DEADLINES_FILE, "w").close()

    def tearDown(self):
        dl.DEADLINES_FILE = self.orig
        if os.path.exists(self.tmpfile.name):
            os.unlink(self.tmpfile.name)

    def test_default_empty(self):
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_default()
        self.assertIn("No deadlines", out.getvalue())

    def test_default_shows_overdue(self):
        past = datetime.date.today() - datetime.timedelta(days=3)
        dl.save_deadlines([(past, "missed thing")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_default()
        self.assertIn("missed thing", out.getvalue())
        self.assertIn("Overdue", out.getvalue())

    def test_default_shows_soon(self):
        near = datetime.date.today() + datetime.timedelta(days=2)
        dl.save_deadlines([(near, "upcoming thing")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_default()
        self.assertIn("upcoming thing", out.getvalue())

    def test_default_shows_both_overdue_and_soon(self):
        past = datetime.date.today() - datetime.timedelta(days=2)
        near = datetime.date.today() + datetime.timedelta(days=3)
        dl.save_deadlines([(past, "missed"), (near, "coming")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_default()
        output = out.getvalue()
        self.assertIn("missed", output)
        self.assertIn("coming", output)
        self.assertIn("Overdue", output)

    def test_default_excludes_far_future(self):
        far = datetime.date.today() + datetime.timedelta(days=30)
        dl.save_deadlines([(far, "distant task")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_default()
        output = out.getvalue()
        self.assertNotIn("Overdue", output)
        self.assertNotIn("Due in the next", output)
        self.assertIn("Next:", output)
        self.assertIn("distant task", output)

    def test_default_nothing_due_no_items_beyond(self):
        far = datetime.date.today() + datetime.timedelta(days=30)
        dl.save_deadlines([(far, "far away")])
        with patch("sys.stdout", new_callable=io.StringIO) as out:
            dl.cmd_default()
        self.assertIn("Next:", out.getvalue())
        self.assertIn("far away", out.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)
