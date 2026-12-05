"""The signal catalogue: the only place where detection vocabulary lives.

Phase B1 of website reconstruction. A *signal* is one stated, testable rule that
can be matched against evidence the plan already carries. Nothing in this module
reads a page, calls a model or knows about architecture: it is data plus a
matcher, so a reader can see exactly why a capability was detected.

Two rules shape the catalogue:

* Weights are deliberately small integers. A capability is never decided by one
  heavy signal, because the whole point of the layer is that a button is not a
  backend. ``classify.evaluate`` refuses to call anything strongly inferred from
  a single signal *group*, whatever its weight.
* Every signal names its ``group``. Two matches in one group count once. That is
  what stops a catalogue page with forty "Add to basket" buttons from looking
  like forty independent facts.

Signals match one *channel* of the plan (routes, headings, control labels, ...),
never the rendered page. The channel a match came from becomes the evidence
reference, so an ``OBSERVED`` finding always points at a real DOM selection or
page the inspection recorded.
"""

import re

from site_spec import hypotheses

SIGNAL_VERSION = "1.0"

# Channels are the plan fields a signal may read. They map onto the evidence
# kinds the inspection already produces (selector / form / link / page), so no
# new evidence vocabulary is introduced.
CHANNELS = (
    "route",       # page routes
    "title",       # page and project titles
    "purpose",     # structural page purpose (inferred by site_spec)
    "heading",     # section headings
    "navigation",  # primary/footer navigation labels
    "interaction",  # interaction candidate labels (buttons, aria-expanded, ...)
    "form",        # form submit labels and actions
    "control",     # form control labels, names and types
    "collection",  # list/table shapes (structural detector, not regex)
)

# Structural detectors are named here and implemented in ``capabilities``. They
# are registered in the catalogue so the registry remains the single source of
# truth for "what can be detected".
STRUCTURAL_DETECTORS = (
    "uniform_listing",
    "detail_route_family",
    "date_controls",
    "email_control",
    "search_form",
    "priced_label",
)

