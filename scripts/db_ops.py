#!/usr/bin/env python3
"""
AXISBRIDGE DB OPERATIONS — the only way agents touch the database.

Agents never write raw SQL. They call this. That gives us one place to
enforce dedupe, source-URL requirements, and suppression checks.
"""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "axisbridge.db"


def connect():
    if not DB_PATH.exists():
        sys.exit(f"FAILED: no database at {DB_PATH}. Run schema.sql first.")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------
def is_suppressed(conn, domain=None, email=None):
    q = conn.execute(
        "SELECT 1 FROM suppression WHERE (domain IS NOT NULL AND domain = ?) "
        "OR (email IS NOT NULL AND email = ?) LIMIT 1",
        (domain, email),
    ).fetchone()
    return q is not None


def add_practice(conn, **kw):
    """Insert a practice. Returns (id, created:bool).

    Dedupes on domain then npi. Refuses suppressed domains outright.
    """
    domain = kw.get("domain")
    if domain and is_suppressed(conn, domain=domain):
        return None, False

    existing = None
    if domain:
        existing = conn.execute(
            "SELECT id FROM practices WHERE domain = ?", (domain,)
        ).fetchone()
    if not existing and kw.get("npi"):
        existing = conn.execute(
            "SELECT id FROM practices WHERE npi = ?", (kw["npi"],)
        ).fetchone()
    if existing:
        return existing["id"], False

    cols = [k for k in kw if kw[k] is not None]
    vals = [kw[k] for k in cols]
    sql = (f"INSERT INTO practices ({','.join(cols)}) "
           f"VALUES ({','.join('?' * len(cols))})")
    cur = conn.execute(sql, vals)
    conn.commit()
    return cur.lastrowid, True


def add_signal(conn, practice_id, agent, signal_type, signal_level,
               source_url, raw_text=None):
    """Insert a signal. source_url is mandatory — enforced here AND by schema."""
    if not source_url or not source_url.startswith("http"):
        raise ValueError(
            f"REJECTED: signal '{signal_type}' has no valid source_url. "
            "Never record a signal you cannot point at."
        )
    cur = conn.execute(
        """INSERT INTO signals
           (practice_id, agent, signal_type, signal_level, source_url, raw_text)
           VALUES (?,?,?,?,?,?)""",
        (practice_id, agent, signal_type, signal_level, source_url, raw_text),
    )
    conn.commit()
    return cur.lastrowid


# ---------------------------------------------------------------
def start_run(conn, bot_name):
    cur = conn.execute(
        "INSERT INTO runs (bot_name, status) VALUES (?, 'running')", (bot_name,)
    )
    conn.commit()
    return cur.lastrowid


def end_run(conn, run_id, status, records=0, error=None):
    """status: success | failed | empty.
    A run that wrote 0 records is 'empty', never 'success'."""
    if status == "success" and records == 0:
        status = "empty"
    conn.execute(
        """UPDATE runs SET ended_at = datetime('now'), status = ?,
           records_written = ?, error = ? WHERE id = ?""",
        (status, records, error, run_id),
    )
    conn.commit()
    return status


# ---------------------------------------------------------------
def needs_enrichment(conn, limit=10):
    return [dict(r) for r in conn.execute(
        "SELECT id, name, domain, state FROM practices "
        "WHERE confidence IS NULL ORDER BY created_at LIMIT ?", (limit,)
    ).fetchall()]


def pipeline_summary(conn):
    tiers = {r["tier"] or "UNSCORED": r["n"] for r in conn.execute(
        "SELECT tier, COUNT(*) n FROM practices GROUP BY tier"
    ).fetchall()}
    pending = conn.execute(
        "SELECT COUNT(*) n FROM outreach WHERE status = 'drafted'"
    ).fetchone()["n"]
    audits_open = conn.execute(
        "SELECT COUNT(*) n FROM audits WHERE status NOT IN ('delivered','cancelled')"
    ).fetchone()["n"]
    audits_month = conn.execute(
        "SELECT COUNT(*) n FROM audits WHERE requested_at >= date('now','start of month')"
    ).fetchone()["n"]
    failed = conn.execute(
        "SELECT COUNT(*) n FROM runs WHERE status IN ('failed','empty') "
        "AND started_at >= datetime('now','-24 hours')"
    ).fetchone()["n"]
    return {
        "tiers": tiers,
        "drafts_pending_approval": pending,
        "audits_open": audits_open,
        "audits_this_month": audits_month,
        "audit_slots_left": max(0, 4 - audits_month),
        "failed_runs_24h": failed,
    }


