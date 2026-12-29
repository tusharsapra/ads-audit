"""One list of everything the audit can use: the sources, the reports to collect, what they answer, and what is lost without them.

start.py prints it, exports.py recognises files with it, raw_book.py names tabs from it, and references/data-needed.md is written from it
(python start.py --write-reference). Change it here only.
"""

SOURCES = {
    "google": "Google Ads",
    "meta": "Meta Ads (Facebook and Instagram)",
    "ga4": "Google Analytics (GA4)",
    "gtm": "Google Tag Manager",
    "website": "Website and landing pages",
    "stores": "App stores (Google Play, App Store)",
}

MUST, GOOD, CASE = "Must have", "Good to have", "Only if it applies"
FOCUS, YEAR, NOW, BOTH = "Last three months", "Whole year", "As it is today", "Last three months, and the whole year"


def x(key, tab, what, where, need, dates, has, no=(), also=(), when=""):
    """has: the fields a file must contain to be this report. no: fields that make it another one. also: columns worth ticking."""
    return dict(key=key, source=key.split("_")[0], tab=tab, what=what, where=where, need=need, dates=dates, has=has, no=no, also=also, when=when)


# Order matters inside a source: the first entry a file fits is the one it is. Special reports come before general ones.
EXPORTS = [
    # ---------- Google Ads ----------
    x("google_goals", "Google Conversion Setup", "Every conversion action: source, status, primary or secondary, count, window", "Goals > Conversions > Summary", MUST, NOW, ["action", "action_source"], no=["campaign", "results"]),
    x("google_conversions", "Google Conversions", "Which conversion actions each campaign brought", "Report editor: Conversion action + Campaign", MUST, FOCUS, ["action"]),
    x("google_changes", "Google Change History", "Every change, with its date", "Change history", MUST, BOTH, ["changes"]),
    x("google_terms", "Google Search Terms", "What people typed before they saw an ad", "Insights and reports > Search terms", CASE, FOCUS, ["term"], when="Search, Shopping or Performance Max ran"),
    x("google_keywords", "Google Keywords", "Keywords with match type and quality score", "Audiences, keywords and content > Search keywords", CASE, FOCUS, ["keyword"], also=["Match type", "Quality Score"], when="a Search campaign ran"),
    x("google_auction", "Google Auction Insights", "Who else shows in the same searches", "Insights and reports > Auction insights", GOOD, FOCUS, ["domain"]),
    x("google_products", "Google Products", "Each product in Shopping and Performance Max", "Report editor: Product title", CASE, FOCUS, ["product"], when="the brand sells online"),
    x("google_placements", "Google Placements", "Apps, websites and YouTube channels that showed the ads", "Report editor > Other > Placements, with Conversions added", CASE, FOCUS, ["placement"], when="Display, Video, Demand Gen, App or Performance Max ran"),
    x("google_asset_groups", "Google Asset Groups", "Performance Max asset groups: words, pictures, strength", "Campaigns > Asset groups", CASE, FOCUS, ["asset_group"], when="Performance Max ran"),
    x("google_topics", "Google Topics", "Topics targeted on Display and what they brought", "Audiences, keywords and content > Content > Topics", CASE, FOCUS, ["topic"], when="topics are targeted"),
    x("google_invalid", "Google Invalid Clicks", "Clicks Google threw out", "Report editor > Billing > Invalid activity", GOOD, FOCUS, ["invalid"]),
    x("google_recommendations", "Google Recommendations", "What Google suggests, read only", "Recommendations, copied from the screen", GOOD, NOW, ["recommendation"]),
    x("google_assets", "Google Assets", "Each headline, picture and video with its results", "Assets, or Insights and reports > Asset report", GOOD, FOCUS, ["asset"]),
    x("google_channels", "Google Channel Split", "Channels inside Performance Max and Demand Gen", "Insights and reports > Channel performance", CASE, FOCUS, ["channel"], when="Performance Max or Demand Gen ran"),
    x("google_audiences", "Google Audiences", "Audience segments and what each brought", "Audiences, keywords and content > Audiences", GOOD, FOCUS, ["audience"]),
    x("google_age", "Google Age", "Age groups by campaign", "Audiences, keywords and content > Audiences > Demographics", GOOD, FOCUS, ["age"]),
    x("google_gender", "Google Gender", "Men, women and not known, by campaign", "Audiences, keywords and content > Audiences > Demographics", GOOD, FOCUS, ["gender"]),
    x("google_income", "Google Income", "Household income groups by campaign", "Audiences, keywords and content > Audiences > Demographics", GOOD, FOCUS, ["income"]),
    x("google_parents", "Google Parental Status", "Parents and others, by campaign", "Audiences, keywords and content > Audiences > Demographics", GOOD, FOCUS, ["parent"]),
    x("google_cities", "Google Cities", "City the person was in, by campaign", "Report editor: City (User location) + Campaign", CASE, FOCUS, ["city"], when="the brand has core markets"),
    x("google_regions", "Google Regions", "State, region or country the person was in, by campaign", "Report editor: Region (User location), or Country, + Campaign", CASE, FOCUS, ["region"], when="the brand has core markets"),
    x("google_locations", "Google Targeted Locations", "Places chosen in each campaign and what they brought", "Audiences, keywords and content > Locations", GOOD, FOCUS, ["location"], no=["budget"]),
    x("google_devices", "Google Devices", "Phone, computer, tablet and TV, by campaign", "Report editor: Device + Campaign", GOOD, FOCUS, ["device"], no=["budget"]),
    x("google_hour", "Google Hour of Day", "Hour of the day, by campaign", "Report editor: Hour of the day + Campaign", GOOD, FOCUS, ["hour"]),
    x("google_weekday", "Google Day of Week", "Monday to Sunday, by campaign", "Report editor: Day of the week + Campaign", GOOD, FOCUS, ["weekday"]),
    x("google_networks", "Google Networks", "Search, Display, YouTube and other places, by campaign", "Report editor: Network (with search partners) + Campaign", MUST, FOCUS, ["network"], no=["budget"]),
    x("google_pages", "Google Landing Pages", "Where the clicks were sent, with the tags on the link", "Insights and reports > Landing pages", MUST, FOCUS, ["page"], no=["ad_type"]),
    x("google_daily", "Google Day by Day", "Each campaign, day by day", "Report editor: Day + Campaign", MUST, YEAR, ["date", "campaign"]),
    x("google_monthly", "Google Month by Month", "Each campaign, month by month", "Report editor: Month + Campaign", GOOD, YEAR, ["month", "campaign"]),
    x("google_settings", "Google Campaign Settings", "Budget, bidding, goal, networks, places, languages, start dates", "Campaigns, with the settings columns added", MUST, NOW, ["campaign", "budget"], no=["spend"]),
    x("google_ads", "Google Ads and Copy", "Every ad with its status, words, link and results", "Ads, or Report editor > Ads", MUST, FOCUS, ["ad_type"]),
    x("google_groups", "Google Ad Groups", "Results of each ad group", "Ad groups", GOOD, FOCUS, ["group", "campaign", "spend"]),
    x("google_campaigns", "Google Campaigns", "Results of each campaign", "Campaigns, download the table", MUST, BOTH, ["campaign", "spend"], also=["Campaign state", "Campaign type", "Conv. value if the brand sells online"]),
    x("google_account", "Google Account Settings", "Auto-tagging, auto-apply, exclusions, default goals", "Admin > Account settings, and Goals, copied from the screen", MUST, NOW, ["setting"]),

    # ---------- Meta Ads ----------
    x("meta_changes", "Meta Change History", "Every change, with its date", "Ads Manager > Account overview > Activity history", GOOD, BOTH, ["activity"]),
    x("meta_links", "Meta Ad Links", "Where each ad sends people, and its URL parameters", "Ads Reporting: Website URL, URL parameters", MUST, FOCUS, ["params"]),
    x("meta_audiences", "Meta Ad Set Audiences", "Custom audiences used by each ad set", "Ads Reporting: Included custom audiences", GOOD, FOCUS, ["audience", "group"]),
    x("meta_audience_list", "Meta Saved Audiences", "Audiences in the account and their size", "Audiences, copied from the screen", MUST, NOW, ["audience"]),
    x("meta_events", "Meta Events and Pixel", "Datasets, events received, custom conversions, Conversions API", "Events Manager, copied from the screen", MUST, NOW, ["check"]),
    x("meta_creatives", "Meta Creatives", "Each picture or video: idea, format, words", "Seen in Ads Manager, one screenshot for each", MUST, NOW, ["creative"]),
    x("meta_age_gender", "Meta Age and Gender", "Age and gender by campaign", "Ads Reporting: Age, Gender", MUST, FOCUS, ["age"]),
    x("meta_gender", "Meta Gender", "Men and women by campaign", "Ads Reporting: Gender", GOOD, FOCUS, ["gender"]),
    x("meta_placements", "Meta Placements", "Facebook, Instagram and other places, by campaign", "Ads Reporting: Platform, Placement", MUST, FOCUS, ["placement"]),
    x("meta_regions", "Meta Regions", "State, region or country the person was in, by campaign", "Ads Reporting: Region, or Country", CASE, FOCUS, ["region"], when="the brand has core markets"),
    x("meta_hours", "Meta Hour of Day", "Hour of the day, by campaign", "Ads Reporting: Time of day", GOOD, FOCUS, ["hour"]),
    x("meta_devices", "Meta Devices", "Phones and computers, by campaign", "Ads Reporting: Impression device", GOOD, FOCUS, ["device"]),
    x("meta_daily", "Meta Day by Day", "Every ad, day by day", "Ads Reporting: Campaign, Ad set, Ad + Day", MUST, YEAR, ["date", "campaign"], also=["Link clicks", "Landing page views", "Purchases or Leads as their own column"]),
    x("meta_settings", "Meta Ad Settings and Copy", "Targeting, goal, budget, words, button and link of each ad", "Ads Manager > More > Export all", MUST, NOW, ["campaign", "goal"], no=["spend"]),
    x("meta_ads", "Meta Ads", "Each ad with its status and results", "Ads Manager > Ads > Export table data", GOOD, BOTH, ["ad", "spend"]),
    x("meta_adsets", "Meta Ad Sets", "Each ad set with its status, result and budget", "Ads Manager > Ad sets > Export table data", GOOD, BOTH, ["group", "spend"]),
    x("meta_campaigns", "Meta Campaigns", "Each campaign with its status, result, result type and budget", "Ads Manager > Campaigns > Export table data", MUST, BOTH, ["campaign", "spend"]),

    # ---------- GA4 ----------
    x("ga4_landing", "GA4 Landing Pages", "First page of a visit, with visits and results", "Reports > Engagement > Landing page", MUST, FOCUS, ["landing"]),
    x("ga4_campaigns", "GA4 Campaigns", "Visits and results by campaign name", "Traffic acquisition, by Session campaign", MUST, FOCUS, ["campaign", "sessions"]),
    x("ga4_sources", "GA4 Sources", "Visits and results by source and medium", "Traffic acquisition, by Session source / medium", MUST, FOCUS, ["source"]),
    x("ga4_daily", "GA4 Day by Day", "The day by day line in a GA4 download", "Comes with every GA4 download, above the table", GOOD, FOCUS, ["date"]),
    x("ga4_events", "GA4 Events", "Every event and how often it fired", "Reports > Engagement > Events", MUST, FOCUS, ["event"]),
    x("ga4_pages", "GA4 Pages", "People on each page, used for the steps of a form or checkout", "Reports > Engagement > Pages and screens", GOOD, FOCUS, ["page"]),
    x("ga4_regions", "GA4 Regions", "Visits and results by region or country", "Demographic details, by Region or Country", CASE, FOCUS, ["region"], when="the brand has core markets"),
    x("ga4_cities", "GA4 Cities", "Visits and results by city", "Demographic details, by City", GOOD, FOCUS, ["city"]),
    x("ga4_gender", "GA4 Gender", "Visits and results by gender", "Demographic details, by Gender", GOOD, FOCUS, ["gender"]),
    x("ga4_age", "GA4 Age", "Visits and results by age", "Demographic details, by Age", GOOD, FOCUS, ["age"]),
    x("ga4_devices", "GA4 Devices", "Visits and results by device", "Tech > Tech details, by Device category", GOOD, FOCUS, ["device"]),
    x("ga4_account", "GA4 Settings", "Key events, data streams, retention, linked accounts, filters", "Admin, copied from the screen", MUST, NOW, ["setting"]),

    # ---------- Tag Manager ----------
    x("gtm_tags", "Tag Manager Tags", "Every tag, when it fires, its ID, paused or live", "Admin > Export container, or copied from the Tags page", MUST, NOW, ["tag"]),
    x("gtm_versions", "Tag Manager Versions", "Versions, their dates, and changes not yet published", "Versions, and the number of workspace changes, copied from the screen", GOOD, NOW, ["version"]),
]
BY_KEY = {e["key"]: e for e in EXPORTS}

