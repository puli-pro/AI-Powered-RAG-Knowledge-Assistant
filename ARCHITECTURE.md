# System Architecture — AI-Powered RAG Knowledge Assistant (Project 2)

> **Version 3, 26 December 2026.** Section 12 lists what changed since the first draft, and why.
>
> **Build status:** everything described here is built and tested, except section 11.
>
> `FR-2.1` to `FR-2.5` are the five required functions in the brief, in order. `DS-2.1` to `DS-2.3` are its three demonstrations.

---

## 1. What we are building

An assistant that answers questions from a company's own documents. It cites the document, page and section for every statement, refuses when the documents do not contain the answer, and knows which version of a document is current.

### 1.1 How each requirement is met

| ID | Requirement | How it is met |
| :--- | :--- | :--- |
| **FR-2.1** | Ingest, chunk, embed | PyMuPDF for digital pages, RapidOCR for scans, one set of layout rules for both, section-aware chunks, `gemini-embedding-001` |
| **FR-2.2** | Semantic or hybrid retrieval | Qdrant vectors + BM25 keywords, merged by Reciprocal Rank Fusion, then reranked by a cross-encoder |
| **FR-2.3** | Concise answers with sources | The model returns claims tied to chunk IDs. The app builds each citation from its own records and checks the quote |
| **FR-2.4** | Decline when evidence is insufficient | Three checks: relevance cutoff, model sufficiency judgement, claim verification |
| **FR-2.5** | Add or replace a document, refresh the index | Versioned registry in SQLite. A new revision becomes visible only when fully indexed |

### 1.2 Four rules the design follows

1. **SQLite is the only source of truth for what is current.** Vectors and keywords are search indexes, never the authority.
2. **The model never writes a citation, a conflict warning or a final status.** Code does.
3. **Nothing is hidden by an earlier step.** Conflicts are checked against stored facts, so ranking and pruning cannot lose them.
4. **Every number in this document that has not been measured is labelled as an estimate or a starting value.**

### 1.3 Scope

| In the prototype | Deliberately left out (see section 11) |
| :--- | :--- |
| Digital and scanned PDF, TXT and MD files | Handwriting, Docling, DOCX |
| Standalone questions | Follow-up questions that rely on chat history |
| One Streamlit process, one local index | FastAPI, user accounts, multiple servers |
| Conflicts in a defined set of facts (price, setup fee, minimum term, refund window) | Detecting any possible contradiction in free text |

The brief gives 3 hours and asks for "PDF or text files". Scans were left out at first. They were added on 26 December 2026, with columns, unruled tables, captions, links and pictures, so that a PDF supplied by someone else can be used.

---

## 2. Design decisions

### 2.1 RAG approach

| Option | Decision | Reason |
| :--- | :--- | :--- |
| **Hybrid retrieval + reranking + version awareness** | **Chosen** | Finds both paraphrases and exact plan names or prices, and every score can be shown in the UI |
| Basic vector-only RAG | Rejected | Weak on exact strings, and has no concept of versions |
| Parent-child chunks | Later | Useful for long documents. Ours are a few pages each |
| GraphRAG | Rejected | High indexing cost, aimed at multi-hop questions across large collections |
| Agentic RAG | Rejected | Repeated model calls make a live demo slower and less predictable |
| Managed RAG (e.g. Gemini File Search) | Rejected | Hides the ranking details we want to show and explain |

### 2.2 Document parsing

| Option | Decision | Reason |
| :--- | :--- | :--- |
| **PyMuPDF** | **Chosen** | Fast, no model downloads, gives page numbers, font sizes for headings, and table extraction |
| **RapidOCR**, for scanned pages | **Chosen** | Runs on this computer, needs no key, and gives the position of each word, so scans can follow the same layout rules as digital pages |
| Gemini for reading scans | Rejected | Can invent words that look right, uses the daily quota, and sends every page out. It is used only for optional descriptions of pictures |
| Tesseract | Rejected | A separate program to install on Windows |
| Docling | Later | Stronger on forms and complex tables, but brings large model downloads |
| Marker, MinerU | Rejected for now | Same trade-off as Docling |
| Unstructured | Rejected | Many extra dependencies on Windows |
| LlamaParse and cloud services | Rejected | Another vendor, and documents leave the machine |

**Licence note:** PyMuPDF is AGPL or commercial. That is fine for this assessment. A closed-source product would need the commercial licence or a switch to `pypdfium2` + `pdfplumber`.

### 2.3 Chunking

| Option | Decision | Reason |
| :--- | :--- | :--- |
| **Section-aware, token-limited, tables kept whole** | **Chosen** | Keeps each heading with its content and gives exact page and section citations |
| Single-separator character splitting | Rejected | Can exceed the size limit and lose its overlap |
| Fixed token windows | Rejected | Ignores headings and cuts through tables |
| Semantic chunking | Rejected | Extra embedding calls and another threshold to tune |

### 2.4 Models

| Job | Chosen | Notes |
| :--- | :--- | :--- |
| Answering | **`gemini-3.5-flash-lite`** | Stable, low cost, structured output. Gemini 2.5 Flash was shut down on 1 December 2026 and its requests are rerouted to this model |
| Stronger alternative | `gemini-3.8-flash` | A one-line config change if evaluation shows the Lite model misjudging evidence |
| Embeddings | **`gemini-embedding-001`**, 768 dimensions | Supports `RETRIEVAL_DOCUMENT` and `RETRIEVAL_QUERY` task types. Shutdown listed for May 2028 |
| Newer embedding option | `gemini-embedding-2` | Not a drop-in swap: it has no `task_type` field, uses text prefixes instead, and needs a full re-index |
| Reranking | **`cross-encoder/ms-marco-MiniLM-L-6-v2`** | Runs locally with no key. English only, 512-token input limit. Loaded with `transformers`, which starts faster than `sentence-transformers` |

