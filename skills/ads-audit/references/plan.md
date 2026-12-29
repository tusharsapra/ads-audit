# The plan of action

You write `plan.json`, the script builds the Word file and draws its pictures. A finished one is in [assets/example/plan.json](../assets/example/plan.json), with the Word file beside it. Open both once: it is the quickest way to see what good looks like. Never copy its words or figures.

- [The steps](#the-steps)
- [The story](#the-story)
- [What the plan has to cover](#what-the-plan-has-to-cover)
- [Blocks](#blocks)
- [Pictures](#pictures)
- [Numbers](#numbers)
- [Words](#words)

## The steps

```
python SKILL/scripts/build_doc.py WORK            draws the pictures and builds the file
python SKILL/scripts/build_doc.py WORK --keep     only the text changed, the pictures stay
python SKILL/scripts/figures.py WORK name         draws one picture again
```

Build the spreadsheet first. The plan takes its numbers from there.

## The story

A plan is read from the top by somebody who has not seen the audit. So nothing is suggested before the reader knows why. Every part goes the same way: **context, then the problem, then all the ways to solve it, then our choice and our strategy.**

1. **Title and one line under it.** Then three short paragraphs: what happened, why, and what we will do. A reader who stops here knows the plan.
2. **What happened** in the last three months. One line chart with the days that changed something.
3. **What worked and what did not.** Both. Start with what worked.
4. **How people buy here.** The local market, the season, who decides, who pays. Short, in the client's own words, and open to correction.
5. **What is missing:** the basics, the ads, the counting, the page, the app, overall. Each with what it leads to.
6. **The ways we could go, and what we choose.** For each open question, two or three real ways, and one line why ours.
7. **Our strategy.** See the list below.
8. **The three months** as directions, with what must be true before the next one starts. No weekly schedule, because things change.
9. **Name tags on links:** the rule, read out once in plain words.
10. **What we need from the client.**

Most plans need 7 to 9 pages, 1,500 to 2,500 words and about a dozen pictures. If it is longer, cut. If a part has nothing to say for this brand, leave it out.

## What the plan has to cover

| Part of the strategy | What to decide |
|---|---|
| What the brand should be known for | The real pain of the buyer, how long the decision takes, and what the large competitors do not understand about this market. One promise that is true, repeated everywhere |
| Where | First and second markets, and how much of every ₹100 each one gets |
| Who | The person who uses it, and the second buyer in the family or company. What each wants, fears and asks first. The first gets the larger part |
| The priority group | What makes them come and feel safe: words, faces, page part, share of money. The rest keeps running |
| What we will say | Creative ideas by month and by person, with sketches. The language people speak at home. What stops |
| What the ads are asked for | The split of money between goals now and in each month, and when it changes |
| How we judge it | Three to five numbers: today, and the aim for the last month. Aims, not promises |
| The page | Today beside what we suggest, with the reasons |
| Counting | The order of the repairs, and what each one opens up. If the platform can't see the real result, nothing can be tested on it |
| Tests | One question each, version A, version B, when, what decides |
| App store | Only when there is an app: how to ask for honest reviews, as work of its own beside the ads. Never a reward |

Write dependencies in plain words: "Until Meta counts a booking, we can't ask it for bookings or compare it with Google."

## Blocks

```json
{"title": "Raagbox: plan for October to December 2026", "subtitle": "What happened, what is missing, and what we will do next", "accent": "B4307A",
 "inputs": ["150 bookings a week: the aim set in this plan"],
 "blocks": [
  {"p": "Text with **bold** and a [link](https://example.com)."},
  {"note": "One small grey line."},
  {"h1": "A heading that says something"},
  {"h2": "A smaller one"},
  {"bullets": ["First", "Second"]},
  {"table": {"header": ["Question", "Ways to go", "Our choice"], "rows": [["Where?", "All of India, or two states", "Two states"]], "widths": [24, 34, 42]}},
  {"page_break": true}
 ]}
```

- `h1` gets its number from the script.
- `accent` is one strong colour of the client's brand, as six digits. Leave it out if you don't know it.
- Table: `"size": "small"` for four columns or more, `"first": false` when the first column is not a row name, `\n` inside a cell starts a new line.
- Headings and the picture or table after them stay together. Use `page_break` only after you have looked at the pages.
- Three lines alone on the last page look unfinished. Cut a sentence, or make a picture lower with `"height"`, until they fit on the page before.

## Pictures

A picture is a block too: `{"fig": {...}}`. Every one needs `name` (its own), `kind` and `alt` (what it shows, for people who can't see it). Most take `title` and `note` (dates and source).

A picture earns its place when the reader gets the point from it faster than from a sentence. Use the kind that fits the question:

| What the reader should see | Kind |
|---|---|
| Something rose or fell over time | `trend` |
| Who or what is largest | `bars`, `columns` |
| Where people stop | `bars` with `steps` |
| Where every ₹100 goes, now and later | `hundred` |
| What the same money brought | `people` |
| 1 in 12, 6 of 10 | `one_in` |
| Work that has to be done in order | `order` |
| The months, and what opens the next one | `road` |
| Who we speak to | `personas` |
| The page today and the page we suggest | `phones` |
| Ideas for ads | `ads` |
| How a name tag is read | `link` |
| Two small ones side by side | `pair` |

**trend**: up to two lines under each other. `mark` names the points that get a number.
```json
{"name": "trend", "kind": "trend", "alt": "Bookings by week.", "panels": [{"title": "Bookings per week", "values": {"tab": "Week by week", "table": "", "column": "Bookings, counted by GA4"}, "mark": ["20 Jul", "21 Sep"]}],
 "events": [{"at": "17 Aug", "text": "New form page"}], "note": "Each point is one week. Source: GA4."}
```

**bars** and **columns**: rows typed as `[name, value, text beside it]`, or taken from a tab. `"fmt": "money"` writes the values with the currency sign (also money2, pct, dec).
```json
{"name": "steps", "kind": "bars", "alt": "Where people stop.", "title": "Where people stop", "steps": true, "highlight": ["Phone number"], "rows": [["Choose an instrument", 2380], ["Phone number", 550], ["Booked", 423]]}
```
```json
{"name": "hours", "kind": "columns", "alt": "Bookings by time of day.", "title": "When people book", "rows": {"tab": "Google day and time", "table": "By time of day", "column": "Bookings", "names": {"6 pm to 9 pm": "Evening"}}, "highlight": ["Evening"], "height": 92}
```

**hundred**: each row is turned into parts of 100.
```json
{"name": "places", "kind": "hundred", "alt": "The money by place.", "title": "Where every ₹100 goes", "parts": ["Rajasthan", "Madhya Pradesh", "Other places"], "colours": {"Other places": "grey"}, "rows": [["Last three months", [46, 18, 36]], ["October to December", [65, 30, 5]]]}
```

**people** and **one_in**:
```json
{"name": "money", "kind": "people", "alt": "₹5,000 brought 19 bookings on Google and 7 on Meta.", "title": "What ₹5,000 brought", "word": "bookings", "rows": [["Google", 19, "₹257 for one"], ["Meta", 7, "₹676 for one"]]}
```
```json
{"name": "parents", "kind": "one_in", "alt": "6 of 10.", "title": "6 of 10 who book are parents", "on": 6, "of": 10, "line": 5, "icon_on": "woman", "icon": "man", "text": "641 of 1,017 bookings."}
```

**order** (2 to 6 steps) and **road** (one gate fewer than months):
```json
{"name": "order", "kind": "order", "alt": "Two steps.", "steps": [["Meta counts the last page", "October"], ["Meta asks for bookings", "November"]]}
```
```json
{"name": "road", "kind": "road", "alt": "Three months.", "months": [["October", "Repair"], ["November", "Test"], ["December", "Grow"]], "gates": ["Bookings are back at 150 a week", "We know which film wins"]}
```

**personas**: two or three people. Icons: man, woman, child, couple, family. Never a photo of a real person.
```json
{"name": "who", "kind": "personas", "alt": "The parent and the adult learner.", "people": [{"who": "The parent", "sub": "Books for a child", "icon": "family", "colour": "accent", "width": 1.25, "rows": [["Wants", "A patient teacher"], ["Worries about", "Paying for nothing"]], "say": "Meet the teacher first"}, {"who": "The adult learner", "sub": "Books for themselves", "icon": "man", "rows": [["Wants", "To play one song"]], "say": "Your first song by Diwali"}]}
```

**phones**: `shot` is a picture of the real page with `pins` as `[across %, down %]`. `screen` is a sketch from blocks: logo, picture, title, text, ask, choices, field, button, three. A block with `pin` gets that number.
```json
{"name": "page", "kind": "phones", "alt": "The page today and the page we suggest.", "left": {"title": "Today", "screen": [{"logo": "Raagbox"}, {"title": "Discover music", "pin": 1}, {"button": "Submit"}], "notes": ["No town, no price"]}, "right": {"title": "What we suggest", "screen": [{"logo": "Raagbox"}, {"title": "Music classes in Jaipur", "pin": 1}, {"choices": ["My child", "Me"]}, {"button": "Book a free class"}], "notes": ["The town comes first"]}}
```

**ads**: sketches, not finished ads. `hint` says film or picture and how long.
```json
{"name": "ads", "kind": "ads", "alt": "Two ad ideas.", "cards": [{"who": "For the parent", "line": "Her first song, at six", "button": "Book a free class", "means": "The film that works, with new children.", "hint": "Film, 24 seconds", "icon": "child", "colour": "accent"}, {"who": "For the adult", "line": "Classes after work", "button": "Book a free class", "icon": "man"}]}
```

**link**:
```json
{"name": "tag", "kind": "link", "alt": "How one name tag reads.", "start": "raagbox.example/classes?utm_source=google&utm_campaign=", "words": [["raj", "Place"], ["parent", "Who"], ["booking", "Goal"], ["oct26", "Month"]], "means": "An ad for parents in Rajasthan that asks for a booking, October 2026."}
```

**pair**: `split` is the share of the left one.
```json
{"name": "both", "kind": "pair", "alt": "Bookings and parents.", "split": 0.6, "left": {"kind": "bars", "title": "Bookings", "rows": [["Google", 1067], ["Meta", 282]]}, "right": {"kind": "one_in", "title": "6 of 10", "on": 6, "of": 10, "line": 5}}
```

Colours by name: main, second, pale, soft, dark, grey, accent, or six digits. `html` draws your own shape when no kind fits.

## Numbers

- Take them from a tab where you can: `{"tab": "...", "table": "...", "column": "..."}`, with `only` (some rows), `names` (shorter names), `side` (a second column beside the bar) and `words` (`"{} each"`). Then the plan can't disagree with the audit.
- Every other number, in the text and in the pictures, has to stand in the spreadsheet too. If it can't, because it is an aim, a date or something the client told you, add a line to `inputs` with where it comes from. check.py stops on every number it can't find.
- Round for the reader. "About 157 a week" is better than 156.7, and check.py understands rounding.
- "Aims, not promises" stands beside the aims once.

## Words

[deslop.md](deslop.md) holds the rules. For the plan above all:

- Write to one person who knows their trade and not yours. "You know this better than we do."
- The reasoning is written in sentences. Tables hold facts side by side.
- A line in the local language belongs in the ad sketches, with its meaning in plain English below it.
- Say "we" for the agency. Say what will happen, not what would, could or should.
- No recap at the end. The last part is what we need from the client.
