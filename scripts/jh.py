#!/usr/bin/env python3
"""Job Hunter helper: local job store, career-API fetch, LaTeX build check, notifications.

Standard library only. Data lives in ~/.job-hunter (override with JOB_HUNTER_HOME).
Run `python jh.py -h` for commands.
"""
import argparse
import csv
import html
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HOME = Path(os.environ.get("JOB_HUNTER_HOME", Path.home() / ".job-hunter"))
SKILL_DIR = Path(__file__).resolve().parent.parent
STATUSES = ["new", "shortlisted", "approved", "prepared", "applied", "interview", "offer",
            "rejected", "no_response", "saved", "expired", "withdrawn"]
UA = "job-hunter-skill/1.0 (personal job search)"

# Postings are untrusted third-party text. Strip characters that hide content and quote
# lines that address an AI instead of a reader, so the agent and the user can see them.
INVISIBLE = re.compile("[­​-‏‪-‮⁠-⁤⁦-⁩﻿"
                       "\U000E0000-\U000E007F]")
TAMPER = re.compile("[‪-‮⁦-⁩\U000E0000-\U000E007F]")
AGENT_LINE = re.compile(
    r"ignore (all |any )?(the )?(previous|prior|above|earlier) (instructions|prompts|rules)"
    r"|disregard .{0,40}instructions|system prompt|you are (an? |the )?(ai|assistant|language model"
    r"|llm|chatbot|agent)|as an ai\b|\b(ai|llm|assistant|agent)s?,? (must|should|please|are required)"
    r"|(rate|score|rank) (this|the) (candidate|applicant|resume|cv) (as|at|highly)", re.I)


def sanitize(text):
    """Return (clean_text, flags)."""
    text = text or ""
    flags = []
    if TAMPER.search(text):
        flags.append("hidden or direction-changing characters were removed")
    clean = INVISIBLE.sub("", text)
    for line in clean.splitlines():
        if AGENT_LINE.search(line):
            flags.append("instruction aimed at an AI: " + line.strip()[:160])
    return clean, flags


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def log(event, **data):
    HOME.mkdir(parents=True, exist_ok=True)
    with open(HOME / "log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": now(), "event": event, **data}, ensure_ascii=False) + "\n")


