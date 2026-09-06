#!/usr/bin/env python3
"""check_mail.py - watch anthony@ for replies & bounces, ping Telegram.

Read-only. Never sends mail, never marks messages. Uses alert.py for Telegram.
State (last seen UID) in ~/.axisbridge/mailcheck_state.json
"""

import configparser
import email.header
import email.message
import imaplib
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

IMAP_HOST = "imap.hostinger.com"
IMAP_PORT = 993
CFG = Path.home() / ".axisbridge" / "smtp.cfg"
STATE = Path.home() / ".axisbridge" / "mailcheck_state.json"
LOG = Path.home() / ".axisbridge" / "mailcheck.log"
ALERT = "/home/opc/axisbridge/scripts/alert.py"

BOUNCE_PATTERNS = [
    "undeliverable", "delivery status notification", "delivery failure",
    "mail delivery failed", "mailer-daemon", "message delivery failure",
    "returned mail", "failure notice",
]


def log(msg):
    with open(LOG, "a") as f:
        f.write(f"{datetime.now().isoformat()}  {msg}\n")


def decode(s):
    if not s:
        return ""
    out = []
    for text, enc in email.header.decode_header(s):
        if isinstance(text, bytes):
            try:
                out.append(text.decode(enc or "utf-8", "replace"))
            except Exception:
                out.append(text.decode("utf-8", "replace"))
        else:
            out.append(text)
    return "".join(out)


def classify(subject, from_addr):
    s = (decode(subject) or "").lower()
    f = (from_addr or "").lower()
    for pat in BOUNCE_PATTERNS:
        if pat in s or pat in f:
            return "BOUNCE"
    return "REPLY"


def push(text):
    try:
        subprocess.run([sys.executable, ALERT, text], check=False)
    except Exception as e:
        log("alert.py failed: " + str(e))


def fetch_headers(m, uid):
    typ, data = m.uid("fetch", str(uid), "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
    if typ != "OK" or not data or not data[0]:
        return None
    raw = data[0]
    if isinstance(raw, tuple) and raw[1]:
        try:
            return email.message_from_bytes(raw[1])
        except Exception:
            return None
    return None


def main():
    cfg = configparser.ConfigParser()
    cfg.read(CFG)
    if "smtp" not in cfg:
        log("no smtp config")
        sys.exit(1)
    s = cfg["smtp"]

    state = {}
    if STATE.exists():
        try:
            state = json.loads(STATE.read_text())
        except Exception:
            state = {}

    m = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT, timeout=30)
    m.login(s["user"], s["password"])
    typ, _ = m.select("INBOX", readonly=True)
    if typ != "OK":
        log("cannot select INBOX")
        m.logout()
        sys.exit(1)

    uidvalidity = None
    resp = m.response("UIDVALIDITY")
    if resp and resp[0]:
        try:
            uidvalidity = int(resp[0].split()[-1])
        except Exception:
            uidvalidity = None

    typ, data = m.uid("search", None, "ALL")
    uids = [int(x) for x in data[0].split()] if data and data[0] else []
    uids.sort()

    last_uid = 0 if state.get("uidvalidity") != uidvalidity else int(state.get("last_uid", 0))
    new = [u for u in uids if u > last_uid]

    if new:
        for uid in new:
            hdr = fetch_headers(m, uid)
            if hdr is None:
                continue
            from_addr = decode(hdr.get("From", ""))
            subject = decode(hdr.get("Subject", ""))
            kind = classify(subject, from_addr)
            text = (f"⚠️ BOUNCE - re-enrich practice\n" if kind == "BOUNCE"
                    else "📥 NEW MAIL - anthony@\n")
            text += f"FROM:    {from_addr}\nSUBJECT: {subject}"
            push(text)
            log(f"{kind} alert -> {from_addr} | {subject}")
            state["last_uid"] = uid

    state["uidvalidity"] = uidvalidity
    STATE.write_text(json.dumps(state))
    m.logout()


if __name__ == "__main__":
    main()
