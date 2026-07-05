# Where Is My Context

**AI memory that reconstructs an answer no single document contains — by traversing a knowledge graph.**

Doug is missing in Las Vegas. Seven messy clues — texts, a bar receipt, photo EXIF, a voicemail,
a hotel registry — are loaded into [Cognee](https://www.cognee.ai), which builds a knowledge graph.
You ask one question:

> **"Where is Doug right now and how do we reach him?"**

No single clue answers it. The answer only exists if you **chain ~5 facts**:

```
receipt "D. Billings" @ Caesars  ─┐
photo GPS = Caesars rooftop      ─┤
voicemail "your friend, room 2003" ─┼──►  Doug = Doug Billings = D. Billings
registry "room 2003 = Doug Billings, goes by Doug" ─┘     is in Room 2003, Caesars Palace
```

## The whole point: vector search FAILS, graph traversal SUCCEEDS

| Mode | What it does | Answer |
|------|--------------|--------|
| **Ask (vector)** | returns the single most-similar clue | ❌ *"someone said Doug is passed out on the roof of the Bellagio"* — a rumor |
| **Ask (graph)** | traverses + reasons across the evidence graph | ✅ *"Doug Billings is in Room 2003 at Caesars Palace — contact the front desk."* |

Same question. The vector store hands you the nearest note (wrong). The graph chains scattered
facts — resolving that **D. Billings**, **Doug Billings**, and the hotel's **"friend in room 2003"**
are all Doug — to the answer that lives in *no single clue*.

Then:
- **Improve / memify** — reconciles and enriches the memory, re-reading the live graph.
- **Forget false leads** — drops the `false_leads` dataset; the **Little White Chapel** node and its
  edges visibly fade out of the graph in real time.

## Stack

Python 3.11 · Cognee (self-hosted) · FastAPI · one static HTML page with Cytoscape.js (CDN).
Providers: **LLM** Gemini (free tier) · **embeddings** Fastembed (local) · **vector** LanceDB ·
**graph** Kuzu · **metadata** SQLite. No React, no build step.

All ingestion happens **once, offline** in `build_memory.py`. The running server only recalls,
improves, forgets, and reads the graph — it never re-ingests.

## Run it

```bash
python3.11 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# .env needs a Google AI Studio key in LLM_API_KEY (see .env)
python build_memory.py            # one-time, offline — builds the graph (LLM-bound)
uvicorn app:app --port 8000       # serve
# open http://localhost:8000
```

> **Free-tier note:** the Gemini free tier is rate-limited per model per day. `build_memory.py`
> uses `gemini-flash-latest`; the server uses `gemini-flash-lite-latest` — separate daily quota
> buckets so a build doesn't starve the live demo. Both are set in `.env`.

## API

| Route | Purpose |
|-------|---------|
| `GET /` | the single-page UI |
| `GET /graph` | live `{nodes, edges}` from the Kuzu graph |
| `POST /recall {query, mode}` | `mode: "graph"` → graph traversal · `mode: "vector"` → nearest clue |
| `POST /improve` | reconcile / enrich memory |
| `POST /forget {dataset}` | drop a dataset (e.g. `false_leads`) from memory |
