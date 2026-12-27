# Create an Index

`create()` makes an empty index for vectors of one width, its `dim`. Take the width from your embedding model, or from `len()` of one embedding.

```python
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=768)
print(index.info())
```

*Output*
```text
HNSWIndex(dim=768, space=cosine, m=16, ef_construction=200, expected_size=10000, vectors=0, quantization=none)
```

## Choose the settings

Set `expected_size` to the number of records that you plan to add. It also decides the default [`m`](#arguments-of-create).

```python
index = vdb.create("hnsw", dim=768, expected_size=100000)
print(index.expected_size, index.m)
```

*Output*
```text
100000 32
```

| To | Change | What it costs |
|---|---|---|
| Find more of the nearest records | A higher `m` | Memory and build time |
| Build the index faster | A lower `ef_construction`, above twice `m` | Searches find fewer of the nearest records. |

Before you raise `m`, raise the [`ef_search`](search.md#arguments-of-search) of a search, which leaves the index as it is. Where an index outgrows its `expected_size`, and the next table gives a higher `m` for its number of records, [rebuild it](../utilities.md#rebuild-an-index-with-other-settings) with that `m`.

## Arguments of create()

`create()` takes these arguments. `dim`, `space`, `m`, `ef_construction`, `expected_size`, and `indexed_fields` are also read-only properties of the index.

| Argument | Type | Default | Meaning |
|---|---|---|---|
| `index_type` | `str` | `"hnsw"` | The type of the index, which is `"hnsw"` |
| `dim` | `int` | Required | The number of values in each vector, from 1 to 65,536 |
| `space` | `str` | `"cosine"` | The [distance metric](../index.md#supported-distance-metrics) |
| `m` | `int` | 16 for an `expected_size` up to 25,000, and 32 above | Sets how many links each record keeps in the graph, from 2 to 256 |
| `ef_construction` | `int` | `200` | The number of candidates that the index weighs to link a new record, from 1 to 4,096 |
| `expected_size` | `int` | `10000` | The number of records that you plan to add, from 1 to 100,000,000 |
| `quantization_config` | `dict` | `None` | The settings of [product quantization](../product_quantization.md#configuration) or [scalar quantization](../scalar_quantization.md#configuration) |
| `indexed_fields` | `list[str]` | `None` | The metadata fields that [filters read from columns](../metadata_filtering.md#declaring-the-fields-you-filter-on) |
| `sparse` | `dict` | `None` | The settings of a [sparse space](../sparse_and_hybrid_search.md#declare-a-sparse-space), for text or sparse vectors |

## Errors and warnings from create()

`create()` checks its arguments before it makes the index.

| What you pass | What `create()` does | What to do |
|---|---|---|
| No `dim` | It raises `TypeError`. | Pass the width of your vectors. |
| An argument of another type, or of another name | It raises `TypeError`. | Use the names and types of the table above. |
| A number outside its range, or another metric | It raises `ValueError`. | Use a value that the table above gives. |
| An unknown key in `quantization_config` or `sparse`, or a wrong value in `quantization_config` | It raises `ValueError`. | Use the keys and values that the page of the setting lists. |
| `"l1"` or `"dot"` with a product quantization config | It raises `ValueError`. | [Choose a type of quantization](../product_quantization.md#choose-a-type-of-quantization) that works with the metric. |
| An `ef_construction` at or below twice `m` | It makes the index, and gives a `UserWarning`. | Raise `ef_construction` above twice `m`. |

A `quantization_config` has [warnings of its own](../product_quantization.md#warnings-from-create).
