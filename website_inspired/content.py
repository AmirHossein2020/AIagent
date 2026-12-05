"""Original content for an inspired website, composed per category and page role.

The reference is understood (its category, page roles, section roles, navigation and
observed workflows) but *nothing here reproduces its text, names or assets*. Every string
in this module is written for the new brand: a documentation reference, a storefront, an
editorial magazine or an organisation's marketing site. A page borrows the reference's
**shape** — a hero, a listing, a reference index, a changelog — and fills it with copy that
belongs to the new product.

Determinism: the same brief always produces the same content. Variety between sites comes
from a seeded index into curated pools, never from `random` and never from a model.

Sample content is labelled as such (quotes, testimonials, prices) so a reader can never
mistake a generated example for a real customer claim.
"""

import hashlib

DOCUMENTATION = "documentation"
ECOMMERCE = "ecommerce"
EDITORIAL = "editorial"
MARKETING = "marketing"
SITE_CATEGORIES = (DOCUMENTATION, ECOMMERCE, EDITORIAL, MARKETING)

CATEGORY_LABEL = {
    DOCUMENTATION: "documentation website",
    ECOMMERCE: "storefront",
    EDITORIAL: "editorial website",
    MARKETING: "organisation website",
}

# --------------------------------------------------------------- brand identity
# Invented names only. Each entry is a whole identity: name, tagline, voice and the
# one-line description that shapes the rest of the copy.
BRANDS = {
    DOCUMENTATION: [
        {
            "name": "Clearframe",
            "tagline": "Documentation that keeps up with your stack.",
            "voice": "precise, calm, practical",
            "description": "A versioned documentation platform for teams who ship often and hate stale pages.",
            "monogram": "CF",
        },
        {
            "name": "Chapterline",
            "tagline": "Every answer, one search away.",
            "voice": "helpful, direct",
            "description": "Reference material, guides and changelogs for products with many moving parts.",
            "monogram": "CL",
        },
        {
            "name": "Bluebook Works",
            "tagline": "Written once, useful for years.",
            "voice": "considered, technical",
            "description": "A living handbook service for engineering teams documenting a platform in public.",
            "monogram": "BW",
        },
    ],
    ECOMMERCE: [
        {
            "name": "Paper & Pine",
            "tagline": "Books worth the shelf space.",
            "voice": "warm, unhurried, specific",
            "description": "An independent bookshop for readers who like a shortlist instead of an endless aisle.",
            "monogram": "P&P",
        },
        {
            "name": "The Lantern Shelf",
            "tagline": "A small shop with a long reading list.",
            "voice": "friendly, literary",
            "description": "A curated bookshop run by two readers and a very opinionated shelving system.",
            "monogram": "LS",
        },
        {
            "name": "Foxglove Books",
            "tagline": "Find the next book you will press on a friend.",
            "voice": "warm, opinionated",
            "description": "A neighbourhood bookshop with a tight catalogue and hand-written notes on every title.",
            "monogram": "FB",
        },
    ],
    EDITORIAL: [
        {
            "name": "The Rookery",
            "tagline": "Slow reporting on fast-moving systems.",
            "voice": "reported, sceptical, clear",
            "description": "An independent magazine covering the people and decisions behind everyday technology.",
            "monogram": "TR",
        },
        {
            "name": "Longform & Co.",
            "tagline": "Fewer stories, told properly.",
            "voice": "narrative, reported",
            "description": "A weekly magazine of essays and interviews, published when a story is ready.",
            "monogram": "L&Co",
        },
    ],
    MARKETING: [
        {
            "name": "Northlight Trust",
            "tagline": "Practical help, delivered close to home.",
            "voice": "plain, warm, concrete",
            "description": "A community organisation funding local advice, learning and care programmes.",
            "monogram": "NT",
        },
        {
            "name": "Wellspring Foundation",
            "tagline": "Small grants, long relationships.",
            "voice": "plainspoken, grounded",
            "description": "A foundation that backs neighbourhood projects with money, time and introductions.",
            "monogram": "WF",
        },
    ],
}

# --------------------------------------------------------------------- copy pools
GUIDE_TITLES = [
    ("Set up a workspace in ten minutes", "Create a workspace, invite one teammate and publish your first page.", "Getting started", "beginner", 6),
    ("Model versioned pages", "How versions, drafts and published snapshots relate to one another.", "Concepts", "intermediate", 12),
    ("Route a request through the search index", "Trace a query from the address bar to a ranked result.", "Search", "advanced", 18),
    ("Automate the release note", "Draft release notes from merged changes and publish on a schedule.", "Publishing", "intermediate", 9),
    ("Write for people in a hurry", "Structure, headings and the short sentence habits that make pages skimmable.", "Writing", "beginner", 7),
    ("Keep old versions readable", "Deprecation notices that respect the reader who is still on v1.", "Maintenance", "intermediate", 11),
    ("Instrument the docs you already have", "Find the pages nobody finishes reading, then fix them.", "Maintenance", "advanced", 15),
    ("Bring your own CI", "Publish on every merge with a two-step pipeline and no extra secrets.", "Publishing", "advanced", 14),
]

MODULES = [
    ("client.search(query, options)", "Run a ranked query against the published index. Returns hits with page, section and score.", "1.2"),
    ("client.pages.list(filter)", "List pages with their version, owner and last published timestamp.", "1.0"),
    ("client.pages.publish(page_id)", "Publish a draft, producing an immutable snapshot other versions can cite.", "1.0"),
    ("client.versions.diff(a, b)", "Structural diff between two snapshots: added, removed and edited sections.", "1.2"),
    ("client.feedback.record(hit_id, vote)", "Record a reader's judgement on a search result, with an optional comment.", "1.3"),
    ("client.nav.build(version)", "Build the navigation tree for a version from its declared structure.", "1.1"),
    ("client.assets.upload(file)", "Store an image or attachment and return a stable content address.", "1.3"),
    ("client.redirects.apply(rules)", "Apply redirect rules for pages that moved, preserving inbound links.", "1.4"),
]

RELEASES = [
    ("1.4", "2026-09-18", ["Redirect rules can now be previewed before they are applied.", "Search results show which version matched."]),
    ("1.3", "2026-07-02", ["Feedback votes include an optional comment.", "Attachment uploads return content addresses."]),
    ("1.2", "2026-05-14", ["Ranked search gained phrase matching and typo tolerance.", "Snapshot diffs list edited sections."]),
    ("1.1", "2026-03-09", ["Navigation trees are generated per version.", "Published pages keep their original slugs."]),
]

ARTICLE_TITLES = [
    ("The last mile of the delivery app", "Why couriers still call each other instead of using the app they were given.", "Cities", "Ada Okonjo", 14, "September 2026"),
    ("A library that lent tools, then trust", "How a small tool library became the busiest room on its street.", "Communities", "Mireille Fontaine", 11, "September 2026"),
    ("What a power cut teaches about uptime", "Three engineers on the difference between a dashboard and an emergency.", "Infrastructure", "Tomas Reiner", 18, "August 2026"),
    ("The quiet economics of repairing phones", "Inside a repair shop that has outlived four phone generations.", "Work", "Jo Calder", 9, "August 2026"),
    ("Nobody reads the terms, so rewrite them", "A plain-language experiment with 40,000 words of legal text.", "Policy", "Sana Iqbal", 12, "July 2026"),
    ("The town that mapped its own bus routes", "Residents built the timetable the operator would not publish.", "Cities", "Ada Okonjo", 16, "July 2026"),
]

BOOKS = [
    ("The Cartographer's Ledger", "Imogen Vale", "Fiction", 14.00, 4, "A mapmaker records the roads that no longer exist, and one that should not."),
    ("Salt Roads of the North", "Peter Aldridge", "Travel", 18.50, 5, "Four hundred miles of coastline, walked slowly and reported honestly."),
    ("A Quiet Kind of Evidence", "Rosa Lindqvist", "Mystery", 12.99, 4, "A coroner's clerk notices a pattern nobody asked her to look for."),
    ("Bread, Salt, Patience", "Nadia Haddad", "Cooking", 26.00, 5, "Ninety recipes built on three ingredients and a long afternoon."),
    ("Small Rooms, Good Light", "Ellis Moreau", "Design", 32.00, 4, "Twelve homes that prove square metres are not the point."),
    ("The Lighthouse Keeper's Almanac", "Callum Reeve", "History", 21.00, 3, "A century of weather, ships and stubbornness, kept in one logbook."),
    ("Everything We Told the River", "June Park", "Fiction", 15.50, 5, "Three siblings, one flooded valley and the letters they never sent."),
    ("Field Notes on Walking", "Marta Ibarra", "Travel", 13.50, 4, "Essays on moving at three miles an hour."),
    ("The Understudy's Alibi", "Dominic Shaw", "Mystery", 11.99, 4, "Opening night, a missing lead and a stage manager who saw everything."),
]

