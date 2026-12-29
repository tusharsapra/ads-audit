# From data to findings

Read `tables.txt` in the work folder with this page beside it. The findings are explained to the user in chat, and agreed, before any client file is built.

- [The order of the work](#the-order-of-the-work)
- [The questions this audit answers](#the-questions-this-audit-answers)
- [Rules for a fair comparison](#rules-for-a-fair-comparison)
- [Google Ads, point by point](#google-ads-point-by-point)
- [Meta, point by point](#meta-point-by-point)
- [GA4, Tag Manager and links](#ga4-tag-manager-and-links)
- [The page, the form and the app](#the-page-the-form-and-the-app)
- [The market and the people](#the-market-and-the-people)
- [Gaps, recommendations, tests](#gaps-recommendations-tests)
- [Explain the findings in chat](#explain-the-findings-in-chat)

## The order of the work

1. **What is a result here?** Before any ranking, find out what each platform really counts: a tap on a link, a page view, the first step of a form, a sent form, a paid order. One button can send several events. If the same name means two things on two platforms, every comparison below it is wrong.
2. **Is it counted well?** Too much (twice, or every page view), too little (nothing since some date), or in the wrong place.
3. **What happened?** The year by month, then the last three months by week, with the change history beside it.
4. **Where did the money go?** Platform, inventory, goal, place, people, hour.
5. **What came back for it?** The same cuts with the real result.
6. **Why?** Creative, audience, page, form, season, stock.
7. **What is missing, what does it cost, what do we do first?**

The focus is the last three months. The whole year stays beside it, because a drop only shows against what came before.

## The questions this audit answers

1. Which platform is working?
2. Which inventory is working, by share of the money and by results, and which results are those?
3. What was working?
4. What was not working?
5. What does Google Ads show?
6. What does Meta show?
7. What do GA4 and Tag Manager say about both?
8. What are the gaps?
9. What do we recommend for each gap?
10. What should we test?

The first tab answers all ten in one line each and says which tab to open.

## Rules for a fair comparison

- **Same dates on both sides, whole weeks.** A month with 11 days of ads is not a bad month.
- **One neutral count for both platforms**, normally GA4. Without one, show both counts and name no winner.
- **Never divide one platform's money by results that came from everywhere.** GA4's list by city holds unpaid visitors too.
- **Never add up** people reached, asset tables, average times, or the results of two platforms.
- **"0" can mean two things:** nothing happened, or nothing can be counted. Find out which before you write it.
- **Cheap clicks are often bad clicks.** Set clicks beside page opens, page opens beside results, and count the cost of a click from the core markets alone. The order often turns round.
- **Who saw the ad is not who the product is for.** A father books for his daughter, an assistant fills in the form for a manager.
- **Two things changed on one day?** Say so. Then use the steps to tell them apart: a new ad changes who arrives, a new form changes where they stop.
- **Check the season** before you name a cause: festivals, exams, salary days, weddings, sales, stock, a holiday in one state.
- **Is the gap larger than chance?** With the same money on both sides, a gap counts when it is larger than twice the square root of both numbers together. 60 against 40 does not count (20 is not more than 20). 130 against 70 does (60 is more than 28). With different money, divide the logarithm of the two costs' ratio by √(1/a + 1/b), and more than 2 counts. If the numbers are too small, say that they are too small.
- **Ads can claim a sale they did not cause.** Searches for the brand's own name, and people who had already visited, look better than they are.
- **Look for what is there and for what is not:** no ad for a city that sells, no Search campaign for a product people search for, no ad for people who left the form.

## Google Ads, point by point

1. **Inventory:** Search, Search partners, Performance Max, Display, YouTube, Demand Gen, Shopping, app. Share of money, results, and which results.
2. **Types of ads** that run, and since when. Which campaigns ended in the last three months, and what they brought before.
3. **What works and what does not,** campaign against campaign, only where both count the same thing.
4. **Search:** the words people type, sorted into themes: brand name, competitors, category, problem, place, price, and words that never fit. Is each theme its own ad group with its own ad? Match types. Blocked words. Is there a Search campaign at all, or does Performance Max pick the searches?
5. **Everything else:**
   - Goals: account default or the campaign's own. Which actions are main ones. Is a page view or a button among them?
   - Bidding, budget, and whether the budget allows about 30 to 50 results a month for each campaign.
   - Places: people *in* the place, or anyone *interested* in it. How much money left the core markets.
   - Age, gender, income: groups shut out, on purpose or by default.
   - Apps, websites and channels that showed the ads: children's apps, games, tap-by-mistake apps.
   - Hours and days.
   - Auto-tagging on, and the click ID still in the link after the page has loaded. UTMs: there or not, and written in one way.
   - Suggestions Google applies by itself.

## Meta, point by point

1. **Campaigns that run,** with those paused or ended in the last three months beside them. Running means money in the last seven days.
2. **The goal of each campaign,** and the event behind each ad set. A campaign that asks for clicks gets people who click.
3. **Ad sets and ads:** names, structure, how many share too little money, ad sets that bid against each other for the same people. Fewer than about 50 results a week in an ad set keeps it guessing.
4. **Creatives:** look at every one with real spend. Idea, format, first three seconds, words, face, language, offer, button.
5. **Which creatives win,** by the real result, or by page opens from the core markets when the result can't be counted.
6. **Which creatives lose:** money spent and nothing back. Name the idea, not only the file.
7. **Audiences:** which ones are used, how large they are, which campaigns use which, which are saved and never used. Is anybody reminding people who already visited or left the form?
8. **Events Manager:** which events arrive, from the browser or the server, when last, warnings, doubles. Does anything need attention now?
9. **Custom conversions:** what each one counts, and whether it still counts.
10. **The split between goals:** app installs, page visits, forms, likes. How much of ₹100 asked for the real result?

Then: places inside Meta (feed, Reels, Stories, ads in other apps), age, people who are tired of an ad (fewer clicks per 100 views while the cost rises), the links and their tags, and what was changed when.

**The best creative insight** comes from three tables together: what the ad shows, what it cost for a result, and who answered it more than others. Then say what to make next: "Three more films like this one, with other children", not "test more creatives".

## GA4, Tag Manager and links

- Sources: how much has no ad name, and one platform written in five ways.
- Do Google Ads and GA4 agree? A small gap is normal. A gap above a quarter needs a reason.
- Steps of the form or checkout, before and after a change.
- Key events: only real results. A scroll as a key event teaches Google the wrong thing.
- Tags: does each ID belong to this brand, does anything fire twice, does the result fire on the button or after the result is real?
- Changes in Tag Manager that wait to be published are a gap by themselves.
- To compare the platforms, each has to count the same event at the same moment. If one counts the finished form and the other the opened form, this is the first repair, because no other decision can be checked before it.

## The page, the form and the app

Ask of the page, as a first visitor on a phone: What is it? Is it for me and my place? What do I get? What does it cost? Can I trust it? What happens after I press the button?

A page that is only a contact form gives nobody a reason to fill it in. Say what is missing in the order a visitor meets it, and give the words for a better first screen.

For an app: installs against removals, first real action in the app, stars, replies. More reviews are separate work beside the ads. Ask happy users at a good moment, answer the bad ones, and never offer a reward for a review, because the stores forbid it.

## The market and the people

Search the web before you write about the market, and keep only facts that change the plan, each with its source. Look for:

- the calendar: when people decide, when they buy, and what they do in between
- who uses, who decides, who pays, who fills in the form
- the fear behind the decision, in the words of real people: reviews, comments, the search terms report, calls the client remembers
- what competitors promise, their price and stars, and what nobody promises
- rules for this trade on each platform: health, money, jobs, housing, dating, education

The client knows the market better than the audit. Use their words, ask when something is unclear, and never explain their own customers to them. "You know this better than we do, and the ads should show it" is the right tone.

What the big national brands leave out is often the strongest promise for a local one: the language, the custom, the family, the distance, the price in small towns.

**Core markets** come first in money, words, faces and pages. **Second markets** get their own ads, not a copy with another name in it.

**The priority group** gets its own ads, page part and share of money. The rest keeps running, because it brings the results that pay for the work.

## Gaps, recommendations, tests

- A **gap** is something missing: "Meta can't see a booking". It is never a judgement of the people before us. Write what is, what it leads to and, where it can be counted, what it cost.
- Also write **what was done right.** A list of faults alone is not believed, and it isn't true either.
- Every gap gets a **recommendation**, and every recommendation says how, who, when and how we will know.
- **Order:** counting first, then what already works, then the page, then new money and new ideas. What can't be counted can't be scaled.
- **Tests:** one question, one change, both sides at the same time, one number that decides, and enough volume. A common one: does Search work better in its own campaign than inside Performance Max? If the volume is too low for the real result, test an earlier step and say so.

## Explain the findings in chat

Do this before you build the files. The user knows things no report shows, and changing a story is cheaper than changing two finished files.

Write in simple English, in this order:

1. **The story in one or two sentences.**
2. **Where the money went:** one table with share of spend, results, and what kind of results.
3. **Five to eight findings.** For each: what we saw with its number, what it means, and how it helps us.
4. **What worked** and should stay.
5. **The gaps,** the most expensive first.
6. **What to do and what to test,** each with the strongest argument against it, and whether that argument wins.
7. **What the data can't tell,** and how sure you are.
8. **At most four questions** whose answers would change the plan, each with your own guess.

Then stop and let the user answer. If the user has asked for the files straight away, build them and put this into the reply.

When the user disagrees, new facts change your view and repetition doesn't. Say which one it was.
