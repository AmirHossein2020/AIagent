// Generated from a generation brief by website-inspired/1.0.
// The brand, the design tokens and the copy are original to this site; the brief
// records which reference observations inspired them (see website_brief.json).
export const SITE = {
  "adapter": "website-inspired/1.0",
  "briefVersion": "website-inspired/1.0",
  "briefId": "ab0bd378336c2881",
  "category": "marketing",
  "categoryLabel": "organisation website",
  "language": "en",
  "brand": {
    "name": "Wellspring Foundation",
    "tagline": "Small grants, long relationships.",
    "description": "A foundation that backs neighbourhood projects with money, time and introductions.",
    "monogram": "WF",
    "voice": "plainspoken, grounded"
  },
  "design": {
    "palette": {
      "ink": "#241e1f",
      "muted": "#757071",
      "surface": "#faf7f7",
      "raised": "#fdfbfb",
      "sunken": "#f1eae9",
      "accent": "#76432d",
      "accent_text": "#76432d",
      "accent_soft": "rgba(118, 67, 45, 0.12)",
      "on_accent": "#ffffff",
      "border": "rgba(96, 91, 91, 0.28)",
      "success": "#157347",
      "danger": "#a02828",
      "warning": "#8c5c0a"
    },
    "radii": {
      "sm": "4px",
      "md": "10px",
      "lg": "18px",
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
        "mobile": 320,
        "tablet": 1440
      }
    },
    "decisions": [
      {
        "area": "colour",
        "decision": "New brand accent at hue 18° (#76432d), shifted 18° from the reference's emphasis colour.",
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
      "ink_on_surface": 15.39,
      "muted_on_surface": 4.57,
      "on_accent_on_accent": 8.04,
      "accent_text_on_surface": 7.55,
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
      "title": "Wellspring Foundation — Small grants, long relationships.",
      "summary": "A foundation that backs neighbourhood projects with money, time and introductions.",
      "sections": [
        {
          "kind": "hero",
          "eyebrow": "Small grants, long relationships.",
          "headline": "The web is a commons. We fund the people who treat it like one.",
          "body": "Wellspring Foundation pays for maintenance, privacy engineering and the unglamorous standards work that keeps public-interest software alive.",
          "primary": {
            "label": "See the funding",
            "route": "/programmes/"
          },
          "secondary": {
            "label": "Read the criteria",
            "route": "/about/"
          },
          "highlights": [
            "Maintenance is fundable",
            "No claim on your code",
            "Six weeks to a decision"
          ]
        },
        {
          "kind": "stats",
          "items": [
            {
              "value": "£2.1m",
              "label": "committed since 2021"
            },
            {
              "value": "38",
              "label": "projects backed"
            },
            {
              "value": "61",
              "label": "maintainer months funded"
            },
            {
              "value": "6",
              "label": "weeks to a decision"
            }
          ]
        },
        {
          "kind": "features",
          "title": "Where the money goes",
          "intro": "Four kinds of work that rarely find a budget line.",
          "items": [
            {
              "title": "Maintenance nobody funds",
              "body": "Retainers for the maintainer who answers the issue tracker at midnight, so the project survives its own success."
            },
            {
              "title": "Privacy as a default",
              "body": "Threat models, data-flow reviews and the slow work of removing a tracker without breaking the product."
            },
            {
              "title": "Open standards that ship",
              "body": "Editing time, travel and engineering hours for people who write the specification and then implement it."
            },
            {
              "title": "Tools for public institutions",
              "body": "Small, boring, reliable software for libraries, clinics and local authorities that cannot buy enterprise licences."
            }
          ]
        },
        {
          "kind": "quotes",
          "title": "What people say",
          "disclaimer": "Sample content written for this demo site. Not real customer statements.",
          "items": [
            {
              "quote": "They funded the unglamorous part: six months of a maintainer's time. The project is still here because of it.",
              "attribution": "A grantee, a calendar project"
            },
            {
              "quote": "The proposal took an hour. The questions were technical, which was a relief.",
              "attribution": "A grantee, a privacy tool"
            }
          ]
        },
        {
          "kind": "cta",
          "headline": "A proposal should take an hour",
          "body": "Six questions, a budget and a named person who reads it.",
          "cta": {
            "label": "Read the funding brief",
            "route": "/programmes/"
          }
        }
      ]
    },
    {
      "id": "programmes",
      "route": "/programmes/",
      "navLabel": "Funding",
      "title": "Funding",
      "summary": "The funds open now, what they pay for and how to apply.",
      "sections": [
        {
          "kind": "steps",
          "title": "How funding works",
          "items": [
            {
              "title": "Read the brief",
              "body": "Two pages: what we fund, what we do not, and the size of a typical grant."
            },
            {
              "title": "Send a proposal",
              "body": "Six questions and a budget. A person replies within a week, with questions rather than a score."
            },
            {
              "title": "Work in the open",
              "body": "A short update every quarter. Code stays yours; we publish what the money paid for."
            }
          ]
        },
        {
          "kind": "features",
          "title": "Funds open now",
          "intro": "Each fund names the work, the amount and the person who reads the proposal.",
          "items": [
            {
              "title": "Maintenance nobody funds",
              "body": "Retainers for the maintainer who answers the issue tracker at midnight, so the project survives its own success."
            },
            {
              "title": "Privacy as a default",
              "body": "Threat models, data-flow reviews and the slow work of removing a tracker without breaking the product."
            },
            {
              "title": "Open standards that ship",
              "body": "Editing time, travel and engineering hours for people who write the specification and then implement it."
            },
            {
              "title": "Tools for public institutions",
              "body": "Small, boring, reliable software for libraries, clinics and local authorities that cannot buy enterprise licences."
            }
          ]
        },
        {
          "kind": "faq",
          "title": "Questions people actually ask",
          "items": [
            {
              "question": "Do you take equity or intellectual property?",
              "answer": "No. Grants are grants. Your code, your licence and your project stay yours."
            },
            {
              "question": "Can you fund maintenance only?",
              "answer": "Yes, and that is deliberate. A retainer for an existing maintainer is often the most useful grant we make."
            },
            {
              "question": "Who decides?",
              "answer": "Three trustees and one part-time programme lead, all of whom have shipped software. Decisions are minuted and published."
            }
          ]
        },
        {
          "kind": "cta",
          "headline": "Ask before you write",
          "body": "A short call is enough to know whether your work fits the fund.",
          "cta": {
            "label": "Arrange a call",
            "route": "/contact/"
          }
        }
      ]
    },
    {
      "id": "about",
      "route": "/about/",
      "navLabel": "About",
      "title": "About",
      "summary": "Why the foundation exists and how it decides.",
      "sections": [
        {
          "kind": "split",
          "title": "Why a small funder, on purpose",
          "body": "Wellspring Foundation exists because the useful layer of the web is maintained by a handful of people on short contracts. We pay those contracts, keep the decisions public and refuse to own what we fund.",
          "bullets": [
            "Grants between £5,000 and £60,000.",
            "Maintenance retainers funded for six to twelve months.",
            "No equity, no IP assignment, no board seat.",
            "Every grant and every declined proposal is summarised in the annual report."
          ],
          "aside": {
            "title": "What we do not fund",
            "body": "Growth marketing, closed-source licensing work and anything that needs a permanent sales team to survive."
          }
        },
        {
          "kind": "stats",
          "items": [
            {
              "value": "2021",
              "label": "first grants made"
            },
            {
              "value": "38",
              "label": "projects backed"
            },
            {
              "value": "£2.1m",
              "label": "committed"
            },
            {
              "value": "0",
              "label": "equity taken"
            }
          ]
        },
        {
          "kind": "faq",
          "title": "Questions people actually ask",
          "items": [
            {
              "question": "Do you take equity or intellectual property?",
              "answer": "No. Grants are grants. Your code, your licence and your project stay yours."
            },
            {
              "question": "Can you fund maintenance only?",
              "answer": "Yes, and that is deliberate. A retainer for an existing maintainer is often the most useful grant we make."
            },
            {
              "question": "Who decides?",
              "answer": "Three trustees and one part-time programme lead, all of whom have shipped software. Decisions are minuted and published."
            }
          ]
        }
      ]
    },
    {
      "id": "contact",
      "route": "/contact/",
      "navLabel": "Contact",
      "title": "Contact",
      "summary": "Questions about a fund, a budget or an application in progress.",
      "sections": [
        {
          "kind": "contact",
          "title": "Send a message",
          "body": "A person reads every message. We answer within two working days.",
          "subjects": [
            "A fund",
            "A proposal",
            "Something else"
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
          "brand": "Wellspring Foundation"
        },
        {
          "kind": "newsletter",
          "title": "One email, when there is something worth reading",
          "body": "No countdowns, no re-sends. Unsubscribe in one click.",
          "label": "Email address",
          "cta": "Subscribe",
          "note": "Demo only: the address is validated and kept in the page, not sent anywhere."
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
      "label": "Funding",
      "route": "/programmes/"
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
    "url": "https://www.mozilla.org/",
    "category": "marketing",
    "category_confidence": 0.71,
    "statement": "An independent demo site inspired by the structure of this reference. Not affiliated with it, and it shares no content, branding or assets with it."
  },
  "disclaimers": {
    "sample": "Programmes, figures and quotes are sample content for a demonstration site.",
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
