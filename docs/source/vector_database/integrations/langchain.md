# LangChain

`langchain-zeusdb` connects LangChain to ZeusDB. Use it to store a LangChain application's documents in a ZeusDB index, and to search them.

## Features

`ZeusDBVectorStore` is a LangChain `VectorStore` that keeps its documents in a ZeusDB index.

| Feature | What it gives you |
|---|---|
| Index | An HNSW index for approximate nearest neighbor search, written in Rust |
| Search | Similarity search with distances, or with relevance scores from 0 to 1 |
| Diversity | Maximal Marginal Relevance (MMR) search |
| Retrievers | A LangChain retriever for your chains |
| Filters | Metadata filters with comparison, list, and logical operators |
| Short results | A broader search when a similarity search without a filter finds fewer documents than you ask for |
| Async | An async version of each method that adds, searches, gets, or deletes documents |
| Quantization | Compressed vectors that use less memory |
| Persistence | Saves to a directory that another process can load |
| Logging | Structured log records with the duration of each add and search |
| Errors | Exceptions that state their cause |

## Quick Start

### Installation

```bash
pip install -qU langchain-zeusdb
```

### Getting Started

The samples embed text with OpenAI's models, so they need the `langchain-openai` package and an [OpenAI API key](https://platform.openai.com/api-keys). The store takes any other LangChain embedding model in the same way.

```bash
pip install langchain-openai
```

```python
import os
import getpass

os.environ['OPENAI_API_KEY'] = getpass.getpass('OpenAI API Key:')
```

### Basic Usage

Create a vector store on a ZeusDB index, add two documents, and search them.

```python
from langchain_zeusdb import ZeusDBVectorStore
from langchain_openai import OpenAIEmbeddings
from zeusdb import VectorDatabase

# Initialize embeddings
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

# Create ZeusDB index
vdb = VectorDatabase()
index = vdb.create(
    index_type="hnsw",
    dim=1536,
    space="cosine"
)

# Create vector store
vector_store = ZeusDBVectorStore(
    zeusdb_index=index,
    embedding=embeddings
)

# Add documents
from langchain_core.documents import Document

docs = [
    Document(id="doc-1", page_content="ZeusDB stores vectors", metadata={"source": "docs"}),
    Document(id="doc-2", page_content="LangChain builds chains", metadata={"source": "docs"}),
]

vector_store.add_documents(docs)

# Search
results = vector_store.similarity_search("vector database", k=2)
print(f"Found the following {len(results)} results:")
print(results)
```

*Output*
```text
Found the following 2 results:
[Document(id='doc-1', metadata={'source': 'docs'}, page_content='ZeusDB stores vectors'), Document(id='doc-2', metadata={'source': 'docs'}, page_content='LangChain builds chains')]
```

### Factory Methods

`from_texts` and `from_documents` create an index and fill it in one step.

**Create from texts**

```python
vector_store_texts = ZeusDBVectorStore.from_texts(
    texts=["Hello world", "Goodbye world"],
    embedding=embeddings,
    metadatas=[{"source": "text1"}, {"source": "text2"}],
    ids=["text-1", "text-2"]
)

print("texts store count:", vector_store_texts.get_vector_count())
print("texts store peek:", vector_store_texts.zeusdb_index.list(2))

# Search the texts-based store
results = vector_store_texts.similarity_search("Hello", k=1)
print(f"Found in texts store: {results[0].page_content}")
```

*Output*
```text
texts store count: 2
texts store peek: [('text-1', {'source': 'text1', 'text': 'Hello world'}), ('text-2', {'source': 'text2', 'text': 'Goodbye world'})]
Found in texts store: Hello world
```

**Create from documents**

```python
new_docs = [
    Document(id="python-1", page_content="Python uses indentation", metadata={"source": "python"}),
    Document(id="js-1", page_content="JavaScript runs in browsers", metadata={"source": "js"}),
]

vector_store_docs = ZeusDBVectorStore.from_documents(
    documents=new_docs,
    embedding=embeddings
)

print("docs store count:", vector_store_docs.get_vector_count())
print("docs store peek:", vector_store_docs.zeusdb_index.list(2))

# Search the documents-based store
results = vector_store_docs.similarity_search("Python", k=1)
print(f"Found in docs store: {results[0].page_content}")
```

*Output*
```text
docs store count: 2
docs store peek: [('python-1', {'source': 'python', 'text': 'Python uses indentation'}), ('js-1', {'source': 'js', 'text': 'JavaScript runs in browsers'})]
Found in docs store: Python uses indentation
```