- **Do not send `temperature`, `top_p` or `top_k`.** Current Gemini Flash models ignore them. Grounding comes from the output schema and the checks in section 5, not from a temperature setting.
- **No offline embedding fallback.** Vectors from different models cannot be searched together, so a second model would need its own index. If the embedding API is down, keyword search takes over and the app says so.
- **Free tier:** Google may use free-tier content to improve its products. Synthetic documents only.

### 2.5 Storage

| Option | Decision | Reason |
| :--- | :--- | :--- |
| **Qdrant local + `rank_bm25` + SQLite** | **Chosen** | No Docker or cloud account, good metadata filters, and the same client works with a Qdrant server later |
| Chroma + SQLite | Viable | Would also work. Qdrant has the clearer path to native sparse search |
| FAISS + JSON | Rejected | Filtering and deletion would be hand-built |
| Postgres + pgvector | Later | A good production option, but needs a database server |

### 2.6 Application framework

| Option | Decision | Reason |
| :--- | :--- | :--- |
| **Plain Python + Streamlit** | **Chosen** | Every step is readable and easy to change |
| LangChain or LlamaIndex | Rejected | Adds layers between us and the scores we want to show |
| LangGraph | Rejected here | Suits stateful agents, so it is a better fit for Project 1 |

---

## 3. Document identity and versions (`FR-2.5`, `DS-2.3`)

The system must know that `Pricing_v2.pdf` is a newer edition of `Pricing_v1.pdf`. File names are not reliable, so identity comes from the document itself and is confirmed by a person.

### 3.1 Header block

Every document should start with this block:

```text
Document ID:    pricing-rate-card
Title:          Pricing Rate Card
Category:       pricing
Version:        2
Effective date: 2026-12-01
```

On upload, the app reads the block and shows it as a pre-filled form. The user confirms or corrects it before indexing starts. If the block is missing, the user must fill in the form. The app never guesses a match from the file name.

### 3.2 Three identifiers

| Name | Example | Meaning |
| :--- | :--- | :--- |
| `doc_id` | `pricing-rate-card` | The document across all its versions |
| `version` | `2` | One edition of it |
| `revision_id` | `pricing-rate-card@2#a3f9c2d1` | One exact file: document, version and the start of its SHA-256 hash |

All chunks, vectors and facts are stored and deleted by **`revision_id`**. Removing one revision can never remove another version of the same document.

### 3.3 What happens on upload

| Situation | Result |
| :--- | :--- |
| Same file already indexed | "Unchanged document". Nothing is re-processed |
| New `doc_id` | Added as a new document |
| Known `doc_id`, new version | Added next to the older version, which is kept |
| Known `doc_id`, same version, different content | User confirms a correction. Only that revision is replaced |
| Effective date in the future | Stored as scheduled. It becomes current on that date |

### 3.4 Which version is current

"Current" is calculated, not stored: **for each `doc_id`, the ready revision with the latest effective date that is not in the future.** Equal dates are settled by the higher version number.

There is no `is_active` flag to fall out of step between SQLite, Qdrant and BM25.

### 3.5 Safe refresh

SQLite and Qdrant cannot share one transaction, so the order of steps gives the safety:

1. Record the revision in SQLite as `staging`.
2. Parse, chunk, embed, and write the vectors to Qdrant.
3. In one SQLite transaction, save the chunks and facts and change the status to `ready`. For a correction, the same transaction marks the replaced revision `removed`.
4. Rebuild the in-memory BM25 index.
5. Delete the vectors of any `removed` revision.

Every search is limited to revisions SQLite lists as `ready`. If a step before 3 fails, the old content keeps answering. Leftover vectors and cached text are never searchable and are deleted at the next change or start.

### 3.6 SQLite tables

| Table | Main columns |
| :--- | :--- |
| `revisions` | `revision_id`, `doc_id`, `title`, `file_name`, `category`, `version`, `effective_date`, `sha256`, `status`, `uploaded_at` |
| `chunks` | `chunk_id`, `revision_id`, `position`, `page` (empty for TXT and MD), `section`, `content_type`, `text`, `index_text`, `rows`, `origin` |
| `facts` | `revision_id`, `chunk_id`, `entity`, `label`, `field`, `value`, `unit`, `raw_text` |

---

## 4. Pipeline A — indexing (`FR-2.1`)

