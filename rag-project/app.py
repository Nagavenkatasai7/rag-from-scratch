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
LLM_MODEL = "llama3.2:3b"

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