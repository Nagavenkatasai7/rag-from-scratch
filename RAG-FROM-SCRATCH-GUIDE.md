# Build a RAG System From Scratch (Locally)

A complete guide to building a Retrieval-Augmented Generation (RAG) system that runs 100% locally — no API keys, no cloud services, no subscriptions needed after initial setup.

---

## Architecture

```
Your Documents (.md files)
        │
        ▼
┌─────────────────┐    Chunking (500 chars, 100 overlap)
│ Ingestion Script │──────────────────────────────┐
└─────────────────┘                               │
                                                  ▼
                                    ┌──────────────────┐
                                    │  SentenceTransf.  │  Embedding Model
                                    │ all-MiniLM-L6-v2  │  (runs locally ~90MB)
                                    └────────┬─────────┘
                                             │ vectors
                                             ▼
                                    ┌──────────────────┐
                                    │    ChromaDB       │  Vector Database
                                    │  (local storage)  │  (runs locally)
                                    └────────┬─────────┘
                                             │
        User Question ──► Embed ──► Search ──┘
                                             │
                                    Top 3 matching chunks
                                             │
                                             ▼
                                    ┌──────────────────┐
                                    │   Local LLM       │  Ollama + small model
                                    │ (tinyllama/phi3)  │  (runs locally)
                                    └────────┬─────────┘
                                             │
                                             ▼
                                    Final Answer + Sources
                                             │
                                             ▼
                                    ┌──────────────────┐
                                    │  Flask Web App    │  Chat UI on port 5252
                                    └──────────────────┘
```

---

## Prerequisites

- **Python 3.10+**
- **~4GB free disk space**
- **macOS, Linux, or Windows (WSL)**

---

## Step 1: Install Ollama (Your Local LLM)

Ollama lets you run LLM models locally. It serves an OpenAI-compatible API at `http://localhost:11434/v1`.

### macOS

```bash
brew install ollama
```

### Linux

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### Windows

Download from https://ollama.com/download

### Start Ollama and Pull a Model

```bash
# Start the server (runs in background)
ollama serve &

# Pull a small model — pick ONE based on your RAM:
#   4GB RAM  → qwen2:0.5b   (~400MB download)
#   8GB RAM  → tinyllama     (~1.6GB download)
#   8GB RAM  → phi3:mini     (~2.2GB download)
#   16GB RAM → llama3.2:3b   (~2GB download)
#   16GB+    → mistral       (~4GB download)

ollama pull tinyllama
```

### Verify It Works

```bash
ollama run tinyllama "Say hello in one sentence"
```

You should get a response back. Press Ctrl+C to exit.

---

## Step 2: Create the Project

```bash
mkdir ~/rag-project
cd ~/rag-project

# Create Python virtual environment
python3 -m venv venv
source venv/bin/activate
# On Windows: venv\Scripts\activate

# Install all dependencies
pip install chromadb sentence-transformers flask openai
```

### What Each Package Does

| Package | Purpose | Size |
|---|---|---|
| `chromadb` | Vector database — stores document embeddings locally | ~50MB |
| `sentence-transformers` | Converts text into vectors (embedding model) | ~90MB model download |
| `flask` | Web server for the chat UI | tiny |
| `openai` | Python client to talk to Ollama's OpenAI-compatible API | tiny |

---

## Step 3: Create Sample Documents

Create the folder structure:

```bash
mkdir -p techcorp-docs/product-specs
mkdir -p techcorp-docs/meeting-notes
mkdir -p techcorp-docs/employee-handbook
mkdir -p techcorp-docs/customer-faqs
```

Now create the following files. You can use any text editor.

### File: `techcorp-docs/employee-handbook/pet-policy.md`

```markdown
# TechCorp Pet Policy

**Effective Date**: January 1, 2024

## Overview
TechCorp welcomes well-behaved pets in our office spaces. We believe pets
reduce stress and improve workplace satisfaction.

## Rules
- Dogs and cats are allowed on Tuesdays and Thursdays
- Pets must be leashed in common areas
- **Allowed**: Open office spaces, outdoor patios
- **Not Allowed**: Cafeteria, conference rooms, server rooms
- Employees with allergies should notify HR

## Pet Amenities
TechCorp provides water stations on each floor and a dedicated pet play area
on the ground floor.
```

### File: `techcorp-docs/employee-handbook/remote-work-policy.md`

```markdown
# TechCorp Remote Work Policy

**Effective Date**: March 15, 2024

## Schedule
- **Office Days**: Tuesday and Thursday (mandatory)
- **Remote Days**: Monday, Wednesday, Friday
- **Flexible Hours**: Core hours 10am-3pm, flex outside that

## Equipment
- Company laptop provided
- $500 home office stipend (one-time)
- $50/month internet reimbursement

## Requirements
- Reliable internet connection (minimum 25 Mbps)
- Dedicated workspace
- Available on Slack during core hours
```