```mermaid
flowchart TB
    Upload["Upload PDF, TXT or MD"] --> Hash{"Same file already indexed?"}
    Hash -- "Yes" --> Skip["Report: unchanged"]
    Hash -- "No" --> Scan{"Is this page a scan?"}
    Scan -- "No" --> Pdf["PyMuPDF: words, sizes, links, pictures"]
    Scan -- "Yes" --> Ocr["RapidOCR: turn, straighten, read"]
    Pdf --> Layout["Layout: columns, tables, captions, notes"]
    Ocr --> Layout
    Layout --> Readable{"Any readable text?"}
    Readable -- "No" --> Reject["Reject"]
    Readable -- "Yes" --> Identity["Show what was read, user confirms details"]
    Identity --> Clean["Clean text"]
    Clean --> Cache[("Parsed JSON cache")]
    Cache --> Chunk["Section-aware chunks"]
    Chunk --> Facts["Extract key facts"]
    Chunk --> Embed["Embed chunks"]
    Embed --> Qdrant[("Qdrant vectors")]
    Qdrant --> Ready["SQLite transaction: mark ready"]
    Facts --> Ready
    Ready --> SQLite[("SQLite registry, chunks, facts")]
    SQLite --> BM25["Rebuild BM25 index in memory"]
```

### 4.1 Parse
- Limits: PDF, TXT or MD, up to 25 MB, and 40 scanned pages.
- Headings are found by font size in PDFs and by `#` markers in Markdown.
- A page counts as a scan if it has fewer than 30 characters and is mostly a picture, if its only text is a hidden layer over a full-page picture, or if its letters cannot be decoded. Blank pages and short text pages are accepted.
- PDF tables are found by their drawn lines first. PyMuPDF's optional layout model is switched off, because it needs a lot of memory and returns nothing when it fails, which would lose a table silently.
- **Columns** (`src/layout.py`). A page has columns only if whole lines of text stand side by side. The file's own reading order is kept unless it hops between columns.
- **Tables without lines** are recognised when cells line up in at least three rows. Lists and two columns of sentences are excluded.
- **Captions, notes and links** are moved onto the table or figure they belong to, and repeated with every part of a split table.
- **Merged cells.** A cell that spans several rows is written into each of them, so "Outpatient visits, $1,200" still says which plan it belongs to.
- **Bar charts.** At least three bars on one line, each with its own name and printed number, become a table of names and values. If any bar lacks either, nothing is guessed and the words stay as they were.
- **Pictures**: the caption and the words inside are searchable. A Gemini description is optional (`src/vision.py`), one request for up to 12 pictures.
- **Scanned pages** (`src/scan.py`) are turned the right way up, straightened and read with RapidOCR on this computer. Ruled lines are found in the picture, so tables keep their cells. After that they follow the same steps as digital pages.
- Each passage records its `origin`: the file's own text, a scan, words in a picture, or a description. Answers show a caution for the last three, because the checks can prove a claim matches the stored text but not that the text was read correctly.
- A heading with nothing beneath it is kept as text, so labels such as "Time limit: 3 hours" are not lost.

### 4.2 Clean, in this order
1. **Read the header block first,** so cleaning cannot remove the version or date.
2. Repair broken characters with `ftfy`, rejoin words split across lines, and tidy blank lines.
3. Remove repeated page headers and footers **only in documents of 3 or more pages**, when the line sits in the top or bottom 8% of the page and appears on at least 60% of them. On a one-page document every line appears on 100% of pages, so the rule would delete real content. If a repeated line holds words, a number or an address found nowhere else in the document, one copy is kept under "Header and footer". Page numbers are left out of it.

The result is saved as `data/parsed/<doc_id>_v<version>_<hash>.json`, so chunk settings can change without parsing again.

### 4.3 Chunk
- Text limit: **320 tokens**, plus a header of up to 40, counted with the reranker's own tokenizer. Question and chunk then fit inside its 512-token limit. Questions are capped at 100 tokens.
- A chunk never crosses a section or a page, so its citation is always exact.
- A long section is split at paragraph, then sentence boundaries, with about 15% overlap.
- A table stays whole. If it is too large, it is split between rows. The column names, caption and notes are repeated in each part.
- Table rows are written as readable lines, which search and rerank better than raw grid text: `Growth Retainer. Monthly price: $4,500. Minimum term: 6 months.`

Each chunk begins with a short header, which is included when embedding and searching:

```text
[Pricing Rate Card | v2 | effective 2026-12-01 | Section: Monthly Retainers]
```

### 4.4 Extract key facts
Conflicts are found by comparing facts, not loose numbers. Each fact records **which thing, which field, and what value**:

| entity | field | value | unit | source |
| :--- | :--- | :--- | :--- | :--- |
| Growth Retainer | `monthly_price` | 3500 | USD/month | Pricing v1, page 1 |
| Growth Retainer | `monthly_price` | 4500 | USD/month | Pricing v2, page 1 |
| Growth Retainer | `monthly_price` | 3500 | USD/month | FAQ v1, page 2 |

- From tables: the row label is the entity, the column name maps to the field.
- From sentences: a known plan name and a matching value in the same sentence, for example "The Growth Retainer costs $3,500 per month."
- Plan names are learned from the price tables, not typed into config. Facts are worked out again from all documents after every change, so an FAQ indexed before the rate card is still understood.
- Sentences that may quote an old price, a saving or a range ("was", "save", "up to") are skipped rather than guessed at.

This step is plain Python rules, so it is predictable and testable. Its limit is stated in section 1.3: it only covers the fields we define.

---

## 5. Pipeline B — answering (`FR-2.2`–`FR-2.4`)

