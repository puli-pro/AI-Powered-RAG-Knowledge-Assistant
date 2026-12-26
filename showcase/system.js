// The architecture drawing. c is the stage (left to right), r is the place within it (top to bottom).
{
const N = {
  upload: { c: 0, r: 0, name: "Upload", sub: "app.py", does: "A person adds a PDF, TXT or MD file and confirms what it is: its name, version and start date.", why: "File names cannot be trusted to say which version is newer, so a person confirms it once.", fails: "It listens on this computer only, because it has no sign-in." },
  parser: { c: 0, r: 1, name: "Parser", sub: "parser.py" },
  chunker: { c: 0, r: 2, name: "Splitter", sub: "chunker.py" },
  facts: { c: 0, r: 3, name: "Fact finder", sub: "facts.py" },
  embed: { c: 1, r: 0, name: "Embedding model", sub: "Gemini, with a cache", google: true, does: "Turns text into 768 numbers that stand for its meaning. Every vector is cached, so the same text is never paid for twice.", why: "The free tier allows 1,000 embeddings a day. Testing used them all up, which is how the cache got built.", fails: "If it is down, word search carries on alone and the screen says so." },
  vectors: { c: 1, r: 1, name: "Meaning index", sub: "Qdrant" },
  registry: { c: 1, r: 2, name: "Registry", sub: "SQLite" },
  keywords: { c: 1, r: 3, name: "Word index", sub: "BM25, in memory" },
  question: { c: 2, r: 0, name: "Question", sub: "app.py", does: "A person asks in their own words. Empty and overlong questions stop here.", why: "The question takes up to 100 of the reranker's 512 tokens, so its length is limited.", fails: "Each question stands alone. Follow-ups such as “and for Scale?” are not understood yet." },
  search: { c: 2, r: 1, name: "Search twice", sub: "search.py", does: "Looks for the question by meaning and by exact words. Each search returns up to 20 passages.", why: "They fail in different ways. Meaning finds “paused” for “take a break”. Words find exact names and prices.", fails: "Local Qdrant compares with every vector, which is fine for thousands of passages." },
  merge: { c: 2, r: 2, name: "Merge", sub: "ranking.py", does: "Joins the two lists by position. Each list adds 1 ÷ (60 + rank), and the best 20 go on.", why: "The two scores are on different scales. Using positions means nothing needs converting or tuning." },
  rerank: { c: 2, r: 3, name: "Reranker", sub: "MiniLM, runs locally", does: "Reads the question and each passage together, scores all 20 and keeps five.", why: "It is more accurate than comparing vectors, but too slow for the whole collection.", fails: "Casual wording can confuse it, so the passage closest in meaning always keeps a place." },
  relevance: { c: 3, r: 3, name: "Check 1: relevant?", sub: "ranking.py", does: "If both the similarity and the reranker score are too low, it refuses without calling the model.", why: "The safest way to avoid an invented answer is not to ask for one. It also saves time and money." },
  conflicts: { c: 3, r: 2, name: "Conflicts", sub: "conflicts.py" },
  prompt: { c: 3, r: 1, name: "Prompt", sub: "answer.py", does: "Puts together seven rules, five passages, a note on which source has priority, and the question.", why: "Five passages leave room for a conflict and one ranking mistake. More would cost more and add noise." },
  model: { c: 3, r: 0, name: "Check 2: enough?", sub: "Gemini Flash-Lite", google: true, does: "Writes claims with exact quotes, then judges whether the evidence is enough.", why: "It gives its verdict last. When the verdict came first, it sometimes refused questions its passages answered.", fails: "It can still miss an answer that needs a step of reasoning. That is the one failure in 38 questions." },
  verify: { c: 4, r: 0, name: "Check 3: proven?", sub: "verify.py" },
  answer: { c: 4, r: 1.5, name: "Answer", sub: "with its sources", end: "good", does: "Shows the claims that held up, each with its document, page and section, and any conflict found.", why: "Code writes the citation from the passage record, so a page number cannot be invented." },
  refuse: { c: 4, r: 3, name: "Refusal", sub: "and the nearest page", end: "stopped", does: "Says that the documents do not contain an answer, and points to the closest page.", why: "A clear refusal is more useful than a confident guess. A failed service is reported separately, never as “not found”." }
};
const old = window.CONTENT.parts;
for (const k in N) N[k] = { ...old[k], ...N[k] };

window.SYSTEM = {
  stages: [
    { name: "Prepare", does: "Turns a file into short passages that still make sense on their own, and pulls out facts such as prices.", takes: "A PDF, TXT or MD file", gives: "Passages with page and section, and comparable facts", why: "A price separated from its plan name here can never be found again." },
    { name: "Store", does: "Keeps text and versions in SQLite, meaning in Qdrant, and words in a BM25 index.", takes: "Passages, vectors and facts", gives: "What a question is allowed to search", why: "SQLite alone decides what is visible. The two indexes only return ids." },
    { name: "Find", does: "Searches twice, merges the lists and reads the best 20 again beside the question.", takes: "A question and the allowed versions", gives: "Five passages", why: "The right passage has to reach the model. Nothing later can bring it back." },
    { name: "Reason", does: "Stops if nothing is relevant, looks for disagreements, then asks the model for claims with quotes.", takes: "Five passages and stored facts", gives: "Claims, each with an exact quote", why: "The model is given a narrow job: quote, or say there is not enough." },
    { name: "Prove", does: "Code checks each quote, number and plan name against the passage. Only what holds up is shown.", takes: "Claims with quotes", gives: "An answer with sources, or a refusal", why: "The model never has the last word." }
  ],
  nodes: N,
  // sides: where the line leaves and arrives (N, E, S, W). oa, ob: how far off centre. via: turning points.
  edges: [
    { id: "file", a: "upload", b: "parser", say: "the file" },
    { id: "blocks", a: "parser", b: "chunker", say: "clean blocks" },
    { id: "tofacts", a: "chunker", b: "facts", say: "passages" },
    { id: "publish", a: "chunker", b: "registry", say: "passages" },
    { id: "savefacts", a: "facts", b: "registry", say: "facts", title: "Facts are saved", sides: "NS", oa: .34, ob: -.34, via: [["r", 2.5]] },
    { id: "toembed", a: "chunker", b: "embed", say: "text", title: "Turned into vectors", sides: "NW", oa: .34, via: [["r", 1.5], ["c", .5]] },
    { id: "savevec", a: "embed", b: "vectors", say: "768 numbers" },
    { id: "rebuild", a: "registry", b: "keywords", say: "text to index" },
    { id: "qembed", a: "question", b: "embed", say: "the question" },
    { id: "ask", a: "question", b: "search", say: "the question" },
    { id: "bymeaning", a: "vectors", b: "search", say: "closest in meaning", title: "Search by meaning" },
    { id: "allowed", a: "registry", b: "search", say: "allowed versions", title: "Only current versions", ob: .2, oa: -.2, via: [["c", 1.46]] },
    { id: "bywords", a: "keywords", b: "search", say: "shared words", title: "Search by words", ob: .4, via: [["c", 1.54]] },
    { id: "lists", a: "search", b: "merge", say: "two lists" },
    { id: "best", a: "merge", b: "rerank", say: "the best 20" },
    { id: "five", a: "rerank", b: "relevance", say: "five passages" },
    { id: "no", a: "relevance", b: "refuse", say: "nothing relevant" },
    { id: "yes", a: "relevance", b: "conflicts", say: "five passages" },
    { id: "stored", a: "registry", b: "conflicts", say: "stored facts", oa: .25, via: [["c", 1.5], ["r", 2.5], ["c", 2.5]] },
    { id: "note", a: "conflicts", b: "prompt", say: "which source wins" },
    { id: "send", a: "prompt", b: "model", say: "one call" },
    { id: "claims", a: "model", b: "verify", say: "claims with quotes" },
    { id: "ok", a: "verify", b: "answer", say: "proven claims" },
    { id: "none", a: "verify", b: "refuse", say: "nothing proven", sides: "EE", via: [["c", 4.46]] }
  ],
  flows: {
    add: [
      [["file"], "<b>02_Pricing_v2.pdf</b> arrives. Its type and size are checked, and a person confirms it is version 2 of the rate card, in force from 1 December 2026."],
      [["blocks"], "The parser finds headings by letter size and reads each table cell by cell. Every block keeps its page and section."],
      [["tofacts"], "Six passages are made, split at headings. Rules then pull out 12 facts, such as Growth Retainer, monthly price, $4,500."],
      [["toembed"], "Each passage goes to the embedding model with a header naming its document, version, date and section."],
      [["savevec"], "The vectors are saved in Qdrant. The document is still hidden, so a crash here would leave nothing on show."],
      [["publish", "savefacts"], "One SQLite transaction saves the passages and facts and makes the document visible. All of it happens, or none of it."],
      [["rebuild"], "The word index is rebuilt. Version 2 is now current. Version 1 is kept, but ordinary questions no longer search it."]
    ],
    ask: [
      [["ask", "qembed"], "“What does the Growth Retainer cost?” The question becomes a vector, using the same model as the passages."],
      [["allowed"], "Before searching, the registry says which versions are allowed: only the latest in force. That rules out 6 of the 47 passages."],
      [["bymeaning", "bywords"], "Two searches run over the 41 that remain. The FAQ ranks first in both, although its price is out of date."],
      [["lists", "best"], "The lists are merged by position, and the reranker reads the best 20 beside the question. The rate card comes second."],
      [["five"], "Five passages are kept. The best similarity is 0.71 and the best reranker score is 9.6, both above the limits, so check 1 passes."],
      [["yes", "stored"], "Stored facts disagree. The FAQ and version 1 say $3,500, and the current rate card says $4,500. The rate card decides prices."],
      [["note", "send"], "One model call carries the rules, the five passages, the question and a note saying which source has priority."],
      [["claims"], "The model claims $4,500 and quotes the whole line from the rate card. Code finds that exact line and matches its numbers and plan name."],
      [["ok"], "The answer appears with its page and section, and a notice that the FAQ is out of date."]
    ]
  }
};
}
