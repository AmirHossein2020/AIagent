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


def seed_of(value):
    """A stable integer seed from any string, used for deterministic variety."""
    digest = hashlib.sha256(str(value).encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


def brand_for(category, plan_id):
    options = BRANDS.get(category) or BRANDS[MARKETING]
    return dict(options[seed_of(f"{plan_id}:{category}") % len(options)])


def rotated(items, seed, count=None):
    """``count`` items starting at a seeded offset: stable, varied across sites."""
    items = list(items)
    if not items:
        return []
    offset = seed % len(items)
    ordered = items[offset:] + items[:offset]
    return ordered[:count] if count else ordered


def _hero(brand, headline, body, primary, secondary=None, highlights=()):
    return {
        "kind": "hero",
        "eyebrow": brand["tagline"],
        "headline": headline,
        "body": body,
        "primary": primary,
        "secondary": secondary,
        "highlights": list(highlights),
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


def _contact_form(category, brand):
    subject_labels = {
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
    modules = rotated(MODULES, seed, 8)
    releases = list(RELEASES)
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
                    f"{brand['name']} keeps guides, reference and release notes in one place, published from your pipeline and searchable in a way that respects how your product actually changes.",
                    {"label": "Open the guides", "route": "/guides/"},
                    {"label": "See the reference", "route": "/reference/"},
                    ("Versioned by default", "Runs on your stack", "No hosted search to babysit"),
                ),
                _features(DOCUMENTATION, "Built for the person reading at 11pm", "Four decisions that shape every page.", seed),
                _steps(DOCUMENTATION, "From repository to readable site", seed + 1),
                _quotes(DOCUMENTATION, seed + 2),
                _cta("Start with the page everyone asks about", "Import your existing docs, keep your headings, and publish a first version today.", "Read the quickstart", "/guides/"),
            ],
        },
        {
            "id": "guides",
            "route": "/guides/",
            "nav_label": "Guides",
            "title": PAGE_INTRO[DOCUMENTATION]["guides"][0],
            "summary": PAGE_INTRO[DOCUMENTATION]["guides"][1],
            "sections": [
                {
                    "kind": "articles",
                    "variant": "guide",
                    "title": "Task-shaped guides",
                    "intro": "Filter by level or search by what you are trying to do.",
                    "search_label": "Search guides",
                    "filters": sorted({item[2] for item in guides}),
                    "filter_label": "Topic",
                    "items": [
                        {
                            "id": f"guide-{index + 1}",
                            "title": title,
                            "summary": summary,
                            "tag": topic,
                            "meta": f"{level} · {minutes} min read",
                        }
                        for index, (title, summary, topic, level, minutes) in enumerate(guides)
                    ],
                },
                _cta("Stuck on something nobody wrote down?", "Send the question. If it takes more than a paragraph, it becomes a guide.", "Ask the team", "/contact/"),
            ],
        },
        {
            "id": "reference",
            "route": "/reference/",
            "nav_label": "Reference",
            "title": PAGE_INTRO[DOCUMENTATION]["reference"][0],
            "summary": PAGE_INTRO[DOCUMENTATION]["reference"][1],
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
                _faq(DOCUMENTATION, seed + 3),
            ],
        },
        {
            "id": "changelog",
            "route": "/changelog/",
            "nav_label": "Changelog",
            "title": PAGE_INTRO[DOCUMENTATION]["changelog"][0],
            "summary": PAGE_INTRO[DOCUMENTATION]["changelog"][1],
            "sections": [
                {
                    "kind": "releases",
                    "title": "Releases",
                    "items": [
                        {"version": version, "date": date, "notes": list(notes)}
                        for version, date, notes in releases
                    ],
                },
                _newsletter(brand),
            ],
        },
    ]


def ecommerce_pages(brand, seed):
    books = rotated(BOOKS, seed, 9)
    categories = sorted({book[2] for book in books})
    products = [
        {
            "id": f"book-{index + 1}",
            "name": name,
            "author": author,
            "category": category,
            "price": price,
            "rating": rating,
            "blurb": blurb,
        }
        for index, (name, author, category, price, rating, blurb) in enumerate(books)
    ]
    featured = products[:3]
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
                    "Nine books on the shelf. Each one read by us.",
                    f"{brand['name']} is a small bookshop with a deliberately short catalogue, hand-written notes and same-day posting from a room above the shop.",
                    {"label": "Browse the shelves", "route": "/catalogue/"},
                    {"label": "How the shop works", "route": "/about/"},
                    ("Short catalogue", "Hand-written notes", "Posted same day"),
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
                    "title": "The shelves",
                    "intro": "Search, filter by shelf or sort by price. The bag keeps your place.",
                    "search_label": "Search titles and authors",
                    "filters": categories,
                    "filter_label": "Shelf",
                    "sort": True,
                    "cart": True,
                    "currency": "£",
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


