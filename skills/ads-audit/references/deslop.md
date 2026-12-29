# How the content is deslopped

Both client files must read as if one careful person at the agency wrote them for this one reader. That is editing, not disguise. Never add mistakes or slang to look human, and never chase a detector score.

The order matters: **write for the reader, cut, reword, check the numbers, look at the pages.** Swapping single words at the end leaves the machine shape in place.

- [1. Write for this reader](#1-write-for-this-reader)
- [2. Cut before you polish](#2-cut-before-you-polish)
- [3. Reword what is left](#3-reword-what-is-left)
- [4. Shape and look](#4-shape-and-look)
- [5. Numbers and claims](#5-numbers-and-claims)
- [6. Run the checks](#6-run-the-checks)
- [7. Tell the user what you did](#7-tell-the-user-what-you-did)

## 1. Write for this reader

`reader` in brief.json says who it is. Most readers know their product and their customers better than anyone, and do not know ad words. So:

- Start with what happened and the number. The reason comes second, what to do comes third.
- Use the client's own word for a result: booking, sale, admission. Not "conversion".
- Never explain their own trade to them. Do explain an ad word, once, in a few words. After that use it freely.
- Short, common words. A sentence holds one thought. More than 28 words is usually two sentences.
- Indian or UK spelling. Lakh, crore and Indian digit groups for rupees.
- Local readers feel flashy English as distance. If a line would sound odd when read out to them across a table, rewrite it.

| Ad word | What to write for a reader outside marketing |
|---|---|
| Impressions | Times shown |
| CTR | Clicks per 100 views |
| CPC, CPA, CPL | Cost per click, cost per booking, cost per lead |
| Conversion rate | Bookings per 100 visits |
| Remarketing, retargeting | Ads for people who already visited |
| Lookalike | People similar to your customers |
| Creative fatigue | People are tired of the ad |
| Funnel | The steps to a booking |
| Performance Max | "Performance Max, where Google picks the place", the first time |
| UTM | "a name tag on the link", the first time |

If the reader runs ads, keep the normal words. Plain is for the person, not a rule for its own sake.

## 2. Cut before you polish

The clearest sign of a machine in client work is seldom a word. It is everything the draft says about itself. Someone who knows the client leaves that out, so take out the whole line, row, column or tab. A shorter caveat is still a caveat.

| Cut | For example |
|---|---|
| Doubts and gaps in the data | "Regional split not supplied", "This does not prove that..." |
| Notes on how the work was done | File names, export names, "seen on the screen", tiny differences between two reports |
| Conditions and fallback plans | "Launch the page, once testing is confirmed" becomes "Launch the page" |
| Our own to-do list | Internal checks, who in our team does what, change logs |
| Background nobody asked for | Market sizes, a table of competitors, what an ad platform is |
| Places where nothing happened | A month without spend, a column without numbers, a row of zeros |
| The second copy | A fact that already stands on another tab or in another part |
| Our own reasons | Anything about how a number makes the agency look |

**Keep** results, charts, budget, dates, next steps, limits that affect the client, and what the client has to do.

**Keep one doubt** when it changes how a number is read. Say it once, beside the number: "These are all bookings in GA4, from ads and from everywhere else."

**Ask before you cut** anything legal or medical, anything about safety or personal data, the limits of a promise, or a risk to the client's money.

Doubts, counter-arguments and how sure you are do not disappear. They go to the user in chat, so that nobody is surprised in the meeting.

## 3. Reword what is left

Rewrite the whole passage when several signs gather in it. Leave a plain sentence alone.

> **Before:** The implementation of the revised registration flow resulted in a significant decline in conversion performance, highlighting the importance of a seamless user journey.
> **After:** On 17 August the form got one more page. Bookings fell from about 157 a week to about 71.

> **Before:** Meta demonstrated suboptimal efficiency, with a CPA 2.6x higher than Google.
> **After:** A booking cost ₹676 on Meta and ₹257 on Google.

> **Before:** It is recommended that targeting be optimised towards core geographies, ensuring better budget utilisation.
> **After:** Show the ads only in Rajasthan and Madhya Pradesh. The other places got 35% of the money and gave 6% of the bookings.

> **Before:** The previous agency failed to exclude irrelevant placements.
> **After:** The ads ran in children's apps. A block list stops that.

What gives a text away, and the repair:

| Sign | Repair |
|---|---|
| Dash between two thoughts | Full stop, comma, colon or brackets. Not a semicolon in every place |
| "Not X, but Y" | Say Y |
| A half sentence at the end: ", ensuring better results" | Cut it, or make it a sentence with a fact |
| Moreover, Additionally, Overall, In conclusion | Delete the opener |
| "The result? Fewer bookings." | "Bookings fell." |
| Always three of everything | As many as there are |
| Leverage, robust, seamless, comprehensive, optimise, landscape, crucial | The plain word, or what really happens |
| "Experts say", "studies show", "industry standard" | Name the source or drop the claim |
| Emoji, exclamation marks, ticks and badges | Nothing |
| -tion and -ment words in a row | Put the action back in a verb |
| A last sentence that repeats the paragraph | Delete it |

Do not trade one sign for another: no new cliché for an old one, no "simply" or "really" for warmth.

## 4. Shape and look

- **Parts are as long as they need to be.** Five sections of the same size with the same sub-headings look made by a mould.
- **Reasoning is written as sentences.** Lists are for steps, facts and things to do. No bold label on every bullet.
- **A heading says something:** "The form got longer and bookings fell", not "Performance overview".
- **No grades on our own findings:** no High, Medium, Low, no "key insight", no score out of ten, unless the user wants them.
- **Charts are real charts of real numbers.** Each has a heading that says what it shows, units, numbers beside the bars or lines, a scale that starts at zero, and one line with dates and source. No 3D, no shadows, no picture that only decorates.
- **Colour points at one thing.** Everything else stays quiet.
- **Tables hold one kind of thing** with the same columns all the way down, and the total beside the name it belongs to. A table the client can't read at a glance is wrong even when it is correct.

## 5. Numbers and claims

- Never fill a gap yourself. If a number, a source or a date is missing, leave the claim out and put the question to the user.
- A claim is exactly as strong as the data. "About", "at least" and "since 17 August" are facts, so they stay.
- Every number in the plan stands in the spreadsheet as well, or in `inputs` of plan.json with where it comes from.
- Say what was seen, not why somebody did it.

## 6. Run the checks

1. `python SKILL/scripts/wording.py WORK` quotes every sign it finds in the words you wrote. "FAIL" must go: placeholders, blame, words about the tool. The rest are questions. Good human writing has a few signs too, so 5 or fewer for every 1,000 words is fine, and going on from there makes the text worse.
2. Read both files once as the client. For each line: would they understand it without asking? Could a competitor's report say the same? Would you defend it in the meeting?
3. `python SKILL/scripts/check.py WORK` compares the numbers of both files, looks for staff names and names from `never_write`, and draws every page. Correct each FAIL, decide about each LOOK.
4. Look at every page picture. A script does not see a label on top of a line, an empty half page or a column that breaks in the middle of a word.
5. If the user has the `deslop` skill, check.py runs its checker as a second opinion. Read that skill's guides for documents and spreadsheets too when you have not used them in this session.

What no script sees, and what matters more: a sentence that fits any company, the same point in three places, an explanation of the obvious, and a true number inside a wrong sentence.

## 7. Tell the user what you did

The user asked for this to be visible. In the hand-over, under **How the content was cleaned**, write four to six lines:

- what was removed on purpose, so that they can ask for it back
- which kinds of wording were changed, with one before and after
- the result of the checks: signs per 1,000 words, formulas, numbers compared
- questions that are still open, and whether the files can go out before they are answered