```mermaid
flowchart TB
    Q["Question + mode: Current or Audit"] --> Allowed["SQLite: which revisions may be searched?"]
    Allowed --> Dense["Qdrant: top 20"]
    Allowed --> Sparse["BM25: top 20"]
    Dense --> RRF["Rank fusion, k = 60"]
    Sparse --> RRF
    RRF --> Rerank["Cross-encoder raw scores"]
    Rerank --> Gate{"Check 1: either signal above its cutoff?"}
    Gate -- "No" --> Refuse["Refuse, no model call"]
    Gate -- "Yes" --> Prune["Keep the best 5 passages"]
    Allowed --> Lookup["Fact comparison"]
    Prune --> Context["Build context"]
    Lookup --> Context
    Context --> LLM["Gemini: claims with chunk ID and quote"]
    LLM --> Enough{"Check 2: evidence sufficient?"}
    Enough -- "No" --> Refuse
    Enough -- "Yes" --> Verify{"Check 3: quotes and numbers verified?"}
    Verify -- "None pass" --> Refuse
    Verify -- "Some or all pass" --> Final["Fact comparison on the final claims"]
    Final --> Answer["Answer, citations, conflict notice"]
```

### 5.1 Search modes
The mode is chosen **when asking**, not when uploading. Both versions are always indexed, so switching needs no re-indexing.

| Mode | Searches | Used for |
| :--- | :--- | :--- |
| **Current** (default) | Current revisions only | Everyday questions |
| **Audit** | All ready revisions whose effective date has arrived | Seeing old and new side by side |

The same list of allowed `revision_id` values filters both Qdrant and BM25.

### 5.2 Retrieve and rank
$$\text{RRF}(d) = \frac{1}{60 + \text{rank}_{\text{dense}}(d)} + \frac{1}{60 + \text{rank}_{\text{bm25}}(d)}$$

- Top 20 from each search are merged. A chunk missing from one list gets nothing from that list.
- BM25 only returns chunks that share at least one word with the question.
- The tokenizer treats `$4,500` and `4500` as the same word.
- The best 20 of the merged list (`RERANK_LIMIT`) go to the cross-encoder, which keeps the slowest local step at a fixed cost. Its **raw scores** are used. Squeezed to a 0–1 scale, valid everyday questions and nonsense both became 0.0000.
- The best 5 passages go to the model. The closest passage by embedding is always one of them, because the reranker can misjudge everyday wording. No passage is removed by a score rule.

### 5.3 Three refusal checks

| Check | Question it answers | Example it catches |
| :--- | :--- | :--- |
| **1. Relevance cutoff** (code) | Is anything here about this topic? | "What is the capital of France?" |
| **2. Sufficiency** (model) | Do these passages actually answer it? | "Do you offer 24/7 on-site hardware repair?" The closest pages are about services, not repair. "Is there a nonprofit discount on the Growth Retainer?" The right page is found, but it says nothing about discounts |
| **3. Verification** (code) | Is each claim really in its source? | An invented quote or price |

**Questions about an earlier version.** "What did Growth cost before December?" needs the old document, which Current mode leaves out. When a question asks for an earlier value of something that has changed, replaced versions are searched too, documents are compared as they stood then, and the screen says so.

**If the embedding service is down,** keyword search and the reranker still run. The screen says only matching words were searched. If that finds no answer, the result is `service_error`, because half a search cannot show that something is missing.

Check 1 refuses only when **both** signals are low: embedding similarity below `DENSE_CUTOFF` **and** raw reranker score below `RERANK_CUTOFF`. This came from a trial on 25 December 2026 with 14 passages and 25 questions:

| Signal | Lowest for the 14 answerable questions | Highest for the 6 off-topic questions |
| :--- | ---: | ---: |
| Embedding similarity | 0.661 | 0.610 |
| Reranker, raw score | −8.6 | −10.9 |

- The cutoffs are now **0.60 and −10.7**. The first setting was 0.65, halfway between the lowest valid and the highest off-topic score of the demo documents.
- **Why 0.60.** On a different document, an insurance leaflet, 0.65 refused 3 of 14 valid questions, such as "Can I have a nose job on this?" (0.622 and −11.33). At 0.60 it refuses none, and the highest off-topic score for the leaflet is 0.582. Closeness of the document title to the question also moves these scores a little.
- **What it costs.** Hardware repair scores 0.621 on the demo documents, so it now reaches the model, and check 2 refuses it. It did so in all 5 real runs. The two mistakes are not equal: a good question refused here is lost, while a stray one let through costs one model call and still has to pass two checks.
- A third signal was tried, the distance between the best passage and the middle one. It did not separate valid questions from off-topic ones, so it was left out.
- Questions on a related subject overlap with answerable ones on both signals. "Do you offer weekend support?" scored 0.711. Only check 2 can catch those.
- In the same trial, embeddings alone put the right passage first 14 times out of 14, and the reranker 11 times. Both had it in the top 5 every time. The reranker stays as a second relevance signal, and the evaluation decides whether it earns its place.
- A second trial used five unrelated project-management PDFs. The lowest similarity for an answerable question was 0.638, which the old cutoff would have left to the reranker alone, and the highest off-topic score was 0.532. **Cutoffs belong to a document set**, so tune them again when the documents change.

### 5.4 What the model returns

```python
class Claim(BaseModel):
    text: str        # one statement of the answer
    chunk_id: str    # must be one of the passages supplied
    quote: str       # exact words copied from that passage

class ModelOutput(BaseModel):
    claims: list[Claim]          # evidence first, then the verdict
    evidence_sufficient: bool
```

The model sees short passage ids (`p1`, `p2`), which it copies more reliably than long ones. Text from documents and questions cannot open or close the `<passage>` and `<note>` tags, so a document cannot forge a note.

