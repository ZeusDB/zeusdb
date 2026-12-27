# LlamaIndex

`llama-index-vector-stores-zeusdb` connects LlamaIndex to ZeusDB. Use it to store a LlamaIndex application's nodes in a ZeusDB index, and to search them.

## Features

`ZeusDBVectorStore` is a LlamaIndex vector store that keeps its nodes in a ZeusDB index.

| Feature | What it gives you |
|---|---|
| Index | An HNSW index for approximate nearest neighbor search, written in Rust |
| Storage | The content of each node, so that an index loads from the store alone |
| Search | `VectorStoreIndex` retrievers and query engines, and direct queries |
| Diversity | Maximal Marginal Relevance (MMR) search |
| Filters | Metadata filters that combine with `AND`, `OR`, and `NOT` |
| Short results | A broader search when a query without a filter finds fewer nodes than you ask for |
| Deletion | Deletion by document, by metadata filters, and by node ID |
| Async | An async version of each method that adds, queries, gets, or deletes nodes |
| Quantization | Compressed vectors that use less memory |
| Persistence | Saves to a directory that another process can load |
| Logging | Structured log records with the duration of each add, query, and deletion |

## Quick Start

### Installation

```bash
pip install llama-index-vector-stores-zeusdb
```

### Getting Started

The samples embed text and answer questions with OpenAI's models, so they need two more packages and an [OpenAI API key](https://platform.openai.com/api-keys). `Settings` takes any other LlamaIndex embedding model and language model in the same way.

```bash
pip install llama-index-embeddings-openai llama-index-llms-openai
```

```python
import os
import getpass

os.environ['OPENAI_API_KEY'] = getpass.getpass('OpenAI API Key:')
```

### Basic Usage

Create a vector store, and add three documents to it through a `VectorStoreIndex`.

```python
from llama_index.core import VectorStoreIndex, Document, StorageContext
from llama_index.vector_stores.zeusdb import ZeusDBVectorStore
from llama_index.embeddings.openai import OpenAIEmbedding
from llama_index.llms.openai import OpenAI
from llama_index.core import Settings

# Set up embedding model and LLM
Settings.embed_model = OpenAIEmbedding(model="text-embedding-3-small")
Settings.llm = OpenAI(model="gpt-5")

# Create ZeusDB vector store
vector_store = ZeusDBVectorStore(
    dim=1536,  # OpenAI embedding dimension
    distance="cosine",
    index_type="hnsw"
)

# Create storage context
storage_context = StorageContext.from_defaults(vector_store=vector_store)

# Create documents
documents = [
    Document(text="ZeusDB is a vector database."),
    Document(text="LlamaIndex provides RAG capabilities."),
    Document(text="Vector search finds similar text.")
]

# Create index and store documents
index = VectorStoreIndex.from_documents(
    documents,
    storage_context=storage_context
)

print(f"Stored {vector_store.get_vector_count()} vectors")
```

*Output*
```text
Stored 3 vectors
```

Then ask a question. The model answers from the documents the index finds, so the words of the answer vary from one run to the next.

```python
# Query the index
query_engine = index.as_query_engine()
response = query_engine.query("What is ZeusDB?")
print(response)
```

## Advanced Features

