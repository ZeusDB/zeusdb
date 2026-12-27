# Useful Utilities

These calls read an index, change its records, and maintain its graph. The samples run in order, on one index.

```python
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=4)
index.add({
    "ids": ["doc_1", "doc_2", "doc_3", "doc_4", "doc_5"],
    "embeddings": [
        [0.1, 0.9, 0.1, 0.1],
        [0.3, 0.7, 0.2, 0.1],
        [0.9, 0.1, 0.1, 0.2],
        [0.8, 0.2, 0.1, 0.1],
        [0.1, 0.8, 0.2, 0.1],
    ],
    "metadatas": [
        {"author": "Alice"},
        {"author": "Bob"},
        {"author": "Alice"},
        {"author": "Bob"},
        {"author": "Alice"},
    ],
})
print(index.info())
```

*Output*
```text
HNSWIndex(dim=4, space=cosine, m=16, ef_construction=200, expected_size=10000, vectors=5, quantization=none)
```

## Read records by ID

`get_records()` takes one ID or a list of IDs, and returns a `dict` for each record that the index holds. Pass `strict=True` to get a `KeyError` that names the missing IDs, up to ten of them.

```python
print(index.get_records(["doc_2", "doc_9"], return_vector=False))

try:
    index.get_records(["doc_2", "doc_9"], strict=True)
except KeyError as error:
    print(type(error).__name__)
```

*Output*
```text
[{'id': 'doc_2', 'metadata': {'author': 'Bob'}}]
KeyError
```

