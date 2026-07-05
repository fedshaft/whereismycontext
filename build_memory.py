"""ONE-TIME offline ingest. Builds the Cognee knowledge graph from evidence.json.
Run once: `python build_memory.py`. Slow / LLM-bound. NEVER call this from the server."""
import asyncio, json, os
from collections import Counter
from dotenv import load_dotenv

load_dotenv()
import cognee
from cognee.infrastructure.databases.graph import get_graph_engine


async def main():
    if "PUT_YOUR" in (os.getenv("LLM_API_KEY") or ""):
        raise SystemExit("LLM_API_KEY is still a placeholder — fill it in .env first.")

    evidence = json.load(open("evidence.json"))

    # Start clean so re-runs don't duplicate nodes.
    await cognee.prune.prune_data()
    await cognee.prune.prune_system(metadata=True)

    # add() is LLM-free; one cognify() per dataset keeps Gemini calls minimal
    # (free tier is heavily rate-limited). No remember() => no self-improvement calls.
    datasets = []
    for i, item in enumerate(evidence, 1):
        print(f"[{i}/{len(evidence)}] add {item['id']} -> dataset={item['dataset']}")
        await cognee.add(item["text"], dataset_name=item["dataset"])
        if item["dataset"] not in datasets:
            datasets.append(item["dataset"])

    for ds in datasets:
        print(f"cognify dataset={ds} (LLM-bound)…")
        await cognee.cognify(datasets=[ds])

    engine = await get_graph_engine()
    nodes, edges = await engine.get_graph_data()
    print(f"\nGRAPH BUILT: {len(nodes)} nodes, {len(edges)} edges")
    types = Counter((p or {}).get("type", "?") for _, p in nodes)
    print("node types:", dict(types))
    print("node labels:")
    for nid, p in nodes:
        p = p or {}
        print("  -", p.get("name") or p.get("text") or nid, f"[{p.get('type','?')}]")


if __name__ == "__main__":
    asyncio.run(main())
