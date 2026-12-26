# Finding the cause of a wrong answer

Say what the right answer should contain. The tool follows those words through every step, in the order the code runs them. **The first step that receives them and does not pass them on is the cause.**

```powershell
.venv\Scripts\python manage.py why --expect 'Growth; $4,500'
```

This uses the last question asked in the app. Put `;` between parts that must be found together. Use single quotes: inside double quotes, PowerShell reads `$4` as a variable and drops it.

| Option | What it does |
| :--- | :--- |
| `why "question"` | Asks this question now instead of using the last record |
| `--file FILE` | Names the document that should hold the answer. Files in `data/raw_docs` are found by themselves |
| `--prompt` | Shows every passage with its ranks, the exact prompt and the model's raw reply |
| `--prove` | Asks the model again with only the right passage. If it now answers, the other passages distracted it |
| `--set NAME=VALUE` | Asks again with another setting, such as `MAX_PASSAGES=8`. Nothing is saved |
| `--id ID` | Uses an older record. `manage.py traces` lists them |

The tool works on a temporary copy of the index, so the app can stay open and nothing is changed. `why "question"`, `--set` and `--prove` call Gemini. Embedding the question may also need one call if it is not in the cache.

## The steps

| Step | Code | The words are lost here when |
| :--- | :--- | :--- |
| 1. File | none | The document does not say it |
| 2. Parsed | `parser.py`, `layout.py`, `scan.py` | A line, cell or scanned word was misread, removed as a repeated footer, or put in the wrong row. The report names the function |
| 3. Chunks | `chunker.make_chunks` | One fact was split between two chunks |
| 4. Index | `search.VectorIndex.add` | A vector is missing or was made from other text. This is a warning, because keyword search may still find the chunk |
| 5. Versions | `registry.usable` | Only a replaced or future version says it |
| 6. Search | `ranking.retrieve` | Neither search ranks it in the first `TOP_K` |
| 7. Fusion | `ranking.fuse` | The merged list is cut at `RERANK_LIMIT` before it |
| 8. Reranker | `ranking.Reranker.score` | It is ranked below `MAX_PASSAGES` |
| 9. Relevance | `ranking.retrieve` | Both scores are under their cutoffs, so the model is never asked |
| 10. Prompt | `answer._context`, `answer._prompt` | It is not in the text that was sent |
| 11. Model | `answer.Generator` | The model had it, and refused or used something else |
| 12. Source check | `verify.problem_with`, `answer._corrections` | The statement failed the check, or another document has priority |

The report also traces each shown statement backwards: statement, quote, chunk, page, and whether the quoted words are really on that page of the original file.

## What is recorded

The app saves each question to `data/traces.jsonl`: the settings, the versions that could be used, every candidate with its ranks and scores, the exact prompt, the raw reply, the removed statements with reasons, and the answer. The last 200 are kept, on this computer only.

## Limits

- The tool needs to be told what the right answer contains. It cannot know that an answer is wrong.
- It compares words. If the document says "a fortnight" and you expect "14 days", it reports that the file does not say it, and shows the closest line.
- The words on a scanned page cannot be checked by a second reader. Compare them with the page by eye.
- Ranks beyond the first 20 are worked out from the index as it is now. If documents changed since the question, ask it again.
