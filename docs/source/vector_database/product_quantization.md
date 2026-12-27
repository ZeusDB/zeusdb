# Product Quantization

Product quantization stores each vector as a short code, with one byte for each group of its values.

## Choose a type of quantization

ZeusDB has two types of quantization. Both train on your first records, and turn each vector into a code of fewer bytes. Recall is the share of the true nearest records that a search finds.

| | Product quantization | [Scalar quantization](scalar_quantization.md) |
|---|---|---|
| `type` | `"pq"` | `"int8"` |
| Metrics | `cosine` and `l2` | `cosine`, `l2`, `l1`, and `dot` |
| The code of a vector of 6,144 bytes, at `dim=1536` | 48 bytes at the default settings | 1,536 bytes, and 4 more under `cosine` |
| Recall | Follows the storage mode and the rerank | Close to that of full-precision vectors |
| Choose it for | The smallest vectors | High recall, or the metrics `l1` and `dot` |

## Create a product quantized index

Pass `{"type": "pq"}` to `create()` as the `quantization_config`, with a `training_size`. The `add()` call that brings the index to `training_size` records trains it, and takes longer than the calls around it. Training fits a codebook to your records, and encodes every vector in the index.

```python
import numpy as np
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create(
    "hnsw",
    dim=1536,
    expected_size=2000,
    quantization_config={"type": "pq", "training_size": 1000},
)

rng = np.random.default_rng(0)
vectors = rng.random((2000, 1536), dtype=np.float32)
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
HNSWIndex(dim=1536, space=cosine, m=16, ef_construction=200, expected_size=2000, vectors=2000, quantization=pq(subvectors=48, bits=8, trained, active, compression=128.0x))
```

## Choose a storage mode

The key `storage_mode` sets what the index holds after training.