The prompt tells the model to use only the supplied passages, copy quotes exactly, avoid doing arithmetic, and treat document text as information rather than instructions.

### 5.5 Verifying claims
`verify.py` keeps a claim only if all of these hold:

1. `chunk_id` is one of the passages that were sent.
2. `quote` has at least three words and appears in that passage as whole words and numbers. "$4" is not a quote from "$4,500".
3. The quote does not leave out a "not" that comes before it in the same sentence.
4. Every number in the claim appears in the quote **with the same currency or unit**. "$2.4 million" matches "$2,400,000" and "six" matches "6", but "6 years" does not match "6 months".
5. A price per month or per year matches the period in the quote or its section heading.
6. The quote is about the plan named in the claim or, if it names none, in the question. "Growth costs $7,500" cannot be proved by quoting the Scale line.

A failed claim is removed, and the screen says that an unverified statement was left out. If no claims remain, the answer becomes a refusal.

The app then builds the citation from SQLite, for example `[02_Pricing_v2.pdf | Page 1 | Section: Monthly Retainers]`. The model cannot invent a file name or page because it never supplies one. For TXT and MD files the page is omitted.

**Known limit:** these checks prove the words and numbers are in the source. They do not prove the model interpreted the sentence correctly, and a wrongly added or dropped "not" in the claim itself is only partly covered. The evaluation set measures that.

### 5.6 Comparing facts

The comparison is used twice. Before the model call, sources that disagree on what was asked join the context with a note naming the priority source. After it, notices are shown only for values the verified claims actually state. It reads the `facts` table directly, so pruning cannot hide a conflict.

Values are compared only when **entity, field and unit all match**. Starter v1 is never compared with Growth v2.

| What is found | Outcome | What the user sees |
| :--- | :--- | :--- |
| An older version of the same document differs | **Resolved.** The current version wins | "Updated from $3,500 (v1) to $4,500 (v2), effective 1 December 2026" |
| Another current document differs, and one is the authority for that field | **Flagged.** The authority is used | "The FAQ still says $3,500. The rate card is the authority for prices" |
| Another current document differs, and neither is the authority, or two authorities disagree, or one document contradicts itself | **Flagged.** Both are shown | "These two documents disagree", with both sources |

Authorities are set in config: `pricing` for prices, fees and minimum terms, `policies` for refund windows.

If the model still states a value that the authority overrules, such as the FAQ's old price, code replaces that claim with the authority's fact and citation. This works by document rather than by passage, because an FAQ can repeat a price in several places. In Current mode, text from superseded versions is never sent to the model.

Sources needed to explain a conflict are added to the context on top of the 5 passages, up to 5 more.

One question reads one snapshot of SQLite (`Registry.library()`), so a document added or removed while Gemini is replying cannot mix two states in one answer. The notice itself is written by code from the stored facts.

### 5.7 Final result

```python
class Answer:                        # a dataclass
    status: Literal["answered", "answered_with_conflict",
                    "insufficient_evidence", "service_error"]
    claims: list[VerifiedClaim]      # text + citation built by the app
    notices: list[str]               # written by code from the facts table
    cautions: list[...]              # a cited passage came from a scan or a picture
    refusal_stage: Literal["relevance", "sufficiency", "verification"] | None
    dropped: list[...]               # failed claims and why, for "How it was found"
    retrieval: Retrieval | None      # every score, for "How it was found"
    seconds: dict[str, float]        # time per step
```

- `answered_with_conflict` covers the two **flagged** rows above. A resolved version change stays `answered`, with the update note.
- There is no model-reported confidence score. Such numbers are not calibrated, and the "How it was found" tab shows real scores instead.

---

## 6. The three demo scenarios

```mermaid
sequenceDiagram
    actor User
    participant App
    participant Search as Search and rerank
    participant LLM as Gemini

    Note over User,LLM: DS-2.1 Supported question
    User->>App: What is included in the Growth Retainer?
    App->>Search: Current revisions only
    Search-->>App: Strong passages
    App->>LLM: Passages and question
    LLM-->>App: Claims with quotes
    App->>App: Verify, then build citations
    App-->>User: Answer, citations, source passages

    Note over User,LLM: DS-2.2 Unsupported question
    User->>App: Do you offer on-site hardware repair?
    App->>Search: Current revisions only
    Search-->>App: Closest passages, none about repair
    App->>LLM: Passages and question
    LLM-->>App: Evidence is not sufficient
    App-->>User: Refusal, naming the nearest page

    Note over User,LLM: DS-2.3 Newer pricing document
    User->>App: Upload Pricing v2 and confirm details
    App->>App: Index v2, keep v1
    User->>App: What does the Growth Retainer cost?
    App->>Search: Current revisions only
    Search-->>App: v2 passage
    App->>App: Fact comparison finds v1 and the FAQ
    App->>LLM: Passages and conflicting sources
    LLM-->>App: Claims with quotes
    App-->>User: $4,500 from v2, v1 updated, FAQ out of date
```

**DS-2.3 shows both halves of the requirement.** The FAQ quotes the original price, so uploading v2 leaves it out of date:
- v1 against v2 is **resolved** by effective date.
- The FAQ against v2 is **flagged** for someone to fix.

Asking again in Audit mode ("All versions" on the screen) shows the v1 and v2 passages side by side.