FEATURE_COPY = {
    DOCUMENTATION: [
        ("Search that respects versions", "Results are scoped to the version the reader is on, so a v1 answer never appears on a v2 page."),
        ("Publish from the pipeline", "Merge a change and the page rebuilds, with the diff attached to the release note."),
        ("An index you can trust", "Every search hit points at a section that still exists, and stale anchors are redirected."),
        ("Writing that stays readable", "Structure first: headings, short paragraphs and examples that run."),
    ],
    ECOMMERCE: [
        ("A shortlist, not an aisle", "Nine titles on the shelf at a time, each one read by somebody here."),
        ("Notes, not marketing copy", "Every book carries a hand-written line about who should read it."),
        ("Wrapped and posted by us", "Orders leave the shop the same day, in paper and card."),
        ("Returns without a form", "Tell us it was not for you and post it back within thirty days."),
    ],
    EDITORIAL: [
        ("Reported, not aggregated", "Every story starts with a phone call to somebody who was there."),
        ("Published when ready", "No daily quota: a piece goes out when the reporting holds."),
        ("Corrections in the open", "Changes are dated and explained at the foot of the story."),
        ("Reader-funded", "Subscriptions pay for reporting time, not advertising impressions."),
    ],
    MARKETING: [
        ("Grants that arrive quickly", "A short application, a decision in three weeks, money in the bank in five."),
        ("Local knowledge first", "Programmes are designed with the people already doing the work."),
        ("Money plus time", "Staff hours and introductions come with every grant."),
        ("Reported plainly", "What worked, what did not and what it cost, published every quarter."),
    ],
}

STEPS = {
    DOCUMENTATION: [
        ("Import what you have", "Point the importer at a repository or a folder of Markdown and keep your headings."),
        ("Choose a version", "Each release gets a snapshot readers can cite, with redirects for pages that move."),
        ("Publish and watch", "Search analytics show which pages answer a question and which pages almost do."),
    ],
    ECOMMERCE: [
        ("Pick a shelf", "Browse by mood or by category; every title has a note from the shop."),
        ("Order in two clicks", "No account required. Add to the bag and check out as a guest."),
        ("Read, then tell us", "A postcard arrives with every order. Send it back with what you thought."),
    ],
    EDITORIAL: [
        ("Read the week's story", "One long piece, published when the reporting is finished."),
        ("Follow a thread", "Tags collect everything written about a subject, oldest first."),
        ("Subscribe directly", "A membership pays for reporting time, not for advertising."),
    ],
    MARKETING: [
        ("Read the criteria", "Programmes, amounts and deadlines are published in full, in plain language."),
        ("Apply in one sitting", "Eight questions, no attachments, a named person to call."),
        ("Report back simply", "A one-page update each quarter, with receipts summarised."),
    ],
}

QUOTES = {
    DOCUMENTATION: [
        ("We deleted four thousand pages of stale setup instructions in the first month.", "Platform lead, a payments company"),
        ("The version scoping is the first thing that stopped our support queue growing.", "Support engineer, a developer tools team"),
    ],
    ECOMMERCE: [
        ("I ordered on a Tuesday and it arrived with a note about the ending. Correct note.", "A regular customer"),
        ("The shortlist is the whole point. I stop browsing and start reading.", "A reader in Leeds"),
    ],
    EDITORIAL: [
        ("The only place I have read a correction that made the story better.", "A subscriber since issue one"),
        ("Slow, and worth waiting for.", "A reader in Nairobi"),
    ],
    MARKETING: [
        ("The application took an afternoon. The decision took three weeks, as promised.", "A grantee, youth music project"),
        ("They funded the boring part — the coordinator's hours — and that is why it worked.", "A partner organisation"),
    ],
}

FAQ = {
    DOCUMENTATION: [
        ("Can readers stay on an older version?", "Yes. Every published version keeps its own URL space and its own navigation, and pages that moved redirect."),
        ("Do we have to host the search index?", "No. The index is built at publish time and served from the same place as the pages."),
        ("What happens to anchors when a heading changes?", "The old anchor redirects to the section that replaced it, or to the page if there is no replacement."),
    ],
    ECOMMERCE: [
        ("How long does delivery take?", "Two to four working days in the country, five to nine elsewhere. Everything is posted by the shop."),
        ("Can I return a book?", "Yes, within thirty days, no form required. Tell us it was not for you and post it back."),
        ("Do you take orders by phone?", "Yes, during shop hours. The number is on the contact page."),
    ],
    EDITORIAL: [
        ("How often is a story published?", "When it is ready. Usually weekly, occasionally twice in a month."),
        ("Can I republish an article?", "Short extracts with a link, yes. Whole pieces, ask first."),
        ("How are corrections handled?", "Dated and explained at the foot of the story, never silently edited."),
    ],
    MARKETING: [
        ("Who can apply?", "Any constituted group working in the region with an annual income under £250,000."),
        ("What do you not fund?", "Capital building work, retrospective costs and anything with a political campaign purpose."),
        ("How long is a decision?", "Three weeks from the closing date, with a named contact throughout."),
    ],
}

PAGE_INTRO = {
    DOCUMENTATION: {
        "guides": ("Guides", "Task-shaped walkthroughs, written for the version you are on."),
        "reference": ("Reference", "Every call, its arguments and the version it appeared in."),
        "changelog": ("Changelog", "What changed, when, and what to do about it."),
        "home": ("Documentation home", "The fastest route from a question to a page that answers it."),
    },
    ECOMMERCE: {
        "catalogue": ("The shelves", "Nine titles at a time, each chosen by somebody who read it."),
        "about": ("About the shop", "Two readers, one room, a very long list."),
        "contact": ("Contact", "Questions about an order, a title or a recommendation."),
        "home": ("Home", "A shortlist of books worth the shelf space."),
    },
    EDITORIAL: {
        "articles": ("Stories", "Reported pieces, published when the reporting holds."),
        "about": ("About", "Who writes this, and who pays for it."),
        "contact": ("Contact", "Tips, corrections and letters."),
        "home": ("Home", "Slow reporting on fast-moving systems."),
    },
    MARKETING: {
        "programmes": ("Programmes", "What we fund, who it is for and how to apply."),
        "about": ("About", "Why the foundation exists and how it decides."),
        "contact": ("Contact", "Talk to a person about a programme or an application."),
        "home": ("Home", "Practical help, delivered close to home."),
    },
}

# ------------------------------------------------- organisation focus and themes
# An organisation website can be about very different things. The new site still
# needs one coherent subject, so the focus is *inferred from the reference's own
# navigation, page titles and section headings* and recorded with its evidence.
# Both themes below are written from scratch for an invented brand.
FOCUS_TERMS = {
    "technology": (
        "privacy", "product", "security", "browser", "internet", "web", "software",
        "develop", "doc", "api", "platform", "data", "engineer", "code",
    ),
    "community": (
        "community", "job", "career", "foundation", "educat", "event", "member",
        "donat", "local", "volunteer", "grant", "people",
    ),
}

