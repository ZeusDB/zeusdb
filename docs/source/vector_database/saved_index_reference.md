# Saved Index Reference

[`save()`](persistence.md), `checkpoint()`, and `backup()` each write an index as a directory. This page lists the files of that directory, the keys of its manifest, and what [`load()`](persistence.md#load-an-index) checks.

## Files

A saved directory holds a file for each part of the index.

```python
from pathlib import Path

from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=4, sparse={"tokenizer": "simple"})
index.add({"id": "doc_1", "values": [0.1, 0.2, 0.3, 0.4], "text": "a saved index"})
index.save("documents.zdb")

directory = Path("documents.zdb")
for file in sorted(directory.rglob("*")):
    if file.is_file():
        print(file.relative_to(directory).as_posix())
```

*Output*
```text
config.json
hnsw_index.zdbgraph
manifest.json
mappings.bin
metadata.json
spaces/sparse/postings.zdbsparse
spaces/sparse/terms.zdbdict
```

| File | Written for | What it holds |
|---|---|---|
| `manifest.json` | Every index | The [manifest](#the-manifest) |
| `config.json` | Every index | The [settings](usage/create.md#arguments-of-create) of the index, and its [index-level metadata](utilities.md#describe-an-index-with-metadata-of-its-own) |
| `mappings.bin` | Every index | The record IDs |
| `metadata.json` | Every index | The metadata of the records |
| `hnsw_index.zdbgraph` | An index with [records](usage/add.md) | The graph, and the vector or the quantized code of each record |
| `quantization.json` | An index with a `quantization_config` | The quantization settings, and whether the index has trained |
| `pq_centroids.bin` | A trained index with product quantization | The centroids |
| `vectors.bin` | The same, with the storage mode `quantized_with_raw` | The full-precision vectors |
| `int8_scales.zdbint8` | A trained index with [scalar quantization](scalar_quantization.md) | The scales |
| `spaces/<name>/postings.zdbsparse` | An index with a [sparse space](sparse_and_hybrid_search.md#declare-a-sparse-space) | The postings |
| `spaces/<name>/terms.zdbdict` | An index whose sparse space has a tokenizer | The terms |

## The manifest

`manifest.json` names the files of the directory, and describes the index that they hold.

```python
import json

manifest = json.loads((directory / "manifest.json").read_bytes())
print(manifest["format_version"], manifest["features"])
for name, digest in sorted(manifest["file_digests"].items()):
    print(name, sorted(digest))
```

*Output*
```text
5.0.0 {'sparse': 'incompatible', 'text': 'incompatible'}
config.json ['bytes', 'checksum']
hnsw_index.zdbgraph ['bytes']
mappings.bin ['bytes']
metadata.json ['bytes', 'checksum']
spaces/sparse/postings.zdbsparse ['bytes']
spaces/sparse/terms.zdbdict ['bytes']
```

| Key | Value |
|---|---|
| `format_version` | The version of the directory format |
| `features` | The [features](#features) of the index, each with its mark |
| `identity` | The [identity](#identity) of the save, whose `saved_at` is a key of its own |
| `zeusdb_version` | The `zeusdb-vector-database` release that wrote the directory |
| `created_at` and `saved_at` | The time of the index's creation, and the time of the save, in RFC 3339 form |
| `total_vectors` | The number of records |
| `index_type` | `HNSW` |
| `has_quantization` and `quantization_trained` | Whether the index has a `quantization_config`, and whether it has trained |
| `storage_mode` | What [`get_storage_mode()`](utilities.md#follow-the-training-of-a-quantized-index) returns |
| `files_included` | The files that the save wrote beside `manifest.json` |
| `files_excluded` | Files that a save writes for other indexes, such as `vectors.bin` |
| `file_digests` | The length of each file in bytes, and a checksum of each JSON file |
| `total_size_mb` | The lengths added together, in units of 1,048,576 bytes |
| `journal` | The `file`, `sequence`, and `collection_id` of the [journal](journaling.md), on a journaled index |

## Features

`features` lists these parts of an index, each with a mark for the release that loads it.

| Feature | The index has |
|---|---|
| `pq` | Product quantization |
| `int8` | Scalar quantization |
| `sparse` | A sparse space |
| `text` | A sparse space with a tokenizer |
| `journal` | A journal |

The mark of a feature says what `load()` does in a release older than the feature. This release marks each feature above `incompatible`.

| Mark | What `load()` does |
|---|---|
| `incompatible` | It raises `RuntimeError`. Upgrade `zeusdb` to open the directory. |
| `read_only` | It gives a `RuntimeWarning`, and opens the index for [searches](usage/search.md). Upgrade `zeusdb` to change or save the index. |
| `compatible` | It opens the index, and the next save writes the features that the release knows. |

## Identity

`index.identity` tells one save from another, and names the save that each one follows.

```python
first = index.identity
index.save("documents.zdb")
second = index.identity

print(first["generation"], second["generation"])
print(second["parent"] == first["snapshot"])
print(second["collection_id"] == first["collection_id"])
```

*Output*
```text
1 2
True
True
```

| Key | Value |
|---|---|
| `collection_id` | The ID of the index, which every save, load, backup, and `clear()` keeps |
| `generation` | The number of saves so far |
| `snapshot` | The ID of the last save |
| `parent` | The `snapshot` of the save before it |
| `saved_at` | The time of the last save |
| `sequence` | The sequence number of the last journal entry that the save holds, or 0 before the first entry |

`snapshot` and `saved_at` are `None` before the first save, and `parent` is `None` before the second.

## Checks on load

`load()` compares a directory with its manifest.

| What it finds | What it does | What to do |
|---|---|---|
| A missing directory, or a missing `manifest.json` | It raises `FileNotFoundError`. | Check the path. |
| A `format_version` outside 1.x to 5.x | It raises `RuntimeError`. | Upgrade `zeusdb`, or open the directory with the release that wrote it, as the error says. |
| A manifest that differs from the directory | It raises `RuntimeError`. | Load a [backup](journaling.md#back-up-an-index). |
| A missing file that `files_included` names | It raises `FileNotFoundError`. | Put the file back, or load a backup. |
| A file whose length or contents have changed | It raises `RuntimeError`. | Load a backup. |
| Changed neighbor lists in `hnsw_index.zdbgraph`, beside unchanged vectors | It builds the graph again from the vectors. | Save the index, so that later loads read the new graph. |
| A file that you put in the directory | It opens the index. The next save removes the file. | Keep your own files outside the directory. |

The upgrading page covers [directories saved by earlier releases](upgrading.md#directories-saved-by-earlier-releases).

## How a save replaces a directory

A save writes a new directory at `<path>.zdbtmp`, moves the earlier one to `<path>.zdbold`, and moves the new one to `<path>`. A process that stops at any point leaves the earlier index or the new one, whole. Where it stops between the two moves, the next `load()` puts `<path>.zdbold` back.

The next save removes either folder that a stopped save leaves. The journaling page lists the [other files beside a directory](journaling.md#files-beside-the-directory).
