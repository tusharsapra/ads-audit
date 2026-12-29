# Data the audit needs

Written by `python start.py --write-reference` from scripts/catalog.py. Change the catalog, not this file.

`start.py` prints only the part that fits the use case. Use this page when you need the whole list, a report's name for `brief.json`, or the headings of a list that has no download.

## Google Ads

| Name | Report | Where to find it | Need | Dates | Only when |
|---|---|---|---|---|---|
| `google_goals` | Every conversion action: source, status, primary or secondary, count, window | Goals > Conversions > Summary | Must have | As it is today |  |
| `google_conversions` | Which conversion actions each campaign brought | Report editor: Conversion action + Campaign | Must have | Last three months |  |
| `google_changes` | Every change, with its date | Change history | Must have | Last three months, and the whole year |  |
| `google_terms` | What people typed before they saw an ad | Insights and reports > Search terms | Only if it applies | Last three months | Search, Shopping or Performance Max ran |
| `google_keywords` | Keywords with match type and quality score | Audiences, keywords and content > Search keywords. Tick: Match type, Quality Score | Only if it applies | Last three months | a Search campaign ran |
| `google_auction` | Who else shows in the same searches | Insights and reports > Auction insights | Good to have | Last three months |  |
| `google_products` | Each product in Shopping and Performance Max | Report editor: Product title | Only if it applies | Last three months | the brand sells online |
| `google_placements` | Apps, websites and YouTube channels that showed the ads | Report editor > Other > Placements, with Conversions added | Only if it applies | Last three months | Display, Video, Demand Gen, App or Performance Max ran |
| `google_asset_groups` | Performance Max asset groups: words, pictures, strength | Campaigns > Asset groups | Only if it applies | Last three months | Performance Max ran |
| `google_topics` | Topics targeted on Display and what they brought | Audiences, keywords and content > Content > Topics | Only if it applies | Last three months | topics are targeted |
| `google_invalid` | Clicks Google threw out | Report editor > Billing > Invalid activity | Good to have | Last three months |  |
| `google_recommendations` | What Google suggests, read only | Recommendations, copied from the screen | Good to have | As it is today |  |
| `google_assets` | Each headline, picture and video with its results | Assets, or Insights and reports > Asset report | Good to have | Last three months |  |
| `google_channels` | Channels inside Performance Max and Demand Gen | Insights and reports > Channel performance | Only if it applies | Last three months | Performance Max or Demand Gen ran |
| `google_audiences` | Audience segments and what each brought | Audiences, keywords and content > Audiences | Good to have | Last three months |  |
| `google_age` | Age groups by campaign | Audiences, keywords and content > Audiences > Demographics | Good to have | Last three months |  |
| `google_gender` | Men, women and not known, by campaign | Audiences, keywords and content > Audiences > Demographics | Good to have | Last three months |  |
| `google_income` | Household income groups by campaign | Audiences, keywords and content > Audiences > Demographics | Good to have | Last three months |  |
| `google_parents` | Parents and others, by campaign | Audiences, keywords and content > Audiences > Demographics | Good to have | Last three months |  |
| `google_cities` | City the person was in, by campaign | Report editor: City (User location) + Campaign | Only if it applies | Last three months | the brand has core markets |
| `google_regions` | State, region or country the person was in, by campaign | Report editor: Region (User location), or Country, + Campaign | Only if it applies | Last three months | the brand has core markets |
| `google_locations` | Places chosen in each campaign and what they brought | Audiences, keywords and content > Locations | Good to have | Last three months |  |
| `google_devices` | Phone, computer, tablet and TV, by campaign | Report editor: Device + Campaign | Good to have | Last three months |  |
| `google_hour` | Hour of the day, by campaign | Report editor: Hour of the day + Campaign | Good to have | Last three months |  |
| `google_weekday` | Monday to Sunday, by campaign | Report editor: Day of the week + Campaign | Good to have | Last three months |  |
| `google_networks` | Search, Display, YouTube and other places, by campaign | Report editor: Network (with search partners) + Campaign | Must have | Last three months |  |
| `google_pages` | Where the clicks were sent, with the tags on the link | Insights and reports > Landing pages | Must have | Last three months |  |
| `google_daily` | Each campaign, day by day | Report editor: Day + Campaign | Must have | Whole year |  |
| `google_monthly` | Each campaign, month by month | Report editor: Month + Campaign | Good to have | Whole year |  |
| `google_settings` | Budget, bidding, goal, networks, places, languages, start dates | Campaigns, with the settings columns added | Must have | As it is today |  |
| `google_ads` | Every ad with its status, words, link and results | Ads, or Report editor > Ads | Must have | Last three months |  |
| `google_groups` | Results of each ad group | Ad groups | Good to have | Last three months |  |
| `google_campaigns` | Results of each campaign | Campaigns, download the table. Tick: Campaign state, Campaign type, Conv. value if the brand sells online | Must have | Last three months, and the whole year |  |
| `google_account` | Auto-tagging, auto-apply, exclusions, default goals | Admin > Account settings, and Goals, copied from the screen | Must have | As it is today |  |

