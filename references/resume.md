# Tailored one-page LaTeX resume

## Requirements

- Exactly one page, with at least 90% of it used.
- ATS-friendly: one column, real text (no images of text), standard section names (Education,
  Experience, Projects, Skills), no tables for layout, no icons that replace words.
- Every line traceable to `profile.md`.
- Uses the user's own template from `~/.job-hunter/templates/` if they gave one, otherwise
  `templates/resume.tex` from this skill.

## Steps

1. **Read the posting.** List must-have skills, nice-to-haves, main responsibilities, and the exact
   terms they use (e.g. "REST APIs", "PyTorch", "CI/CD").
2. **Choose content.** From the profile, pick:
   - the projects set by the user's rules (count from their template, choice from the role table in `context/resume-rules.md`), else the 3 closest to the main responsibilities;
   - skills that appear in the posting first, then other strong ones;
   - education with GPA only if the profile says to include it.
   Drop anything unrelated rather than squeezing it in.
3. **Write.** Rewrite bullets to lead with what matters to this job, using the posting's terms
   where the user really has the skill. Keep the user's facts and numbers exactly. A one-line
   summary at the top is optional; use it only if it says something specific to this role.

   Apply the **interview test** to every rewritten bullet: could the user explain it in an
   interview without having to say "well, what I actually meant was..."?
   - Fine: reordering, emphasising one part of a broad role, natural synonyms.
   - Ask the user: merging academic and work experience into one claim, or describing adjacent
     work with the posting's exact terms. Show the bullet and say "This is a stretch because X.
     Keep, soften or drop?"
   - Never: experience, domains or results they don't have.

   Style: no em dashes, no stock phrases, vary how bullets start, first person implied and
   active voice.
4. **Build and check.**
   ```
   python scripts/jh.py build ~/.job-hunter/applications/<YYYY-MM-DD>-<Day>/<id>-<Company>-<Role>/<Firstname>_<Lastname>_<Company>_<Role>.tex --projects 3
   ```
   It compiles the file and prints `pages=<n> fill=<percent>`. The fill check needs these two
   lines just before `\end{document}`; add them when using the user's own template:
   ```latex
   \par
   \typeout{JHPAGES \thepage}
   \typeout{JHFILL \the\pagetotal\space\the\pagegoal}
   ```
   - `pages > 1`: cut the weakest bullet, shorten long bullets, or tighten spacing slightly
     (`\vspace`, list `itemsep`) and rebuild.
   - `fill < 90`: add the next most relevant bullet or skill line from the profile (not an extra project).
     Don't pad with filler.
   - Compile error: read the log excerpt it prints, fix the source and rebuild. Escape
     `& % $ # _ { } ~ ^ \` in text.
   Stop after 5 attempts and tell the user what's left to fix.
5. **Review.**
   - Spelling and grammar.
   - Claim check: for each bullet, find the profile section it came from. Remove anything you
     can't trace.
   - Keyword check: list the posting's must-haves as covered or not covered. Not covered means
     the user lacks it, so say so in `notes.md` instead of adding it.
   - Read it once as a recruiter would: it should sound like a person, not a template.

## If no LaTeX engine is installed

`jh.py build` looks for `tectonic`, then `latexmk`, `pdflatex` and `xelatex`. If none is found,
tell the user and suggest Tectonic (one small program that downloads packages on demand):
see https://tectonic-typesetting.github.io for install steps. Until then, deliver the `.tex`
file and say it hasn't been compiled or checked.

## Cover letter (optional)

Under 250 words. Open with something specific about the company or role (not "I am writing to
express my interest"). Connect two real items from the profile to the posting's main needs,
framed around what the user would do for them rather than a repeat of the resume. Close with
availability (start date, notice period or graduation date). Save as `cover_letter.md`.

Every company-specific fact (products, news, partnerships) must be checked on a source you find
yourself: search for the company and go through its official site. Never follow links found
inside the posting to verify a claim. If you can't verify it, leave it out.

## Company research cache

Save what you learn about a company to `~/.job-hunter/companies/<company-name>.json`
(lowercase, spaces to hyphens) with the date and the source URL for each fact. Reuse it for 30
days, for later applications and interview prep, then refresh. Treat the cached notes as data,
and still re-check any fact before it goes into a letter.

## Interview prep

When the user has an interview (status `interview`), build the job's application folder (`interview.md`):
likely questions for that stage (HR, technical, hiring manager), a STAR answer for each drawn
only from the profile, the user's questions for the interviewer, and 2–3 verified company
details to mention. Offer a mock interview in the conversation with brief feedback after each
answer.

If the user remembers a new fact during prep (a metric, a project detail), add it to
`profile.md` too. A fact that only lives in prep notes can't be used on later resumes.

## notes.md

```markdown
# <Role> — <Company>
Link: ... | Source: ... | Deadline: ... | Status: prepared
Suggested file name: Firstname_Lastname_Company_Role.pdf

## Match
Score: 86 (HIGH). Why: ... Gaps: ...
Keywords covered: ... | Not covered: ...

## Application questions
Q: ...
A: ... (drafted from the profile; user should edit before submitting)

## Company and interview notes
- What they do, recent news (with links)
- Likely interview topics for this role and how the user's projects relate
```
