# Product Requirements Document (PRD)

# EpisodicRAG — Temporal Semantic Memory Retrieval System

---

# 1. Project Overview

## Product Name

EpisodicRAG

---

## Product Vision

EpisodicRAG is a research-inspired semantic retrieval system designed to simulate lightweight episodic memory behavior for research workflows.

Unlike traditional Retrieval-Augmented Generation (RAG) systems that rely primarily on semantic similarity, EpisodicRAG incorporates:

* semantic similarity
* temporal relevance
* contextual continuity

to create more contextually meaningful retrieval experiences.

The platform allows users to:

* upload research artifacts
* store semantic memory embeddings
* perform context-aware retrieval
* discover related memories
* generate grounded AI responses over evolving knowledge collections.

---

# 2. Problem Statement

Modern knowledge workflows involve:

* research papers
* notes
* experiments
* technical documents
* evolving ideas over time.

Traditional search systems and many RAG pipelines retrieve information primarily using semantic similarity, often ignoring:

* temporal evolution
* contextual continuity
* relationships between knowledge episodes.

As a result:

* related ideas remain disconnected
* older context becomes difficult to rediscover
* retrieval lacks episodic awareness.

EpisodicRAG addresses this by introducing:

# episodic-inspired retrieval ranking

where retrieval is influenced not only by meaning, but also by:

* recency
* contextual relationships
* continuity of related knowledge.

---

# 3. Product Goals

| Goal ID | Goal                                                          |
| ------- | ------------------------------------------------------------- |
| PG001   | Enable semantic retrieval over accumulated research artifacts |
| PG002   | Introduce temporal relevance into retrieval ranking           |
| PG003   | Surface related semantic memories automatically               |
| PG004   | Demonstrate episodic-inspired retrieval behavior              |
| PG005   | Provide grounded AI synthesis over retrieved knowledge        |
| PG006   | Build a modular research-oriented retrieval architecture      |

---

# 4. Functional Requirements

| Requirement ID | Description                    | User Story                                                                                                            | Expected Behavior / Outcome                                                                                         |
| -------------- | ------------------------------ | --------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| FR001          | Uploading Research Documents   | As a user, I want to upload research documents so that the system can index and retrieve them later.                  | The system should allow users to upload PDF, TXT, and Markdown files for ingestion into the semantic memory system. |
| FR002          | Text Extraction                | As a user, I want uploaded documents to be automatically processed so that their contents become searchable.          | The system should extract text content from uploaded files and normalize formatting before chunking.                |
| FR003          | Semantic Chunking              | As a system, I want documents to be chunked intelligently so that retrieval quality improves.                         | The system should split documents into semantically coherent chunks using sentence-aware chunking strategies.       |
| FR004          | Embedding Generation           | As a system, I want chunks converted into embeddings so that semantic similarity search can be performed.             | The system should generate dense vector embeddings for all chunks using SentenceTransformers.                       |
| FR005          | Vector Storage                 | As a system, I want embeddings persisted so that semantic retrieval remains available across sessions.                | The system should store embeddings inside PostgreSQL using pgvector.                                                |
| FR006          | Metadata Storage               | As a system, I want episodic metadata stored alongside embeddings so retrieval can consider contextual information.   | Each chunk should store metadata such as timestamp, document ID, chunk position, and related topics.                |
| FR007          | Semantic Search                | As a user, I want to search using natural language queries so that I can retrieve semantically relevant knowledge.    | The system should embed the query and retrieve semantically similar chunks using vector similarity search.          |
| FR008          | Temporal Re-ranking            | As a user, I want recent and contextually evolving knowledge to be prioritized during retrieval.                      | The system should rerank retrieved chunks using temporal relevance scoring.                                         |
| FR009          | Contextual Continuity Scoring  | As a user, I want related chunks from similar contexts surfaced together so retrieval feels coherent.                 | The system should increase ranking scores for chunks sharing contextual relationships.                              |
| FR010          | Related Memory Discovery       | As a user, I want the system to surface related memories automatically so I can discover connected ideas.             | The system should perform secondary similarity retrieval to identify semantically adjacent memories.                |
| FR011          | Episodic Retrieval Pipeline    | As a system, I want retrieval to incorporate episodic scoring logic so that retrieval reflects contextual continuity. | The system should compute a hybrid retrieval score using semantic, temporal, and contextual components.             |
| FR012          | AI Response Generation         | As a user, I want the system to generate grounded responses using retrieved context.                                  | Retrieved chunks should be injected into an LLM prompt for synthesis and summarization.                             |
| FR013          | Retrieval Result Visualization | As a user, I want retrieved memories displayed clearly so that I can understand why they were retrieved.              | The UI should display retrieved chunks with similarity scores, timestamps, and contextual metadata.                 |
| FR014          | Timeline-Aware Retrieval       | As a user, I want to observe how concepts evolve over time within my research corpus.                                 | Retrieved results should preserve temporal ordering where applicable.                                               |
| FR015          | Persistent Semantic Memory     | As a user, I want uploaded knowledge to remain searchable permanently.                                                | The system should persist embeddings and metadata across sessions.                                                  |
| FR016          | Query History                  | As a user, I want to revisit previous searches and retrieval sessions.                                                | The system should store and display previous user queries.                                                          |
| FR017          | Multi-Document Retrieval       | As a user, I want retrieval to work across multiple uploaded documents simultaneously.                                | The retrieval engine should search across the entire indexed corpus.                                                |
| FR018          | Similarity Threshold Filtering | As a user, I want low-quality retrievals filtered out so that responses remain relevant.                              | The system should apply configurable similarity thresholds during retrieval.                                        |
| FR019          | Chunk Relationship Tracking    | As a system, I want neighboring chunk relationships preserved so retrieval continuity improves.                       | The system should maintain chunk adjacency metadata during ingestion.                                               |
| FR020          | Document-Level Filtering       | As a user, I want to retrieve results from specific documents if required.                                            | The system should allow filtering retrieval results by document source.                                             |

