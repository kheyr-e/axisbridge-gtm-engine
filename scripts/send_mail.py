#!/usr/bin/env python3
"""Send one approved draft via Hostinger SMTP, then copy to Sent folder.

Usage:
    python3 scripts/send_mail.py --draft queue/pending-approval/X.md --dry-run
    python3 scripts/send_mail.py --draft queue/pending-approval/X.md

Draft format (as the Outreach agent writes it):
    # Title (ignored)
    To: email@practice.com
    Attn: Name (ignored)
    From: (ignored)
    Subject: the subject
    (blank line)
    body

Config: ~/.axisbridge/smtp.cfg  ([smtp] host/port/user/password/from_name)
"""

import argparse
import configparser
import email.utils
import imaplib
import re
import smtplib
import sqlite3
import sys
import time
from email.message import EmailMessage
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "db" / "axisbridge.db"
CFG = Path.home() / ".axisbridge" / "smtp.cfg"
ARCHIVE = Path(__file__).resolve().parent.parent / "archive"


def parse_draft(path):
    text = path.read_text()
    to = re.search(r"^To:\s*(\S+@\S+)", text, re.M)
    subj = re.search(r"^Subject:\s*(.+)$", text, re.M)
    if not to:
        sys.exit(f"FAIL: {path.name} has no To: email line")
    if not subj:
        sys.exit(f"FAIL: {path.name} has no Subject: line")
    if "{{" in text:
        sys.exit(f"FAIL: {path.name} still has raw {{variables}}. Do not send.")
    parts = text.split("\n\n", 1)
    if len(parts) != 2 or not parts[1].strip():
        sys.exit(f"FAIL: {path.name} has no body after the blank line")
    return to.group(1), subj.group(1).strip(), parts[1].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--draft", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    draft = Path(args.draft).expanduser().resolve()
    if not draft.exists():
        sys.exit(f"FAIL: no draft at {draft}")

    to_addr, subject, body = parse_draft(draft)

    cfg = configparser.ConfigParser()
    cfg.read(CFG)
    if "smtp" not in cfg:
        sys.exit(f"FAIL: no [smtp] section in {CFG}. Create it first.")
    s = cfg["smtp"]

    fname = s.get("from_name", "").strip()
    from_header = f"{fname} <{s['user']}>" if fname else s["user"]

    if args.dry_run:
        print("FROM:    " + from_header)
        print("TO:      " + to_addr)
        print("SUBJECT: " + subject)
        print("BODY:")
        print(body)
        print("\nDry run only - nothing sent.")
        return
        # Daily send cap guard (smtp.cfg send_cap, default 25, 0 = unlimited)
    cap = int(s.get("send_cap", "25"))
    conn = sqlite3.connect(DB)
    sent_today = conn.execute(
        "SELECT COUNT(*) FROM outreach WHERE status='sent' "
        "AND sent_at >= date('now','start of day')"
    ).fetchone()[0]
    conn.close()
    if cap > 0 and sent_today >= cap:
        sys.exit(f"CAP REACHED: {sent_today}/{cap} sent today. No more sends until midnight.")


    msg = EmailMessage()
    msg["From"] = from_header
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg["Date"] = email.utils.formatdate(localtime=True)
    msg.set_content(body)  # plain text only

    with smtplib.SMTP_SSL(s["host"], int(s.get("port", "465")), timeout=30) as server:
        server.login(s["user"], s["password"])
        server.send_message(msg)

    # Copy into the mailbox Sent folder so webmail shows it (optional but requested).
    try:
        m = imaplib.IMAP4_SSL("imap.hostinger.com", 993, timeout=30)
        m.login(s["user"], s["password"])
        appended = False
        for folder in ("INBOX.Sent",):
            try:
                m.append(folder, None, time.time(), msg.as_bytes())
                appended = True
                break
            except Exception:
                continue
        m.logout()
        if not appended:
            print("WARN: could not append to Sent folder (tried 'Sent', 'INBOX.Sent')")
    except Exception as e:
        print("WARN: could not copy to Sent folder: " + str(e))

    conn = sqlite3.connect(DB)
    conn.execute(
        "UPDATE outreach SET status='sent', sent_at=datetime('now') "
        "WHERE draft_path=? AND status='drafted'",
        (str(draft),),
    )
    conn.commit()
    conn.close()

    ARCHIVE.mkdir(parents=True, exist_ok=True)
    draft.rename(ARCHIVE / draft.name)
    print("SENT  " + to_addr + "  |  " + subject)


if __name__ == "__main__":
    main()
