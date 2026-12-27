# Similarity Search

`search()` finds the records nearest to a query vector, and returns them as a list of hits, nearest first.

```python
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=8)
index.add([
    {"id": "doc_001", "values": [0.1, 0.2, 0.3, 0.1, 0.4, 0.2, 0.6, 0.7], "metadata": {"author": "Alice"}},
    {"id": "doc_002", "values": [0.9, 0.1, 0.4, 0.2, 0.8, 0.5, 0.3, 0.9], "metadata": {"author": "Bob"}},
    {"id": "doc_003", "values": [0.11, 0.21, 0.31, 0.15, 0.41, 0.22, 0.61, 0.72], "metadata": {"author": "Alice"}},
    {"id": "doc_004", "values": [0.85, 0.15, 0.42, 0.27, 0.83, 0.52, 0.33, 0.95], "metadata": {"author": "Bob"}},
    {"id": "doc_005", "values": [0.12, 0.22, 0.33, 0.13, 0.45, 0.23, 0.65, 0.71], "metadata": {"author": "Alice"}},
])

query = [0.1, 0.2, 0.3, 0.1, 0.4, 0.2, 0.6, 0.7]
for hit in index.search(query, top_k=2):
    print(hit["id"], round(hit["score"], 6), hit["metadata"])
```

*Output*
```text
doc_001 0.0 {'author': 'Alice'}
doc_003 0.000988 {'author': 'Alice'}
```

| Key of a hit | Value |
|---|---|
| `id` | The record ID |
| `score` | The distance from the query, as [Scores](../index.md#scores) describes |
| `metadata` | The metadata of the record |
| `vector` | The [stored vector](../index.md#scores), as a list of floats, where you pass `return_vector=True` |

## Search some of the records

Pass a `filter`, and the search ranks the records whose metadata matches it. Where fewer than `top_k` records match, the search returns fewer hits.

```python
for hit in index.search(query, filter={"author": "Bob"}, top_k=5):
    print(hit["id"], round(hit["score"], 6), hit["metadata"])
```

*Output*
```text
doc_004 0.169258 {'author': 'Bob'}
doc_002 0.194032 {'author': 'Bob'}
```

[Metadata Filtering](../metadata_filtering.md) lists the operators, and shows how to declare the fields you filter on.

## Search with several queries

Pass a list of vectors, or a two-dimensional array, to search with several queries in one call. The result is one list of hits for each query, in the order of the queries.

```python
import numpy as np

queries = np.array([
    [0.1, 0.2, 0.3, 0.1, 0.4, 0.2, 0.6, 0.7],
    [0.9, 0.1, 0.4, 0.2, 0.8, 0.5, 0.3, 0.9],
], dtype=np.float32)

for hits in index.search(queries, top_k=2):
    print([hit["id"] for hit in hits])
```

*Output*
```text
['doc_001', 'doc_003']
['doc_002', 'doc_004']
```

## Arguments of search()

`search()` takes these arguments. A higher `ef_search` finds more of the nearest records, and takes more time.

| Argument | Default | Meaning |
|---|---|---|
| `vector` | Required | One query, as a list or a one-dimensional array, or several queries |
| `filter` | `None` | A [metadata filter](../metadata_filtering.md), which applies to every query |
| `top_k` | `10` | The number of hits for each query, from 0 to 65,536 |
| `ef_search` | Twice `top_k`, and at least 100 under `cosine` and `dot`, or 150 under `l2` and `l1` | The number of candidates that a search explores in the graph, from 0 to 131,072. A value below `top_k` counts as `top_k`. |
| `return_vector` | `False` | `True` adds the stored vector to each hit |
| `rerank` | `None` | The depth of a [rerank](../product_quantization.md#rerank-a-search) in a product quantized index, as a multiple of `top_k` |

To search text, or text and vectors together, call [`query()`](../sparse_and_hybrid_search.md).

## Errors from search()

`search()` raises these errors.

| What you pass | The error | What to do |
|---|---|---|
| A query of another width, or an empty one | `ValueError` | Embed the query with the model that the index is for. |
| A query with a value that is NaN or infinite, or with a Euclidean norm above 2^62 under `l2`, `l1`, or `dot` | `ValueError` | Correct the query, and scale it as you scale your records. |
| An array of a dtype other than integer or floating | `TypeError` | Convert it with `astype("float32")`. |
| A `top_k` or an `ef_search` outside its range | `ValueError` | Use a value in the range of the table above. |
