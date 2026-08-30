import os
import subprocess

# Define production-grade GTM automation matrix layout using generic placeholders
cron_data = """# 🤖 AXISBRIDGE AUTOMATION PIPELINE SCHEDULE

# 1. Lead Finder & Filtering: Every Monday and Thursday at 05:00 AM
0 5 * * 1,4 /home/opc/.local/bin/hermes chat -q "[DELEGATION: LEAD FINDER] Run an autonomous scan on Indeed/ZipRecruiter for remote/offshore-allowed billing vacancies from the last 7 days. Append new prospects and signals to the database."

# 2. Intel & Enrichment: Every Monday and Thursday at 06:00 AM
0 6 * * 1,4 /home/opc/.local/bin/hermes chat -q "[DELEGATION: PRACTICE INTELLIGENCE] Fetch all unscored leads and run NPPES/website data enrichment."

# 3. Scorer & Copy Writer: Every Monday and Thursday at 07:00 AM
0 7 * * 1,4 /home/opc/.local/bin/hermes chat -q "[DELEGATION: SCORER & OUTREACH] Score all enriched leads, assign tiers, and write compliant Sequence 4 Day 1 text drafts to queue/pending-approval/."

# 4. Global Pipelines Alert: Every Monday and Thursday at 08:00 AM
0 8 * * 1,4 /usr/bin/python3 -c "import subprocess; p=subprocess.check_output(['/usr/bin/python3', '/home/opc/axisbridge/scripts/db_ops.py', 'pipeline']).decode(); subprocess.run(['/usr/bin/curl', '-s', '-X', 'POST', 'https://telegram.org', '-d', 'chat_id=YOUR_CHAT_ID', '-d', f'text={p}'])"

# 5. SEO Rank Tracker: Every Sunday at 05:00 AM
0 5 * * 0 /home/opc/.local/bin/hermes chat -q "[DELEGATION: SEO ENGINE] Check active Google index positions for our top 5 target mental health billing keywords and write to the seo tracking table."

# 💰 Revenue Gate Alerts: Check for new briefs or close packs every 15 minutes
*/15 * * * * [ -n "$(ls -A /home/opc/axisbridge/queue/pending-approval/closer/)" ] || [ -n "$(ls -A /home/opc/axisbridge/queue/pending-approval/cashdesk/)" ] && /usr/bin/curl -s -X POST "https://telegram.org" -d "chat_id=YOUR_CHAT_ID" -d "text=🚨 Axisbridge Deal Desk Notice: New Revenue Drafts (Brief/Close Pack) are waiting for your manual approval on the server."
"""

with open("raw_cron.txt", "w") as f:
    f.write(cron_data)

subprocess.run("crontab raw_cron.txt", shell=True)
os.remove("raw_cron.txt")
print("✅ Sanitised Portfolio Crontab Compiled Safely!")
