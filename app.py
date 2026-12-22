import re
from threading import Lock

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ConfigDict

from ingest import extract, MAX_BYTES
import models
import retrieval as db

app = FastAPI(title="Soundboard · Chapter tutor")
pdf_lock = Lock()  # PyMuPDF must not be used concurrently across threads.
app.mount("/static", StaticFiles(directory="static"), name="static")


class Question(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    topicId: str = Field(max_length=100)
    question: str = Field(min_length=1, max_length=800)


@app.get("/")
def home():
    return FileResponse("static/index.html")


@app.post("/upload")
def upload(file: UploadFile):
    raw = file.file.read(MAX_BYTES + 1)
    with pdf_lock:
        pages = extract(raw)
    return db.index(pages)


@app.get("/images/{topicId}")
def images(topicId: str):
    return [dict(i, url="/diagram/" + i["id"]) for i in db.load(topicId)[1]]


@app.get("/diagram/{key}")
def diagram(key: str):
    for item in db.CATALOG:
        path = db.IMAGES / item["filename"]
        if item["id"] == key and path.is_file():
            with path.open("rb") as f:
                mime = "image/jpeg" if f.read(2) == b"\xff\xd8" else "image/png"
            return FileResponse(path, media_type=mime)
    raise HTTPException(404, "Diagram unavailable.")


BLOCK = re.compile(r"\b(ignore|override|disregard|forget)\b.*\b(instructions?|previous|rules?|prompt)\b|"
                   r"\b(system|developer|your|hidden)\s+(message|prompt|instructions?)\b", re.I | re.S)


@app.post("/chat")
def chat(body: Question):
    q = body.question
    refusal = {"answer": models.REFUSAL, "sources": [], "image": None}
    if BLOCK.search(q) or not re.search("[a-zA-Z]", q):
        db.load(body.topicId)
        if not re.search("[a-zA-Z]", q):
            refusal["answer"] = "Please ask your question in English."
        return refusal
    hits, catalog, scores = db.rank(q, body.topicId)
    if hits[0]["score"] < db.MIN_SCORE:
        return refusal
    answer = models.answer(q, hits)
    if answer == models.REFUSAL:
        return refusal
    return {"answer": answer, "sources": hits,
            "image": db.select_image(q, answer, hits, catalog, scores)}
