# ResumeAI: Test Plan and QA Record

**Project:** ResumeAI, an AI-powered resume and cover letter generator
**Client:** Wyntrix Innovation OPC Private Limited
**Version:** 1.2 (Milestone 7)

## 1. Automated tests

Run from the project folder with the virtual environment active:

```powershell
python -m pytest -q                 # offline suite: no internet, no API quota
python -m pytest -m live -v -s      # live Gemini integration tests (uses quota)
```

| Area | What is verified | Tests |
|---|---|---|
| Configuration | `.env` and Streamlit Secrets, defaults, missing key | 5 |
| Gemini service | Fallback model, rate limits, cut-off and blocked responses, thinking level | 17 |
| Error messages | User-friendly text, no technical leaks | 8 |
| Career profile | Validation, strength score, import, save/load, legacy migration | 30+ |
| Resume engine | Format repair, anti-fabrication prompt rules | 16 |
| Document model | Entries, dates, skills, links, inline formatting | 14 |
| Templates | 5 definitions, section order, nothing lost, colour themes | 18 |
| PDF export | All templates, Unicode, multi-page, links, smart one-page fit | 25+ |
| Word and text export | All templates, sidebar table, colours, hyperlinks | 11 |
| ATS review | 15 rule checks, keyword coverage, panel parsing, PDF report | 20 |
| Skills and writer | Report PDF, roadmap order, writer grounding, prompt options | 14 |
| Hardening | Usage limit, cooldown, crash guard, configuration banner | 9 |
| Pages (AppTest) | Every page renders; editor, templates, downloads, accept flows | 20+ |

**Result at release:** 219 passed, 0 failed (Windows, Python 3.11.8). A clean
install in a fresh environment (Python 3.13) also passed all 219 tests.

## 2. Manual test checklist

Mark each item Pass or Fail with the date and tester.

### Career profile
- [ ] Empty required fields block AI pages with a clear list of what is missing
- [ ] Invalid email, phone and links show red hints
- [ ] Add and remove entries in every section; score updates
- [ ] Values survive switching pages
- [ ] Save profile file, clear, reload the file: everything restored
- [ ] Import a PDF resume and a Word resume: nothing invented
- [ ] "Improve with AI": Accept updates the text; Discard leaves it unchanged

### Resume and templates
- [ ] Generate a resume: no tools, numbers or claims that are not in the profile
- [ ] Edit text and save; an invalid edit is rejected and the saved resume is unchanged
- [ ] All 5 templates and 7 colours show the user's content
- [ ] PDF, Word and TXT downloads open correctly; links work; text is selectable
- [ ] A short resume fits on one page; a long one flows to page 2 with nothing lost

### Cover letter, skills and ATS review
- [ ] Tone, length and highlights change the letter; editing saves
- [ ] Letter PDF and Word match the resume colour
- [ ] Skill analysis shows chips, roadmap tabs and a PDF report
- [ ] ATS review of the built resume and of an uploaded file; PDF report downloads
- [ ] No date in the past is described as "future"

### Edge cases
- [ ] Unicode text (Tamil, ₹, curly quotes) in profile and documents
- [ ] Very long job description (15,000 character limit enforced)
- [ ] Scanned or image-only PDF upload: clear message
- [ ] Password-protected PDF: clear message
- [ ] File over 10 MB: rejected
- [ ] Rapid double click on a Generate button: only one AI request
- [ ] Session limit reached: clear message, documents still downloadable
- [ ] Missing API key: banner shown; non-AI features still work

### Devices
- [ ] Desktop Chrome and Edge at 1366 px and wider
- [ ] Phone width (390 px): sidebar collapsed, no sideways scrolling

### Pro features (v1.3)
- [ ] Interview Coach: generate 6 questions with all three types; each has why-asked and talking points
- [ ] Interview Coach: answer under 15 words shows a warning and makes no AI call
- [ ] Interview Coach: feedback shows score, 4 sub-scores, STAR check and an improved answer with no invented facts
- [ ] Interview Coach: question bank downloads as TXT
- [ ] Job Tracker: add a job, move it through every stage; Applied sets follow-up +7 days
- [ ] Job Tracker: overdue follow-up appears; Snooze moves it a week; Write email opens Career Messages prefilled
- [ ] Job Tracker: Target this job updates Career Profile, Cover Letter and ATS job fields
- [ ] Job Tracker: CSV export opens in Excel; re-import adds the jobs back
- [ ] Career Messages: LinkedIn headlines are 220 characters or less; About uses only profile facts
- [ ] Career Messages: each of the 5 email types generates; Open in email app fills subject and body
- [ ] ATS Review → Keywords: job description shows found keywords green, missing amber