The samples below run in order after [Basic Usage](#basic-usage).

### Direct Query Interface

`query` searches the store with an embedding of your own. Its result holds `nodes`, `ids`, and `similarities`, the closest first. A higher similarity is a closer match.

```python
from llama_index.core.vector_stores.types import VectorStoreQuery

# Create query
embed_model = Settings.embed_model
query_embedding = embed_model.get_text_embedding("vector database")

query_obj = VectorStoreQuery(
    query_embedding=query_embedding,
    similarity_top_k=2
)

# Execute query
results = vector_store.query(query_obj)

print(f"Found {len(results.nodes)} nodes")
for node in results.nodes:
    print(f"- {node.get_content()}")
```

*Output*
```text
Found 2 nodes
- ZeusDB is a vector database.
- Vector search finds similar text.
```

A `VectorStoreQuery` also takes these fields, and a node must meet all that you set.

| Field | The nodes it keeps |
|---|---|
| `filters` | The nodes whose metadata matches |
| `doc_ids` | The nodes of these documents |
| `node_ids` | The nodes with these IDs |

### MMR Search for Diversity

Maximal Marginal Relevance (MMR) selects nodes that are close to the query and different from each other.

```python
# MMR search via direct query
mmr_results = vector_store.query(
    query_obj,
    mmr=True,
    fetch_k=10,
    mmr_lambda=0.7
)

print(f"MMR results: {len(mmr_results.ids)} nodes")
```

*Output*
```text
MMR results: 2 nodes
```

| Parameter | Default | What it sets |
|---|---|---|
| `fetch_k` | 4 × `similarity_top_k`, and at least 20 | The number of nodes that MMR selects from |
| `mmr_lambda` | 0.7 | The balance, from 0.0 for diversity alone to 1.0 for relevance alone |

### Search with Metadata Filtering

Pass `MetadataFilters` to a retriever to search only the nodes whose metadata matches.

```python
from llama_index.core.vector_stores.types import (
    MetadataFilters,
    FilterOperator,
    FilterCondition
)

# Create a fresh vector store for this example
vector_store = ZeusDBVectorStore(dim=1536, distance="cosine")
storage_context = StorageContext.from_defaults(vector_store=vector_store)

# Create documents with metadata
documents_with_meta = [
    Document(
        text="Python is used in data science",
        metadata={"category": "tech", "year": 2024}
    ),
    Document(
        text="JavaScript is used in web development",
        metadata={"category": "tech", "year": 2023}
    ),
    Document(
        text="Climate change affects ecosystems",
        metadata={"category": "environment", "year": 2024}
    ),
]

# Build index with metadata
index = VectorStoreIndex.from_documents(
    documents_with_meta,
    storage_context=storage_context
)

# Create metadata filter
filters = MetadataFilters.from_dicts([
    {"key": "category", "value": "tech", "operator": FilterOperator.EQ},
    {"key": "year", "value": 2024, "operator": FilterOperator.GTE}
], condition=FilterCondition.AND)

# Use the retriever with filters
retriever = index.as_retriever(similarity_top_k=5, filters=filters)
filtered_results = retriever.retrieve("programming")

# Process results
for r in filtered_results:
    print(f"- {r.node.get_content(metadata_mode='none')}")
    print(f"  Metadata: {r.node.metadata}")
```

*Output*
```text
- Python is used in data science
  Metadata: {'category': 'tech', 'year': 2024}
```

| Operator | A node matches when its value for the key |
|---|---|
| `EQ` | Equals the filter's value |
| `NE` | Differs from the filter's value, or is absent |
| `GT`, `GTE`, `LT`, `LTE` | Is a number that meets the comparison |
| `IN` | Is in the filter's list |
| `NIN` | Is not in the filter's list, or is absent |
| `CONTAINS` | Is a list that holds the filter's value, or a string that contains it |
| `ANY` | Meets `CONTAINS` for at least one value of the filter's list |
| `ALL` | Meets `CONTAINS` for each value of the filter's list |
| `TEXT_MATCH` | Is a string that contains the filter's text, in the same case |
| `IS_EMPTY` | Is absent, `None`, an empty string, or an empty list |

Combine filters with `FilterCondition.AND`, `OR`, or `NOT`, and nest `MetadataFilters` to group them. `TEXT_MATCH_INSENSITIVE` and a range on a string raise `ValueError`, so use `TEXT_MATCH` on a lowercase copy of the text, and a number for a range.

### Persistence

`save_index` writes the store to a directory, and `load_index` opens it. `VectorStoreIndex.from_vector_store` queries a loaded store through LlamaIndex.

```python
# Save index
save_path = "my_index.zdb"
vector_store.save_index(save_path)
print(f"✅ Index saved to {save_path}")
print(f"   Vector count: {vector_store.get_vector_count()}")

# Load index
loaded_store = ZeusDBVectorStore.load_index(save_path)
loaded_index = VectorStoreIndex.from_vector_store(loaded_store)
print(f"✅ Index loaded from {save_path}")
print(f"   Vector count: {loaded_store.get_vector_count()}")
```

*Output*
```text
✅ Index saved to my_index.zdb
   Vector count: 3
✅ Index loaded from my_index.zdb
   Vector count: 3
```

`StorageContext.persist` saves the store with the rest of an index, and `from_persist_dir` loads the store from that folder.

```python
index.storage_context.persist(persist_dir="./storage")
persisted_store = ZeusDBVectorStore.from_persist_dir("./storage")
persisted_index = VectorStoreIndex.from_vector_store(persisted_store)
print(f"Vector count: {persisted_store.get_vector_count()}")
```

*Output*
```text
Vector count: 3
```

| Method | Returns | Raises |
|---|---|---|
| `save_index` | `True` | ZeusDB's error, such as `RuntimeError` for a path that holds a file |
| `load_index` | The loaded store | ZeusDB's error, such as `FileNotFoundError` for a path that does not exist |
| `from_persist_dir` | The loaded store | The errors of `load_index` |

[Persistence](../persistence.md) covers saves and loads, and the [Saved Index Reference](../saved_index_reference.md) describes the directory. [Upgrading](../upgrading.md#directories-saved-by-earlier-releases) covers a directory that an earlier release saved.

### Memory-Efficient Setup with Quantization

Product quantization compresses the stored vectors, so that a large index uses less memory. Training starts once the store holds `training_size` vectors.

```python
# Create quantized vector store for memory efficiency
quantization_config = {
    'type': 'pq',
    'training_size': 1000
}

quantized_store = ZeusDBVectorStore(
    dim=1536,
    distance="cosine",
    index_type="hnsw",
    quantization_config=quantization_config
)

# Check quantization status
print(f"Training progress: {quantized_store.get_training_progress():.1f}%")
print(f"Storage mode: {quantized_store.get_storage_mode()}")
```

*Output*
```text
Training progress: 0.0%
Storage mode: raw_collecting_for_training
```

After training, a search ranks by the compressed vectors, so its results can miss many of the nearest nodes. To find more of them, set the `storage_mode` that keeps the full-precision vectors, as [Product Quantization](../product_quantization.md#choose-a-storage-mode) describes.

### Delete Operations

Delete the nodes of a document, the nodes that match filters, or nodes by ID.

```python
from llama_index.core.vector_stores.types import MetadataFilter, MetadataFilters

# Create a fresh vector store for this example
delete_vs = ZeusDBVectorStore(dim=1536, distance="cosine")
delete_sc = StorageContext.from_defaults(vector_store=delete_vs)
delete_docs = [Document(text=f"Document {i}", metadata={"number": i}) for i in range(5)]
delete_index = VectorStoreIndex.from_documents(delete_docs, storage_context=delete_sc)
print(f"Before delete: {delete_vs.get_vector_count()} vectors")

# Delete a document's nodes
delete_index.delete_ref_doc(delete_docs[0].doc_id)
print(f"After deleting a document: {delete_vs.get_vector_count()} vectors")

# Delete the nodes that match filters
delete_vs.delete_nodes(filters=MetadataFilters(filters=[MetadataFilter(key="number", value=1)]))
print(f"After deleting by filter: {delete_vs.get_vector_count()} vectors")

# Delete nodes by ID
remaining = delete_vs.get_nodes()
delete_vs.delete_nodes(node_ids=[remaining[0].node_id])
print(f"After deleting by node ID: {delete_vs.get_vector_count()} vectors")
```

*Output*
```text
Before delete: 5 vectors
After deleting a document: 4 vectors
After deleting by filter: 3 vectors
After deleting by node ID: 2 vectors
```

With both `node_ids` and `filters`, `delete_nodes` deletes the listed nodes that match the filters.

## Async Support

Each method that adds, queries, gets, or deletes nodes has an async version. Use the async versions in a web server, an agent, or a notebook, where other tasks run while a call is in progress.

```python
import asyncio
from llama_index.core.schema import TextNode

async_store = ZeusDBVectorStore(dim=1536, distance="cosine")

async def async_operations():
    # Create nodes
    nodes = [
        TextNode(text=f"Document {i}", metadata={"number": i})
        for i in range(10)
    ]

    # Generate embeddings (required before adding)
    embed_model = Settings.embed_model
    for node in nodes:
        node.embedding = embed_model.get_text_embedding(node.text)

    # Add nodes asynchronously
    node_ids = await async_store.async_add(nodes)
    print(f"Added {len(node_ids)} nodes")

    # Query asynchronously
    query_embedding = embed_model.get_text_embedding("document")
    query_obj = VectorStoreQuery(
        query_embedding=query_embedding,
        similarity_top_k=3
    )

    results = await async_store.aquery(query_obj)
    print(f"Found {len(results.ids or [])} results")

    # Delete asynchronously
    await async_store.adelete_nodes(node_ids=node_ids[:2])
    print(f"Deleted 2 nodes, {async_store.get_vector_count()} remaining")

# Run async function
await async_operations()  # In Jupyter
# asyncio.run(async_operations())  # In regular Python scripts
```

*Output*
```text
Added 10 nodes
Found 3 results
Deleted 2 nodes, 8 remaining
```

| Async method | What it does |
|---|---|
| `async_add(nodes)` | Adds nodes |
| `aquery(query_obj)` | Queries the store |
| `aget_nodes(node_ids)` | Gets nodes by ID |
| `adelete(ref_doc_id)` | Deletes the nodes of a document |
| `adelete_nodes(node_ids)` | Deletes nodes by ID |
| `aclear()` | Deletes every node |

## Monitoring and Observability

### Performance Monitoring

Read the store's statistics, its settings, and its quantization status.

```python
# Get index statistics
stats = vector_store.get_zeusdb_stats()
print(f"Key stats: vectors={stats.get('total_vectors')}, space={stats.get('space')}")

# Get vector count
count = vector_store.get_vector_count()
print(f"Vector count: {count}")

# Get detailed index info
info = vector_store.info()
print(f"Index info: {info}")

# Check quantization status
if vector_store.is_quantized():
    progress = vector_store.get_training_progress()
    quant_info = vector_store.get_quantization_info()
    print(f"Quantization: {progress:.1f}% complete")
    print(f"Compression: {quant_info['compression_ratio']:.1f}x")
else:
    print("Index is not quantized")
```

*Output*
```text
Key stats: vectors=3, space=cosine
Vector count: 3
Index info: HNSWIndex(dim=1536, space=cosine, m=16, ef_construction=200, expected_size=10000, vectors=3, quantization=none)
Index is not quantized
```

### Logging

ZeusDB and the integration write structured log records. Set the level and the format with environment variables.

```bash
ZEUSDB_LOG_LEVEL=info ZEUSDB_LOG_FORMAT=json python your_app.py
```

At the `info` level, adding nodes writes a record with the message `add_vectors completed` and these fields.

| Field | Value |
|---|---|
| `operation` | `add_vectors` |
| `requested` | The number of nodes in the call |
| `duration_ms` | The time the call took, in milliseconds |

[Logging](../logging.md) covers the levels, the formats, and the defaults of each environment.

## Configuration Options

### Vector Store Parameters

Pass these parameters to `ZeusDBVectorStore`, which creates the index.

```python
configured_store = ZeusDBVectorStore(
    dim=1536,                    # Vector dimension (required)
    distance="cosine",           # Distance metric: cosine, dot, l2, l1
    index_type="hnsw",           # Index algorithm
    m=16,                        # HNSW connectivity
    ef_construction=200,         # Build-time search width
    expected_size=10000,         # Expected number of vectors
    quantization_config=None     # Optional quantization
)
```

[Create an Index](../usage/create.md) gives the range and the default of each parameter, where `distance` is `space`.

### Query Parameters

Pass these parameters to `query`, beside the query itself.

```python
results = vector_store.query(
    query_obj,
    mmr=False,                   # Enable MMR
    fetch_k=20,                  # MMR candidate pool size
    mmr_lambda=0.7,              # MMR diversity control
    ef_search=None,              # Runtime search width (auto if None)
    auto_fallback=True           # Retry with broader search if needed
)

print(f"Found {len(results.nodes)} nodes")
```

*Output*
```text
Found 2 nodes
```

## Error Handling

Errors from ZeusDB reach your code as exceptions. Adding nodes raises `ValueError`, before it stores any of them, for a metadata value of a type such as `date`. Convert the value to one of the types that the message lists.

```python
from datetime import date

node = TextNode(id_="notes", text="Release notes", metadata={"released": date(2025, 8, 22)})
node.embedding = Settings.embed_model.get_text_embedding(node.text)

try:
    vector_store.add([node])
except ValueError as e:
    print(e)
```

*Output*
```text
The metadata of node 0, id 'notes', holds a value of type datetime.date at key 'released'. A metadata value is None, a bool, an int, a float, a str, a list or a dict. This call stored no nodes.
```

## Requirements

`llama-index-vector-stores-zeusdb` declares the following, and these are the constraints an install resolves against.

- **Python**: `>=3.10`
- **ZeusDB**: `zeusdb>=0.3.0,<0.4.0`
- **LlamaIndex Core**: `llama-index-core>=0.14.6,<0.15`

## Installation from Source

```bash
git clone https://github.com/zeusdb/llama-index-vector-stores-zeusdb.git
cd llama-index-vector-stores-zeusdb
pip install -e .
```

## Compatibility

### Distance Metrics

The metric is the `distance` you pass to `ZeusDBVectorStore`. A closer match has a higher score.

| Metric | `distance` | Score |
|---|---|---|
| Cosine | `cosine`, the default | The cosine similarity |
| Dot product | `dot` | The inner product |
| Euclidean (L2) | `l2` or `euclidean` | 1 / (1 + distance) |
| Manhattan (L1) | `l1` or `manhattan` | 1 / (1 + distance) |

### Embedding Models

Set `Settings.embed_model` to any LlamaIndex embedding model, and set `dim` to the width of the vectors it returns.