MARKETING_THEMES = {
    "community": {
        "label": "community grants",
        "audience": "neighbourhood groups and the coordinators who run them",
        "hero_headline": "Money, time and introductions for the people already doing the work.",
        "hero_body": "{brand} funds neighbourhood projects with small grants, staff hours and the kind of introduction that saves a year.",
        "hero_highlights": ("Decisions in three weeks", "No attachments", "A named contact"),
        "stats": (("£1.4m", "granted since 2019"), ("86", "projects funded"), ("3", "weeks to a decision"), ("4", "staff who answer the phone")),
        "features_title": "What we fund",
        "features_intro": "Four things the money is for.",
        "features": FEATURE_COPY[MARKETING],
        "steps_title": "How a grant works",
        "steps": STEPS[MARKETING],
        "questions": FAQ[MARKETING],
        "quotes": QUOTES[MARKETING],
        "programmes_title": "Programmes open now",
        "programmes_intro": "Each one has a person attached to it.",
        "about_title": "Why a small foundation, on purpose",
        "about_body": "{brand} was set up with an endowment and a suspicion of process. We keep the paperwork short so the money moves while the project still needs it.",
        "about_bullets": (
            "Grants between £500 and £25,000.",
            "A decision in three weeks, with a named contact.",
            "Quarterly reporting on one page.",
            "Everything we fund is published, including what did not work.",
        ),
        "aside_title": "Where the money goes",
        "aside_body": "Local advice services, youth music, food projects and the coordinator hours that hold them together.",
        "about_stats": (("2019", "first grants made"), ("86", "projects funded"), ("£1.4m", "granted"), ("0", "consultants employed")),
        "cta_home": ("Applying should not cost a weekend", "Eight questions, plain language, a decision in three weeks.", "Start an application"),
        "cta_programmes": ("Talk to a person before you apply", "Ten minutes on the phone saves most applicants an afternoon.", "Arrange a call"),
        "subjects": ("A programme", "An application", "Something else"),
        "page_nav": "Programmes",
        "page_title": ("Programmes", "What we fund, who it is for and how to apply."),
        "contact_title": ("Contact", "Talk to a person about a programme or an application."),
    },
    "technology": {
        "label": "public-interest technology",
        "audience": "maintainers, researchers and small teams building for the public web",
        "hero_headline": "The web is a commons. We fund the people who treat it like one.",
        "hero_body": "{brand} pays for maintenance, privacy engineering and the unglamorous standards work that keeps public-interest software alive.",
        "hero_highlights": ("Maintenance is fundable", "No claim on your code", "Six weeks to a decision"),
        "stats": (("£2.1m", "committed since 2021"), ("38", "projects backed"), ("61", "maintainer months funded"), ("6", "weeks to a decision")),
        "features_title": "Where the money goes",
        "features_intro": "Four kinds of work that rarely find a budget line.",
        "features": (
            ("Maintenance nobody funds", "Retainers for the maintainer who answers the issue tracker at midnight, so the project survives its own success."),
            ("Privacy as a default", "Threat models, data-flow reviews and the slow work of removing a tracker without breaking the product."),
            ("Open standards that ship", "Editing time, travel and engineering hours for people who write the specification and then implement it."),
            ("Tools for public institutions", "Small, boring, reliable software for libraries, clinics and local authorities that cannot buy enterprise licences."),
        ),
        "steps_title": "How funding works",
        "steps": (
            ("Read the brief", "Two pages: what we fund, what we do not, and the size of a typical grant."),
            ("Send a proposal", "Six questions and a budget. A person replies within a week, with questions rather than a score."),
            ("Work in the open", "A short update every quarter. Code stays yours; we publish what the money paid for."),
        ),
        "questions": (
            ("Do you take equity or intellectual property?", "No. Grants are grants. Your code, your licence and your project stay yours."),
            ("Can you fund maintenance only?", "Yes, and that is deliberate. A retainer for an existing maintainer is often the most useful grant we make."),
            ("Who decides?", "Three trustees and one part-time programme lead, all of whom have shipped software. Decisions are minuted and published."),
        ),
        "quotes": (
            ("They funded the unglamorous part: six months of a maintainer's time. The project is still here because of it.", "A grantee, a calendar project"),
            ("The proposal took an hour. The questions were technical, which was a relief.", "A grantee, a privacy tool"),
        ),
        "programmes_title": "Funds open now",
        "programmes_intro": "Each fund names the work, the amount and the person who reads the proposal.",
        "about_title": "Why a small funder, on purpose",
        "about_body": "{brand} exists because the useful layer of the web is maintained by a handful of people on short contracts. We pay those contracts, keep the decisions public and refuse to own what we fund.",
        "about_bullets": (
            "Grants between £5,000 and £60,000.",
            "Maintenance retainers funded for six to twelve months.",
            "No equity, no IP assignment, no board seat.",
            "Every grant and every declined proposal is summarised in the annual report.",
        ),
        "aside_title": "What we do not fund",
        "aside_body": "Growth marketing, closed-source licensing work and anything that needs a permanent sales team to survive.",
        "about_stats": (("2021", "first grants made"), ("38", "projects backed"), ("£2.1m", "committed"), ("0", "equity taken")),
        "cta_home": ("A proposal should take an hour", "Six questions, a budget and a named person who reads it.", "Read the funding brief"),
        "cta_programmes": ("Ask before you write", "A short call is enough to know whether your work fits the fund.", "Arrange a call"),
        "subjects": ("A fund", "A proposal", "Something else"),
        "page_nav": "Funding",
        "page_title": ("Funding", "The funds open now, what they pay for and how to apply."),
        "contact_title": ("Contact", "Questions about a fund, a budget or an application in progress."),
    },
}


def marketing_focus(reference):
    """Infer what an organisation site is about, from its own observed vocabulary."""
    reference = reference or {}
    vocabulary = []
    for item in (reference.get("navigation") or {}).get("items") or []:
        vocabulary.append(str(item.get("label") or ""))
    for page in reference.get("pages") or []:
        vocabulary.append(str(page.get("title") or ""))
        for section in page.get("sections") or []:
            vocabulary.append(str(section.get("heading") or ""))
    blob = " ".join(vocabulary).lower()
    scores, matched = {}, {}
    for name, terms in FOCUS_TERMS.items():
        hits = [term for term in terms if term in blob]
        scores[name] = len(hits)
        matched[name] = hits[:5]
    ranked = sorted(scores, key=lambda name: (-scores[name], name))
    value = ranked[0] if scores[ranked[0]] else "community"
    runner = ranked[1] if len(ranked) > 1 else ""
    confidence = 0.2
    if scores[value]:
        confidence = 0.75 if scores[value] >= 2 * (scores.get(runner, 0) + 1) else 0.55
    evidence = [
        f"{scores[name]} vocabulary match(es) for {name}: {matched[name]}"
        for name in ranked
        if scores[name]
    ]
    if not evidence:
        evidence = ["no focus vocabulary matched, so the community theme is the safe default"]
    return {
        "value": value,
        "basis": "inferred" if scores[value] else "unknown",
        "confidence": confidence,
        "evidence": evidence,
        "scores": scores,
        "note": "inferred from navigation labels, page titles and section headings; the reference never states its own subject",
    }


