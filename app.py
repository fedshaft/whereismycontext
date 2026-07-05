"""Live server: recall / improve / forget / read-graph ONLY.
Never ingests (no remember/cognify here). Run: uvicorn app:app --port 8000"""
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

import cognee
from cognee import SearchType
from cognee.infrastructure.databases.graph import get_graph_engine

app = FastAPI()

# graph = traverse + reason across the graph; vector = return the raw nearest clue (no reasoning)
MODE_TYPE = {"graph": SearchType.GRAPH_COMPLETION, "vector": SearchType.CHUNKS}

# Steers graph traversal: chain corroborated evidence + resolve aliases instead of
# grabbing the single most-similar note (which is what vector mode does).
GRAPH_PROMPT = (
    "You are a detective. Reconstruct where Doug can be physically reached RIGHT NOW by "
    "CHAINING clues across the evidence — no single clue states the answer outright. "
    "Resolve identities: 'D. Billings' (receipt signature), 'Doug Billings' (hotel registry), "
    "the guest the front desk is holding, and 'the friend' in their voicemail are all the same "
    "person as Doug. Treat signed receipts, GPS-tagged photos, and front-desk/registry records "
    "as authoritative confirmation of his location; treat 'someone said' rumors and drunk claims "
    "as false leads. You MUST commit to the single best-supported location and say exactly how to "
    "reach him (which hotel, room, and front-desk number). Do not answer 'unconfirmed'."
)


def _one(item):
    # Chunk results come back as dicts; show their text, not the raw record.
    if isinstance(item, dict):
        return item.get("text") or item.get("answer") or ""
    return str(item)


def _answer(results):
    """Flatten List[SearchResult] -> a single display string."""
    parts = []
    for r in results or []:
        sr = getattr(r, "search_result", r)
        parts.extend(sr if isinstance(sr, list) else [sr])
    return "\n\n".join(_one(p) for p in parts if p) or "(no answer)"


def _label(props):
    props = props or {}
    return props.get("name") or props.get("text") or props.get("id") or "node"


class RecallBody(BaseModel):
    query: str
    mode: str = "graph"


class ForgetBody(BaseModel):
    dataset: str


@app.get("/")
def index():
    return FileResponse("static/index.html")


@app.get("/graph")
async def graph():
    engine = await get_graph_engine()
    nodes, edges = await engine.get_graph_data()
    return {
        "nodes": [{"id": str(nid), "label": _label(p), "type": (p or {}).get("type", "entity")}
                  for nid, p in nodes],
        "edges": [{"source": str(s), "target": str(t), "label": rel}
                  for s, t, rel, _ in edges],
    }


@app.post("/recall")
async def recall(body: RecallBody):
    qtype = MODE_TYPE.get(body.mode, SearchType.GRAPH_COMPLETION)
    if body.mode == "graph":
        # Wide retrieval so disconnected evidence islands all enter context, then the
        # steered LLM chains them (alias resolution -> Caesars -> Room 2003).
        kwargs = {"system_prompt": GRAPH_PROMPT, "top_k": 30}
    else:
        kwargs = {"top_k": 1}  # vector: return only the single nearest (misleading) clue
    results = await cognee.search(query_text=body.query, query_type=qtype, **kwargs)
    return {"answer": _answer(results)}


@app.post("/improve")
async def improve():
    await cognee.improve(dataset="case_doug")  # reconcile/enrich the main case evidence
    return {"ok": True}


@app.post("/forget")
async def forget(body: ForgetBody):
    await cognee.forget(dataset=body.dataset)
    return {"ok": True}
