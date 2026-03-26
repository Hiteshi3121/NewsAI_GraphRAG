# 🗞️ News Event Tracker — Microsoft GraphRAG

> An end-to-end Knowledge Graph + GraphRAG pipeline that scrapes real-time news, builds a knowledge graph, and lets you query it with natural language. Features **auto-routing** — the system automatically decides whether to use local or global search based on your query.

---

## 📋 Table of Contents

1. [Project Overview](#project-overview)
2. [Knowledge Graph Concepts](#knowledge-graph-concepts)
3. [What is GraphRAG?](#what-is-graphrag)
4. [Microsoft GraphRAG vs Others](#microsoft-graphrag-vs-others)
5. [Project Structure](#project-structure)
6. [Setup & Installation](#setup--installation)
7. [How to Run](#how-to-run)
8. [Auto-Routing Feature](#auto-routing-feature)
9. [Community Levels Explained](#community-levels-explained)
10. [Test Cases](#test-cases)
11. [Graph Visualization](#graph-visualization)
12. [Troubleshooting](#troubleshooting)

---

## 🎯 Project Overview

This project builds a **News Event Tracker** using Microsoft GraphRAG. It:

- Scrapes 100 real-time news articles across 5 topics (geopolitics, AI, climate, economy, elections)
- Extracts entities (people, organizations, locations, events) using an LLM
- Builds a knowledge graph linking all entities
- Clusters entities into communities and generates summaries
- Allows natural language querying with automatic local/global routing

**Tech Stack:**
- Microsoft GraphRAG (knowledge graph + RAG pipeline)
- Ollama + LLaMA 3.2 (local LLM for entity extraction)
- Nomic Embed Text (embeddings via Ollama)
- NewsAPI (news article scraping)
- Streamlit (web UI)
- Python 3.11

---

## 🧠 Knowledge Graph Concepts

### What is a Knowledge Graph?

A Knowledge Graph is a structured representation of information where:
- **Nodes** represent entities (people, places, organizations, events)
- **Edges** represent relationships between entities
- **Properties** store attributes of nodes and edges

For example, from the article *"Biden met NATO leaders in Brussels to discuss Ukraine"*:

```
BIDEN ──── met with ──── NATO
  │                        │
  └──── discussed ──── UKRAINE
               │
           BRUSSELS (location)
```

### Key Concepts

**Entity Extraction:** The process of identifying named entities from unstructured text. In our project, the LLM reads each article chunk and pulls out people, organizations, locations, and events.

**Relationship Mapping:** After extracting entities, the LLM identifies how they are connected — who met whom, which org is involved in which event, etc.

**Graph Clustering (Leiden Algorithm):** Entities that frequently appear together get grouped into communities — like friend groups in a social network. GraphRAG uses the Leiden community detection algorithm.

**Community Reports:** Once communities are formed, the LLM writes a short briefing document for each community — summarizing the key entities and what connects them.

**Vector Embeddings:** All text gets converted into high-dimensional vectors so similarity search can find relevant context when answering queries.

---

## 🕸️ What is GraphRAG?

### Standard RAG vs GraphRAG

Standard RAG (Retrieval-Augmented Generation) works like this:
1. Split documents into chunks
2. Store chunks as vector embeddings
3. When a query comes in, find the most similar chunks
4. Feed those chunks to the LLM to generate an answer

**The problem:** Standard RAG can only find chunks similar to your query. It cannot answer questions that require connecting information across multiple documents.

GraphRAG solves this by building a knowledge graph first:

```
Documents
    │
    ▼
Entity + Relationship Extraction (LLM)
    │
    ▼
Knowledge Graph
    │
    ▼
Community Clustering (Leiden Algorithm)
    │
    ▼
Community Reports (LLM summaries)
    │
    ▼
Two search modes:
  ├── Local Search  → specific entity subgraph
  └── Global Search → all community summaries
```

### Two Search Modes

**Local Search** — zooms into the graph around specific entities:
- Best for: "Who is Zelensky connected to?", "What did OpenAI announce?"
- How it works: finds the relevant entity nodes, traverses their connections, uses surrounding text units

**Global Search** — reads across all community summaries:
- Best for: "What are the main geopolitical themes?", "Summarize this week's AI news"
- How it works: reads ALL community report summaries and synthesizes a high-level answer
- This is impossible with standard RAG — it has no concept of "the whole picture"

---

## 🔬 Microsoft GraphRAG vs Others

| Feature | Microsoft GraphRAG | LangChain GraphQAChain | LlamaIndex PropertyGraph |
|---|---|---|---|
| Community detection | ✅ Leiden algorithm | ❌ | ❌ |
| Global search | ✅ Built-in | ❌ | ❌ |
| Community reports | ✅ LLM-written summaries | ❌ | ❌ |
| Setup complexity | Medium | Low | Low |
| Best for | Large document sets | Simple Q&A | Structured data |
| Output format | Parquet files | In-memory | In-memory |

Microsoft GraphRAG is the most powerful option for large corpora where you need both specific entity queries AND high-level thematic understanding.

---

## 📁 Project Structure

```
NewsAPI_graphrag/
│
├── .venv/                        ← Python virtual environment
│   └── ...                         (created by: python -m venv .venv)
│
├── app/                          ← Application code
│   ├── __init__.py
│   ├── query.py                  ← Query logic + auto-routing (LLM decides local/global)
│   └── ui.py                     ← Streamlit web interface
│
├── input/                        ← ⭐ GraphRAG reads articles from HERE
│   └── *.txt                       (populated by scraper.py)
│
├── output/                       ← ⭐ GraphRAG writes the graph here
│   ├── entities.parquet            (all extracted entities)
│   ├── relationships.parquet       (entity-to-entity connections)
│   ├── communities.parquet         (community cluster assignments)
│   ├── community_reports.parquet   (LLM-written community summaries)
│   ├── text_units.parquet          (article chunks with embeddings)
│   ├── graph.graphml               (graph file for Gephi visualization)
│   └── lancedb/                    (vector store for embeddings)
│
├── cache/                        ← GraphRAG cache (speeds up re-runs)
├── logs/                         ← GraphRAG pipeline logs
│
├── prompts/                      ← LLM prompt templates (auto-created by graphrag init)
│   ├── entity_extraction.txt       (tells LLM how to extract entities)
│   ├── summarize_descriptions.txt  (tells LLM how to merge entity descriptions)
│   ├── community_report.txt        (tells LLM how to write community summaries)
│   └── drift_search_system_prompt.txt
│
├── .env                          ← API keys (never commit to git!)
├── .env.example                  ← Template for .env
├── requirements.txt              ← Python dependencies
├── scraper.py                    ← Fetches news articles from NewsAPI
├── settings.yaml                 ← GraphRAG configuration
└── README.md                     ← This file
```

### Manually Created Files/Folders:
```
scraper.py, settings.yaml, requirements.txt, .env, app/, input/
```

### Automatically Created Files/Folders:
```
.venv/          ← python -m venv .venv
prompts/        ← graphrag init --root .
output/         ← graphrag index --root .
cache/          ← graphrag index --root .
logs/           ← graphrag index --root .
output/lancedb/ ← graphrag index --root .
```

---

## ⚙️ Setup & Installation

### Prerequisites
- Python 3.11
- Ollama installed ([ollama.com](https://ollama.com))
- NewsAPI key ([newsapi.org](https://newsapi.org)) — free tier
- Groq API key ([console.groq.com](https://console.groq.com)) — free tier

### Step 1 — Create Virtual Environment
```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # Mac/Linux
```

### Step 2 — Install Dependencies
```bash
pip install graphrag requests python-dotenv streamlit openai
```

### Step 3 — Pull Ollama Models
```bash
ollama pull llama3.2          # LLM for entity extraction (~2GB)
ollama pull nomic-embed-text  # Embeddings model (~274MB)
```

### Step 4 — Initialize GraphRAG
```bash
mkdir input
graphrag init --root .
# When prompted:
# Chat model    → llama3.2
# Embed model   → nomic-embed-text
```

### Step 5 — Configure API Keys
Create `.env` file:
```
GRAPHRAG_API_KEY=gsk_your-groq-key-here
NEWS_API_KEY=your-newsapi-key-here
NOMIC_API_KEY=your-nomic-key-here
```

---

## 🚀 How to Run

### Step 1 — Fetch News Articles
```bash
python scraper.py
```
Fetches ~100 articles across 5 topics and saves them to `input/`.

Expected output:
```
📰 News Event Tracker — Scraper
🔍 Topic: 'geopolitics'
  ✓ Saved 18/20 articles
🔍 Topic: 'artificial intelligence'
  ✓ Saved 20/20 articles
...
✅ Done! 95 articles saved to input/
```

### Step 2 — Build the Knowledge Graph
```bash
graphrag index --root .
```

This runs the full pipeline (~30-90 mins with Ollama on CPU):
```
Starting workflow: load_input_documents    ✓ (~5 sec)
Starting workflow: create_base_text_units  ✓ (~10 sec)
Starting workflow: create_final_documents  ✓ (~5 sec)
Starting workflow: extract_graph           ← SLOW (30-60 mins)
Starting workflow: finalize_graph          ✓ (~1 min)
Starting workflow: create_communities      ✓ (~2 min)
Starting workflow: create_community_reports← SLOW (10-20 mins)
Starting workflow: generate_text_embeddings✓ (~5 min)
Pipeline complete ✓
```

### Step 3 — Launch the Web UI
```bash
streamlit run app/ui.py
```
Opens at `http://localhost:8501`

### Step 4 (Optional) — CLI Query
```bash
# Auto-routed (LLM decides local/global)
python app/query.py --query "Who is connected to the Ukraine conflict?"

# Force local search
python app/query.py --query "What did OpenAI announce?" --mode local

# Force global search
python app/query.py --query "What are the main AI themes?" --mode global

# Interactive mode
python app/query.py
```

---

## 🤖 Auto-Routing Feature

One of the key features of this project is **automatic query routing**. Instead of manually choosing between local and global search, the system uses an LLM to analyze your query and decide:

1. **Search mode:** `local` or `global`
2. **Community level:** `0` (broad) to `4` (fine-grained)

### How It Works

```python
def auto_route(query: str) -> tuple[str, int]:
    # Sends query to LLM with routing instructions
    # LLM returns: {"mode": "local", "level": 2}
    # System uses these to call GraphRAG
```

### Routing Decision Examples

| Query | Mode | Level | Reason |
|---|---|---|---|
| "Who is Zelensky connected to?" | local | 2 | Specific person |
| "What are the biggest news themes?" | global | 1 | Broad overview |
| "How are Fed and inflation linked?" | local | 3 | Specific relationship |
| "Summarize AI developments" | global | 0 | Very broad summary |
| "What did OpenAI announce on March 10?" | local | 4 | Very specific event |

---

## 🔢 Community Levels Explained

GraphRAG builds communities in hierarchical layers — like zoom levels on a map:

| Level | Description | Communities | Best for |
|---|---|---|---|
| 0 | Coarsest | 3-5 big clusters | "What are the broad topics?" |
| 1 | Broad | 5-8 clusters | General theme questions |
| 2 | Balanced (default) | 8-12 clusters | Most everyday queries |
| 3 | Specific | 12-20 clusters | Topic-focused questions |
| 4 | Fine-grained | 20+ clusters | Very specific entity queries |

**Example at different levels:**
- Level 0: "World Events", "Technology", "Economy"
- Level 2: "Ukraine Conflict", "AI Regulation", "US Elections", "Fed Policy"
- Level 4: "NATO Summit Feb 2025", "OpenAI Board Crisis", "Iowa Caucus Results"

---

## 🧪 Test Cases

### Local Search Test Cases

```bash
# Test 1: Person connections
python app/query.py --mode local --query "Who is connected to Elon Musk?"
# Expected: Returns entities linked to Elon Musk (Tesla, SpaceX, xAI, etc.)

# Test 2: Event relationships
python app/query.py --mode local --query "What organizations are involved in the Ukraine conflict?"
# Expected: Returns NATO, UN, EU, specific countries linked to Ukraine

# Test 3: Two-entity connection
python app/query.py --mode local --query "How are the Federal Reserve and inflation connected?"
# Expected: Returns relationship path between Fed, interest rates, and inflation

# Test 4: Location-based
python app/query.py --mode local --query "What events happened in Brussels?"
# Expected: Returns NATO meetings, EU summits linked to Brussels
```

### Global Search Test Cases

```bash
# Test 5: Theme overview
python app/query.py --mode global --query "What are the dominant geopolitical themes this week?"
# Expected: High-level summary of major geopolitical trends across all articles

# Test 6: Topic summary
python app/query.py --mode global --query "Summarize the major AI industry developments."
# Expected: Overview of OpenAI, Google, Meta AI news synthesized from all articles

# Test 7: Pattern detection
python app/query.py --mode global --query "Which organizations appear most frequently in the news?"
# Expected: Ranked list of most-mentioned organizations across the knowledge graph

# Test 8: Cross-topic
python app/query.py --mode global --query "What economic events are linked to political decisions?"
# Expected: Cross-community analysis connecting economic and political entities
```

### Auto-Routing Test Cases

```bash
# Test 9: Should auto-detect as LOCAL
python app/query.py --query "What is Sam Altman linked to?"
# Expected router output: Mode: LOCAL | Level: 2-3

# Test 10: Should auto-detect as GLOBAL
python app/query.py --query "What happened in the news this week?"
# Expected router output: Mode: GLOBAL | Level: 0-1

# Test 11: Specific event (should be LOCAL, high level)
python app/query.py --query "What exactly did the Fed announce on the last meeting?"
# Expected router output: Mode: LOCAL | Level: 3-4
```

---

## 📊 Graph Visualization

After indexing completes, you have three options to visualize the knowledge graph:

### Option 1 — GraphRAG Visualizer (Easiest, Zero Install)
1. Go to [noworneverev.github.io/graphrag-visualizer](https://noworneverev.github.io/graphrag-visualizer)
2. Upload files from your `output/` folder
3. Explore 2D/3D graph, search nodes, view data tables

### Option 2 — Gephi (Best Visual Quality)
1. Download Gephi from [gephi.org](https://gephi.org)
2. Open `output/graph.graphml`
3. Apply layouts: ForceAtlas2 or Yifan Hu
4. Color nodes by community, size by degree

### Option 3 — Neo4j (Most Powerful)
1. Install Neo4j Desktop
2. Export parquet → Cypher using pandas
3. Query with Cypher language
4. Use Neo4j Bloom for visual exploration

---

## 🔧 Troubleshooting

### Common Errors and Fixes

| Error | Cause | Fix |
|---|---|---|
| `InputConfig.type 'file' not registered` | Wrong settings.yaml schema | Remove `input: type: file` block or use correct schema version |
| `CacheConfig.type 'file' not registered` | Wrong cache config | Remove `cache:` block entirely |
| `model requires more system memory` | LLM too large for RAM | Use `llama3.2` instead of `llama3.1` |
| `RateLimitError` | OpenAI quota exceeded | Switch to Groq or Ollama |
| `No module named graphrag.__main__` | Wrong run command | Use `graphrag index` not `python -m graphrag index` |
| `Invalid placeholder in string` | `$` in YAML file_pattern | Use single quotes: `'.*\.txt'` |
| `Pipeline error: ... Registered types: .` | Plugin packages not installed | Reinstall graphrag in fresh venv |

### Re-running Indexing

If indexing crashes midway, just re-run — GraphRAG uses a cache and will resume from where it stopped:
```bash
graphrag index --root .
```

### Checking Ollama is Running
```bash
# Should return model list
curl http://localhost:11434/api/tags

# Or check in browser
# http://localhost:11434
```

---

## 📝 Notes

- **Cost:** Using Ollama = completely free, no API costs
- **Speed:** Ollama on CPU is slow (~30-90 mins for 100 articles). On GPU it's 5-10x faster
- **Article freshness:** Re-run `scraper.py` weekly to keep news current, then re-index
- **Model quality:** `llama3.2` is smaller/faster but less accurate than GPT-4o-mini for entity extraction. Upgrade to Groq's `llama-3.3-70b` for better quality

---

*Built with Microsoft GraphRAG, Ollama, LLaMA 3.2, Streamlit, and NewsAPI*