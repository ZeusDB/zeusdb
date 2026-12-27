# Persistence

`save()` writes an index to a directory, and `load()` opens that directory as an index. The loaded index returns the same results as the one you saved, with the same IDs and scores.

## Save an index

`save()` writes the records, the graph, the settings, and the index-level metadata into a [directory of files](saved_index_reference.md#files). Give each index a directory of its own, since a save [replaces the directory whole](saved_index_reference.md#how-a-save-replaces-a-directory).

```python
import numpy as np

from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=64, expected_size=1000)

rng = np.random.default_rng(1)
vectors = rng.random((1000, 64), dtype=np.float32)
index.add({
    "ids": [f"doc_{i}" for i in range(1000)],
    "embeddings": vectors,
    "metadatas": [{"category": f"cat_{i % 5}"} for i in range(1000)],
})

index.save("documents.zdb")
```

Pass a new path, an empty folder, or the directory of an earlier save. For a path that holds a file, or a folder of other files, `save()` raises `RuntimeError` and leaves the path as it is.

## Load an index

`load()` reads the graph from the directory, so it takes less time than adding the records again.

```python
loaded = vdb.load("documents.zdb")

print(loaded.info())
print(loaded.search(vectors[0], top_k=5) == index.search(vectors[0], top_k=5))
```

*Output*
```text
HNSWIndex(dim=64, space=cosine, m=16, ef_construction=200, expected_size=1000, vectors=1000, quantization=none)
True
```

| Argument | Meaning |
|---|---|
| `path` | The directory, as a `str` |
| `tokenizer` | The callable that splits the text of a sparse space, as in [Use your own tokenizer](sparse_and_hybrid_search.md#use-your-own-tokenizer) |
| `durability`, `interval_ms`, `checkpoint_only`, and `repair` | The settings of a journal, which [Arguments of load()](journaling.md#arguments-of-load) lists |

[Checks on load](saved_index_reference.md#checks-on-load) lists the errors of `load()` for a missing or changed file, and what to do for each one. For a directory from an earlier release, see [Upgrading](upgrading.md#directories-saved-by-earlier-releases).

## Save a quantized index

A trained index loads as a trained index. One that you save before it trains goes on collecting records after a load, and trains when it reaches `training_size`.

```python
settings = {"type": "int8", "training_size": 1000}
index = vdb.create("hnsw", dim=64, expected_size=1000, quantization_config=settings)
index.add({"ids": [f"doc_{i}" for i in range(600)], "embeddings": vectors[:600]})
index.save("quantized.zdb")

index = vdb.load("quantized.zdb")
print(index.is_quantized(), index.training_vectors_needed())

index.add({"ids": [f"doc_{i}" for i in range(600, 1000)], "embeddings": vectors[600:]})
index.save("quantized.zdb")
print(vdb.load("quantized.zdb").is_quantized())
```

*Output*
```text
False 400
True
```

## Save while your application runs

Searches run while `save()` writes, and changes wait until it returns. A directory holds the index as it was at that save, so [journal the index](journaling.md) to keep the changes between two saves as well.

## Move a saved index

Copy the whole directory after `save()` returns. For a journaled index, copy [a backup](journaling.md#back-up-an-index) of it. The copy opens on every platform and every Python version that [Platform support](upgrading.md#platform-support) lists.
