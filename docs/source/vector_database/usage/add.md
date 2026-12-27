# Add Data

`add()` stores records in an index. A record holds a vector, with an ID and metadata.

```python
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=4)

result = index.add({
    "id": "doc_1",
    "values": [0.1, 0.2, 0.3, 0.4],
    "metadata": {"lang": "en"},
})
print(result.summary())
```

*Output*
```text
1 inserted, 0 errors
```

## Add several records at once

Pass a list of records, or a batch, which is a `dict` of parallel lists. The vectors of a batch can be a NumPy array.

```python
import numpy as np

index.add([
    {"id": "doc_2", "values": [0.5, 0.6, 0.7, 0.8], "metadata": {"lang": "de"}},
    {"id": "doc_3", "values": [0.9, 0.1, 0.4, 0.2], "metadata": {"lang": "fr"}},
])

result = index.add({
    "ids": ["doc_4", "doc_5"],
    "embeddings": np.array([[0.2, 0.2, 0.3, 0.1], [0.8, 0.5, 0.3, 0.9]], dtype=np.float32),
    "metadatas": [{"lang": "en"}, None],
})
print(result)
print(len(index))
```

*Output*
```text
AddResult(inserted=2, errors=0, shape=(2, 4))
5
```

| Form | Vectors | IDs | Metadata |
|---|---|---|---|
| A record, as a `dict`, or a list of records | `values` or `vector`, a list or a one-dimensional array | `id`, a `str` | `metadata`, a `dict` |
| A batch, as a `dict` | `embeddings` or `vectors`, a list of vectors or a two-dimensional array of `float32` or `float64` | `ids`, a list | `metadatas`, a list with one `dict` or `None` for each record |
| A two-dimensional array of `float32` or `float64` | One in each row | Generated for each row | Empty for each row |

The index generates an ID, such as `vec_1`, for a record without one. [Supported Types](../metadata_filtering.md#supported-types) lists the values that metadata holds, and [Add text and sparse vectors](../sparse_and_hybrid_search.md#add-text-and-sparse-vectors) lists the keys of a sparse space.

## Check the result

`add()` stores each valid record, and puts a message for each of the others in `errors`. Check `is_success()` after every call, so that you can correct those records and add them again.

```python
result = index.add({
    "ids": ["doc_6", "doc_7"],
    "embeddings": [[0.1, 0.1, 0.1, 0.1], [0.1, 0.2]],
})
print(result.is_success(), result.ids)
print(result.errors)
```

*Output*
```text
False ['doc_6']
['Vector doc_7: Vector dimension mismatch: expected 4, got 2']
```

| Attribute or method | Value |
|---|---|
| `is_success()` | `True` where the call stored every record |
| `ids` | The ID of each stored record, in order, with the IDs that the index generated |
| `errors` | One message for each refused record, with its ID where it has one |
| `total_inserted` and `total_errors` | The two counts |
| `summary()` | The two counts, as one line |
| `vector_shape` | The number of records in the call, and `dim`, as a tuple |

## Replace a record

For an ID that the index holds, `add()` replaces the whole record, metadata included. Pass `overwrite=False` to keep the record that the index holds, and to have `errors` name the ID.

```python
index.add({"id": "doc_1", "values": [0.3, 0.4, 0.5, 0.6], "metadata": {"year": 2026}})
print(index.get_records("doc_1", return_vector=False))

result = index.add({"id": "doc_1", "values": [0.5, 0.6, 0.7, 0.8]}, overwrite=False)
print(result.errors)
```

*Output*
```text
[{'id': 'doc_1', 'metadata': {'year': 2026}}]
["Vector doc_1: ValueError: Vector with ID 'doc_1' already exists"]
```

To change the metadata and keep the vector, call [`update_metadata()`](../utilities.md#change-the-metadata-of-a-record). The graph holds a replaced record in memory until you [reclaim it](../utilities.md#reclaim-memory).

## Errors from add()

`add()` names a record in `errors`, and stores the others, for each of these.

| What the record holds | What to do |
|---|---|
| A vector of another width | Embed the record with the model that the index is for. |
| A value that is NaN, infinite, or past the range of a `float32` | Correct the vector. |
| A vector whose Euclidean norm is above 2^62, under `l2`, `l1`, or `dot` | Scale your vectors down. |
| An ID of another type than `str` | Convert it with `str()`. |
| Metadata of a type outside [Supported Types](../metadata_filtering.md#supported-types) | Convert the value, as that section shows. |
| An ID that the same call gives twice, which stores the first of the two records | Give each ID once in a call. |

`add()` raises an error, and stores nothing, for each of these.

| What you pass | The error | What to do |
|---|---|---|
| Parallel lists of different lengths | `ValueError` | Pass one entry for each vector, with `None` where a record has no metadata. |
| `ids` or `metadatas` as a tuple or an array | `TypeError` | Pass a list, such as `ids.tolist()`. |
| A batch whose array of vectors has another dtype | `TypeError` | Convert it with `astype("float32")`. |
| An array whose rows have another width | `ValueError` | Embed the records with the model that the index is for. |
