# Scalar Quantization

Scalar quantization stores each value of a vector as one signed byte, in place of a four-byte float. The index fits one scale for each dimension from your records, and multiplies a byte by its scale to decode it. Scalar quantization works under every metric (`cosine`, `l2`, `l1`, and `dot`), and [Choose a type of quantization](product_quantization.md#choose-a-type-of-quantization) compares it with product quantization.

## Create a scalar quantized index

Pass `{"type": "int8"}` to [`create()`](usage/create.md) as the `quantization_config`, with a `training_size`. The [`add()`](usage/add.md) call that brings the index to `training_size` records trains it. Training fits the scales, and converts every vector in the index.

```python
import numpy as np
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create(
    "hnsw",
    dim=384,
    space="cosine",
    expected_size=2000,
    quantization_config={"type": "int8", "training_size": 1000},
)

rng = np.random.default_rng(0)
vectors = rng.random((2000, 384), dtype=np.float32)
ids = [f"doc_{i}" for i in range(2000)]

index.add({"ids": ids[:999], "embeddings": vectors[:999]})
print(index.get_storage_mode())

index.add({"ids": ids[999:], "embeddings": vectors[999:]})
print(index.get_storage_mode())
print(index.info())
```

*Output*
```text
raw_collecting_for_training
quantized_active
HNSWIndex(dim=384, space=cosine, m=16, ef_construction=200, expected_size=2000, vectors=2000, quantization=int8(scale=per_dimension, trained, active, compression=4.0x))
```

Training changes what the index holds, and what a search scores.

| Storage mode | The index holds | A search scores |
|---|---|---|
| `raw_collecting_for_training` | Full-precision vectors | The full-precision vectors |
| `quantized_active` | One byte for each value | The decoded vectors |

After training, [`get_records()`](utilities.md#read-records-by-id) and [`search(return_vector=True)`](usage/search.md) return the decoded vectors.

## Configuration

`quantization_config` takes these keys for scalar quantization.

| Key | Type | Default | Meaning |
|---|---|---|---|
| `type` | `str` | Required | `"int8"` selects scalar quantization. |
| `training_size` | `int` | `10000` | The number of records that train the index, at least 1,000. |
| `scale` | `str` | `"per_dimension"` | `"per_dimension"` fits one scale for each dimension. |
| `storage_mode` | `str` | `"quantized_only"` | `"quantized_only"` replaces each vector with its bytes when the index trains. |

Set `expected_size` to at least `training_size`, since `create()` gives a `UserWarning` for a smaller one. When you change a product quantization configuration to `"int8"`, remove `subvectors`, `bits`, and a `storage_mode` of `"quantized_with_raw"`, for which `create()` raises `ValueError`.

## Memory

The metric and `dim` set the size of a stored vector. `info()` prints the compression of the stored vectors, against four bytes for each value.

| Metric | Bytes for each vector | Compression |
|---|---|---|
| `l2`, `l1`, and `dot` | `dim` | 4.0x |
| `cosine` | `dim + 4` | 3.2x at `dim=16`, 3.9x at `dim=128`, and 4.0x at `dim=384` |

## How the index stores a value

The first `training_size` records set the range of each dimension, which is the largest magnitude that they hold there. The index divides the range into 127 steps on each side of zero, and stores a value as the nearest step. A value inside the range decodes to within half a step of the original. Under `cosine`, all of this applies to the vector at unit length, and the index then brings the decoded vector back to that length.

Where all of those records hold 0 in a dimension, its step is 1.0, so the index stores a later value there as the nearest whole number. Train on records that use every dimension.

The ranges stay fixed after training, through `add()`, `rebuild()`, `clear()`, `save()`, and `load()`. To fit new ones, create a new index and add the records to it.

## Values outside the training range

The index takes a value past the range of its dimension, and stores it at the edge of that range. `quantization_saturated_values` in `get_stats()` counts each one.

```python
index = vdb.create(
    "hnsw",
    dim=4,
    space="l2",
    expected_size=2000,
    quantization_config={"type": "int8", "training_size": 1000},
)

# Train on 1,000 vectors whose values run from -1 to 1.
index.add({"embeddings": np.linspace([-1] * 4, [1] * 4, 1000, dtype=np.float32)})
index.add({"id": "outlier", "values": [0.1, 0.2, 0.3, 4.0]})

print([round(value, 3) for value in index.get_records("outlier")[0]["vector"]])
print(index.get_stats()["quantization_saturated_values"])
```

*Output*
```text
[0.102, 0.197, 0.299, 1.0]
1
```

A count that climbs as you add records means that they reach past the training range. Create a new index with a larger `training_size`, or add the records with the widest range first.

## Statistics

These keys of [`get_stats()`](utilities.md#statistics) describe a scalar quantized index, beside the [keys that both types of quantization share](product_quantization.md#statistics). Each value is a string.

| Key | Value |
|---|---|
| `quantization_type` | `int8` |
| `quantization_scale` | `per_dimension` |
| `quantization_saturated_values` | The count of values past a range, each stored at its edge. `clear()` sets it to 0. |
| `scale_memory_mb` | The memory that the scales take, in megabytes |
