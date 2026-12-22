"""Behavioral checks for synthetic application events, with no transport or real account."""
import json
from pathlib import Path
import unittest

from mcp_workflow import Desk, Window, interrupted_review, permissions, research_options


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.library = {"table"}
        self.a = Window("A", self.library)
        self.b = Window("B", self.library)
        self.desk = Desk()
        self.rights = permissions(["handoff"])
        self.ticket = self.desk.configure(self.rights, account="example")

    def start_plan(self, ref="lookup"):
        self.assertEqual(self.desk.preview(self.ticket, ref)["status"], "queued")
        self.assertEqual(self.desk.finish_preview(self.ticket, ref, held=7), "preview")
        return self.desk.status(self.ticket, preview_id=ref)["plan_id"]

    def test_discover_only(self):
        self.assertEqual(self.a.agent("discover"), ("read", "preview", "propose"))
        for name in ("login", "approve", "order", "owner_accept"):
            self.assertEqual(self.a.agent(name, window="A"), "DENIED")
        self.assertIsNone(self.a.pending)
        self.assertEqual((self.desk.reads, self.desk.writes), (0, 0))

    def test_window_scope(self):
        self.library.add("chart")
        for call in ("read", "preview", "propose"):
            self.assertEqual(self.a.agent(call, window="B", revision=1, panel="chart"), "DENIED")
        a = self.a.agent("propose", window="A", revision=1, panel="chart")
        b = self.b.agent("propose", window="B", revision=1, panel="chart")
        self.assertEqual(self.b.owner_accept(a), "DENIED")
        self.a.opened = False
        self.assertEqual(self.a.agent("read", window="A"), "CLOSED")
        reopened = Window("A", self.library)
        new = reopened.agent("propose", window="A", revision=1, panel="chart")
        self.assertEqual(reopened.owner_accept(a), "DENIED")
        self.assertEqual(reopened.owner_accept(new), "APPLIED")
        self.assertEqual(self.b.agent("read", window="B"), (1, "table", b))
        self.assertEqual(self.b.owner_accept(b), "APPLIED")

    def test_panel_then_layout(self):
        args = dict(window="A", revision=1, panel="chart")
        self.assertEqual(self.a.agent("preview", **args), "PANEL_NOT_APPROVED")
        self.library.add("chart")  # Owner approves a panel into the shared library.
        self.assertEqual(self.a.agent("preview", **args)["after"], "chart")
        self.assertIsNone(self.a.pending)
        pending = self.a.agent("propose", **args)
        self.assertEqual(self.a.agent("propose", **args), "PENDING_EXISTS")
        self.assertEqual(self.a.agent("read", window="A"), (1, "table", pending))
        self.assertEqual(self.a.owner_accept(pending), "APPLIED")
        self.assertEqual(self.a.owner_accept(pending), "DENIED")
        self.assertEqual(self.a.agent("read", window="A"), (2, "chart", None))
        self.assertEqual(self.b.agent("read", window="B"), (1, "table", None))

    def test_stale_layout(self):
        self.library.update({"chart", "list"})
        args = dict(window="A", revision=1, panel="chart")
        pending = self.a.agent("propose", **args)
        self.a.current, self.a.revision = "list", 2  # A manual edit wins.
        self.assertEqual(self.a.owner_accept(pending), "STALE")
        self.assertEqual(self.a.agent("propose", **args), "STALE")
        self.assertEqual(self.a.agent("read", window="A"), (2, "list", None))

    def test_shared_permissions(self):
        combined = permissions(["research", "handoff"])
        self.assertEqual(combined, {"study", "positions", "preview", "propose"})
        self.assertEqual(permissions(["research"]), {"study", "positions"})
        self.assertEqual(permissions([], explicit=["positions"]), {"positions"})
        self.assertFalse(permissions([]))

    def test_prelogin_binding(self):
        d = self.desk
        pre = d.configure({"preview", "positions"}, until=30)
        self.assertEqual(d.discover(pre), {"account": "login_required", "missing_preview": [],
                                          "missing_submit": ["propose"]})
        self.assertEqual(d.preview(pre, "old"), {"status": "LOGIN_REQUIRED"})
        d.now = 7
        self.ticket = d.bind_first_account("example")
        self.assertEqual((self.ticket.until, self.ticket.rights), (30, pre.rights))
        self.assertEqual(d.status(self.ticket, preview_id="old"), {"status": "NOT_FOUND"})
        self.assertEqual(d.reads, 0)
        plan = self.start_plan()
        self.assertEqual(d.submit(self.ticket, plan, "once"), "PERMISSION_DISABLED")
        self.assertEqual(d.writes, 0)
        with self.assertRaises(ValueError):
            d.bind_first_account("other")

    def test_revoked_while_waiting(self):
        d = self.desk
        d.preview(self.ticket, "r")
        restricted = d.configure({"positions"}, account="example")
        self.assertEqual(d.discover(restricted)["missing_preview"], ["preview"])
        self.assertEqual(d.preview(restricted, "new"), {"status": "PERMISSION_DISABLED"})
        other = d.configure(self.rights, account="other")
        self.assertEqual(d.status(other, preview_id="r"), {"status": "NOT_FOUND"})
        d.preview(other, "r")  # Even a reused name belongs to a different grant.
        self.assertEqual(d.finish_preview(self.ticket, "r", held=7), "ACCESS_CHANGED")
        self.assertEqual(d.status(other, preview_id="r"), {"status": "queued"})
        self.assertEqual((d.reads, d.writes), (0, 0))

    def test_independent_research(self):
        pair = dict(target="B", paused=True, source_shares=2)
        self.assertEqual(research_options(selected=None, **pair),
                         {"draft": False, "merge_preview": True})
        self.assertEqual(research_options(selected="candidate", **dict(pair, source_shares=0)),
                         {"draft": True, "merge_preview": False})
        self.assertEqual(research_options(selected="candidate", **dict(pair, target=None)),
                         {"draft": False, "merge_preview": False})
        self.assertFalse(research_options(selected=None, **dict(pair, paused=False))["merge_preview"])
        self.assertEqual((self.desk.reads, self.desk.writes), (0, 0))

    def test_ambiguous_lots(self):
        d, g = self.desk, self.ticket
        d.amounts = (3, 3)
        d.ambiguous = True  # The host lacks provenance, not just equal quantities.
        result = d.preview(g, "question")
        self.assertEqual(result["status"], "needs_input")
        self.assertIn("question", result)
        self.assertNotIn("plan_id", result)
        self.assertEqual(d.finish_preview(g, "question", held=7), "IGNORED")
        self.assertEqual(d.submit(g, "question", "once"), "NOT_FOUND")
        d.ambiguous = False  # Owner has confirmed separate lots.
        self.assertTrue(self.start_plan("new"))
        self.assertEqual(d.status(g, preview_id="question")["status"], "needs_input")
        self.assertEqual(d.writes, 0)

    def test_lost_preview_reply(self):
        d, g = self.desk, self.ticket
        d.preview(g, "client-id")  # Drop the first response.
        d.now = 10
        self.assertEqual(d.status(g, preview_id="client-id"), {"status": "queued"})
        self.assertEqual(d.preview(g, "client-id"), {"status": "CONFLICT"})
        d.finish_preview(g, "client-id", held=7)
        reply = d.status(g, preview_id="client-id")
        self.assertEqual((reply["status"], reply["after"]), ("preview", (0, 7)))
        self.assertEqual(d.status(g, preview_id="client-id"), reply)
        self.assertEqual(d.status(g, preview_id="client-id", plan_id=reply["plan_id"])["status"], "INVALID_INPUT")
        self.assertEqual(d.submit(g, "client-id", "once"), "NOT_FOUND")
        self.assertEqual((d.reads, d.writes, d.amounts), (1, 0, (2, 5)))

    def test_late_refusal(self):
        d, g = self.desk, self.ticket
        d.preview(g, "r")
        d.now = 10
        d.finish_preview(g, "r", held=6)
        refusal = {"status": "blocked", "reason": "INSUFFICIENT_INVENTORY"}
        self.assertEqual(d.status(g, preview_id="r"), refusal)
        self.assertEqual(d.finish_preview(g, "r", held=7), "IGNORED")
        self.assertEqual(d.status(g, preview_id="r"), refusal)
        self.assertEqual((d.reads, d.writes), (1, 0))
        d.preview(g, "missing")
        d.finish_preview(g, "missing", held=None)
        self.assertEqual(d.status(g, preview_id="missing")["reason"], "INVENTORY_UNAVAILABLE")

    def test_expiry(self):
        d, g = self.desk, self.ticket
        plan = self.start_plan()
        d.now = 19
        self.assertEqual(d.status(g, preview_id="lookup")["plan_id"], plan)
        d.now = 20
        self.assertEqual(d.status(g, preview_id="lookup"), {"status": "EXPIRED"})
        self.assertEqual(d.submit(g, plan, "once"), "EXPIRED")
        d.now = 60
        self.assertEqual(d.status(g, plan_id=plan), {"status": "ACCESS_CHANGED"})
        self.assertEqual(d.writes, 0)

    def test_submit_once(self):
        d, g = self.desk, self.ticket
        a, b = self.start_plan("one"), self.start_plan("two")
        self.assertIsNone(d.owner_approve(a))
        self.assertEqual(d.submit(g, a, "request"), "pending")
        self.assertEqual(d.submit(g, b, "request"), "CONFLICT")
        self.assertEqual(d.submit(g, a, "another"), "CONFLICT")
        self.assertEqual(d.submit(g, a, "request"), "pending")
        self.assertEqual(d.writes, 0)
        job = d.owner_approve(a)
        self.assertIsNone(d.owner_approve(a))
        self.assertEqual(d.status(g, plan_id=a)["status"], "executing")
        self.assertEqual(d.finish_review(job, held=7), "completed")
        self.assertEqual(d.finish_review(job, held=7), "IGNORED")
        self.assertEqual(d.submit(g, a, "request"), "completed")
        self.assertEqual(d.status(g, plan_id=a)["status"], "completed")
        self.assertEqual((d.rechecks, d.writes, d.amounts), (1, 1, (0, 7)))

    def test_changed_during_approval(self):
        for change in ("holdings", "revision", "expired", "revoked"):
            with self.subTest(change=change):
                d = self.desk = Desk()
                self.ticket = d.configure(self.rights, account="example")
                plan = self.start_plan()
                self.assertEqual(d.submit(self.ticket, plan, "once"), "pending")
                job = d.owner_approve(plan)
                if change == "revision":
                    d.revision += 1
                if change == "expired":
                    d.now = 20
                if change == "revoked":
                    d.configure([], account="example")
                status = d.finish_review(job, held=6 if change == "holdings" else 7)
                self.assertEqual(status, "IGNORED" if change == "revoked" else "blocked")
                if change != "revoked":
                    reason = {"holdings": "INSUFFICIENT_INVENTORY", "revision": "STALE_INPUT", "expired": "EXPIRED"}
                    self.assertEqual(d.status(self.ticket, plan_id=plan)["reason"], reason[change])
                self.assertEqual((d.amounts, d.writes), ((2, 5), 0))

    def test_ledger_evidence(self):
        self.assertEqual(interrupted_review(ledger="absent"),
                         {"batch": "blocked", "item": "blocked", "transfer_applied": False, "resend": False})
        for evidence, applied in [("recorded", True), ("unavailable", None)]:
            result = interrupted_review(ledger=evidence)
            self.assertIs(result["transfer_applied"], applied)
            self.assertEqual(result["item"], "unknown")
            self.assertFalse(result["resend"])

    def test_partial_batch(self):
        result = interrupted_review(ledger="absent", earlier_change=True)
        self.assertEqual((result["batch"], result["item"]), ("partial", "blocked"))
        self.assertFalse(result["resend"])


class ScenarioIndexTests(unittest.TestCase):
    def test_scenarios_have_distinct_executable_checks(self):
        path = Path(__file__).resolve().parents[1] / "evals" / "mcp-design-cases.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        names = unittest.defaultTestLoader.getTestCaseNames(WorkflowTests)
        self.assertCountEqual([c["check"] for c in data["cases"]], names)
        for case in data["cases"]:
            for field in ("request", "given", "expect", "reject"):
                self.assertTrue(case[field].strip(), (case["check"], field))


if __name__ == "__main__":
    unittest.main()
