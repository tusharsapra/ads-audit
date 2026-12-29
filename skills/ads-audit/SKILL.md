---
name: ads-audit
description: Full audit of a brand's paid ads, from Google Ads and Meta Ads (Facebook, Instagram), with GA4, Tag Manager, landing pages and app stores when available. Works with whatever access there is - Meta only, Google only, both without Tag Manager, exports only, or a view-only login. Starts from the use case, lists the data it needs, explains the findings in chat, then makes two client files - an audit spreadsheet with one insight per tab, and a short plan of action in Word with real charts. Never changes anything in an ad account. Use it whenever the user wants an ads audit, account audit, takeover audit, a check of what was done in an account before, a campaign, creative, audience, tracking or UTM audit, a Google vs Meta comparison, raw ad data put in one workbook, gaps and recommendations, or a three-month ads plan for any brand, even if they do not say audit. Not for a weekly or monthly performance report.
---

# Ads audit

Work like a senior performance marketer who looks at an account for the first time: find out what happened, what is missing and what to do next, and explain it so that a business owner without any ad knowledge understands every line.

The client gets **two files**:

1. **`<Brand> - Ads Audit <year>.xlsx`**: one question for each tab, one insight at the top, then tables and charts with live formulas.
2. **`<Brand> - Plan of Action.docx`**: a short story in 7 to 9 pages. What happened, what is missing, the ways we could go, what we choose, and three months of direction.

On the way there are two working files for the user: **Data needed** (the list to send to the client) and **Raw Data** (all exports in one workbook, one named tab for each).

## Rule one: look, never touch

**Change nothing in any account.** No edit, no switch, no draft, no Save, no Submit, and never the Publish button, in Google Ads, Meta, GA4, Tag Manager, the website or the app stores. The ads spend a client's real money and a change is live within seconds. The rule holds even when the login allows edits, when a banner asks for it, and when a change looks harmless. Downloading a report the user agreed to is fine.

Read [references/view-only.md](references/view-only.md) before you open an account. It lists the buttons to leave alone, and how to get each report without them. If the user asks for a change in the middle of the audit, write it into the recommendations. Changing an account is separate work.

## Start with the use case

What the user has decides what the audit may claim, so settle it before anything else. The first message usually names it: "I have access to Meta only", "Meta and Google, but no Tag Manager". Take what is there, ask for the rest **once, in one message**, with your own assumption beside each point.

If the user only types `/ads-audit`, or asks how to start, show this to fill in. The first three lines are enough to begin:

```
Brand and website:
I have: Meta only / Google only / Meta + Google (and GA4? Tag Manager? an app?)
Access: view login, open in my Chrome / I will send exports
What counts as a result (sale, lead, booking, sign-up):
Core markets, first and second:
Who matters most, and who else must keep coming:
What the client told us about their customers:
Months for the plan:
Logo file, and who will read it:
```

| Use case | `--have` | Judge results by | Say this up front |
|---|---|---|---|
| Meta only | `meta` | Meta's own count, with its rule | Nothing about Google. Ask for real leads or sales a month |
| Google only | `google` | Main conversion actions only | Nothing about Meta. Same question |
| Meta + Google | `google,meta` | Each platform's own count, side by side | They can't be added up, and no winner can be named |
| + GA4 | `google,meta,ga4` | GA4, one count for both | Why a tag does not fire stays open |
| + Tag Manager | `google,meta,ga4,gtm` | GA4, with the reason behind each gap | The full picture |

Add `website` when you may look at the pages the ads open. They are public, so nearly always. Add `stores` when there is an app. Shops, apps, small accounts, clients who send only a few files and other special cases: [references/use-cases.md](references/use-cases.md).

## The steps

`SKILL` is the folder of this file, `WORK` the work folder, `python` any Python 3.10 or newer. Put paths in quotes. Keep the `-B`: it stops Python from leaving files in the skill folder, which gets shared.

**First time on a computer:** `python -B SKILL/scripts/selftest.py --quick` says what is missing and prints the one command that installs it. Ask the user before you install anything.

### 1. Start

```
python -B SKILL/scripts/start.py WORK --brand "Name" --have google,meta,website --access view --result "lead,leads"
```

WORK is a new folder where the user keeps this client's files, for example `Name Ads Audit 2026`. Never inside the skill folder: it is shared with other people, and client data would go with it.

