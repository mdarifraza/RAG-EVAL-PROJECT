import os
import re
import glob

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document

load_dotenv()

DATA_DIR = "data"
DB_DIR = "chroma_store"


# 1. LOAD
def load_transcripts():

    docs = []

    files = glob.glob(os.path.join(DATA_DIR, "*.vtt"))

    print(f"Found {len(files)} VTT files")

    for path in files:

        lines = []

        with open(path, encoding="utf-8") as file:
            for line in file:

                line = line.strip()

                if not line:
                    continue

                if line == "WEBVTT":
                    continue

                if "-->" in line:
                    continue

                lines.append(line)

        text = " ".join(lines).strip()

        if not text:
            print(f"Skipping empty file: {path}")
            continue

        match = re.search(
            r"Session[ _]*(\d+)",
            path,
            re.IGNORECASE
        )

        session = match.group(1) if match else os.path.basename(path)

        docs.append(
            Document(
                page_content=text,
                metadata={"session": session}
            )
        )

    print(f"Loaded documents: {len(docs)}")

    return docs


# 2. BUILD
def load_store():

    embeddings = OpenAIEmbeddings(
        model="text-embedding-3-large"
    )

    if os.path.exists(DB_DIR):

        print("Loading existing Chroma database...")

        return Chroma(
            persist_directory=DB_DIR,
            embedding_function=embeddings
        )

    docs = load_transcripts()

    if not docs:
        raise ValueError(
            f"No documents found in '{DATA_DIR}'. "
            "Make sure .vtt files are present."
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150
    )

    chunks = splitter.split_documents(docs)

    print(f"Created chunks: {len(chunks)}")

    if not chunks:
        raise ValueError("No chunks were created from the documents.")

    print("Creating Chroma vector store...")

    return Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=DB_DIR
    )


def build_retriever():

    return load_store().as_retriever(
        search_kwargs={"k": 5}
    )


# 3. TRY IT
if __name__ == "__main__":

    retriever = build_retriever()

    results = retriever.invoke(
        "what is regression testing?"
    )

    for r in results:

        print(
            f"[Session {r.metadata['session']}] "
            f"{r.page_content[:150]}...\n"
        )