| | `"quantized_only"`, the default | `"quantized_with_raw"` |
|---|---|---|
| The index holds | The code of each record | The code and the full-precision vector of each record |
| A search scores | The decoded vectors | The full-precision vectors, after a [rerank](#rerank-a-search) |
| `get_records()` returns | The decoded vector, an approximation of the one that you gave. Keep your own copy of each vector that you need at full precision. | The full-precision vector |
| Memory | Less than without quantization, where `dim` is large and the index holds enough records to repay its codebook | More than without quantization, at every size |
| Recall | Much lower than that of full-precision vectors, at the default settings | Grows with the number of candidates that the rerank fetches |
| Search time | Shorter than without quantization, where `dim` is large | Grows with that number |

`total_memory_mb` in `get_stats()` gives the memory that your own index takes. Measure recall on your own data before you choose a mode.

## Rerank a search

A search of a `quantized_with_raw` index fetches candidates by their codes, and then ranks them by their full-precision vectors. The `rerank` argument of `search()` sets how many it fetches.

```python
index = vdb.create(
    "hnsw",
    dim=64,
    space="l2",
    expected_size=2000,
    quantization_config={
        "type": "pq",
        "training_size": 1000,
        "storage_mode": "quantized_with_raw",
    },
)
vectors = rng.random((2000, 64), dtype=np.float32)
index.add({"ids": ids, "embeddings": vectors})

# The record doc_0 holds vectors[0], so its distance to the query is 0.
hit = index.search(vectors[0], top_k=1, rerank=50)[0]
print(hit["id"], hit["score"])

# With rerank=0, the score is the distance to a decoded vector.
print(index.search(vectors[0], top_k=1, rerank=0)[0]["score"] > 0.1)
```

*Output*
```text
doc_0 0.0
True
```

| `rerank` | The search fetches | The score is the distance to |
|---|---|---|
| `None`, the default | The [default fetch](#the-default-rerank-fetch) | The full-precision vector |
| `N`, from 1 up | `top_k × N` candidates | The full-precision vector |
| `0` | `top_k` candidates | The decoded vector |

A reranked search explores the larger of its fetch and `ef_search`, so change `rerank` to trade recall for time.

## The default rerank fetch

Training measures the number of candidates that a search fetches to reach a recall of 0.99 on the training records. The default fetch follows from that number, and grows with the number of records and with `top_k`. At `top_k=10`, it is at least 250 candidates, or every record of a smaller index, and at most the ceiling in this table.

| Records in the index | Ceiling at `top_k=10` |
|---|---|
| Up to 6,000 | A quarter of the records, or 250 candidates where that is more |
| 6,000 to 15,000 | 1,500 candidates |
| 15,000 to 250,000 | A tenth of the records |
| More than 250,000 | 25,000 candidates |

Where `rerank_fetch_capped` in `get_stats()` is `true`, the ceiling holds the fetch below what the measurement asks for, and a deeper fetch finds more of the nearest records. Pass a `rerank` whose `top_k × N` is above the `fetch` that [`explain()`](sparse_and_hybrid_search.md#inspect-a-query-with-explain) gives for your `top_k`.

## Configuration

`quantization_config` takes these keys for product quantization.

| Key | Type | Default | Meaning |
|---|---|---|---|
| `type` | `str` | Required | `"pq"` selects product quantization. |
| `subvectors` | `int` | From `dim`, as below | The number of groups that a vector splits into, and of bytes in a code. It divides `dim`. |
| `bits` | `int` | `8` | From 1 to 8. The codebook holds 2^`bits` patterns for each group. |
| `training_size` | `int` | `10000` | The number of records that train the index, at least 1,000. |
| `storage_mode` | `str` | `"quantized_only"` | `"quantized_only"` or `"quantized_with_raw"`. |

For a `dim` that has a divisor from 8 to 192, the default `subvectors` is the one closest to `dim / 32`, rounded to a whole number.

| `dim` | Default `subvectors` | Compression |
|---|---|---|
| 64 | 8 | 32.0x |
| 128 | 8 | 64.0x |
| 256 | 8 | 128.0x |
| 384 | 12 | 128.0x |
| 768 | 24 | 128.0x |
| 1536 | 48 | 128.0x |
| 3072 | 96 | 128.0x |

More subvectors give a higher recall, and take more memory and build time. When you change a scalar quantization configuration to `"pq"`, remove `scale`, for which `create()` raises `ValueError`.

## Warnings from create()

`create()` gives a `UserWarning` for these settings.

| Setting | What to do |
|---|---|
| An `expected_size` below `training_size` | Lower `training_size` to a number that the index reaches, or raise `expected_size` if your estimate was low. |
| An `expected_size` too small for `quantized_only` to save memory | Create the index without quantization, or raise `expected_size` if your estimate was low. |
| `quantized_with_raw` | Keep it to rerank, or choose `quantized_only` for less memory. |
| A `subvectors` that you pass and that compresses more than 50x, or a default that compresses more than 128x | Raise `subvectors` for a higher recall. |
| A codebook and tables above 50 MB | Lower `bits` or `subvectors`. |

## How the index stores a vector

Training splits each vector into groups of consecutive values, and finds a set of patterns for each group. The index stores a vector as the number of the nearest pattern in each group, and decodes it by joining those patterns. The codebook stays fixed after training, through `add()`, `rebuild()`, `clear()`, `save()`, and `load()`.

## Statistics

Both types of quantization have these keys in [`get_stats()`](utilities.md#statistics). Each value is a string.

| Key | Value |
|---|---|
| `quantization_training_size` | The `training_size` |
| `training_progress` | The records collected toward it, such as `600/1000 (60.0%)` |
| `training_vectors_needed` | The number of records still to collect |
| `training_threshold_reached`, `quantization_trained`, and `quantization_active` | `true` after training |
| `quantization_compression_ratio` | The compression of a stored vector, such as `128.0x`, after training |
| `quantized_codes_memory_mb` | The memory of the codes held beside the graph, in megabytes, which is `0.00` for `int8` |
| `raw_vectors_retained` | `none_once_trained` for `quantized_only`, and `all_records` for `quantized_with_raw` |
| `storage_strategy` | `memory_optimized` for `quantized_only`, and `quality_optimized` for `quantized_with_raw` |

A product quantized index adds these keys. It has the ones that start with `rerank_calibration_` where `rerank_calibrated` is `true`.

| Key | Value |
|---|---|
| `codebook_memory_mb`, `sdc_table_memory_mb`, and `centroid_norm_memory_mb` | The memory of the codebook, and of the two tables that training computes from it, in megabytes |
| `rerank_default_fetch` | The candidates that a search at `top_k=10` fetches |
| `rerank_requested_fetch` | The same number before the ceiling |
| `rerank_fetch_ceiling` | A tenth of the number of records, held between 1,500 and 25,000 |
| `rerank_fetch_capped` | `true` where `rerank_default_fetch` is below `rerank_requested_fetch` |
| `rerank_calibrated` | `true` where training measured the fetch |
| `rerank_calibration_records`, `rerank_calibration_queries`, `rerank_calibration_target_recall`, and `rerank_calibration_ms` | The records, the queries, the recall, and the milliseconds of that measurement |
| The other keys that start with `rerank_calibration_` | The fetches that it measured, and how they grow with the records and with `top_k` |
