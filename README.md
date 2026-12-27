# You Asked, We Shipped

Three n8n workflows that collect product feedback, rank the problems, and tell users when the thing they reported is fixed.

**Status:** all 29 automated checks passed on 27 December 2026, with Google Sheets, Gmail and Gemini faked. Not yet live and not yet used by real users. The first product planned for it is Pourfect.

## The problem

Feedback often goes into a form and stops there. Nobody counts it the same way twice, the reason for a decision gets lost, and the person who reported the problem never hears back. This project covers the whole loop: ask, sort, decide, ship, tell, and measure again.

## How it works

```mermaid
flowchart LR
  A[Feedback form] --> B[Gemini labels the problem]
  B --> C[(Google Sheet)]
  C --> D[Monday brief: top 3 problems]
  D --> E{A person decides}
  E -->|Marks it Shipped| F[Email to people who reported it]
  F --> G[New rating]
  G --> C
```

| Workflow | What it does | Runs |
|---|---|---|
| 1. Collect and sort | Saves each answer with a problem name, a severity from 1 to 3 and a summary | On every form answer |
| 2. Monday brief | Emails the top three open problems, with quotes | Mondays, 9 am India time |
| 3. Close the loop | Emails people when their problem ships, then saves their new rating | Every hour, and on every new rating |

## Design choices

- **AI labels, code counts, a person decides.** Gemini only names the problem and its severity. The ranking is `number of users × average severity`, worked out in code, so anyone can check it.
- **Users are counted, not reports.** One person reporting the same problem three times counts once.
- **An answer isn't lost when the AI fails.** It is saved as "Needs review", and the Monday brief points it out.
- **Names and emails stay out of the AI.** Only the feedback text is sent to Gemini.
- **Emails are hard to send by mistake.** A person gets one only if they said yes, reported the problem by the ship date and haven't been told already. The row also needs a ship date and a note on what changed.
- **Failed fixes show up.** If a problem is reported again after it shipped, the brief says so.

## Setup

You need Node 24 or newer, n8n at a public web address, a Google account and a Gemini API key.

1. Create the Google Sheet from the template in `sheet/`.
2. Copy `config.example.json` to `config.json` and fill it in.
3. Run `npm run check`, then `npm run configure`.
4. Import the three files from `ready-to-import/` into n8n, connect your accounts there, and publish.

The [setup guide](docs/2026-12-24-setup-guide.md) has every step, plus a trial to run before sharing the form. API keys go in n8n's credentials screen, never in this repo.

## Tests

The tests start a throwaway n8n and run the real workflow files against a local stand-in for Google. No real email or sheet is touched.

```bash
npm install
python3 -m pip install requests openpyxl
python3 tests/run_tests.py
```

The 29 checks cover AI failures, duplicate reports, opt-outs, failed emails and retries, wrong or missing rating links, and personal data staying out of the AI prompt.

They don't cover real Google sign-in, real email delivery or how accurately Gemini labels feedback.

## Limits

- The score ignores effort, strategy and everyone who didn't answer.
- Each answer gets one problem, even if it describes two.
- Two people reporting the same new problem at the same moment could create two backlog rows.
- The form is public and has no spam protection.
- If someone types personal details into their feedback, those are sent to Gemini.
- People who reply to a follow-up may be happier than those who don't, so a better rating suggests the fix worked but doesn't prove it.
- The Metrics tab covers the first 2,000 rows.

## Credits

Set up and tailored for Pourfect by Tushar, starting from a ready-made workflow kit and working with Claude Code.