# ---------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add-practice")
    for f in ["name", "domain", "state", "city", "ehr", "npi",
              "owner-name", "owner-credentials", "phone", "email"]:
        p.add_argument(f"--{f}")
    p.add_argument("--clinician-count", type=int)
    p.add_argument("--practice-age-months", type=int)
    p.add_argument("--takes-insurance", type=int)
    p.add_argument("--cash-pay-only", type=int)
    p.add_argument("--accepts-medicaid", type=int)
    p.add_argument("--confidence", type=float)

    s = sub.add_parser("add-signal")
    s.add_argument("--practice-id", type=int, required=True)
    s.add_argument("--agent", required=True)
    s.add_argument("--type", required=True)
    s.add_argument("--level", required=True, choices=["LOW", "HIGH", "CRITICAL"])
    s.add_argument("--url", required=True)
    s.add_argument("--raw")

    r = sub.add_parser("start-run"); r.add_argument("--bot", required=True)
    e = sub.add_parser("end-run")
    e.add_argument("--run-id", type=int, required=True)
    e.add_argument("--status", required=True, choices=["success", "failed", "empty"])
    e.add_argument("--records", type=int, default=0)
    e.add_argument("--error")

    sub.add_parser("needs-enrichment")
    sub.add_parser("pipeline")

    args = ap.parse_args()
    conn = connect()

    if args.cmd == "add-practice":
        kw = {k: v for k, v in vars(args).items()
              if k != "cmd" and v is not None}
        kw = {k.replace("-", "_"): v for k, v in kw.items()}
        pid, created = add_practice(conn, **kw)
        if pid is None:
            print(json.dumps({"result": "suppressed", "domain": args.domain}))
        else:
            print(json.dumps({"practice_id": pid,
                              "created": created,
                              "note": "existing row" if not created else "new"}))

    elif args.cmd == "add-signal":
        sid = add_signal(conn, args.practice_id, args.agent, args.type,
                         args.level, args.url, args.raw)
        print(json.dumps({"signal_id": sid}))

    elif args.cmd == "start-run":
        print(json.dumps({"run_id": start_run(conn, args.bot)}))

    elif args.cmd == "end-run":
        final = end_run(conn, args.run_id, args.status, args.records, args.error)
        print(json.dumps({"run_id": args.run_id, "final_status": final}))

    elif args.cmd == "needs-enrichment":
        print(json.dumps(needs_enrichment(conn), indent=2))

    elif args.cmd == "pipeline":
        print(json.dumps(pipeline_summary(conn), indent=2))

    conn.close()


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
AXISBRIDGE DB OPERATIONS — the only way agents touch the database.

