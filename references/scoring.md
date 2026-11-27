# Scoring

Score each job 0–100 against `profile.md` and the search it came from. Be strict: a high score
should mean the user has a real chance.

## Gates (run before scoring)

**Eligibility.** Read the posting's "who can apply" or work-rights wording as written:

| Posting says | Verdict |
|---|---|
| Citizenship, permanent residency or security clearance required, and the user doesn't have it | FAIL: don't score, quote the wording to the user |
| Names the user's permit type, or says it sponsors visas or welcomes international applicants | PASS (worth mentioning in the application) |
| Says nothing | Proceed, but mark "eligibility unverified" in `--gaps` |

Saying nothing is not permission. Large graduate programmes, government, defence and banking
often set eligibility on their careers site instead of in the ad, so check there before
preparing an application.

**Language.** Compare languages the job itself requires (not the language the ad is written in)
with the languages in the profile. A language the user doesn't speak: FAIL, quote it. A
language they speak but at a level that may be lower than asked ("fluent", "native"): FLAG,
score normally and tell the user. Otherwise PASS.

Report a FAIL to the user with the quoted line instead of dropping the job silently; they may
know something the profile doesn't.

## Hard filters (score 0, status `rejected`, give the reason)

- Excluded company or industry.
- Location doesn't fit and the user won't relocate (and it isn't remote for their country).
- Wrong employment type for every active search.
- Requires much more experience than the user has (e.g. 5+ years for a student).
- Requires citizenship, clearance or a work permit the user doesn't have.
- Pay is stated and is clearly below the user's minimum.

## Weighted score

| Factor | Points | How to judge |
|---|---|---|
| Skills | 30 | Share of required skills the user has; nice-to-haves count half |
| Role fit | 15 | Title and responsibilities match the target roles |
| Projects and experience | 15 | User has built or done something close to the main work |
| Level and experience | 10 | Years and seniority match the posting |
| Education | 5 | Degree, field, graduation year fit |
| Location and work mode | 10 | Matches preferences |
| Pay | 5 | Meets or beats the minimum; 3 if not stated |
| Industry and company type | 5 | Matches preferences |
| Freshness | 5 | Posted in the last 7 days = 5, 8–30 days = 2, older = 0 |

Priority: 80+ `HIGH`, 65–79 `MEDIUM`, 50–64 `LOW`. Under 50 isn't shortlisted unless the user asks
for more.

## Record it

```
python scripts/jh.py score <id> <score> --priority HIGH --why "..." --gaps "..." --missing "Kubernetes, AWS"
```

`--missing` is a comma-separated list of required skills the user lacks, written the same way
each time ("AWS", not "Amazon Web Services" one day and "AWS" the next). The dashboard counts
them across jobs to show which skills would open the most doors.

A new job scoring 50+ becomes `shortlisted`; under 50 becomes `rejected` with the note "low
match", and still shows with `jh.py list --status rejected` if the user asks for more.

`--why` names the specific skills and projects from the profile that match. `--gaps` lists missing
requirements and any eligibility concerns. Keep both to a sentence or two; the user reads them
in the shortlist.

## Learn from decisions

When the user rejects jobs with a reason, look for patterns across the last few rejections
(always the same role type, company type or location) and suggest a change to the search.
Change `config.json` only after they agree.