## Meta Ads (Facebook and Instagram)

| Name | Report | Where to find it | Need | Dates | Only when |
|---|---|---|---|---|---|
| `meta_changes` | Every change, with its date | Ads Manager > Account overview > Activity history | Good to have | Last three months, and the whole year |  |
| `meta_links` | Where each ad sends people, and its URL parameters | Ads Reporting: Website URL, URL parameters | Must have | Last three months |  |
| `meta_audiences` | Custom audiences used by each ad set | Ads Reporting: Included custom audiences | Good to have | Last three months |  |
| `meta_audience_list` | Audiences in the account and their size | Audiences, copied from the screen | Must have | As it is today |  |
| `meta_events` | Datasets, events received, custom conversions, Conversions API | Events Manager, copied from the screen | Must have | As it is today |  |
| `meta_creatives` | Each picture or video: idea, format, words | Seen in Ads Manager, one screenshot for each | Must have | As it is today |  |
| `meta_age_gender` | Age and gender by campaign | Ads Reporting: Age, Gender | Must have | Last three months |  |
| `meta_gender` | Men and women by campaign | Ads Reporting: Gender | Good to have | Last three months |  |
| `meta_placements` | Facebook, Instagram and other places, by campaign | Ads Reporting: Platform, Placement | Must have | Last three months |  |
| `meta_regions` | State, region or country the person was in, by campaign | Ads Reporting: Region, or Country | Only if it applies | Last three months | the brand has core markets |
| `meta_hours` | Hour of the day, by campaign | Ads Reporting: Time of day | Good to have | Last three months |  |
| `meta_devices` | Phones and computers, by campaign | Ads Reporting: Impression device | Good to have | Last three months |  |
| `meta_daily` | Every ad, day by day | Ads Reporting: Campaign, Ad set, Ad + Day. Tick: Link clicks, Landing page views, Purchases or Leads as their own column | Must have | Whole year |  |
| `meta_settings` | Targeting, goal, budget, words, button and link of each ad | Ads Manager > More > Export all | Must have | As it is today |  |
| `meta_ads` | Each ad with its status and results | Ads Manager > Ads > Export table data | Good to have | Last three months, and the whole year |  |
| `meta_adsets` | Each ad set with its status, result and budget | Ads Manager > Ad sets > Export table data | Good to have | Last three months, and the whole year |  |
| `meta_campaigns` | Each campaign with its status, result, result type and budget | Ads Manager > Campaigns > Export table data | Must have | Last three months, and the whole year |  |

## Google Analytics (GA4)

| Name | Report | Where to find it | Need | Dates | Only when |
|---|---|---|---|---|---|
| `ga4_landing` | First page of a visit, with visits and results | Reports > Engagement > Landing page | Must have | Last three months |  |
| `ga4_campaigns` | Visits and results by campaign name | Traffic acquisition, by Session campaign | Must have | Last three months |  |
| `ga4_sources` | Visits and results by source and medium | Traffic acquisition, by Session source / medium | Must have | Last three months |  |
| `ga4_daily` | The day by day line in a GA4 download | Comes with every GA4 download, above the table | Good to have | Last three months |  |
| `ga4_events` | Every event and how often it fired | Reports > Engagement > Events | Must have | Last three months |  |
| `ga4_pages` | People on each page, used for the steps of a form or checkout | Reports > Engagement > Pages and screens | Good to have | Last three months |  |
| `ga4_regions` | Visits and results by region or country | Demographic details, by Region or Country | Only if it applies | Last three months | the brand has core markets |
| `ga4_cities` | Visits and results by city | Demographic details, by City | Good to have | Last three months |  |
| `ga4_gender` | Visits and results by gender | Demographic details, by Gender | Good to have | Last three months |  |
| `ga4_age` | Visits and results by age | Demographic details, by Age | Good to have | Last three months |  |
| `ga4_devices` | Visits and results by device | Tech > Tech details, by Device category | Good to have | Last three months |  |
| `ga4_account` | Key events, data streams, retention, linked accounts, filters | Admin, copied from the screen | Must have | As it is today |  |