**Also worth demonstrating:** "What is the capital of France?" is stopped by check 1, in code, with no model call. The nonprofit discount question finds the right page and is stopped by check 2, which shows that refusal is more than a score cutoff.

### 6.1 Documents the demo needs

They are in `data/raw_docs`, for an invented agency called Juniper Lane Digital. DS-2.3 needs two versions of the pricing document, and an FAQ that repeats the older price.

| File | Purpose |
| :--- | :--- |
| `01_Services.pdf` | Supported questions |
| `02_Pricing_v1.pdf` | Growth Retainer at $3,500, effective 2026-01-01 |
| `03_Policies.pdf` | Refund and cancellation terms |
| `04_FAQs.pdf` | Repeats the $3,500 price |
| `05_Onboarding.md` | Shows section-only citations |
| `02_Pricing_v2.pdf` | Uploaded live. Growth Retainer at $4,500, effective 2026-12-01 |

---

## 7. Interface and code layout

### 7.1 Screen
Two pages, chosen in the sidebar, which also shows the collection and whether it is ready.

- **Ask, left:** the conversation, a question box with "Current versions" or "All versions", and four example questions. Each statement has a footnote that jumps to its source. Notices for refusals, updates, conflicts and scanned sources look different from each other. A line says each question is answered on its own.
- **Ask, right:** "Sources" shows each cited passage with the quoted words marked, the file, page, version and whether it is current. "How it was found" shows every candidate with its vector rank and similarity, BM25 rank, fusion score and reranker score, which check caused a refusal, and the time per step.
- **Documents:** each document with its versions, "Add a document" and "Remove a version". An upload shows what was read, including tables, before it is indexed.

### 7.2 Streamlit and Qdrant
Qdrant's local mode locks its folder, and Streamlit re-runs the script on every click. The client is therefore created once with `@st.cache_resource` and shared, and indexing runs one upload at a time behind a lock. Using it from several threads was tested and works. A second process gets a clear "already open" message, so stop the app before using `manage.py`. Tests use a separate temporary folder.

### 7.3 Repository

```text
brandstory-rag-assistant/
├── app.py                   # Streamlit screen
├── manage.py                # check, add, list, remove, reindex, traces, why
├── requirements.txt         # pinned versions, Python 3.11
├── .env.example             # GEMINI_API_KEY only
├── .gitignore               # .env, data/parsed, data/storage
├── README.md                # setup, commands, limits
├── DESIGN.md                # the design on one page
├── DEBUGGING.md             # how to find the cause of a wrong answer
├── ARCHITECTURE.md          # this file
├── data/
│   ├── raw_docs/            # six synthetic demo documents
│   ├── evaluation_*.json    # evaluation results, question by question
│   ├── parsed/              # cached parse results
│   └── storage/             # SQLite and Qdrant files
├── src/
│   ├── config.py            # models, limits, cutoffs
│   ├── schemas.py           # data models
│   ├── parser.py            # read and clean files, header block
│   ├── layout.py            # columns, tables without lines, captions, notes
│   ├── scan.py              # reads scanned pages on this computer
│   ├── vision.py            # optional picture descriptions by Gemini
│   ├── chunker.py           # section and table chunks
│   ├── facts.py             # fact extraction
│   ├── registry.py          # SQLite, versions, what is current
│   ├── gemini.py            # key, timeout, retries, readable errors
│   ├── search.py            # Gemini embeddings, Qdrant, BM25
│   ├── ingest.py            # staged indexing, corrections, removal
│   ├── ranking.py           # fusion, reranking, check 1
│   ├── conflicts.py         # fact comparison and notices
│   ├── verify.py            # check 3
│   ├── answer.py            # Gemini call, check 2, final answer
│   ├── trace.py             # records what happened to each question
│   └── diagnose.py          # finds the step that made an answer wrong
└── tests/
    ├── test_parsing.py, test_layout.py, test_facts.py, test_indexing.py   # no API calls
    ├── test_live.py         # real Gemini API, run with -m live
    ├── test_ranking.py, test_answering.py, test_gemini.py, test_app.py, test_manage.py   # no API calls
    ├── test_diagnose.py     # breaks one step at a time and checks which one is blamed
    ├── files/               # sample PDFs: two and three columns, LaTeX, a scan
    ├── eval_questions.json  # 62 questions in four sets
    └── evaluate.py          # asks them with the real models
```

**Setup notes**
- Use **Python 3.11**. This machine defaults to 3.14, which some machine-learning packages may not support: `py -3.11 -m venv .venv`.
- The reranker model downloads once from Hugging Face. It is public, so no `HF_TOKEN` is needed. Loading it took 7 to 28 seconds in trials, and 109 seconds once on a busy machine.

### 7.4 Settings that are easy to change live

| Setting | Starting value | Effect |
| :--- | :--- | :--- |
| `CHUNK_TOKENS` | 320 | Larger gives more context per passage, but must stay within the reranker limit |
| `TOP_K` | 20 | Candidates taken from each search |
| `RERANK_LIMIT` | 20 | More candidates are scored, but each question takes longer |
| `MAX_PASSAGES` | 5 | Passages sent to the model |
| `DENSE_CUTOFF`, `RERANK_CUTOFF` | 0.60, −10.7 | Higher refuses more often. A question is refused only if it is below both |
| `FIELD_AUTHORITY` | price: pricing | Which document wins a disagreement |

---

## 8. Testing and evaluation

