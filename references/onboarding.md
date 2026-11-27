# Onboarding

Goal: a complete, user-confirmed `profile.md` and at least one saved search, with as few
questions as possible.

## Order

0. **Existing context.** If the user pastes a master CV, a career-context document from another
   AI, or their own resume rules, save it under `~/.job-hunter/context/` and build the profile
   from it. Keep its claim limits (team vs individual work, skills not to claim) as written.
   Where sources disagree (CV vs portfolio vs GitHub), list each conflict in
   `context/open-questions.md` instead of choosing one.
1. **Resume first.** Ask for a resume or CV (PDF, DOCX, plain text or `.tex`). If they have a
   LaTeX resume they like, copy it to `~/.job-hunter/templates/` and use it as the layout for every
   tailored resume.
2. **Links, with permission.** Ask: "Can I read your GitHub and portfolio to fill in projects?"
   Save the repo list to `context/github-repos.md` (name, language, fork, last push,
   description). Forked repos may not be the user's work; ask before using them. If a portfolio
   page shows no text when fetched (built with JavaScript), read its source repo instead.
   - GitHub: read the public profile and repos. With `gh` available use
     `gh api users/<user>/repos?per_page=100&sort=pushed`; otherwise fetch
     `https://api.github.com/users/<user>/repos?per_page=100&sort=pushed`. Read the README of the
     5–8 most relevant repos (pinned, recently pushed, most stars). Record language, what it
     does, notable tech, and the link. Skip forks unless the user contributed substantially.
   - Portfolio: fetch the page and any project pages linked from it.
   - LinkedIn: ask them to paste their profile text or upload LinkedIn's "Save to PDF" export.
3. **Fill the gaps.** Ask only what's still missing, 2–4 questions at a time, with options:
   - Target roles: suggest 3–5 titles from their skills and projects (e.g. "ML Engineer Intern",
     "Backend Developer", "Data Analyst").
   - Employment type: Internship / Full-time / Part-time / Contract / Freelance.
   - Experience level: Student / Fresher (0–1 yr) / Junior (1–3) / Mid (3–6) / Senior (6+).
   - Work mode: Remote / Hybrid / Onsite / Any.
   - Locations and whether they'd relocate (within country / abroad / no).
   - Minimum stipend or salary, with currency and period.
   - Industries or company types to prefer or avoid (startup, product, enterprise, consulting).
   - Companies to prioritise or exclude.
   - Graduation year and current status if they're a student.
   - GPA: include it on resumes or not.
4. **Confirm.** Write `profile.md`, show a 10-line summary, ask "Anything wrong or missing?" and
   don't search until they confirm.

Never ask again for something the profile already has.

## profile.md layout

Keep it readable by people and easy to cite. Each project and job gets a stable heading so
resumes can trace claims back to it.

```markdown
# Profile — <Full Name>
Confirmed: <date>

## Contact
Email | Phone | Location | LinkedIn | GitHub | Portfolio

## Targets
Roles: ...
Employment type: ...
Level: ...
Work mode: ...
Locations: ... | Relocate: ...
Minimum pay: ...
Prefer: ... | Avoid: ...
Priority companies: ... | Excluded companies: ...

## Education
### <Degree>, <Institution> (<start>–<end or expected>)
GPA: ... (include on resume: yes/no)
Coursework: ...

## Experience
### <Title>, <Company> (<start>–<end>)
- what they did, in their words, with any real numbers

## Projects
### <Name> — <link>
Solo or team (size): ... | Stack: ...
- what it does, what THEY built (separate from teammates' work), any real results
- limits: claims not to make for this project

## Skills
Languages: ... | Frameworks: ... | Tools: ... | Other: ...

## Certifications, achievements, publications, leadership, activities
- ...
```

## First search

Write one or more named searches into `config.json` (copy `templates/config.example.json` on
first run). Fill `sources` yourself from `references/sources.md`:

- Pick 10–30 companies for `ats_watchlist` that hire for their target roles in their target
  locations, and look up which ATS each one uses (see the next file).
- Pick the boards that fit their country and employment type.
- Ask how many jobs they want per day and how many applications to prepare per day; the
  example config has sensible defaults.