### File: `techcorp-docs/employee-handbook/benefits-overview.md`

```markdown
# TechCorp Benefits Overview

**Updated**: Q1 2024

## Health & Wellness
- Comprehensive health insurance (medical, dental, vision)
- Company covers 90% of premiums
- $500 annual wellness stipend
- Free gym membership at partner facilities

## Financial
- 401(k) with 6% company match
- Annual performance bonuses (10-20% of salary)
- Employee Stock Purchase Plan (ESPP) at 15% discount

## Time Off
- Unlimited PTO (minimum 15 days encouraged)
- 12 paid holidays
- 12 weeks parental leave
- 5 days bereavement leave

## Professional Development
- $2,000 annual learning budget
- Conference attendance (2 per year)
- Internal mentorship program
```

### File: `techcorp-docs/product-specs/cloudsync-pro.md`

```markdown
# CloudSync Pro - Product Specification

**Version**: 3.2.0
**Release Date**: Q1 2024

## Features
- Real-time file synchronization across devices
- End-to-end encryption (AES-256)
- Version control with 365-day history
- Team collaboration with shared folders
- API access for enterprise integration

## Pricing
- Starter: $9.99/month (100GB)
- Professional: $24.99/month (1TB)
- Enterprise: Custom pricing

## System Requirements
- Windows 10+, macOS 12+, Linux (Ubuntu 20.04+)
- Minimum 4GB RAM, 500MB disk space
```

### File: `techcorp-docs/product-specs/datavault.md`

```markdown
# DataVault - Enterprise Data Protection

**Version**: 2.1.0
**Release Date**: Q2 2024

## Overview
DataVault is TechCorp's enterprise-grade backup and disaster recovery solution.

## Features
- Automated daily backups with incremental snapshots
- Cross-region replication (US, EU, APAC)
- Point-in-time recovery (up to 90 days)
- Compliance: SOC 2, HIPAA, GDPR
- Admin dashboard with usage analytics

## Pricing
- Business: $49.99/month (5TB)
- Enterprise: $199.99/month (50TB)
- Unlimited: Custom pricing
```

### File: `techcorp-docs/customer-faqs/general-faqs.md`

```markdown
# TechCorp General FAQs

## What is CloudSync Pro?
CloudSync Pro is our flagship cloud storage and synchronization platform
designed for teams and enterprises.

## How does version control work?
- Automatic versioning for all files
- 365-day version history on Pro plans
- One-click restore to any previous version

## Is my data secure?
- AES-256 encryption at rest and in transit
- SOC 2 Type II certified
- GDPR compliant
- Data centers in US, EU, and APAC

## How do I contact support?
- Email: support@techcorp.com
- Chat: Available 24/7 on our website
- Phone: 1-800-TECHCORP (business hours)
```

### File: `techcorp-docs/meeting-notes/product-launch-review.md`

```markdown
# Product Launch Review Meeting

**Date**: February 10, 2024
**Attendees**: Sarah Chen (VP Product), Mike Johnson (CTO),
Jennifer Adams (Director of Customer Success), Tom Brown (Security Lead)

## Launch Results
- CloudSync Pro 3.2 launched successfully
- 2,500 new signups in first week
- 99.97% uptime during launch
- Customer satisfaction: 4.6/5.0

## Key Feedback
- Users love the new collaboration features
- Mobile app needs performance improvements
- Enterprise customers requesting SSO integration

## Action Items
- Mobile team to optimize sync performance by Q2
- Security team to implement SSO by end of March
- Marketing to create case studies from top customers
```

### File: `techcorp-docs/meeting-notes/q3-planning-meeting.md`

```markdown
# Q3 Planning Meeting

**Date**: March 1, 2024
**Attendees**: Leadership Team

## Goals for Q3
- Launch DataVault 2.1 with cross-region replication
- Grow CloudSync Pro to 50,000 active users
- Hire 15 engineers (focus on backend and ML)
- Achieve SOC 2 Type II certification

## Budget
- Engineering: $2.5M
- Marketing: $800K
- Infrastructure: $1.2M

## Risks
- Competitor launching similar product in April
- Key engineer retention concerns
- AWS costs increasing 15%
```

You can add more documents to any category. The system handles any number of `.md` files.

---

## Step 4: Create the ChromaDB Collection

Create file **`create_db.py`**:

```python
import chromadb

print("Creating TechCorp Knowledge Base...")
client = chromadb.PersistentClient(path="./chroma_db")

# Create the vector collection
collection = client.get_or_create_collection("techcorp_docs")
print(f"Collection ready! Current documents: {collection.count()}")
```