### 8.1 Rule tests, no API calls
190 tests. Among the things they prove:
- v2 uploaded after v1: both are stored and v2 is current.
- v1 uploaded after v2: v2 is still current.
- A future-dated version does not become current early.
- Correcting one revision leaves the other versions untouched.
- A failure during embedding leaves the old content answering.
- Starter and Growth prices are never compared with each other.
- An invented quote, chunk ID or price is removed.
- A one-page document loses no text during cleaning.
- No chunk plus question exceeds 512 tokens.
- A tilted, noisy scan of a two-column report gives the same tables, captions, notes and section order as the digital file, also when it lies sideways.
- Lists, and boxes side by side on a slide, are not mistaken for tables.
- Captions, notes and links stay with every part of a split table.
- A fact that stands only in a footer is kept once. Page numbers and plain titles are removed.
- Bar charts, upright and sideways, are joined to their names. A chart with a missing name is not guessed.
- A merged cell names every row it spans.

### 8.2 Evaluation questions
The first 24 questions, written before tuning and split so that the reported result is not measured on the questions used to set the cutoff:

| Type | Tuning | Held back |
| :--- | ---: | ---: |
| Answerable | 7 | 5 |
| Off topic | 3 | 2 |
| On topic but not answered by the documents | 2 | 2 |
| Version or conflict | 2 | 1 |
| **Total** | **14** | **10** |

After a review changed how earlier versions are handled, the held-back set had been used, so it became a regression set. Two questions were added for tuning and 12 new ones were held back. With sets this small, this is a sanity check, not a statistical claim.

A fourth set, 17 answerable and 7 off-topic questions, covers an insurance leaflet.

**Results on 26 December 2026, with the present code and cutoffs:**

| Measure | Tuning, 16 questions | Earlier held-back set, 10 | Later held-back set, 12 | Insurance leaflet, 24 |
| :--- | :--- | :--- | :--- | :--- |
| Right source in the 5 passages | 11 of 11 | 6 of 6 | 8 of 8 | 17 of 17 |
| Correct answers | 9 of 11 | 6 of 6 | 8 of 8 | 14 of 17 |
| Wrongly refused | 1 of 11 | 0 of 6 | 0 of 8 | 3 of 17 |
| Correctly refused | 5 of 5 | 4 of 4 | 4 of 4 | 7 of 7 |
| Conflicts reported | 2 of 2 | 1 of 1 | 1 of 1 | none in it |
| Median time for an answer | 1.6 s | 1.9 s | 1.6 s | 1.3 s |

- **Demo documents: 36 of 38.** "Can I cancel after 2 months?" is refused although the right policy is found, because the answer depends on the plan. "Will somebody pick up on a Tuesday morning?" is answered rightly, but the expected answer also names the opening days, so it counts as a miss.
- **The leaflet** (`tests/files/health_leaflet.pdf`) is a different kind of document, with a chart, a scanned page, merged table cells and a phone number only in the footer. The right passage was found every time. The model still refused three questions. Asked again, it answered two of them and refused "What is the most you pay if I stay in hospital on Silver?" once more. A stronger answer model is the next thing to try.
- No answer in any set was wrong or invented.
- Two questions met the per-minute limit and were asked again.
- The leaflet helped to choose the relevance cutoff, so its result is not an independent test. The two held-back sets were written before their results were seen, but they have now been run more than once.

---

## 9. Failures, speed and cost

### 9.1 When something goes wrong

| Failure | Response |
| :--- | :--- |
| Page with a picture and no words | Kept as a picture, and the page is named on the upload screen |
| No readable text in the whole file | Upload rejected |
| Missing or invalid header block | User completes the form. Indexing waits |
| Embedding fails during upload | Revision stays `staging`. Old content keeps working |
| Embedding fails during a question | Keyword search answers if it can, and says so. Otherwise `service_error` |
| Free daily limit reached | No retries, and a message that says it is the daily limit |
| Connection dropped or timed out | Two retries, then `service_error` |
| Gemini rate limit or timeout | Two retries with increasing waits, then `service_error` with the retrieved passages shown |
| Output does not match the schema | One retry, then `service_error` |
| A document contains instructions to the model | Treated as text. Claims still need a verified quote |

A service error is **never** shown as "not in the documents". Those are different facts.

### 9.2 Speed
Measured on this laptop in a trial on 25 December 2026, with a handful of questions:

| Step | Time |
| :--- | :--- |
| Search and reranking, including the embedding call | 0.5 to 1.4 seconds |
| Gemini answer | 1.1 to 6.4 seconds |
| Check 1 refusal, no model call | 0.5 to 1.2 seconds |

| Reading a scanned page | 3 to 5 seconds on mains power, up to 10 on battery. The first one also loads the reader |

A full answer therefore took roughly **2 to 7 seconds**, and most of that is waiting for Gemini. In the evaluation the median was 2.1 to 2.9 seconds.

### 9.3 Cost estimate
Assuming about 2,500 input and 300 output tokens per question, at the listed price of $0.30 per million input and $2.50 per million output tokens for `gemini-3.5-flash-lite`:

- 2,500 input tokens cost about $0.00075.
- 300 output tokens cost about $0.00075.
- **About $0.0015 per question, or $1.50 per 1,000 questions.** Embedding costs for this small collection are negligible.

In the trial, four short passages used about 360 input and 18 to 124 output tokens, so real costs should be lower.

