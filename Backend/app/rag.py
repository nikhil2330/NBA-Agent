from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer


@dataclass
class Chunk:
    id: str
    text: str
    meta: Dict[str, Any]


class GlossaryRAG:
    """
    Local, fast RAG:
    - build once from markdown
    - query instantly (no LLM)
    """
    def __init__(self, persist_dir: str = "app/storage/chroma_glossary", collection: str = "nba_glossary"):
        os.makedirs(persist_dir, exist_ok=True)
        self.client = chromadb.PersistentClient(
            path=persist_dir,
            settings=Settings(anonymized_telemetry=False),
        )
        self.col = self.client.get_or_create_collection(name=collection)
        self.model = SentenceTransformer("all-MiniLM-L6-v2")

    def _embed(self, texts: List[str]) -> List[List[float]]:
        return self.model.encode(texts, normalize_embeddings=True).tolist()

    def _chunk_md(self, md: str, source: str) -> List[Chunk]:
        md = md.replace("\r\n", "\n").replace("\r", "\n")
        md = re.sub(r"\n{3,}", "\n\n", md).strip()

        # split by headings
        parts = re.split(r"\n(?=##\s+)", md)
        chunks: List[Chunk] = []

        for i, p in enumerate(parts):
            p = p.strip()
            if not p:
                continue

            # keep chunk sizes reasonable
            if len(p) <= 1600:
                chunks.append(Chunk(id=f"{source}-{i}", text=p, meta={"source": source}))
            else:
                # hard split large sections
                step = 1200
                for j in range(0, len(p), step):
                    sub = p[j:j+step].strip()
                    if sub:
                        chunks.append(Chunk(id=f"{source}-{i}-{j}", text=sub, meta={"source": source}))

        return chunks

    def rebuild_from_markdown(self, md_path: str, source_name: str = "nba_glossary_md") -> None:
        with open(md_path, "r", encoding="utf-8") as f:
            md = f.read()

        chunks = self._chunk_md(md, source_name)
        ids = [c.id for c in chunks]
        docs = [c.text for c in chunks]
        metas = [c.meta for c in chunks]
        embs = self._embed(docs)

        # upsert (safe if you rebuild often)
        self.col.upsert(ids=ids, documents=docs, metadatas=metas, embeddings=embs)

    def query(self, q: str, k: int = 4) -> List[Dict[str, Any]]:
        emb = self._embed([q])[0]
        res = self.col.query(
            query_embeddings=[emb],
            n_results=k,
            include=["documents", "metadatas", "distances"],
        )

        out: List[Dict[str, Any]] = []
        docs = (res.get("documents") or [[]])[0]
        metas = (res.get("metadatas") or [[]])[0]
        dists = (res.get("distances") or [[]])[0]

        for doc, meta, dist in zip(docs, metas, dists):
            out.append({"text": doc, "meta": meta, "distance": float(dist)})
        return out