# Design

The model writes the answer. Code decides which documents count, checks every statement, and writes every citation.

```mermaid
flowchart LR
    Files["PDF, TXT, MD"] --> Kind{"Scanned page?"}
    Kind -- yes --> Scan["Straighten and recognise: scan"]
    Kind -- no --> Read
    Scan --> Read["Columns, tables, captions: layout, parser, chunker"]
    Read --> Facts["Prices and terms: facts"]
    Read --> Index["Vectors and keywords: search"]
    Facts --> Registry[("Versions: registry, SQLite")]
    Index --> Rank["Merge and rerank: ranking"]
    Registry --> Rank
    Rank --> C1{"1. Relevant?"}
    C1 -- no --> Refuse["Refusal"]
    C1 -- yes --> Model["Gemini drafts claims with quotes"]
    Model --> C2{"2. Enough evidence?"}
    C2 -- no --> Refuse
    C2 -- yes --> C3{"3. Quotes and numbers match?"}
    C3 -- no --> Refuse
    C3 -- yes --> Answer["Answer, sources, conflict notices"]
```

## Choices

| Part | Choice | Reason |
| :--- | :--- | :--- |
| Structure | Plain Python, no framework | Every step can be read, tested and changed on its own |
| Chunks | By section, up to 320 tokens. Each table row keeps its column names | A price never loses its label, and the reranker sees the whole passage |
| Page layout | Columns, unruled tables and captions are worked out from where the words are | Digital and scanned pages share the same rules, and the result can be tested |
| Scans | RapidOCR on this computer, not a vision model | Free, repeatable, private, and it does not invent words. It works without the internet |
| Pictures | Words inside are recognised. A Gemini description is optional and stored as a separate, labelled passage | A model's reading of a picture is not the document's own words, so an answer that uses it says so |
| Search | Embeddings and BM25, merged by rank, then a local reranker | Meaning finds "get my money back". Keywords find names and prices |
| Versions | SQLite works out the current version for each question from version and date | Upload order cannot make an old document current, and a future price waits for its date |
| Facts | Prices, setup fees, minimum terms and refund windows are stored as values | Conflicts are found by comparing numbers, not by hoping the model notices |
| Model | Gemini 3.5 Flash-Lite with a fixed reply format, evidence before verdict | Asked for its verdict first, it refused questions it could answer |

## Three ways to refuse

1. **Relevance, in code.** If both the embedding similarity and the reranker score are low, the model is never called.
2. **Sufficiency, by the model.** The right page may be found and still not answer the question.
3. **Verification, in code.** Each claim needs a quote that is really in the passage, with the same numbers, currency, period and plan. Claims that fail are left out.

A service failure is never shown as "not in the documents".

## When documents disagree

- **New version of the same document:** the version in force is used, and the change is shown.
- **Two different documents:** the category that owns the subject wins, pricing for prices and policies for refunds. The other document is named as out of date.
- **No owner, or two owners that disagree:** both values are shown and neither is preferred.
- **A question about an earlier value:** replaced versions are searched too, and the screen says so.

## Reliability and security

- A new document becomes visible in one step, after everything about it is stored. A failed upload leaves the old version working.
- Each question reads one snapshot, so changes made while it is being answered cannot mix.
- Vectors are cached. If the embedding service is down, keyword search takes over and says so.
- Text in documents cannot open or close the prompt's own tags, and nothing in it can approve a claim.
- The app accepts connections from this computer only. Keys stay in `.env`, which git ignores.

## For production

| Now | Then |
| :--- | :--- |
| Qdrant in a local folder, one process | Qdrant server, so several copies of the app can run |
| SQLite | PostgreSQL |
| Indexing while you wait | A queue with workers |
| No sign-in | Company login, with access checked per document before search |
| Scans read one page at a time while you wait | A queue, and a stronger reader for handwriting and complex forms |
| Evaluation run by hand | Run on every change, with real questions added over time |