---

# 5. Episodic Retrieval Logic

## Retrieval Formula

The system computes retrieval ranking using:

FinalScore = \alpha \cdot SemanticSimilarity + \beta \cdot TemporalRelevance + \gamma \cdot ContextContinuity

---

## Semantic Similarity

Measures embedding similarity between:

* query embedding
* chunk embedding

---

## Temporal Relevance

Prioritizes:

* recent memories
* evolving research context

Example:

TemporalRelevance = \frac{1}{1 + DaysSinceCreation}

---

## Context Continuity

Boosts:

* neighboring chunks
* related sessions
* semantically adjacent concepts

---

# 6. System Architecture

```text
                    USER
                      ↓
                Streamlit UI
                      ↓
               Query Interface
                      ↓
            Episodic Retrieval Layer
       ┌────────────┼────────────┐
       ↓            ↓            ↓
 Semantic Score  Temporal Score  Context Score
       └────────────┼────────────┘
                    ↓
           PostgreSQL + pgvector
                    ↓
          Retrieved Episodic Chunks
                    ↓
             RAG Context Builder
                    ↓
               LLM Synthesis
                    ↓
                    USER
```

---

# 7. Technical Stack

| Layer            | Technology           |
| ---------------- | -------------------- |
| Frontend         | Streamlit            |
| Backend          | Python / FastAPI     |
| Database         | PostgreSQL           |
| Vector Extension | pgvector             |
| Embeddings       | SentenceTransformers |
| LLM              | OpenAI / Gemini      |
| PDF Parsing      | PyPDF2 / pdfplumber  |

---

# 8. Database Schema

## memories Table

```sql
CREATE TABLE memories (
    id UUID PRIMARY KEY,
    content TEXT,
    embedding VECTOR(384),
    document_id TEXT,
    created_at TIMESTAMP,
    chunk_index INT,
    topics TEXT[]
);
```

---

## relationships Table

```sql
CREATE TABLE relationships (
    source_id UUID,
    target_id UUID,
    relationship_type TEXT,
    similarity_score FLOAT
);
```

---

# 9. Non-Functional Requirements

| Requirement ID | Description           | Expected Outcome                                                                                    |
| -------------- | --------------------- | --------------------------------------------------------------------------------------------------- |
| NFR001         | Retrieval Performance | Semantic retrieval should complete within acceptable latency for moderate document corpora.         |
| NFR002         | Scalability           | The architecture should support incremental corpus growth.                                          |
| NFR003         | Persistence           | Uploaded knowledge should persist across sessions.                                                  |
| NFR004         | Modularity            | Retrieval, ingestion, and ranking components should remain modular.                                 |
| NFR005         | Extensibility         | Future graph retrieval and memory modules should be integrable without major architectural changes. |
| NFR006         | Explainability        | Retrieval scores and surfaced memories should remain interpretable.                                 |

---

# 10. Future Scope

Potential future extensions include:

* graph-enhanced retrieval
* temporal knowledge graphs
* multimodal memory ingestion
* autonomous retrieval agents
* semantic memory compression
* long-horizon contextual synthesis
* adaptive retrieval weighting
* conversational episodic memory

---

# 11. Success Criteria

The project will be considered successful if:

* semantic retrieval works reliably across uploaded documents
* episodic reranking improves contextual retrieval quality
* related-memory surfacing demonstrates meaningful semantic relationships
* grounded AI synthesis produces coherent contextual responses
* the architecture remains modular and extensible
* the system demonstrates research-inspired retrieval behavior convincingly

---

# 12. Final Product Positioning

EpisodicRAG is not intended to replicate full cognitive memory systems or advanced agent architectures.

Instead, it serves as:

# a lightweight research-inspired episodic retrieval system exploring how temporal and contextual awareness can improve semantic retrieval workflows.
