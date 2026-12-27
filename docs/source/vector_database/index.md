# ZeusDB Vector Database

ZeusDB Vector Database holds vectors with their metadata in an index, and finds the records nearest to a query. An index is a Hierarchical Navigable Small World (HNSW) graph, which finds near records by comparing the query with a part of them.

## Features

ZeusDB Vector Database gives you these features.

- Vector search through an HNSW graph, under four distance metrics
- Text search, ranked by BM25, with a built-in tokenizer or your own
- Hybrid search, which fuses the results of vector and text search into one ranking
- Metadata filters, with comparison, list, text, and Boolean operators
- Product quantization and scalar quantization, which turn each vector into a smaller code
- Input from Python lists or NumPy arrays, one record or a batch at a time
- Saved indexes that load with the same results
- A journal that replays the changes made after the last save
- Logs in readable text or JSON, to the console or to a file
- An engine in Rust that runs inside your Python process, and searches from several threads at once

## Supported Distance Metrics

The `space` argument of `create()` sets the metric of an index, in upper or lower case.

| `space` | Distance | Quantization that it works with |
|---|---|---|
| `"cosine"`, the default | 1 minus the cosine similarity | [Product](product_quantization.md) and [scalar](scalar_quantization.md) |
| `"l2"` | The Euclidean distance | Product and scalar |
| `"l1"` | The Manhattan distance | Scalar |
| `"dot"` | 1 minus the inner product | Scalar |

### When to use `dot`

Use `dot` where the length of a vector counts toward the ranking, as it does for many recommenders. Use `cosine` where only the direction counts.

```python
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=4, space="dot")
index.add([
    {"id": "long", "values": [3.0, 0.0, 0.0, 0.0]},
    {"id": "short", "values": [1.0, 0.0, 0.0, 0.0]},
])

for hit in index.search([1.0, 0.0, 0.0, 0.0], top_k=2):
    print(hit["id"], hit["score"])
```

*Output*
```text
long -2.0
short 0.0
```

Under `dot`, a score below 0 means an inner product above 1, and `1 - score` gives the inner product back.

## Scores

The score of a `search()` hit is a distance, so a lower score is a better match. The metric sets the score of a vector identical to the query, and the form in which the index stores a vector.

| `space` | Score of a vector identical to the query | The index stores |
|---|---|---|
| `"cosine"` | 0.0, within floating-point rounding, or 1.0 for a vector of zeros | The vector at unit length |
| `"l2"` and `"l1"` | 0.0 | The vector that you gave, in `float32` |
| `"dot"` | 1 minus its squared length | The vector that you gave, in `float32` |

A quantized index can score and return decoded vectors, as [Product Quantization](product_quantization.md#choose-a-storage-mode) and [Scalar Quantization](scalar_quantization.md#create-a-scalar-quantized-index) describe.

```{toctree}
:maxdepth: 2
:hidden:
:caption: Get started

getting_started
usage/index
```

```{toctree}
:maxdepth: 2
:hidden:
:caption: Search

sparse_and_hybrid_search
metadata_filtering
```

```{toctree}
:maxdepth: 2
:hidden:
:caption: Storage

product_quantization
scalar_quantization
persistence
journaling
saved_index_reference
```

```{toctree}
:maxdepth: 2
:hidden:
:caption: Operations

utilities
logging
```

```{toctree}
:maxdepth: 2
:hidden:
:caption: Resources

upgrading
integrations/index
```
