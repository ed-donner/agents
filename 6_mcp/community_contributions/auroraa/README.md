
# Exercises Week 6

## Day 2 

`2_lab2.ipynb` This exercise is a simple push notification. The function is in `backend/push_nofication.py`

## Day 3 
Part 5 of `3_lab3.ipynb`

**Pattern used:** Agentic RAG (pattern 3), taken further.

In Part 3 the Qdrant server gave the agent two tools: store text, and find similar text. That is enough for basic RAG, but it leaves out the things that make RAG trustworthy in practice. Chroma's MCP server gives the agent a full vector database to manage, and this part uses that for four upgrades:

1. **The agent manages its own collection.** It checks whether the collection exists and creates it if not.
2. **Metadata on every chunk.** Each fact is stored with its `source` URL, a `topic`, a `title` and the date it was `retrieved`.
3. **Grounded, filtered retrieval.** The answering agent filters by topic (`where={"topic": "nvidia"}`) and cites the source URL for every claim.
4. **Knowledge-base-first routing.** A final agent checks its knowledge base first and only goes to the web when the stored knowledge doesn't answer the question. Anything new it finds gets stored, so the knowledge base grows with use.

Chroma runs fully locally here, in persistent mode, under `memory/chroma`. Its default embedding model (all-MiniLM-L6-v2) runs on your machine, so no extra API key is needed. The first time documents are added it downloads that small model, so expect one pause, as with Qdrant in Part 3.

### Also included

* What to look for in Traces
* Experiments to try (expect small fixes) 
* Scripts to help diagnose, or ask your favorite LLM
