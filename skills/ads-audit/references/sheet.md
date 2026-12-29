# The audit spreadsheet

You write `sheet.json`, the script builds the file. Numbers come straight from the exports, so nobody types them. A finished one is in [assets/example/sheet.json](../assets/example/sheet.json), and the file it makes lies beside it.

- [The steps](#the-steps)
- [brief.json](#briefjson)
- [What a tab looks like](#what-a-tab-looks-like)
- [The insight](#the-insight)
- [Tables counted from the exports](#tables-counted-from-the-exports)
- [Columns](#columns)
- [Tables you type](#tables-you-type)
- [Charts and pictures](#charts-and-pictures)
- [Recipes](#recipes)
- [The tabs](#the-tabs)

## The steps

```
python SKILL/scripts/draft.py WORK                     writes sheet.json and tables.txt
python SKILL/scripts/tables.py WORK "Tab name"         prints one tab after you changed it
python SKILL/scripts/tables.py WORK --try idea.json    prints a table you are only trying out
python SKILL/scripts/build_sheet.py WORK               builds the file for the client
```

`draft.py` never writes over sheet.json. `--print` writes tables.txt again, `--add "Tab"` puts back a tab you deleted.

What is left to do after the draft:

1. Write each insight. Fill in the typed tables: what worked, what did not, checks, gaps, recommendations, tests.
2. Put guessed groups right: ad goals, kinds of search, steps of the form, formats.
3. Clean raw names through `names` at the top: `"Cross-network": "Performance Max, all places"`.
4. On the Summary tab, replace "The Google tabs" and "The Meta tabs" with real tab names.
5. Replace the words in capitals on "Links and UTMs" (PLACE_WHO_GOAL...) with this brand's own.
6. Delete what has nothing to say. A tab without an insight is left out and named on the screen. Do not fill it with a weak line to save it.

## brief.json

`start.py` writes it. These are worth a look before the draft:

| Field | What it is |
|---|---|
| `result` | One and many: `["booking", "bookings"]`. Used in every heading |
| `count` | Which column holds the result on each platform: `{"google": "results", "meta": "leads", "ga4": "results"}`. Others: `purchases`, `signups`, `installs`, `page_opens`. exports.py lists what each platform's files hold. Meta's own "Results" column usually mixes different things, so Meta nearly always needs another one |
| `count_name` | When a platform counts something else than the real result: `{"meta": ["opened form", "opened forms"]}`. Its tables then say so |
| `ga4_event` | The event behind the result, for the day by day line: `"trial_booked"` |
| `core_markets` | `{"primary": ["Rajasthan"], "secondary": ["Madhya Pradesh"], "names": {"Rajasthan": ["Rajasthan", "Jaipur"]}}`. `names` is for several spellings of one place |
| `priority` | `{"name": "Women", "field": "gender", "values": ["Women"], "others": "Men"}`. The field can be age, gender, parent, income, region. Leave it empty when there is no such group |
| `reader` | Who reads the files. It decides the words |
| `never_write` | Names that may not appear: people, the team before us |
| `logo` | The client's logo as PNG, `null` for an empty box, `"none"` for no box |
| `files` | For a file the reader does not know: `{"part of its name": "google_age"}`. The names are in [data-needed.md](data-needed.md) |
| `focus`, `year`, `plan_months` | Dates of the last three months, of the longer look, months of the plan |

## What a tab looks like

Every tab starts the same way: logos, a title, the question it answers, one line with client, period and source, then **Insights**, then the tables and charts. The script draws all of it.

```json
{"tab": "Core markets", "title": "Rajasthan and Madhya Pradesh",
 "question": "Did the money and the bookings stay in the core markets?",
 "insight": "Rajasthan and Madhya Pradesh got 65% of the money and gave 94% of the bookings. The other places got 35% of the money and gave 6%.",
 "look": "only for you, it is not printed",
 "tables": []}
```

Optional: `period` and `source`, when the script's own line is wrong. `pictures`: `{"title": "...", "items": [["pictures/page.png", "Caption"]], "height": 200}`.

Rules for the whole file: one tab answers one question. Tabs never depend on each other. Tab names are plain words, 31 signs at most. No second copy of a table on another tab.

## The insight

One paragraph, 320 signs at most, usually two sentences. It says what happened with its number and, if there is room, what follows from it.

- Good: "Google brought 1,067 bookings at ₹257 each and Meta 282 at ₹676 each. Of 100 visits from Google about 3 ended in a booking, and from Meta about 1."
- Weak: "Performance varied across platforms, with Google showing stronger efficiency."
- Wrong: a cause the table can't show, a number that is not on the tab, a doubt about the data, blame.

check.py compares each insight with its own tab. It accepts two rows added together, the rest of a total or of 100%, the average of the rows, and "about 700" for 719. Everything else it shows you.

A judgement about the whole account belongs on the Summary tab. [deslop.md](deslop.md) has the rules for the words.

## Tables counted from the exports

```json
{"title": "By time of day", "from": "google_hour", "by": "hour", "columns": ["spend", "share", "clicks", "results", "cost_per_result"]}
```

| Key | What it does |
|---|---|
| `from` | One report name, or a list of them (Google and Meta together). Names: [data-needed.md](data-needed.md) |
| `by` | What each row is: campaign, group, ad, ad_platform, campaign_type, objective, month, week, date, weekday, hour, network, channel, place, placement, placement_type, device, age, gender, income, parent, region, city, term, keyword, asset, audience, page, landing, source, came_from, event, action, priority |
| `where` | Only some rows: `{"campaign": ["Search_Brand"]}` |
| `dates` | `"focus"` (normal), `"year"`, or two dates |
| `groups` | Joins rows by exact name: `{"Evening": ["18", "19", "20"]}` |
| `match` | Joins rows by words in the name: `{"Classes in a town": ["jaipur", "near me"]}`. The first group that fits wins |
| `other` | The name for the rest, or `""` to leave the rest out |
| `top`, `rest` | The largest rows, then one line "All others (12)". `"rest": false` leaves that line out |
| `sort`, `order` | A column to sort by, `"key"` for the natural order, or your own list of rows |
| `having` | Only rows inside limits: `{"results": [0, 0], "spend": [5000, 1000000000]}` |
| `total` | Another word for the total row, or `""` for none |
| `head`, `w`, `note` | Heading and width of the first column. One small line under the table |
| `file` | Part of a file name, when two files hold the same report |
| `page_break` | `true` starts a new page in print |

An empty cell means that the report has no number there. Meta, for example, leaves out a result of zero. A dash means none. Never type over either.

## Columns

**Counted:** spend, impressions, clicks, interactions, page_opens, results, all_results, value, purchases, leads, signups, installs, engagements, video_3s, video_end, reach, sessions, engaged, people, new_people, views, events, seconds, budget, quality, impression_share.

**Worked out by a formula:** share, results_share, visits_share, cost_per_result, cpc, cpm, ctr, result_rate, page_open_rate, cost_per_page_open, roas, average_order, per_visit, stayed. Each needs its parts in the same table, so `cpc` needs `spend` and `clicks`.

**Your own:**

```json
{"metric": "results", "from": "ga4_sources", "where": {}, "head": "{Results}, counted by GA4"}
{"metric": "results", "dates": ["2026-08-17", "2026-09-27"], "head": "17 Aug to 27 Sep"}
{"metric": "spend", "split": "age", "groups": {"35 to 54": ["35 to 44", "45 to 54"]}, "order": ["35 to 54", "Others"], "add": "All"}
{"head": "Share outside", "fmt": "pct", "ratio": ["Other places", "Total spend"]}
{"rate": ["clicks", "impressions", 100], "where": {"priority": "Women"}, "head": "Women: clicks per 100 views"}
{"field": "status", "head": "Status"}
{"count": "days"}
{"head": "What it shows", "w": 34, "text": {"First song at 6": "A girl plays her first song"}}
```

- `where: {}` lifts the table's filter for this column. A column from another report needs its own `where` when that report lacks the field.
- `ratio` takes two headings of the same table, and a third number to multiply with. `share`, `prev` (against the row above) and `add` work in the same way.
- `count` can be `days`, `first` or `last` day with spend.
- `fmt`: money, money2, num, dec, dec2, pct, text, auto.
- `{result}`, `{results}`, `{Result}`, `{Results}` and `{one}` (₹1, $1) are filled in from the brief.

## Tables you type

```json
{"title": "The main changes", "columns": [{"head": "Date", "w": 13}, {"head": "What was changed", "w": 66}, {"head": "What followed", "w": 62}],
 "rows": [["17 Aug", "The form got one more page", "Bookings fell from 157 to 71 a week"]]}
```

- A row with nothing after its first cell is left out. `"answer": 3` says which cell must be filled.
- A column nobody filled in is left out of the finished file.
- `"number": true` numbers the first column 1, 2, 3.
- Say it in a few words. A cell with three sentences belongs in the plan.

For the first tab, one number for each line and both periods:

```json
{"title": "The numbers", "totals": [{"name": "Spend on Google Ads", "metric": "spend", "from": "google_daily"}]}
```

## Charts and pictures

```json
"charts": [{"kind": "hbar", "title": "Spend by place", "series": "spend"}, {"kind": "hbar", "title": "Bookings by place", "series": "results"}]
```

- Kinds: `bar`, `hbar`, `stack`, `hstack`, `line`. At most two for each table, side by side.
- `series` is a column key or a heading, or a list of them. Put money and counts in two charts, never in one.
- `rows` limits the bars, `skip` leaves out the first ones, `labels: false` hides the numbers, `marks` names the points of a line that get a number, `height`, `wide`.
- A chart with fewer than two values is left out by itself. Numbers above the bars are left out when they would touch each other.
- `"pictures": {"Row name": "pictures/ads/file.png"}` puts a picture into each row. Files named after the ad are found without this.

## Recipes

**Searches by theme.** Start with the brand's name, then competitors, places, problems, prices, and words that never fit:
```json
{"title": "Kinds of search", "from": "google_terms", "by": "term", "head": "Kind of search", "match": {"Our own name": ["raagbox"], "Classes in a town": ["near me", "jaipur"]}, "other": "Others", "columns": ["spend", "share", "clicks", "results", "cost_per_result"]}
```

**Ads that cost money and brought nothing.** `"blank": 0` counts an empty cell as none, so use it only when you know that the platform can count this result:
```json
{"title": "Money without a booking", "from": "meta_daily", "by": "ad", "columns": ["spend", "clicks", {"metric": "results", "blank": 0}], "having": {"results": [0, 0], "spend": [5000, 1000000000]}}
```

**Only the real result,** when a platform adds up installs, sign-ups and page views in one column (exports.py says so under "What each one counts"):
```json
{"title": "Bookings by campaign", "from": "google_campaigns", "by": "campaign", "columns": ["spend", {"metric": "results", "from": "google_conversions", "where": {"action": ["Trial class booked"]}}, "cost_per_result"]}
```

**Before and after a change,** with the same number of days on both sides:
```json
{"title": "Before and after the new form", "from": "google_daily", "by": "campaign", "columns": [
  {"metric": "results", "dates": ["2026-07-06", "2026-08-16"], "head": "6 Jul to 16 Aug"},
  {"metric": "results", "dates": ["2026-08-17", "2026-09-27"], "head": "17 Aug to 27 Sep"},
  {"head": "After against before", "fmt": "pct", "ratio": ["17 Aug to 27 Sep", "6 Jul to 16 Aug"]}]}
```

**What a click from the core markets really costs.** Cheap clicks from everywhere often turn out dear:
```json
{"title": "Clicks from the core markets", "from": "meta_regions", "by": "campaign", "columns": ["spend", "clicks", "cpc",
  {"metric": "clicks", "where": {"region": ["Rajasthan", "Madhya Pradesh"]}, "head": "Clicks from the core markets"},
  {"head": "Cost of a click from the core markets", "fmt": "auto", "ratio": ["Spend", "Clicks from the core markets"]}]}
```

## The tabs

`draft.py` writes only those the exports can fill.

| Group | Tabs |
|---|---|
| The story | Summary, Platforms (only with both), the year by month, Week by week with the main changes, Inventory, Ad goals, Core markets, the priority group, What worked, What did not work, Running today |
| Google | Google campaigns, Google top campaign, Google app ads, Google Search, Google products, Google age and income, Google day and time, Google locations, Google placements, Google ads |
| Meta | Meta campaigns, Meta placements, Meta creatives, Ads the priority group answers, Meta formats, Meta creative fatigue, Meta age, Meta locations, Meta audiences |
| What comes after the click | Results by source, Steps to the result, Landing pages, App after install |
| What to do | Tracking, Links and UTMs, Gaps, Recommendations, A-B tests |

Every gap has a number, and the column "Closes" on Recommendations names the gaps each line repairs. check.py looks for gaps that nobody closes.

If the user has a template of their own, follow its direction: the order of its questions, its groups, its headings where they fit. Don't copy it cell by cell.
