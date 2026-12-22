"""Disk-backed topic indexes and cosine retrieval."""
import json
from pathlib import Path
import re
from uuid import uuid4

from fastapi import HTTPException
import numpy as np

from chunks import chunk_pages
import models

ROOT = Path("data/topics")
IMAGES = Path("data/images")
CATALOG = json.loads(Path("images.json").read_text())
MIN_SCORE = 0.48
IMAGE_SCORE = 0.52


def index(pages):
    passages = list(chunk_pages(pages))
    images = [i for i in CATALOG if (IMAGES / i["filename"]).is_file()]
    texts = [p["text"] for p in passages]
    texts.extend(" ".join([i["title"], i["description"], *i["keywords"]]) for i in images)
    vectors = models.embed(texts)
    topic = uuid4().hex
    ROOT.mkdir(parents=True, exist_ok=True)
    with (ROOT / (topic + ".tmp")).open("wb") as f:
        np.savez_compressed(f, vectors=vectors, passages=json.dumps(passages),
                            images=json.dumps(images))
    (ROOT / (topic + ".tmp")).replace(ROOT / (topic + ".npz"))
    return {"topicId": topic, "chunks": len(passages), "pages": len(pages),
            "preview": passages[0]["text"][:250], "images": len(images)}


def load(topic):
    path = ROOT / (topic + ".npz")
    if not re.fullmatch("[0-9a-f]{32}", topic) or not path.is_file():
        raise HTTPException(404, "Chapter not found. Upload a PDF first.")
    with np.load(path, allow_pickle=False) as stored:
        return (json.loads(str(stored["passages"])), json.loads(str(stored["images"])),
                stored["vectors"])


def rank(question, topic):
    passages, images, vectors = load(topic)
    scores = vectors @ models.embed([question], query=True)[0]
    order = np.argsort(-scores[:len(passages)])[:4]
    hits = [dict(passages[i], score=round(float(scores[i]), 4)) for i in order]
    return hits, images, scores[len(passages):]


def mentions(text, words):
    return any(re.search(r"\b" + re.escape(w) + r"\b", text, re.I) for w in words)


def select_image(question, answer, hits, images, scores):
    evidence = " ".join(h["text"] for h in hits)
    candidates = []
    for item, cosine in zip(images, scores):
        words = item["keywords"]
        direct = mentions(question, words)
        if not (direct or mentions(answer, words)) or not mentions(evidence, words):
            continue
        score = float(cosine) + (0.12 if direct else 0)
        if score >= IMAGE_SCORE and (IMAGES / item["filename"]).exists():
            candidates.append(dict(item, score=round(score, 4), url="/diagram/" + item["id"]))
    return max(candidates, key=lambda i: i["score"], default=None)