Without `return_vector=False`, each `dict` also has the stored `vector`, which [Scores](index.md#scores) describes.

## List records

`list()` returns the ID and the metadata of each record, in the order in which you added them. To read the next page, pass the last ID of a page as `after`.

```python
page = index.list(number=2)
while page:
    print([record_id for record_id, metadata in page])
    page = index.list(number=2, after=page[-1][0])
```

*Output*
```text
['doc_1', 'doc_2']
['doc_3', 'doc_4']
['doc_5']
```

| Argument | Default | Meaning |
|---|---|---|
| `number` | `10` | The most records to return |
| `after` | `None` | The ID that the page starts after. Pass one that the index still holds, since `list()` raises `KeyError` for any other. Read every page before you replace records with `add()`, since a replaced record moves to the end of the list. |
| `offset` | `0` | The number of records to skip. Use `after` where you remove records between two pages, since each removal moves the later records forward. |

## Count records

`len()` counts every record, `count()` counts the records that a [filter](metadata_filtering.md) matches, and `in` tests for one ID.

```python
print(len(index), index.count({"author": "Alice"}), "doc_1" in index)
```

*Output*
```text
5 3 True
```

## Change the metadata of a record

`update_metadata()` replaces the whole metadata of a record, and keeps its vector. To change one key, pass the other keys again beside it.

```python
print(index.update_metadata("doc_2", {"author": "Bob", "status": "reviewed"}))
print(index.get_records("doc_2", return_vector=False))
```

*Output*
```text
True
[{'id': 'doc_2', 'metadata': {'author': 'Bob', 'status': 'reviewed'}}]
```

The call returns `False` for an ID that the index does not hold.

## Remove records

Call `delete()` to remove records by ID or by filter.

```python
print(index.delete(ids=["doc_3", "doc_9"]))
print(index.delete(where={"author": "Bob"}))
print(len(index))
```

*Output*
```text
1
2
2
```

| Call | It removes | It returns |
|---|---|---|
| `delete(ids=...)` or `delete(where=...)` | The records of one ID or a list of IDs, or the records that a filter matches | The number of records removed |
| `remove_point(id)` | One record | `True`, or `False` for an ID that the index does not hold |
| `remove_points(ids)` | The records of a list of IDs | The IDs that the index does not hold |
| `remove_where(filter)` | The records that a filter matches | The number of records removed |
| `clear()` | Every record. The index keeps its settings, its own metadata, and its training. | The number of records removed |

`delete()` raises `ValueError` for an empty filter, so call `clear()` to remove every record.

## Reclaim memory

A removed or replaced record leaves a node in the graph, and `compact()` builds the graph again without those nodes. It returns their number.

```python
print(index.get_stats()["stranded_graph_nodes"])
print(index.compact())
print(index.get_stats()["stranded_graph_nodes"])
```

*Output*
```text
3
3
0
```

| Call | When to call it |
|---|---|
| `compact()` | After many removals or replacements, with memory free for a second graph, since it builds the new one before it drops the old one |
| `shrink_to_fit()` | After the last `add()`, to release the memory that the index reserves for more records. It returns the number of bytes. |

## Rebuild an index with other settings

`rebuild()` builds the graph again with another `m`, `ef_construction`, or `expected_size`, and keeps every record. For an index that outgrew its `expected_size`, pass a new `m` as well, since a new `expected_size` leaves `m` as it is.

```python
print(index.rebuild(m=32, expected_size=50000))
print(index.m, index.expected_size)
```

*Output*
```text
2
32 50000
```

`rebuild()` returns the number of records, and needs memory for a second graph, as `compact()` does.

## Describe an index with metadata of its own

`add_metadata()` stores facts about the index itself, as a `dict` of `str` keys and values, and `save()` writes them with the index.

```python
index.add_metadata({"embedding_model": "example-model", "owner": "search team"})
print(index.get_metadata("embedding_model"))
print(index.get_all_metadata())
```

*Output*
```text
example-model
{'embedding_model': 'example-model', 'owner': 'search team'}
```

## Follow the training of a quantized index

These calls describe an index with a `quantization_config`.

| Call | It returns |
|---|---|
| `has_quantization()` | `True` where the index has a `quantization_config` |
| `is_quantized()` | `True` after training |
| `training_vectors_needed()` | The number of records to add before the index trains |
| `get_training_progress()` | The records collected toward training, as a percentage |
| `get_storage_mode()` | `raw_collecting_for_training` before training, and `quantized_active` after it. While `add()` trains the index, another thread reads `raw_ready_for_training`, then `raw_trained_not_rebuilt`. An index without quantization returns `raw_only`. |
| `get_quantization_info()` | A `dict` of the quantization, with the keys `type`, `training_size`, `is_trained`, `compression_ratio`, and `memory_mb` for both types. An index without quantization returns `None`. |

## Statistics

`get_stats()` returns a `dict` that describes the index. Each value is a string.

| Key | Value |
|---|---|
| `dimension`, `space`, `m`, `ef_construction`, `expected_size`, and `index_type` | The settings of the index |
| `total_vectors` | The number of records |
| `graph_nodes` and `stranded_graph_nodes` | The nodes of the graph, and the ones that removed and replaced records left |
| `raw_vectors_stored` and `quantized_codes_stored` | The number of records held as full-precision vectors, and as codes |
| `quantization_type` | `none`, `pq`, or `int8` |
| `storage_mode` | The `storage_mode` of the `quantization_config`, or `raw_only` |
| `storage_mode_description` | What `get_storage_mode()` returns |
| `thread_safety` | The locks that the index uses |
| `graph_memory_mb` | The memory of the graph, with the codes that it scores |
| `raw_vectors_memory_mb` | The memory of the full-precision vectors |
| `index_bookkeeping_memory_mb` | The memory of the IDs, the metadata, and the columns of `indexed_fields` |
| `total_memory_mb` | The memory of the whole index, in megabytes, as every key that ends in `_mb` |
| `reserved_memory_mb` | The part of `total_memory_mb` that the index reserves for more records |

An index adds keys for its [quantization](product_quantization.md#statistics), its [sparse space](sparse_and_hybrid_search.md#statistics), and its [journal](journaling.md#statistics). The memory figures count what the index asks of the system, so measure the memory of your own process to choose a machine.

## Search from several threads

Several threads can search one index at once, while another thread changes it. `benchmark_concurrent_reads()` compares searches in one thread with searches in several, on your own index.

```python
result = index.benchmark_concurrent_reads(query_count=100, max_threads=4)
print(sorted(result))
```

*Output*
```text
['parallel_qps', 'parallel_time', 'sequential_qps', 'sequential_time', 'speedup', 'threads_used']
```

The times are in seconds, and `qps` stands for queries per second.
