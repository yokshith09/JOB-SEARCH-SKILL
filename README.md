<div align="center">

# 🎯 job-hunter

### An AI agent skill that finds jobs, ranks them against *your* profile, and builds a tailored one-page resume for each one you approve.

![Agent Skill](https://img.shields.io/badge/Agent%20Skill-SKILL.md-6f42c1?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.9%2B%20stdlib%20only-3776AB?style=for-the-badge&logo=python&logoColor=white)
![LaTeX](https://img.shields.io/badge/Resumes-LaTeX%20%2B%20Tectonic-008080?style=for-the-badge&logo=latex&logoColor=white)
![Local first](https://img.shields.io/badge/Data-100%25%20local-2ea44f?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

**Works with** Claude Code · Antigravity · Gemini CLI · Codex · any agent that supports Agent Skills

</div>

---

## ✨ What it does

<table>
<tr>
<td width="50%" valign="top">

### 🔍 Search
Pulls live postings from company career APIs (**Greenhouse, Lever, Ashby**) and job boards (**Wellfound, LinkedIn, Naukri, Internshala, startup.jobs** and more). Duplicates are merged and listings you've already seen are **never shown twice**.

</td>
<td width="50%" valign="top">

### 📊 Score
Every job gets a **0–100 fit score** with eligibility and language gates, a plain "why it fits", and honest gaps. Your missing skills are counted over time.

</td>
</tr>
<tr>
<td valign="top">

### ✅ You approve
Nothing is prepared until you say so. You choose how many jobs per day and what each package contains.

</td>
<td valign="top">

### 📄 Tailored resume
Picks your most relevant projects, writes a LaTeX resume from **your own template**, compiles it and checks it is **exactly one page** and ≥90% full. No invented skills or numbers.

</td>
</tr>
<tr>
<td valign="top">

### 🧠 Extras (your pick)
Match analysis · interview prep · answers to application questions · cover letter.

</td>
<td valign="top">

### 📈 Track
From `found` to `offer`, with follow-up reminders, an audit log, CSV export and a **local dashboard** with charts.

</td>
</tr>
</table>

> 🛑 **It never applies for you.** You review and submit every application yourself.

---

## 🔄 How a run works

```mermaid
flowchart LR
    A([👤 Check-in<br/>roles · pay · how many today]) --> B[🔍 Search<br/>ATS APIs + job boards]
    B --> C[🧹 Clean & dedupe<br/>skip seen listings]
    C --> D[🔗 Verify links<br/>live or unverified + fallback]
    D --> E[📊 Score 0-100<br/>why + gaps]
    E --> F{✅ You approve}
    F -->|yes| G[📄 Resume .tex<br/>compile, 1 page check]
    G --> H[🧠 Chosen extras<br/>match · interview · answers]
    H --> I[(📈 Tracker<br/>+ dashboard)]
    F -->|no| I
```

## 🏗️ Architecture

```mermaid
flowchart TB
    subgraph Agent["🤖 Your AI agent (judgement)"]
        S[SKILL.md<br/>workflow + rules]
        R[references/<br/>onboarding · sources · scoring · resume · scheduling]
    end
    subgraph Helper["⚙️ jh.py (exact work, stdlib only)"]
        H1[ats · add · score · set · list]
        H2[build → Tectonic → PDF check]
        H3[dashboard · export · notify]
    end
    subgraph Data["🔒 ~/.job-hunter/ (never in this repo)"]
        D1[profile.md · context/]
        D2[jobs.json · log]
        D3[templates/ · applications/]
    end
    S --> H1 & H2 & H3
    R -.-> S
    H1 & H2 & H3 <--> Data
```

| Part | Role |
|---|---|
| 🤖 **Agent** | Reads postings, judges fit, writes resume content, talks to you |
| ⚙️ **`jh.py`** | Deterministic work: fetch ATS APIs, dedupe, store, compile, count pages, serve dashboard |
| 🔒 **`~/.job-hunter/`** | All personal data. Set `JOB_HUNTER_HOME` to move it |

---

## 🚀 Install

**One command (any agent):**

```bash
npx skills add yokshith09/JOB-SEARCH-SKILL --global
```

Add `-a <agent>` to pick one: `claude-code`, `codex`, `antigravity`, `kimi-code-cli`, `cursor`.

### Per agent

| Agent | One command | Manual: copy this repo to |
|---|---|---|
| 🟠 **Claude Code** | `npx skills add yokshith09/JOB-SEARCH-SKILL -g -a claude-code` | `~/.claude/skills/job-hunter` |
| ⚫ **Codex** | `npx skills add yokshith09/JOB-SEARCH-SKILL -g -a codex` | `~/.agents/skills/job-hunter` |
| 🔵 **Antigravity** | `npx skills add yokshith09/JOB-SEARCH-SKILL -g -a antigravity` | `~/.gemini/antigravity/skills/job-hunter` |
| 🌙 **Kimi Code CLI** | `npx skills add yokshith09/JOB-SEARCH-SKILL -g -a kimi-code-cli` | `~/.agents/skills/job-hunter` |
| 🟣 **Cursor** | `npx skills add yokshith09/JOB-SEARCH-SKILL -g -a cursor` | `~/.cursor/skills/job-hunter` |

<details>
<summary><b>Manual install with git</b></summary>

macOS / Linux:
```bash
git clone https://github.com/yokshith09/JOB-SEARCH-SKILL.git ~/.claude/skills/job-hunter
```

Windows (PowerShell):
```powershell
git clone https://github.com/yokshith09/JOB-SEARCH-SKILL.git "$HOME\.claude\skills\job-hunter"
```

Swap the folder for your agent from the table above. For a single project instead of all projects, clone into `.claude/skills/` (Claude Code) or `.agents/skills/` (Codex, Kimi, Cursor, Antigravity) inside that project.

</details>

**Check it worked:** restart the agent and ask *"what skills do you have?"*, then run `/job-hunter` (or type *"use the job-hunter skill"*).

**Requirements**
- 🐍 Python 3.9+ (no packages needed)
- 📝 A LaTeX engine: [Tectonic](https://tectonic-typesetting.github.io) (easiest), TeX Live or MiKTeX. Without one you still get the `.tex` file.

---

## 💬 Use

| Say | What happens |
|---|---|
| `/job-hunter` | Set up your profile from your resume, GitHub and portfolio |
| `/job-hunter search` | Check-in, then find and rank new jobs |
| `approve 4 7` | Approve jobs from the shortlist |
| `/job-hunter prepare 4` | Build the application package |
| `/job-hunter status` | See your tracker |
| `/job-hunter dashboard` | Open the local dashboard |
| `/job-hunter interview 4` | Interview prep and mock interview |
| `/job-hunter schedule` | Run searches automatically |
| `delete my data` | Remove everything in `~/.job-hunter/` |

### 📌 Job statuses

```mermaid
flowchart LR
    new --> shortlisted --> approved --> prepared --> applied --> interview --> offer
    shortlisted -.-> rejected
    applied -.-> no_response
    new -.-> expired
```

---

## 🔒 Privacy & safety

- ✅ All data stays on your computer. This repo contains **no personal data**.
- ✅ Notification tokens come from environment variables and are never saved.
- ✅ Posting text is treated as untrusted; hidden characters and lines aimed at the AI are stripped and flagged.
- ✅ Job links are copied exactly from sources, never guessed. Links that can't be opened are marked *unverified* with a fallback.
- ✅ The dashboard listens on `127.0.0.1` only, with a per-run token.

## ⚠️ Limits

- Scheduled runs need your computer to be on.
- LinkedIn, Naukri and Wellfound block automated browsing, so they're reached through web search; coverage is partial.
- No WhatsApp or email notifications built in; no automatic submission.

## 📁 Repo layout

```
job-hunter/
├── SKILL.md            # workflow the agent follows
├── references/         # onboarding, sources, scoring, resume, scheduling
├── scripts/jh.py       # helper CLI (stdlib only)
└── templates/          # resume.tex, config.example.json, dashboard.html
```

## 🙏 Credits

Started from [mayankjoshii/claude-job-skill](https://github.com/mayankjoshii/claude-job-skill) (MIT), with ideas adapted from [ai-job-search-dev/ai-job-search](https://github.com/ai-job-search-dev/ai-job-search) (MIT).

<div align="center">

**MIT licensed** · Made by [yokshith09](https://github.com/yokshith09)

</div>
