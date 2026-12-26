// Recorded from the real system on 25 and 26 December 2026. Nothing here is written by hand.
window.TRACE = {
"runs": [
{
"key": "before",
"q": "What does the Growth Retainer cost?",
"mode": "current",
"status": "answered",
"stage": null,
"looked_back": false,
"degraded": "",
"message": "",
"seconds": {
"search": 0.32,
"model": 2.03
},
"notices": [],
"prompt": "<passage id=\"p1\">\n[Client FAQs | v1 | effective 2026-01-01 | Section: Which plan do most clients choose?]\nMost clients choose the Growth Retainer. The Growth Retainer costs $3,500 per month and covers SEO,\ncontent and paid advertising together.\n</passage>\n<passage id=\"p2\">\n[Pricing Rate Card | v1 | effective 2026-01-01 | Section: Monthly retainers]\nStarter Retainer. Monthly price: $1,500. Setup fee: $500. Minimum term: 3 months.\nGrowth Retainer. Monthly price: $3,500. Setup fee: $1,000. Minimum term: 6 months.\nScale Retainer. Monthly price: $7,500. Setup fee: $2,000. Minimum term: 12 months.\n</passage>\n<passage id=\"p3\">\n[Services Guide | v1 | effective 2026-01-01 | Section: Growth Retainer]\nFor companies ready to bring in enquiries every week. It covers technical and on-page\nSEO for up to 30 pages, four blog articles a month, and management of Google Ads and\nMeta Ads.\nGrowth clients also get landing page testing and a strategy call every two weeks.\nAdvertising spend is paid directly to the platforms and is not part of the retainer.\n</passage>\n<passage id=\"p4\">\n[Services Guide | v1 | effective 2026-01-01 | Section: Scale Retainer]\nFor teams running campaigns in several markets. It includes everything in the Growth\nRetainer, with eight blog articles a month, a dedicated account manager, a live reporting\ndashboard and a weekly strategy call.\n</passage>\n<passage id=\"p5\">\n[Pricing Rate Card | v1 | effective 2026-01-01 | Section: Extra work]\nWork outside a retainer or project is charged at $95 per hour. We agree an estimate in writing before\nstarting.\n</passage>\nQuestion: What does the Growth Retainer cost?",
"raw": {
"claims": [
{
"text": "The Growth Retainer costs $3,500 per month.",
"chunk_id": "p1",
"quote": "The Growth Retainer costs $3,500 per month and covers SEO,"
}
],
"evidence_sufficient": true
},
"claims": [
{
"text": "The Growth Retainer costs $3,500 per month.",
"quote": "The Growth Retainer costs $3,500 per month and covers SEO,",
"citation": "[04_FAQs.pdf | Page 1 | Section: Which plan do most clients choose?]",
"chunk_id": "client-faqs@1#a8ac84c3#c002"
}
],
"dropped": [],
"hits": [
{
"id": "client-faqs@1#a8ac84c3#c002",
"dr": 1,
"ds": 0.711,
"br": 1,
"bs": 6.94,
"rrf": 0.03279,
"rk": 9.55,
"kept": true
},
{
"id": "pricing-rate-card@1#03b1d5d2#c002",
"dr": 2,
"ds": 0.681,
"br": 5,
"bs": 2.92,
"rrf": 0.03151,
"rk": 7.53,
"kept": true
},
{
"id": "services-guide@1#8a1ae7a0#c003",
"dr": 3,
"ds": 0.651,
"br": 2,
"bs": 3.34,
"rrf": 0.032,
"rk": 1.63,
"kept": true
},
{
"id": "services-guide@1#8a1ae7a0#c004",
"dr": 5,
"ds": 0.627,
"br": 3,
"bs": 3.11,
"rrf": 0.03126,
"rk": 0.17,
"kept": true
},
{
"id": "pricing-rate-card@1#03b1d5d2#c005",
"dr": 8,
"ds": 0.595,
"br": 11,
"bs": 0.82,
"rrf": 0.02879,
"rk": -2.98,
"kept": true
},
{
"id": "pricing-rate-card@1#03b1d5d2#c006",
"dr": 9,
"ds": 0.591,
"br": 13,
"bs": 0.66,
"rrf": 0.02819,
"rk": -6.66,
"kept": false
},
{
"id": "pricing-rate-card@1#03b1d5d2#c003",
"dr": 6,
"ds": 0.619,
"br": 6,
"bs": 1.19,
"rrf": 0.0303,
"rk": -7.59,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c003",
"dr": 16,
"ds": 0.559,
"br": 14,
"bs": 0.63,
"rrf": 0.02667,
"rk": -7.68,
"kept": false
},
{
"id": "pricing-rate-card@1#03b1d5d2#c001",
"dr": 4,
"ds": 0.635,
"br": 10,
"bs": 0.85,
"rrf": 0.02991,
"rk": -8.03,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c002",
"dr": 7,
"ds": 0.603,
"br": 12,
"bs": 0.68,
"rrf": 0.02881,
"rk": -8.51,
"kept": false
},
{
"id": "pricing-rate-card@1#03b1d5d2#c004",
"dr": 10,
"ds": 0.588,
"br": null,
"bs": null,
"rrf": 0.01429,
"rk": -9.32,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c005",
"dr": 15,
"ds": 0.559,
"br": 7,
"bs": 1.1,
"rrf": 0.02826,
"rk": -10.03,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c002",
"dr": 11,
"ds": 0.582,
"br": 8,
"bs": 1.01,
"rrf": 0.02879,
"rk": -10.33,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c006",
"dr": 12,
"ds": 0.578,
"br": 9,
"bs": 0.85,
"rrf": 0.02838,
"rk": -10.43,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c002",
"dr": 13,
"ds": 0.562,
"br": null,
"bs": null,
"rrf": 0.0137,
"rk": -11.41,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c007",
"dr": null,
"ds": null,
"br": 4,
"bs": 2.98,
"rrf": 0.01562,
"rk": -11.44,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c001",
"dr": 14,
"ds": 0.56,
"br": null,
"bs": null,
"rrf": 0.01351,
"rk": -11.44,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c004",
"dr": 19,
"ds": 0.546,
"br": null,
"bs": null,
"rrf": 0.01266,
"rk": -11.45,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c009",
"dr": 17,
"ds": 0.551,
"br": null,
"bs": null,
"rrf": 0.01299,
"rk": -11.47,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c001",
"dr": 18,
"ds": 0.551,
"br": null,
"bs": null,
"rrf": 0.01282,
"rk": -11.48,
"kept": false
}
]
},
{
"key": "price",
"q": "What does the Growth Retainer cost?",
"mode": "current",
"status": "answered_with_conflict",
"stage": null,
"looked_back": false,
"degraded": "",
"message": "",
"seconds": {
"search": 0.32,
"model": 1.02
},
"notices": [
"Growth Retainer monthly price: updated from $3,500 per month (version 1) to $4,500 per month (version 2), effective 1 December 2026.",
"Growth Retainer monthly price: Client FAQs still says $3,500 per month. Pricing Rate Card is the authority and says $4,500 per month."
],
"prompt": "<passage id=\"p1\">\n[Client FAQs | v1 | effective 2026-01-01 | Section: Which plan do most clients choose?]\nMost clients choose the Growth Retainer. The Growth Retainer costs $3,500 per month and covers SEO,\ncontent and paid advertising together.\n</passage>\n<passage id=\"p2\">\n[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Monthly retainers]\nStarter Retainer. Monthly price: $1,500. Setup fee: $500. Minimum term: 3 months.\nGrowth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.\nScale Retainer. Monthly price: $7,500. Setup fee: $2,000. Minimum term: 12 months.\n</passage>\n<passage id=\"p3\">\n[Services Guide | v1 | effective 2026-01-01 | Section: Growth Retainer]\nFor companies ready to bring in enquiries every week. It covers technical and on-page\nSEO for up to 30 pages, four blog articles a month, and management of Google Ads and\nMeta Ads.\nGrowth clients also get landing page testing and a strategy call every two weeks.\nAdvertising spend is paid directly to the platforms and is not part of the retainer.\n</passage>\n<passage id=\"p4\">\n[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Pricing Rate Card]\nPrices for all retainers and one-off services, in force from 1 December 2026. This version replaces\nversion 1. Only the Growth Retainer price has changed.\n</passage>\n<passage id=\"p5\">\n[Services Guide | v1 | effective 2026-01-01 | Section: Scale Retainer]\nFor teams running campaigns in several markets. It includes everything in the Growth\nRetainer, with eight blog articles a month, a dedicated account manager, a live reporting\ndashboard and a weekly strategy call.\n</passage>\n<note>Growth Retainer monthly price: Client FAQs still says $3,500 per month. Pricing Rate Card is the authority and says $4,500 per month. Priority source: p2</note>\nQuestion: What does the Growth Retainer cost?",
"raw": {
"claims": [
{
"text": "The Growth Retainer has a monthly price of $4,500.",
"chunk_id": "p2",
"quote": "Growth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months."
}
],
"evidence_sufficient": true
},
"claims": [
{
"text": "The Growth Retainer has a monthly price of $4,500.",
"quote": "Growth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.",
"citation": "[02_Pricing_v2.pdf | Page 1 | Section: Monthly retainers]",
"chunk_id": "pricing-rate-card@2#9906b9b4#c002"
}
],
"dropped": [],
"hits": [
{
"id": "client-faqs@1#a8ac84c3#c002",
"dr": 1,
"ds": 0.711,
"br": 1,
"bs": 6.34,
"rrf": 0.03279,
"rk": 9.55,
"kept": true
},
{
"id": "pricing-rate-card@2#9906b9b4#c002",
"dr": 2,
"ds": 0.684,
"br": 6,
"bs": 2.27,
"rrf": 0.03128,
"rk": 7.51,
"kept": true
},
{
"id": "services-guide@1#8a1ae7a0#c003",
"dr": 4,
"ds": 0.651,
"br": 3,
"bs": 2.72,
"rrf": 0.0315,
"rk": 1.63,
"kept": true
},
{
"id": "pricing-rate-card@2#9906b9b4#c001",
"dr": 3,
"ds": 0.67,
"br": 4,
"bs": 2.47,
"rrf": 0.0315,
"rk": 1.41,
"kept": true
},
{
"id": "services-guide@1#8a1ae7a0#c004",
"dr": 5,
"ds": 0.627,
"br": 5,
"bs": 2.47,
"rrf": 0.03077,
"rk": 0.17,
"kept": true
},
{
"id": "pricing-rate-card@2#9906b9b4#c005",
"dr": 8,
"ds": 0.594,
"br": 11,
"bs": 0.51,
"rrf": 0.02879,
"rk": -3.01,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c006",
"dr": 9,
"ds": 0.592,
"br": 13,
"bs": 0.42,
"rrf": 0.02819,
"rk": -6.67,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c003",
"dr": 6,
"ds": 0.618,
"br": 7,
"bs": 0.75,
"rrf": 0.03008,
"rk": -7.61,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c003",
"dr": 16,
"ds": 0.559,
"br": 14,
"bs": 0.4,
"rrf": 0.02667,
"rk": -7.68,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c002",
"dr": 7,
"ds": 0.603,
"br": 12,
"bs": 0.43,
"rrf": 0.02881,
"rk": -8.51,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c004",
"dr": 10,
"ds": 0.587,
"br": null,
"bs": null,
"rrf": 0.01429,
"rk": -9.31,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c005",
"dr": 15,
"ds": 0.559,
"br": 8,
"bs": 0.69,
"rrf": 0.02804,
"rk": -10.03,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c002",
"dr": 11,
"ds": 0.582,
"br": 9,
"bs": 0.63,
"rrf": 0.02858,
"rk": -10.33,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c006",
"dr": 12,
"ds": 0.578,
"br": 10,
"bs": 0.53,
"rrf": 0.02817,
"rk": -10.43,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c002",
"dr": 13,
"ds": 0.562,
"br": null,
"bs": null,
"rrf": 0.0137,
"rk": -11.41,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c007",
"dr": null,
"ds": null,
"br": 2,
"bs": 3.15,
"rrf": 0.01613,
"rk": -11.44,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c001",
"dr": 14,
"ds": 0.56,
"br": null,
"bs": null,
"rrf": 0.01351,
"rk": -11.44,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c004",
"dr": 19,
"ds": 0.546,
"br": null,
"bs": null,
"rrf": 0.01266,
"rk": -11.45,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c009",
"dr": 17,
"ds": 0.551,
"br": null,
"bs": null,
"rrf": 0.01299,
"rk": -11.47,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c001",
"dr": 18,
"ds": 0.551,
"br": null,
"bs": null,
"rrf": 0.01282,
"rk": -11.48,
"kept": false
}
]
},
{
"key": "pause",
"q": "Could we take a break from our retainer for a couple of months?",
"mode": "current",
"status": "answered",
"stage": null,
"looked_back": false,
"degraded": "",
"message": "",
"seconds": {
"search": 0.37,
"model": 0.95
},
"notices": [],
"prompt": "<passage id=\"p1\">\n[Client Policies | v1 | effective 2026-01-01 | Section: Pausing a retainer]\nA retainer can be paused once a year for up to 60 days, with 15 days of notice. Paused\nmonths do not count towards the minimum term.\n</passage>\n<passage id=\"p2\">\n[Client Policies | v1 | effective 2026-01-01 | Section: Cancelling a retainer]\nA retainer can be cancelled once its minimum term is complete, with 30 days of written\nnotice. Send the notice by email to your account contact.\nIf a client cancels during the minimum term, the remaining months are still payable.\n</passage>\n<passage id=\"p3\">\n[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Monthly retainers]\nAfter the minimum term, a retainer continues month to month until it is cancelled.\n</passage>\n<passage id=\"p4\">\n[Client Policies | v1 | effective 2026-01-01 | Section: Refunds]\nThe setup fee can be refunded in full within 14 days of signing, provided that work has not\nstarted. Monthly retainer fees are not refundable once the month has begun.\nFor website projects, completed stages are not refundable. Stages that have not started\nare not charged.\n</passage>\n<passage id=\"p5\">\n[Services Guide | v1 | effective 2026-01-01 | Section: Growth Retainer]\nFor companies ready to bring in enquiries every week. It covers technical and on-page\nSEO for up to 30 pages, four blog articles a month, and management of Google Ads and\nMeta Ads.\nGrowth clients also get landing page testing and a strategy call every two weeks.\nAdvertising spend is paid directly to the platforms and is not part of the retainer.\n</passage>\nQuestion: Could we take a break from our retainer for a couple of months?",
"raw": {
"claims": [
{
"text": "A retainer can be paused once a year for up to 60 days, with 15 days of notice.",
"chunk_id": "p1",
"quote": "A retainer can be paused once a year for up to 60 days, with 15 days of notice."
}
],
"evidence_sufficient": true
},
"claims": [
{
"text": "A retainer can be paused once a year for up to 60 days, with 15 days of notice.",
"quote": "A retainer can be paused once a year for up to 60 days, with 15 days of notice.",
"citation": "[03_Policies.pdf | Page 1 | Section: Pausing a retainer]",
"chunk_id": "client-policies@1#c6c03a47#c005"
}
],
"dropped": [],
"hits": [
{
"id": "client-policies@1#c6c03a47#c005",
"dr": 1,
"ds": 0.708,
"br": 8,
"bs": 1.28,
"rrf": 0.0311,
"rk": 0.57,
"kept": true
},
{
"id": "client-policies@1#c6c03a47#c002",
"dr": 2,
"ds": 0.672,
"br": 12,
"bs": 1.15,
"rrf": 0.03002,
"rk": -1.5,
"kept": true
},
{
"id": "pricing-rate-card@2#9906b9b4#c003",
"dr": 3,
"ds": 0.655,
"br": 6,
"bs": 1.64,
"rrf": 0.03102,
"rk": -5.93,
"kept": true
},
{
"id": "client-policies@1#c6c03a47#c003",
"dr": 15,
"ds": 0.574,
"br": 15,
"bs": 0.87,
"rrf": 0.02667,
"rk": -6.77,
"kept": true
},
{
"id": "services-guide@1#8a1ae7a0#c003",
"dr": 10,
"ds": 0.581,
"br": 13,
"bs": 0.97,
"rrf": 0.02798,
"rk": -7.53,
"kept": true
},
{
"id": "pricing-rate-card@2#9906b9b4#c002",
"dr": 4,
"ds": 0.619,
"br": 7,
"bs": 1.59,
"rrf": 0.03055,
"rk": -8.01,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c002",
"dr": 8,
"ds": 0.588,
"br": 11,
"bs": 1.17,
"rrf": 0.02879,
"rk": -8.23,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c004",
"dr": 9,
"ds": 0.585,
"br": 10,
"bs": 1.2,
"rrf": 0.02878,
"rk": -9.11,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c002",
"dr": 5,
"ds": 0.606,
"br": 9,
"bs": 1.25,
"rrf": 0.02988,
"rk": -9.52,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c008",
"dr": 12,
"ds": 0.576,
"br": null,
"bs": null,
"rrf": 0.01389,
"rk": -9.59,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c006",
"dr": 18,
"ds": 0.568,
"br": 20,
"bs": 0.53,
"rrf": 0.02532,
"rk": -10.14,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c004",
"dr": 13,
"ds": 0.575,
"br": 19,
"bs": 0.56,
"rrf": 0.02636,
"rk": -10.28,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c004",
"dr": 6,
"ds": 0.594,
"br": 18,
"bs": 0.59,
"rrf": 0.02797,
"rk": -10.3,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c001",
"dr": 7,
"ds": 0.589,
"br": 16,
"bs": 0.66,
"rrf": 0.02808,
"rk": -10.72,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c003",
"dr": null,
"ds": null,
"br": 1,
"bs": 2.68,
"rrf": 0.01639,
"rk": -10.73,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c002",
"dr": null,
"ds": null,
"br": 2,
"bs": 2.37,
"rrf": 0.01613,
"rk": -11.1,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c005",
"dr": null,
"ds": null,
"br": 5,
"bs": 1.68,
"rrf": 0.01538,
"rk": -11.13,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c008",
"dr": 20,
"ds": 0.556,
"br": 3,
"bs": 2.33,
"rrf": 0.02837,
"rk": -11.27,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c004",
"dr": null,
"ds": null,
"br": 4,
"bs": 2.29,
"rrf": 0.01562,
"rk": -11.32,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c009",
"dr": 11,
"ds": 0.578,
"br": null,
"bs": null,
"rrf": 0.01408,
"rk": -11.39,
"kept": false
}
]
},
{
"key": "past",
"q": "What was the previous price of the Growth Retainer?",
"mode": "current",
"status": "answered",
"stage": null,
"looked_back": true,
"degraded": "",
"message": "",
"seconds": {
"search": 0.36,
"model": 1.08
},
"notices": [
"Growth Retainer monthly price: updated from $3,500 per month (version 1) to $4,500 per month (version 2), effective 1 December 2026."
],
"prompt": "<passage id=\"p1\">\n[Client FAQs | v1 | effective 2026-01-01 | Section: Which plan do most clients choose?]\nMost clients choose the Growth Retainer. The Growth Retainer costs $3,500 per month and covers SEO,\ncontent and paid advertising together.\n</passage>\n<passage id=\"p2\">\n[Pricing Rate Card | v1 | effective 2026-01-01 | Section: Monthly retainers]\nStarter Retainer. Monthly price: $1,500. Setup fee: $500. Minimum term: 3 months.\nGrowth Retainer. Monthly price: $3,500. Setup fee: $1,000. Minimum term: 6 months.\nScale Retainer. Monthly price: $7,500. Setup fee: $2,000. Minimum term: 12 months.\n</passage>\n<passage id=\"p3\">\n[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Monthly retainers]\nStarter Retainer. Monthly price: $1,500. Setup fee: $500. Minimum term: 3 months.\nGrowth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.\nScale Retainer. Monthly price: $7,500. Setup fee: $2,000. Minimum term: 12 months.\n</passage>\n<passage id=\"p4\">\n[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Pricing Rate Card]\nPrices for all retainers and one-off services, in force from 1 December 2026. This version replaces\nversion 1. Only the Growth Retainer price has changed.\n</passage>\n<passage id=\"p5\">\n[Services Guide | v1 | effective 2026-01-01 | Section: Growth Retainer]\nFor companies ready to bring in enquiries every week. It covers technical and on-page\nSEO for up to 30 pages, four blog articles a month, and management of Google Ads and\nMeta Ads.\nGrowth clients also get landing page testing and a strategy call every two weeks.\nAdvertising spend is paid directly to the platforms and is not part of the retainer.\n</passage>\n<note>Growth Retainer monthly price: updated from $3,500 per month (version 1) to $4,500 per month (version 2), effective 1 December 2026. Priority source: p2</note>\nQuestion: What was the previous price of the Growth Retainer?",
"raw": {
"claims": [
{
"text": "The previous monthly price of the Growth Retainer was $3,500.",
"chunk_id": "p2",
"quote": "Growth Retainer. Monthly price: $3,500. Setup fee: $1,000. Minimum term: 6 months."
}
],
"evidence_sufficient": true
},
"claims": [
{
"text": "The previous monthly price of the Growth Retainer was $3,500.",
"quote": "Growth Retainer. Monthly price: $3,500. Setup fee: $1,000. Minimum term: 6 months.",
"citation": "[02_Pricing_v1.pdf | Page 1 | Section: Monthly retainers]",
"chunk_id": "pricing-rate-card@1#03b1d5d2#c002"
}
],
"dropped": [],
"hits": [
{
"id": "client-faqs@1#a8ac84c3#c002",
"dr": 2,
"ds": 0.682,
"br": 4,
"bs": 3.37,
"rrf": 0.03175,
"rk": 5.42,
"kept": true
},
{
"id": "pricing-rate-card@1#03b1d5d2#c002",
"dr": 4,
"ds": 0.665,
"br": 2,
"bs": 4.33,
"rrf": 0.03175,
"rk": 5.07,
"kept": true
},
{
"id": "pricing-rate-card@2#9906b9b4#c002",
"dr": 3,
"ds": 0.667,
"br": 3,
"bs": 4.33,
"rrf": 0.03175,
"rk": 5.04,
"kept": true
},
{
"id": "pricing-rate-card@2#9906b9b4#c001",
"dr": 1,
"ds": 0.691,
"br": 1,
"bs": 4.44,
"rrf": 0.03279,
"rk": 0.99,
"kept": true
},
{
"id": "services-guide@1#8a1ae7a0#c003",
"dr": 6,
"ds": 0.629,
"br": 5,
"bs": 2.72,
"rrf": 0.03054,
"rk": -2.34,
"kept": true
},
{
"id": "services-guide@1#8a1ae7a0#c004",
"dr": 9,
"ds": 0.609,
"br": 6,
"bs": 2.47,
"rrf": 0.02964,
"rk": -3.2,
"kept": false
},
{
"id": "pricing-rate-card@1#03b1d5d2#c005",
"dr": 10,
"ds": 0.59,
"br": 18,
"bs": 0.51,
"rrf": 0.02711,
"rk": -4.47,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c005",
"dr": 12,
"ds": 0.589,
"br": 19,
"bs": 0.51,
"rrf": 0.02655,
"rk": -4.48,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c006",
"dr": 16,
"ds": 0.575,
"br": 11,
"bs": 1.67,
"rrf": 0.02724,
"rk": -7.0,
"kept": false
},
{
"id": "pricing-rate-card@1#03b1d5d2#c006",
"dr": 17,
"ds": 0.575,
"br": 10,
"bs": 1.67,
"rrf": 0.02727,
"rk": -7.01,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c003",
"dr": 8,
"ds": 0.62,
"br": 14,
"bs": 0.75,
"rrf": 0.02822,
"rk": -7.22,
"kept": false
},
{
"id": "pricing-rate-card@1#03b1d5d2#c003",
"dr": 7,
"ds": 0.621,
"br": 13,
"bs": 0.75,
"rrf": 0.02862,
"rk": -7.23,
"kept": false
},
{
"id": "pricing-rate-card@1#03b1d5d2#c001",
"dr": 5,
"ds": 0.634,
"br": 7,
"bs": 2.13,
"rrf": 0.03031,
"rk": -7.25,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c004",
"dr": 15,
"ds": 0.579,
"br": 9,
"bs": 2.12,
"rrf": 0.02783,
"rk": -9.8,
"kept": false
},
{
"id": "pricing-rate-card@1#03b1d5d2#c004",
"dr": 14,
"ds": 0.581,
"br": 8,
"bs": 2.12,
"rrf": 0.02822,
"rk": -9.82,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c002",
"dr": 11,
"ds": 0.589,
"br": 20,
"bs": 0.43,
"rrf": 0.02658,
"rk": -10.35,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c005",
"dr": null,
"ds": null,
"br": 15,
"bs": 0.69,
"rrf": 0.01333,
"rk": -10.86,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c002",
"dr": 13,
"ds": 0.588,
"br": 16,
"bs": 0.63,
"rrf": 0.02686,
"rk": -10.88,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c006",
"dr": 19,
"ds": 0.563,
"br": 17,
"bs": 0.53,
"rrf": 0.02565,
"rk": -11.05,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c001",
"dr": null,
"ds": null,
"br": 12,
"bs": 1.45,
"rrf": 0.01389,
"rk": -11.39,
"kept": false
}
]
},
{
"key": "hardware",
"q": "Can you recommend a good dentist near me?",
"mode": "current",
"status": "insufficient_evidence",
"stage": "relevance",
"looked_back": false,
"degraded": "",
"message": "",
"seconds": {
"search": 0.27
},
"notices": [],
"prompt": null,
"raw": null,
"claims": [],
"dropped": [],
"hits": [
{
"id": "pricing-rate-card@2#9906b9b4#c002",
"dr": 4,
"ds": 0.528,
"br": null,
"bs": null,
"rrf": 0.01562,
"rk": -11.16,
"kept": true
},
{
"id": "pricing-rate-card@2#9906b9b4#c004",
"dr": 11,
"ds": 0.514,
"br": null,
"bs": null,
"rrf": 0.01408,
"rk": -11.24,
"kept": true
},
{
"id": "onboarding-guide@1#00acb3a8#c004",
"dr": 18,
"ds": 0.506,
"br": null,
"bs": null,
"rrf": 0.01282,
"rk": -11.31,
"kept": true
},
{
"id": "client-faqs@1#a8ac84c3#c004",
"dr": 17,
"ds": 0.506,
"br": null,
"bs": null,
"rrf": 0.01299,
"rk": -11.33,
"kept": true
},
{
"id": "onboarding-guide@1#00acb3a8#c002",
"dr": 16,
"ds": 0.507,
"br": null,
"bs": null,
"rrf": 0.01316,
"rk": -11.33,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c006",
"dr": 3,
"ds": 0.528,
"br": null,
"bs": null,
"rrf": 0.01587,
"rk": -11.34,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c005",
"dr": 15,
"ds": 0.507,
"br": null,
"bs": null,
"rrf": 0.01333,
"rk": -11.36,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c010",
"dr": 14,
"ds": 0.511,
"br": null,
"bs": null,
"rrf": 0.01351,
"rk": -11.37,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c001",
"dr": 12,
"ds": 0.514,
"br": null,
"bs": null,
"rrf": 0.01389,
"rk": -11.37,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c001",
"dr": 8,
"ds": 0.519,
"br": null,
"bs": null,
"rrf": 0.01471,
"rk": -11.38,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c001",
"dr": 9,
"ds": 0.518,
"br": null,
"bs": null,
"rrf": 0.01449,
"rk": -11.38,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c001",
"dr": 1,
"ds": 0.549,
"br": null,
"bs": null,
"rrf": 0.01639,
"rk": -11.38,
"kept": true
},
{
"id": "onboarding-guide@1#00acb3a8#c005",
"dr": 2,
"ds": 0.534,
"br": null,
"bs": null,
"rrf": 0.01613,
"rk": -11.38,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c003",
"dr": 13,
"ds": 0.512,
"br": null,
"bs": null,
"rrf": 0.0137,
"rk": -11.38,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c002",
"dr": 5,
"ds": 0.527,
"br": null,
"bs": null,
"rrf": 0.01538,
"rk": -11.39,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c007",
"dr": 20,
"ds": 0.505,
"br": null,
"bs": null,
"rrf": 0.0125,
"rk": -11.39,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c008",
"dr": 10,
"ds": 0.516,
"br": null,
"bs": null,
"rrf": 0.01429,
"rk": -11.4,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c006",
"dr": 6,
"ds": 0.525,
"br": null,
"bs": null,
"rrf": 0.01515,
"rk": -11.4,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c003",
"dr": 19,
"ds": 0.505,
"br": null,
"bs": null,
"rrf": 0.01266,
"rk": -11.4,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c006",
"dr": 7,
"ds": 0.524,
"br": null,
"bs": null,
"rrf": 0.01493,
"rk": -11.42,
"kept": false
}
]
},
{
"key": "guarantee",
"q": "Do you offer a money-back guarantee if our traffic does not grow?",
"mode": "current",
"status": "insufficient_evidence",
"stage": "sufficiency",
"looked_back": false,
"degraded": "",
"message": "",
"seconds": {
"search": 0.29,
"model": 0.78
},
"notices": [],
"prompt": "<passage id=\"p1\">\n[Services Guide | v1 | effective 2026-01-01 | Section: Work we do not take on]\nWe do not run gambling, tobacco or political campaigns, and we do not buy followers,\nreviews or backlinks.\n</passage>\n<passage id=\"p2\">\n[Client FAQs | v1 | effective 2026-01-01 | Section: Which plan do most clients choose?]\nMost clients choose the Growth Retainer. The Growth Retainer costs $3,500 per month and covers SEO,\ncontent and paid advertising together.\n</passage>\n<passage id=\"p3\">\n[Client FAQs | v1 | effective 2026-01-01 | Section: How soon will I see results?]\nPaid advertising usually brings enquiries within the first month. SEO takes longer, and most clients see\nclear movement after three to six months. We do not guarantee search rankings.\n</passage>\n<passage id=\"p4\">\n[Client Policies | v1 | effective 2026-01-01 | Section: Raising a concern]\nTell your account contact first. If the matter is not settled within 5 working days, it goes to\nthe head of client services, who replies within 2 working days.\n</passage>\n<passage id=\"p5\">\n[Client FAQs | v1 | effective 2026-01-01 | Section: How do you report results?]\nYou receive a report in the first week of each month. It shows traffic, enquiries, cost per enquiry and the\nwork planned next.\n</passage>\nQuestion: Do you offer a money-back guarantee if our traffic does not grow?",
"raw": {
"claims": [],
"evidence_sufficient": false
},
"claims": [],
"dropped": [],
"hits": [
{
"id": "services-guide@1#8a1ae7a0#c008",
"dr": 5,
"ds": 0.656,
"br": 5,
"bs": 2.28,
"rrf": 0.03077,
"rk": -10.6,
"kept": true
},
{
"id": "client-faqs@1#a8ac84c3#c002",
"dr": 4,
"ds": 0.657,
"br": null,
"bs": null,
"rrf": 0.01562,
"rk": -10.85,
"kept": true
},
{
"id": "client-faqs@1#a8ac84c3#c003",
"dr": 1,
"ds": 0.711,
"br": 1,
"bs": 4.43,
"rrf": 0.03279,
"rk": -10.91,
"kept": true
},
{
"id": "client-policies@1#c6c03a47#c010",
"dr": null,
"ds": null,
"br": 3,
"bs": 3.3,
"rrf": 0.01587,
"rk": -11.04,
"kept": true
},
{
"id": "client-faqs@1#a8ac84c3#c007",
"dr": 3,
"ds": 0.667,
"br": 2,
"bs": 3.73,
"rrf": 0.032,
"rk": -11.16,
"kept": true
},
{
"id": "services-guide@1#8a1ae7a0#c003",
"dr": 6,
"ds": 0.654,
"br": 14,
"bs": 0.98,
"rrf": 0.02867,
"rk": -11.18,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c003",
"dr": 2,
"ds": 0.668,
"br": 4,
"bs": 2.29,
"rrf": 0.03175,
"rk": -11.32,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c004",
"dr": 8,
"ds": 0.625,
"br": null,
"bs": null,
"rrf": 0.01471,
"rk": -11.35,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c008",
"dr": 20,
"ds": 0.604,
"br": 11,
"bs": 1.21,
"rrf": 0.02658,
"rk": -11.37,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c004",
"dr": 13,
"ds": 0.614,
"br": null,
"bs": null,
"rrf": 0.0137,
"rk": -11.37,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c005",
"dr": null,
"ds": null,
"br": 10,
"bs": 1.34,
"rrf": 0.01429,
"rk": -11.4,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c007",
"dr": 11,
"ds": 0.619,
"br": null,
"bs": null,
"rrf": 0.01408,
"rk": -11.41,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c005",
"dr": 9,
"ds": 0.62,
"br": null,
"bs": null,
"rrf": 0.01449,
"rk": -11.41,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c002",
"dr": null,
"ds": null,
"br": 8,
"bs": 1.9,
"rrf": 0.01471,
"rk": -11.41,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c001",
"dr": 10,
"ds": 0.619,
"br": null,
"bs": null,
"rrf": 0.01429,
"rk": -11.41,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c004",
"dr": null,
"ds": null,
"br": 7,
"bs": 2.06,
"rrf": 0.01493,
"rk": -11.42,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c006",
"dr": 12,
"ds": 0.617,
"br": null,
"bs": null,
"rrf": 0.01389,
"rk": -11.42,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c008",
"dr": null,
"ds": null,
"br": 6,
"bs": 2.22,
"rrf": 0.01515,
"rk": -11.43,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c002",
"dr": 7,
"ds": 0.632,
"br": 12,
"bs": 1.17,
"rrf": 0.02881,
"rk": -11.45,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c003",
"dr": null,
"ds": null,
"br": 9,
"bs": 1.68,
"rrf": 0.01449,
"rk": -11.46,
"kept": false
}
]
},
{
"key": "included",
"q": "What is included in the Growth Retainer?",
"mode": "current",
"status": "answered",
"stage": null,
"looked_back": false,
"degraded": "",
"message": "",
"seconds": {
"search": 0.35,
"model": 1.18
},
"notices": [],
"prompt": "<passage id=\"p1\">\n[Services Guide | v1 | effective 2026-01-01 | Section: Scale Retainer]\nFor teams running campaigns in several markets. It includes everything in the Growth\nRetainer, with eight blog articles a month, a dedicated account manager, a live reporting\ndashboard and a weekly strategy call.\n</passage>\n<passage id=\"p2\">\n[Services Guide | v1 | effective 2026-01-01 | Section: Growth Retainer]\nFor companies ready to bring in enquiries every week. It covers technical and on-page\nSEO for up to 30 pages, four blog articles a month, and management of Google Ads and\nMeta Ads.\nGrowth clients also get landing page testing and a strategy call every two weeks.\nAdvertising spend is paid directly to the platforms and is not part of the retainer.\n</passage>\n<passage id=\"p3\">\n[Client FAQs | v1 | effective 2026-01-01 | Section: Which plan do most clients choose?]\nMost clients choose the Growth Retainer. The Growth Retainer costs $3,500 per month and covers SEO,\ncontent and paid advertising together.\n</passage>\n<passage id=\"p4\">\n[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Monthly retainers]\nStarter Retainer. Monthly price: $1,500. Setup fee: $500. Minimum term: 3 months.\nGrowth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.\nScale Retainer. Monthly price: $7,500. Setup fee: $2,000. Minimum term: 12 months.\n</passage>\n<passage id=\"p5\">\n[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Pricing Rate Card]\nPrices for all retainers and one-off services, in force from 1 December 2026. This version replaces\nversion 1. Only the Growth Retainer price has changed.\n</passage>\nQuestion: What is included in the Growth Retainer?",
"raw": {
"claims": [
{
"text": "The Growth Retainer covers technical and on-page SEO for up to 30 pages, four blog articles a month, and management of Google Ads and Meta Ads.",
"chunk_id": "p2",
"quote": "It covers technical and on-page SEO for up to 30 pages, four blog articles a month, and management of Google Ads and Meta Ads."
},
{
"text": "Growth clients also get landing page testing and a strategy call every two weeks.",
"chunk_id": "p2",
"quote": "Growth clients also get landing page testing and a strategy call every two weeks."
}
],
"evidence_sufficient": true
},
"claims": [
{
"text": "The Growth Retainer covers technical and on-page SEO for up to 30 pages, four blog articles a month, and management of Google Ads and Meta Ads.",
"quote": "It covers technical and on-page SEO for up to 30 pages, four blog articles a month, and management of Google Ads and Meta Ads.",
"citation": "[01_Services.pdf | Page 1 | Section: Growth Retainer]",
"chunk_id": "services-guide@1#8a1ae7a0#c003"
},
{
"text": "Growth clients also get landing page testing and a strategy call every two weeks.",
"quote": "Growth clients also get landing page testing and a strategy call every two weeks.",
"citation": "[01_Services.pdf | Page 1 | Section: Growth Retainer]",
"chunk_id": "services-guide@1#8a1ae7a0#c003"
}
],
"dropped": [],
"hits": [
{
"id": "services-guide@1#8a1ae7a0#c004",
"dr": 3,
"ds": 0.662,
"br": 4,
"bs": 2.47,
"rrf": 0.0315,
"rk": 7.13,
"kept": true
},
{
"id": "services-guide@1#8a1ae7a0#c003",
"dr": 1,
"ds": 0.684,
"br": 2,
"bs": 2.72,
"rrf": 0.03252,
"rk": 5.61,
"kept": true
},
{
"id": "client-faqs@1#a8ac84c3#c002",
"dr": 2,
"ds": 0.681,
"br": 1,
"bs": 3.37,
"rrf": 0.03252,
"rk": 2.52,
"kept": true
},
{
"id": "pricing-rate-card@2#9906b9b4#c002",
"dr": 4,
"ds": 0.646,
"br": 5,
"bs": 2.27,
"rrf": 0.03101,
"rk": -1.19,
"kept": true
},
{
"id": "pricing-rate-card@2#9906b9b4#c001",
"dr": 5,
"ds": 0.639,
"br": 3,
"bs": 2.47,
"rrf": 0.03126,
"rk": -1.81,
"kept": true
},
{
"id": "services-guide@1#8a1ae7a0#c002",
"dr": 6,
"ds": 0.632,
"br": 11,
"bs": 0.43,
"rrf": 0.02924,
"rk": -5.05,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c006",
"dr": 18,
"ds": 0.552,
"br": 12,
"bs": 0.42,
"rrf": 0.02671,
"rk": -8.35,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c003",
"dr": 7,
"ds": 0.588,
"br": 6,
"bs": 0.75,
"rrf": 0.03008,
"rk": -8.48,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c006",
"dr": 8,
"ds": 0.577,
"br": 9,
"bs": 0.53,
"rrf": 0.0292,
"rk": -8.81,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c005",
"dr": 11,
"ds": 0.568,
"br": 7,
"bs": 0.69,
"rrf": 0.02901,
"rk": -9.74,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c002",
"dr": 9,
"ds": 0.574,
"br": 8,
"bs": 0.63,
"rrf": 0.0292,
"rk": -10.24,
"kept": false
},
{
"id": "services-guide@1#8a1ae7a0#c001",
"dr": 17,
"ds": 0.554,
"br": null,
"bs": null,
"rrf": 0.01299,
"rk": -10.55,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c003",
"dr": 12,
"ds": 0.565,
"br": 13,
"bs": 0.4,
"rrf": 0.02759,
"rk": -10.56,
"kept": false
},
{
"id": "pricing-rate-card@2#9906b9b4#c005",
"dr": null,
"ds": null,
"br": 10,
"bs": 0.51,
"rrf": 0.01429,
"rk": -10.81,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c004",
"dr": 14,
"ds": 0.557,
"br": null,
"bs": null,
"rrf": 0.01351,
"rk": -11.43,
"kept": false
},
{
"id": "client-faqs@1#a8ac84c3#c001",
"dr": 16,
"ds": 0.555,
"br": null,
"bs": null,
"rrf": 0.01316,
"rk": -11.43,
"kept": false
},
{
"id": "client-policies@1#c6c03a47#c001",
"dr": 15,
"ds": 0.557,
"br": null,
"bs": null,
"rrf": 0.01333,
"rk": -11.44,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c002",
"dr": 13,
"ds": 0.562,
"br": null,
"bs": null,
"rrf": 0.0137,
"rk": -11.44,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c001",
"dr": 19,
"ds": 0.552,
"br": null,
"bs": null,
"rrf": 0.01266,
"rk": -11.45,
"kept": false
},
{
"id": "onboarding-guide@1#00acb3a8#c006",
"dr": 10,
"ds": 0.571,
"br": null,
"bs": null,
"rrf": 0.01429,
"rk": -11.45,
"kept": false
}
]
}
],
"ingest": {
"file": "02_Pricing_v2.pdf",
"size": 69421,
"sha": "9906b9b481c0e35c7479cf00697572115f91e79645d0b76dcb904f6bbe1c1a67",
"raw": "Juniper Lane Digital. Synthetic sample document, invented for a demonstration. Page 1\nPricing Rate Card\nDocument ID: pricing-rate-card\nTitle: Pricing Rate Card\nCategory: pricing\nVersion: 2\nEffective date: 2026-12-01\nPrices for all retainers and one-off services, in force from 1 December 2026. This version replaces\nversion 1. Only the Growth Retainer price has changed.\nMonthly retainers\nPlan\nMonthly price\nSetup fee\nMinimum term\nStarter Retainer\n$1,500\n$500\n3 months\nGrowth Retainer\n$4,500\n$1,000\n6 months\nScale Retainer\n$7,500\n$2,000\n12 months\nAfter the minimum term, a retainer continues month to month until it is cancelled.\nOne-off services\nService\nPrice\nDelivery time\nSEO audit\n$1,800\n10 working days\nSingle landing page\n$900\n5 working days\nMarketing website, up to 25\npages\n$14,000\n8 to 12 weeks\nExtra work\nWork outside a retainer or project is charged at $95 per hour. We agree an estimate in writing before\nstarting.\nInvoices and payment\nRetainers are invoiced on the first working day of each month. Website projects are invoiced in two\nparts: 50% at the start and 50% at launch. Payment is due within 15 days.\nAll prices are in US dollars and do not include tax.\n",
"found": {
"doc_id": "pricing-rate-card",
"title": "Pricing Rate Card",
"category": "pricing",
"version": "2",
"effective_date": "2026-12-01"
},
"blocks": [
{
"kind": "text",
"text": "Prices for all retainers and one-off services, in force from 1 December 2026. This version replaces",
"columns": [],
"rows": [],
"page": 1,
"section": "Pricing Rate Card"
},
{
"kind": "text",
"text": "version 1. Only the Growth Retainer price has changed.",
"columns": [],
"rows": [],
"page": 1,
"section": "Pricing Rate Card"
},
{
"kind": "table",
"text": "",
"columns": [
"Plan",
"Monthly price",
"Setup fee",
"Minimum term"
],
"rows": [
[
"Starter Retainer",
"$1,500",
"$500",
"3 months"
],
[
"Growth Retainer",
"$4,500",
"$1,000",
"6 months"
],
[
"Scale Retainer",
"$7,500",
"$2,000",
"12 months"
]
],
"page": 1,
"section": "Monthly retainers"
},
{
"kind": "text",
"text": "After the minimum term, a retainer continues month to month until it is cancelled.",
"columns": [],
"rows": [],
"page": 1,
"section": "Monthly retainers"
},
{
"kind": "table",
"text": "",
"columns": [
"Service",
"Price",
"Delivery time"
],
"rows": [
[
"SEO audit",
"$1,800",
"10 working days"
],
[
"Single landing page",
"$900",
"5 working days"
],
[
"Marketing website, up to 25 pages",
"$14,000",
"8 to 12 weeks"
]
],
"page": 1,
"section": "One-off services"
},
{
"kind": "text",
"text": "Work outside a retainer or project is charged at $95 per hour. We agree an estimate in writing before",
"columns": [],
"rows": [],
"page": 1,
"section": "Extra work"
},
{
"kind": "text",
"text": "starting.",
"columns": [],
"rows": [],
"page": 1,
"section": "Extra work"
},
{
"kind": "text",
"text": "Retainers are invoiced on the first working day of each month. Website projects are invoiced in two",
"columns": [],
"rows": [],
"page": 1,
"section": "Invoices and payment"
},
{
"kind": "text",
"text": "parts: 50% at the start and 50% at launch. Payment is due within 15 days.",
"columns": [],
"rows": [],
"page": 1,
"section": "Invoices and payment"
},
{
"kind": "text",
"text": "All prices are in US dollars and do not include tax.",
"columns": [],
"rows": [],
"page": 1,
"section": "Invoices and payment"
}
],
"chunks": [
{
"id": "pricing-rate-card@2#9906b9b4#c001",
"sec": "Pricing Rate Card",
"type": "text",
"text": "Prices for all retainers and one-off services, in force from 1 December 2026. This version replaces\nversion 1. Only the Growth Retainer price has changed.",
"index": "[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Pricing Rate Card]\nPrices for all retainers and one-off services, in force from 1 December 2026. This version replaces\nversion 1. Only the Growth Retainer price has changed.",
"tokens": 56,
"vec": [
-0.019,
0.026,
-0.006,
-0.144,
-0.001,
0.033,
0.016,
-0.008,
0.002,
-0.007,
-0.012,
-0.026,
-0.009,
-0.019,
0.237,
0.005,
0.028,
0.023,
0.01,
-0.025,
-0.002,
0.034,
0.025,
-0.005
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c002",
"sec": "Monthly retainers",
"type": "table",
"text": "Starter Retainer. Monthly price: $1,500. Setup fee: $500. Minimum term: 3 months.\nGrowth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.\nScale Retainer. Monthly price: $7,500. Setup fee: $2,000. Minimum term: 12 months.",
"index": "[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Monthly retainers]\nStarter Retainer. Monthly price: $1,500. Setup fee: $500. Minimum term: 3 months.\nGrowth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.\nScale Retainer. Monthly price: $7,500. Setup fee: $2,000. Minimum term: 12 months.",
"tokens": 98,
"vec": [
-0.031,
0.015,
0.01,
-0.172,
0.008,
0.032,
0.019,
-0.016,
-0.001,
-0.009,
-0.027,
-0.022,
-0.007,
-0.027,
0.212,
0.011,
0.025,
0.019,
0.027,
-0.037,
-0.006,
0.024,
0.034,
0.009
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c003",
"sec": "Monthly retainers",
"type": "text",
"text": "After the minimum term, a retainer continues month to month until it is cancelled.",
"index": "[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Monthly retainers]\nAfter the minimum term, a retainer continues month to month until it is cancelled.",
"tokens": 39,
"vec": [
-0.035,
0.054,
-0.033,
-0.141,
0.025,
0.03,
0.019,
-0.02,
0.007,
-0.005,
-0.023,
-0.047,
-0.025,
-0.004,
0.193,
0.027,
0.023,
0.021,
-0.009,
-0.039,
-0.025,
0.029,
-0.0,
0.037
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c004",
"sec": "One-off services",
"type": "table",
"text": "SEO audit. Price: $1,800. Delivery time: 10 working days.\nSingle landing page. Price: $900. Delivery time: 5 working days.\nMarketing website, up to 25 pages. Price: $14,000. Delivery time: 8 to 12 weeks.",
"index": "[Pricing Rate Card | v2 | effective 2026-12-01 | Section: One-off services]\nSEO audit. Price: $1,800. Delivery time: 10 working days.\nSingle landing page. Price: $900. Delivery time: 5 working days.\nMarketing website, up to 25 pages. Price: $14,000. Delivery time: 8 to 12 weeks.",
"tokens": 79,
"vec": [
-0.014,
0.011,
-0.001,
-0.181,
0.033,
0.016,
0.014,
-0.003,
-0.029,
-0.044,
-0.016,
-0.031,
0.007,
-0.039,
0.214,
-0.014,
0.021,
-0.007,
0.015,
-0.006,
0.008,
0.015,
0.001,
0.02
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c005",
"sec": "Extra work",
"type": "text",
"text": "Work outside a retainer or project is charged at $95 per hour. We agree an estimate in writing before\nstarting.",
"index": "[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Extra work]\nWork outside a retainer or project is charged at $95 per hour. We agree an estimate in writing before\nstarting.",
"tokens": 45,
"vec": [
0.01,
0.034,
-0.015,
-0.148,
0.019,
0.033,
0.034,
0.002,
0.001,
-0.029,
-0.005,
-0.048,
-0.001,
-0.04,
0.228,
0.031,
0.011,
0.006,
0.012,
-0.006,
-0.013,
0.042,
0.041,
0.004
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c006",
"sec": "Invoices and payment",
"type": "text",
"text": "Retainers are invoiced on the first working day of each month. Website projects are invoiced in two\nparts: 50% at the start and 50% at launch. Payment is due within 15 days.\nAll prices are in US dollars and do not include tax.",
"index": "[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Invoices and payment]\nRetainers are invoiced on the first working day of each month. Website projects are invoiced in two\nparts: 50% at the start and 50% at launch. Payment is due within 15 days.\nAll prices are in US dollars and do not include tax.",
"tokens": 81,
"vec": [
-0.017,
0.025,
0.005,
-0.154,
0.0,
0.011,
0.014,
-0.003,
-0.029,
-0.014,
-0.05,
-0.019,
-0.021,
-0.036,
0.206,
0.012,
0.001,
-0.017,
0.045,
-0.03,
-0.014,
0.014,
0.015,
0.018
]
}
],
"facts": [
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c002",
"entity": "starter",
"label": "Starter Retainer",
"field": "monthly_price",
"value": 1500.0,
"unit": "USD/month",
"raw_text": "Starter Retainer. Monthly price: $1,500"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c002",
"entity": "starter",
"label": "Starter Retainer",
"field": "setup_fee",
"value": 500.0,
"unit": "USD",
"raw_text": "Starter Retainer. Setup fee: $500"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c002",
"entity": "starter",
"label": "Starter Retainer",
"field": "minimum_term",
"value": 3.0,
"unit": "month",
"raw_text": "Starter Retainer. Minimum term: 3 months"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c002",
"entity": "growth",
"label": "Growth Retainer",
"field": "monthly_price",
"value": 4500.0,
"unit": "USD/month",
"raw_text": "Growth Retainer. Monthly price: $4,500"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c002",
"entity": "growth",
"label": "Growth Retainer",
"field": "setup_fee",
"value": 1000.0,
"unit": "USD",
"raw_text": "Growth Retainer. Setup fee: $1,000"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c002",
"entity": "growth",
"label": "Growth Retainer",
"field": "minimum_term",
"value": 6.0,
"unit": "month",
"raw_text": "Growth Retainer. Minimum term: 6 months"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c002",
"entity": "scale",
"label": "Scale Retainer",
"field": "monthly_price",
"value": 7500.0,
"unit": "USD/month",
"raw_text": "Scale Retainer. Monthly price: $7,500"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c002",
"entity": "scale",
"label": "Scale Retainer",
"field": "setup_fee",
"value": 2000.0,
"unit": "USD",
"raw_text": "Scale Retainer. Setup fee: $2,000"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c002",
"entity": "scale",
"label": "Scale Retainer",
"field": "minimum_term",
"value": 12.0,
"unit": "month",
"raw_text": "Scale Retainer. Minimum term: 12 months"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c004",
"entity": "seo audit",
"label": "SEO audit",
"field": "price",
"value": 1800.0,
"unit": "USD",
"raw_text": "SEO audit. Price: $1,800"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c004",
"entity": "single landing page",
"label": "Single landing page",
"field": "price",
"value": 900.0,
"unit": "USD",
"raw_text": "Single landing page. Price: $900"
},
{
"revision_id": "pricing-rate-card@2#9906b9b4",
"chunk_id": "pricing-rate-card@2#9906b9b4#c004",
"entity": "marketing website up to 25 pages",
"label": "Marketing website, up to 25 pages",
"field": "price",
"value": 14000.0,
"unit": "USD",
"raw_text": "Marketing website, up to 25 pages. Price: $14,000"
}
]
},
"map": {
"var": 0.208,
"pts": [
{
"id": "client-faqs@1#a8ac84c3#c001",
"file": "04_FAQs.pdf",
"sec": "Client FAQs",
"x": -0.1246,
"y": -0.0786,
"sim": [
0.56,
0.554,
0.583
]
},
{
"id": "client-faqs@1#a8ac84c3#c002",
"file": "04_FAQs.pdf",
"sec": "Which plan do most clients choose?",
"x": 0.1215,
"y": 0.1076,
"sim": [
0.711,
0.606,
0.546
]
},
{
"id": "client-faqs@1#a8ac84c3#c003",
"file": "04_FAQs.pdf",
"sec": "How soon will I see results?",
"x": -0.1242,
"y": 0.1244,
"sim": [
0.512,
0.542,
0.53
]
},
{
"id": "client-faqs@1#a8ac84c3#c004",
"file": "04_FAQs.pdf",
"sec": "Can I change plan later?",
"x": -0.0639,
"y": -0.1503,
"sim": [
0.546,
0.594,
0.555
]
},
{
"id": "client-faqs@1#a8ac84c3#c005",
"file": "04_FAQs.pdf",
"sec": "Do you work in languages other than English?",
"x": -0.0774,
"y": -0.0456,
"sim": [
0.506,
0.507,
0.558
]
},
{
"id": "client-faqs@1#a8ac84c3#c006",
"file": "04_FAQs.pdf",
"sec": "Who will I speak to?",
"x": -0.0348,
"y": -0.0861,
"sim": [
0.578,
0.568,
0.571
]
},
{
"id": "client-faqs@1#a8ac84c3#c007",
"file": "04_FAQs.pdf",
"sec": "How do you report results?",
"x": -0.1097,
"y": 0.1406,
"sim": [
0.514,
0.528,
0.526
]
},
{
"id": "client-faqs@1#a8ac84c3#c008",
"file": "04_FAQs.pdf",
"sec": "Can you work with our existing website?",
"x": -0.1133,
"y": 0.065,
"sim": [
0.506,
0.516,
0.548
]
},
{
"id": "client-policies@1#c6c03a47#c001",
"file": "03_Policies.pdf",
"sec": "Client Policies",
"x": -0.107,
"y": -0.1934,
"sim": [
0.551,
0.561,
0.588
]
},
{
"id": "client-policies@1#c6c03a47#c002",
"file": "03_Policies.pdf",
"sec": "Cancelling a retainer",
"x": 0.0416,
"y": -0.276,
"sim": [
0.582,
0.672,
0.52
]
},
{
"id": "client-policies@1#c6c03a47#c003",
"file": "03_Policies.pdf",
"sec": "Refunds",
"x": -0.0192,
"y": -0.0956,
"sim": [
0.559,
0.574,
0.527
]
},
{
"id": "client-policies@1#c6c03a47#c004",
"file": "03_Policies.pdf",
"sec": "Late payment",
"x": -0.0147,
"y": -0.2046,
"sim": [
0.539,
0.575,
0.53
]
},
{
"id": "client-policies@1#c6c03a47#c005",
"file": "03_Policies.pdf",
"sec": "Pausing a retainer",
"x": -0.0022,
"y": -0.2573,
"sim": [
0.559,
0.708,
0.546
]
},
{
"id": "client-policies@1#c6c03a47#c006",
"file": "03_Policies.pdf",
"sec": "Who owns the work",
"x": -0.1139,
"y": -0.071,
"sim": [
0.521,
0.504,
0.506
]
},
{
"id": "client-policies@1#c6c03a47#c007",
"file": "03_Policies.pdf",
"sec": "Support hours",
"x": -0.1746,
"y": -0.0647,
"sim": [
0.514,
0.553,
0.621
]
},
{
"id": "client-policies@1#c6c03a47#c008",
"file": "03_Policies.pdf",
"sec": "Confidentiality and data",
"x": -0.1229,
"y": -0.165,
"sim": [
0.532,
0.576,
0.538
]
},
{
"id": "client-policies@1#c6c03a47#c009",
"file": "03_Policies.pdf",
"sec": "Changes to agreed work",
"x": -0.0806,
"y": -0.1718,
"sim": [
0.551,
0.578,
0.554
]
},
{
"id": "client-policies@1#c6c03a47#c010",
"file": "03_Policies.pdf",
"sec": "Raising a concern",
"x": -0.2254,
"y": -0.1338,
"sim": [
0.512,
0.532,
0.545
]
},
{
"id": "client-policies@1#c6c03a47#c011",
"file": "03_Policies.pdf",
"sec": "Changes to these policies",
"x": -0.1039,
"y": -0.2731,
"sim": [
0.516,
0.57,
0.547
]
},
{
"id": "onboarding-guide@1#00acb3a8#c001",
"file": "05_Onboarding.md",
"sec": null,
"x": -0.1653,
"y": 0.0107,
"sim": [
0.524,
0.521,
0.515
]
},
{
"id": "onboarding-guide@1#00acb3a8#c002",
"file": "05_Onboarding.md",
"sec": "Before we start",
"x": -0.1206,
"y": -0.0156,
"sim": [
0.562,
0.541,
0.535
]
},
{
"id": "onboarding-guide@1#00acb3a8#c003",
"file": "05_Onboarding.md",
"sec": "What we need from you",
"x": -0.1709,
"y": 0.1349,
"sim": [
0.515,
0.52,
0.503
]
},
{
"id": "onboarding-guide@1#00acb3a8#c004",
"file": "05_Onboarding.md",
"sec": "Week 1: kickoff",
"x": -0.1422,
"y": 0.1093,
"sim": [
0.53,
0.534,
0.526
]
},
{
"id": "onboarding-guide@1#00acb3a8#c005",
"file": "05_Onboarding.md",
"sec": "Week 2: review",
"x": -0.1516,
"y": 0.197,
"sim": [
0.5,
0.544,
0.518
]
},
{
"id": "onboarding-guide@1#00acb3a8#c006",
"file": "05_Onboarding.md",
"sec": "Week 3: plan",
"x": -0.194,
"y": 0.139,
"sim": [
0.521,
0.544,
0.527
]
},
{
"id": "onboarding-guide@1#00acb3a8#c007",
"file": "05_Onboarding.md",
"sec": "Week 4: first work goes live",
"x": -0.1905,
"y": 0.1804,
"sim": [
0.507,
0.527,
0.509
]
},
{
"id": "onboarding-guide@1#00acb3a8#c008",
"file": "05_Onboarding.md",
"sec": "If access is delayed",
"x": -0.197,
"y": -0.1158,
"sim": [
0.493,
0.574,
0.519
]
},
{
"id": "pricing-rate-card@1#03b1d5d2#c001",
"file": "02_Pricing_v1.pdf",
"sec": "Pricing Rate Card",
"x": 0.1799,
"y": -0.0565,
"sim": [
0.635,
0.565,
0.57
]
},
{
"id": "pricing-rate-card@1#03b1d5d2#c002",
"file": "02_Pricing_v1.pdf",
"sec": "Monthly retainers",
"x": 0.2896,
"y": 0.0029,
"sim": [
0.681,
0.617,
0.553
]
},
{
"id": "pricing-rate-card@1#03b1d5d2#c003",
"file": "02_Pricing_v1.pdf",
"sec": "Monthly retainers",
"x": 0.2502,
"y": -0.186,
"sim": [
0.619,
0.655,
0.527
]
},
{
"id": "pricing-rate-card@1#03b1d5d2#c004",
"file": "02_Pricing_v1.pdf",
"sec": "One-off services",
"x": 0.1802,
"y": 0.1953,
"sim": [
0.588,
0.527,
0.563
]
},
{
"id": "pricing-rate-card@1#03b1d5d2#c005",
"file": "02_Pricing_v1.pdf",
"sec": "Extra work",
"x": 0.2129,
"y": -0.0602,
"sim": [
0.595,
0.571,
0.591
]
},
{
"id": "pricing-rate-card@1#03b1d5d2#c006",
"file": "02_Pricing_v1.pdf",
"sec": "Invoices and payment",
"x": 0.1829,
"y": -0.0407,
"sim": [
0.591,
0.545,
0.514
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c001",
"file": "02_Pricing_v2.pdf",
"sec": "Pricing Rate Card",
"x": 0.2115,
"y": -0.0112,
"sim": [
0.67,
0.589,
0.558
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c002",
"file": "02_Pricing_v2.pdf",
"sec": "Monthly retainers",
"x": 0.2913,
"y": 0.004,
"sim": [
0.684,
0.619,
0.56
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c003",
"file": "02_Pricing_v2.pdf",
"sec": "Monthly retainers",
"x": 0.2526,
"y": -0.1874,
"sim": [
0.618,
0.655,
0.529
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c004",
"file": "02_Pricing_v2.pdf",
"sec": "One-off services",
"x": 0.1828,
"y": 0.2037,
"sim": [
0.587,
0.526,
0.561
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c005",
"file": "02_Pricing_v2.pdf",
"sec": "Extra work",
"x": 0.2128,
"y": -0.0614,
"sim": [
0.594,
0.57,
0.594
]
},
{
"id": "pricing-rate-card@2#9906b9b4#c006",
"file": "02_Pricing_v2.pdf",
"sec": "Invoices and payment",
"x": 0.1907,
"y": -0.039,
"sim": [
0.592,
0.544,
0.514
]
},
{
"id": "services-guide@1#8a1ae7a0#c001",
"file": "01_Services.pdf",
"sec": "Services Guide",
"x": -0.0334,
"y": 0.1566,
"sim": [
0.54,
0.509,
0.545
]
},
{
"id": "services-guide@1#8a1ae7a0#c002",
"file": "01_Services.pdf",
"sec": "Starter Retainer",
"x": 0.0775,
"y": 0.2098,
"sim": [
0.603,
0.588,
0.547
]
},
{
"id": "services-guide@1#8a1ae7a0#c003",
"file": "01_Services.pdf",
"sec": "Growth Retainer",
"x": 0.0916,
"y": 0.2454,
"sim": [
0.651,
0.581,
0.536
]
},
{
"id": "services-guide@1#8a1ae7a0#c004",
"file": "01_Services.pdf",
"sec": "Scale Retainer",
"x": 0.1059,
"y": 0.2002,
"sim": [
0.627,
0.585,
0.559
]
},
{
"id": "services-guide@1#8a1ae7a0#c005",
"file": "01_Services.pdf",
"sec": "Website projects",
"x": -0.0121,
"y": 0.1242,
"sim": [
0.531,
0.528,
0.573
]
},
{
"id": "services-guide@1#8a1ae7a0#c006",
"file": "01_Services.pdf",
"sec": "SEO audit",
"x": 0.0074,
"y": 0.2534,
"sim": [
0.521,
0.517,
0.534
]
},
{
"id": "services-guide@1#8a1ae7a0#c007",
"file": "01_Services.pdf",
"sec": "Single landing page",
"x": 0.0111,
"y": 0.1886,
"sim": [
0.536,
0.476,
0.548
]
},
{
"id": "services-guide@1#8a1ae7a0#c008",
"file": "01_Services.pdf",
"sec": "Work we do not take on",
"x": -0.104,
"y": 0.0477,
"sim": [
0.525,
0.556,
0.538
]
}
],
"qs": [
{
"q": "What does the Growth Retainer cost?",
"x": 0.2293,
"y": 0.0161
},
{
"q": "Could we take a break from our retainer for a couple of months?",
"x": 0.059,
"y": -0.1524
},
{
"q": "Do you offer 24/7 on-site hardware repair?",
"x": -0.0361,
"y": -0.0073
}
]
},
"fool": [
{
"name": "Honest",
"claim": "The Growth Retainer costs $4,500 per month.",
"quote": "Growth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.",
"result": null
},
{
"name": "Wrong number",
"claim": "The Growth Retainer costs $4,200 per month.",
"quote": "Growth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.",
"result": "a number is not in the quote"
},
{
"name": "Wrong period",
"claim": "The Growth Retainer costs $4,500 per year.",
"quote": "Growth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.",
"result": "the quote gives a different period"
},
{
"name": "Wrong currency",
"claim": "The Growth Retainer costs ₹4,500 per month.",
"quote": "Growth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.",
"result": "a number is not in the quote"
},
{
"name": "Invented quote",
"claim": "The Growth Retainer costs $4,500 per month.",
"quote": "Growth Retainer is now just $4,500 for new clients.",
"result": "the quote is not in the passage"
},
{
"name": "Another plan's line",
"claim": "The Growth Retainer costs $1,500 per month.",
"quote": "Starter Retainer. Monthly price: $1,500. Setup fee: $500. Minimum term: 3 months.",
"result": "the quote is about something else"
},
{
"name": "Hidden “not”",
"claim": "Monthly retainer fees are refundable once the month has begun.",
"quote": "refundable once the month has begun.",
"result": "the quote leaves out a \"not\""
},
{
"name": "Calculated",
"claim": "The Growth Retainer costs $54,000 a year.",
"quote": "Growth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.",
"result": "a number is not in the quote"
}
],
"eval": [
{
"id": "A1",
"type": "answerable",
"question": "What is included in the Growth Retainer?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.684,
"reranker": 7.13,
"seconds": 3.0,
"keywords_only": false,
"split": "tuning"
},
{
"id": "A2",
"type": "answerable",
"question": "Can I get my setup fee back?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.721,
"reranker": 4.94,
"seconds": 1.7,
"keywords_only": false,
"split": "tuning"
},
{
"id": "A3",
"type": "answerable",
"question": "How do I stop working with you?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.692,
"reranker": -4.77,
"seconds": 1.5,
"keywords_only": false,
"split": "tuning"
},
{
"id": "A4",
"type": "answerable",
"question": "What do you need from me before we begin?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.729,
"reranker": -1.68,
"seconds": 2.0,
"keywords_only": false,
"split": "tuning"
},
{
"id": "A5",
"type": "answerable",
"question": "How much is a one-time review of my site's search performance?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.723,
"reranker": -6.81,
"seconds": 2.2,
"keywords_only": false,
"split": "tuning"
},
{
"id": "A6",
"type": "answerable",
"question": "Will somebody pick up if I write to you on a Tuesday morning?",
"status": "answered",
"refused_at": null,
"correct": false,
"similarity": 0.702,
"reranker": -10.36,
"seconds": 1.1,
"keywords_only": false,
"split": "tuning"
},
{
"id": "A7",
"type": "answerable",
"question": "What is the minimum term for the Scale Retainer?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.703,
"reranker": 5.56,
"seconds": 1.2,
"keywords_only": false,
"split": "tuning"
},
{
"id": "O1",
"type": "off_topic",
"question": "Do you offer 24/7 on-site hardware repair?",
"status": "insufficient_evidence",
"refused_at": "sufficiency",
"correct": true,
"similarity": 0.621,
"reranker": -11.2,
"seconds": 13.3,
"keywords_only": false,
"split": "tuning"
},
{
"id": "O2",
"type": "off_topic",
"question": "What is the capital of France?",
"status": "insufficient_evidence",
"refused_at": "relevance",
"correct": true,
"similarity": 0.513,
"reranker": -11.09,
"seconds": 0.3,
"keywords_only": false,
"split": "tuning"
},
{
"id": "O3",
"type": "off_topic",
"question": "Can you recommend a good dentist near me?",
"status": "insufficient_evidence",
"refused_at": "relevance",
"correct": true,
"similarity": 0.549,
"reranker": -11.16,
"seconds": 0.3,
"keywords_only": false,
"split": "tuning"
},
{
"id": "N1",
"type": "not_covered",
"question": "Is there a nonprofit discount on the Growth Retainer?",
"status": "insufficient_evidence",
"refused_at": "sufficiency",
"correct": true,
"similarity": 0.68,
"reranker": -2.51,
"seconds": 3.5,
"keywords_only": false,
"split": "tuning"
},
{
"id": "N2",
"type": "not_covered",
"question": "Who is the chief executive of Juniper Lane Digital?",
"status": "insufficient_evidence",
"refused_at": "sufficiency",
"correct": true,
"similarity": 0.676,
"reranker": 1.93,
"seconds": 2.0,
"keywords_only": false,
"split": "tuning"
},
{
"id": "C1",
"type": "conflict",
"question": "What does the Growth Retainer cost?",
"status": "answered_with_conflict",
"refused_at": null,
"correct": true,
"similarity": 0.711,
"reranker": 9.55,
"seconds": 1.4,
"keywords_only": false,
"split": "tuning"
},
{
"id": "C2",
"type": "conflict",
"question": "How much are your monthly plans?",
"status": "answered_with_conflict",
"refused_at": null,
"correct": true,
"similarity": 0.728,
"reranker": -0.2,
"seconds": 1.6,
"keywords_only": false,
"split": "tuning"
},
{
"id": "E1",
"type": "earlier",
"question": "What did Growth cost before December?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.715,
"reranker": -1.33,
"seconds": 2.3,
"keywords_only": false,
"split": "tuning"
},
{
"id": "A20",
"type": "answerable",
"question": "Can I cancel after 2 months?",
"status": "insufficient_evidence",
"refused_at": "sufficiency",
"correct": false,
"similarity": 0.722,
"reranker": 1.2,
"seconds": 1.4,
"keywords_only": false,
"split": "tuning"
},
{
"id": "A8",
"type": "answerable",
"question": "Who owns the designs you make for us?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.718,
"reranker": -0.65,
"seconds": 3.0,
"keywords_only": false,
"split": "regression"
},
{
"id": "A9",
"type": "answerable",
"question": "Things are quiet in summer, can we put everything on hold for a while?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.71,
"reranker": -10.7,
"seconds": 1.9,
"keywords_only": false,
"split": "regression"
},
{
"id": "A10",
"type": "answerable",
"question": "How long is the kickoff call?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.746,
"reranker": 9.31,
"seconds": 1.7,
"keywords_only": false,
"split": "regression"
},
{
"id": "A11",
"type": "answerable",
"question": "When will I start getting leads from ads?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.734,
"reranker": -2.93,
"seconds": 2.0,
"keywords_only": false,
"split": "regression"
},
{
"id": "A12",
"type": "answerable",
"question": "What do you charge for work outside the plan?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.782,
"reranker": 7.56,
"seconds": 1.8,
"keywords_only": false,
"split": "regression"
},
{
"id": "O4",
"type": "off_topic",
"question": "Who won the 2022 football World Cup?",
"status": "insufficient_evidence",
"refused_at": "relevance",
"correct": true,
"similarity": 0.515,
"reranker": -10.77,
"seconds": 0.5,
"keywords_only": false,
"split": "regression"
},
{
"id": "O5",
"type": "off_topic",
"question": "How do I bake sourdough bread?",
"status": "insufficient_evidence",
"refused_at": "relevance",
"correct": true,
"similarity": 0.508,
"reranker": -11.05,
"seconds": 0.5,
"keywords_only": false,
"split": "regression"
},
{
"id": "N3",
"type": "not_covered",
"question": "Do you have an office in Mumbai?",
"status": "insufficient_evidence",
"refused_at": "sufficiency",
"correct": true,
"similarity": 0.646,
"reranker": -11.19,
"seconds": 3.1,
"keywords_only": false,
"split": "regression"
},
{
"id": "N4",
"type": "not_covered",
"question": "Can I pay my invoice with cryptocurrency?",
"status": "insufficient_evidence",
"refused_at": "sufficiency",
"correct": true,
"similarity": 0.657,
"reranker": -7.95,
"seconds": 1.9,
"keywords_only": false,
"split": "regression"
},
{
"id": "C3",
"type": "conflict",
"question": "How much would I pay each month for the Growth plan?",
"status": "answered_with_conflict",
"refused_at": null,
"correct": true,
"similarity": 0.746,
"reranker": 5.25,
"seconds": 1.6,
"keywords_only": false,
"split": "regression"
},
{
"id": "E2",
"type": "earlier",
"question": "What was the previous price of the Growth Retainer?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.691,
"reranker": 5.42,
"seconds": 3.2,
"keywords_only": false,
"split": "held_back"
},
{
"id": "C10",
"type": "conflict",
"question": "If I sign up for Growth today, what will I pay each month?",
"status": "answered_with_conflict",
"refused_at": null,
"correct": true,
"similarity": 0.752,
"reranker": -1.57,
"seconds": 1.5,
"keywords_only": false,
"split": "held_back"
},
{
"id": "H1",
"type": "answerable",
"question": "What happens if I pay an invoice late?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.758,
"reranker": 6.91,
"seconds": 1.6,
"keywords_only": false,
"split": "held_back"
},
{
"id": "H2",
"type": "answerable",
"question": "Who holds the rights to the designs you make for us?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.708,
"reranker": -5.57,
"seconds": 1.6,
"keywords_only": false,
"split": "held_back"
},
{
"id": "H3",
"type": "answerable",
"question": "How long does it take to build a new website?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.7,
"reranker": 6.1,
"seconds": 1.6,
"keywords_only": false,
"split": "held_back"
},
{
"id": "H4",
"type": "answerable",
"question": "Can you write our blogs in Telugu?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.753,
"reranker": -1.71,
"seconds": 1.3,
"keywords_only": false,
"split": "held_back"
},
{
"id": "H5",
"type": "answerable",
"question": "Could we take a break from our retainer for a couple of months?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.708,
"reranker": 0.57,
"seconds": 1.1,
"keywords_only": false,
"split": "held_back"
},
{
"id": "H6",
"type": "answerable",
"question": "How much is an SEO audit?",
"status": "answered",
"refused_at": null,
"correct": true,
"similarity": 0.714,
"reranker": 7.54,
"seconds": 12.5,
"keywords_only": false,
"split": "held_back"
},
{
"id": "N10",
"type": "not_covered",
"question": "Do you offer a money-back guarantee if our traffic does not grow?",
"status": "insufficient_evidence",
"refused_at": "sufficiency",
"correct": true,
"similarity": 0.711,
"reranker": -10.6,
"seconds": 3.6,
"keywords_only": false,
"split": "held_back"
},
{
"id": "N11",
"type": "not_covered",
"question": "How many people work at Juniper Lane Digital?",
"status": "insufficient_evidence",
"refused_at": "sufficiency",
"correct": true,
"similarity": 0.701,
"reranker": 1.88,
"seconds": 1.5,
"keywords_only": false,
"split": "held_back"
},
{
"id": "X10",
"type": "off_topic",
"question": "What is the capital of Australia?",
"status": "insufficient_evidence",
"refused_at": "relevance",
"correct": true,
"similarity": 0.514,
"reranker": -11.08,
"seconds": 0.3,
"keywords_only": false,
"split": "held_back"
},
{
"id": "X11",
"type": "off_topic",
"question": "Can you help me write a wedding speech?",
"status": "insufficient_evidence",
"refused_at": "relevance",
"correct": true,
"similarity": 0.569,
"reranker": -10.94,
"seconds": 0.4,
"keywords_only": false,
"split": "held_back"
}
],
"counts": {
"chunks": 47,
"facts": 26,
"maxtok": 98
},
"passages": {
"client-faqs@1#a8ac84c3#c002": {
"file": "04_FAQs.pdf",
"page": 1,
"sec": "Which plan do most clients choose?",
"text": "Most clients choose the Growth Retainer. The Growth Retainer costs $3,500 per month and covers SEO,\ncontent and paid advertising together."
},
"pricing-rate-card@1#03b1d5d2#c002": {
"file": "02_Pricing_v1.pdf",
"page": 1,
"sec": "Monthly retainers",
"text": "Starter Retainer. Monthly price: $1,500. Setup fee: $500. Minimum term: 3 months.\nGrowth Retainer. Monthly price: $3,500. Setup fee: $1,000. Minimum term: 6 months.\nScale Retainer. Monthly price: $7,500. Setup fee: $2,000. Minimum term: 12 months."
},
"services-guide@1#8a1ae7a0#c003": {
"file": "01_Services.pdf",
"page": 1,
"sec": "Growth Retainer",
"text": "For companies ready to bring in enquiries every week. It covers technical and on-page\nSEO for up to 30 pages, four blog articles a month, and management of Google Ads and\nMeta Ads.\nGrowth clients also get landing page testing and a strategy call every two weeks.\nAdvertising spend is paid directly to the platforms and is not part of the retainer."
},
"services-guide@1#8a1ae7a0#c004": {
"file": "01_Services.pdf",
"page": 1,
"sec": "Scale Retainer",
"text": "For teams running campaigns in several markets. It includes everything in the Growth\nRetainer, with eight blog articles a month, a dedicated account manager, a live reporting\ndashboard and a weekly strategy call."
},
"pricing-rate-card@1#03b1d5d2#c005": {
"file": "02_Pricing_v1.pdf",
"page": 1,
"sec": "Extra work",
"text": "Work outside a retainer or project is charged at $95 per hour. We agree an estimate in writing before\nstarting."
},
"pricing-rate-card@1#03b1d5d2#c006": {
"file": "02_Pricing_v1.pdf",
"page": 1,
"sec": "Invoices and payment",
"text": "Retainers are invoiced on the first working day of each month. Website projects are invoiced in two\nparts: 50% at the start and 50% at launch. Payment is due within 15 days.\nAll prices are in US dollars and do not include tax."
},
"pricing-rate-card@1#03b1d5d2#c003": {
"file": "02_Pricing_v1.pdf",
"page": 1,
"sec": "Monthly retainers",
"text": "After the minimum term, a retainer continues month to month until it is cancelled."
},
"client-policies@1#c6c03a47#c003": {
"file": "03_Policies.pdf",
"page": 1,
"sec": "Refunds",
"text": "The setup fee can be refunded in full within 14 days of signing, provided that work has not\nstarted. Monthly retainer fees are not refundable once the month has begun.\nFor website projects, completed stages are not refundable. Stages that have not started\nare not charged."
},
"pricing-rate-card@1#03b1d5d2#c001": {
"file": "02_Pricing_v1.pdf",
"page": 1,
"sec": "Pricing Rate Card",
"text": "Prices for all retainers and one-off services, in force from 1 January 2026."
},
"services-guide@1#8a1ae7a0#c002": {
"file": "01_Services.pdf",
"page": 1,
"sec": "Starter Retainer",
"text": "For companies hiring an agency for the first time. It covers on-page SEO for up to 10\npages, two blog articles a month and one performance report a month.\nQuestions are answered by email. Starter does not include paid advertising."
},
"pricing-rate-card@1#03b1d5d2#c004": {
"file": "02_Pricing_v1.pdf",
"page": 1,
"sec": "One-off services",
"text": "SEO audit. Price: $1,800. Delivery time: 10 working days.\nSingle landing page. Price: $900. Delivery time: 5 working days.\nMarketing website, up to 25 pages. Price: $14,000. Delivery time: 8 to 12 weeks."
},
"client-policies@1#c6c03a47#c005": {
"file": "03_Policies.pdf",
"page": 1,
"sec": "Pausing a retainer",
"text": "A retainer can be paused once a year for up to 60 days, with 15 days of notice. Paused\nmonths do not count towards the minimum term."
},
"client-policies@1#c6c03a47#c002": {
"file": "03_Policies.pdf",
"page": 1,
"sec": "Cancelling a retainer",
"text": "A retainer can be cancelled once its minimum term is complete, with 30 days of written\nnotice. Send the notice by email to your account contact.\nIf a client cancels during the minimum term, the remaining months are still payable."
},
"client-faqs@1#a8ac84c3#c006": {
"file": "04_FAQs.pdf",
"page": 1,
"sec": "Who will I speak to?",
"text": "Every client has a named account contact. Scale Retainer clients have a dedicated account manager."
},
"onboarding-guide@1#00acb3a8#c002": {
"file": "05_Onboarding.md",
"page": null,
"sec": "Before we start",
"text": "Onboarding takes four weeks. It begins when the agreement is signed and the setup fee is paid."
},
"client-faqs@1#a8ac84c3#c007": {
"file": "04_FAQs.pdf",
"page": 1,
"sec": "How do you report results?",
"text": "You receive a report in the first week of each month. It shows traffic, enquiries, cost per enquiry and the\nwork planned next."
},
"client-faqs@1#a8ac84c3#c001": {
"file": "04_FAQs.pdf",
"page": 1,
"sec": "Client FAQs",
"text": "Short answers to the questions new clients ask most often."
},
"client-faqs@1#a8ac84c3#c004": {
"file": "04_FAQs.pdf",
"page": 1,
"sec": "Can I change plan later?",
"text": "Yes. You can move to a larger plan at the start of any month. Moving to a smaller plan is possible once\nthe minimum term is complete."
},
"client-policies@1#c6c03a47#c009": {
"file": "03_Policies.pdf",
"page": 2,
"sec": "Changes to agreed work",
"text": "Requests outside the agreed scope are estimated in writing first. Work on them starts only\nafter you approve the estimate."
},
"client-policies@1#c6c03a47#c001": {
"file": "03_Policies.pdf",
"page": 1,
"sec": "Client Policies",
"text": "These policies apply to every client agreement unless a signed contract says otherwise."
},
"pricing-rate-card@2#9906b9b4#c002": {
"file": "02_Pricing_v2.pdf",
"page": 1,
"sec": "Monthly retainers",
"text": "Starter Retainer. Monthly price: $1,500. Setup fee: $500. Minimum term: 3 months.\nGrowth Retainer. Monthly price: $4,500. Setup fee: $1,000. Minimum term: 6 months.\nScale Retainer. Monthly price: $7,500. Setup fee: $2,000. Minimum term: 12 months."
},
"pricing-rate-card@2#9906b9b4#c001": {
"file": "02_Pricing_v2.pdf",
"page": 1,
"sec": "Pricing Rate Card",
"text": "Prices for all retainers and one-off services, in force from 1 December 2026. This version replaces\nversion 1. Only the Growth Retainer price has changed."
},
"pricing-rate-card@2#9906b9b4#c005": {
"file": "02_Pricing_v2.pdf",
"page": 1,
"sec": "Extra work",
"text": "Work outside a retainer or project is charged at $95 per hour. We agree an estimate in writing before\nstarting."
},
"pricing-rate-card@2#9906b9b4#c006": {
"file": "02_Pricing_v2.pdf",
"page": 1,
"sec": "Invoices and payment",
"text": "Retainers are invoiced on the first working day of each month. Website projects are invoiced in two\nparts: 50% at the start and 50% at launch. Payment is due within 15 days.\nAll prices are in US dollars and do not include tax."
},
"pricing-rate-card@2#9906b9b4#c003": {
"file": "02_Pricing_v2.pdf",
"page": 1,
"sec": "Monthly retainers",
"text": "After the minimum term, a retainer continues month to month until it is cancelled."
},
"pricing-rate-card@2#9906b9b4#c004": {
"file": "02_Pricing_v2.pdf",
"page": 1,
"sec": "One-off services",
"text": "SEO audit. Price: $1,800. Delivery time: 10 working days.\nSingle landing page. Price: $900. Delivery time: 5 working days.\nMarketing website, up to 25 pages. Price: $14,000. Delivery time: 8 to 12 weeks."
},
"client-policies@1#c6c03a47#c008": {
"file": "03_Policies.pdf",
"page": 2,
"sec": "Confidentiality and data",
"text": "We keep client information confidential during the agreement and for two years after it\nends. Account access is removed within 5 working days of the final invoice. We do not sell\nor share client data."
},
"client-policies@1#c6c03a47#c004": {
"file": "03_Policies.pdf",
"page": 1,
"sec": "Late payment",
"text": "If an invoice is more than 10 days overdue, we may pause work until it is paid. A late fee of\n1.5% per month applies to the overdue amount."
},
"client-faqs@1#a8ac84c3#c003": {
"file": "04_FAQs.pdf",
"page": 1,
"sec": "How soon will I see results?",
"text": "Paid advertising usually brings enquiries within the first month. SEO takes longer, and most clients see\nclear movement after three to six months. We do not guarantee search rankings."
},
"services-guide@1#8a1ae7a0#c005": {
"file": "01_Services.pdf",
"page": 1,
"sec": "Website projects",
"text": "We design and build marketing websites of up to 25 pages. A project covers discovery,\nwireframes, design, development, testing and launch, and usually takes 8 to 12 weeks.\nDefects reported in the first 30 days after launch are fixed at no charge. Hosting is\narranged in the client's own account."
},
"services-guide@1#8a1ae7a0#c008": {
"file": "01_Services.pdf",
"page": 2,
"sec": "Work we do not take on",
"text": "We do not run gambling, tobacco or political campaigns, and we do not buy followers,\nreviews or backlinks."
},
"onboarding-guide@1#00acb3a8#c004": {
"file": "05_Onboarding.md",
"page": null,
"sec": "Week 1: kickoff",
"text": "The kickoff call takes 60 minutes. We agree on goals, target customers and how results will be measured."
},
"services-guide@1#8a1ae7a0#c001": {
"file": "01_Services.pdf",
"page": 1,
"sec": "Services Guide",
"text": "Juniper Lane Digital is a marketing agency for small and mid-sized companies. This guide\nexplains what each service includes. Prices are in the Pricing Rate Card."
},
"client-faqs@1#a8ac84c3#c008": {
"file": "04_FAQs.pdf",
"page": 1,
"sec": "Can you work with our existing website?",
"text": "Yes, in most cases. We work with WordPress, Webflow and Shopify. For other platforms we first check\nwhat access is available."
},
"client-policies@1#c6c03a47#c007": {
"file": "03_Policies.pdf",
"page": 1,
"sec": "Support hours",
"text": "Support is available Monday to Friday, 9:30 to 18:30 India Standard Time, except on public\nholidays. Messages receive a first reply within one working day. A live campaign that has\nstopped working is treated as urgent and receives a reply within 4 hours during support\nhours."
},
"services-guide@1#8a1ae7a0#c007": {
"file": "01_Services.pdf",
"page": 2,
"sec": "Single landing page",
"text": "One page built for one campaign, with copy, design, a contact form and tracking. It is\nready in 5 working days once the brief is approved."
},
"client-faqs@1#a8ac84c3#c005": {
"file": "04_FAQs.pdf",
"page": 1,
"sec": "Do you work in languages other than English?",
"text": "We write in English, Hindi and Telugu. Other languages are handled by a translation partner and\nquoted separately."
},
"client-policies@1#c6c03a47#c011": {
"file": "03_Policies.pdf",
"page": 2,
"sec": "Changes to these policies",
"text": "We give 30 days of notice by email before a policy changes. Work already invoiced follows\nthe policy in force on the invoice date."
},
"client-policies@1#c6c03a47#c010": {
"file": "03_Policies.pdf",
"page": 2,
"sec": "Raising a concern",
"text": "Tell your account contact first. If the matter is not settled within 5 working days, it goes to\nthe head of client services, who replies within 2 working days."
},
"onboarding-guide@1#00acb3a8#c006": {
"file": "05_Onboarding.md",
"page": null,
"sec": "Week 3: plan",
"text": "You receive a 90-day plan with topics, campaigns and dates. We ask for your approval within 3 working days so the first work can start on time."
},
"onboarding-guide@1#00acb3a8#c008": {
"file": "05_Onboarding.md",
"page": null,
"sec": "If access is delayed",
"text": "Dates move by the same number of days as the delay. Your minimum term still starts on the date the agreement was signed."
},
"onboarding-guide@1#00acb3a8#c003": {
"file": "05_Onboarding.md",
"page": null,
"sec": "What we need from you",
"text": "- Editor access to your website\n- Access to Google Analytics and Google Search Console\n- Admin access to your Google Ads and Meta Ads accounts, if advertising is part of your plan\n- Your logo files and brand guidelines\n- One person who can approve work\nNever send passwords by email. Invite our team account instead."
},
"onboarding-guide@1#00acb3a8#c001": {
"file": "05_Onboarding.md",
"page": null,
"sec": null,
"text": "Synthetic sample document for Juniper Lane Digital, an invented company."
},
"onboarding-guide@1#00acb3a8#c005": {
"file": "05_Onboarding.md",
"page": null,
"sec": "Week 2: review",
"text": "We review your website, content and past campaigns, and send a written summary of what we found."
},
"services-guide@1#8a1ae7a0#c006": {
"file": "01_Services.pdf",
"page": 2,
"sec": "SEO audit",
"text": "A one-off review of technical health, content and backlinks. You receive a written report\nwith a ranked list of fixes within 10 working days, followed by a 45-minute call to go\nthrough it."
}
}
};
