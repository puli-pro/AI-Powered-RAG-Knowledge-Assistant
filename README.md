# BrandStory RAG Knowledge Assistant

Answers questions from company documents, with sources. Statements it cannot match to a source are left out, and it says so when the documents have no answer or disagree. It reads digital and scanned PDFs, including columns, tables, captions and links.

- [DESIGN.md](DESIGN.md): the design on one page
- [ARCHITECTURE.md](ARCHITECTURE.md): every decision, the pipelines, tests and limits

This repository holds the working prototype for Project 2, and the plans for the other two projects:

| Folder | What is in it |
| :--- | :--- |
| [showcase](showcase) | An interactive tour of this assistant, with recorded runs. Download the repository and open `showcase/index.html` in a browser |
| [deck](deck) | [Presentation](deck/Implementation_Presentation.pdf) for Project 1, lead qualification, and Project 3, invoice processing |
| [docs](docs) | Full designs for [lead qualification](docs/ARCHITECTURE_LEAD_QUALIFICATION.md) and [invoice processing](docs/ARCHITECTURE_INVOICE_PROCESSING.md). Design only, not built |
| [showcase-plans](showcase-plans) | Those two designs on one page. Open `showcase-plans/index.html` |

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
| Bar charts | Each name is joined to the value printed on its bar: "Q3. Value in the chart: 83%." |
| Merged cells | A name that spans several rows is repeated in each of them |
| Headers and footers | Lines that repeat on every page are removed. If one holds something found nowhere else, such as a phone number, it is kept once |
| Pictures and other charts | The caption and any words inside are searched. A description of the picture is optional and sends it to Gemini |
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
| Ask "Do you offer 24/7 on-site hardware repair?" | A refusal. The nearest pages were read and do not answer it |
| Ask "What is the capital of France?" | A refusal in code. The model is not called |
| Ask "Is there a nonprofit discount on the Growth Retainer?" | A refusal, because the pages found do not answer it |
| Ask "What does the Growth Retainer cost?" | $3,500 |
| Upload `02_Pricing_v2.pdf` on the Documents page and ask again | $4,500, a note about the update, and a warning that the FAQ is out of date |
| Ask "What did Growth cost before December?" | $3,500, from version 1 |

To rehearse again, remove pricing version 2 on the Documents page.

## Evaluation

62 questions with known answers, asked with the real models on 26 December 2026: 38 about the demo documents and 24 about a leaflet of another kind.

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

The questions and documents share one author and the sets are small, so this is a sanity check, not a guarantee. To repeat it: `.venv\Scripts\python tests\evaluate.py tuning`. Add `--retry` to ask again only what a service limit stopped.

## Test

```powershell
.venv\Scripts\python -m pip install -r requirements-dev.txt
```
```powershell
.venv\Scripts\python -m pytest
```

The 190 tests use small files and a stand-in for the embedding service, so they need no key. To check the real Gemini service as well, with your key in `.env`:

```powershell
.venv\Scripts\python -m pytest -m live
```

## Known limits

- Reading a scan can go wrong on handwriting, faint print and very small type. Check names and numbers in the preview when you add the file. A scan cannot contain the address behind a link, only printed ones.
- A table without lines is recognised when its cells line up in at least three rows. A merged first column is filled down in tables with drawn lines, but not in scans or tables without lines. Two columns of long sentences can still be read as ordinary text.
- A bar chart becomes rows of name and value if every bar has both printed beside it. For other charts, only the printed words are searched, without knowing which value belongs to which name. Slides with several boxes side by side can be read out of order.
- Conflicts are found for prices, setup fees, minimum terms and refund windows. Other disagreements are not detected.
- Checks prove that words, numbers and units are in the source. They cannot prove the model understood it, so read the quoted source for anything important.
- The free Gemini tier limits requests per minute and per day. Vectors are cached, so no text is embedded twice. If search by meaning is unavailable, the app searches by keywords, says so, and never claims that something is missing from the documents.
- The model sometimes refuses a question whose answer depends on another detail, such as "Can I cancel after 2 months?" The screen then names the nearest page.
- There is no sign-in. The app only accepts connections from the computer it runs on. Add a login before sharing it.
- The model can refuse a question that its passages answer, and answer it on the next try. A refusal never means that the documents were proved to be silent.
- The relevance cutoffs were set on the demo documents and one leaflet. Check them again for a very different set.

## Credits

Built with AI coding assistance. The design is similar to [enterprise-ai-knowledge-assistant](https://github.com/Thierry-Daconceicao-Alvares/enterprise-ai-knowledge-assistant), which was studied as a reference. PyMuPDF is licensed under the AGPL or commercially, so check that before any commercial use.