# Original essays for the editorial site. Authors and dates are invented sample
# metadata; every sentence below was written for this demonstration, not sampled from
# the reference or any other publication.
EDITORIAL_ARTICLES = [
    {
        "slug": "last-mile-delivery-app",
        "title": "The last mile of the delivery app",
        "dek": "Couriers still call each other instead of using the app they were given. Three dispatchers explain why the gap is the interesting part.",
        "author": "Ada Okonjo", "date": "September 2026", "minutes": 14, "tag": "Cities",
        "blocks": [
            {"type": "p", "text": "At half past six the depot is already loud. Riders queue for batteries, dispatchers pin paper maps to a board, and a phone rings on a desk that has no computer on it. The app that coordinates all of this is open on four screens, and none of the four people in the room trusts it completely."},
            {"type": "p", "text": "The official route planner is good at the middle of the problem: it knows how long a street takes and how many drops fit in a bag. It is bad at the edges, where a building has two entrances, a customer does not answer, or a road is closed for a market that was not on any calendar. So couriers built a second system: a group chat, a shared list of doors that need a code, and a habit of calling the person who was there last week."},
            {"type": "h2", "text": "The work the software leaves out"},
            {"type": "p", "text": "Every delivery platform sells speed. The people doing the delivery sell something else: judgement about which minute to save and which to spend. A dispatcher with eleven years in the job can look at a screen and tell you which order will fail. The screen cannot, because the reason is not in the data yet."},
            {"type": "quote", "text": "The app tells me where the parcel is. It does not tell me who is going to open the door.", "attribution": "a dispatch supervisor"},
            {"type": "p", "text": "That is not an argument against software. It is an argument about where to put the seams. When a system is designed around the middle of the job, the edges become invisible labour, performed by people who are already busy and who rarely get to write the requirements."},
            {"type": "h2", "text": "What would a better handover look like"},
            {"type": "p", "text": "Three things came up in every depot we visited. A place to write down what the map cannot hold, a way to hand that knowledge to the next shift without a phone call, and a route planner that admits when it is guessing. None of those is technically difficult. All of them require the people who built the app to spend a week in the room."},
            {"type": "list", "items": ["Record the exceptions, not just the completed drops.", "Make the handover a first-class screen, not a chat thread.", "Show confidence on an estimate, and let a dispatcher overrule it in one tap."]},
            {"type": "p", "text": "The useful question is not whether the last mile can be automated. It is who gets to describe the mile in the first place. Right now the answer is the people with the spreadsheet, and the people at the door are left to improvise."},
        ],
    },
    {
        "slug": "library-that-lent-tools",
        "title": "A library that lent tools, then trust",
        "dek": "How a shelf of drills and ladders became the busiest room on its street, and what it learned about deposits.",
        "author": "Mireille Fontaine", "date": "September 2026", "minutes": 11, "tag": "Communities",
        "blocks": [
            {"type": "p", "text": "The library started with twenty-one objects, a borrowed cabinet and a rule that nobody had to explain their project. A year later it holds four hundred things, from tile cutters to cake tins, and the waiting list for a ladder is longer than the one for the meeting room."},
            {"type": "p", "text": "What surprised the volunteers was not the demand for tools. It was the demand for advice. People arrived to borrow a drill and stayed to ask how to hang a shelf on a wall they did not understand. The library had accidentally become a place where a skilled neighbour could be found on a Saturday morning."},
            {"type": "h2", "text": "The deposit problem"},
            {"type": "p", "text": "Most tool libraries charge a deposit and lose members at the counter. This one tried something cheaper: a short induction, a signed note, and a rule that a first late return costs a conversation rather than a fee. Returns went up. Theft did not."},
            {"type": "quote", "text": "We stopped designing for the person who might steal a saw and started designing for the person who has never used one.", "attribution": "a founding volunteer"},
            {"type": "p", "text": "The lesson travels beyond tools. Institutions that lend trust tend to get it back, and the paperwork required to prevent a rare bad outcome often costs more than the outcome itself."},
            {"type": "list", "items": ["Publish the catalogue in the same place people queue.", "Train one volunteer to answer questions, not just to scan barcodes.", "Measure returns and repeat visits, not just loans."]},
            {"type": "p", "text": "The library now runs a repair evening once a month. The most borrowed item is still a ladder. The second most borrowed is a person who knows how to use it."},
        ],
    },
    {
        "slug": "power-cut-and-uptime",
        "title": "What a power cut teaches about uptime",
        "dek": "Three engineers on the difference between a dashboard that is green and a service that is actually working.",
        "author": "Tomas Reiner", "date": "August 2026", "minutes": 18, "tag": "Infrastructure",
        "blocks": [
            {"type": "p", "text": "The outage lasted nine minutes. The dashboard stayed green for seven of them. By the time an alert fired, the support queue had already received forty messages, and the on-call engineer was learning about the problem from a customer rather than from a graph."},
            {"type": "p", "text": "This is the oldest failure mode in operations: measuring the machine instead of the task. A server can be healthy while the checkout is broken, because the thing the customer needs crosses four services and two third parties that no single dashboard owns."},
            {"type": "h2", "text": "Synthetic checks are a conversation"},
            {"type": "p", "text": "The team that fixed this did not buy a new observability product. It wrote five synthetic journeys: search, add to basket, pay, receive a receipt, cancel. Each one runs every minute from outside the network and fails loudly if any step takes more than a threshold. The graphs still exist. They are no longer the first thing anyone looks at."},
            {"type": "quote", "text": "We were monitoring our servers. Our customers were monitoring their evening.", "attribution": "an on-call engineer"},
            {"type": "p", "text": "The second change was cheaper still. Every alert now names the journey it protects, the customer-visible symptom, and the runbook page. If an alert cannot be written that way, it is deleted. The pager got quieter and the service got more reliable, which is the trade most teams say they want and few actually make."},
            {"type": "list", "items": ["Test the journey, not the host.", "Make every alert name a customer-visible symptom.", "Delete alerts nobody can act on."]},
            {"type": "p", "text": "Nine minutes is not a triumph. But the next outage was caught in ninety seconds, by a check that failed before a single customer noticed. That is what uptime looks like from the outside."},
        ],
    },
    {
        "slug": "rewrite-the-terms",
        "title": "Nobody reads the terms, so rewrite them",
        "dek": "A plain-language experiment with forty thousand words of legal text, and the clauses that survived it.",
        "author": "Sana Iqbal", "date": "July 2026", "minutes": 12, "tag": "Policy",
        "blocks": [
            {"type": "p", "text": "The document was forty thousand words long and had been read, in full, by nobody. That is not a scandal; it is the normal condition of terms of service. The experiment was simple: rewrite it for a reader with no legal training, then ask a lawyer to find every obligation that had been lost."},
            {"type": "p", "text": "The first draft cut two thirds of the words and introduced three problems. It made promises the company could not keep, it removed a limitation it needed, and it turned a precise definition into a friendly one. Each of those is a good reason to keep a lawyer in the room."},
            {"type": "h2", "text": "What survived"},
            {"type": "p", "text": "The final version is eleven hundred words. It keeps the obligations, drops the ceremony, and adds a table that says what happens to your data in the four cases people actually ask about. The legal meaning is unchanged. The number of support tickets asking what the document means fell by half."},
            {"type": "quote", "text": "Plain language is not shorter language. It is language that tells the reader what happens next.", "attribution": "a policy editor"},
            {"type": "p", "text": "There is a limit to this work. Some clauses are complicated because the world is. But complexity is not the same as length, and most of the length was habit: definitions repeating definitions, paragraphs that existed to satisfy a template rather than a reader."},
            {"type": "list", "items": ["Start with the four questions support actually receives.", "Keep every obligation; cut the ceremony around it.", "Test comprehension with readers, not with word counts."]},
            {"type": "p", "text": "The document is still not fun. It is, for the first time, finishable. That is a modest goal, and it took six drafts and two lawyers to reach it."},
        ],
    },
]

EDITORIAL_TOPICS = [
    ("Cities", "cities", "Streets, services and the systems that run underneath them."),
    ("Communities", "communities", "The institutions people build when nobody else will."),
    ("Infrastructure", "infrastructure", "What keeps working, and what happens when it stops."),
]

