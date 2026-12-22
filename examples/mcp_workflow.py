"""Two offline application models. No SDK, MCP transport, credentials or trading.

The caller supplies synthetic events. The host owns windows, grants, time and
owner decisions. Never expose these Python objects as an automatic tool list.
"""
import argparse
from dataclasses import dataclass, field
import json
from typing import Optional


PREVIEW_RIGHTS = frozenset({"positions", "preview"})
SUBMIT_RIGHTS = PREVIEW_RIGHTS | {"propose"}


def permissions(groups, explicit=()):
    """Recompute the union from current choices, keeping separately selected reads."""
    bundles = {"research": {"study", "positions"}, "handoff": {"positions", "preview", "propose"}}
    return frozenset(explicit).union(*(bundles[group] for group in groups))


def research_options(*, selected, target, paused, source_shares):
    """Two compatible grids. A snapshot can offer a preview, never authorize a write."""
    draft = bool(target and selected)
    merge = bool(target and paused and source_shares > 0)
    return {"draft": draft, "merge_preview": merge}


@dataclass
class Window:
    """A shared panel library and a distinct pending proposal per window."""
    name: str
    panels: set
    revision: int = 1
    current: str = "table"
    pending: Optional[tuple] = None
    opened: bool = True
    sequence: int = 0

    def agent(self, tool, *, window=None, revision=None, panel=None):
        if not self.opened:
            return "CLOSED"
        if tool == "discover":
            return ("read", "preview", "propose")
        if tool not in ("read", "preview", "propose") or window != self.name:
            return "DENIED"
        if tool == "read":
            return self.revision, self.current, self.pending
        if type(revision) is not int or revision != self.revision:
            return "STALE"
        if panel not in self.panels:
            return "PANEL_NOT_APPROVED"
        if tool == "preview":
            return {"before": self.current, "after": panel, "revision": revision}
        if self.pending:
            return "PENDING_EXISTS"
        self.sequence += 1
        self.pending = (self.name, self.sequence, revision, panel)
        return self.pending

    def owner_accept(self, proposal):
        # The trusted UI holds this window's proposal object, not just its values.
        if not self.opened or self.pending is None or proposal is not self.pending:
            return "DENIED"
        _, _, base, panel = self.pending
        self.pending = None
        if base != self.revision or panel not in self.panels:
            return "STALE"
        self.current = panel
        self.revision += 1
        return "APPLIED"


@dataclass(frozen=True, eq=False)
class Grant:
    """A host-side identity, never a client-supplied account or bearer token."""
    rights: frozenset
    account: Optional[str]
    until: int


@dataclass
class Preview:
    grant: Grant
    amounts: tuple
    revision: int
    status: str = "queued"
    plan_id: str = ""
    request_id: str = ""
    until: int = 0
    reason: str = ""

    def result(self):
        result = {"status": self.status}
        if self.reason:
            result["reason"] = self.reason
        if self.status == "needs_input":
            result["question"] = "Are these two independent lots, or one recorded twice?"
        if self.plan_id:
            result["plan_id"] = self.plan_id
        if self.status == "preview":
            result.update(before=self.amounts, after=(0, sum(self.amounts)))
        return result