## Google Tag Manager

| Name | Report | Where to find it | Need | Dates | Only when |
|---|---|---|---|---|---|
| `gtm_tags` | Every tag, when it fires, its ID, paused or live | Admin > Export container, or copied from the Tags page | Must have | As it is today |  |
| `gtm_versions` | Versions, their dates, and changes not yet published | Versions, and the number of workspace changes, copied from the screen | Good to have | As it is today |  |

## Lists that are read from the screen

These have no download, or an incomplete one. Read them on the screen or in a screenshot, and save each as a CSV in the folder of its platform. Any file name will do.
Line 1 is a title, line 2 the date you looked, line 3 the headings. The headings are what the reader knows the list by, so keep them as they are here. A value with a comma in it stands in double quotes.

**Google Conversion Setup** (`google_goals`)

```
Conversion action,Conversion source,Status,Primary or secondary,Count,Window
Trial class booked,Website,Active,Primary,One,30 days
```

**Google Account Settings** (`google_account`)

```
Setting,Value
Auto-tagging,On
```

**Google Recommendations** (`google_recommendations`)

```
Recommendation,Why
Add sitelinks,2 of 5 campaigns have none
```

**Meta Saved Audiences** (`meta_audience_list`)

```
Audience,Type,Size,Made on,Used in
Website visitors 30 days,Website,"2,300 to 2,700",3 Jun 2026,Parents_Rajasthan
```

**Meta Events and Pixel** (`meta_events`)

```
Source,Check,What we saw
Pixel,Lead,Fires when the form opens
```

**Meta Creatives** (`meta_creatives`)

```
Creative,Idea,Format,Seconds,Headline,Text,Ads that use it
Girl with sitar,A girl plays her first song,Video,18,Book a free trial class,First song in six weeks,First song at 6; First song at 6 - Copy
```

**GA4 Settings** (`ga4_account`)

```
Setting,Value
Key events,"trial_booked, scroll"
```

**Tag Manager Tags** (`gtm_tags`)

```
Tag,Type,When it fires,IDs in it,Status
GA4 trial booked,GA4 event,Thank-you page,G-ABC1234,Live
```

**Tag Manager Versions** (`gtm_versions`)

```
Version,Date,Note
7,17 Aug 2026,New form steps
```

In the creatives list, put a semicolon between the ads that use one picture or video. The audit then writes the idea and the format beside each of them.

## Questions for the client

- Brand name and logo (PNG)
- What counts as a result (sale, lead, sign-up, install), and what one is worth to the brand
- Real sales or leads per month for the same dates, by source if they keep it
- Core markets: first and second
- Who matters most, and who else must keep coming
- Who uses the product and who decides or pays, with anything the client's team has noticed about them
- Budget a month, and the months the plan should cover
- Who will read the two files
- Links of the pages the ads open
- Links of the app on Google Play and the App Store

## What each source answers

- Google Ads: Which Google inventory, campaigns, searches, places, ages and hours brought results, as Google counts them
- Meta Ads: Which creatives, placements, audiences and ages brought results as Meta counts them, and which ads people are tired of
- Google Ads + Meta Ads: Where the money went between the two platforms, month by month and week by week
- Google Analytics: Where visitors who sign up or buy come from, on one count for every source, and at which step people stop
- Google Ads + Meta Ads + Google Analytics: Which platform works better, judged on the same neutral count
- Google Tag Manager: Why a result is or is not counted: live tags, triggers, wrong or double IDs, changes not yet published
- Website and landing pages: What the landing page gives and hides, and what to change on it
- App stores: What the app's rating and reviews tell a new visitor
