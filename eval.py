"""Run the Sound chapter benchmark with real local embeddings and generation."""
import json
from pathlib import Path
import re
import numpy as np
from app import chat, Question
from chunks import chunk_pages
from ingest import extract
import retrieval as db
import models


def evaluate():
    cases = json.loads(Path("tests/golden.json").read_text())
    pages = extract(Path("data/Sound.pdf").read_bytes())
    queries = models.embed([row[0] for row in cases], query=True)
    for size in (100, 180, 300):
        chunks = list(chunk_pages(pages, size, 30))
        scores = queries @ models.embed([p["text"] for p in chunks]).T
        for k in (1, 4):
            correct = sum(any(chunks[i]["page"] in expected for i in np.argsort(-row)[:k])
                          for row, (_, expected, _, _) in zip(scores, cases) if expected)
            print(size, len(chunks), "passages, top", k, "page hits", correct)
    topic = db.index(pages)["topicId"]
    total = 0
    for q, expected, image, pattern in cases:
        hits, _, _ = db.rank(q, topic)
        result = chat(Question(topicId=topic, question=q))
        chosen = (result["image"] or {}).get("id")
        answer = result["answer"]
        ok = (bool(re.search(pattern, answer, re.I)) and
              any(h["page"] in expected for h in hits)) if expected else answer == models.REFUSAL
        ok = ok and chosen == image
        total += int(ok)
        print("PASS" if ok else "FAIL", q, hits[0]["score"], chosen,
              [h["page"] for h in hits], answer)
    print(total, "/", len(cases))


if __name__ == "__main__":
    evaluate()
