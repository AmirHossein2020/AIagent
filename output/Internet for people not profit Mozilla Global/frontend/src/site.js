// Generated from the website plan by website-shell/1.0.
// Every value here is a fact recorded by the Phase 1-3 inspection of the source
// site; nothing is authored by a model. Provenance for each value stays in
// website_plan.json next to the plan this application was generated from.
export const SITE = {
  "adapter": "website-shell/1.0",
  "planVersion": "1.0",
  "planId": "wplan-2d2de1e1a0a9",
  "reconstructionId": "rec-bb152785d5b3",
  "projectName": "Internet for people not profit Mozilla Global",
  "projectType": "frontend_only",
  "title": "Internet for people, not profit — Mozilla Global",
  "sourceUrl": "https://www.mozilla.org/",
  "language": "en",
  "homeRoute": "/",
  "pageCount": 4,
  "resourceCount": 0,
  "resources": [],
  "capabilities": {
    "requiresPageRouter": true,
    "pageCount": 4,
    "resourceCount": 0
  },
  "pages": [
    {
      "id": "page-en-us",
      "route": "/en-US/",
      "url": "https://www.mozilla.org/en-US/",
      "title": "Mozilla - Internet for people, not profit (US)",
      "purpose": "form",
      "purposeBasis": "inferred",
      "layout": "content -> content -> content -> content -> content -> content -> content -> collection -> content",
      "parentId": "",
      "sections": [
        {
          "order": 0,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "Welcome to Mozilla",
          "componentId": "",
          "textLength": 143,
          "linkCount": 1
        },
        {
          "order": 1,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "",
          "componentId": "",
          "textLength": 0,
          "linkCount": 0
        },
        {
          "order": 2,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "Love the internet again",
          "componentId": "",
          "textLength": 748,
          "linkCount": 8
        },
        {
          "order": 3,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "Build A Better Future",
          "componentId": "",
          "textLength": 390,
          "linkCount": 1
        },
        {
          "order": 4,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "",
          "componentId": "",
          "textLength": 0,
          "linkCount": 0
        },
        {
          "order": 5,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "Explore issues shaping the technology landscape",
          "componentId": "",
          "textLength": 241,
          "linkCount": 2
        },
        {
          "order": 6,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "State of Mozilla",
          "componentId": "",
          "textLength": 221,
          "linkCount": 1
        },
        {
          "order": 7,
          "role": "collection",
          "roleBasis": "inferred",
          "heading": "AI for the people",
          "componentId": "",
          "textLength": 1096,
          "linkCount": 6
        },
        {
          "order": 8,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "Latest News",
          "componentId": "",
          "textLength": 586,
          "linkCount": 6
        }
      ],
      "images": [
        {
          "url": "https://www.mozilla.org/media/cms/images/MOZstill051_iRGo1AU.2e16d0ba.fill-400x200.jpg",
          "alt": "A woman holding her hand out and watching a butterfly spread its wings"
        },
        {
          "url": "https://www.mozilla.org/media/cms/images/download_1.39e371cc.fill-400x200.png",
          "alt": "State of Open Source AI"
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/0din/logo-0din.50589c5926d2.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/m24/lockup-black.f2ddba3f0724.svg",
          "alt": "Mozilla"
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/mdn/mdn-plus-logo.c615b46ca4ce.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/otari/otari-logo.24578ec1007a.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/tabstack/logo-tabstack.4551b75d8e6b.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/thunderbird/logo-thunderbird.121e9c0fed45.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/browser/logo.eb1324e44442.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/monitor/logo.d97e5516f9e6.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/relay/logo.d42a8b52e44c.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/mozilla/vpn/logo.c648f487bfb8.svg",
          "alt": ""
        }
      ],
      "forms": [
        {
          "id": "form-en-US-0",
          "method": "POST",
          "action": "https://abdri3ttkb.execute-api.us-east-2.amazonaws.com/api/newsletter/mozillaorg",
          "submitLabel": "Sign Up Now",
          "pageRoute": "/en-US/",
          "controls": [
            {
              "tag": "input",
              "type": "checkbox",
              "name": "newsletters",
              "label": "Mozilla Foundation",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "hidden",
              "name": "source_url",
              "label": "https://www.mozilla.org/en-US/",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "email",
              "name": "email",
              "label": "Your email address:",
              "required": true,
              "options": []
            },
            {
              "tag": "select",
              "type": "select-one",
              "name": "country",
              "label": "Select country or region:",
              "required": true,
              "options": [
                "af",
                "qz",
                "al",
                "dz",
                "as",
                "ad",
                "ao",
                "ai",
                "aq",
                "ag",
                "ar",
                "am",
                "aw",
                "xa",
                "au",
                "at",
                "az",
                "bs",
                "bh",
                "xb"
              ]
            },
            {
              "tag": "select",
              "type": "select-one",
              "name": "lang",
              "label": "Select language:",
              "required": true,
              "options": [
                "de",
                "en",
                "es",
                "fr",
                "pl",
                "pt"
              ]
            },
            {
              "tag": "input",
              "type": "checkbox",
              "name": "privacy",
              "label": "I’m okay with Mozilla handling my info as explained in this Privacy Notice",
              "required": true,
              "options": []
            },
            {
              "tag": "button",
              "type": "submit",
              "name": "",
              "label": "",
              "required": false,
              "options": []
            }
          ]
        },
        {
          "id": "form-en-US-1",
          "method": "GET",
          "action": "https://www.mozilla.org/en-US/#",
          "submitLabel": "",
          "pageRoute": "/en-US/",
          "controls": [
            {
              "tag": "select",
              "type": "select-one",
              "name": "lang",
              "label": "Language",
              "required": false,
              "options": [
                "an",
                "ar",
                "ast",
                "az",
                "be",
                "bg",
                "bn",
                "bs",
                "ca",
                "cak",
                "cs",
                "cy",
                "da",
                "de",
                "dsb",
                "el",
                "en-CA",
                "en-GB",
                "en-US",
                "eo"
              ]
            }
          ]
        }
      ],
      "components": [
        "nav-footer-2",
        "nav-primary-1"
      ]
    },
    {
      "id": "page-en-us-privacy-websites-cookie-settings",
      "route": "/en-US/privacy/websites/cookie-settings/",
      "url": "https://www.mozilla.org/en-US/privacy/websites/cookie-settings/",
      "title": "Cookie settings — Mozilla",
      "purpose": "form",
      "purposeBasis": "inferred",
      "layout": "header -> form -> content",
      "parentId": "page-en-us",
      "sections": [
        {
          "order": 0,
          "role": "header",
          "roleBasis": "inferred",
          "heading": "Cookie settings",
          "componentId": "",
          "textLength": 579,
          "linkCount": 0
        },
        {
          "order": 1,
          "role": "form",
          "roleBasis": "inferred",
          "heading": "How Mozilla uses Cookies",
          "componentId": "",
          "textLength": 295,
          "linkCount": 0
        },
        {
          "order": 2,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "Our privacy notice",
          "componentId": "",
          "textLength": 204,
          "linkCount": 1
        }
      ],
      "images": [
        {
          "url": "https://www.mozilla.org/media/img/logos/0din/logo-0din.50589c5926d2.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/m24/lockup-black.f2ddba3f0724.svg",
          "alt": "Mozilla"
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/m24/wordmark-white.2d673bb5b33a.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/mdn/mdn-plus-logo.c615b46ca4ce.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/otari/otari-logo.24578ec1007a.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/tabstack/logo-tabstack.4551b75d8e6b.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/thunderbird/logo-thunderbird.121e9c0fed45.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/browser/logo.eb1324e44442.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/monitor/logo.d97e5516f9e6.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/relay/logo.d42a8b52e44c.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/mozilla/vpn/logo.c648f487bfb8.svg",
          "alt": ""
        }
      ],
      "forms": [
        {
          "id": "form-en-US-privacy-websites-cookie-settings-0",
          "method": "GET",
          "action": "https://www.mozilla.org/en-US/privacy/websites/cookie-settings/",
          "submitLabel": "Save Changes",
          "pageRoute": "/en-US/privacy/websites/cookie-settings/",
          "controls": [
            {
              "tag": "input",
              "type": "radio",
              "name": "cookie-radio-preference",
              "label": "I Agree",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "radio",
              "name": "cookie-radio-preference",
              "label": "I Do Not Agree",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "radio",
              "name": "cookie-radio-analytics",
              "label": "I Agree",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "radio",
              "name": "cookie-radio-analytics",
              "label": "I Do Not Agree",
              "required": false,
              "options": []
            },
            {
              "tag": "button",
              "type": "submit",
              "name": "",
              "label": "",
              "required": false,
              "options": []
            }
          ]
        },
        {
          "id": "form-en-US-privacy-websites-cookie-settings-1",
          "method": "GET",
          "action": "https://www.mozilla.org/en-US/privacy/websites/cookie-settings/#",
          "submitLabel": "",
          "pageRoute": "/en-US/privacy/websites/cookie-settings/",
          "controls": [
            {
              "tag": "select",
              "type": "select-one",
              "name": "lang",
              "label": "Language",
              "required": false,
              "options": [
                "ar",
                "bs",
                "cs",
                "cy",
                "de",
                "dsb",
                "el",
                "en-CA",
                "en-GB",
                "en-US",
                "es-AR",
                "es-CL",
                "es-ES",
                "es-MX",
                "fa",
                "fi",
                "fr",
                "fy-NL",
                "gn",
                "hi-IN"
              ]
            }
          ]
        }
      ],
      "components": [
        "nav-footer-2",
        "nav-primary-1"
      ]
    },
    {
      "id": "page-en-us-products",
      "route": "/en-US/products/",
      "url": "https://www.mozilla.org/en-US/products/",
      "title": "Mozilla’s products — Mozilla (US) — Mozilla",
      "purpose": "form",
      "purposeBasis": "inferred",
      "layout": "header -> content -> content",
      "parentId": "page-en-us",
      "sections": [
        {
          "order": 0,
          "role": "header",
          "roleBasis": "inferred",
          "heading": "Products",
          "componentId": "",
          "textLength": 123,
          "linkCount": 0
        },
        {
          "order": 1,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "For everyone",
          "componentId": "",
          "textLength": 1315,
          "linkCount": 16
        },
        {
          "order": 2,
          "role": "content",
          "roleBasis": "inferred",
          "heading": "One login. Everything Mozilla.",
          "componentId": "",
          "textLength": 226,
          "linkCount": 4
        }
      ],
      "images": [
        {
          "url": "https://www.mozilla.org/media/img/l10n/en-US/firefox/android/btn-google-play.77bdbc935c58.png",
          "alt": "Get it on Google Play"
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/0din/logo-0din.50589c5926d2.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/m24/lockup-black.f2ddba3f0724.svg",
          "alt": "Mozilla"
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/mdn/mdn-plus-logo.c615b46ca4ce.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/otari/otari-logo.24578ec1007a.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/tabstack/logo-tabstack.4551b75d8e6b.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/thunderbird/logo-thunderbird.121e9c0fed45.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/browser/logo.eb1324e44442.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/monitor/logo.d97e5516f9e6.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/relay/logo.d42a8b52e44c.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/mozilla/vpn/logo.c648f487bfb8.svg",
          "alt": ""
        }
      ],
      "forms": [
        {
          "id": "form-en-US-products-0",
          "method": "GET",
          "action": "ref: <Node>",
          "submitLabel": "Continue",
          "pageRoute": "/en-US/products/",
          "controls": [
            {
              "tag": "input",
              "type": "hidden",
              "name": "action",
              "label": "email",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "hidden",
              "name": "entrypoint",
              "label": "mozilla.org-products",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "hidden",
              "name": "form_type",
              "label": "email",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "hidden",
              "name": "flow_id",
              "label": "",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "hidden",
              "name": "flow_begin_time",
              "label": "",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "hidden",
              "name": "device_id",
              "label": "",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "hidden",
              "name": "utm_source",
              "label": "mozilla.org-products",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "hidden",
              "name": "utm_medium",
              "label": "referral",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "hidden",
              "name": "utm_campaign",
              "label": "fxa-embedded-form",
              "required": false,
              "options": []
            },
            {
              "tag": "input",
              "type": "email",
              "name": "email",
              "label": "Email address",
              "required": true,
              "options": []
            },
            {
              "tag": "button",
              "type": "submit",
              "name": "",
              "label": "",
              "required": false,
              "options": []
            }
          ]
        },
        {
          "id": "form-en-US-products-1",
          "method": "GET",
          "action": "https://www.mozilla.org/en-US/products/#",
          "submitLabel": "",
          "pageRoute": "/en-US/products/",
          "controls": [
            {
              "tag": "select",
              "type": "select-one",
              "name": "lang",
              "label": "Language",
              "required": false,
              "options": [
                "ar",
                "be",
                "bs",
                "ca",
                "cak",
                "cs",
                "cy",
                "da",
                "de",
                "dsb",
                "el",
                "en-CA",
                "en-GB",
                "en-US",
                "es-AR",
                "es-CL",
                "es-ES",
                "es-MX",
                "fa",
                "fi"
              ]
            }
          ]
        }
      ],
      "components": [
        "nav-footer-2",
        "nav-primary-1"
      ]
    },
    {
      "id": "page-root",
      "route": "/",
      "url": "https://www.mozilla.org/",
      "title": "Internet for people, not profit — Mozilla Global",
      "purpose": "listing",
      "purposeBasis": "inferred",
      "layout": "header -> collection",
      "parentId": "",
      "sections": [
        {
          "order": 0,
          "role": "header",
          "roleBasis": "inferred",
          "heading": "Choose your language or locale to browse Mozilla.org",
          "componentId": "",
          "textLength": 96,
          "linkCount": 0
        },
        {
          "order": 1,
          "role": "collection",
          "roleBasis": "inferred",
          "heading": "",
          "componentId": "",
          "textLength": 799,
          "linkCount": 80
        }
      ],
      "images": [
        {
          "url": "https://www.mozilla.org/media/img/logos/0din/logo-0din.50589c5926d2.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/m24/lockup-black.f2ddba3f0724.svg",
          "alt": "Mozilla"
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/m24/wordmark-white.2d673bb5b33a.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/mdn/mdn-plus-logo.c615b46ca4ce.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/otari/otari-logo.24578ec1007a.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/tabstack/logo-tabstack.4551b75d8e6b.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/img/logos/thunderbird/logo-thunderbird.121e9c0fed45.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/browser/logo.eb1324e44442.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/monitor/logo.d97e5516f9e6.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/firefox/relay/logo.d42a8b52e44c.svg",
          "alt": ""
        },
        {
          "url": "https://www.mozilla.org/media/protocol/img/logos/mozilla/vpn/logo.c648f487bfb8.svg",
          "alt": ""
        }
      ],
      "forms": [],
      "components": [
        "nav-footer-2",
        "nav-primary-1"
      ]
    }
  ],
  "primaryNav": [
    {
      "key": "primary::/en-US/",
      "label": "/en-US/",
      "target": "/en-US/",
      "route": "/en-US/",
      "pageId": "page-en-us",
      "kind": "internal",
      "reason": ""
    },
    {
      "key": "primary:All products:/en-US/products/",
      "label": "All products",
      "target": "/en-US/products/",
      "route": "/en-US/products/",
      "pageId": "page-en-us-products",
      "kind": "internal",
      "reason": ""
    },
    {
      "key": "primary:Products:/en-US/products/",
      "label": "Products",
      "target": "/en-US/products/",
      "route": "/en-US/products/",
      "pageId": "page-en-us-products",
      "kind": "internal",
      "reason": ""
    },
    {
      "key": "primary:About Mozilla:/en-US/about/",
      "label": "About Mozilla",
      "target": "/en-US/about/",
      "route": "/en-US/about/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "primary:About us:/en-US/about/",
      "label": "About us",
      "target": "/en-US/about/",
      "route": "/en-US/about/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "primary:The Mozilla Manifesto:/en-US/about/manifesto/",
      "label": "The Mozilla Manifesto",
      "target": "/en-US/about/manifesto/",
      "route": "/en-US/about/manifesto/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "primary:Mozilla Advertising:/en-US/advertising/",
      "label": "Mozilla Advertising",
      "target": "/en-US/advertising/",
      "route": "/en-US/advertising/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "primary:Get Involved:/en-US/contribute/",
      "label": "Get Involved",
      "target": "/en-US/contribute/",
      "route": "/en-US/contribute/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "primary:Mozilla Monitor:/en-US/products/monitor/",
      "label": "Mozilla Monitor",
      "target": "/en-US/products/monitor/",
      "route": "/en-US/products/monitor/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "primary:Mozilla VPN:/en-US/products/vpn/",
      "label": "Mozilla VPN",
      "target": "/en-US/products/vpn/",
      "route": "/en-US/products/vpn/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    }
  ],
  "footerNav": [
    {
      "key": "footer:Cookies:/en-US/privacy/websites/cookie-settings/",
      "label": "Cookies",
      "target": "/en-US/privacy/websites/cookie-settings/",
      "route": "/en-US/privacy/websites/cookie-settings/",
      "pageId": "page-en-us-privacy-websites-cookie-settings",
      "kind": "internal",
      "reason": ""
    },
    {
      "key": "footer:Leadership:/en-US/about/leadership/",
      "label": "Leadership",
      "target": "/en-US/about/leadership/",
      "route": "/en-US/about/leadership/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "footer:Legal:/en-US/about/legal/",
      "label": "Legal",
      "target": "/en-US/about/legal/",
      "route": "/en-US/about/legal/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "footer:Careers:/en-US/careers/",
      "label": "Careers",
      "target": "/en-US/careers/",
      "route": "/en-US/careers/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "footer:Contact:/en-US/contact/",
      "label": "Contact",
      "target": "/en-US/contact/",
      "route": "/en-US/contact/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "footer:Creative Commons license:/en-US/foundation/licensing/website-content/",
      "label": "Creative Commons license",
      "target": "/en-US/foundation/licensing/website-content/",
      "route": "/en-US/foundation/licensing/website-content/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "footer:Website Privacy Notice:/en-US/privacy/websites/",
      "label": "Website Privacy Notice",
      "target": "/en-US/privacy/websites/",
      "route": "/en-US/privacy/websites/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "footer:Security:/en-US/security/",
      "label": "Security",
      "target": "/en-US/security/",
      "route": "/en-US/security/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "footer:All languages:/locales/",
      "label": "All languages",
      "target": "/locales/",
      "route": "/locales/",
      "pageId": "",
      "kind": "unresolved",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "key": "footer:0DIN:https://0din.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "label": "0DIN",
      "target": "https://0din.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Blog:https://blog.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "label": "Blog",
      "target": "https://blog.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Mozilla Builders:https://builders.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "label": "Mozilla Builders",
      "target": "https://builders.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:MDN Plus:https://developer.mozilla.org/plus?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "label": "MDN Plus",
      "target": "https://developer.mozilla.org/plus?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Mozilla Ventures:https://mozilla.vc/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "label": "Mozilla Ventures",
      "target": "https://mozilla.vc/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Mozilla New Products:https://newproducts.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "label": "Mozilla New Products",
      "target": "https://newproducts.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Otari:https://otari.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "label": "Otari",
      "target": "https://otari.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Firefox Relay:https://relay.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "label": "Firefox Relay",
      "target": "https://relay.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Tabstack:https://tabstack.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "label": "Tabstack",
      "target": "https://tabstack.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Firefox browsers:https://www.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "label": "Firefox browsers",
      "target": "https://www.firefox.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Mozilla.ai:https://www.mozilla.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "label": "Mozilla.ai",
      "target": "https://www.mozilla.ai/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Mozilla Foundation:https://www.mozillafoundation.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "label": "Mozilla Foundation",
      "target": "https://www.mozillafoundation.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=about-us",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Thunderbird:https://www.thunderbird.net/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "label": "Thunderbird",
      "target": "https://www.thunderbird.net/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=nav&utm_content=products",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Press Center:https://blog.mozilla.org/category/mozilla/news/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=company",
      "label": "Press Center",
      "target": "https://blog.mozilla.org/category/mozilla/news/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=company",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Bluesky (@firefox.com):https://bsky.app/profile/firefox.com",
      "label": "Bluesky (@firefox.com)",
      "target": "https://bsky.app/profile/firefox.com",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Bluesky (@mozilla.org):https://bsky.app/profile/mozilla.org",
      "label": "Bluesky (@mozilla.org)",
      "target": "https://bsky.app/profile/mozilla.org",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:File a Bug:https://bugzilla.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=support",
      "label": "File a Bug",
      "target": "https://bugzilla.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=support",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:MDN:https://developer.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer",
      "label": "MDN",
      "target": "https://developer.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Tools:https://firefox-source-docs.mozilla.org/devtools-user/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=developers",
      "label": "Tools",
      "target": "https://firefox-source-docs.mozilla.org/devtools-user/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=developers",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Spotify (@mozilla):https://open.spotify.com/show/0vT7LJMeVDxyQ2ZamHKu08?si=_uDRD6bRR_6M5YZyISGXgA",
      "label": "Spotify (@mozilla)",
      "target": "https://open.spotify.com/show/0vT7LJMeVDxyQ2ZamHKu08?si=_uDRD6bRR_6M5YZyISGXgA",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Localize Mozilla:https://pontoon.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=support",
      "label": "Localize Mozilla",
      "target": "https://pontoon.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=support",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Merch Store:https://shop.mozilla.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=company",
      "label": "Merch Store",
      "target": "https://shop.mozilla.com/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=company",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Product Help:https://support.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=support",
      "label": "Product Help",
      "target": "https://support.mozilla.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer&utm_content=support",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Enterprise:https://www.firefox.com/browsers/enterprise/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer",
      "label": "Enterprise",
      "target": "https://www.firefox.com/browsers/enterprise/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Developer Edition:https://www.firefox.com/channel/desktop/developer/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer",
      "label": "Developer Edition",
      "target": "https://www.firefox.com/channel/desktop/developer/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Firefox Release Notes:https://www.firefox.com/firefox/160.0/releasenotes/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer",
      "label": "Firefox Release Notes",
      "target": "https://www.firefox.com/firefox/160.0/releasenotes/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Instagram (@firefox):https://www.instagram.com/firefox/",
      "label": "Instagram (@firefox)",
      "target": "https://www.instagram.com/firefox/",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Instagram (@mozilla):https://www.instagram.com/mozilla/",
      "label": "Instagram (@mozilla)",
      "target": "https://www.instagram.com/mozilla/",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:LinkedIn (@mozilla):https://www.linkedin.com/company/mozilla-corporation/",
      "label": "LinkedIn (@mozilla)",
      "target": "https://www.linkedin.com/company/mozilla-corporation/",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Donate:https://www.mozillafoundation.org/?form=moco-donate-footer",
      "label": "Donate",
      "target": "https://www.mozillafoundation.org/?form=moco-donate-footer",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:Mozilla Foundation:https://www.mozillafoundation.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer",
      "label": "Mozilla Foundation",
      "target": "https://www.mozillafoundation.org/?utm_source=www.mozilla.org&utm_medium=referral&utm_campaign=footer",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:TikTok (@firefox):https://www.tiktok.com/@firefox",
      "label": "TikTok (@firefox)",
      "target": "https://www.tiktok.com/@firefox",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:TikTok (@mozilla):https://www.tiktok.com/@mozilla",
      "label": "TikTok (@mozilla)",
      "target": "https://www.tiktok.com/@mozilla",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    },
    {
      "key": "footer:YouTube (@firefoxchannel):https://www.youtube.com/user/firefoxchannel",
      "label": "YouTube (@firefoxchannel)",
      "target": "https://www.youtube.com/user/firefoxchannel",
      "route": "",
      "pageId": "",
      "kind": "external",
      "reason": ""
    }
  ],
  "unresolved": [
    {
      "label": "About Mozilla",
      "target": "/en-US/about/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "About us",
      "target": "/en-US/about/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "The Mozilla Manifesto",
      "target": "/en-US/about/manifesto/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Mozilla Advertising",
      "target": "/en-US/advertising/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Get Involved",
      "target": "/en-US/contribute/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Mozilla Monitor",
      "target": "/en-US/products/monitor/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Mozilla VPN",
      "target": "/en-US/products/vpn/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Leadership",
      "target": "/en-US/about/leadership/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Legal",
      "target": "/en-US/about/legal/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Careers",
      "target": "/en-US/careers/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Contact",
      "target": "/en-US/contact/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Creative Commons license",
      "target": "/en-US/foundation/licensing/website-content/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Website Privacy Notice",
      "target": "/en-US/privacy/websites/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "Security",
      "target": "/en-US/security/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    },
    {
      "label": "All languages",
      "target": "/locales/",
      "reason": "the route was never inspected, so its content and behaviour are unknown"
    }
  ]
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