SIGNALS = {
    # ---------------------------------------------------------------- commerce
    # An *action* only: a verb plus a basket. The bare noun "سبد خرید" (Persian
    # for "shopping cart") is deliberately absent -- it names a destination, not
    # an action, and is matched by S_CART_DESTINATION instead.
    "S_ADD_TO_CART": {
        "channels": ("interaction", "form", "control", "navigation"),
        "pattern": r"add to (?:basket|cart|bag)|in den warenkorb|ajouter au panier|افزودن به سبد|اضافه کردن به سبد",
        "weight": 4,
        "group": "commerce_affordance",
        "description": "a control whose label adds an item to a basket",
    },
    # A *destination*: opening an existing basket. This is a different product
    # fact from adding an item and must never be promoted to cap.add_to_cart.
    "S_CART_DESTINATION": {
        "channels": ("interaction", "navigation", "control"),
        "pattern": (
            r"view (?:cart|basket|bag)\b|\bshopping (?:cart|basket|bag)\b"
            r"|^(?:cart|basket|bag)$|مشاهده سبد|سبد خرید"
        ),
        # An add action also contains the word "basket"; it belongs to
        # S_ADD_TO_CART only, so one label never satisfies both capabilities.
        "exclude": r"افزودن|اضافه کردن|add to|in den warenkorb|ajouter au panier",
        "weight": 2,
        "group": "cart_destination",
        "description": "a link or control that opens an existing basket",
    },
    # Product *selection* (choosing which item), distinct from both cart actions.
    "S_PRODUCT_SELECT": {
        "channels": ("interaction", "navigation"),
        "pattern": (
            r"\bselect (?:product|item|option|variant|this)\b"
            r"|\bchoose (?:product|item|option)\b|^select$|انتخاب محصول|انتخاب"
        ),
        "weight": 2,
        "group": "product_selection",
        "description": "a control that chooses which product to look at",
    },
    "S_COMMERCE_CTA": {
        "channels": ("interaction", "navigation", "control", "form"),
        # No bare "خرید": a single word for "buy" appears in editorial links
        # ("خرید بلیت") and inside add-to-cart labels, so it cannot be an
        # independent entry signal.
        "pattern": r"buy now|shop now|start shopping|بریم برای خرید|خرید کنید|همین حالا خرید",
        "weight": 3,
        "group": "commerce_intent",
        "description": "a call to action that invites a purchase journey",
    },
    "S_PRICE": {
        "detector": "priced_label",
        "channels": ("interaction", "form", "heading", "title"),
        "weight": 3,
        "group": "pricing",
        "description": "a price or currency amount printed beside an item control",
    },
    "S_PRODUCT_ROUTE": {
        "channels": ("route",),
        "pattern": r"^/(?:products?|shop|store|collections?|catalogue|catalog)(?:/|$)",
        "weight": 3,
        "group": "catalogue_routes",
        "description": "a route that names a catalogue section",
    },
    "S_PRODUCT_DETAIL_FAMILY": {
        "detector": "detail_route_family",
        "channels": ("route",),
        "weight": 3,
        # A family is a different observation from a route that merely names a
        # catalogue: the two are independent groups on purpose.
        "group": "catalogue_family",
        "description": "two or more sibling routes nested under one plural prefix",
    },
    # ------------------------------------------------------------------ search
    "S_SEARCH_CONTROL": {
        "channels": ("control", "form", "interaction"),
        "pattern": r"\bsearch\b|quick search|جستجو|جست‌وجو",
        "weight": 3,
        "group": "search",
        "description": "a search field, search submit or search-labelled control",
    },
    "S_SEARCH_FORM": {
        "detector": "search_form",
        "channels": ("form",),
        "weight": 3,
        "group": "search",
        "description": "a form whose action path is a search endpoint",
    },
    "S_FILTER": {
        "channels": ("interaction", "control", "navigation"),
        "pattern": r"\bfilter\b|refine|فیلتر",
        "weight": 2,
        "group": "facets",
        "description": "a filter or refinement control",
    },
    "S_SORT": {
        "channels": ("interaction", "control", "form"),
        "pattern": r"\bsort\b|order by|مرتب",
        "weight": 2,
        "group": "facets",
        "description": "a sort control",
    },
    "S_PAGINATION": {
        "channels": ("interaction", "navigation"),
        "pattern": r"^(?:‹|›|»|«|next|previous|next page|previous page|بعدی|قبلی)$",
        "weight": 1,
        "group": "paging",
        "description": "a pager control",
    },
    # ----------------------------------------------------------------- booking
    "S_BOOKING_CTA": {
        "channels": ("interaction", "form", "control", "navigation"),
        "pattern": r"check availability|availability|book now|reserve|book a|رزرو|موجودی|رزرو کنید",
        "weight": 4,
        "group": "booking_affordance",
        "description": "a control that asks about availability or starts a reservation",
    },
    "S_DATE_CONTROLS": {
        "detector": "date_controls",
        "channels": ("control", "form"),
        "weight": 4,
        "group": "booking_affordance",
        "description": "two or more date/time controls inside one form",
    },
    # -------------------------------------------------------------------- auth
    "S_AUTH": {
        "channels": ("interaction", "navigation", "control", "form"),
        "pattern": r"\bsign in\b|\blog ?in\b|my account|register|create account|ورود|ثبت‌نام",
        "weight": 3,
        "group": "auth",
        "description": "a control that opens an authenticated area",
    },
    # -------------------------------------------------------- content authoring
    "S_AUTHORING": {
        "channels": ("interaction", "control", "form", "navigation"),
        # One authoring rule for the whole project; see site_spec.hypotheses.
        "pattern": hypotheses.AUTHORING_PATTERN,
        "weight": 4,
        "group": "authoring",
        "description": "a control that writes or removes published content",
    },
    "S_USER_WRITE": {
        "channels": ("interaction", "form", "control"),
        "pattern": r"post comment|write a review|submit review|leave a reply|نظر خود را",
        "weight": 4,
        "group": "user_writes",
        "description": "a control that submits visitor-authored content",
    },
    # ------------------------------------------------------- ordinary web forms
    "S_NEWSLETTER": {
        "channels": ("interaction", "form", "control", "navigation"),
        "pattern": r"newsletter|subscribe|خبرنامه|عضویت",
        "weight": 3,
        "group": "newsletter",
        "description": "a newsletter or subscription affordance",
    },
    "S_EMAIL_CONTROL": {
        "detector": "email_control",
        "channels": ("control",),
        "weight": 2,
        "group": "email_capture",
        "description": "an email-typed control",
    },
    "S_CONTACT": {
        "channels": ("interaction", "form", "navigation", "heading"),
        "pattern": r"\bcontact\b|تماس",
        "weight": 2,
        "group": "contact",
        "description": "a contact affordance",
    },
    # ------------------------------------------------------- listing structure
    "S_LISTING_PURPOSE": {
        "channels": ("purpose",),
        "pattern": r"listing",
        "weight": 2,
        "group": "listing_shape",
        "description": "a page the specification classified as a listing",
    },
    "S_UNIFORM_LISTING": {
        "detector": "uniform_listing",
        "channels": ("collection",),
        "weight": 3,
        "group": "listing_shape",
        "description": "a long list of similar items on one page",
    },
    # ------------------------------------------------------ editorial counterweight
    "S_DATED_ROUTES": {
        "channels": ("route",),
        "pattern": r"^/\d{4}/\d{1,2}(?:/|$)",
        "weight": 3,
        "group": "editorial_routes",
        "description": "article routes published under a dated path",
    },
    "S_DOC_ROUTES": {
        "channels": ("route",),
        "pattern": r"^/[^/]+/(?:tutorial|docs?|reference|guide|guides|manual|changelog)(?:/|$)",
        "weight": 2,
        "group": "documentation_routes",
        "description": "a route inside a documentation tree",
    },
}

