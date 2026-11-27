# Scheduling and notifications

## How scheduled runs work

Everything is stored locally, so the scheduled run happens on the user's computer: the OS
scheduler starts the agent in headless mode with the prompt `/job-hunter run`. The computer has
to be on at that time; a run that's missed simply happens next time.

A cloud runner can't see `~/.job-hunter/`, so it isn't used. A user who wants runs while their
computer is off can host the folder and the agent on an always-on machine (a home server or a
small VPS) and schedule it there the same way.

## Setting it up

Ask: how often (daily / weekdays / every N hours), what time, and which time zone. Then create
the schedule for the agent and OS in use, show the user exactly what you're creating, and get a
yes first.

**Claude Code**

- In the Claude desktop app, prefer its built-in scheduled tasks if available.
- Otherwise run headless:
  `claude -p "/job-hunter run" --allowedTools "Bash(python:*),WebSearch,WebFetch,Read,Write,Edit"`

**Codex CLI:** `codex exec "/job-hunter run"` (or the prompt "Use the job-hunter skill to do an
unattended run").

**Gemini CLI and others:** the agent's non-interactive mode with the same prompt.

**Windows Task Scheduler** (example, daily at 07:30):

```
schtasks /Create /TN "JobHunter" /SC DAILY /ST 07:30 /TR "cmd /c cd /d %USERPROFILE% && claude -p \"/job-hunter run\" >> %USERPROFILE%\.job-hunter\run.log 2>&1"
```

**macOS / Linux cron** (daily at 07:30):

```
30 7 * * * cd ~ && claude -p "/job-hunter run" >> ~/.job-hunter/run.log 2>&1
```

Record the schedule in `config.json` → `schedule` so it can be shown, changed or removed later.
To remove it: `schtasks /Delete /TN "JobHunter" /F` or delete the cron line.

## Cost estimate (show before enabling)

Use the user's limits and this rough guide. Say plainly that it's an estimate.

| Step | Approximate tokens |
|---|---|
| Each source checked | 3,000–8,000 |
| Each new job read and scored | 1,500–3,000 |
| Each resume prepared (with rebuilds) | 15,000–30,000 |

Example: 8 sources, 40 new jobs, daily ≈ 8×5k + 40×2k = 120k tokens per run (about 3.6M per
month). Lowering `max_sources_per_run` and `max_new_jobs_per_run` cuts it proportionally.
Unattended runs don't prepare resumes, so that cost only comes when the user approves jobs.

Limits in `config.json` → `limits`:

| Key | Meaning | Default |
|---|---|---|
| `max_sources_per_run` | Sources checked per run | 8 |
| `max_new_jobs_per_run` | New postings read and scored per run | 40 |
| `daily_shortlist` | Jobs shown or sent per day | 10 |
| `max_prepared_per_day` | Application packages per day | 5 |

Stop collecting when a limit is reached and say so in the run summary.

## Notifications

`jh.py notify` sends the shortlist to the channels turned on in `config.json` → `notify`. Tokens
come from environment variables, never from the config file.

| Channel | Setup | Environment variables |
|---|---|---|
| ntfy | Pick a hard-to-guess topic name; install the ntfy app and subscribe to it. No account needed. | `JH_NTFY_TOPIC` (optional `JH_NTFY_SERVER`) |
| Telegram | Create a bot with @BotFather, send it a message, get your chat id. | `JH_TELEGRAM_TOKEN`, `JH_TELEGRAM_CHAT_ID` |
| Discord | Channel settings → Integrations → Webhooks → copy URL. | `JH_DISCORD_WEBHOOK` |
| Slack | Create an incoming webhook for a channel. | `JH_SLACK_WEBHOOK` |

Ask before enabling any channel. Test it with `jh.py notify "Job Hunter test"`.

Not supported: **WhatsApp** automated messages need a verified WhatsApp Business account through a
paid provider, which isn't practical for personal use. **Email** needs SMTP credentials; use ntfy
(it can forward to email) if the user wants email.

Approval stays in the agent: the digest lists job numbers, and the user replies in their next
session ("approve 12 15").