def seed_of(value):
    """A stable integer seed from any string, used for deterministic variety."""
    digest = hashlib.sha256(str(value).encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


DOLL_BRANDS = [
    {
        "name": "Mallow & Thread",
        "tagline": "Small dolls, made to be kept.",
        "voice": "warm, tactile, unhurried",
        "description": "A small atelier making hand-finished dolls, mix-and-match wardrobes and gift-ready keepsake boxes.",
        "monogram": "M&T",
    },
    {
        "name": "Pip & Posy",
        "tagline": "A doll, a wardrobe, a little world.",
        "voice": "playful, considerate",
        "description": "A doll workshop for slow play: soft bodies, removable clothes and boxes designed to be opened again and again.",
        "monogram": "P&P",
    },
    {
        "name": "The Button House",
        "tagline": "Made by hand, kept for years.",
        "voice": "crafted, understated",
        "description": "Hand-finished dolls and a small wardrobe of linen, wool and reclaimed buttons, packed in reusable keepsake boxes.",
        "monogram": "BH",
    },
]


DOLL_PRODUCTS = [
    ("Mila in the Meadow", "Atelier Mallow", "Dolls", 68.0, 5, "A cotton doll with embroidered freckles and a removable meadow-print dress.", "doll"),
    ("Nori the Night Owl", "Atelier Mallow", "Dolls", 72.0, 5, "A soft companion in midnight blue, with a tiny felt owl tucked into her pocket.", "doll"),
    ("Poppy Patchwork", "The Button House", "Dolls", 64.0, 4, "Made from eleven reclaimed fabrics, so no two Poppies are quite the same.", "doll"),
    ("Sunday Pinafore", "Pip & Posy", "Wardrobe", 24.0, 5, "A crisp pinafore with mother-of-pearl buttons and a deep, useful pocket.", "dress"),
    ("Ribbon-Trim Cardigan", "Pip & Posy", "Wardrobe", 28.0, 4, "Fine-knit cardigan with a ribboned collar, made to layer over everything.", "dress"),
    ("Star-Print Pyjamas", "The Button House", "Wardrobe", 22.0, 5, "Two-piece pyjamas in brushed cotton, printed with a small hand-drawn constellation.", "dress"),
    ("The Keepsake Box", "Mallow & Thread", "Keepsake boxes", 34.0, 5, "A lidded box with a ribbon pull, sized for one doll and her whole wardrobe.", "box"),
    ("Little Treasures Case", "Mallow & Thread", "Keepsake boxes", 29.0, 4, "A compact case for the small things: shoes, letters, a spare bow.", "box"),
    ("Bow & Button Set", "The Button House", "Accessories", 16.0, 4, "Three linen bows and a tin of mismatched vintage buttons for doll-scale making.", "star"),
]


DOLL_COLLECTIONS = [
    ("Dolls", "dolls", "Three small characters, each with a name, a story and a wardrobe that fits."),
    ("Wardrobe", "wardrobe", "Removable clothes in cotton, linen and fine knit, made for changing your mind."),
    ("Keepsake boxes", "keepsake-boxes", "Lidded boxes and cases that keep a doll and her things together."),
]

DOLL_FAQ = [
    ("What are the dolls made from?", "Cotton and linen with a soft recycled filling. Faces are embroidered, not printed, so there is nothing hard to rub away."),
    ("Can the clothes come off?", "Yes. Every outfit is removable, with real openings and fastenings, so the wardrobe can be shared between dolls."),
    ("Is the box really reusable?", "It is. The lidded boxes are made to keep a doll and her clothes together after the wrapping paper is gone."),
    ("How long does delivery take?", "In-stock pieces leave the atelier in two working days. Made-to-order boxes take about a week."),
    ("What if the gift is not right?", "Return it within thirty days, unworn and in its box, and we will exchange it or refund it."),
]

DOLL_QUOTES = [
    ("The box arrived with the doll's name written on the card. My daughter has not put her down since.", "A gift buyer"),
    ("We bought one doll and two outfits, then came back for a second doll so they could share the wardrobe.", "A returning customer"),
    ("The stitching is the kind you notice when you turn the doll over. Nothing is hidden.", "A grandparent"),
]


def commerce_theme(reference):
    """The kind of things a storefront sells, read from its own routes and headings.

    This is product vocabulary, not a list of allowed shops: routes such as
    ``/products/dolls`` and a custom-box builder describe a doll atelier, while a
    bookstore reference keeps the book catalogue. Persian and English words are both
    read because the reference's navigation is in its own language.
    """
    reference = reference or {}
    parts = []
    for page in reference.get("pages") or []:
        parts.append(str(page.get("route") or ""))
        parts.append(str(page.get("title") or ""))
        for section in page.get("sections") or []:
            parts.append(str(section.get("heading") or ""))
    for item in ((reference.get("navigation") or {}).get("items") or []):
        parts.append(str(item.get("label") or ""))
        parts.append(str(item.get("target") or ""))
    blob = " ".join(parts).lower()
    doll_words = ("doll", "toy", "plush", "wardrobe", "dress", "clothes", "keepsake", "customize", "bax", "عروسک", "لباس", "باکس")
    return "dolls" if any(word in blob for word in doll_words) else "books"


def _slug(value):
    cleaned = "".join(character if character.isalnum() else "-" for character in str(value).lower())
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-") or "item"


def _product_item(entry, theme):
    name, maker, category, price, rating, blurb, motif = entry
    return {
        "id": f"{theme}-{_slug(name)}",
        "name": name,
        "author": maker,
        "maker": maker,
        "category": category,
        "price": price,
        "rating": rating,
        "blurb": blurb,
        "motif": motif,
        "route": f"/catalogue/{_slug(name)}/",
    }


def _product_detail_pages(products, currency, brand, theme):
    pages = []
    for item in products:
        related = [other for other in products if other["id"] != item["id"]][:3]
        pages.append(
            {
                "id": f"product-{_slug(item['name'])}",
                "route": item["route"],
                "nav": False,
                "nav_label": item["name"],
                "title": item["name"],
                "summary": item["blurb"],
                "sections": [
                    {
                        "kind": "product",
                        "product": item,
                        "currency": currency,
                        "details": [
                            "Hand-finished in small batches; each piece varies slightly.",
                            "Designed to be handled, dressed and played with.",
                            "Packed in a reusable box with a care card.",
                        ],
                        "related": related,
                    }
                ],
            }
        )
    return pages


def _collection_pages(products, collections, brand, currency):
    pages = []
    for label, slug, blurb in collections:
        items = [item for item in products if item["category"] == label]
        pages.append(
            {
                "id": f"collection-{slug}",
                "route": f"/collections/{slug}/",
                "nav": False,
                "nav_label": label,
                "title": label,
                "summary": blurb,
                "sections": [
                    {
                        "kind": "products",
                        "variant": "catalogue",
                        "title": "",
                        "intro": "",
                        "search_label": "Search this collection",
                        "filters": [],
                        "sort": True,
                        "cart": True,
                        "currency": currency,
                        "item_noun": "pieces",
                        "filter_all_label": "All",
                        "items": items,
                    },
                    _cta("Not sure where to start?", "Tell us who the doll is for and we will suggest a doll, an outfit and a box.", "Ask the atelier", "/contact/"),
                ],
            }
        )
    return pages


def brand_for(category, plan_id, reference=None):
    options = BRANDS.get(category) or BRANDS[MARKETING]
    if category == ECOMMERCE and commerce_theme(reference) == "dolls":
        return dict(DOLL_BRANDS[seed_of(f"{plan_id}:{category}") % len(DOLL_BRANDS)])
    return dict(options[seed_of(f"{plan_id}:{category}") % len(options)])


def rotated(items, seed, count=None):
    """``count`` items starting at a seeded offset: stable, varied across sites."""
    items = list(items)
    if not items:
        return []
    offset = seed % len(items)
    ordered = items[offset:] + items[:offset]
    return ordered[:count] if count else ordered


def _hero(brand, headline, body, primary, secondary=None, highlights=(), lookbook=()):
    return {
        "kind": "hero",
        "eyebrow": brand["tagline"],
        "headline": headline,
        "body": body,
        "primary": primary,
        "secondary": secondary,
        "highlights": list(highlights),
        "lookbook": [
            {"id": item["id"], "name": item["name"], "motif": item.get("motif", "book"), "route": item["route"]}
            for item in lookbook
        ],
    }


def _features(category, title, intro, seed, count=4):
    items = rotated(FEATURE_COPY[category], seed, count)
    return {
        "kind": "features",
        "title": title,
        "intro": intro,
        "items": [{"title": name, "body": body} for name, body in items],
    }


def _steps(category, title, seed):
    items = rotated(STEPS[category], seed)
    return {"kind": "steps", "title": title, "items": [{"title": name, "body": body} for name, body in items]}


def _faq(category, seed):
    items = rotated(FAQ[category], seed)
    return {"kind": "faq", "title": "Questions people actually ask", "items": [{"question": q, "answer": a} for q, a in items]}


def _quotes(category, seed):
    items = rotated(QUOTES[category], seed)
    return {
        "kind": "quotes",
        "title": "What people say",
        "disclaimer": "Sample content written for this demo site. Not real customer statements.",
        "items": [{"quote": quote, "attribution": who} for quote, who in items],
    }


def _cta(headline, body, label, route):
    return {"kind": "cta", "headline": headline, "body": body, "cta": {"label": label, "route": route}}


def _split(title, body, bullets, aside_title, aside_body):
    return {
        "kind": "split",
        "title": title,
        "body": body,
        "bullets": list(bullets),
        "aside": {"title": aside_title, "body": aside_body},
    }


def _stats(items):
    return {"kind": "stats", "items": [{"value": value, "label": label} for value, label in items]}


def _contact_form(category, brand, subjects=None):
    subject_labels = subjects or {
        DOCUMENTATION: ("Search question", "Version problem", "Content correction"),
        ECOMMERCE: ("An order", "A title", "A recommendation"),
        EDITORIAL: ("A tip", "A correction", "A letter"),
        MARKETING: ("A programme", "An application", "Something else"),
    }[category]
    return {
        "kind": "contact",
        "title": "Send a message",
        "body": "A person reads every message. We answer within two working days.",
        "subjects": list(subject_labels),
        "fields": [
            {"name": "name", "label": "Your name", "type": "text", "required": True},
            {"name": "email", "label": "Email address", "type": "email", "required": True},
            {"name": "message", "label": "Message", "type": "textarea", "required": True, "min_length": 20},
        ],
        "submit_label": "Send message",
        "note": "This form validates in the browser and keeps your message on the page. No server is connected.",
        "brand": brand["name"],
    }


def _newsletter(brand):
    return {
        "kind": "newsletter",
        "title": "One email, when there is something worth reading",
        "body": "No countdowns, no re-sends. Unsubscribe in one click.",
        "label": "Email address",
        "cta": "Subscribe",
        "note": "Demo only: the address is validated and kept in the page, not sent anywhere.",
    }


# ------------------------------------------------------------------ page content
def documentation_pages(brand, seed, reference):
    guides = rotated(GUIDE_TITLES, seed, 6)
    modules = rotated(MODULES, seed, 5)
    return [
        {
            "id": "home",
            "route": "/",
            "nav_label": "Overview",
            "title": f"{brand['name']}: {brand['tagline']}",
            "summary": brand["description"],
            "sections": [
                _hero(
                    brand,
                    "Answers that still match the version you are running.",
                    f"{brand['name']} keeps guides and reference material in one searchable place, published from the pipeline that ships the product.",
                    {"label": "Start the documentation", "route": "/docs/"},
                    {"label": "Read the reference", "route": "/docs/reference/client/"},
                    ("Versioned by default", "Copyable examples", "No hosted search to babysit"),
                ),
                _features(DOCUMENTATION, "Built for the person reading at 11pm", "Four decisions that shape every page.", seed),
                _stats((("6", "guides in this issue"), ("8", "reference entries"), ("2", "supported versions"), ("1", "search box"))),
                _cta("Start with the page everyone asks about", "Install the client, publish a first version, and keep your headings.", "Read the quickstart", "/docs/"),
            ],
        },
        {
            "id": "docs",
            "route": "/docs/",
            "nav_label": "Docs",
            "layout": "docs",
            "title": "Getting started",
            "summary": "Install the client and publish a first versioned page.",
            "sections": [
                {
                    "kind": "article",
                    "title": "Getting started",
                    "dek": "A working setup in three steps, with the commands we actually run.",
                    "tag": "Start here",
                    "blocks": [
                        {"type": "p", "text": "This guide takes a repository of Markdown and publishes it as a versioned documentation site. You need a Node runtime and a folder of pages; nothing else is assumed."},
                        {"type": "h2", "text": "Install the client"},
                        {"type": "p", "text": "The client is a single package. Pin the major version so a published site keeps building the way it did on the day it shipped."},
                        {"type": "code", "language": "shell", "caption": "terminal", "code": "npm install @example/docs-client@1\nnpx docs-client init ./handbook"},
                        {"type": "h2", "text": "Publish a first version"},
                        {"type": "p", "text": "Every publish creates an immutable snapshot. Readers can cite a version; pages that move keep a redirect."},
                        {"type": "code", "language": "javascript", "caption": "publish.mjs", "code": "import { publish } from \"@example/docs-client\";\n\nconst snapshot = await publish({\n  source: \"./handbook\",\n  version: \"1.0\",\n  redirects: true,\n});\n\nconsole.log(snapshot.url);"},
                        {"type": "p", "text": "The command prints the snapshot URL. Open it, check the navigation, then wire the same call into your release job."},
                    ],
                },
                {"kind": "code", "title": "Try it in a scratch folder", "language": "shell", "caption": "one command", "code": "npx docs-client preview ./handbook --port 4173", "note": "The preview server reads the same snapshot format the published site uses."},
                {"kind": "pager", "prev": {"label": "Overview", "route": "/"}, "next": {"label": "Search and indexing", "route": "/docs/guides/search/"}},
            ],
        },
        {
            "id": "guide-search",
            "route": "/docs/guides/search/",
            "nav_label": "Search",
            "layout": "docs",
            "title": "Search and indexing",
            "summary": "How a query reaches a ranked result, and how to keep stale anchors out of it.",
            "sections": [
                {
                    "kind": "article",
                    "title": "Search and indexing",
                    "dek": "The index is built at publish time, so a result can never point at a page that no longer exists.",
                    "tag": "Guide",
                    "blocks": [
                        {"type": "p", "text": "Search runs against a snapshot, not against the live working tree. That single decision removes the most common failure of documentation search: a result that lands on a heading somebody renamed yesterday."},
                        {"type": "h2", "text": "Run a query"},
                        {"type": "p", "text": "Pass the reader's version with the query. The client scopes results before ranking, so a v1 answer cannot appear on a v2 page."},
                        {"type": "code", "language": "javascript", "caption": "search.mjs", "code": "import { search } from \"@example/docs-client\";\n\nconst hits = await search({\n  query: \"redirect rules\",\n  version: \"1.4\",\n});\n\nfor (const hit of hits) {\n  console.log(hit.page, hit.section, hit.score);\n}"},
                        {"type": "h2", "text": "Keep anchors honest"},
                        {"type": "p", "text": "When a heading changes, the old anchor redirects to the section that replaced it. If there is no replacement, it redirects to the page. Anything else becomes a broken link in somebody's notes."},
                        {"type": "list", "items": ["Index sections, not only pages.", "Record the version with every hit.", "Redirect renamed anchors at publish time."]},
                    ],
                },
                {"kind": "pager", "prev": {"label": "Getting started", "route": "/docs/"}, "next": {"label": "Client reference", "route": "/docs/reference/client/"}},
            ],
        },
        {
            "id": "reference-client",
            "route": "/docs/reference/client/",
            "nav_label": "Client reference",
            "layout": "docs",
            "title": "Client reference",
            "summary": "Every call, its arguments and the version it appeared in.",
            "sections": [
                {
                    "kind": "modules",
                    "title": "Client library",
                    "intro": "Search the index by name or by what you are trying to do.",
                    "search_label": "Search the reference",
                    "items": [
                        {"name": name, "summary": summary, "since": version}
                        for name, summary, version in modules
                    ],
                },
                {"kind": "code", "title": "A complete publish call", "language": "javascript", "caption": "publish.mjs", "code": "await publish({\n  source: \"./handbook\",\n  version: \"1.4\",\n  redirects: true,\n  search: { sections: true },\n});"},
                {"kind": "pager", "prev": {"label": "Search and indexing", "route": "/docs/guides/search/"}, "next": {"label": "Changelog", "route": "/changelog/"}},
            ],
        },
        {
            "id": "changelog",
            "route": "/changelog/",
            "nav_label": "Changelog",
            "layout": "docs",
            "title": "Changelog",
            "summary": "What changed, when, and what to do about it.",
            "sections": [
                {
                    "kind": "releases",
                    "title": "Releases",
                    "items": [
                        {"version": version, "date": date, "notes": list(notes)}
                        for version, date, notes in RELEASES
                    ],
                },
                {"kind": "pager", "prev": {"label": "Client reference", "route": "/docs/reference/client/"}, "next": None},
            ],
        },
    ]


def _book_store_pages(brand, seed):
    books = rotated(BOOKS, seed, 9)
    categories = sorted({book[2] for book in books})
    products = [
        {
            "id": f"book-{index + 1}",
            "name": name,
            "author": author,
            "maker": author,
            "category": category,
            "price": price,
            "rating": rating,
            "blurb": blurb,
            "motif": "book",
            "route": f"/catalogue/{_slug(name)}/",
        }
        for index, (name, author, category, price, rating, blurb) in enumerate(books)
    ]
    featured = products[:3]
    pages = [
        {
            "id": "home",
            "route": "/",
            "nav_label": "Home",
            "title": f"{brand['name']} — {brand['tagline']}",
            "summary": brand["description"],
            "sections": [
                _hero(
                    brand,
                    "Nine books on the shelf. Each one read by us.",
                    f"{brand['name']} is a small bookshop with a deliberately short catalogue, hand-written notes and same-day posting from a room above the shop.",
                    {"label": "Browse the shelves", "route": "/catalogue/"},
                    {"label": "How the shop works", "route": "/about/"},
                    ("Short catalogue", "Hand-written notes", "Posted same day"),
                    featured,
                ),
                {
                    "kind": "products",
                    "variant": "featured",
                    "title": "On the counter this week",
                    "intro": "Three titles we keep pressing on people.",
                    "search_label": "",
                    "filters": [],
                    "sort": False,
                    "cart": False,
                    "currency": "£",
                    "items": featured,
                },
                _steps(ECOMMERCE, "How ordering works", seed + 1),
                _quotes(ECOMMERCE, seed + 2),
                _cta("Not sure what to read next?", "Tell us the last book you loved and we will send one suggestion, no list.", "Ask for a recommendation", "/contact/"),
            ],
        },
        {
            "id": "catalogue",
            "route": "/catalogue/",
            "nav_label": "Catalogue",
            "title": PAGE_INTRO[ECOMMERCE]["catalogue"][0],
            "summary": PAGE_INTRO[ECOMMERCE]["catalogue"][1],
            "sections": [
                {
                    "kind": "products",
                    "variant": "catalogue",
                    "title": "Browse the shelf",
                    "intro": "Search, filter by shelf or sort by price. The bag keeps your place.",
                    "search_label": "Search titles and authors",
                    "filters": categories,
                    "filter_label": "Shelf",
                    "sort": True,
                    "cart": True,
                    "currency": "£",
                    "item_noun": "titles",
                    "filter_all_label": "All shelves",
                    "items": products,
                },
                _faq(ECOMMERCE, seed + 3),
            ],
        },
        {
            "id": "about",
            "route": "/about/",
            "nav_label": "About",
            "title": PAGE_INTRO[ECOMMERCE]["about"][0],
            "summary": PAGE_INTRO[ECOMMERCE]["about"][1],
            "sections": [
                _split(
                    "A shop with a short shelf and a long memory",
                    f"{brand['name']} opened with forty titles and a rule: nothing goes on the shelf unless one of us has read it. That rule has kept the catalogue small and the notes honest.",
                    [
                        "Every title is read before it is listed.",
                        "Notes are written by the person who read it, and signed.",
                        "Orders are packed in paper and card, by us, the same day.",
                        "Returns take thirty days and no form.",
                    ],
                    "The shop today",
                    "One room, two readers, a kettle and a shelf that gets rearranged most weeks.",
                ),
                _stats([("9", "titles on the shelf"), ("2", "readers writing notes"), ("1", "room above the shop"), ("30", "days to return a book")]),
                _features(ECOMMERCE, "What we do differently", "Four habits that survive a busy week.", seed + 4),
                _cta("Come and see the shelf", "We are open Tuesday to Saturday, and we answer the phone during shop hours.", "Find us", "/contact/"),
            ],
        },
        {
            "id": "contact",
            "route": "/contact/",
            "nav_label": "Contact",
            "title": PAGE_INTRO[ECOMMERCE]["contact"][0],
            "summary": PAGE_INTRO[ECOMMERCE]["contact"][1],
            "sections": [
                _contact_form(ECOMMERCE, brand),
                _faq(ECOMMERCE, seed + 5),
            ],
        },
    ]
    pages.extend(_product_detail_pages(products, "£", brand, "book"))
    return pages


def _doll_store_pages(brand, seed):
    products = [_product_item(entry, "doll") for entry in rotated(DOLL_PRODUCTS, seed, 9)]
    categories = [label for label, _slug_value, _blurb in DOLL_COLLECTIONS]
    featured = products[:3]
    pages = [
        {
            "id": "home",
            "route": "/",
            "nav_label": "Home",
            "title": f"{brand['name']} — {brand['tagline']}",
            "summary": brand["description"],
            "sections": [
                _hero(
                    brand,
                    "A doll, a wardrobe, and a box to keep it all in.",
                    f"{brand['name']} makes small, hand-finished dolls and the things that go with them: removable clothes, tiny accessories and a keepsake box for the whole world.",
                    {"label": "Shop the collection", "route": "/catalogue/"},
                    {"label": "Meet the dolls", "route": "/collections/dolls/"},
                    ("Hand-finished", "Removable clothes", "Gift-ready boxes"),
                    featured,
                ),
                {
                    "kind": "collections",
                    "title": "Shop by part of the world",
                    "intro": "Start with a character, dress her, then give her somewhere to live.",
                    "items": [
                        {
                            "label": label,
                            "blurb": blurb,
                            "route": f"/collections/{slug}/",
                            "art": slug,
                        }
                        for label, slug, blurb in DOLL_COLLECTIONS
                    ],
                },
                {
                    "kind": "products",
                    "variant": "featured",
                    "title": "New from the atelier",
                    "intro": "Three pieces finished this week, each one slightly different.",
                    "search_label": "",
                    "filters": [],
                    "sort": False,
                    "cart": False,
                    "currency": "£",
                    "items": featured,
                },
                {
                    "kind": "steps",
                    "title": "How a box comes together",
                    "items": [
                        {"title": "Choose a doll", "body": "Pick a character, then read the small story that comes with her."},
                        {"title": "Dress her", "body": "Add a pinafore, a cardigan or pyjamas. Everything is removable and made to be changed."},
                        {"title": "Keep it together", "body": "Finish with a lidded box sized for the doll and her whole wardrobe."},
                    ],
                },
                {
                    "kind": "quotes",
                    "title": "Notes from people who opened a box",
                    "disclaimer": "Sample content written for this demo site. Not real customer statements.",
                    "items": [{"quote": quote, "attribution": who} for quote, who in rotated(DOLL_QUOTES, seed + 2, 2)],
                },
                _split(
                    "Made to be played with, not just displayed",
                    "Every doll is stitched in a small batch, with a soft body, embroidered face and clothes that are meant to come off. The box is part of the gift: sturdy enough to travel, plain enough to keep on a shelf.",
                    [
                        "Cotton and linen, with reclaimed buttons.",
                        "Clothes are removable and sold separately.",
                        "Each doll arrives with a care card and a name.",
                    ],
                    "From the workshop",
                    "Small batches, a long table and a shelf of boxes waiting to be filled.",
                ),
                _cta("Building a gift?", "Tell us the occasion and we will put a doll, an outfit and a box together.", "Ask the atelier", "/contact/"),
            ],
        },
        {
            "id": "catalogue",
            "route": "/catalogue/",
            "nav_label": "Shop",
            "title": "The whole collection",
            "summary": "Dolls, wardrobe pieces and keepsake boxes, all made in small batches.",
            "sections": [
                {
                    "kind": "products",
                    "variant": "catalogue",
                    "title": "Everything in the atelier",
                    "intro": "Search the collection, narrow it to one part of the world, or sort by price.",
                    "search_label": "Search dolls, clothes and boxes",
                    "filters": categories,
                    "filter_label": "Collection",
                    "sort": True,
                    "cart": True,
                    "currency": "£",
                    "item_noun": "pieces",
                    "filter_all_label": "All",
                    "items": products,
                },
                {
                    "kind": "faq",
                    "title": "Questions people actually ask",
                    "items": [{"question": question, "answer": answer} for question, answer in DOLL_FAQ],
                },
            ],
        },
        *_collection_pages(products, DOLL_COLLECTIONS, brand, "£"),
        *_product_detail_pages(products, "£", brand, "doll"),
        {
            "id": "about",
            "route": "/about/",
            "nav_label": "Atelier",
            "title": "A small workshop for small worlds",
            "summary": f"{brand['name']} is a two-person atelier making dolls and the things that go with them.",
            "sections": [
                _split(
                    "One table, two makers, a lot of small buttons",
                    f"{brand['name']} began with a doll made for a niece and a box made because the doll needed somewhere to live. The collection is still built the same way: one doll, one outfit, one box at a time, with the seams on the inside and the name written on the card.",
                    [
                        "Dolls are stitched and stuffed by hand.",
                        "Clothes are designed to be taken on and off.",
                        "Boxes are made to be kept, not thrown away.",
                        "Small batches, restocked when they are ready.",
                    ],
                    "In the atelier",
                    "Bolts of cotton, a drawer of reclaimed buttons and a shelf of half-finished boxes.",
                ),
                _stats([("3", "doll characters"), ("9", "pieces in the collection"), ("2", "makers at the table"), ("30", "days to change your mind")]),
                _features(ECOMMERCE, "What we care about", "Four things that decide how a piece is made.", seed + 4),
                _cta("Come and see the collection", "Questions about a doll, a size or a gift? Write to the atelier and a maker will answer.", "Contact the atelier", "/contact/"),
            ],
        },
        {
            "id": "contact",
            "route": "/contact/",
            "nav_label": "Contact",
            "title": "Write to the atelier",
            "summary": "Ask about a doll, a gift box or an order; a maker replies within two working days.",
            "sections": [
                _contact_form(ECOMMERCE, brand, subjects=("A doll", "A gift box", "An order")),
                {
                    "kind": "faq",
                    "title": "Before you write",
                    "items": [{"question": question, "answer": answer} for question, answer in DOLL_FAQ[:4]],
                },
            ],
        },
    ]
    return pages


def ecommerce_pages(brand, seed, reference=None):
    if commerce_theme(reference) == "dolls":
        return _doll_store_pages(brand, seed)
    return _book_store_pages(brand, seed)


def editorial_pages(brand, seed):
    articles = list(EDITORIAL_ARTICLES)

    def listing_item(article):
        return {
            "id": article["slug"],
            "title": article["title"],
            "summary": article["dek"],
            "tag": article["tag"],
            "meta": f'{article["author"]} · {article["date"]} · {article["minutes"]} min read',
            "route": f'/stories/{article["slug"]}/',
        }

    items = [listing_item(article) for article in articles]
    tags = sorted({article["tag"] for article in articles})
    pages = [
        {
            "id": "home",
            "route": "/",
            "nav_label": "Latest",
            "title": f"{brand['name']} — {brand['tagline']}",
            "summary": brand["description"],
            "sections": [
                _hero(
                    brand,
                    "Reporting on the systems people actually live inside.",
                    f"{brand['name']} publishes long-form reporting about the ordinary infrastructure of daily life: the depot, the library, the power grid and the terms nobody reads.",
                    {"label": "Read the latest", "route": "/stories/"},
                    {"label": "Browse by topic", "route": "/topics/"},
                    ("One story at a time", "Reported, not aggregated", "Published when ready"),
                ),
                {
                    "kind": "articles",
                    "variant": "featured",
                    "title": "This week",
                    "intro": "One lead story and two more we are reading.",
                    "search_label": "",
                    "filters": [],
                    "items": items[1:4],
                    "featured": items[0],
                    "cta": {"label": "Open the story", "route": items[0]["route"]},
                },
                _newsletter(brand),
            ],
        },
        {
            "id": "stories",
            "route": "/stories/",
            "nav_label": "Stories",
            "layout": "editorial",
            "title": "All stories",
            "summary": "Reported pieces, published when the reporting holds.",
            "sections": [
                {
                    "kind": "articles",
                    "variant": "archive",
                    "title": "The archive",
                    "intro": "Search by subject, author or phrase, or narrow to one topic.",
                    "search_label": "Search stories",
                    "filters": tags,
                    "filter_label": "Topic",
                    "items": items,
                },
            ],
        },
        {
            "id": "topics",
            "route": "/topics/",
            "nav_label": "Topics",
            "layout": "editorial",
            "title": "Topics",
            "summary": "The subjects this publication keeps returning to.",
            "sections": [
                {
                    "kind": "topics",
                    "title": "Browse by subject",
                    "intro": "Each topic collects the reporting filed under it.",
                    "items": [
                        {
                            "label": label,
                            "blurb": blurb,
                            "route": f"/topics/{slug}/",
                            "count": len([entry for entry in items if entry["tag"] == label]),
                        }
                        for label, slug, blurb in EDITORIAL_TOPICS
                    ],
                },
            ],
        },
        {
            "id": "about",
            "route": "/about/",
            "nav_label": "About",
            "layout": "editorial",
            "title": "About",
            "summary": "Who writes this, and who pays for it.",
            "sections": [
                _split(
                    "A small publication with a long attention span",
                    f"{brand['name']} pays writers for reporting time, not for volume. There is no daily quota and no sponsored section; a story goes out when the reporting holds.",
                    ["Every piece is reported by a named writer.", "Corrections are dated and explained, never silent.", "Readers fund the reporting through subscriptions.", "No story is written to satisfy an advertiser."],
                    "How it is funded",
                    "Subscriptions and single-issue sales. No programmatic advertising, no sponsored posts.",
                ),
                _stats((("4", "stories this issue"), ("3", "topics"), ("2", "editors"), ("0", "sponsored posts"))),
                _newsletter(brand),
            ],
        },
    ]

    for article in articles:
        related = [entry for entry in items if entry["tag"] == article["tag"] and entry["id"] != article["slug"]][:2]
        if len(related) < 2:
            related = [entry for entry in items if entry["id"] != article["slug"]][:2]
        pages.append(
            {
                "id": f'article-{article["slug"]}',
                "route": f'/stories/{article["slug"]}/',
                "nav_label": article["tag"],
                "layout": "editorial",
                "title": article["title"],
                "summary": article["dek"],
                "sections": [
                    {
                        "kind": "article",
                        "title": article["title"],
                        "dek": article["dek"],
                        "author": article["author"],
                        "published": article["date"],
                        "reading_time": f'{article["minutes"]} min read',
                        "tag": article["tag"],
                        "sample_note": "Sample essay, author and date written for this demonstration site. Not real reporting.",
                        "blocks": article["blocks"],
                        "related": [{"title": entry["title"], "route": entry["route"], "tag": entry["tag"]} for entry in related],
                    },
                    {
                        "kind": "pager",
                        "prev": {"label": "All stories", "route": "/stories/"},
                        "next": {"label": related[0]["title"], "route": related[0]["route"]} if related else None,
                    },
                ],
            }
        )
    for label, slug, blurb in EDITORIAL_TOPICS:
        selected = [entry for entry in items if entry["tag"] == label]
        if not selected:
            continue
        pages.append(
            {
                "id": f"topic-{slug}",
                "route": f"/topics/{slug}/",
                "nav_label": label,
                "layout": "editorial",
                "title": label,
                "summary": blurb,
                "sections": [
                    {
                        "kind": "articles",
                        "variant": "topic",
                        "title": f"Filed under {label}",
                        "intro": blurb,
                        "search_label": "",
                        "filters": [],
                        "items": selected,
                    },
                    _cta("Read the latest issue", "New reporting every week, no daily quota.", "Browse all stories", "/stories/"),
                ],
            }
        )
    return pages


def marketing_pages(brand, seed, reference=None):
    focus = marketing_focus(reference)
    theme = MARKETING_THEMES[focus["value"]]
    features = {
        "kind": "features",
        "title": theme["features_title"],
        "intro": theme["features_intro"],
        "items": [{"title": name, "body": body} for name, body in theme["features"]],
    }
    steps = {
        "kind": "steps",
        "title": theme["steps_title"],
        "items": [{"title": name, "body": body} for name, body in theme["steps"]],
    }
    questions = {
        "kind": "faq",
        "title": "Questions people actually ask",
        "items": [{"question": question, "answer": answer} for question, answer in theme["questions"]],
    }
    quotes = {
        "kind": "quotes",
        "title": "What people say",
        "disclaimer": "Sample content written for this demo site. Not real customer statements.",
        "items": [{"quote": quote, "attribution": who} for quote, who in theme["quotes"]],
    }
    contact = _contact_form(MARKETING, brand)
    contact["subjects"] = list(theme["subjects"])
    return [
        {
            "id": "home",
            "route": "/",
            "nav_label": "Home",
            "title": f"{brand['name']} — {brand['tagline']}",
            "summary": brand["description"],
            "sections": [
                _hero(
                    brand,
                    theme["hero_headline"],
                    theme["hero_body"].format(brand=brand["name"]),
                    {"label": f"See the {theme['page_nav'].lower()}", "route": "/programmes/"},
                    {"label": "Read the criteria", "route": "/about/"},
                    theme["hero_highlights"],
                ),
                _stats(theme["stats"]),
                features,
                quotes,
                _cta(theme["cta_home"][0], theme["cta_home"][1], theme["cta_home"][2], "/programmes/"),
            ],
        },
        {
            "id": "programmes",
            "route": "/programmes/",
            "nav_label": theme["page_nav"],
            "title": theme["page_title"][0],
            "summary": theme["page_title"][1],
            "sections": [
                steps,
                {
                    "kind": "features",
                    "title": theme["programmes_title"],
                    "intro": theme["programmes_intro"],
                    "items": [{"title": name, "body": body} for name, body in theme["features"]],
                },
                questions,
                _cta(theme["cta_programmes"][0], theme["cta_programmes"][1], theme["cta_programmes"][2], "/contact/"),
            ],
        },
        {
            "id": "about",
            "route": "/about/",
            "nav_label": "About",
            "title": PAGE_INTRO[MARKETING]["about"][0],
            "summary": PAGE_INTRO[MARKETING]["about"][1],
            "sections": [
                _split(
                    theme["about_title"],
                    theme["about_body"].format(brand=brand["name"]),
                    list(theme["about_bullets"]),
                    theme["aside_title"],
                    theme["aside_body"],
                ),
                _stats(theme["about_stats"]),
                questions,
            ],
        },
        {
            "id": "contact",
            "route": "/contact/",
            "nav_label": "Contact",
            "title": theme["contact_title"][0],
            "summary": theme["contact_title"][1],
            "sections": [
                contact,
                _newsletter(brand),
            ],
        },
    ]


BUILDERS = {
    DOCUMENTATION: documentation_pages,
    ECOMMERCE: ecommerce_pages,
    EDITORIAL: editorial_pages,
    MARKETING: marketing_pages,
}


def pages_for(category, brand, seed, reference=None):
    builder = BUILDERS.get(category, marketing_pages)
    if category in (DOCUMENTATION, MARKETING, ECOMMERCE):
        return builder(brand, seed, reference or {})
    return builder(brand, seed)
