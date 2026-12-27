# You Asked, We Shipped: setup guide

A small n8n system that collects product feedback, ranks the problems, and tells users when the thing they asked for is live.

| Workflow | What it does | Runs |
|---|---|---|
| 1. Collect and sort | Form → AI labels the problem → saved to Google Sheets | On every form answer |
| 2. Monday brief | Emails you the top three problems with real quotes | Mondays, 9 am India time |
| 3. Close the loop | Emails users when you mark their problem Shipped, then collects a new rating | Every hour |

## What you need

- **n8n at a public web address.** n8n Cloud is the simplest. If n8n runs only on your laptop, other people can't open the form links.
- **A Google account** for Sheets and Gmail. Emails are sent from this Gmail address.
- **A Gemini API key** from Google AI Studio.
- **A product people really use.** It can be any app, site, club or service you can improve.

## Set it up

1. **Create the sheet.** Upload `sheet/2026-12-24-feedback-sheet-template.xlsx` to Google Drive, open it, then choose **File → Save as Google Sheets**. Use the link of the new Google Sheet, not the uploaded Excel file.
2. **Import the workflows.** In n8n, create a workflow, open the **⋯** menu and choose **Import from file**. Do this for all three files in `ready-to-import/`, which `npm run configure` creates.
3. **Connect your accounts.** Open each Google Sheets, Gmail and Gemini node and choose or create its credential.
   - Self-hosted n8n needs your own Google Cloud OAuth app. While that app is in "Testing" mode, Google signs it out after 7 days, and you'll need to reconnect.
4. **Check the "Config (edit me)" node** in each workflow. `npm run configure` fills these in for you.

| Field | Workflow | What to enter |
|---|---|---|
| `productName` | 1, 2, 3 | Your product's name |
| `sheetUrl` | 1, 2, 3 | The full Google Sheet link |
| `yourEmail` | 2 | Where the Monday brief goes |
| `senderName` | 3 | The name at the end of emails to users |
| `retestFormUrl` | 3 | The **Production URL** shown in the "Try it again form" node |

5. **Publish all three workflows.** Share the **Production URL** from the "Feedback form" node in workflow 1.

## Try it before you share it

1. Submit the form yourself with a real email address you own. Say yes to being emailed.
2. Check the sheet: one new row in **Feedback** and one in **Backlog**.
3. Open workflow 2 and run it from **Send me one now**. The brief should reach your inbox.
4. In **Backlog**, fill in `what_shipped` and `shipped_on` (today, as YYYY-MM-DD), then set `status` to **Shipped**.
5. Open workflow 3 and run it from **Check now**. You should get the "You asked, we shipped it" email.
6. Click **Rate it again** and submit. The new rating appears in your Feedback row.

Then delete your test rows, so they don't count in your numbers.

To see a fuller brief, copy the rows from the two **(sample)** tabs into Feedback and Backlog. The brief will say it includes sample data, sample people are never emailed, and Metrics ignores sample answers. Delete the sample rows from both tabs before you start for real, because "Fixes shipped" counts every Shipped row in Backlog.

## Your weekly routine

1. Read the Monday brief.
2. Pick one problem. In Backlog, set it to **Planned** and write your `decision_reason`.
3. For the ones you turn down, choose **Not doing** and write why.
4. Fix it. Fill in `what_shipped` and `shipped_on` first, then set **Shipped**.

**Setting Shipped sends real emails within the hour**, so do it last.

## Good to know

- **Who gets emailed:** only people who said yes, reported the problem on or before `shipped_on`, and haven't already been told.
- **Privacy:** Gemini gets only the feedback text, never the name or email fields. If someone types personal details into their feedback, those are sent. Google may use content sent on its free tier to improve its products, so check its current terms.
- **If the AI fails:** the answer is still saved as "Needs review", and the Monday brief reminds you.
- **If the AI picks the wrong label:** change `theme` in the Feedback tab. If you type a new name, add the same name to Backlog.
- **If the Gemini model is retired:** open the Gemini node and pick a current Flash or Flash-Lite model.

## If something goes wrong

| You see | Try this |
|---|---|
| Google Sheets says "not found" | Check `sheetUrl` in Config, and that the credential's Google account can open the sheet |
| "Operation is not supported for this document" | The link points to the Excel file. Do step 1 again and use the Google Sheet |
| "Add your Try it again form link" | Fill in `retestFormUrl` in workflow 3 |
| A problem is Shipped but no emails went out | Check `what_shipped` and `shipped_on`. The Monday brief also lists what's missing |
