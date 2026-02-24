import chromadb
from sentence_transformers import SentenceTransformer

print("TECHCORP SEMANTIC SEARCH ENGINE")
print("=" * 50)

client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_collection("techcorp_docs")
model = SentenceTransformer('all-MiniLM-L6-v2')

queries = [
    "What is the pet policy at TechCorp?",
    "Tell me about CloudSync Pro features",
    "How many days of remote work are allowed?",
    "Can I bring my dog to work?",  # Tests semantic understanding!
]

for query in queries:
    print(f"\nQuery: '{query}'")
    print("-" * 50)

    # Convert question to vector
    query_embedding = model.encode(query).tolist()

    # Search by vector similarity
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=3
    )

    for i, (doc, meta) in enumerate(zip(
        results['documents'][0], results['metadatas'][0]
    )):
        print(f"  {i+1}. [{meta['category']}] {meta['file']}")
        print(f"     {doc[:100]}...")
    print()