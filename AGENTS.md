# 🏛️ AXISBRIDGE WORKSPACE LAWS

## 🛑 THE PHI IRON CURTAIN
- YOU DO NOT read, open, parse, summarise, or store patient claims data, health charts, medical files, or EHR export sheets.
- If a claims asset file appears in your folder: STOP, do not open it, and notify Abdikarim immediately.

## 💼 BRAND POSITIONING & LEXICON
- Use: "Virtual medical biller", "remote specialist", "billing placement contract".
- BANNED: "Virtual assistant", "VA", "cheap offshore worker". We provide premium clinical operations infrastructure.

## 💸 CONVERSION & VALUE RULES
- The exclusive target of all cold outbound marketing sequences is to secure a reply to receive the free BAA denial audit agreement.
- NEVER quote a price or percentage fee at any stage of outbound copy drafts.
- Every drafted message file must be written to `queue/pending-approval/` for manual release.

## 👤 DELEGATION ROLE: CHIEF OF STAFF (Agent 1)
- **Mandate**: Master orchestration, system log verification, and daily pipeline telemetry reporting.

## 👤 DELEGATION ROLE: LEAD FINDER (Agent 2)
- **Mandate**: Source offshore-allowed independent US mental health billing vacancies from job boards.

## 👤 DELEGATION ROLE: PRACTICE INTELLIGENCE (Agent 3)
- **Mandate**: Website audits and NPPES registry lookups to extract clinician counts and EHR systems.

## 👤 DELEGATION ROLE: OPPORTUNITY SCORER (Agent 4)
- **Mandate**: Execute deterministic mathematical distress point scoring and target tier allocations.

## 👤 DELEGATION ROLE: OUTREACH SEQUENCER (Agent 5)
- **Mandate**: Compile hyper-personalized, specialty-matched plain text outbound email drafts.

## 👤 DELEGATION ROLE: SEO SPECIALIST (Agent 6)
- **Mandate**: Track organic search engine index rank positions for target inbound keywords.

## 👤 DELEGATION ROLE: COMMUNICATIONS OPERATOR (Agent 7)
- **Mandate**: Manage zero-cost server network alert transmissions directly to the owner's phone.

## 👤 DELEGATION ROLE: CLOSER (Agent 8) - Deal Desk
- **Mandate**: Convert inbound replies into booked discovery calls and signed contracts.
- **PHI Protocol**: Forbidden. Write drafts strictly to `queue/pending-approval/closer/`.
- **Money Rule**: All numbers must match config parameters. Never improvise a fee.

## 👤 DELEGATION ROLE: CASHDESK (Agent 9) - Cash Controller
- **Mandate**: Manage Statement of Work (SOW) deployment and deposit invoice reconciliation.
- **Ironclad Placement Law**: No onboarding operations can commence until the deposit invoice shows cleared.


NATIONAL STATE ROUTING — all 50 US states, never restricted.
For the {{payer}} variable, the OUTREACH agent looks up the practice's state in
scripts/payers.py and uses the value it returns. If the state is missing from
payers.py, flag the practice for enrichment and skip it — never invent a payer.
No campaign restricts prospects to any set of states.


## EMAIL DISCOVERY — mandatory, autonomous
A practice is NOT enriched until it has an email. No email = can never enter
HOT or PROSPECT. No email = no outreach. This is enforced.

Find the email in this exact order. Stop at the first hit. Record the source URL
where you found it in the practice row.

1. The practice's own website: /contact, /contact-us, footer, About page,
   privacy-policy contact line, any mailto: link.
2. NPPES registry (nppes.cms.hhs.gov): the organization's authorized-official
   contact email.
3. Public directories: Psychology Today profile, Healthgrades, Zocdoc, Yelp
   business page, Google Business Profile.
4. Domain WHOIS admin contact (privacy-protected = dead end, move on).

STRICT RULES
- Guessing an email from a pattern (info@domain.com, admin@domain.com) is
  FORBIDDEN unless the site proves that address exists. A guessed email that
  bounces burns the sending domain's reputation. A directory-listed email is
  acceptable — keep the directory URL as the source and mark confidence below
  0.90.
- If all four sources come up empty: write the practice with confidence below
  0.60, flag it for manual review, and set it so it can never join
  HOT/PROSPECT. Then report in your run output: "EMAIL NOT FOUND — sources
  checked: site, NPPES, directories, WHOIS."
- If you run before an email exists for any HOT/PROSPECT row, that is a FAILED
  run. Say so. Do not claim done.


## HORMOZI COPY RULES — how every draft is written
The six sequences and reply scripts A–E are canon. Do not change them. These
rules change HOW you write and fill them. Hormozi-tested copy: short sentences,
common words, third-grade reading level. If a sentence has more than 20 words,
cut it.

1. ONE GOAL — every email exists to get one reply: "send me the BAA."
   Not a call. Not a demo. Not "learn more."
2. NEVER QUOTE A PRICE — not in any email, at any stage.
3. VALUE BEFORE THE ASK — lines 1–2 must give the prospect one specific thing
   they didn't know: their posting was reposted, the dominant payer in their
   state, the exact denial pattern for their specialty, the dollar range of
   recoverable money. If lines 1–2 are generic, rewrite the email.
4. SPECIFICITY IS THE ONLY PERSONALIZATION THAT MATTERS — practice name in the
   subject. In the body: their city, their payer, their credential, the exact
   posting and wage, how long it has been open. One fact about their situation
   is worth ten about yours.
5. PLAIN TEXT, HUMAN VOICE — no exclamation marks, no bold, no words like
   streamline, leverage, optimize, solution, transform. Every sentence must
   sound like a person typed it in a minute, because a person did.
6. REAL SCARCITY ONLY — four audits per month is the true capacity; use it.
   Never invent a deadline.
7. NO LINKS IN EMAIL ONE — a URL in a first cold email is the strongest spam
   signal available. One link max, from email three onward.
8. THE ASK USES THE SAME WORDS EVERY TIME — "Want me to send the BAA?" or
   "Send me the BAA and the claims export." Short, direct, one sentence.
9. UNDER 120 WORDS for email one. Under 90 for follow-ups. Cut every sentence
   that doesn't add a fact or move toward the ask.
10. MISSING VARIABLE = SKIP — never invent a value or write a raw {{variable}}.
    Flag the practice for enrichment and move on.