# Capabilities are built from signals plus structural thresholds. ``kind`` says
# what a detection means: an ``affordance`` is something seen on the page, a
# ``behaviour`` is what an affordance would need on a server (never observed),
# and ``requirement`` is a product decision that only an approved assumption can
# authorise.
CAPABILITY_SIGNALS = {
    "cap.browse_listing": ("S_LISTING_PURPOSE", "S_UNIFORM_LISTING"),
    "cap.search": ("S_SEARCH_CONTROL", "S_SEARCH_FORM"),
    "cap.filtering": ("S_FILTER",),
    "cap.sorting": ("S_SORT",),
    "cap.pagination": ("S_PAGINATION",),
    "cap.add_to_cart": ("S_ADD_TO_CART",),
    "cap.cart_navigation": ("S_CART_DESTINATION",),
    "cap.product_selection": ("S_PRODUCT_SELECT",),
    "cap.commerce_entry": ("S_COMMERCE_CTA", "S_PRICE"),
    "cap.catalog_routes": ("S_PRODUCT_ROUTE", "S_PRODUCT_DETAIL_FAMILY"),
    "cap.availability_query": ("S_BOOKING_CTA", "S_DATE_CONTROLS"),
    "cap.account_authentication": ("S_AUTH",),
    "cap.cms_authoring": ("S_AUTHORING",),
    "cap.user_content_write": ("S_USER_WRITE",),
    "cap.newsletter_signup": ("S_NEWSLETTER", "S_EMAIL_CONTROL"),
    "cap.contact_form": ("S_CONTACT",),
}

