// Generated from a generation brief by website-inspired/1.0.
// The brand, the design tokens and the copy are original to this site; the brief
// records which reference observations inspired them (see website_brief.json).
export const SITE = {
  "adapter": "website-inspired/1.0",
  "briefVersion": "website-inspired/1.0",
  "briefId": "8879c73b00ea45f4",
  "category": "ecommerce",
  "categoryLabel": "storefront",
  "language": "en",
  "brand": {
    "name": "Foxglove Books",
    "tagline": "Find the next book you will press on a friend.",
    "description": "A neighbourhood bookshop with a tight catalogue and hand-written notes on every title.",
    "monogram": "FB",
    "voice": "warm, opinionated"
  },
  "design": {
    "palette": {
      "ink": "#1a233b",
      "muted": "#666d7c",
      "surface": "#f5f7fb",
      "raised": "#fafbfd",
      "sunken": "#e8ecf7",
      "accent": "#4060c9",
      "accent_text": "#4060c9",
      "accent_soft": "rgba(64, 96, 201, 0.12)",
      "on_accent": "#ffffff",
      "border": "rgba(87, 94, 113, 0.28)",
      "success": "#157347",
      "danger": "#a02828",
      "warning": "#8c5c0a"
    },
    "radii": {
      "sm": "4px",
      "md": "10px",
      "lg": "17px",
      "pill": "999px"
    },
    "typography": {
      "body": "Inter, \"Segoe UI\", system-ui, -apple-system, Helvetica, Arial, sans-serif",
      "display": "Inter, \"Segoe UI\", system-ui, -apple-system, Helvetica, Arial, sans-serif",
      "sizes": {
        "xs": "11px",
        "sm": "12.8px",
        "md": "16px",
        "lg": "20px",
        "xl": "25px",
        "2xl": "31.2px",
        "3xl": "39.1px"
      }
    },
    "space": {
      "xs": "4px",
      "sm": "8px",
      "md": "16px",
      "lg": "24px",
      "xl": "40px",
      "2xl": "64px"
    },
    "layout": {
      "measure": "76rem",
      "reading": "68ch",
      "breakpoints": {
        "mobile": 768,
        "tablet": 1200
      }
    },
    "decisions": [
      {
        "area": "colour",
        "decision": "New brand accent at hue 226° (#4060c9), shifted 18° from the reference's emphasis colour.",
        "inspired_by": "reference accent colour",
        "why": "Keeps the reference's colour temperature while giving the new site its own identity."
      },
      {
        "area": "colour",
        "decision": "Neutral surfaces and ink are re-derived from the new accent, not copied from the reference.",
        "inspired_by": "reference surface colour",
        "why": "The reference's measured pairs included white-on-white text; every pair used here is contrast checked."
      },
      {
        "area": "typography",
        "decision": "Modular type scale from a 16px body size at a 1.25 ratio, with a variable display size.",
        "inspired_by": "reference type scale",
        "why": "Reproduces the reference's reading comfort without reusing its font stack or sizes verbatim."
      },
      {
        "area": "shape",
        "decision": "10px corner radius, derived from the reference's corner samples.",
        "inspired_by": "2 measured radius value(s)",
        "why": "Keeps the reference's softness while standardising it to a usable scale."
      }
    ],
    "contrast": {
      "ink_on_surface": 14.53,
      "muted_on_surface": 4.84,
      "on_accent_on_accent": 5.62,
      "accent_text_on_surface": 5.24,
      "accent_fill_is_decorative": true
    }
  },
  "home": {
    "route": "/"
  },
  "pages": [
    {
      "id": "home",
      "route": "/",
      "navLabel": "Home",
      "title": "Foxglove Books — Find the next book you will press on a friend.",
      "summary": "A neighbourhood bookshop with a tight catalogue and hand-written notes on every title.",
      "sections": [
        {
          "kind": "hero",
          "eyebrow": "Find the next book you will press on a friend.",
          "headline": "Nine books on the shelf. Each one read by us.",
          "body": "Foxglove Books is a small bookshop with a deliberately short catalogue, hand-written notes and same-day posting from a room above the shop.",
          "primary": {
            "label": "Browse the shelves",
            "route": "/catalogue/"
          },
          "secondary": {
            "label": "How the shop works",
            "route": "/about/"
          },
          "highlights": [
            "Short catalogue",
            "Hand-written notes",
            "Posted same day"
          ]
        },
        {
          "kind": "products",
          "variant": "featured",
          "title": "On the counter this week",
          "intro": "Three titles we keep pressing on people.",
          "search_label": "",
          "filters": [],
          "sort": false,
          "cart": false,
          "currency": "£",
          "items": [
            {
              "id": "book-1",
              "name": "Bread, Salt, Patience",
              "author": "Nadia Haddad",
              "category": "Cooking",
              "price": 26.0,
              "rating": 5,
              "blurb": "Ninety recipes built on three ingredients and a long afternoon."
            },
            {
              "id": "book-2",
              "name": "Small Rooms, Good Light",
              "author": "Ellis Moreau",
              "category": "Design",
              "price": 32.0,
              "rating": 4,
              "blurb": "Twelve homes that prove square metres are not the point."
            },
            {
              "id": "book-3",
              "name": "The Lighthouse Keeper's Almanac",
              "author": "Callum Reeve",
              "category": "History",
              "price": 21.0,
              "rating": 3,
              "blurb": "A century of weather, ships and stubbornness, kept in one logbook."
            }
          ]
        },
        {
          "kind": "steps",
          "title": "How ordering works",
          "items": [
            {
              "title": "Order in two clicks",
              "body": "No account required. Add to the bag and check out as a guest."
            },
            {
              "title": "Read, then tell us",
              "body": "A postcard arrives with every order. Send it back with what you thought."
            },
            {
              "title": "Pick a shelf",
              "body": "Browse by mood or by category; every title has a note from the shop."
            }
          ]
        },
        {
          "kind": "quotes",
          "title": "What people say",
          "disclaimer": "Sample content written for this demo site. Not real customer statements.",
          "items": [
            {
              "quote": "I ordered on a Tuesday and it arrived with a note about the ending. Correct note.",
              "attribution": "A regular customer"
            },
            {
              "quote": "The shortlist is the whole point. I stop browsing and start reading.",
              "attribution": "A reader in Leeds"
            }
          ]
        },
        {
          "kind": "cta",
          "headline": "Not sure what to read next?",
          "body": "Tell us the last book you loved and we will send one suggestion, no list.",
          "cta": {
            "label": "Ask for a recommendation",
            "route": "/contact/"
          }
        }
      ]
    },
    {
      "id": "catalogue",
      "route": "/catalogue/",
      "navLabel": "Catalogue",
      "title": "The shelves",
      "summary": "Nine titles at a time, each chosen by somebody who read it.",
      "sections": [
        {
          "kind": "products",
          "variant": "catalogue",
          "title": "Browse the shelf",
          "intro": "Search, filter by shelf or sort by price. The bag keeps your place.",
          "search_label": "Search titles and authors",
          "filters": [
            "Cooking",
            "Design",
            "Fiction",
            "History",
            "Mystery",
            "Travel"
          ],
          "filter_label": "Shelf",
          "sort": true,
          "cart": true,
          "currency": "£",
          "items": [
            {
              "id": "book-1",
              "name": "Bread, Salt, Patience",
              "author": "Nadia Haddad",
              "category": "Cooking",
              "price": 26.0,
              "rating": 5,
              "blurb": "Ninety recipes built on three ingredients and a long afternoon."
            },
            {
              "id": "book-2",
              "name": "Small Rooms, Good Light",
              "author": "Ellis Moreau",
              "category": "Design",
              "price": 32.0,
              "rating": 4,
              "blurb": "Twelve homes that prove square metres are not the point."
            },
            {
              "id": "book-3",
              "name": "The Lighthouse Keeper's Almanac",
              "author": "Callum Reeve",
              "category": "History",
              "price": 21.0,
              "rating": 3,
              "blurb": "A century of weather, ships and stubbornness, kept in one logbook."
            },
            {
              "id": "book-4",
              "name": "Everything We Told the River",
              "author": "June Park",
              "category": "Fiction",
              "price": 15.5,
              "rating": 5,
              "blurb": "Three siblings, one flooded valley and the letters they never sent."
            },
            {
              "id": "book-5",
              "name": "Field Notes on Walking",
              "author": "Marta Ibarra",
              "category": "Travel",
              "price": 13.5,
              "rating": 4,
              "blurb": "Essays on moving at three miles an hour."
            },
            {
              "id": "book-6",
              "name": "The Understudy's Alibi",
              "author": "Dominic Shaw",
              "category": "Mystery",
              "price": 11.99,
              "rating": 4,
              "blurb": "Opening night, a missing lead and a stage manager who saw everything."
            },
            {
              "id": "book-7",
              "name": "The Cartographer's Ledger",
              "author": "Imogen Vale",
              "category": "Fiction",
              "price": 14.0,
              "rating": 4,
              "blurb": "A mapmaker records the roads that no longer exist, and one that should not."
            },
            {
              "id": "book-8",
              "name": "Salt Roads of the North",
              "author": "Peter Aldridge",
              "category": "Travel",
              "price": 18.5,
              "rating": 5,
              "blurb": "Four hundred miles of coastline, walked slowly and reported honestly."
            },
            {
              "id": "book-9",
              "name": "A Quiet Kind of Evidence",
              "author": "Rosa Lindqvist",
              "category": "Mystery",
              "price": 12.99,
              "rating": 4,
              "blurb": "A coroner's clerk notices a pattern nobody asked her to look for."
            }
          ]
        },
        {
          "kind": "faq",
          "title": "Questions people actually ask",
          "items": [
            {
              "question": "How long does delivery take?",
              "answer": "Two to four working days in the country, five to nine elsewhere. Everything is posted by the shop."
            },
            {
              "question": "Can I return a book?",
              "answer": "Yes, within thirty days, no form required. Tell us it was not for you and post it back."
            },
            {
              "question": "Do you take orders by phone?",
              "answer": "Yes, during shop hours. The number is on the contact page."
            }
          ]
        }
      ]
    },
    {
      "id": "about",
      "route": "/about/",
      "navLabel": "About",
      "title": "About the shop",
      "summary": "Two readers, one room, a very long list.",
      "sections": [
        {
          "kind": "split",
          "title": "A shop with a short shelf and a long memory",
          "body": "Foxglove Books opened with forty titles and a rule: nothing goes on the shelf unless one of us has read it. That rule has kept the catalogue small and the notes honest.",
          "bullets": [
            "Every title is read before it is listed.",
            "Notes are written by the person who read it, and signed.",
            "Orders are packed in paper and card, by us, the same day.",
            "Returns take thirty days and no form."
          ],
          "aside": {
            "title": "The shop today",
            "body": "One room, two readers, a kettle and a shelf that gets rearranged most weeks."
          }
        },
        {
          "kind": "stats",
          "items": [
            {
              "value": "9",
              "label": "titles on the shelf"
            },
            {
              "value": "2",
              "label": "readers writing notes"
            },
            {
              "value": "1",
              "label": "room above the shop"
            },
            {
              "value": "30",
              "label": "days to return a book"
            }
          ]
        },
        {
          "kind": "features",
          "title": "What we do differently",
          "intro": "Four habits that survive a busy week.",
          "items": [
            {
              "title": "Wrapped and posted by us",
              "body": "Orders leave the shop the same day, in paper and card."
            },
            {
              "title": "Returns without a form",
              "body": "Tell us it was not for you and post it back within thirty days."
            },
            {
              "title": "A shortlist, not an aisle",
              "body": "Nine titles on the shelf at a time, each one read by somebody here."
            },
            {
              "title": "Notes, not marketing copy",
              "body": "Every book carries a hand-written line about who should read it."
            }
          ]
        },
        {
          "kind": "cta",
          "headline": "Come and see the shelf",
          "body": "We are open Tuesday to Saturday, and we answer the phone during shop hours.",
          "cta": {
            "label": "Find us",
            "route": "/contact/"
          }
        }
      ]
    },
    {
      "id": "contact",
      "route": "/contact/",
      "navLabel": "Contact",
      "title": "Contact",
      "summary": "Questions about an order, a title or a recommendation.",
      "sections": [
        {
          "kind": "contact",
          "title": "Send a message",
          "body": "A person reads every message. We answer within two working days.",
          "subjects": [
            "An order",
            "A title",
            "A recommendation"
          ],
          "fields": [
            {
              "name": "name",
              "label": "Your name",
              "type": "text",
              "required": true
            },
            {
              "name": "email",
              "label": "Email address",
              "type": "email",
              "required": true
            },
            {
              "name": "message",
              "label": "Message",
              "type": "textarea",
              "required": true,
              "min_length": 20
            }
          ],
          "submit_label": "Send message",
          "note": "This form validates in the browser and keeps your message on the page. No server is connected.",
          "brand": "Foxglove Books"
        },
        {
          "kind": "faq",
          "title": "Questions people actually ask",
          "items": [
            {
              "question": "Do you take orders by phone?",
              "answer": "Yes, during shop hours. The number is on the contact page."
            },
            {
              "question": "How long does delivery take?",
              "answer": "Two to four working days in the country, five to nine elsewhere. Everything is posted by the shop."
            },
            {
              "question": "Can I return a book?",
              "answer": "Yes, within thirty days, no form required. Tell us it was not for you and post it back."
            }
          ]
        }
      ]
    }
  ],
  "nav": [
    {
      "label": "Home",
      "route": "/"
    },
    {
      "label": "Catalogue",
      "route": "/catalogue/"
    },
    {
      "label": "About",
      "route": "/about/"
    },
    {
      "label": "Contact",
      "route": "/contact/"
    }
  ],
  "inspiredBy": {
    "url": "https://books.toscrape.com/",
    "category": "ecommerce",
    "category_confidence": 0.89,
    "statement": "An independent demo site inspired by the structure of this reference. Not affiliated with it, and it shares no content, branding or assets with it."
  },
  "disclaimers": {
    "sample": "Catalogue entries, prices and reader quotes are sample content for a demonstration site.",
    "bag": "The bag is kept in this browser tab; no order is placed and no payment is taken.",
    "form": "Forms validate in the browser and keep their input on the page; no server is connected."
  }
};

export function pageForRoute(route) {
  const wanted = String(route || "/");
  const exact = SITE.pages.find((page) => page.route === wanted);
  if (exact) {
    return exact;
  }
  const alternate = wanted.endsWith("/") && wanted !== "/" ? wanted.slice(0, -1) : "/" + wanted;
  return SITE.pages.find((page) => page.route === alternate) || null;
}

export const HOME_ROUTE = "/";