SCREEN = {  # no download, or an incomplete one: read them on the screen or in a screenshot, and save them as a CSV with these headings. The second line is an example
    "google_goals": (["Conversion action", "Conversion source", "Status", "Primary or secondary", "Count", "Window"], ["Trial class booked", "Website", "Active", "Primary", "One", "30 days"]),
    "google_account": (["Setting", "Value"], ["Auto-tagging", "On"]),
    "google_recommendations": (["Recommendation", "Why"], ["Add sitelinks", "2 of 5 campaigns have none"]),
    "meta_audience_list": (["Audience", "Type", "Size", "Made on", "Used in"], ["Website visitors 30 days", "Website", "2,300 to 2,700", "3 Jun 2026", "Parents_Rajasthan"]),
    "meta_events": (["Source", "Check", "What we saw"], ["Pixel", "Lead", "Fires when the form opens"]),
    "meta_creatives": (["Creative", "Idea", "Format", "Seconds", "Headline", "Text", "Ads that use it"], ["Girl with sitar", "A girl plays her first song", "Video", "18", "Book a free trial class", "First song in six weeks", "First song at 6; First song at 6 - Copy"]),
    "ga4_account": (["Setting", "Value"], ["Key events", "trial_booked, scroll"]),
    "gtm_tags": (["Tag", "Type", "When it fires", "IDs in it", "Status"], ["GA4 trial booked", "GA4 event", "Thank-you page", "G-ABC1234", "Live"]),
    "gtm_versions": (["Version", "Date", "Note"], ["7", "17 Aug 2026", "New form steps"]),
}

