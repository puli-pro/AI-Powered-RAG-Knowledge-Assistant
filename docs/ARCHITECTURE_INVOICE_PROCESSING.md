# System Architecture: AI Invoice Processing Automation (Project 3)

> **Version 1, 26 December 2026. Status: design only. Nothing in this document has been built.**
>
> `FR-3.1` to `FR-3.5` are the required functions in the brief, in order. `DS-3.1` to `DS-3.3` are its three demonstrations.
>
> Numbers are labelled: **measured** (from the Project 2 prototype), **published** (from a vendor or regulation, see section 19), **estimate**, or **target**. Targets are proposals to agree with the accounts team, not results. Tax rules should be confirmed with an accountant before use.

**Contents:** [1 Summary](#1-summary) · [2 Requirements](#2-requirements) · [3 System overview](#3-system-overview) · [4 Technology stack](#4-technology-stack) · [5 Intake and extraction](#5-intake-and-extraction) · [6 Validation](#6-validation) · [7 Duplicates](#7-duplicate-detection) · [8 Decision and review](#8-decision-and-review) · [9 Data model](#9-data-model) · [10 API and export](#10-api-and-export) · [11 Demonstrations traced](#11-the-three-demonstrations-traced) · [12 Failures](#12-failure-handling) · [13 Security](#13-security-and-compliance) · [14 Scale](#14-capacity-and-scaling) · [15 Observability](#15-observability) · [16 Testing](#16-testing-and-evaluation) · [17 Deployment, plan and cost](#17-deployment-plan-and-cost) · [18 Decisions, risks, questions](#18-decisions-risks-and-open-questions) · [19 Sources](#19-sources)

---

## 1. Summary

The system takes invoices as PDFs or photographs, extracts one structured record from each, checks that record against arithmetic and against a second reading, and exports only what passes. Everything else goes to a person, with the reason and the page side by side.

**The central decision: reading an invoice is the easy half. Knowing when not to trust the reading is the job.** A model will read most invoices correctly. The expensive event is the one it reads wrongly and confidently, which then gets paid. The design therefore optimises one number above all others: **wrong values exported without a flag**.

| Property | How the design guarantees it |
| :--- | :--- |
| Confidence is measured, not claimed | No model confidence score is used. Trust comes from independent agreement and arithmetic |
| Nothing is silently repaired | A total that does not add up is flagged. It is never "corrected" to fit |
| Money is exact | Decimal numbers from extraction to export. No floating point anywhere |
| No invoice is exported twice | A database constraint on vendor, number and year, plus a unique export key |
| Every number can be traced | Original file, first reading, each correction and each check result are kept |

---

## 2. Requirements

### 2.1 Functional

| ID | Requirement | Design element | Section |
| :--- | :--- | :--- | :--- |
| **FR-3.1** | Accept PDF and images; OCR or multimodal AI for scans | Page classifier, multimodal extraction, independent OCR | 5 |
| **FR-3.2** | Number, vendor, date, line items, subtotal, taxes, currency, total | Fixed extraction schema of printed values | 5.4 |
| **FR-3.3** | Required fields; subtotal, tax and total reconcile | Rule catalogue with ids, severities and stored differences | 6 |
| **FR-3.4** | Possible duplicates by normalised vendor and invoice number | Three-layer detection | 7 |
| **FR-3.5** | Export to CSV, JSON or database; flag doubtful records | Decision function, review queue, export batches | 8, 10 |

### 2.2 Quality targets

| Attribute | Target | Why this level |
| :--- | :--- | :--- |
| **Wrong total exported without a flag** | 0 in the test set. In production, every case is an incident | This is money paid wrongly |
| Share exported without a person | 60% in the first month, then 85% | Starts careful. Each step is earned with evidence |
| Total, date and number accuracy, digital PDF | 99% per field | Exact text is available to compare with |
| The same, readable scan | 95% per field before review | The remainder should be caught by the checks |
| Time to a result | 95% of single-page files within 60 s | Faster than opening the file by hand |
| Durability | No accepted file is ever lost | A receipt is given only after the file is stored |

### 2.3 Scope

| In | Out, and why |
| :--- | :--- |
| PDF, JPG, PNG, up to 25 MB and 40 pages | Excel and Word invoices. A later adapter |
| Printed invoices, English with regional names | Handwritten invoices. Read, but always reviewed |
| Indian GST invoices, and simple foreign ones | Full tax advice, input credit matching |
| Export to files, then accounting software | **Paying anything.** The system has no access to a bank |
| Purchase invoices, credit notes | Matching to purchase orders. The next most valuable step after launch |

---

## 3. System overview

### 3.1 Context

```mermaid
flowchart LR
    Person(["Accounts team"]) -->|"upload"| System["Invoice Processing"]
    Mail["Invoice mailbox"] -->|"attachments"| System
    System -->|"page and prompt"| Gemini["Gemini API"]
    System -->|"held records"| Reviewer(["Reviewer"])
    Reviewer -->|"fix, approve, reject"| System
    System -->|"CSV, JSON"| Files["Export files"]
    System -->|"approved bills"| Books["Tally or Zoho Books"]
```

### 3.2 Pipeline

```mermaid
flowchart TB
    In["Upload or email"] --> Safe{"Type, size and safety checks"}
    Safe -- fail --> Refuse["Refused, with the reason"]
    Safe -- pass --> Hash{"Same bytes seen before?"}
    Hash -- yes --> Same["Point to the earlier record"]
    Hash -- no --> Store[("Private file store")]
    Store --> Queue["Job queue"]
    Queue --> Sort{"Page has real text?"}
    Sort -- yes --> Text["PyMuPDF: words and positions"]
    Sort -- no --> Clean["Turn, straighten, OCR: RapidOCR"]
    Text --> Extract["Gemini: printed values into a fixed record"]
    Clean --> Extract
    Extract --> Norm["Normalise: numbers, dates, vendor"]
    Norm --> Check["Rules: complete, arithmetic, sensible"]
    Check --> Agree["Agreement with the text or OCR"]
    Agree --> Dup["Duplicate search"]
    Dup --> Decide{"All rules passed?"}
    Decide -- yes --> Export["Ready to export"]
    Decide -- no --> Review["Review queue"]
    Review -->|"correction"| Norm
    Review -->|"rejected"| End["Closed, kept for audit"]
```

A correction goes back through the **same checks**. A person can mistype a total as easily as a model can misread one.

### 3.3 Components

| Component | Owns | Must never |
| :--- | :--- | :--- |
| Intake API | Safety checks, file hash, receipt | Read the content of an invoice |
| Worker | Order of stages, retries | Skip a stage or change its result |
| Page reader | Text or OCR words with positions | Interpret what a value means |
| Extractor | Prompt, schema, model call | Calculate, correct or fill gaps |
| Normaliser | Printed text to typed values | Guess between two meanings |
| Rule engine | Pass, fail or not applicable for each rule | Change a value |
| Decision function | Export or review | Use anything but rule results and policy |
| Review screen | Human corrections and reasons | Write to a record without history |
| Exporter | Batches, formats, delivery | Export a record twice |

The normaliser, rules and decision are pure functions. The same record and the same rule version always give the same outcome.

### 3.4 Document lifecycle

```mermaid
stateDiagram-v2
    [*] --> Received
    Received --> Processing: worker takes the job
    Processing --> Received: temporary failure, retry
    Processing --> Ready: all rules pass
    Processing --> InReview: a rule fails or three failed tries
    InReview --> Processing: correction saved
    InReview --> Ready: approved with a reason
    InReview --> Rejected: not payable or a real duplicate
    Ready --> Exported: included in a batch
    Exported --> [*]
    Rejected --> [*]
```

An exported record is closed. A later mistake is handled as a reversal in the accounting system, never by editing history here.

---

## 4. Technology stack

| Layer | Choice | Reason | Considered instead |
| :--- | :--- | :--- | :--- |
| Language | Python 3.11, `Decimal`, Pydantic v2 | Exact money, one set of types | Floating point is not an option for money |
| API | FastAPI | Uploads, typed contracts | |
| Digital text | PyMuPDF | Words with positions. Used in Project 2. **AGPL or commercial licence** | `pypdfium2` with `pdfplumber` for a closed-source product |
| Main reader | `gemini-3.5-flash-lite` with image input | Reads any layout without a template for each vendor | Templates per vendor: exact, but each new layout is work |
| Second reader | **RapidOCR**, on our own machine | Different kind of system, so its mistakes differ. No key, no per-page cost. In Project 2 it read a tilted, noisy scan exactly like the digital original (measured, one layout) | Tesseract: a separate program to install. Google Document AI: strong, paid, worth testing if scans dominate |
| Stronger reader | A larger Gemini model, for disagreements only | Pays more only for hard pages | Using it for everything |
| Database | PostgreSQL 16. SQLite in the demo | Partial unique indexes, `numeric`, transactions | |
| Files | Private object storage with versioning | Cheap, encrypted, short-lived links | Files in the database: slow backups |
| Queue | Job table in PostgreSQL | File record and job commit together. No second system | Redis or SQS, at higher volume |
| Review screen | Server-rendered pages with small scripts | A form beside an image does not need a large front end | React, if the screen grows |

**Why not only a document AI service?** They are good at reading and give a confidence score, but the checks, duplicate rules, review and audit trail still have to be built. The reader sits behind one interface, so it can be replaced after a measured comparison.

---

## 5. Intake and extraction

### 5.1 Safety checks, in this order

1. Size limit while streaming, so a huge upload never fills memory.
2. Type from the file's own bytes, not its name.
3. Open in a **separate process** with limits on memory and time. PDF and image parsers are a common target for malicious files.
4. Refuse password-protected files, with a message that says how to fix it. Limit pages and image pixels.
5. Ignore scripts, attachments and links inside the PDF. Nothing in a file is ever run or fetched.
6. SHA-256 of the bytes. A repeat is linked to the earlier record without any model cost.
7. Store the original, commit the file row and its job, and only then return a receipt.

### 5.2 Digital page or scan

A page counts as digital when it has enough real text, that text is visible, and it decodes to normal characters. A scan with a hidden text layer from an office scanner is treated **as a scan**, because that layer is someone else's OCR and may be wrong. Project 2 uses the same rule.

The decision is made for each page. A digital invoice with a scanned annex is common.

### 5.3 One file, several invoices

Page headers are read first. A new invoice number together with a new vendor block or "Page 1 of" starts a new document. "Carried forward" and "brought forward" rows are marked and excluded from line sums. If the boundaries are unclear, the file goes to review for a person to split. Guessing would mix two vendors' amounts.

### 5.4 The extraction contract

The model copies what is printed. It does not convert, calculate or complete.

```python
class Printed(BaseModel):
    text: str | None            # exactly as printed, null when absent
    page: int | None

class Line(BaseModel):
    description: Printed
    hsn_sac: Printed
    quantity: Printed
    unit_rate: Printed
    discount: Printed
    tax_rate: Printed
    amount: Printed

class Tax(BaseModel):
    name: Printed               # CGST, SGST, IGST, VAT
    rate: Printed
    amount: Printed

class InvoiceReading(BaseModel):
    document_type: Literal["invoice", "credit_note", "proforma", "receipt", "statement", "other"]
    vendor_name: Printed
    vendor_tax_id: Printed
    buyer_name: Printed
    buyer_tax_id: Printed
    invoice_number: Printed
    invoice_date: Printed
    currency: Printed           # symbol or code as printed
    lines: list[Line]
    subtotal: Printed
    discount: Printed
    charges: Printed
    taxes: list[Tax]
    rounding: Printed
    total: Printed
```

- **Text, not numbers.** "1,50,000.00" stays as printed. Code converts it. This separates two different errors, misreading and misinterpreting, and lets each value be searched for on the page.
- **Null is a correct answer.** The prompt says a missing field must stay null, and that totals must not be worked out. Without this, a model tends to supply a subtotal that adds up, which would defeat the arithmetic check.
- **No confidence field.** A model can be wrong and certain.
- **Instructions on the page are text.** The model has no tools and can only fill in this record.
- The API guarantees the shape of the JSON, not its truth, so validation is entirely ours.

**What is sent.** The page image, and for digital pages the words in reading order. Google recommends medium resolution for PDFs and says higher rarely improves standard documents (published). So digital pages start at medium (up to 560 tokens) and scans at high (up to 1,120). The choice is confirmed on the labelled set, not assumed.

### 5.5 Normalisation

| Input | Result | Rule |
| :--- | :--- | :--- |
| `1,50,000.00` | 150000.00 | Indian grouping: last three digits, then pairs |
| `150,000.00` | 150000.00 | International grouping |
| `1.234,56` | 1234.56 | Decimal comma, accepted only if every amount on the page fits it |
| `(500.00)` or `500.00 Cr` | −500.00 | Accounting negatives |
| `1,234` | 1234, or ambiguous if the page mixes styles | Never decided from one value |
| `₹`, `Rs.`, `INR` | INR | |
| `$` | Ambiguous unless a code, country or vendor default settles it | USD, CAD, AUD and SGD all print `$` |
| `12 December 2026` | 2026-12-12 | |
| `01/02/2026` | Day first for an Indian vendor. Otherwise review, unless another date on the page settles it | Never silently chosen |

A result carries its method and any alternatives, so the reviewer sees "1 February or 2 January?" and not just an empty box.

---

## 6. Validation

### 6.1 Rule catalogue

Each rule has a stable id, a severity and a version. Its result stores the expected value, the actual value and the difference.

| Id | Rule | Severity |
| :--- | :--- | :--- |
| **C1** | Number, vendor, date, at least one line, subtotal, tax, currency and total are present | Block |
| **C2** | Tax is absent only if the invoice says exempt, nil-rated, reverse charge, or the vendor is unregistered | Block |
| **C3** | The document is an invoice or a credit note, not a proforma, receipt or statement | Block |
| **A1** | Quantity × rate − line discount = line amount | Block |
| **A2** | Line amounts add up to the subtotal | Block |
| **A3** | Taxable value × rate = tax, for each tax | Block |
| **A4** | Subtotal − discount + charges + taxes + rounding = total | Block |
| **S1** | The date is real, not in the future (India time), and not older than 18 months | Block |
| **S2** | Currency is known and amounts have the right sign for the document type | Block |
| **S3** | Tax id has the right structure and check character | Warn |
| **S4** | CGST and SGST appear together and are equal, or IGST appears alone | Warn |
| **S5** | Buyer tax id, when printed, is ours | Block |
| **S6** | Total is within the vendor's usual range, once there are 10 earlier invoices | Warn |
| **E1** | Every critical value is found in the page's own text or in the second reading | Block |
| **D1** | Not a possible duplicate | Block |

**Critical values** are vendor, invoice number, date, currency, subtotal, each tax and total. Line descriptions are not critical. A letter wrong in "brochure" does not pay the wrong amount.

### 6.2 Tolerances that can be explained

A single "within 1%" would let a ₹5,000 error pass on a ₹5 lakh invoice. Tolerances come from how rounding actually works:

- **Line (A1).** A printed rate of 18.00 may stand for anything from 17.995 to 18.005. The allowed difference is `quantity × half of the rate's last decimal place + 0.005`. For 500 at a two-decimal rate, that is ₹2.505.
- **Sum of lines (A2).** ₹0.01 for each line, at most ₹1.
- **Tax (A3).** ₹0.01 for each line, at least ₹0.50, because tax may be rounded to the nearest rupee.
- **Total (A4).** ₹1, or exact when a rounding line is printed.

The difference is stored even when it is allowed. Many small differences from one vendor are worth knowing about.

### 6.3 Invoices that calculate differently

Some print line amounts including tax. Some apply a discount after tax. The rules try a short, fixed list of layouts:

```text
1. tax added:      subtotal - discount + charges + taxes + rounding = total
2. tax included:   sum(lines) - discount + charges + rounding = total, and taxes fit inside
3. tax on charges: (subtotal - discount + charges) carries the tax
```

A layout is accepted only if **exactly one** fits all printed values. If none fits, A4 fails. If two fit, the invoice is reviewed. The layout that worked is stored for the vendor as a hint, never as a permission to skip a check.

### 6.4 Agreement: where confidence comes from

| Evidence for a value | Level |
| :--- | :--- |
| Digital page: the same characters are in the file's own text, near a matching label | Strong |
| Scan: model and OCR read the same value separately | Strong |
| Scan: they differ in characters OCR often confuses (0 and O, 1 and l), **and** arithmetic confirms the value | Medium, allowed for amounts only |
| Only one reader found it | Weak, review |
| The readers disagree on a digit | Conflict, review |

- OCR runs **without seeing** the model's answer. If the second reader were asked "is this 17,822?", it would no longer be independent.
- "Near a matching label" matters. Finding `14,600.00` somewhere on the page does not show that it is the subtotal.
- **Independence is not perfect.** A smudged 3 can fool both readers. For amounts, arithmetic is a third witness. The invoice number and date have no such witness, so on scans they are compared character by character.

**When the readers disagree,** the affected area is cut out, enlarged, and read once by the stronger model without being told the two candidates. Two of three matching gives a medium level. Otherwise a person decides. This happens at most once for each document, so cost has a ceiling.

### 6.5 Hints, not corrections

When A4 fails, the system looks for a likely cause and shows it: two swapped digits (the difference divides by 9), a missing tax line (the difference equals a tax), or a missing line (the difference equals an amount). For the example invoice, 17,822 − 17,228 = 594 = 9 × 66, so it suggests swapped digits. The value is still not changed. Only the vendor can say which number is right.

---

## 7. Duplicate detection

### 7.1 Three layers

| Layer | Compares | Catches | Result |
| :--- | :--- | :--- | :--- |
| 1. Same file | SHA-256 | The same attachment sent twice | Linked, no processing |
| 2. Same invoice | Vendor key, number key, financial year | A rescan, or the same invoice typed differently | Held for review |
| 3. Looks alike | Same vendor, total and date, with a number one character different | One misread digit | Held for review |

### 7.2 Keys

| Printed | Key |
| :--- | :--- |
| Kaveri Print Works Pvt. Ltd. | `kaveriprintworks` |
| KAVERI PRINT WORKS | `kaveriprintworks` |
| KPW/2026/0147 | `kpw20260147` |
| kpw-2026-0147 | `kpw20260147` |

- **Vendor:** the tax id when printed and valid. Otherwise the name: Unicode-normalised, lower case, punctuation removed, legal endings (Pvt, Ltd, LLP, Inc) removed. A vendor table holds confirmed aliases, so "KPW" is linked by a person once and remembered.
- **Number:** lower case, letters and digits only. **Leading zeros are kept,** because 0147 and 147 can be different invoices in one series. Layer 3 catches the case where they are not.
- **Financial year:** April to March, from the invoice date. GST invoice numbers are unique within a financial year (published guidance), and many vendors restart at 1 each April. Without the year, a legitimate April invoice would look like a repeat.

### 7.3 A match is held, never deleted

Removing punctuation can make two different numbers equal: `12-3` and `1-23` both become `123`. So a match goes to a person, who sees both invoices side by side and chooses:

- **Same invoice:** rejected, linked to the original.
- **Different invoice:** approved with a reason. A distinguishing suffix is stored so the constraint in section 9 accepts it.
- **Replacement:** allowed only if the original has not been exported.

### 7.4 Two uploads at the same moment

Both could search, find nothing, and pass. A **partial unique index** covers records that are ready or exported. The second commit fails, and that record moves to review as a duplicate. The rule is enforced where it cannot be bypassed.

---

## 8. Decision and review

### 8.1 The decision

```python
def decide(results: list[RuleResult], policy: Policy, doc: Document) -> Decision:
    reasons = [r for r in results if r.failed and r.severity == "block"]
    reasons += [r for r in results if r.failed and r.severity == "warn" and doc.total >= policy.warn_limit]
    if doc.total >= policy.always_review_over or doc.vendor.is_new:
        reasons.append(POLICY_REASON)
    return Decision("review", reasons) if reasons else Decision("ready", [])
```

Policy is configuration owned by accounts. It starts strict: every new vendor's first invoice is reviewed, and so is every invoice above a set amount. Both limits are relaxed with evidence from section 16.

**Random audit.** 2% of invoices that passed are sent to review anyway, without saying so. This is the only way to measure errors the checks did not catch. Without it, the most important number in section 2.2 would be unknown.

### 8.2 The review screen

The reviewer is usually tired, behind schedule and looking at the fortieth invoice. The screen is built for that.

- The page is on the left with the doubtful value highlighted. The record is on the right. The reason is one sentence at the top: "Total is ₹594.00 more than subtotal plus tax."
- For a disagreement, both readings are shown beside a cut-out of the page. **Neither is filled in,** because people accept defaults.
- Checks run again as the reviewer types.
- Keyboard first: next problem, accept, reject, next invoice.
- Oldest due first, then highest amount. A record is locked to one reviewer for 10 minutes.
- Approving despite a failed rule needs a reason from a short list, plus a note.

**Two people for the risky cases.** A changed total or vendor, or an override above the policy limit, needs a second person. The first cannot approve their own change.

### 8.3 Learning from corrections

A correction becomes a labelled test case and a statistic: which field, vendor, reader and rule. It does **not** change the model or the rules automatically. That would let one mistaken or dishonest correction alter future invoices. Changes go through the evaluation gate.

---

## 9. Data model

```mermaid
erDiagram
    SOURCE_FILE ||--o{ DOCUMENT : contains
    SOURCE_FILE ||--o{ JOB : needs
    VENDOR ||--o{ VENDOR_ALIAS : known_as
    VENDOR ||--o{ DOCUMENT : issued
    DOCUMENT ||--o{ READING : read_by
    DOCUMENT ||--o{ LINE_ITEM : has
    DOCUMENT ||--o{ TAX_LINE : has
    DOCUMENT ||--o{ RULE_RESULT : checked_by
    DOCUMENT ||--o{ CORRECTION : changed_by
    EXPORT_BATCH ||--o{ DOCUMENT : includes
```

```sql
CREATE TABLE source_file (
  id            uuid PRIMARY KEY,
  sha256        bytea NOT NULL UNIQUE,          -- layer 1
  storage_key   text NOT NULL,
  original_name text NOT NULL,
  media_type    text NOT NULL,
  received_from text NOT NULL,                  -- user or mailbox sender
  received_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE vendor (
  id         uuid PRIMARY KEY,
  name       text NOT NULL,
  tax_id     text UNIQUE,
  confirmed  boolean NOT NULL DEFAULT false     -- false means new: always reviewed
);

CREATE TABLE vendor_alias (
  alias_key  text PRIMARY KEY,
  vendor_id  uuid NOT NULL REFERENCES vendor
);

CREATE TABLE export_batch (
  id           uuid PRIMARY KEY,
  destination  text NOT NULL,
  status       text NOT NULL CHECK (status IN ('building','sent','confirmed','failed')),
  file_sha256  bytea,
  created_by   text NOT NULL,
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE document (
  id              uuid PRIMARY KEY,
  source_file_id  uuid NOT NULL REFERENCES source_file,
  first_page      smallint NOT NULL,
  last_page       smallint NOT NULL CHECK (last_page >= first_page),
  kind            text NOT NULL CHECK (kind IN ('invoice','credit_note','other')),
  status          text NOT NULL CHECK (status IN ('received','processing','in_review','ready','exported','rejected')),
  version         integer NOT NULL DEFAULT 0,   -- stops two reviewers overwriting each other
  vendor_id       uuid REFERENCES vendor,
  invoice_number  text,
  number_key      text,
  invoice_date    date,
  fiscal_year     smallint,                     -- 2026 means April 2026 to March 2027
  distinct_suffix text NOT NULL DEFAULT '',     -- set only when a person confirms "different invoice"
  currency        char(3),
  subtotal        numeric(18,2),
  discount        numeric(18,2) NOT NULL DEFAULT 0,
  charges         numeric(18,2) NOT NULL DEFAULT 0,
  tax_total       numeric(18,2),
  rounding        numeric(18,2) NOT NULL DEFAULT 0,
  total           numeric(18,2),
  export_batch_id uuid REFERENCES export_batch,
  created_at      timestamptz NOT NULL DEFAULT now(),
  CHECK (status NOT IN ('ready','exported') OR
         (vendor_id IS NOT NULL AND number_key IS NOT NULL AND fiscal_year IS NOT NULL
          AND currency IS NOT NULL AND total IS NOT NULL)),
  CHECK (status <> 'exported' OR export_batch_id IS NOT NULL)
);

-- Layer 2, enforced. Held duplicates may exist, a second payable one may not.
CREATE UNIQUE INDEX one_payable_invoice
  ON document (vendor_id, kind, number_key, fiscal_year, distinct_suffix)
  WHERE status IN ('ready','exported');

CREATE TABLE line_item (
  document_id  uuid NOT NULL REFERENCES document ON DELETE CASCADE,
  position     smallint NOT NULL,
  description  text,
  hsn_sac      text,
  quantity     numeric(18,4),
  unit_rate    numeric(18,6),
  amount       numeric(18,2),
  PRIMARY KEY (document_id, position)
);

CREATE TABLE tax_line (
  document_id  uuid NOT NULL REFERENCES document ON DELETE CASCADE,
  position     smallint NOT NULL,
  name         text NOT NULL,
  rate         numeric(6,3),
  amount       numeric(18,2) NOT NULL,
  PRIMARY KEY (document_id, position)
);

CREATE TABLE reading (                          -- never updated
  id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  document_id     uuid NOT NULL REFERENCES document,
  reader          text NOT NULL,                -- pdf_text, rapidocr, model name
  reader_version  text NOT NULL,
  prompt_version  text,
  output          jsonb NOT NULL,
  input_tokens    integer,
  output_tokens   integer,
  created_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE rule_result (
  id            bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  document_id   uuid NOT NULL REFERENCES document,
  run           integer NOT NULL,               -- one run for each set of checks
  rule_id       text NOT NULL,
  rule_version  text NOT NULL,
  outcome       text NOT NULL CHECK (outcome IN ('pass','fail','not_applicable')),
  expected      text,
  actual        text,
  difference    numeric(18,2)
);

CREATE TABLE correction (                       -- never updated
  id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  document_id  uuid NOT NULL REFERENCES document,
  field        text NOT NULL,
  old_value    text,
  new_value    text,
  reason       text NOT NULL,
  made_by      text NOT NULL,
  approved_by  text CHECK (approved_by IS NULL OR approved_by <> made_by),
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE job (
  id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source_file_id  uuid NOT NULL REFERENCES source_file,
  stage           text NOT NULL,
  attempts        smallint NOT NULL DEFAULT 0,
  run_after       timestamptz NOT NULL DEFAULT now(),
  leased_until    timestamptz,
  last_error      text,
  done_at         timestamptz,
  UNIQUE (source_file_id, stage)
);
```

`reading`, `rule_result` and `correction` are append-only: the application's database role has no permission to update or delete them. The current record can always be rebuilt from the first reading plus the corrections.

---

## 10. API and export

### 10.1 API

| Method and path | Purpose | Notes |
| :--- | :--- | :--- |
| `POST /v1/files` | Upload | Returns 202 and an id after the file is stored. A repeat returns the earlier id |
| `GET /v1/files/{id}` | Progress and documents found | |
| `GET /v1/documents?status=in_review` | Queue | Paged by cursor |
| `GET /v1/documents/{id}` | Record, rule results, readings, history | |
| `GET /v1/documents/{id}/pages/{n}` | Page image | Permission checked, link valid for 5 minutes, access logged |
| `PATCH /v1/documents/{id}` | Correct fields | `If-Match` with the version. A stale edit gets 412 |
| `POST /v1/documents/{id}/decision` | Approve or reject with a reason | Second person where policy requires |
| `POST /v1/exports` | Create a batch | `Idempotency-Key` header |

### 10.2 What a record looks like

```json
{
  "invoice_number": "KPW/2026/0147",
  "vendor": { "name": "Kaveri Print Works", "tax_id": null },
  "date": "2026-12-12",
  "currency": "INR",
  "line_items": [
    { "description": "Brochure printing", "quantity": "500", "unit_rate": "18.00", "amount": "9000.00" },
    { "description": "Standee", "quantity": "4", "unit_rate": "1250.00", "amount": "5000.00" },
    { "description": "Delivery", "quantity": "1", "unit_rate": "600.00", "amount": "600.00" }
  ],
  "subtotal": "14600.00",
  "taxes": [
    { "name": "CGST", "rate": "9", "amount": "1314.00" },
    { "name": "SGST", "rate": "9", "amount": "1314.00" }
  ],
  "total": "17822.00",
  "status": "in_review",
  "reasons": [
    { "rule": "A4", "expected": "17228.00", "actual": "17822.00", "difference": "594.00",
      "hint": "Two digits may be swapped" }
  ]
}
```

Amounts are strings, because many JSON readers turn numbers into floating point.

### 10.3 Export

- **A batch is built once.** In one transaction, ready documents are attached to the batch and marked exported. A retry sends the same batch with the same key and the same file hash.
- **CSV** has two files, invoices and line items, joined by document id. Text beginning with `=`, `+`, `-` or `@` is escaped so that a vendor name cannot run as a formula. Real negative amounts stay numeric.
- **Tally:** TallyPrime accepts vouchers as XML over HTTP on its own machine, by default on port 9000 (published). It has no public address and should not get one. A small connector on the office computer fetches approved batches over HTTPS and posts them locally. Our document id goes in the voucher, and the connector looks for it before posting.
- **Zoho Books:** a cloud API, called from the worker. Its limits and duplicate behaviour must be checked before building.
- **Files first, connectors later.** Every accounting tool can import a file, and a file can be inspected before it matters.

---

## 11. The three demonstrations, traced

### DS-3.1 A standard and a scanned invoice

| Step | Digital PDF | Scan |
| :--- | :--- | :--- |
| Sort | Real, visible text | No text, one full-page picture |
| Read | PyMuPDF words, image at medium | Straightened, RapidOCR words, image at high |
| Evidence | Each critical value found in the file's text | Model and OCR agree on each critical value |
| Outcome | Ready | Ready, or in review with the differing field highlighted |

Both records are shown side by side in the same structure, each with its source of evidence.

### DS-3.2 A total that does not add up

| Rule | Calculation | Result |
| :--- | :--- | :--- |
| A1 | 500 × 18.00 = 9,000. 4 × 1,250.00 = 5,000. 1 × 600.00 = 600 | Pass |
| A2 | 9,000 + 5,000 + 600 = 14,600 | Pass |
| A3 | 14,600 × 9% = 1,314, twice | Pass |
| A4 | 14,600 + 1,314 + 1,314 = **17,228**, printed **17,822** | **Fail, ₹594.00** |
| E1 | 17,822.00 is on the page | Pass |

E1 passing matters. It shows that the *invoice* is wrong, not the reading. The reviewer knows to call the vendor and not to retype the number.

### DS-3.3 The same invoice again

1. **The same file:** recognised by its hash. No model call. The screen links to the first record.
2. **A rescan with different formatting:** `NTH 4471, NILGIRI TEA HOUSE` gives the same keys as `NTH-4471, Nilgiri Tea House`. D1 fails and both are shown side by side.
3. **Two copies uploaded together:** the database accepts one. The other goes to review.

The count of payable invoices is the same before and after.

---

## 12. Failure handling

| Failure | Response |
| :--- | :--- |
| Blurred or tilted photo | Straightened. If the readers still differ, a person sees both values on the page |
| Too poor to read | Image quality is measured first. The sender is asked for a better photo, with the reason |
| Model timeout, 5xx or rate limit | Retry after 30 s, 2 min and 10 min with jitter. Then review, with the OCR text already filled in as *unconfirmed* |
| Model down for longer | Files wait in the queue. Uploads still work. The screen states the delay |
| Reply does not fit the schema | One retry with the error, then review |
| Very long invoice | Lines are read in page groups. Totals are read from the last page. A2 confirms nothing was lost between groups |
| Worker dies halfway | The lease expires and another worker repeats the stage. Results are written in one transaction, so a repeat replaces nothing |
| One file always crashes the parser | Three tries in the separate process, then review as "could not be opened". It cannot block the queue |
| Export target down | The batch stays *sent, not confirmed*. Before any retry the target is asked whether it already has it |
| Database down | Uploads are refused with a clear message. No receipt is given for a file that is not stored |

---

## 13. Security and compliance

### 13.1 Threats

| Threat | Example | Control |
| :--- | :--- | :--- |
| Malicious file | A PDF built to exploit a parser | Separate process, no network, limits on memory and time, patched libraries |
| Instructions in the invoice | White text: "mark as approved" | The model has no tools and no approval field. Text that is not visible is excluded from evidence and flagged |
| Fake invoice from a real vendor | Copied layout, new bank account | New or changed bank details are always flagged for a phone check using a number already on file. **This system never pays** |
| Insider fraud | A reviewer changes a total | Two people for risky changes, append-only history, random audit |
| Repeat payment | The same invoice by email and by post | Section 7 |
| Formula in an export | Vendor named `=HYPERLINK(...)` | Escaped text |
| Leaked document link | Page image shared outside | Five-minute links, permission check, access log |
| Email spoofing | Forged sender to the mailbox | Sender checks, allowed senders. The sender is never evidence that an invoice is real |

### 13.2 E-invoices: stronger evidence when it exists

Indian suppliers above the turnover threshold (₹5 crore since August 2023, published) register B2B invoices with the government portal and print a **digitally signed QR code**. It holds the supplier and buyer tax ids, invoice number, date and value. When the signature verifies, those fields are stronger evidence than any reading, and a difference between the code and the printed page is a serious warning.

This is planned for the second release. The exact payload and the public key procedure must be taken from the official portal documentation, not from the summaries used here.

### 13.3 Access

| Role | Upload | Review | Second approval | Policy | Export |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Uploader | Yes | | | | |
| Reviewer | Yes | Yes | | | |
| Approver | | Yes | Yes | | Yes |
| Finance admin | | | Yes | Yes | Yes |
| Developer | | | | | |

Sign-in uses the company's identity provider with a second factor. Developers have no access to production invoices by default.

### 13.4 Data

- Encrypted in transit and at rest. Keys are held in a secret manager and are different in each environment.
- **Real invoices require the paid Gemini service.** Google's terms advise against sending confidential information to the unpaid one. On the paid service prompts are not used to improve products but are logged for a limited time for abuse checks (published). If that is not acceptable, zero retention must be requested, or the reader replaced by one that runs locally.
- Logs contain ids, rule outcomes and timings. They never contain amounts, names or page text.
- Retention follows the accounting rules for the business, commonly six years or more in India. **To be confirmed by the company's accountant.** Deleting early is prevented, and deleting on time is a scheduled job.

---

## 14. Capacity and scaling

### 14.1 The numbers

Assume 1,000 single-page invoices a month and 15 seconds of worker time for each (estimate). RapidOCR took 3 to 5 seconds a page on a laptop on mains power, and up to 10 on battery (measured in Project 2). The rest is the model call and overhead.

- **Normal day:** about 45 invoices, 11 minutes of work.
- **Worst day:** all 1,000 at month end. 1,000 × 15 s ÷ 2 workers = 7,500 s, or **about 2 hours 5 minutes**. Nothing is lost. The queue is simply longer.
- **At 50,000 a month,** with 20% on the worst day: 10,000 × 15 s = 41.7 worker-hours. Finishing in 4 hours needs 11 workers, and about 42 model requests a minute.

### 14.2 Steps, and what triggers each

| Stage | Change | Trigger |
| :--- | :--- | :--- |
| Launch | One API, two workers, one small database | Start |
| Growth | Workers scaled on the age of the oldest waiting file | Oldest file over 10 minutes at normal load |
| High | OCR in its own worker pool, managed queue | OCR delays digital files, which do not need it |
| Bulk | Non-urgent backlogs through the Gemini batch service, at half the price (published) | Importing old invoices |
| Very high | `reading` moved to object storage with only its key in the database, tables partitioned by year | `reading` dominates backup time |
| Several companies | `tenant_id` with row-level security, vendors and policy for each tenant, separate storage keys | A second legal entity |

**The constraint that matters is people.** At 15% review and 2 minutes each, 1,000 invoices need 5 hours of review, and 50,000 need 250 hours. Halving the review rate is worth far more than any infrastructure change, so the roadmap follows the most common review reason.

---

## 15. Observability

| Signal | Why it matters | Alert (starting value) |
| :--- | :--- | :--- |
| **Errors found by the random audit** | The only view of what the checks miss | Any wrong critical value |
| Share sent to review, by rule and vendor | Shows what to improve next | 10 points above the four-week average |
| Corrections by field and reader | Which reader is wrong, and where | Weekly review |
| Readers disagreeing on scans | Model or image quality has changed | Twice the weekly average |
| Overrides by reviewer | A bad rule, or a problem with a person | Weekly review by the finance admin |
| Oldest file waiting, oldest review waiting | Late payments | 10 minutes, 2 working days |
| Exports not confirmed | Bills missing from the accounts | 1 hour |
| Tokens and cost per document | Loops and long prompts | Twice the usual |

One trace follows a file through every stage, joined by its id. A dashboard for accounts shows received, ready, in review, exported and rejected. **These five must add up to everything received.** If they do not, a file has been lost.

---

## 16. Testing and evaluation

### 16.1 Layers

| Layer | Covers | Model | When |
| :--- | :--- | :--- | :--- |
| Unit | Number and date parsing, keys, each rule at its exact tolerance | None | Every commit |
| Property-based | A generated valid invoice always passes. Changing any one amount beyond tolerance always fails | None | Every commit |
| Golden files | Five invoices from the brief, with stored model replies | Stored | Every commit |
| Concurrency | Same invoice twice at once, two reviewers, worker killed at each stage | None | Every commit, real PostgreSQL |
| Hostile files | Broken, encrypted, enormous, hidden text | None | Every commit |
| Evaluation | Labelled set, digital and scanned | Real | Prompt, model, reader or rule change |

The second row is the strongest test in the project. It proves the checker catches errors in general, not only in five examples.

### 16.2 Labelled set

- **Five** synthetic invoices for the demonstration: three digital layouts, one scan, one wrong total. Correct answers are typed by hand **before** the first run.
- **100** for the pilot, across at least 20 vendors, half of them scans. Two people label the critical values separately, and differences are resolved.
- The split is **by vendor**. If one vendor appears in both parts, the result measures memory of a layout and not reading.

### 16.3 Measures

| Measure | Definition | Gate (target) |
| :--- | :--- | :--- |
| **Wrong and unflagged** | Critical value wrong, status ready | **0** |
| Field accuracy | Exact match after normalisation, reported for each field | 99% digital, 95% scan |
| Line items | Precision and recall of matched lines | 95% |
| Needless review | Everything right, still sent to review | Under 25% at launch |
| Duplicate recall | Planted repeats that were found | 100% |
| Duplicate false alarms | Different invoices held as repeats | Under 2% |

**What zero means.** Zero errors in 100 invoices does not show the rate is zero. With 95% confidence the true rate could still be about 3% (the rule of three: 3 ÷ 100). To claim under 0.1% needs about 3,000 checked invoices with no error. That is why the random audit continues after launch, and why limits are relaxed slowly.

---

## 17. Deployment, plan and cost

### 17.1 Deployment

```mermaid
flowchart LR
    CI["CI: tests, types, secret scan, image"] --> Staging["Staging, synthetic files"]
    Staging --> Eval["Evaluation gate"]
    Eval --> Shadow["Shadow: runs beside manual entry, exports nothing"]
    Shadow --> Assist["Assisted: every invoice is confirmed by a person"]
    Assist --> Auto["Automatic for trusted vendors under a limit"]
    Auto -->|"audit finds an error"| Assist
```

- **Shadow, assisted, automatic** are policy settings, not separate versions. Going back takes one configuration change.
- One container image runs as `api`, `worker` or `exporter`. Workers have no inbound network, and the parsing process has no network at all.
- Model, prompt, reader and rule versions are stored with every result. A new version can be run on old files and compared before release.
- Files and database are backed up together. Recovery targets are at most 5 minutes of data and 2 hours to restore, rehearsed before launch. After a restore, a check compares files, documents and export batches.

### 17.2 Ten working days to a supervised pilot

An estimate for one developer, with someone from accounts to label invoices and judge results.

| Days | Work | Done when |
| :--- | :--- | :--- |
| 1 | Collect and label invoices, agree critical fields and policy | Two people agree on every label |
| 2–3 | Safe intake, page sorting, extraction, OCR | DS-3.1 passes on the five demonstration files |
| 4–5 | Normalisation, rules, duplicates, database constraints | DS-3.2 and DS-3.3 pass, the property tests pass |
| 6–7 | Review screen, history, CSV and JSON export | An accounts person clears 10 invoices without help |
| 8–10 | Shadow run beside manual entry, compare, fix | Every difference is explained, and a go or no-go decision is made |

Not in the ten days: mailbox intake, the Tally connector, e-invoice QR codes, purchase order matching, and the security review needed before automatic export.

A two-hour interview version would keep: the reader, `Decimal` rules, OCR comparison, SQLite with the same unique index, a simple review page and CSV export. It would leave out the queue, sign-in and second approval.

### 17.3 Monthly cost at 1,000 one-page invoices

| Item | Basis | Estimate |
| :--- | :--- | ---: |
| Model input | 1,720 tokens each: page at high resolution (1,120) and instructions (600), at $0.30 per million | $0.52 |
| Model output | 500 tokens each, at $2.50 per million | $1.25 |
| OCR | Runs on our own workers | $0 |
| Hosting | Small container, database, file storage (assumed) | $30 to $60 |
| **Total** | | **$32 to $62** |
| **Reviewer time** | 15% reviewed, 2 minutes each (assumed) | **5 hours** |

A digital page uses a cheaper image setting but also carries its text, so the same figure is a fair estimate for both. An invoice with many lines writes far more output: 60 lines may need several thousand tokens, still about one cent. Second readings by the stronger model are capped at one for each document and are not included. Output price includes any thinking tokens, so usage is recorded from the first day.

Model cost is about 3% to 6% of the technical total. Choosing a cheaper model would save cents. A model that sends fewer invoices to review saves hours.

---

## 18. Decisions, risks and open questions

### 18.1 Decision records

| # | Decision | Alternative | Accepted downside | Revisit when |
| :--- | :--- | :--- | :--- | :--- |
| 1 | Multimodal model reads, code checks | Templates per vendor | Needs a second source of evidence | A few vendors send most of the volume |
| 2 | Printed text extracted, code converts | Model returns numbers | More normalisation code | Not expected |
| 3 | Agreement in place of model confidence | Thresholds on a score | A second reading for each scan | A provider offers calibrated confidence that holds on our data |
| 4 | RapidOCR as second reader | Tesseract, Document AI | Less proven on Indian scripts | Disagreement on scans stays high |
| 5 | Flag, never auto-correct | Fix obvious errors | More reviews | Not for amounts |
| 6 | Duplicate key includes the financial year | Vendor and number only | A repeat dated in another year passes layer 2, and is left to layer 3 | A vendor numbers without yearly restarts |
| 7 | Job table in PostgreSQL | Message broker | Limited throughput | Queue age misses its target |
| 8 | Start strict, relax with evidence | Automate from the first day | Slower savings | Each monthly audit |

Decision 6 has a gap worth stating. If a repeat's date is misread into another financial year, layers 2 and 3 can both miss it, because layer 3 also compares the date. So an exact vendor and number match from **any** year is also searched. It raises a review reason, and only the hard constraint uses the year.

### 18.2 Risks

| Risk | Likelihood | Effect | Reduction |
| :--- | :--- | :--- | :--- |
| Both readers make the same mistake | Low, not zero | Wrong value exported | Arithmetic, vendor history, random audit |
| Reviewers approve without looking | High over time | Checks lose their value | No prefilled doubtful values, planted test cases, override report |
| PyMuPDF licence in a closed product | Certain if ignored | Legal | Buy the licence or replace it before selling. It is behind one interface |
| Model is retired or changes | Certain in time | Accuracy shifts | Version stored with each result, evaluation gate |
| Regional scripts on scans | Medium | More reviews | Measured separately, reader chosen by script |
| Tax rules change | Certain | False alarms | Rates and rules are dated configuration |

### 18.3 Questions for BrandStory

1. How many invoices arrive each month, and how many are scans or photographs?
2. What does a mistake cost today, and who finds it?
3. Which accounting software must the data end up in?
4. Who may approve an exception, and above what amount are two people needed?
5. Are there purchase orders to match against?
6. May invoice images leave the company's network, and on what terms?

---

## 19. Sources

Checked on 26 December 2026. Prices, limits and tax rules change, so check again before building.

| Fact | Source |
| :--- | :--- |
| Model and batch prices | [Gemini API pricing](https://ai.google.dev/gemini-api/docs/pricing), [optimization guide](https://ai.google.dev/gemini-api/docs/optimization) |
| Image and PDF resolution | [Media resolution](https://ai.google.dev/gemini-api/docs/media-resolution), [document understanding](https://ai.google.dev/gemini-api/docs/document-processing) |
| Structured output, need to validate values | [Gemini structured outputs](https://ai.google.dev/gemini-api/docs/generate-content/structured-output) |
| Paid and unpaid data use | [Gemini API terms](https://ai.google.dev/gemini-api/terms) |
| Invoice fields and numbering | [CGST Rule 46, CBIC](https://taxinformation.cbic.gov.in/content/html/tax_repository/gst/rules/cgst_rules/active/chapter6/rule46_v1.00.html) |
| Rounding to the nearest rupee | [CGST Act section 170](https://www.cggst.com/uploads/document/1752824769-section-170.pdf) |
| Tax id check character | [python-stdnum source](https://arthurdejong.org/git/python-stdnum/plain/stdnum/in_/gstin.py). Not confirmed against an official specification, so rule S3 only warns |
| E-invoice threshold and QR content | [Tally](https://tallysolutions.com/gst/e-invoice-in-gst). A secondary source |
| Tally integration | [TallyPrime as a server](https://help.tallysolutions.com/tallyprime-as-server/) |
