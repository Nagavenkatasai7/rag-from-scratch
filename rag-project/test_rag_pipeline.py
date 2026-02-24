import chromadb
from sentence_transformers import SentenceTransformer
from openai import OpenAI

print("TECHCORP RAG PIPELINE")
print("=" * 50)

# Initialize all components
client = chromadb.PersistentClient(path="./chroma_db")
collection = client.get_collection("techcorp_docs")
model = SentenceTransformer('all-MiniLM-L6-v2')

# Connect to LOCAL Ollama instead of a cloud API
llm = OpenAI(
    base_url="http://localhost:11434/v1",
    api_key="not-needed"  # Ollama doesn't require an API key
)

# Change this to whatever model you pulled in Step 1
LLM_MODEL = "llama3.2:3b"


def ask(question):
    print(f"\nQuestion: '{question}'")
    print("-" * 50)

    # --- PHASE 1: RETRIEVAL ---
    # Convert question to a vector and find similar document chunks
    query_embedding = model.encode(question).tolist()
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=3
    )
    context = "\n\n".join(results['documents'][0])
    sources = [m['file'] for m in results['metadatas'][0]]
    print(f"  Retrieved {len(sources)} sources: {sources}")

    # --- PHASE 2: AUGMENTATION ---
    # Build a prompt that includes the retrieved context
    prompt = f"""You are a helpful TechCorp assistant. Answer the question
based ONLY on the following context. If the answer isn't in the context,
say "I don't have that information."

Context:
{context}

Question: {question}

Answer:"""

    # --- PHASE 3: GENERATION ---
    # Send the augmented prompt to the local LLM
    response = llm.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=300
    )

    answer = response.choices[0].message.content
    print(f"\n  Answer: {answer}")
    print(f"  Sources: {sources}")
    return answer


# Test with several questions
ask("What is the pet policy at TechCorp?")
ask("How many days can I work remotely?")
ask("What encryption does CloudSync Pro use?")
ask("What is the CEO's favorite color?")  # Should say "I don't have that information"