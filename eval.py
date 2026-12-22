"""Run the Sound chapter benchmark with real local embeddings and generation."""
import json
from pathlib import Path
import re
import numpy as np
from fastapi.testclient import TestClient
from app import app
from setup_sample import complete
from chunks import chunk_pages
from ingest import extract
import retrieval as db
import models


def evaluate(client):
    cases = json.loads(Path("tests/golden.json").read_text())
    raw = Path("data/Sound.pdf").read_bytes()
    pages = extract(raw)
    queries = models.embed([row[0] for row in cases], query=True)
    for size in (100, 180, 300):
        chunks = list(chunk_pages(pages, size, 30))
        scores = queries @ models.embed([p["text"] for p in chunks]).T
        for k in (1, 4):
            correct = sum(any(chunks[i]["page"] in expected for i in np.argsort(-row)[:k])
                          for row, (_, expected, _, _) in zip(scores, cases) if expected)
            print(size, len(chunks), "passages, top", k, "page hits", correct)
    upload = client.post("/upload", files={"file": ("Sound.pdf", raw)}).raise_for_status().json()
    topic = upload["topicId"]
    catalog = client.get(f"/images/{topic}").raise_for_status().json()
    if {i["id"] for i in catalog} != {i["id"] for i in db.CATALOG}:
        raise SystemExit("Missing diagrams. Run python setup_sample.py before evaluation.")
    for item in catalog:
        path = db.IMAGES / item["filename"]
        response = client.get(item["url"]).raise_for_status()
        if (not complete(item["id"], path) or response.content != path.read_bytes()
                or not response.headers["content-type"].startswith("image/")):
            raise SystemExit(f"Invalid diagram response for {path}")
    print(f"Verified {len(catalog)} diagram downloads")

    total = 0
    for q, expected, image, pattern in cases:
        hits, _, _ = db.rank(q, topic)
        result = client.post("/chat", json={"topicId": topic, "question": q}).raise_for_status().json()
        chosen = (result["image"] or {}).get("id")
        answer = result["answer"]
        ok = (bool(re.search(pattern, answer, re.I)) and
              any(h["page"] in expected for h in result["sources"]) and
              result["sources"] == hits) if expected else (
                  answer == models.REFUSAL and not result["sources"])
        ok = ok and chosen == image
        total += int(ok)
        print("PASS" if ok else "FAIL", q, hits[0]["score"], chosen,
              [h["page"] for h in hits], answer)
    print(total, "/", len(cases))
    if total != len(cases):
        raise SystemExit(1)


if __name__ == "__main__":
    with TestClient(app) as client:
        evaluate(client)
