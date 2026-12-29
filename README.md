# ads-audit

I am [Tushar Sapra](https://tusharsapra.com/), a marketing expert with experience across clients and campaigns. I built this skill to audit a brand's Google and Meta ads with whatever access there is, and to explain the result so that a business owner who knows no ad words understands every line. See my other projects on [tusharsapra.com](https://tusharsapra.com/projects/).

A skill for Claude that reads the data of Google Ads, Meta Ads, GA4 and Tag Manager, explains the findings in the chat, and then makes two files for the client: an audit spreadsheet and a short plan of action in Word.

**It never changes anything in an ad account.** No edit, no draft, no Save and no Publish button, even when the login would allow it.

## What you get

![One tab of the audit, called Where the ads were shown: one insight at the top, a table with spend and bookings for each place, and two bar charts](docs/audit.png)

![Three pages of the plan: the story with a chart of bookings per week, the places and people the ads are for, and the landing page today beside the one we suggest](docs/plan.png)

The brand and every number in these pictures are invented. Download the finished example: [the audit](skills/ads-audit/assets/example/Raagbox%20%28invented%29%20-%20Ads%20Audit%202026.xlsx?raw=true) with 34 tabs, and [the plan](skills/ads-audit/assets/example/Raagbox%20%28invented%29%20-%20Plan%20of%20Action.docx?raw=true) with 7 pages.

For a brand called Name, you get four files:

| File | What it is | Who it is for |
| --- | --- | --- |
| `Name - Data needed.xlsx` | The reports to send, and where to find each one | The client, at the start |
| `Name - Raw Data 2026.xlsx` | All exports in one workbook, with a named tab for each | You |
| `Name - Ads Audit 2026.xlsx` | One question on each tab: the insight first, then tables and charts with live formulas | The client |
| `Name - Plan of Action.docx` | A story in 7 to 9 pages: what happened, what is missing, the ways to solve it, the choice, and three months of direction | The client |

## Start with the access you have

You do not need every account. Say what you have, and the skill tells you what the audit can answer with it.

| You have | The audit shows | It cannot tell you |
| --- | --- | --- |
| Meta only | Which creatives, placements, audiences and ages brought results, and which ads people are tired of | Anything about Google |
| Google only | Which campaigns, searches, places, ages and hours brought results | Anything about Meta |
| Meta and Google | Both, and how the money was split between them by month and week | Which platform is better. Each counts in its own way, and both can claim the same person |
| GA4 as well | Both platforms on one count, and the step at which people leave | Why a tag does not fire |
| Tag Manager as well | The reason behind each gap in the counting | Whether the ads caused a sale. Only a test with a group that sees no ads can show that |

Exports are enough. With a view login in your own browser, the skill also reads what has no download: settings, the ads themselves, Events Manager and the tags.

It knows 65 reports and asks only for those that fit your access. [The full list](skills/ads-audit/references/data-needed.md) says where each one is.

## What the audit answers

1. Which platform is working?
2. Which inventory is working, by its share of the money and by results?
3. What was working?
4. What was not working?
5. What does Google Ads show?
6. What does Meta show?
7. What do GA4 and Tag Manager say about both?
8. What are the gaps?
9. What do we recommend for each gap?
10. What should we test?

The first tab answers them in one line each and names the tab to open. Questions that your access cannot answer are left out.

## How it works

1. You say what you have. The skill says what it can and cannot answer, and writes the list of reports for the client.
2. A script reads the exports. It says what each file is, which dates it covers, what each platform counts as a result, and what is still missing.
3. It opens the landing pages the way a visitor on a phone sees them, the store page if there is an app, and the competitors' ads in the two public ad libraries.
4. **It explains the findings in the chat and stops.** You know things that no report shows, so the client files wait for your answer.
5. It builds the spreadsheet and the plan. The plan always has the same order: context, problem, all the ways to solve it, then the choice and the strategy.
6. It cleans the words, works out every formula a second time, compares the numbers in the plan with the spreadsheet, and looks at every page.
7. In the chat you also get the strongest argument against each big recommendation, what the data could not show, and what is still open. None of that goes into the client files.

## How it cleans the words

Both files are written for someone who knows the business and no ad words. So "impressions" becomes "times shown", and "creative fatigue" becomes "people are tired of the ad".

The skill cuts before it polishes. Doubts about the data, file names, conditions, the team's own to-do list, background nobody asked for, empty rows and anything said twice go out first. Then it rewords what is left:

> **Before:** The implementation of the revised registration flow resulted in a significant decline in conversion performance, highlighting the importance of a seamless user journey.
>
> **After:** On 17 August the form got one more page. Bookings fell from about 157 a week to about 71.

A script quotes the signs of AI writing that remain. If you also have [deslop](https://github.com/tusharsapra/deslop), its checker reads both files as a second opinion. At the end Claude tells you what it removed on purpose, so that you can ask for it back.

## What it will not do

- **Change an account.** If you ask for a change during the audit, it goes into the recommendations.
- **Blame the team before you.** The files say what is missing and what to do about it. They name no agency and no staff.
- **Invent a number.** If one is missing, it asks you.
- **Add up two platforms.** Google and Meta can both claim the same sale, so their counts stand side by side.
- **Read lists of people.** The script stops at a file with columns for names, emails or phone numbers.
- **Promise results.** The plan has aims, and says that they are aims.

## Install

In Claude Code, type:

```text
/plugin marketplace add tusharsapra/ads-audit
/plugin install ads-audit@ads-audit
```

This needs [Git](https://git-scm.com). Without it, download the [ZIP archive](https://github.com/tusharsapra/ads-audit/archive/refs/heads/main.zip), extract it, and copy the folder `skills/ads-audit` into `~/.claude/skills/`. Keep its `assets`, `references` and `scripts` folders with it.

Then ask Claude: "Is everything here for the ads audit skill?" It runs a quick check and shows the one command that installs what is missing.

## Use

Ask in plain words, for example:

```text
I have access to Meta only. Audit the ads for example.com.
I have Meta and Google, but no Tag Manager. What do you need from the client?
Here are the exports. Explain what you find before you build any file.
What was changed in this account in the last three months, and did it help?
```

The command is `/ads-audit:ads-audit` when installed as a plugin, and `/ads-audit` when the folder is copied by hand. Typed alone, it shows a short form to fill in.

## What it needs

- [Python](https://www.python.org/downloads/) 3.10 or newer, with three add-ons: `python -m pip install openpyxl pillow pypdfium2`
- Chrome, Edge or Chromium, which draws the charts of the plan
- [LibreOffice](https://www.libreoffice.org/), if you have it. It draws the pages for the last look and works out the formulas a second time
- For a view login, a browser tool such as [Claude in Chrome](https://claude.com/chrome). You sign in yourself, and Claude never types a password

There is no API key to get and no ad account to connect. If LibreOffice is missing, the skill still works and says what it could not check.

## Your own logo and colours

The files come in neutral colours and without an agency logo. For your own look, change `assets/brand.json` in the skill's folder and put your logo beside it. The client's logo is set for each audit.

Copy the folder by hand if you change it, because an update of the plugin brings back the neutral look.

## Use the scripts without Claude

They make the list of reports, the raw data workbook and the tables of the audit. The insights and the plan still have to be written.

```bash
cd skills/ads-audit/scripts
python start.py "C:/Audits/Name" --brand "Name" --have google,meta --access exports --result "lead,leads" --currency USD
python exports.py "C:/Audits/Name"     # what each file is, its dates, and what is missing
python raw_book.py "C:/Audits/Name"    # all exports in one workbook
python draft.py "C:/Audits/Name"       # every table these exports can fill
```

After the first command, put the exports into the folders `exports/google` and `exports/meta` that it made.

## Files

```text
skills/ads-audit/
  SKILL.md                  the steps, the rules, what never goes into a client file
  references/               view-only rules, use cases, reports, analysis, both files, wording
  scripts/                  read the exports, fill the tables, build both files, check them
  assets/brand.json         your logo and colours
  assets/example/           the finished example for an invented brand
docs/                       the pictures on this page
```

## Tests

```bash
python skills/ads-audit/scripts/selftest.py --quick    # is everything here?
python skills/ads-audit/scripts/selftest.py            # the full test, a minute or two
```

The full test builds audits on invented data for four cases: Meta only, Google only with GA4, a shop with Meta and Google, and all sources. It compares the totals with sums made apart from the audit. It also plants mistakes, such as a wrong total, a number that stands nowhere and a line that blames someone, and fails when the check misses one.

## Limits worth knowing

- **Cause:** exports cannot prove that the ads caused a sale.
- **GA4 and Tag Manager:** compare their totals with the screen before you build on them.
- **English exports:** the scripts know the reports by their English headings.
- **Other platforms:** exports from Microsoft, LinkedIn, TikTok and Pinterest are not read.
- **Menus:** Google and Meta rename their reports from time to time. The list is from December 2026.

## Privacy

- The scripts run on your computer and upload nothing. Claude reads the exports you give it, so your client should know that.
- Each audit gets a folder of its own. The first script refuses to make one inside the skill's folder, because that folder is shared.
- The example is invented: the brand, the ads and every number. No client work is included.
- Keep client files out of contributions. `.gitignore` already leaves out exports, spreadsheets and documents.

## Licence

MIT. See [LICENSE](LICENSE). This is an independent project, and Google, Meta and Anthropic have no part in it.