# If a client sends only a few files, these answer the most.
FEW = {
    "google": ["google_daily", "google_networks", "google_goals", "google_conversions", "google_settings", "google_terms", "google_pages", "google_changes"],
    "meta": ["meta_daily", "meta_settings", "meta_placements", "meta_age_gender", "meta_links"],
    "ga4": ["ga4_sources", "ga4_landing", "ga4_events"],
    "gtm": ["gtm_tags"],
}
COVERED = {"meta_gender": "meta_age_gender", "meta_ads": "meta_daily", "meta_adsets": "meta_daily", "google_monthly": "google_daily", "google_weekday": "google_daily"}  # this one is not missed when that one is there
LEAVES = {  # reports that never add up to the account, and why
    "google_age": "Normal. It has no Performance Max and no app campaigns", "google_gender": "Normal. It has no Performance Max and no app campaigns", "google_income": "Normal. It has no Performance Max and no app campaigns",
    "google_parents": "Normal. It has no Performance Max and no app campaigns", "google_terms": "Normal. Google names only a part of the searches", "google_keywords": "Normal. Only Search campaigns have keywords",
    "google_channels": "Normal. It holds only Performance Max and Demand Gen", "google_placements": "Normal. It holds only Display, Video and Demand Gen", "google_ads": "Normal. Performance Max has asset groups in place of ads",
    "google_asset_groups": "Normal. Only Performance Max has asset groups", "google_topics": "Normal. It holds only campaigns that target topics", "google_products": "Normal. It holds only campaigns that show products",
    "google_cities": "Normal when it is a few percent. Google does not always know the town", "google_regions": "Normal when it is a few percent. Google does not always know the region",
}

