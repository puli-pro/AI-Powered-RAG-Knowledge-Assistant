# BrandStory RAG Knowledge Assistant

Answers questions from company documents, with sources. Statements it cannot match to a source are left out, and it says so when the documents have no answer or disagree. It reads digital and scanned PDFs, including columns, tables, captions and links.

- [DESIGN.md](DESIGN.md): the design on one page
- [ARCHITECTURE.md](ARCHITECTURE.md): every decision, the pipelines, tests and limits

## Set up (Windows PowerShell, Python 3.11)

```powershell
git clone https://github.com/puli-pro/AI-Powered-RAG-Knowledge-Assistant.git
```
```powershell
cd AI-Powered-RAG-Knowledge-Assistant
```
```powershell
py -3.11 -m venv .venv
```
```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```
```powershell
Copy-Item .env.example .env
```

If you have the zip, skip the first two commands and open its folder instead.

Then add your `GEMINI_API_KEY` to `.env`. On the free tier Google may use what you send, so use synthetic documents only.

## Add documents

PDF, TXT and MD files up to 25 MB, digital or scanned. Start each one with these lines so versions can be matched. Anything missing is asked for when you add the file.

```text
Document ID: pricing-rate-card
Title: Pricing Rate Card
Category: pricing
Version: 2
Effective date: 2026-12-01
```

| Command | What it does |
| :--- | :--- |
| `.venv\Scripts\python manage.py check FILE` | Shows the chunks and facts. Needs no key and changes nothing |
| `.venv\Scripts\python manage.py add FILE` | Confirms the details, then indexes the file. `--yes` accepts what the file says. `--describe` also asks Gemini to describe the pictures |
| `.venv\Scripts\python manage.py list` | Shows every version: current, superseded or scheduled |
| `.venv\Scripts\python manage.py remove ID` | Removes one version |
| `.venv\Scripts\python manage.py reindex` | Applies new chunk or model settings |
| `.venv\Scripts\python manage.py why --expect 'WORDS'` | Finds the step that made the last answer wrong. See [DEBUGGING.md](DEBUGGING.md) |

Only one process can open the index at a time. Stop the app before using these commands. `check`, `traces` and `why` also work while it is open.

### What it can read in a PDF

| Content | What happens |
| :--- | :--- |
| One, two or three columns | Read down each column. Titles and tables across the page stay in place |
| Tables, with or without lines | Each row keeps its column names. Captions and notes stay with the table |
| Links | The address is kept beside the words that carried it |
| Pictures and charts | The caption and any words inside are searched. A description of the picture is optional and sends it to Gemini |
| Footnote marks | Kept apart, so `$4,500¹` does not become `$4,5001` |
| Scanned pages | Turned, straightened and read on this computer, about 3 to 10 seconds a page, 40 pages at most |

An answer that rests on a scan, or on a picture, says so. The Documents page shows what was read before you index it. To try it, use the PDFs in `tests/files`.

## Ask questions

```powershell
.venv\Scripts\python -m streamlit run app.py
```

The first start downloads and loads the ranking model, which can take a minute or two. You can also add and remove documents on the page.

To try the app on a separate copy of the data, set `BRANDSTORY_DATA` to another folder first.

## Demo

`data/raw_docs` holds six documents for Juniper Lane Digital, an invented agency. Add the first five. Version 2 of the pricing is left for the demo itself:

```powershell
.venv\Scripts\python manage.py add --yes data\raw_docs\01_Services.pdf data\raw_docs\02_Pricing_v1.pdf data\raw_docs\03_Policies.pdf data\raw_docs\04_FAQs.pdf data\raw_docs\05_Onboarding.md
```

Start the app, then:

| Step | What to expect |
| :--- | :--- |
| Ask "What is included in the Growth Retainer?" and open a source | An answer with the quoted words marked |
| Ask "Do you offer 24/7 on-site hardware repair?" | A refusal. The model is not called |
| Ask "Is there a nonprofit discount on the Growth Retainer?" | A refusal, because the pages found do not answer it |
| Ask "What does the Growth Retainer cost?" | $3,500 |
| Upload `02_Pricing_v2.pdf` on the Documents page and ask again | $4,500, a note about the update, and a warning that the FAQ is out of date |
| Ask "What did Growth cost before December?" | $3,500, from version 1 |

To rehearse again, remove pricing version 2 on the Documents page.

## Evaluation

38 questions with known answers, asked with the real models. The held-back sets were written before their results were seen and were not used to choose any setting.

| Measure | Tuning, 16 questions | Earlier held-back set, 10 | New held-back set, 12 |
| :--- | :--- | :--- | :--- |
| Right source in the 5 passages | 11 of 11 | 6 of 6 | 8 of 8 |
| Correct answers | 10 of 11 | 6 of 6 | 8 of 8 |
| Wrongly refused | 1 of 11 | 0 of 6 | 0 of 8 |
| Correctly refused | 5 of 5 | 4 of 4 | 4 of 4 |
| Conflicts reported | 2 of 2 | 1 of 1 | 1 of 1 |
| Median time for an answer | 2.3 s | 2.3 s | 2.8 s |

- The miss is "Can I cancel after 2 months?". The right policy is found, but the model refuses because the answer depends on the plan. The screen names the nearest page so the reader can check.
- In the new held-back set, one answer was first marked wrong because the expected wording was too strict ("pause" against "paused"). The answer was right, so the expectation was corrected.
- The table is from 25 December 2026. All 38 were asked again on 26 December, after scan reading and one new answer rule were added. The free daily limit stopped 13 of them. The other 25 were all correct, including the whole new held-back set.
- Two of its questions were stopped by the free daily limit and asked again later. Three answers used keyword search alone for the same reason, and were correct. The slowest answer took 32 seconds, while the service was refusing requests.

The questions and documents share one author and the sets are small, so this is a sanity check, not a guarantee. To repeat it: `.venv\Scripts\python tests\evaluate.py tuning`. Add `--retry` to ask again only what a service limit stopped.

## Test

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
```
```powershell
.venv\Scripts\python -m pytest
```

The 181 tests use small files and a stand-in for the embedding service, so they need no key. To check the real Gemini service as well, with your key in `.env`:

```powershell
.venv\Scripts\python -m pytest -m live
```

## Known limits

- Reading a scan can go wrong on handwriting, faint print and very small type. Check names and numbers in the preview when you add the file. A scan cannot contain the address behind a link, only printed ones.
- A table without lines is recognised when its cells line up in at least three rows. Merged cells, and two columns of long sentences, can still be read as ordinary text.
- Values are read from a chart only if they are printed on it. Slides with several boxes side by side can be read out of order.
- Conflicts are found for prices, setup fees, minimum terms and refund windows. Other disagreements are not detected.
- Checks prove that words, numbers and units are in the source. They cannot prove the model understood it, so read the quoted source for anything important.
- The free Gemini tier limits requests per minute and per day. Vectors are cached, so no text is embedded twice. If search by meaning is unavailable, the app searches by keywords, says so, and never claims that something is missing from the documents.
- The model sometimes refuses a question whose answer depends on another detail, such as "Can I cancel after 2 months?" The screen then names the nearest page.
- There is no sign-in. The app only accepts connections from the computer it runs on. Add a login before sharing it.
- The relevance cutoffs were tuned on the demo documents. Tune them again for a different set.

## Credits

Built with AI coding assistance. The design is similar to [enterprise-ai-knowledge-assistant](https://github.com/Thierry-Daconceicao-Alvares/enterprise-ai-knowledge-assistant), which was studied as a reference. PyMuPDF is licensed under the AGPL or commercially, so check that before any commercial use.