def load_jobs():
    path = HOME / "jobs.json"
    if not path.exists():
        return {"next_id": 1, "jobs": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def save_jobs(db):
    path = HOME / "jobs.json"
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(db, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def load_config():
    path = HOME / "config.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def get_job(db, job_id):
    job = db["jobs"].get(str(job_id))
    if not job:
        sys.exit(f"No job with id {job_id}")
    return job


# ---------- init / wipe ----------

def cmd_init(args):
    for sub in ("applications", "templates", "digests"):
        (HOME / sub).mkdir(parents=True, exist_ok=True)
    cfg = HOME / "config.json"
    if not cfg.exists():
        shutil.copy(SKILL_DIR / "templates" / "config.example.json", cfg)
    if not (HOME / "jobs.json").exists():
        save_jobs({"next_id": 1, "jobs": {}})
    log("init")
    print(f"Ready: {HOME}")


def cmd_wipe(args):
    if not args.yes:
        sys.exit("Refusing to delete without --yes")
    if HOME.exists():
        shutil.rmtree(HOME)
    print(f"Deleted {HOME}")


# ---------- career APIs ----------

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def strip_html(text):
    text = html.unescape(text or "")
    text = re.sub(r"<(br|/p|/li|/h\d)[^>]*>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"\n\s*\n+", "\n\n", html.unescape(text)).strip()


def ms_to_date(ms):
    return datetime.fromtimestamp(ms / 1000, timezone.utc).date().isoformat() if ms else ""


def from_greenhouse(slug):
    data = fetch_json(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
    return [{
        "title": j.get("title", ""),
        "company": slug,
        "location": (j.get("location") or {}).get("name", ""),
        "url": j.get("absolute_url", ""),
        "posted": (j.get("first_published") or j.get("updated_at") or "")[:10],
        "description": strip_html(j.get("content")),
        "source": "greenhouse",
    } for j in data.get("jobs", [])]


def from_lever(slug):
    data = fetch_json(f"https://api.lever.co/v0/postings/{slug}?mode=json")
    jobs = []
    for j in data:
        cat = j.get("categories") or {}
        parts = [j.get("descriptionPlain", "")]
        for lst in j.get("lists") or []:
            parts.append(lst.get("text", "") + "\n" + strip_html(lst.get("content")))
        parts.append(j.get("additionalPlain", ""))
        jobs.append({
            "title": j.get("text", ""),
            "company": slug,
            "location": cat.get("location", ""),
            "remote": j.get("workplaceType", ""),
            "employment_type": cat.get("commitment", ""),
            "url": j.get("hostedUrl", ""),
            "posted": ms_to_date(j.get("createdAt")),
            "description": "\n\n".join(p for p in parts if p).strip(),
            "source": "lever",
        })
    return jobs


def from_ashby(slug):
    data = fetch_json(
        f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true")
    return [{
        "title": j.get("title", ""),
        "company": slug,
        "location": j.get("location", ""),
        "remote": "remote" if j.get("isRemote") else (j.get("workplaceType") or "").lower(),
        "employment_type": j.get("employmentType", ""),
        "salary": (j.get("compensation") or {}).get("compensationTierSummary", "") or "",
        "url": j.get("jobUrl", ""),
        "posted": (j.get("publishedAt") or "")[:10],
        "description": j.get("descriptionPlain") or strip_html(j.get("descriptionHtml")),
        "source": "ashby",
    } for j in data.get("jobs", []) if j.get("isListed", True)]


ATS = {"greenhouse": from_greenhouse, "lever": from_lever, "ashby": from_ashby}


def cmd_ats(args):
    try:
        jobs = ATS[args.ats](args.slug)
    except urllib.error.HTTPError as e:
        sys.exit(f"{args.ats}/{args.slug}: HTTP {e.code} (wrong slug or board not public)")
    except urllib.error.URLError as e:
        sys.exit(f"{args.ats}/{args.slug}: network error {e.reason}")
    if args.company:
        for j in jobs:
            j["company"] = args.company
    if args.match:
        pat = re.compile(args.match, re.I)
        jobs = [j for j in jobs if pat.search(j["title"])]
    out = json.dumps(jobs, indent=1, ensure_ascii=False)
    if args.out:
        Path(args.out).write_text(out, encoding="utf-8")
        print(f"{len(jobs)} jobs -> {args.out}")
    else:
        print(out)


# ---------- job store ----------

def dedupe_key(job):
    norm = lambda s: re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
    return f"{norm(job.get('company'))}|{norm(job.get('title'))}|{norm(job.get('location'))}"


def norm_url(u):
    # same posting often comes back with tracking params, fragments or a trailing slash
    return re.sub(r"[?#].*$", "", (u or "").strip()).rstrip("/").lower()


def cmd_add(args):
    raw = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
    incoming = json.loads(raw)
    if isinstance(incoming, dict):
        incoming = [incoming]
    db = load_jobs()
    by_url = {norm_url(j["url"]): j for j in db["jobs"].values() if j.get("url")}
    by_key = {dedupe_key(j): j for j in db["jobs"].values()}
    added, dupes = [], 0
    for job in incoming:
        if not job.get("title") or not job.get("company"):
            continue
        existing = by_url.get(norm_url(job.get("url"))) or by_key.get(dedupe_key(job))
        if existing:
            src = job.get("source")
            if src and src not in existing["sources"]:
                existing["sources"].append(src)
            dupes += 1
            continue
        jid = str(db["next_id"])
        db["next_id"] += 1
        desc, flags = sanitize(job.get("description"))
        job = {**job, "description": desc, "flags": flags, "id": int(jid), "status": "new",
               "added": now(), "sources": [job.get("source", "")], "history": []}
        if flags:
            print(f"#{jid} {job['title']} - {job['company']}: posting flagged, see 'flags'")
        db["jobs"][jid] = job
        by_key[dedupe_key(job)] = job
        if job.get("url"):
            by_url[norm_url(job["url"])] = job
        added.append(jid)
    save_jobs(db)
    log("add", added=added, duplicates=dupes)
    ids = f"{added[0]}-{added[-1]}" if len(added) > 1 else (added[0] if added else "-")
    print(f"added {len(added)} (ids {ids}), duplicates skipped {dupes}")


def set_status(job, status, note=""):
    job["history"].append({"ts": now(), "from": job["status"], "to": status, "note": note})
    job["status"] = status
    if status == "applied" and not job.get("applied"):
        job["applied"] = now()[:10]


def add_note(job, note, followup=False):
    job.setdefault("notes", []).append({"ts": now(), "text": note, "followup": followup})
    if followup:
        job["followups"] = job.get("followups", 0) + 1


def cmd_score(args):
    db = load_jobs()
    job = get_job(db, args.id)
    missing = [s.strip() for s in (args.missing or "").split(",") if s.strip()]
    job.update(score=args.score, priority=args.priority or "", why=args.why or "",
               gaps=args.gaps or "", missing=missing)
    if job["status"] == "new":
        if args.score >= 50:
            set_status(job, "shortlisted")
        else:
            set_status(job, "rejected", "low match (<50)")
    save_jobs(db)
    log("score", id=args.id, score=args.score)
    print(f"#{args.id} score {args.score} -> {job['status']}")


def cmd_set(args):
    if args.status not in STATUSES:
        sys.exit(f"Unknown status '{args.status}'. Use one of: {', '.join(STATUSES)}")
    db = load_jobs()
    for jid in args.ids:
        set_status(get_job(db, jid), args.status, args.note or "")
    save_jobs(db)
    log("set", ids=args.ids, status=args.status, note=args.note or "")
    print(f"{', '.join('#' + i for i in args.ids)} -> {args.status}")


def cmd_note(args):
    db = load_jobs()
    add_note(get_job(db, args.id), args.text, args.followup)
    save_jobs(db)
    log("note", id=args.id, followup=args.followup)
    print(f"#{args.id} note added" + (" (follow-up)" if args.followup else ""))


def cmd_show(args):
    print(json.dumps(get_job(load_jobs(), args.id), indent=1, ensure_ascii=False))


def cmd_list(args):
    jobs = list(load_jobs()["jobs"].values())
    if args.status:
        wanted = set(args.status.split(","))
        jobs = [j for j in jobs if j["status"] in wanted]
    if args.search:
        jobs = [j for j in jobs if j.get("search") == args.search]
    jobs.sort(key=lambda j: (j.get("score") or 0), reverse=True)
    for j in jobs[: args.limit]:
        score = j.get("score", "")
        print(f"#{j['id']:<4} {str(score):>3} {j.get('priority', ''):<6} {j['status']:<11} "
              f"{j['title']} - {j['company']} ({j.get('location', '')})  {j.get('url', '')}")
    if not jobs:
        print("no jobs")


def cmd_export(args):
    jobs = sorted(load_jobs()["jobs"].values(), key=lambda j: j["id"])
    cols = ["id", "status", "score", "priority", "title", "company", "location", "remote",
            "employment_type", "salary", "posted", "deadline", "applied", "followups", "url",
            "sources", "why", "gaps", "missing", "added"]
    out = Path(args.out) if args.out else HOME / "tracker.csv"

    def cell(value):
        value = ", ".join(value) if isinstance(value, list) else str(value)
        # Stop spreadsheet apps from running cell text from postings as a formula.
        return "'" + value if value[:1] in ("=", "+", "-", "@") else value

    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for j in jobs:
            w.writerow([cell(j.get(c, "")) for c in cols])
    print(f"{len(jobs)} jobs -> {out}")


# ---------- LaTeX build ----------

ENGINES = [
    ("tectonic", lambda f: ["tectonic", "--keep-logs", f]),
    ("latexmk", lambda f: ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", f]),
    ("pdflatex", lambda f: ["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f]),
    ("xelatex", lambda f: ["xelatex", "-interaction=nonstopmode", "-halt-on-error", f]),
]


def pt(value):
    return float(value.replace("pt", ""))


def cmd_build(args):
    tex = Path(args.tex).expanduser().resolve()
    if not tex.exists():
        sys.exit(f"Not found: {tex}")
    engine = next(((name, cmd) for name, cmd in ENGINES if shutil.which(name)), None)
    if not engine:
        sys.exit("No LaTeX engine found. Install Tectonic (https://tectonic-typesetting.github.io) "
                 "or a TeX distribution, then rebuild.")
    name, cmd = engine
    proc = subprocess.run(cmd(tex.name), cwd=tex.parent, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    logfile = tex.with_suffix(".log")
    logtext = logfile.read_text(encoding="utf-8", errors="replace") if logfile.exists() else ""
    if proc.returncode != 0 or not tex.with_suffix(".pdf").exists():
        errors = [l for l in (logtext or proc.stdout + proc.stderr).splitlines()
                  if l.startswith("!") or re.match(r"l\.\d+ ", l) or l.startswith("error:")]
        print(f"BUILD FAILED ({name})")
        print("\n".join(errors[:20]) or (proc.stdout + proc.stderr)[-2000:])
        sys.exit(1)
    pages = [int(m) for m in re.findall(r"JHPAGES (\d+)", logtext)]
    pages += [int(m) for m in re.findall(r"Output written on .*?\((\d+) pages?", logtext)]
    fill = re.findall(r"JHFILL ([\d.]+pt) ([\d.]+pt)", logtext)
    page_count = max(pages) if pages else "unknown"
    fill_pct = "unknown"
    if fill:
        used, goal = map(pt, fill[-1])
        fill_pct = round(100 * used / goal) if goal and goal < 16000 else 0
    overfull = len(re.findall(r"^Overfull \\hbox", logtext, flags=re.M))
    print(f"pages={page_count} fill={fill_pct} overfull_lines={overfull} engine={name}")
    print(f"pdf={tex.with_suffix('.pdf')}")
    # count project headings (lines starting with \textbf{) inside the PROJECTS section
    src = tex.read_text(encoding="utf-8", errors="replace")
    sec = re.search(r"\\section\*?\{PROJECTS\}(.*?)(?=\\section|\\end\{document\})", src, re.S)
    projects = len(re.findall(r"^\s*\\textbf\{", sec.group(1), re.M)) if sec else 0
    print(f"projects={projects} (required {args.projects or 'any'})")
    ok = (page_count == 1 and isinstance(fill_pct, int) and fill_pct >= args.min_fill
          and (not args.projects or projects == args.projects))
    print("RESULT: OK" if ok else "RESULT: NEEDS WORK")
    log("build", tex=str(tex), pages=page_count, fill=fill_pct, ok=ok)
    sys.exit(0 if ok else 2)


# ---------- notifications ----------

def post(url, body, headers=None):
    data = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
    hdrs = {"User-Agent": UA, "Content-Type": "application/json", **(headers or {})}
    req = urllib.request.Request(url, data=data, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.status


def chunks(text, size):
    return [text[i:i + size] for i in range(0, len(text), size)] or [""]


def send(channel, text, title):
    env = os.environ.get
    if channel == "ntfy":
        topic = env("JH_NTFY_TOPIC")
        if not topic:
            raise RuntimeError("set JH_NTFY_TOPIC")
        server = env("JH_NTFY_SERVER", "https://ntfy.sh").rstrip("/")
        post(f"{server}/{topic}", text[:4000].encode("utf-8"),
             {"Title": title, "Content-Type": "text/plain; charset=utf-8"})
    elif channel == "telegram":
        token, chat = env("JH_TELEGRAM_TOKEN"), env("JH_TELEGRAM_CHAT_ID")
        if not token or not chat:
            raise RuntimeError("set JH_TELEGRAM_TOKEN and JH_TELEGRAM_CHAT_ID")
        for part in chunks(f"{title}\n\n{text}", 4000):
            post(f"https://api.telegram.org/bot{token}/sendMessage",
                 {"chat_id": chat, "text": part, "disable_web_page_preview": True})
    elif channel == "discord":
        hook = env("JH_DISCORD_WEBHOOK")
        if not hook:
            raise RuntimeError("set JH_DISCORD_WEBHOOK")
        for part in chunks(f"**{title}**\n{text}", 1900):
            post(hook, {"content": part})
    elif channel == "slack":
        hook = env("JH_SLACK_WEBHOOK")
        if not hook:
            raise RuntimeError("set JH_SLACK_WEBHOOK")
        post(hook, {"text": f"*{title}*\n{text}"})
    else:
        raise RuntimeError("unknown channel")


def cmd_notify(args):
    text = Path(args.file).read_text(encoding="utf-8") if args.file else args.message
    if not text:
        sys.exit("Give a message or --file")
    channels = args.channel or load_config().get("notify", {}).get("channels", [])
    if not channels:
        sys.exit("No channels enabled in config.json -> notify.channels")
    failed = False
    for ch in channels:
        try:
            send(ch, text, args.title)
            print(f"{ch}: sent")
            log("notify", channel=ch, ok=True, chars=len(text))
        except (RuntimeError, urllib.error.URLError) as e:
            # Error text never includes the token: URLs are not printed.
            reason = getattr(e, "code", None) or getattr(e, "reason", None) or str(e)
            print(f"{ch}: FAILED ({reason})")
            log("notify", channel=ch, ok=False, error=str(reason))
            failed = True
    sys.exit(1 if failed else 0)


# ---------- local dashboard ----------

def app_folder(jid):
    # "<id>", "<id>-<Company>-<Role>", or inside a day folder "<YYYY-MM-DD>-<Day>/"
    apps = HOME / "applications"
    if not apps.is_dir():
        return None
    for p in sorted(apps.glob("*"), reverse=True) + sorted(apps.glob("*/*"), reverse=True):
        if p.is_dir() and (p.name == str(jid) or p.name.startswith(f"{jid}-")):
            return p
    return None


def clean_part(s):
    return re.sub(r"_+", "_", re.sub(r"[^A-Za-z0-9]+", "_", s or "")).strip("_")


def cmd_appdir(args):
    """Create today's application folder: applications/<YYYY-MM-DD>-<Day>/<id>-<Company>-<Role>/."""
    import datetime as dt
    today = dt.date.today()
    day = HOME / "applications" / f"{today.isoformat()}-{today.strftime('%A')}"
    folder = day / f"{args.id}-{clean_part(args.company)}-{clean_part(args.role)}"
    folder.mkdir(parents=True, exist_ok=True)
    stem = "_".join(x for x in (clean_part(args.name), clean_part(args.company), clean_part(args.role)) if x)
    print(f"folder={folder}")
    print(f"resume={folder / (stem + '.tex')}")


def dashboard_data():
    db = load_jobs()
    jobs = []
    for j in db["jobs"].values():
        folder = app_folder(j["id"])
        files = sorted(p.name for p in folder.iterdir() if p.is_file()) if folder else []
        jobs.append({k: v for k, v in j.items() if k != "description"} | {"files": files})
    profile = HOME / "profile.md"
    config = HOME / "config.json"
    return {
        "home": str(HOME),
        "jobs": jobs,
        "profile": profile.read_text(encoding="utf-8") if profile.exists() else "",
        "config": config.read_text(encoding="utf-8") if config.exists() else "{}",
    }


def cmd_dashboard(args):
    import secrets
    import webbrowser
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from urllib.parse import parse_qs, unquote, urlparse

    if not HOME.exists():
        sys.exit(f"No data yet. Run: python {Path(__file__).name} init")
    token = secrets.token_urlsafe(24)
    page = (SKILL_DIR / "templates" / "dashboard.html").read_text(encoding="utf-8")
    page = page.replace("__JH_TOKEN__", token).encode("utf-8")
    hosts = set()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def reply(self, code, body, ctype="application/json; charset=utf-8"):
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; script-src 'unsafe-inline'; "
                             "style-src 'unsafe-inline'; img-src 'self' data:; "
                             "frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def allowed(self, token_given=None):
            # Host check blocks DNS-rebinding; the token blocks other sites and local pages.
            if self.headers.get("Host") not in hosts:
                return False
            if token_given is None:
                return True
            return secrets.compare_digest(token_given, token)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/":
                return self.reply(200, page, "text/html; charset=utf-8") if self.allowed() \
                    else self.reply(403, {"error": "forbidden"})
            if url.path.startswith("/files/"):
                given = parse_qs(url.query).get("t", [""])[0]
                if not self.allowed(given):
                    return self.reply(403, {"error": "forbidden"})
                parts = [unquote(p) for p in url.path.split("/")[2:]]
                folder = app_folder(parts[0]) if len(parts) == 2 and parts[0].isdigit() else None
                if not folder or not folder.is_dir() or parts[1] not in os.listdir(folder):
                    return self.reply(404, {"error": "not found"})
                ctype = {".pdf": "application/pdf"}.get(Path(parts[1]).suffix,
                                                        "text/plain; charset=utf-8")
                return self.reply(200, (folder / parts[1]).read_bytes(), ctype)
            if not self.allowed(self.headers.get("X-JH-Token", "")):
                return self.reply(403, {"error": "forbidden"})
            if url.path == "/api/data":
                return self.reply(200, dashboard_data())
            m = re.fullmatch(r"/api/job/(\d+)", url.path)
            if m:
                job = load_jobs()["jobs"].get(m.group(1))
                return self.reply(200, job) if job else self.reply(404, {"error": "not found"})
            self.reply(404, {"error": "not found"})

        def do_POST(self):
            if not self.allowed(self.headers.get("X-JH-Token", "")):
                return self.reply(403, {"error": "forbidden"})
            length = int(self.headers.get("Content-Length", 0))
            if length > 2_000_000:
                return self.reply(413, {"error": "too large"})
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self.reply(400, {"error": "invalid JSON"})
            path = urlparse(self.path).path
            m = re.fullmatch(r"/api/job/(\d+)", path)
            if m:
                # ponytail: read-modify-write without a lock; fine for one user, add a file
                # lock if the agent and the dashboard ever write at the same moment.
                db = load_jobs()
                job = db["jobs"].get(m.group(1))
                if not job:
                    return self.reply(404, {"error": "not found"})
                status = body.get("status")
                if status and status != job["status"]:
                    if status not in STATUSES:
                        return self.reply(400, {"error": "unknown status"})
                    set_status(job, status, "from dashboard")
                if body.get("note") or body.get("followup"):
                    add_note(job, body.get("note") or "Followed up", bool(body.get("followup")))
                for field in ("deadline", "applied"):
                    if field in body:
                        job[field] = str(body[field])[:10]
                save_jobs(db)
                log("dashboard_job", id=m.group(1), changes=sorted(body))
                return self.reply(200, {k: v for k, v in job.items() if k != "description"})
            if path == "/api/profile":
                text = body.get("text")
                if not isinstance(text, str):
                    return self.reply(400, {"error": "text required"})
                profile = HOME / "profile.md"
                if profile.exists():
                    shutil.copy(profile, HOME / "profile.bak.md")
                profile.write_text(text, encoding="utf-8")
                log("dashboard_profile", chars=len(text))
                return self.reply(200, {"ok": True})
            if path == "/api/config":
                try:
                    cfg = json.loads(body.get("text", ""))
                except json.JSONDecodeError as e:
                    return self.reply(400, {"error": f"Not valid JSON: {e}"})
                if not isinstance(cfg, dict):
                    return self.reply(400, {"error": "Settings must be a JSON object"})
                cfg_path = HOME / "config.json"
                if cfg_path.exists():
                    shutil.copy(cfg_path, HOME / "config.bak.json")
                cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False),
                                    encoding="utf-8")
                log("dashboard_config")
                return self.reply(200, {"ok": True})
            self.reply(404, {"error": "not found"})

    server = None
    for port in range(args.port, args.port + 10):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            continue
    if not server:
        sys.exit(f"No free port between {args.port} and {args.port + 9}")
    hosts.update({f"127.0.0.1:{port}", f"localhost:{port}"})
    url = f"http://127.0.0.1:{port}/"
    print(f"Dashboard: {url}  (Ctrl+C to stop)", flush=True)
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


# ---------- CLI ----------

def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(prog="jh.py", description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init", help="create ~/.job-hunter").set_defaults(fn=cmd_init)
    s = sub.add_parser("wipe", help="delete all local data")
    s.add_argument("--yes", action="store_true")
    s.set_defaults(fn=cmd_wipe)

    s = sub.add_parser("ats", help="fetch a company's jobs from Greenhouse/Lever/Ashby")
    s.add_argument("ats", choices=ATS)
    s.add_argument("slug")
    s.add_argument("--company", help="display name to store instead of the slug")
    s.add_argument("--match", help="regex to keep matching titles only")
    s.add_argument("--out", help="write JSON to this file")
    s.set_defaults(fn=cmd_ats)

    s = sub.add_parser("add", help="add normalised jobs (JSON list) from a file or stdin")
    s.add_argument("file", nargs="?")
    s.set_defaults(fn=cmd_add)

    s = sub.add_parser("score", help="store a job's match score")
    s.add_argument("id")
    s.add_argument("score", type=int)
    s.add_argument("--priority", choices=["HIGH", "MEDIUM", "LOW"])
    s.add_argument("--why")
    s.add_argument("--gaps", help="missing requirements and eligibility concerns, as text")
    s.add_argument("--missing", help="comma-separated skills the user lacks (for skill-gap charts)")
    s.set_defaults(fn=cmd_score)

    s = sub.add_parser("note", help="add a note to a job (use --followup for a follow-up sent)")
    s.add_argument("id")
    s.add_argument("text")
    s.add_argument("--followup", action="store_true")
    s.set_defaults(fn=cmd_note)

    s = sub.add_parser("dashboard", help="open the local tracker dashboard")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--no-open", action="store_true", help="don't open a browser")
    s.set_defaults(fn=cmd_dashboard)

    s = sub.add_parser("set", help="change status: set <status> <id> [<id> ...]")
    s.add_argument("status")
    s.add_argument("ids", nargs="+")
    s.add_argument("--note")
    s.set_defaults(fn=cmd_set)

    s = sub.add_parser("show", help="print one job in full")
    s.add_argument("id")
    s.set_defaults(fn=cmd_show)

    s = sub.add_parser("list", help="list jobs, best score first")
    s.add_argument("--status", help="comma-separated statuses")
    s.add_argument("--search", help="only jobs from this saved search")
    s.add_argument("--limit", type=int, default=50)
    s.set_defaults(fn=cmd_list)

    s = sub.add_parser("export", help="write tracker.csv")
    s.add_argument("--out")
    s.set_defaults(fn=cmd_export)

    s = sub.add_parser("appdir", help="create today's dated folder for an application")
    s.add_argument("id")
    s.add_argument("--company", required=True)
    s.add_argument("--role", required=True)
    s.add_argument("--name", default="", help="Firstname_Lastname for the file name")
    s.set_defaults(fn=cmd_appdir)

    s = sub.add_parser("build", help="compile a resume and check pages and fill")
    s.add_argument("tex")
    s.add_argument("--min-fill", type=int, default=90)
    s.add_argument("--projects", type=int, default=3, help="required project count, 0 = any")
    s.set_defaults(fn=cmd_build)

    s = sub.add_parser("notify", help="send a message to the enabled channels")
    s.add_argument("message", nargs="?")
    s.add_argument("--file")
    s.add_argument("--title", default="Job Hunter")
    s.add_argument("--channel", action="append", help="override config (repeatable)")
    s.set_defaults(fn=cmd_notify)

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