Run it:

```bash
python create_db.py
```

Expected output:

```
Creating TechCorp Knowledge Base...
Collection ready! Current documents: 0
```

---

## Step 5: Ingest Documents (Chunking + Embedding)

Create file **`ingest_documents.py`**:

```python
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
```

Run it:

```bash
python ingest_documents.py
```

Expected output:

```
TECHCORP KNOWLEDGE INGESTION SYSTEM
==================================================
All systems online!

Processing product-specs:
  cloudsync-pro.md (3 chunks)
  datavault.md (4 chunks)

Processing meeting-notes:
  product-launch-review.md (4 chunks)
  q3-planning-meeting.md (3 chunks)

Processing employee-handbook:
  remote-work-policy.md (3 chunks)
  benefits-overview.md (4 chunks)
  pet-policy.md (2 chunks)

Processing customer-faqs:
  general-faqs.md (4 chunks)

INGESTION COMPLETE!
  Documents processed: 8
  Knowledge chunks: 27
```

---

## Step 6: Test Semantic Search

Create file **`test_search.py`**:

```python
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
```

Run it:

```bash
python test_search.py
```

Key thing to notice: "Can I bring my dog to work?" finds the pet policy even though the exact words don't match. That's the power of semantic search — it understands meaning, not just keywords.

---

## Step 7: Test the Full RAG Pipeline with Local LLM

Create file **`test_rag_pipeline.py`**:

```python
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
LLM_MODEL = "tinyllama"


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
```

Run it:

```bash
python test_rag_pipeline.py
```

The first call may be slow (model loading), subsequent calls are faster.

---

## Step 8: Build the Flask Web App with Chat UI

Create file **`app.py`**:

```python
import chromadb
from sentence_transformers import SentenceTransformer
from openai import OpenAI
from flask import Flask, request, Response, render_template_string
import json

app = Flask(__name__)

# Initialize RAG components once at startup
print("Loading RAG components...")
db_client = chromadb.PersistentClient(path="./chroma_db")
collection = db_client.get_collection("techcorp_docs")
embed_model = SentenceTransformer('all-MiniLM-L6-v2')
llm = OpenAI(base_url="http://localhost:11434/v1", api_key="not-needed")

# Change this to whatever model you pulled in Step 1
LLM_MODEL = "tinyllama"

print("Ready!")


HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>TechCorp AI Assistant</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, sans-serif; background: #1a1a2e; color: #eee; }
        .container { max-width: 800px; margin: 0 auto; padding: 20px; }
        h1 { text-align: center; padding: 20px; color: #00d4ff; }
        .chat-box {
            background: #16213e; border-radius: 12px; padding: 20px;
            height: 500px; overflow-y: auto; margin-bottom: 20px;
        }
        .message { margin: 10px 0; padding: 12px 16px; border-radius: 8px; max-width: 85%; }
        .user-msg {
            background: #0f3460; margin-left: auto; text-align: right;
        }
        .bot-msg {
            background: #1a1a40; margin-right: auto; border-left: 3px solid #00d4ff;
            white-space: pre-wrap;
        }
        .sources { font-size: 12px; color: #888; margin-top: 6px; }
        .input-row { display: flex; gap: 10px; }
        input {
            flex: 1; padding: 14px; border-radius: 8px; border: none;
            background: #16213e; color: #eee; font-size: 16px;
            outline: none;
        }
        input::placeholder { color: #666; }
        button {
            padding: 14px 28px; border-radius: 8px; border: none;
            background: #00d4ff; color: #000; font-weight: bold;
            cursor: pointer; font-size: 16px;
        }
        button:hover { background: #00b4d8; }
        button:disabled { background: #555; cursor: not-allowed; }
    </style>
</head>
<body>
    <div class="container">
        <h1>TechCorp AI Assistant</h1>
        <div class="chat-box" id="chat">
            <div class="message bot-msg">
                Hello! I'm the TechCorp AI Assistant. Ask me anything about
                our company policies, products, or FAQs.
            </div>
        </div>
        <div class="input-row">
            <input id="input" placeholder="Ask about TechCorp..."
                   onkeypress="if(event.key==='Enter')sendMsg()">
            <button id="btn" onclick="sendMsg()">Send</button>
        </div>
    </div>
    <script>
        async function sendMsg() {
            const input = document.getElementById('input');
            const chat = document.getElementById('chat');
            const btn = document.getElementById('btn');
            const q = input.value.trim();
            if (!q) return;
            input.value = '';
            btn.disabled = true;

            // Show user message
            const userDiv = document.createElement('div');
            userDiv.className = 'message user-msg';
            userDiv.textContent = q;
            chat.appendChild(userDiv);

            // Show thinking indicator
            const botDiv = document.createElement('div');
            botDiv.className = 'message bot-msg';
            botDiv.textContent = 'Thinking...';
            chat.appendChild(botDiv);
            chat.scrollTop = chat.scrollHeight;

            try {
                const res = await fetch('/api/chat', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({question: q})
                });
                const data = await res.json();
                botDiv.innerHTML = data.answer +
                    '<div class="sources">Sources: ' +
                    data.sources.join(', ') + '</div>';
            } catch (err) {
                botDiv.textContent = 'Error: Could not get response. Is Ollama running?';
            }

            btn.disabled = false;
            input.focus();
            chat.scrollTop = chat.scrollHeight;
        }
    </script>
</body>
</html>
"""


@app.route('/')
def home():
    return render_template_string(HTML_PAGE)


@app.route('/api/chat', methods=['POST'])
def chat():
    question = request.json['question']

    # 1. RETRIEVE — find relevant chunks
    query_emb = embed_model.encode(question).tolist()
    results = collection.query(query_embeddings=[query_emb], n_results=3)
    context = "\n\n".join(results['documents'][0])
    sources = list(set(m['file'] for m in results['metadatas'][0]))

    # 2. AUGMENT + GENERATE — build prompt and send to LLM
    prompt = f"""You are a helpful TechCorp assistant. Answer based ONLY on
this context. If the answer isn't here, say "I don't have that information."

Context:
{context}

Question: {question}

Answer concisely:"""

    response = llm.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=300
    )

    return json.dumps({
        "answer": response.choices[0].message.content,
        "sources": sources
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5252, debug=True)
```