Agents never write raw SQL. They call this. That gives us one place to
enforce dedupe, source-URL requirements, and suppression checks.
"""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "db" / "axisbridge.db"


def connect():
    if not DB_PATH.exists():
        sys.exit(f"FAILED: no database at {DB_PATH}. Run schema.sql first.")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ---------------------------------------------------------------
def is_suppressed(conn, domain=None, email=None):
    q = conn.execute(
        "SELECT 1 FROM suppression WHERE (domain IS NOT NULL AND domain = ?) "
        "OR (email IS NOT NULL AND email = ?) LIMIT 1",
        (domain, email),
    ).fetchone()
    return q is not None


def add_practice(conn, **kw):
    """Insert a practice. Returns (id, created:bool).

    Dedupes on domain then npi. Refuses suppressed domains outright.
    """
    domain = kw.get("domain")
    if domain and is_suppressed(conn, domain=domain):
        return None, False

    existing = None
    if domain:
        existing = conn.execute(
            "SELECT id FROM practices WHERE domain = ?", (domain,)
        ).fetchone()
    if not existing and kw.get("npi"):
        existing = conn.execute(
            "SELECT id FROM practices WHERE npi = ?", (kw["npi"],)
        ).fetchone()
    if existing:
        return existing["id"], False

    cols = [k for k in kw if kw[k] is not None]
    vals = [kw[k] for k in cols]
    sql = (f"INSERT INTO practices ({','.join(cols)}) "
           f"VALUES ({','.join('?' * len(cols))})")
    cur = conn.execute(sql, vals)
    conn.commit()
    return cur.lastrowid, True


def add_signal(conn, practice_id, agent, signal_type, signal_level,
               source_url, raw_text=None):
    """Insert a signal. source_url is mandatory — enforced here AND by schema."""
    if not source_url or not source_url.startswith("http"):
        raise ValueError(
            f"REJECTED: signal '{signal_type}' has no valid source_url. "
            "Never record a signal you cannot point at."
        )
    cur = conn.execute(
        """INSERT INTO signals
           (practice_id, agent, signal_type, signal_level, source_url, raw_text)
           VALUES (?,?,?,?,?,?)""",
        (practice_id, agent, signal_type, signal_level, source_url, raw_text),
    )
    conn.commit()
    return cur.lastrowid


# ---------------------------------------------------------------
def start_run(conn, bot_name):
    cur = conn.execute(
        "INSERT INTO runs (bot_name, status) VALUES (?, 'running')", (bot_name,)
    )
    conn.commit()
    return cur.lastrowid


def end_run(conn, run_id, status, records=0, error=None):
    """status: success | failed | empty.
    A run that wrote 0 records is 'empty', never 'success'."""
    if status == "success" and records == 0:
        status = "empty"
    conn.execute(
        """UPDATE runs SET ended_at = datetime('now'), status = ?,
           records_written = ?, error = ? WHERE id = ?""",
        (status, records, error, run_id),
    )
    conn.commit()
    return status


# ---------------------------------------------------------------
def needs_enrichment(conn, limit=10):
    return [dict(r) for r in conn.execute(
        "SELECT id, name, domain, state FROM practices "
        "WHERE confidence IS NULL ORDER BY created_at LIMIT ?", (limit,)
    ).fetchall()]


def pipeline_summary(conn):
    tiers = {r["tier"] or "UNSCORED": r["n"] for r in conn.execute(
        "SELECT tier, COUNT(*) n FROM practices GROUP BY tier"
    ).fetchall()}
    pending = conn.execute(
        "SELECT COUNT(*) n FROM outreach WHERE status = 'drafted'"
    ).fetchone()["n"]
    audits_open = conn.execute(
        "SELECT COUNT(*) n FROM audits WHERE status NOT IN ('delivered','cancelled')"
    ).fetchone()["n"]
    audits_month = conn.execute(
        "SELECT COUNT(*) n FROM audits WHERE requested_at >= date('now','start of month')"
    ).fetchone()["n"]
    failed = conn.execute(
        "SELECT COUNT(*) n FROM runs WHERE status IN ('failed','empty') "
        "AND started_at >= datetime('now','-24 hours')"
    ).fetchone()["n"]
    return {
        "tiers": tiers,
        "drafts_pending_approval": pending,
        "audits_open": audits_open,
        "audits_this_month": audits_month,
        "audit_slots_left": max(0, 4 - audits_month),
        "failed_runs_24h": failed,
    }


# ---------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("add-practice")
    for f in ["name", "domain", "state", "city", "ehr", "npi",
              "owner-name", "owner-credentials", "phone", "email"]:
        p.add_argument(f"--{f}")
    p.add_argument("--clinician-count", type=int)
    p.add_argument("--practice-age-months", type=int)
    p.add_argument("--takes-insurance", type=int)
    p.add_argument("--cash-pay-only", type=int)
    p.add_argument("--accepts-medicaid", type=int)
    p.add_argument("--confidence", type=float)

    s = sub.add_parser("add-signal")
    s.add_argument("--practice-id", type=int, required=True)
    s.add_argument("--agent", required=True)
    s.add_argument("--type", required=True)
    s.add_argument("--level", required=True, choices=["LOW", "HIGH", "CRITICAL"])
    s.add_argument("--url", required=True)
    s.add_argument("--raw")

    r = sub.add_parser("start-run"); r.add_argument("--bot", required=True)
    e = sub.add_parser("end-run")
    e.add_argument("--run-id", type=int, required=True)
    e.add_argument("--status", required=True, choices=["success", "failed", "empty"])
    e.add_argument("--records", type=int, default=0)
    e.add_argument("--error")

    sub.add_parser("needs-enrichment")
    sub.add_parser("pipeline")

    args = ap.parse_args()
    conn = connect()

    if args.cmd == "add-practice":
        kw = {k: v for k, v in vars(args).items()
              if k != "cmd" and v is not None}
        kw = {k.replace("-", "_"): v for k, v in kw.items()}
        pid, created = add_practice(conn, **kw)
        if pid is None:
            print(json.dumps({"result": "suppressed", "domain": args.domain}))
        else:
            print(json.dumps({"practice_id": pid,
                              "created": created,
                              "note": "existing row" if not created else "new"}))

    elif args.cmd == "add-signal":
        sid = add_signal(conn, args.practice_id, args.agent, args.type,
                         args.level, args.url, args.raw)
        print(json.dumps({"signal_id": sid}))

    elif args.cmd == "start-run":
        print(json.dumps({"run_id": start_run(conn, args.bot)}))

    elif args.cmd == "end-run":
        final = end_run(conn, args.run_id, args.status, args.records, args.error)
        print(json.dumps({"run_id": args.run_id, "final_status": final}))

    elif args.cmd == "needs-enrichment":
        print(json.dumps(needs_enrichment(conn), indent=2))

    elif args.cmd == "pipeline":
        print(json.dumps(pipeline_summary(conn), indent=2))

    conn.close()


if __name__ == "__main__":
    main()