@dataclass
class Desk:
    """One active grant. A test advances the clock and finishes slow calls explicitly."""
    now: int = 0
    amounts: tuple = (2, 5)
    revision: int = 1
    grant: Optional[Grant] = None
    ambiguous: bool = False
    reads: int = 0
    rechecks: int = 0
    writes: int = 0
    _previews: dict = field(default_factory=dict)
    _plans: dict = field(default_factory=dict)
    _requests: dict = field(default_factory=dict)
    _serial: int = 0

    def configure(self, rights, *, account=None, until=60):
        self.grant = Grant(frozenset(rights), account, until)
        self._previews.clear()
        self._plans.clear()
        self._requests.clear()
        return self.grant

    def bind_first_account(self, account):
        old = self.grant
        if not old or old.account or not account or self.now >= old.until:
            raise ValueError("first selection unavailable")
        return self.configure(old.rights, account=account, until=old.until)

    def _guard(self, grant, *rights):
        if not grant or grant is not self.grant or self.now >= grant.until:
            return "ACCESS_CHANGED"
        if not set(rights) <= grant.rights:
            return "PERMISSION_DISABLED"
        if not grant.account:
            return "LOGIN_REQUIRED"
        return None

    def discover(self, grant):
        if self._guard(grant) == "ACCESS_CHANGED":
            return {"status": "ACCESS_CHANGED"}
        return {"account": "ready" if grant.account else "login_required",
                "missing_preview": sorted(PREVIEW_RIGHTS - grant.rights),
                "missing_submit": sorted(SUBMIT_RIGHTS - grant.rights)}

    def preview(self, grant, preview_id):
        if reason := self._guard(grant, *PREVIEW_RIGHTS):
            return {"status": reason}
        if not isinstance(preview_id, str) or not preview_id or preview_id.startswith("plan-"):
            return {"status": "INVALID_INPUT"}
        if preview_id in self._previews:
            return {"status": "CONFLICT"}
        job = Preview(grant, self.amounts, self.revision)
        self._previews[preview_id] = job
        if self.ambiguous:
            job.status = "needs_input"
        return {"preview_id": preview_id, **job.result()}

    def finish_preview(self, grant, preview_id, *, held):
        """Host event. A late callback cannot complete a newer grant's job."""
        if reason := self._guard(grant, *PREVIEW_RIGHTS):
            return reason
        job = self._previews.get(preview_id)
        if not job or job.status != "queued":
            return "IGNORED"
        self.reads += 1
        job.reason = self._blocker(job, held)
        if job.reason:
            job.status = "blocked"
        else:
            self._serial += 1
            job.plan_id = f"plan-{self._serial}"
            job.status = "preview"
            job.until = min(self.now + 20, grant.until)
            self._plans[job.plan_id] = job
        return job.status

    def _blocker(self, job, held):
        if self.revision != job.revision or self.amounts != job.amounts or self.ambiguous:
            return "STALE_INPUT"
        if type(held) is not int or held < 0:
            return "INVENTORY_UNAVAILABLE"
        if held < sum(job.amounts):
            return "INSUFFICIENT_INVENTORY"
        return ""

    def _validity(self, job):
        if not job:
            return "NOT_FOUND"
        if job.status in {"preview", "pending"} and self.now >= job.until:
            return "EXPIRED"
        return None

    def status(self, grant, *, preview_id=None, plan_id=None):
        if reason := self._guard(grant, *PREVIEW_RIGHTS):
            return {"status": reason}
        if (preview_id is None) == (plan_id is None):
            return {"status": "INVALID_INPUT"}
        job = self._previews.get(preview_id) if preview_id is not None else self._plans.get(plan_id)
        if reason := self._validity(job):
            return {"status": reason}
        return job.result()

    def submit(self, grant, plan_id, request_id):
        if reason := self._guard(grant, *SUBMIT_RIGHTS):
            return reason
        job = self._plans.get(plan_id)
        if reason := self._validity(job):
            return reason
        if not isinstance(request_id, str) or not request_id or self._requests.get(request_id, job) is not job:
            return "CONFLICT"
        if job.request_id:
            return job.status if request_id == job.request_id else "CONFLICT"
        if job.status != "preview":
            return "INVALID_STAGE"
        job.request_id, job.status = request_id, "pending"
        self._requests[request_id] = job
        return job.status

    def owner_approve(self, plan_id):
        """Called by the trusted UI only. The returned handle stays on the host."""
        job = self._plans.get(plan_id)
        if (self._validity(job) or job.status != "pending"
                or self._guard(job.grant, *SUBMIT_RIGHTS)):
            return None
        job.status = "executing"
        return job

    def finish_review(self, job, *, held):
        """Simulate the last check and a single local change in one serial step."""
        if self._plans.get(job.plan_id) is not job or job.status != "executing":
            return "IGNORED"
        self.rechecks += 1
        job.reason = self._guard(job.grant, *SUBMIT_RIGHTS) or (
            "EXPIRED" if self.now >= job.until else self._blocker(job, held)
        )
        if job.reason:
            job.status = "blocked"
        else:
            self.amounts = (0, sum(job.amounts))
            self.revision += 1
            self.writes += 1
            job.status = "completed"
        return job.status


def interrupted_review(*, ledger, earlier_change=False):
    """Classify a failure after backup, possibly after the atomic transfer.

    'absent' means authoritative proof of no commit. A failed read is 'unavailable'.
    Keep the item separate from the outcome of other items.
    """
    applied = {"absent": False, "recorded": True, "unavailable": None}[ledger]
    item = "blocked" if applied is False else "unknown"
    return {"item": item, "transfer_applied": applied, "batch": "partial" if earlier_change else item,
            "resend": False}


def demonstrate(case):
    """Return the observations a fixture client and its owner can compare."""
    if case == "workspace":
        library = {"table"}
        a, b = Window("A", library), Window("B", library)
        library.add("chart")  # Owner approved a reusable panel, not a layout.
        args = dict(window="A", revision=1, panel="chart")
        diff = a.agent("preview", **args)
        proposal = a.agent("propose", **args)
        before = a.current
        decision = a.owner_accept(proposal)
        return dict(preview=diff, while_pending=before, owner=decision,
                    after={"A": a.current, "B": b.current})

    d = Desk()
    g = d.configure(permissions(["handoff"]), account="example")
    ref = "sample-17"
    d.preview(g, ref)  # First response lost. The client still knows the reference.
    d.now = 9
    trace = [d.status(g, preview_id=ref)]
    d.now = 10
    d.finish_preview(g, ref, held=6 if case == "late-refusal" else 7)
    trace.append(d.status(g, preview_id=ref))
    if case in ("recheck-failed", "approved"):
        # Only these two fixtures include a separate instruction to submit.
        plan_id = trace[-1]["plan_id"]
        trace.append({"status": d.submit(g, plan_id, "submit-1")})
        job = d.owner_approve(plan_id)
        trace.append(d.status(g, plan_id=plan_id))
        d.finish_review(job, held=6 if case == "recheck-failed" else 7)
        trace.append(d.status(g, plan_id=plan_id))
    return dict(observations=trace, preview_reads=d.reads, approval_rechecks=d.rechecks,
                writes=d.writes, holdings=d.amounts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True,
                        choices=["workspace", "preview-only", "late-refusal", "recheck-failed", "approved"])
    print(json.dumps(demonstrate(parser.parse_args().case), ensure_ascii=False, indent=2))
