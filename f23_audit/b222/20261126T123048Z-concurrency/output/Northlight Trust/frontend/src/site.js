// Generated from a generation brief by website-inspired/1.0.
// The brand, the design tokens and the copy are original to this site; the brief
// records which reference observations inspired them (see website_brief.json).
export const SITE = {
  "adapter": "website-inspired/1.0",
  "briefVersion": "website-inspired/1.0",
  "briefId": "79d02a7efe54bcf9",
  "category": "marketing",
  "categoryLabel": "organisation website",
  "commerce": false,
  "language": "en",
  "brand": {
    "name": "Northlight Trust",
    "tagline": "Practical help, delivered close to home.",
    "description": "A community organisation funding local advice, learning and care programmes.",
    "monogram": "NT",
    "voice": "plain, warm, concrete"
  },
  "design": {
    "palette": {
      "ink": "#312625",
      "muted": "#766f6e",
      "surface": "#fcf9f8",
      "raised": "#fefcfc",
      "sunken": "#f8efec",
      "accent": "#ab6041",
      "accent_text": "#a05a3d",
      "accent_soft": "rgba(171, 96, 65, 0.12)",
      "on_accent": "#ffffff",
      "border": "rgba(106, 97, 96, 0.28)",
      "success": "#157347",
      "danger": "#a02828",
      "warning": "#8c5c0a"
    },
    "radii": {
      "sm": "3px",
      "md": "7px",
      "lg": "12px",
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
        "mobile": 640,
        "tablet": 960
      }
    },
    "decisions": [
      {
        "area": "colour",
        "decision": "New brand accent at hue 18° (#bc6f4e), shifted 18° from the reference's emphasis colour.",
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
        "decision": "7px corner radius, derived from the reference's corner samples.",
        "inspired_by": "2 measured radius value(s)",
        "why": "Keeps the reference's softness while standardising it to a usable scale."
      }
    ],
    "contrast": {
      "ink_on_surface": 13.97,
      "muted_on_surface": 4.7,
      "on_accent_on_accent": 4.69,
      "accent_text_on_surface": 4.98,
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
      "layout": "",
      "title": "Northlight Trust — Practical help, delivered close to home.",
      "summary": "A community organisation funding local advice, learning and care programmes.",
      "sections": [
        {
          "kind": "hero",
          "eyebrow": "Practical help, delivered close to home.",
          "headline": "Money, time and introductions for the people already doing the work.",
          "body": "Northlight Trust funds neighbourhood projects with small grants, staff hours and the kind of introduction that saves a year.",
          "primary": {
            "label": "See the programmes",
            "route": "/programmes/"
          },
          "secondary": {
            "label": "Read the criteria",
            "route": "/about/"
          },
          "highlights": [
            "Decisions in three weeks",
            "No attachments",
            "A named contact"
          ],
          "lookbook": []
        },
        {
          "kind": "stats",
          "items": [
            {
              "value": "£1.4m",
              "label": "granted since 2019"
            },
            {
              "value": "86",
              "label": "projects funded"
            },
            {
              "value": "3",
              "label": "weeks to a decision"
            },
            {
              "value": "4",
              "label": "staff who answer the phone"
            }
          ]
        },
        {
          "kind": "features",
          "title": "What we fund",
          "intro": "Four things the money is for.",
          "items": [
            {
              "title": "Grants that arrive quickly",
              "body": "A short application, a decision in three weeks, money in the bank in five."
            },
            {
              "title": "Local knowledge first",
              "body": "Programmes are designed with the people already doing the work."
            },
            {
              "title": "Money plus time",
              "body": "Staff hours and introductions come with every grant."
            },
            {
              "title": "Reported plainly",
              "body": "What worked, what did not and what it cost, published every quarter."
            }
          ]
        },
        {
          "kind": "quotes",
          "title": "What people say",
          "disclaimer": "Sample content written for this demo site. Not real customer statements.",
          "items": [
            {
              "quote": "The application took an afternoon. The decision took three weeks, as promised.",
              "attribution": "A grantee, youth music project"
            },
            {
              "quote": "They funded the boring part — the coordinator's hours — and that is why it worked.",
              "attribution": "A partner organisation"
            }
          ]
        },
        {
          "kind": "cta",
          "headline": "Applying should not cost a weekend",
          "body": "Eight questions, plain language, a decision in three weeks.",
          "cta": {
            "label": "Start an application",
            "route": "/programmes/"
          }
        }
      ]
    },
    {
      "id": "programmes",
      "route": "/programmes/",
      "navLabel": "Programmes",
      "layout": "",
      "title": "Programmes",
      "summary": "What we fund, who it is for and how to apply.",
      "sections": [
        {
          "kind": "steps",
          "title": "How a grant works",
          "items": [
            {
              "title": "Read the criteria",
              "body": "Programmes, amounts and deadlines are published in full, in plain language."
            },
            {
              "title": "Apply in one sitting",
              "body": "Eight questions, no attachments, a named person to call."
            },
            {
              "title": "Report back simply",
              "body": "A one-page update each quarter, with receipts summarised."
            }
          ]
        },
        {
          "kind": "features",
          "title": "Programmes open now",
          "intro": "Each one has a person attached to it.",
          "items": [
            {
              "title": "Grants that arrive quickly",
              "body": "A short application, a decision in three weeks, money in the bank in five."
            },
            {
              "title": "Local knowledge first",
              "body": "Programmes are designed with the people already doing the work."
            },
            {
              "title": "Money plus time",
              "body": "Staff hours and introductions come with every grant."
            },
            {
              "title": "Reported plainly",
              "body": "What worked, what did not and what it cost, published every quarter."
            }
          ]
        },
        {
          "kind": "faq",
          "title": "Questions people actually ask",
          "items": [
            {
              "question": "Who can apply?",
              "answer": "Any constituted group working in the region with an annual income under £250,000."
            },
            {
              "question": "What do you not fund?",
              "answer": "Capital building work, retrospective costs and anything with a political campaign purpose."
            },
            {
              "question": "How long is a decision?",
              "answer": "Three weeks from the closing date, with a named contact throughout."
            }
          ]
        },
        {
          "kind": "cta",
          "headline": "Talk to a person before you apply",
          "body": "Ten minutes on the phone saves most applicants an afternoon.",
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
      "layout": "",
      "title": "About",
      "summary": "Why the foundation exists and how it decides.",
      "sections": [
        {
          "kind": "split",
          "title": "Why a small foundation, on purpose",
          "body": "Northlight Trust was set up with an endowment and a suspicion of process. We keep the paperwork short so the money moves while the project still needs it.",
          "bullets": [
            "Grants between £500 and £25,000.",
            "A decision in three weeks, with a named contact.",
            "Quarterly reporting on one page.",
            "Everything we fund is published, including what did not work."
          ],
          "aside": {
            "title": "Where the money goes",
            "body": "Local advice services, youth music, food projects and the coordinator hours that hold them together."
          }
        },
        {
          "kind": "stats",
          "items": [
            {
              "value": "2019",
              "label": "first grants made"
            },
            {
              "value": "86",
              "label": "projects funded"
            },
            {
              "value": "£1.4m",
              "label": "granted"
            },
            {
              "value": "0",
              "label": "consultants employed"
            }
          ]
        },
        {
          "kind": "faq",
          "title": "Questions people actually ask",
          "items": [
            {
              "question": "Who can apply?",
              "answer": "Any constituted group working in the region with an annual income under £250,000."
            },
            {
              "question": "What do you not fund?",
              "answer": "Capital building work, retrospective costs and anything with a political campaign purpose."
            },
            {
              "question": "How long is a decision?",
              "answer": "Three weeks from the closing date, with a named contact throughout."
            }
          ]
        }
      ]
    },
    {
      "id": "contact",
      "route": "/contact/",
      "navLabel": "Contact",
      "layout": "",
      "title": "Contact",
      "summary": "Talk to a person about a programme or an application.",
      "sections": [
        {
          "kind": "contact",
          "title": "Send a message",
          "body": "A person reads every message. We answer within two working days.",
          "subjects": [
            "A programme",
            "An application",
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
          "brand": "Northlight Trust"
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
      "label": "Programmes",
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
  "docsNav": [],
  "inspiredBy": {
    "url": "https://www.python.org/",
    "category": "marketing",
    "category_confidence": 0.67,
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