CAPABILITY_KIND = {
    "cap.browse_listing": "affordance",
    "cap.search": "affordance",
    "cap.filtering": "affordance",
    "cap.sorting": "affordance",
    "cap.pagination": "affordance",
    "cap.add_to_cart": "affordance",
    "cap.cart_navigation": "affordance",
    "cap.product_selection": "affordance",
    "cap.commerce_entry": "affordance",
    "cap.catalog_routes": "affordance",
    "cap.availability_query": "affordance",
    "cap.account_authentication": "affordance",
    "cap.cms_authoring": "affordance",
    "cap.user_content_write": "affordance",
    "cap.newsletter_signup": "affordance",
    "cap.contact_form": "affordance",
    # Behaviour: what the affordance would need in order to work.
    "cap.cart_state": "behaviour",
    "cap.persistent_cart": "requirement",
    "cap.order_creation": "requirement",
    "cap.payment_processing": "requirement",
    "cap.shipping_integration": "requirement",
    "cap.inventory_management": "requirement",
    "cap.availability_rules": "behaviour",
    "cap.reservation_persistence": "requirement",
    "cap.account_persistence": "requirement",
    "cap.cms_persistence": "requirement",
    "cap.user_content_persistence": "requirement",
    "cap.newsletter_delivery": "requirement",
    "cap.form_submission": "behaviour",
}

CAPABILITY_LABELS = {
    "cap.browse_listing": "browse a listing",
    "cap.search": "search",
    "cap.filtering": "filter results",
    "cap.sorting": "sort results",
    "cap.pagination": "page through results",
    "cap.add_to_cart": "add an item to a basket",
    "cap.cart_navigation": "open the existing basket",
    "cap.product_selection": "choose a product",
    "cap.commerce_entry": "start a purchase journey",
    "cap.catalog_routes": "reach catalogue routes",
    "cap.availability_query": "ask about availability",
    "cap.account_authentication": "sign in",
    "cap.cms_authoring": "author content",
    "cap.user_content_write": "submit visitor content",
    "cap.newsletter_signup": "subscribe to a newsletter",
    "cap.contact_form": "send a contact message",
    "cap.cart_state": "keep a basket between visits",
    "cap.persistent_cart": "a persistent cart",
    "cap.order_creation": "record an order",
    "cap.payment_processing": "process a payment",
    "cap.shipping_integration": "arrange shipping",
    "cap.inventory_management": "manage stock",
    "cap.availability_rules": "apply availability rules",
    "cap.reservation_persistence": "record a reservation",
    "cap.account_persistence": "store per-account data",
    "cap.cms_persistence": "store authored content",
    "cap.user_content_persistence": "store visitor content",
    "cap.newsletter_delivery": "deliver a newsletter",
    "cap.form_submission": "submit a form",
}

# Requirements implied by a described product. An approved assumption must name
# the exact capabilities it permits; nothing here is approved by default.
COMMERCE_REQUIREMENTS = ("cap.persistent_cart", "cap.order_creation")
BOOKING_REQUIREMENTS = ("cap.reservation_persistence",)
ACCOUNT_REQUIREMENTS = ("cap.account_persistence",)
CMS_REQUIREMENTS = ("cap.cms_persistence",)
USER_CONTENT_REQUIREMENTS = ("cap.user_content_persistence",)

# Capabilities that a basket approval must never drag in. They are listed in
# every decision so a reader can see they were considered and excluded.
COMMERCE_OUT_OF_SCOPE = ("cap.payment_processing", "cap.shipping_integration")

# The strict capability -> resource mapping. A backend resource may only exist
# because an approved capability *owns* it; ``permitted_resources`` on an
# assumption is a narrowing statement and never a source of new tables.
# ``cap.inventory_management`` owns the write entities an authoring form was
# observed on, which is why its tuple is empty here.
CAPABILITY_RESOURCES = {
    "cap.persistent_cart": ("order", "order_line"),
    "cap.order_creation": ("order", "order_line"),
    "cap.reservation_persistence": ("reservation",),
    "cap.payment_processing": ("payment",),
    "cap.shipping_integration": ("shipment",),
    "cap.account_persistence": ("account",),
    "cap.cms_persistence": ("content_entry",),
    "cap.user_content_persistence": ("comment",),
    "cap.newsletter_delivery": ("subscriber",),
    "cap.form_submission": ("form_submission",),
    "cap.inventory_management": (),
}