## Advanced Features

The samples below run in order after [Basic Usage](#basic-usage).

### Memory-Efficient Setup with Quantization

Product quantization compresses the stored vectors, so that a large index uses less memory.

```python
# Create quantized index for memory efficiency
quantization_config = {
    'type': 'pq',
    'training_size': 10000
}

vdb = VectorDatabase()
index = vdb.create(
    index_type="hnsw",
    dim=1536,
    space="cosine",
    expected_size=50000,
    quantization_config=quantization_config
)

quantized_store = ZeusDBVectorStore(
    zeusdb_index=index,
    embedding=embeddings
)

print(quantized_store.info())
```

*Output*
```text
HNSWIndex(dim=1536, space=cosine, m=32, ef_construction=200, expected_size=50000, vectors=0, quantization=pq(subvectors=48, bits=8, untrained, inactive, compression=128.0x))
```

After training, a search ranks by the compressed vectors, so its results can miss many of the nearest documents. To find more of them, set the `storage_mode` that keeps the full-precision vectors, as [Product Quantization](../product_quantization.md#choose-a-storage-mode) describes.

### Persistence

`save_index` writes the index to a directory, and `load_index` opens it with the embedding you pass.

```python
# Save index
vector_store.save_index("my_index.zdb")

# Load index
loaded_store = ZeusDBVectorStore.load_index(
    path="my_index.zdb",
    embedding=embeddings
)

# Verify after load
print("vector count:", loaded_store.get_vector_count())
print("index info:", loaded_store.info())
print("store peek:", loaded_store.zeusdb_index.list(2))
```

*Output*
```text
vector count: 2
index info: HNSWIndex(dim=1536, space=cosine, m=16, ef_construction=200, expected_size=10000, vectors=2, quantization=none)
store peek: [('doc-1', {'source': 'docs', 'text': 'ZeusDB stores vectors'}), ('doc-2', {'source': 'docs', 'text': 'LangChain builds chains'})]
```

| Method | Returns | Raises |
|---|---|---|
| `save_index` | `True` | ZeusDB's error, such as `RuntimeError` for a path that holds a file |
| `load_index` | The loaded store | `RuntimeError`, with ZeusDB's error as its cause |

[Persistence](../persistence.md) covers saves and loads, and the [Saved Index Reference](../saved_index_reference.md) describes the directory. [Upgrading](../upgrading.md#directories-saved-by-earlier-releases) covers a directory that an earlier release saved.

### Advanced Search Options

Use these to control scoring, diversity, metadata filtering, and retriever integration for your searches.

#### Similarity search with scores

`similarity_search_with_score` returns `(Document, distance)` pairs, the closest first. A lower distance is a closer match. `similarity_search_with_relevance_scores` returns a relevance score in place of the distance, from 0 to 1, where 1 is the most similar.

```python
# Similarity search with distances
results_with_scores = vector_store.similarity_search_with_score(
    query="vector database",
    k=2
)

print("By distance:")
for doc, distance in results_with_scores:
    print(f"- {doc.page_content}")

# Similarity search with relevance scores
results_with_relevance = vector_store.similarity_search_with_relevance_scores(
    query="vector database",
    k=2
)

print("By relevance score:")
for doc, score in results_with_relevance:
    print(f"- {doc.page_content}")
```

*Output*
```text
By distance:
- ZeusDB stores vectors
- LangChain builds chains
By relevance score:
- ZeusDB stores vectors
- LangChain builds chains
```

The distances and the scores depend on the embedding model. Pass `score_threshold` to `similarity_search_with_relevance_scores` to keep only the results at or above a score.

#### MMR search for diversity

Maximal Marginal Relevance (MMR) selects documents that are close to the query and different from each other. `lambda_mult` sets the balance, from 0.0 for diversity alone to 1.0 for relevance alone.

```python
# MMR search for diversity
mmr_results = vector_store.max_marginal_relevance_search(
    query="vector database",
    k=2,
    fetch_k=20,
    lambda_mult=0.7  # Balance relevance vs diversity
)

print(f"Found {len(mmr_results)} documents")
```

*Output*
```text
Found 2 documents
```

#### Search with metadata filtering

Pass `filter` to search only the documents whose metadata matches.

```python
# Search with metadata filtering
results = vector_store.similarity_search(
    query="vector database",
    k=3,
    filter={"source": "docs"}
)

print(f"Found {len(results)} documents")
```

*Output*
```text
Found 2 documents
```

[Metadata Filtering](../metadata_filtering.md) lists the operators, and the values they take.

#### As a Retriever

`as_retriever` gives your chains a standard LangChain retriever over the store. This chain passes the documents the retriever finds to a chat model, which answers the question from them.

```python
# Convert to retriever for use in chains
retriever = vector_store.as_retriever(
    search_type="mmr",
    search_kwargs={"k": 2, "lambda_mult": 0.8}
)

# Build a chain with the LangChain Expression Language (LCEL)
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_openai import ChatOpenAI

def format_docs(docs):
    return "\n\n".join([d.page_content for d in docs])

template = """Answer the question based only on the following context:
{context}

Question: {question}
"""

prompt = ChatPromptTemplate.from_template(template)
llm = ChatOpenAI()

chain = (
    {"context": retriever | format_docs, "question": RunnablePassthrough()}
    | prompt
    | llm
    | StrOutputParser()
)

# Use the chain
answer = chain.invoke("What does ZeusDB store?")
print(answer)
```

The model writes the answer, so its words vary from one run to the next.

| `search_type` | What the retriever returns |
|---|---|
| `"similarity"`, the default | The documents closest to the query |
| `"mmr"` | Documents close to the query and different from each other |
| `"similarity_score_threshold"` | Documents at or above the `score_threshold` in `search_kwargs` |

## Async Support

Each method that adds, searches, gets, or deletes documents has an async version with the prefix `a`, such as `asimilarity_search`. Use the async versions in a web server, an agent, or a notebook, where other tasks run while a call is in progress. In a script, run them with `asyncio.run`.

```python
import asyncio
from langchain_zeusdb import ZeusDBVectorStore
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
from zeusdb import VectorDatabase

# Setup
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vdb = VectorDatabase()
index = vdb.create(index_type="hnsw", dim=1536, space="cosine")
async_store = ZeusDBVectorStore(zeusdb_index=index, embedding=embeddings)

docs = [
    Document(id="doc-1", page_content="ZeusDB stores vectors", metadata={"source": "docs"}),
    Document(id="doc-2", page_content="LangChain builds chains", metadata={"source": "docs"}),
]

async def main():
    # Add documents asynchronously
    ids = await async_store.aadd_documents(docs)
    print("Added IDs:", ids)

    # Run multiple searches concurrently
    results_vectors, results_chains = await asyncio.gather(
        async_store.asimilarity_search("vectors", k=2),
        async_store.asimilarity_search("chains", k=2),
    )
    print("Results for vectors:", [d.page_content for d in results_vectors])
    print("Results for chains:", [d.page_content for d in results_chains])

    # Delete documents asynchronously
    await async_store.adelete(ids=ids[:1])
    print("Documents remaining:", async_store.get_vector_count())

if __name__ == "__main__":
    asyncio.run(main())
```

*Output*
```text
Added IDs: ['doc-1', 'doc-2']
Results for vectors: ['ZeusDB stores vectors', 'LangChain builds chains']
Results for chains: ['LangChain builds chains', 'ZeusDB stores vectors']
Documents remaining: 1
```

In a notebook, `await` them at the top level.

```python
from langchain_zeusdb import ZeusDBVectorStore
from langchain_openai import OpenAIEmbeddings
from langchain_core.documents import Document
from zeusdb import VectorDatabase
import asyncio

# Setup
embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
vdb = VectorDatabase()
index = vdb.create(index_type="hnsw", dim=1536, space="cosine")
async_store = ZeusDBVectorStore(zeusdb_index=index, embedding=embeddings)

docs = [
    Document(id="doc-1", page_content="ZeusDB stores vectors", metadata={"source": "docs"}),
    Document(id="doc-2", page_content="LangChain builds chains", metadata={"source": "docs"}),
]

# Add documents asynchronously
ids = await async_store.aadd_documents(docs)
print("Added IDs:", ids)

# Run multiple searches concurrently
results_vectors, results_chains = await asyncio.gather(
    async_store.asimilarity_search("vectors", k=2),
    async_store.asimilarity_search("chains", k=2),
)
print("Results for vectors:", [d.page_content for d in results_vectors])
print("Results for chains:", [d.page_content for d in results_chains])

# Delete documents asynchronously
await async_store.adelete(ids=ids[:1])
print("Documents remaining:", async_store.get_vector_count())
```

*Output*
```text
Added IDs: ['doc-1', 'doc-2']
Results for vectors: ['ZeusDB stores vectors', 'LangChain builds chains']
Results for chains: ['LangChain builds chains', 'ZeusDB stores vectors']
Documents remaining: 1
```

## Monitoring and Observability

### Performance Monitoring

Read the index's statistics, and check its quantization status.

```python
# Get index statistics
stats = vector_store.get_zeusdb_stats()
print(f"Index size: {stats.get('total_vectors', '0')} vectors")
print(f"Dimension: {stats.get('dimension')} | Space: {stats.get('space')} | Index type: {stats.get('index_type')}")

# Check quantization status
if vector_store.is_quantized():
    progress = vector_store.get_training_progress()
    print(f"Quantization training: {progress:.1f}% complete")
else:
    print("Index is not quantized")
```

*Output*
```text
Index size: 2 vectors
Dimension: 1536 | Space: cosine | Index type: HNSW
Index is not quantized
```

`benchmark_search_performance` measures the searches per second, a rate that varies by machine. [Useful Utilities](../utilities.md) describes the benchmark.

```python
# Benchmark search performance
performance = vector_store.benchmark_search_performance(
    query_count=100,
    max_threads=4
)
print(f"Searches per second: {performance['parallel_qps']:.0f}")
```

### Logging

ZeusDB and the integration write structured log records. Set the level and the format with environment variables.

```bash
ZEUSDB_LOG_LEVEL=info ZEUSDB_LOG_FORMAT=json python your_app.py
```

At the `info` level, `add_documents` writes a record with the message `Add documents completed` and these fields.

| Field | Value |
|---|---|
| `operation` | `add_documents` |
| `total_inserted` | The number of documents stored |
| `embed_ms` | The time to embed the documents, in milliseconds |
| `add_ms` | The time to add them to the index, in milliseconds |

[Logging](../logging.md) covers the levels, the formats, and the defaults of each environment.

## Configuration Options

### Index Parameters

Pass these parameters to `create()` when you make the index for a store.

```python
vdb = VectorDatabase()
index = vdb.create(
    index_type="hnsw",           # Index algorithm
    dim=1536,                    # Vector dimension
    space="cosine",              # Distance metric: cosine, dot, l2, l1
    m=16,                        # HNSW connectivity
    ef_construction=200,         # Build-time search width
    expected_size=100000,        # Expected number of vectors
    quantization_config=None     # Optional quantization
)
```

[Create an Index](../usage/create.md) gives the range and the default of each parameter.

### Search Parameters

Pass these parameters to `similarity_search`.

```python
results = vector_store.similarity_search(
    query="vector database",
    k=2,                         # Number of results
    ef_search=None,              # Runtime search width (auto if None)
    filter={"source": "docs"}    # Metadata filter
)

print(f"Found {len(results)} documents")
```

*Output*
```text
Found 2 documents
```

## Error Handling

Errors from ZeusDB reach your code as exceptions. Adding documents raises `ValueError`, before it stores any of them, for a metadata value of a type such as `date`. Convert the value to one of the types that the message lists.

```python
from datetime import date

try:
    vector_store.add_texts(
        ["Release notes"],
        metadatas=[{"released": date(2025, 8, 22)}],
        ids=["notes"],
    )
except ValueError as e:
    print(e)
```

*Output*
```text
The metadata of document 0, id 'notes', holds a value of type date at key 'released'. A metadata value is None, a bool, an int, a float, a str, a list or a dict. This call stored no documents.
```

| Cause | Exception |
|---|---|
| Two documents in one call have the same ID | `ValueError` |
| The metadata of a document has the key `text` | `ValueError` |
| The filter of a search holds a `datetime` | `TypeError` |

## Requirements

`langchain-zeusdb` declares the following, and these are the constraints an install resolves against.

- **Python**: `>=3.10`
- **ZeusDB**: `zeusdb>=0.3.0,<0.4.0`
- **LangChain Core**: `langchain-core>=1.3.3,<2.0.0`

## Installation from Source

```bash
git clone https://github.com/zeusdb/langchain-zeusdb.git
cd langchain-zeusdb/libs/zeusdb
pip install -e .
```

## Compatibility

### Distance Metrics

The metric is the `space` you pass to `create()`. It sets the distance of each match and the relevance score that follows from it.

| Metric | `space` | Relevance score |
|---|---|---|
| Cosine | `cosine`, the default | The cosine similarity, held to the range 0 to 1 |
| Dot product | `dot` | The inner product, held to the range 0 to 1 |
| Euclidean (L2) | `l2` | 1 / (1 + distance) |
| Manhattan (L1) | `l1` | 1 / (1 + distance) |

### Embedding Models

The store takes any object of LangChain's `Embeddings` class. Set `dim` to the width of the vectors it returns.
