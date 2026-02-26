from __future__ import annotations

import os
from pathlib import Path

from app.rag import GlossaryRAG


GLOSSARY_MD_PATH = "app/kb/nba_glossary.md"
PERSIST_DIR = "app/storage/chroma_glossary"
COLLECTION_NAME = "nba_glossary"


def main():
    md_path = Path(GLOSSARY_MD_PATH)

    if not md_path.exists():
        raise FileNotFoundError(
            f"Glossary markdown not found at {GLOSSARY_MD_PATH}.\n"
            f"Run fetch script first."
        )

    print("🔄 Rebuilding NBA glossary index...")
    print(f"📄 Source markdown: {md_path}")

    # Remove old index if it exists (clean rebuild)
    if os.path.exists(PERSIST_DIR):
        print("🧹 Clearing old Chroma index...")
        import shutil
        shutil.rmtree(PERSIST_DIR)

    rag = GlossaryRAG(
        persist_dir=PERSIST_DIR,
        collection=COLLECTION_NAME,
    )

    rag.rebuild_from_markdown(
        md_path=str(md_path),
        source_name="nba_glossary",
    )

    print("✅ Glossary successfully indexed!")
    print(f"📦 Stored at: {PERSIST_DIR}")
    print("🚀 Ready for RAG queries.")


if __name__ == "__main__":
    main()