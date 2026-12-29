# Use cases

What the user has decides what the audit may claim. Find the use case first, tell the user what it can and cannot answer, and only then collect data. `start.py` prints all of this for the use case you give it. This page has the reasoning.

- [What the user will tell you](#what-the-user-will-tell-you)
- [Which accounts there are](#which-accounts-there-are)
- [How we may look at them](#how-we-may-look-at-them)
- [What kind of brand it is](#what-kind-of-brand-it-is)
- [Small accounts, few files, other sources](#small-accounts-few-files-other-sources)

## What the user will tell you

The first message normally names the use case: "I have access to Meta only", "Meta and Google, no Tag Manager". Take from it what is there. Ask for the rest once, in one message, with your own assumption beside each point, so that the user can answer "yes, all fine".

| What | If nobody says |
|---|---|
| Brand, website, app links | Ask. The pages and store listings are public |
| Accounts, and exports or a view login | Ask. This is the use case |
| What counts as a result | Read it from the accounts, then ask whether it is the real one |
| Core markets, first and second | Read it from the location settings, then ask |
| Who matters most, and who else must keep coming | Ask. Without an answer, leave that tab out |
| Who uses the product, who pays, who decides in the family or company | Ask. The client knows this better than any report |
| Dates | The last 13 full weeks, and the year to date beside it |
| Months of the plan | The three months after the audit |
| Budget | The average of the last three months |
| Reader | The owner of the business, who knows the product and no ad words |
| Logo | Ask for a PNG. Until it comes, a box marks the place |
| Did another team run the ads before | Changes nothing in the files. It only tells you to look for gaps in the hand-over: access, naming, ownership of the pixel and the tags |

## Which accounts there are

### Meta only

- Judge by: opened pages, leads or sales as Meta counts them, always with the rule Meta uses for counting (7 days after a click, 1 day after a view, unless the ad set says otherwise).
- Check first what a "result" is in each campaign. One table can hold link clicks, form opens, installs and likes in the same column. `exports.py` lists them under "What each one counts". Put the column that is closest to the real result into `count` in brief.json before the draft, or the tables will show money and no result.
- If Meta counts an earlier moment than the real one (the form opens, the booking comes later), give it that name in `count_name`: `{"meta": ["opened form", "opened forms"]}`. Then no table and no reader takes one for the other.
- Say in the first lines: "This audit covers Meta only." Nothing about which platform is better.
- Ask for real leads or sales per month. Beside Meta's own count they show whether Meta counts too much.
- Without the website tags in view, open the landing page once and read which Meta events fire, or read the public tag file.

### Google only

- Judge by: main conversion actions only. Look up which actions are main ones before you add anything up.
- Performance Max hides most of its searches and places. Say what it shows and leave the rest alone.
- Same two extras as above: real leads or sales per month, and one look at the live page.

### Meta and Google, no GA4 and no Tag Manager

- Each platform counts in its own way and both can count the same person. Show the two counts side by side, each with its rule, and **never add them up** and never name a winner from them.
- Spend, clicks, cost per click and page opens can be compared. Results can't.
- To say which platform is better, ask for real leads or sales by source. If the client doesn't keep the source, that is the first gap, and tags on every link are the first recommendation.
- A drop on both platforms in the same week points to the page, the form or the season. A drop on one points to that account.

### Meta and Google with GA4, no Tag Manager

- GA4 is the neutral count. Judge both platforms on it, and show how many results have no ad name at all, because some of those belong to the ads too.
- GA4's results by state or city come from every source. Never divide them by ad spend.
- What fires on the page is still visible: read the public tag file (`https://www.googletagmanager.com/gtm.js?id=GTM-XXXX`, the ID is in the page source) and open the page once with a test click ID.

### Everything

- Add the reason why a result is or is not counted: live tags, triggers, wrong or double IDs, changes that wait to be published.
- Connect the four: the ad's link, the page it opens, the tag that fires, the event GA4 and the platforms receive. Most big gaps are at one of these joints.

### Tag Manager without GA4

Rare. Tag Manager tells you what fires, and not how often. Treat the results as in "no GA4", and use the tags to explain what each platform's number means.

## How we may look at them

| Access | How you work |
|---|---|
| **Exports only** (`--access exports`) | Send the client the "Data needed" list that start.py writes. Settings, pictures of the ads and Events Manager have no download, so ask for screenshots of those. Never ask for a password or a login |
| **View login** (`--access view`) | The user is signed in, in their own browser. Read [view-only.md](view-only.md) first. Compare the account name and ID on the screen with what the user gave you before you read anything, because one login often opens many clients |
| **Both** | Downloads for the numbers, the screen for settings and ads |

If a login turns out to have edit rights, say so once and carry on as if it had none.

## What kind of brand it is

This decides `result` and `count` in brief.json, and which tabs matter.

| Brand | What to count | What to look at as well |
|---|---|---|
| Leads: school, clinic, property, service | The finished form or booked visit, never a page view or a button. Ask how many leads turn into customers | Where people leave the form. How fast somebody calls back |
| Online shop | Sales and their value. In brief.json: `"count": {"google": "results", "meta": "purchases", "ga4": "results"}`. In GA4, choose the event `purchase` in the key event column before you download | "Sales for each ₹1 spent" against the margin. Which products earn. Whether results are new customers |
| App | The first real action in the app. An install is not a customer | Installs against removals, the store page, stars and replies |
| Member site, dating, jobs, community | A finished profile, not the first step of the form | Both sides of the market. Who signs up for whom |
| Local business | Calls, directions, visits | Distance, opening hours, the Google Maps listing |
| Long sale: B2B, software | Qualified leads. Three months can't show the sales | Lead quality by campaign, if the client keeps it |

Some products have two buyers: the person who uses it and the one who decides or pays. Ask the client's team who signs up in practice, describe both in the plan, and give the first one the larger part.

When the user wants one group more (women, parents, a city), give that group priority: its own ads, words, page part and share of the money. Keep the rest running. A plan built only around the hard group brings fewer results, and the client notices that first.

## Small accounts, few files, other sources

- **Few results.** Under about 100 results a side, a difference between two ads can be chance. Report the money and the clicks, say that the results are too few to choose, and test an earlier step.
- **Short history.** Start `--year` at the first ad. Don't write "this year" about ten weeks.
- **The client sends only a few files.** start.py names the ones that answer most. Work with those, leave out the tabs that need more, and tell the user in chat which question that costs.
- **Several ad accounts for one brand.** Put all files of a platform in its folder. If the audit has to tell them apart, make one work folder for each account.
- **Other sources:** a sales sheet, a shop system, a call list. Put the totals by month or by source in `inputs` of plan.json or in a typed table. Never take a list with names, emails or phone numbers. If one arrives, `exports.py` stops, and the copy should be deleted.
- **Microsoft, LinkedIn, TikTok, Pinterest.** The reader does not know them. Say so, and offer a typed table with the monthly totals.
