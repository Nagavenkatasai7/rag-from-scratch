import chromadb

print("Creating TechCorp Knowledge Base...")
client = chromadb.PersistentClient(path="./chroma_db")

# Create the vector collection
collection = client.get_or_create_collection("techcorp_docs")
print(f"Collection ready! Current documents: {collection.count()}")