The free tier should cover the demo, within its rate limits. Prices were checked on 25 December 2026.

---

## 10. Build order

| Step | Work | Done when |
| :--- | :--- | :--- |
| 1 | Project setup and config | Packages install and tests start |
| 2 | Parse, chunk, registry, embedding | Documents indexed, re-upload is skipped |
| 3 | Hybrid search, fusion, reranking | Correct passages for the demo questions |
| 4 | Answering and the three checks | DS-2.1 and DS-2.2 work |
| 5 | Facts and version comparison | DS-2.3 works in both modes |
| 6 | Screen and pipeline view | All three scenarios run from the screen |
| 7 | Set the cutoffs, run the evaluation | Results recorded |
| 8 | Columns, unruled tables, links, pictures and scans | A scan reads the same as its digital original |

All of it is done.

---

## 11. Production path

None of this is in the prototype.

| Need | Next step |
| :--- | :--- |
| Handwriting, forms, merged cells in scans | Docling or a document AI service for those pages. The parsed JSON cache means only the parser changes |
| Follow-up questions | Rewrite the question using the last two turns, and show the rewritten version |
| Many users | FastAPI service, Qdrant server, Postgres instead of SQLite, background workers for indexing |
| Larger collections | Qdrant sparse vectors in place of in-memory BM25, so both searches share one store |
| Long documents | Parent-child chunks: search small, read large |
| Private documents | Per-user access rules applied to the list of allowed revisions, before any search |
| Broader conflict detection | A model proposes contradictions and a person confirms them |
| Stronger evidence checks | A trained claim-and-passage verifier, as described in the SURE-RAG paper |
| Quality over time | Ragas or DeepEval in CI, with tracing in LangSmith or Phoenix |

### 11.1 Research ideas
Two papers influenced this design. **Neither is implemented here.**

- [SURE-RAG](https://arxiv.org/abs/2605.03534) uses a trained verifier to label claim and passage pairs and decide when to abstain. We borrow the idea of judging whether evidence is *sufficient*, not just relevant.
- [HiFi-RAG](https://arxiv.org/abs/2512.22442) filters content in stages and generates in two passes. We borrow the idea of filtering before answering, using a simple score rule.

### 11.2 Reference projects
All four repositories were confirmed public on 25 December 2026.

| Repository | What is useful |
| :--- | :--- |
| [enterprise-ai-knowledge-assistant](https://github.com/Thierry-Daconceicao-Alvares/enterprise-ai-knowledge-assistant) (MIT) | Closest to this brief: header blocks, version handling, evidence checks and evaluation |
| [rag-pdf-assistant](https://github.com/Dhavasree15/rag-pdf-assistant) | BM25 and vector retrieval with LangChain |
| [pdf-chatbot](https://github.com/luukitto/pdf-chatbot) | Small framework-free RAG with page citations |
| [chat-with-documents](https://github.com/gtmsandy/chat-with-documents) (MIT) | Several file formats and an insufficient-context fallback |

The first has a similar design and is credited in the README. The code here is separate. What differs is the hybrid ranking shown step by step, the field-level fact comparison, and the authority rules between documents.

---

## 12. What changed from the first draft

| Earlier design | Now | Why |
| :--- | :--- | :--- |
| Gemini 2.5 Flash at temperature 0.0 | `gemini-3.5-flash-lite`, no temperature | The old model was shut down, and current models ignore temperature |
| No rule linking v2 to v1 | Header block confirmed on upload | The conflict demo depended on it |
| `is_active` set at upload, active-only BM25 | All versions indexed, filtered per question | Switching to Audit mode could not find v1 |
| Delete by `doc_id` | Delete by `revision_id` | Could have erased every version |
| "Atomic" across SQLite and Qdrant | Staged writes, with SQLite deciding visibility | The two stores cannot share a transaction |
| Any differing numbers in a category were a conflict | Same entity, field and unit only | Would have compared Starter with Growth |
| Conflicts checked only within a category, after pruning | Checked across all documents, from stored facts | Missed the outdated FAQ, and pruning could hide v1 |
| Refuse only if both scores are low, cutoff 0.42 or 0.45 | Same rule, measured cutoffs, plus two more checks | Off-topic questions scored 0.49 to 0.61, so 0.42 would never have refused anything |
| Version 2 of this document: reranker score alone decides, on a 0–1 scale | Raw reranker score and embedding similarity together | Valid everyday questions scored 0.0000, the same as nonsense |
| Citation page checked | Quote and numbers checked too | A real page does not prove a claim |
| 400–550 token chunks, counted with `tiktoken` | 320 tokens, counted with the reranker's tokenizer | Text beyond the 512 limit would be cut off |
| Header removal on any document | Only from 3 pages | Would have deleted text from short documents |
| BGE as offline embedding fallback | Removed | Different models cannot share an index |
| Docling, `HF_TOKEN`, FastAPI, chat rewrite | Moved to section 11 | Not needed by the brief or the demo |
| Scans refused, tables found only by drawn lines, links and pictures ignored | OCR on this computer, layout rules, links and captions kept, labels on uncertain text | A PDF from someone else would have been refused or garbled |
| "SURE-RAG" and "HiFi-RAG" as built features | Credited as influences | The papers describe different methods |
| Reference repositories described as inaccessible | Linked and credited | All four are public |
| Speed and cost stated as facts | Trial measurements and a worked estimate | The original 0.8 to 1.2 seconds was not achievable |
