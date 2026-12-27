# Getting Started

In this tutorial, you install ZeusDB, add five records to an index, and find the two records nearest to a query.

## Install ZeusDB

Install the `zeusdb` package with pip.

```bash
pip install zeusdb
```

## Create an index

Create an index for vectors of 8 values.

```python
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=8)
print(index.info())
```

*Output*
```text
HNSWIndex(dim=8, space=cosine, m=16, ef_construction=200, expected_size=10000, vectors=0, quantization=none)
```

## Add records

Give each record an ID, the values of its vector, and its metadata.

```python
result = index.add([
    {"id": "doc_001", "values": [0.1, 0.2, 0.3, 0.1, 0.4, 0.2, 0.6, 0.7], "metadata": {"author": "Alice"}},
    {"id": "doc_002", "values": [0.9, 0.1, 0.4, 0.2, 0.8, 0.5, 0.3, 0.9], "metadata": {"author": "Bob"}},
    {"id": "doc_003", "values": [0.11, 0.21, 0.31, 0.15, 0.41, 0.22, 0.61, 0.72], "metadata": {"author": "Alice"}},
    {"id": "doc_004", "values": [0.85, 0.15, 0.42, 0.27, 0.83, 0.52, 0.33, 0.95], "metadata": {"author": "Bob"}},
    {"id": "doc_005", "values": [0.12, 0.22, 0.33, 0.13, 0.45, 0.23, 0.65, 0.71], "metadata": {"author": "Alice"}},
])
print(result.summary())
```

*Output*
```text
5 inserted, 0 errors
```

## Search the index

Search for the two records nearest to a query vector.

```python
query = [0.1, 0.2, 0.3, 0.1, 0.4, 0.2, 0.6, 0.7]

for hit in index.search(query, top_k=2):
    print(hit["id"], round(hit["score"], 6), hit["metadata"])
```

*Output*
```text
doc_001 0.0 {'author': 'Alice'}
doc_003 0.000988 {'author': 'Alice'}
```

A score is a distance, so the first hit is the nearest. The vector of `doc_001` is the query itself, at a distance of 0.

## Next steps

Read one of these pages next.

| To | Read |
|---|---|
| Choose the settings of an index | [Create an Index](usage/create.md) |
| Limit a search to some of the records | [Metadata Filtering](metadata_filtering.md) |
| Search text | [Sparse and Hybrid Search](sparse_and_hybrid_search.md) |
| Keep the index on disk | [Persistence](persistence.md) |