The script prints what this audit can answer, what it can't and what to do instead, the data it needs, the questions to ask, and the tabs that can come. It also writes the "Data needed" list. **Tell the user this in chat, short:** the use case, what it can and can't answer, the must-have data, and your questions. Then fill in brief.json with the answers ([its fields](references/sheet.md#briefjson)).

### 2. Collect

- **Exports:** the user or the client puts the files into `WORK/exports/google`, `meta`, `ga4`, `gtm`. File names don't matter.
- **View login:** follow [references/view-only.md](references/view-only.md). Ask for one yes to the whole list of downloads. Lists without a download are saved as a small CSV, with the headings from [references/data-needed.md](references/data-needed.md#lists-that-are-read-from-the-screen).
- Get day-by-day data for the last three months at least, and everything that was paused or ended in that time. It shows what was changed and when.
- Save a picture of every ad with real spend in `WORK/pictures/ads/`, named after the ad.

Then `python -B SKILL/scripts/exports.py WORK` says what each file is, its dates, its money, what each platform counts, and what is still missing. Wrong dates and missing money are found here or not at all, so read every line.

**Find out now what a "result" really is** on each platform: a tap, the first step of a form, or the finished thing. Many audits are wrong because nobody asked. Then set `count` in brief.json, and `count_name` where a platform counts something else than the real result.

### 3. Raw data

`python -B SKILL/scripts/raw_book.py WORK` puts all exports into one workbook with an index. Give it to the user now. They often want to look at the numbers themselves while you work.

### 4. Look around

Open the pages the ads open, as a visitor on a phone. Look at the store listing if there is an app. Then the competitors' ads in the two public ad libraries, and the market: who decides, when, and what they are afraid of. What to look for is in [references/analysis.md](references/analysis.md#the-market-and-the-people).

### 5. Explain the findings in chat, then stop

`python -B SKILL/scripts/draft.py WORK` writes every table this use case can fill into `WORK/tables.txt`. Read it together with [references/analysis.md](references/analysis.md): the ten questions, the points for Google and Meta, and the rules for a fair comparison.

Explain the findings in simple English: the story, where the money went, what worked, the gaps, what to do and what to test. Answer the user's questions. **Do not build the files before the user has seen the findings,** because they know things no report shows. If they asked for the files straight away, build them and put the findings into the reply.

### 6. Build the spreadsheet

Edit `WORK/sheet.json` with [references/sheet.md](references/sheet.md): an insight for each tab, the typed tables, clean names. Then `python -B SKILL/scripts/build_sheet.py WORK`. A tab without an insight is left out.

### 7. Build the plan

Write `WORK/plan.json` with [references/plan.md](references/plan.md). The order is always **context, problem, all the ways to solve it, then our choice and strategy**. Then `python -B SKILL/scripts/build_doc.py WORK`.

`assets/example/` holds a finished pair for an invented brand. Open it if you are unsure what good looks like. Never copy its words or figures.

### 8. Deslop

Follow [references/deslop.md](references/deslop.md) for both files. In short:

1. **Write for this reader.** What happened and the number first. Short, common words. An ad word is explained once or left out.
2. **Cut before you polish.** Doubts, file names, conditions, our own to-do list, background nobody asked for, empty rows, second copies.
3. **Reword what is left.** No stock words, no "not X, but Y", no half sentences with -ing at the end, no dashes between thoughts, no emoji, no grades on our own findings.
4. **Check every number and claim.** Nothing invented, nothing stronger than the data.
5. `python -B SKILL/scripts/wording.py WORK` quotes what is left. 5 signs or fewer for every 1,000 words is fine.

If the user has the `deslop` skill, use its guides for documents and spreadsheets as well.

### 9. Check, and look at every page

`python -B SKILL/scripts/check.py WORK` works out every formula a second time, compares the numbers in the plan with the spreadsheet, looks for placeholders, blame and staff names, and draws all pages into `WORK/pages`. Correct every FAIL, decide about every LOOK, then **look at every page picture**. The script can't tell whether a sentence is true. Read each insight against its table.

### 10. Hand over

Link both files. Then, in chat and never in the files:

- the story in two sentences
- **How the content was cleaned:** what was removed on purpose, what was reworded with one before and after, the result of the checks
- the strongest argument against each big recommendation, and how sure you are
- what the data could not show, and tabs that were left out
- that nothing was changed in the accounts, and how you checked
- open questions, and whether the files can go out before they are answered

## How to work with the user

- **Argue, don't agree.** Give each recommendation with the best case against it, and say which side wins. When the user is right, say so in a line. New facts change your view, repetition doesn't.
- **Simple English everywhere,** in chat too. Lead with the answer.
- **Priority is not everything.** If one group matters most to the client, it gets its own ads, words and share of money. The rest of the plan still has to bring results.
- **"This is hard to understand" means the structure is wrong.** Make one list with the same columns, put the total beside the name, cut half the columns. Don't add an explanation.
- **Templates give direction.** Follow the order of questions in the user's template. Don't copy it cell by cell.
- **Work alone** unless the user asks for helpers.
- Say in one line what you are doing when a step takes longer.

## What never goes into a client file

- Blame. Write gaps: "Meta can't see a booking", not "this was set up badly". Write what was done right too.
- Names of staff, or of the agency or team before us. Put them into `never_write` in brief.json, so that check.py finds them.
- Our own reasons, for example how a number makes the agency look.
- Doubts, counter-arguments, how sure we are. They go into chat.
- Personal data of customers. The reader stops when it sees a list of people.
- Promises. Write aims, and say once that they are aims.
- Links between tabs, colours without a meaning, words from a template.

## Limits

- Exports can't prove that ads caused a sale. Only a test with a group that sees no ads can.
- An export given to an AI is client data shared with an AI, so the client should know. If they want names hidden, ask the user to replace the names of campaigns and ads in the exports before you read them.
- Platforms rename their menus and reports. If a path in data-needed.md is gone, look for the report by what it shows.
- Compare the totals of GA4 downloads and Tag Manager containers with the screen before you build on them.
- The files come in neutral colours and without an agency logo. For your own look, change `assets/brand.json` and put the logo beside it.

## For whoever changes this skill

`scripts/catalog.py` is the one list of sources, reports and limits. After a change run `start.py --write-reference`, then `selftest.py` without `--quick`: it builds audits for four use cases on invented data and compares the totals with a sum by hand, in about a minute. No client data belongs in this folder.

Version 1.0.1, 29 December 2026. Raise the number with every change, here and in `.claude-plugin/plugin.json`.