ASK_ALWAYS = [
    "Brand name and logo (PNG)",
    "What counts as a result (sale, lead, sign-up, install), and what one is worth to the brand",
    "Real sales or leads per month for the same dates, by source if they keep it",
    "Core markets: first and second",
    "Who matters most, and who else must keep coming",
    "Who uses the product and who decides or pays, with anything the client's team has noticed about them",
    "Budget a month, and the months the plan should cover",
    "Who will read the two files",
]
ASK_IF = {
    "website": "Links of the pages the ads open",
    "stores": "Links of the app on Google Play and the App Store",
}

ANSWERS = [  # (sources that are all needed, what they answer)
    (["google"], "Which Google inventory, campaigns, searches, places, ages and hours brought results, as Google counts them"),
    (["meta"], "Which creatives, placements, audiences and ages brought results as Meta counts them, and which ads people are tired of"),
    (["google", "meta"], "Where the money went between the two platforms, month by month and week by week"),
    (["ga4"], "Where visitors who sign up or buy come from, on one count for every source, and at which step people stop"),
    (["google", "meta", "ga4"], "Which platform works better, judged on the same neutral count"),
    (["gtm"], "Why a result is or is not counted: live tags, triggers, wrong or double IDs, changes not yet published"),
    (["website"], "What the landing page gives and hides, and what to change on it"),
    (["stores"], "What the app's rating and reviews tell a new visitor"),
]
LIMITS = [  # (test on the set of sources, what cannot be answered, what to do instead)
    (lambda h: {"google", "meta"} <= h and "ga4" not in h, "Which platform is better on one count. Each counts in its own way, and both can claim the same person.",
     "Show each platform's own count beside its rule for counting, never add them up, and ask the client for real leads or sales by source."),
    (lambda h: len({"google", "meta"} & h) == 1 and "ga4" not in h, "Whether the results the platform reports are real customers.", "Ask the client for real leads or sales per month and set them beside the platform's count."),
    (lambda h: "gtm" not in h, "Why a tag does not fire, who changed it, and changes that wait to be published.",
     "Read the live tags from the public container file the website loads, and open the landing page once with a test click ID. Ask for one screenshot of the tag list."),
    (lambda h: "google" not in h, "Anything about Google Ads.", "If the brand runs Google Ads, say in the first lines that it was not part of this audit."),
    (lambda h: "meta" not in h, "Anything about Facebook and Instagram ads.", "If the brand runs Meta ads, say in the first lines that they were not part of this audit."),
    (lambda h: "website" not in h, "Whether the page is why people leave.", "Ask for the links the ads open. The pages are public, so no access is needed."),
    (lambda h: True, "Whether the ads caused the sale.", "Only a test with a group that does not see the ads can show that. Offer one where the volume is large enough."),
]
EXPORTS_ONLY = ("Settings on the screen, pictures of the ads, Events Manager and other things that have no download.",
                "Ask for the settings export, screenshots of the ads with the most spend, and screenshots of Events Manager and the conversion list.")


def title(have):
    """The use case in words."""
    ads = [n for k, n in (("meta", "Meta"), ("google", "Google")) if k in have]
    base = " + ".join(ads) if len(ads) > 1 else (ads[0] + " only" if ads else "No ad platform")
    extra = [n for k, n in (("ga4", "GA4"), ("gtm", "Tag Manager")) if k in have]
    gone = [n for k, n in (("ga4", "GA4"), ("gtm", "Tag Manager")) if k not in have]
    if len(extra) == 2:
        return base + ", with GA4 and Tag Manager"
    return base + (", with " + extra[0] if extra else "") + ", no " + " and no ".join(gone)


def needed(have):
    return [e for e in EXPORTS if e["source"] in have]


def limits(have, access):
    out = [(a, b) for test, a, b in LIMITS if test(set(have))]
    return ([EXPORTS_ONLY] if access == "exports" else []) + out


def answers(have):
    return [text for need, text in ANSWERS if set(need) <= set(have)]