def editorial_pages(brand, seed):
    articles = rotated(ARTICLE_TITLES, seed, 6)
    tags = sorted({article[2] for article in articles})
    return [
        {
            "id": "home",
            "route": "/",
            "nav_label": "Latest",
            "title": f"{brand['name']} — {brand['tagline']}",
            "summary": brand["description"],
            "sections": [
                _hero(
                    brand,
                    "The story behind the system you use every day.",
                    f"{brand['name']} publishes one reported piece at a time: the people, the decisions and the cost of getting it wrong.",
                    {"label": "Read the latest", "route": "/stories/"},
                    {"label": "How we are funded", "route": "/about/"},
                    ("One story at a time", "Corrections in the open", "Reader-funded"),
                ),
                {
                    "kind": "articles",
                    "variant": "featured",
                    "title": "Latest story",
                    "intro": articles[0][1],
                    "cta": {"label": "All stories", "route": "/stories/"},
                    "featured": {
                        "id": "article-1",
                        "title": articles[0][0],
                        "summary": articles[0][1],
                        "tag": articles[0][2],
                        "meta": f"{articles[0][3]} · {articles[0][4]} min read · {articles[0][5]}",
                    },
                    "items": [],
                },
                {
                    "kind": "articles",
                    "variant": "list",
                    "title": "From the archive",
                    "intro": "Filter by subject or search the archive.",
                    "search_label": "Search stories",
                    "filters": tags,
                    "filter_label": "Subject",
                    "items": [
                        {
                            "id": f"article-{index + 1}",
                            "title": title,
                            "summary": summary,
                            "tag": tag,
                            "meta": f"{author} · {minutes} min read · {date}",
                        }
                        for index, (title, summary, tag, author, minutes, date) in enumerate(articles[1:])
                    ],
                },
                _newsletter(brand),
                _cta("Tips and corrections wanted", "If you were in the room, tell us what we got wrong.", "Write to the editors", "/contact/"),
            ],
        },
        {
            "id": "stories",
            "route": "/stories/",
            "nav_label": "Stories",
            "title": PAGE_INTRO[EDITORIAL]["articles"][0],
            "summary": PAGE_INTRO[EDITORIAL]["articles"][1],
            "sections": [
                {
                    "kind": "articles",
                    "variant": "list",
                    "title": "All stories",
                    "intro": "Every published piece, newest first.",
                    "search_label": "Search stories",
                    "filters": tags,
                    "filter_label": "Subject",
                    "items": [
                        {
                            "id": f"article-{index + 1}",
                            "title": title,
                            "summary": summary,
                            "tag": tag,
                            "meta": f"{author} · {minutes} min read · {date}",
                        }
                        for index, (title, summary, tag, author, minutes, date) in enumerate(articles)
                    ],
                },
            ],
        },
        {
            "id": "about",
            "route": "/about/",
            "nav_label": "About",
            "title": PAGE_INTRO[EDITORIAL]["about"][0],
            "summary": PAGE_INTRO[EDITORIAL]["about"][1],
            "sections": [
                _split(
                    "Who writes this",
                    f"{brand['name']} is written by a small group of reporters and edited by one person. We publish when a story is ready, which is usually weekly.",
                    [
                        "Reporting time is paid for by memberships, not advertising.",
                        "Every correction is dated and explained at the foot of the story.",
                        "Freelancers are paid on acceptance, not on publication.",
                    ],
                    "Independence",
                    "No sponsored stories, no brand partnerships and no tracking scripts on this site.",
                ),
                _stats([("6", "stories this year"), ("1", "editor"), ("2", "days to answer a tip"), ("0", "advertisers")]),
                _features(EDITORIAL, "How we work", "Four rules the magazine is built on.", seed + 1),
            ],
        },
        {
            "id": "contact",
            "route": "/contact/",
            "nav_label": "Contact",
            "title": PAGE_INTRO[EDITORIAL]["contact"][0],
            "summary": PAGE_INTRO[EDITORIAL]["contact"][1],
            "sections": [
                _contact_form(EDITORIAL, brand),
                _faq(EDITORIAL, seed + 2),
            ],
        },
    ]


def marketing_pages(brand, seed):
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
                    "Money, time and introductions for the people already doing the work.",
                    f"{brand['name']} funds neighbourhood projects with small grants, staff hours and the kind of introduction that saves a year.",
                    {"label": "See the programmes", "route": "/programmes/"},
                    {"label": "Read the criteria", "route": "/about/"},
                    ("Decisions in three weeks", "No attachments", "A named contact"),
                ),
                _stats([("£1.4m", "granted since 2019"), ("86", "projects funded"), ("3", "weeks to a decision"), ("4", "staff who answer the phone")]),
                _features(MARKETING, "What we fund", "Four things the money is for.", seed),
                _quotes(MARKETING, seed + 1),
                _cta("Applying should not cost a weekend", "Eight questions, plain language, a decision in three weeks.", "Start an application", "/programmes/"),
            ],
        },
        {
            "id": "programmes",
            "route": "/programmes/",
            "nav_label": "Programmes",
            "title": PAGE_INTRO[MARKETING]["programmes"][0],
            "summary": PAGE_INTRO[MARKETING]["programmes"][1],
            "sections": [
                _steps(MARKETING, "How a grant works", seed + 2),
                _features(MARKETING, "Programmes open now", "Each one has a person attached to it.", seed + 3),
                _faq(MARKETING, seed + 4),
                _cta("Talk to a person before you apply", "Ten minutes on the phone saves most applicants an afternoon.", "Arrange a call", "/contact/"),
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
                    "Why a small foundation, on purpose",
                    f"{brand['name']} was set up with an endowment and a suspicion of process. We keep the paperwork short so the money moves while the project still needs it.",
                    [
                        "Grants between £500 and £25,000.",
                        "A decision in three weeks, with a named contact.",
                        "Quarterly reporting on one page.",
                        "Everything we fund is published, including what did not work.",
                    ],
                    "Where the money goes",
                    "Local advice services, youth music, food projects and the coordinator hours that hold them together.",
                ),
                _stats([("2019", "first grants made"), ("86", "projects funded"), ("£1.4m", "granted"), ("0", "consultants employed")]),
                _faq(MARKETING, seed + 5),
            ],
        },
        {
            "id": "contact",
            "route": "/contact/",
            "nav_label": "Contact",
            "title": PAGE_INTRO[MARKETING]["contact"][0],
            "summary": PAGE_INTRO[MARKETING]["contact"][1],
            "sections": [
                _contact_form(MARKETING, brand),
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
    if category == DOCUMENTATION:
        return builder(brand, seed, reference or {})
    return builder(brand, seed)