### Instant tools (v1.4, no AI)
- [ ] Resume Checker: generated resume, pasted text and an uploaded PDF are all graded; weakest bullets listed first
- [ ] Resume Checker: "Responsible for…" bullet shows a weak-verb issue; verb bank opens
- [ ] Job Match: sample job shows required / nice-to-have split, match %, and skills missing from the resume
- [ ] Job Match: works with GEMINI_API_KEY removed (no AI call)
- [ ] Version History: save, edit the resume, compare (green added / amber removed), restore, delete
- [ ] Version History: download JSON, reload it in a new session
- [ ] Job Tracker → Calendar: interview, deadline and follow-up dates grouped as Overdue / Today / Next 7 days / Later
- [ ] Job Tracker → Calendar: .ics file imports into Google Calendar or Outlook
- [ ] Portfolio Website: preview matches profile; colour change updates preview; index.html opens offline and on a phone

### Apply tools (v1.6, no AI)
- [ ] Phrase Library: target role is pre-selected; search "react", "hr", "tally" finds the right job title
- [ ] Phrase Library: Use a summary, Add a bullet to an internship, add selected skills; Career Profile shows them; Undo restores
- [ ] Phrase Library: [brackets] highlighted in amber; reminder shows how many are left to fill
- [ ] Resume Examples: search and level filter; View example in every template and colour; PDF and Word download
- [ ] Resume Examples: "Get … phrases" opens Phrase Library on the same role; cover letter examples open
- [ ] Apply-Ready Kit: checklist shows red / amber / green items with working Fix / Improve buttons
- [ ] Apply-Ready Kit: a resume with a leftover [bracket] fails the placeholder check
- [ ] Apply-Ready Kit: ZIP opens and contains resume PDF/Word/TXT, cover letter, portfolio and checklist
- [ ] Apply-Ready Kit: "I've applied" adds the job to Job Tracker as Applied with a follow-up date

### Templates (v1.8)
- [ ] Templates page shows 10 designs; Style filter (Simple / Modern / Creative / Formal) shows the right ones
- [ ] Executive and Creative: coloured header band with white name and contact details in preview, PDF and Word
- [ ] Fresh and Creative: tinted section headings in preview, PDF and Word
- [ ] Elegant, Corporate and Minimal: name in capitals in preview, PDF and Word
- [ ] Each colour theme changes the band, headings and lines of every new template
- [ ] Word files of every template open in Microsoft Word without a repair message

### Optional Groq backup (v1.7)
- [ ] Without GROQ_API_KEY: app behaves exactly as before; quota message unchanged; no Groq mention in privacy notice
- [ ] With GROQ_API_KEY: python scripts/check_gemini.py shows "Groq backup: ON" and the model answers OK
- [ ] When Gemini says the daily limit is used up, the AI button still works; a toast and a sidebar note say the backup AI wrote it
- [ ] Backup answers (resume, ATS review, interview questions) keep the expected format
- [ ] Privacy notice on the dashboard mentions Groq only when the key is set

### AI resilience
- [ ] Gemini overloaded (503): app retries automatically across all models (no new attempt after 15 s) before showing a message
- [ ] python scripts/list_gemini_models.py lists the models the key can use

## 3. Known limitations

- Gemini overload (503) is on Google's side. ResumeAI retries and switches
  models automatically, but if every model stays overloaded for the whole
  retry window the user is asked to click again; inputs are never lost.

- The job tracker is stored in the browser session; users export the CSV to keep it.

- Scores (profile strength, skill match, resume score) are application-level
  estimates, not official scores from any commercial ATS.
- Data is stored only in the browser session; users must download documents
  and their profile file before closing the browser.
- Scanned (image-only) PDFs cannot be read; OCR is not included.
- PDF fonts cover Latin scripts; characters outside the font (for example
  Tamil) are replaced in PDF output. Word output keeps them.
- Free-tier Gemini has daily limits shared by all users of the deployment,
  and Google may use free-tier content to improve its products. A paid key is
  recommended for production use.