# Words an approval must contain before it may name a capability. This is the
# cross-check between what the owner wrote and what the approval grants: a
# sentence about a cart cannot authorise payments, because "payment" is absent
# from the sentence and the scope.
CAPABILITY_TOPICS = {
    "cap.browse_listing": ("listing", "catalogue", "catalog", "products", "فهرست"),
    "cap.search": ("search", "جستجو", "جست‌وجو"),
    "cap.filtering": ("filter", "فیلتر"),
    "cap.sorting": ("sort", "مرتب"),
    "cap.pagination": ("page", "pagination", "صفحه"),
    "cap.add_to_cart": ("cart", "basket", "سبد"),
    "cap.cart_navigation": ("cart", "basket", "سبد"),
    "cap.product_selection": ("select", "product", "انتخاب", "محصول"),
    "cap.commerce_entry": ("shop", "store", "commerce", "checkout", "خرید", "فروشگاه"),
    "cap.catalog_routes": ("catalogue", "catalog", "products", "routes", "دسته"),
    "cap.availability_query": ("availability", "book", "reservation", "رزرو", "موجودی"),
    "cap.account_authentication": ("account", "sign in", "login", "حساب", "ورود"),
    "cap.cms_authoring": ("content", "author", "publish", "محتوا"),
    "cap.user_content_write": ("comment", "review", "visitor", "نظر"),
    "cap.newsletter_signup": ("newsletter", "subscribe", "خبرنامه"),
    "cap.contact_form": ("contact", "تماس"),
    "cap.cart_state": ("cart", "basket", "سبد"),
    "cap.persistent_cart": ("cart", "basket", "سبد"),
    "cap.order_creation": ("order", "checkout", "cart", "سفارش", "سبد"),
    "cap.payment_processing": ("payment", "card", "پرداخت"),
    "cap.shipping_integration": ("shipping", "delivery", "ارسال"),
    "cap.inventory_management": ("stock", "inventory", "product", "موجودی", "کالا"),
    "cap.availability_rules": ("availability", "rules", "موجودی"),
    "cap.reservation_persistence": ("reservation", "booking", "book", "رزرو"),
    "cap.account_persistence": ("account", "login", "customer", "حساب"),
    "cap.cms_persistence": ("content", "publish", "محتوا"),
    "cap.user_content_persistence": ("comment", "review", "نظر"),
    "cap.newsletter_delivery": ("newsletter", "email", "خبرنامه"),
    "cap.form_submission": ("form", "contact", "submit", "فرم"),
}

# Signal groups that rest on the same observation. ``catalogue_routes`` and
# ``catalogue_family`` are both derived from the route list, so they count as
# ONE group when independence is required.
# Groups read from the same observation; defined once in site_spec.hypotheses so
# the entity builder and this catalogue cannot disagree about independence.
GROUP_FAMILIES = hypotheses.GROUP_FAMILIES

_PRICE_PATTERN = re.compile(
    r"(?:£|\$|€|¥|﷼|تومان|ريال|ریال|\b(?:usd|eur|gbp|irr)\b)\s?\d"
    r"|\d[\d.,٬٬\u066b]*\s?(?:£|\$|€|تومان|ریال)",
    re.IGNORECASE,
)


def pattern_of(signal_id):
    """The compiled pattern for a text signal, or ``None`` for a detector."""
    spec = SIGNALS.get(signal_id) or {}
    pattern = spec.get("pattern")
    return re.compile(pattern, re.IGNORECASE) if pattern else None


def price_pattern():
    """The price recogniser, exposed so tests can pin it."""
    return _PRICE_PATTERN


def group_family(group):
    """The independence family a signal group belongs to (itself by default)."""
    return GROUP_FAMILIES.get(group, group)


def resources_for(capability_id):
    """The resources a capability owns, or ``()`` when it owns none."""
    return tuple(CAPABILITY_RESOURCES.get(capability_id, ()))


def signal_ids():
    return tuple(sorted(SIGNALS))


def capability_ids():
    return tuple(sorted(CAPABILITY_KIND))
