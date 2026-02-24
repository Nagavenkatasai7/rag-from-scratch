import chromadb
from sentence_transformers import SentenceTransformer
from pathlib import Path

print("TECHCORP KNOWLEDGE INGESTION SYSTEM")
print("=" * 50)

# Initialize
client = chromadb.PersistentClient(path="./chroma_db")

# Delete and recreate to avoid duplicates on re-run
try:
    client.delete_collection("techcorp_docs")
except Exception:
    pass
collection = client.create_collection("techcorp_docs")

# Load the embedding model (downloads ~90MB on first run)
model = SentenceTransformer('all-MiniLM-L6-v2')
print("All systems online!\n")

# Process all documents
doc_count = 0
total_chunks = 0 

for category in Path('./techcorp-docs').iterdir():
    if category.is_dir():
        print(f"\nProcessing {category.name}:")

        for doc in category.glob('*.md'):
            print(f"  {doc.name}", end="")

            with open(doc, 'r') as f:
                content = f.read()

            # Chunking strategy: 500 characters per chunk, 100 char overlap
            # Overlap ensures we don't lose context at chunk boundaries
            chunks = [content[i:i+500] for i in range(0, len(content), 400)]

            for i, chunk in enumerate(chunks):
                doc_id = f"{doc.stem}_{i}"

                # Convert text chunk to a vector embedding
                embedding = model.encode(chunk).tolist()

                # Store in ChromaDB
                collection.add(
                    ids=[doc_id],
                    embeddings=[embedding],
                    documents=[chunk],
                    metadatas=[{"file": doc.name, "category": category.name}]
                )
                total_chunks += 1

            doc_count += 1
            print(f" ({len(chunks)} chunks)")

print(f"\nINGESTION COMPLETE!")
print(f"  Documents processed: {doc_count}")
print(f"  Knowledge chunks: {total_chunks}")