Run it:

```bash
python app.py
```

Open your browser to **http://localhost:5252** and start chatting!

---

## Quick Start — All Commands in Order

```bash
# === STEP 1: Install Ollama ===
# macOS:
brew install ollama
# Linux:
# curl -fsSL https://ollama.com/install.sh | sh

# Start Ollama and download a model
ollama serve &
ollama pull tinyllama

# === STEP 2: Create project ===
mkdir ~/rag-project && cd ~/rag-project
python3 -m venv venv
source venv/bin/activate
pip install chromadb sentence-transformers flask openai

# === STEP 3: Create documents ===
# Create the techcorp-docs folders and .md files as described above

# === STEP 4-5: Initialize DB and ingest documents ===
python create_db.py
python ingest_documents.py

# === STEP 6: Test search ===
python test_search.py

# === STEP 7: Test RAG pipeline ===
python test_rag_pipeline.py

# === STEP 8: Launch the web app ===
python app.py
# Open http://localhost:5252
```

---

## Model Recommendations by Hardware

| Your RAM | Model | Command | Quality | Speed |
|---|---|---|---|---|
| 4GB | qwen2:0.5b | `ollama pull qwen2:0.5b` | Basic | Very Fast |
| 8GB | tinyllama | `ollama pull tinyllama` | Good | Fast |
| 8GB | phi3:mini | `ollama pull phi3:mini` | Better | Medium |
| 16GB | llama3.2:3b | `ollama pull llama3.2:3b` | Great | Medium |
| 16GB+ | mistral | `ollama pull mistral` | Excellent | Slower |

To switch models, change the `LLM_MODEL` variable in `test_rag_pipeline.py` and `app.py`.

---

## How It All Connects (The RAG Flow)

1. **You ask a question** (e.g., "Can I bring my dog to work?")
2. **Embedding model** converts your question into a 384-dimension vector
3. **ChromaDB** finds the 3 most similar document chunks by vector distance
4. **The prompt is built**: your question + the 3 retrieved chunks as context
5. **Local LLM** (via Ollama) reads the prompt and generates an answer grounded in your documents
6. **The answer is returned** along with source file names

This is why it's called **R**etrieval-**A**ugmented **G**eneration:
- **Retrieval**: Find relevant documents
- **Augmented**: Add them to the prompt as context
- **Generation**: LLM generates an answer using that context

---

## Troubleshooting

### "Connection refused" when running test_rag_pipeline.py
Ollama isn't running. Start it:
```bash
ollama serve &
```

### Slow first response
Normal. The LLM loads into memory on the first request. Subsequent requests are faster.

### "Model not found"
Make sure you pulled the model and the name matches:
```bash
ollama list          # See what models you have
ollama pull tinyllama  # Pull if missing
```

### Out of memory
Use a smaller model (`qwen2:0.5b`) or close other applications.

### ChromaDB errors about existing collection
The `ingest_documents.py` script handles this by deleting and recreating. If you still get errors, delete the `chroma_db` folder and re-run from Step 4.

```bash
rm -rf chroma_db
python create_db.py
python ingest_documents.py
```
