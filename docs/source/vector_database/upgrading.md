# Upgrading

`zeusdb` pins `zeusdb-vector-database` to one minor series at a time, so a breaking release of the vector database reaches you only when `zeusdb` moves its constraint. The constraint is `zeusdb-vector-database>=0.15.0,<0.16.0`, so installing or upgrading `zeusdb` brings in the 0.15.0 series. Before you upgrade, find the release you have in this table, and read the sections it names.

| `zeusdb` release | `zeusdb-vector-database` it installs | Sections to read |
|---|---|---|
| 0.2.0 | The 0.8.0 series | [Upgrading to 0.15.0](#upgrading-to-0150) |
| 0.1.0 | The 0.5.0 series | [Upgrading to 0.15.0](#upgrading-to-0150) and [Upgrading to 0.8.0](#upgrading-to-080) |
| 0.0.2 to 0.0.8 | The newest release on the day of the install | Every section that applies to the version that `pip show zeusdb-vector-database` prints |

## Upgrading to 0.15.0

`zeusdb` 0.3.0 moves `zeusdb-vector-database` from the 0.8.0 series to the 0.15.0 series. An application written against `zeusdb` 0.2.0 can observe the changes below. Read [Directories saved by earlier releases](#directories-saved-by-earlier-releases) before you save an index.

### Breaking

Check your code against each row.

| Area | What changes | What to do |
|---|---|---|
| Save path | `save()` raises `RuntimeError` for a path that holds a file, or a folder of other files, and writes nothing. | Save to a new path, an empty folder, or an earlier save. |
| Lock file | Each save leaves `<path>.zdblock` beside the directory. | Allow for the file where your code lists the folder that holds the save. |
| Metadata types | A metadata value is `None`, a `bool`, an `int`, a `float`, a `str`, a `list`, or a `dict`. `add()` refuses a record with a value of another type, such as a `datetime`, a `uuid.UUID`, a `Decimal`, a `tuple`, or a `set`, and a filter and `update_metadata()` raise `TypeError` for it. | Convert each value to one of those types. |
| NaN in metadata | `add()` refuses a record with a metadata value of NaN or infinity. A filter and `update_metadata()` raise `ValueError` for it. | Pass `None`, or leave the key out. |
| Metadata as a bare value | `add()` keeps a `str` under the key `text`, and a number, a `bool`, or a `list` under `value`, in every form of input. | Pass a `dict` to choose the keys. |
| Metadata keys | Every call that returns metadata gives its keys in code point order. | Read the values by key. |
| Record IDs | An ID is a `str`, or `None` for a generated one. `add()` refuses a record with an ID of another type, such as an `int`. | Convert each ID with `str()`. |
| Batch metadata | `add()` raises `TypeError` for batch metadata of a type other than `list`. | Pass a `list` that holds one entry for each record. |
| Refused records | `AddResult.errors` names each refused record of a batch, and `add()` stores the records after it. | Read `errors` after each batch, and correct the records it names. |
| `create()` errors | `create()` raises `ValueError` for a value outside its range, an unknown `space`, a refused `indexed_fields` entry, or product quantization under `l1` or `dot`. It raises `TypeError` for an argument of the wrong type. | Catch these exceptions in place of `RuntimeError`. |
| Quantization settings | `create()` raises `ValueError` for an unknown key in a `quantization_config`. | Remove the key, or correct its spelling. |
| Vector values | `add()`, `search()`, and `query()` refuse a vector whose Euclidean norm passes 2^62 under `l2`, `dot`, or `l1`. They also refuse an array of a dtype other than integer or floating. | Scale the vectors, or convert the array. |
| Logging setup | `init_logging()` and `init_file_logging()` raise `ValueError` for a level they cannot read. `init_file_logging()` raises `OSError` for a folder it cannot make. | Pass a level that [Logging](logging.md) lists, and a folder that your process can write to. |

### Changed

Searches differ in two ways.

- A search places a record with a NaN distance last, with a score of infinity.
- The [default rerank fetch](product_quantization.md#the-default-rerank-fetch) of a product quantized index has a ceiling, which `get_stats()` reports as `rerank_fetch_ceiling`.

### Added

This release supports Python 3.15, and adds these features.

| Feature | How to use it |
|---|---|
| [Scalar quantization](scalar_quantization.md), under all four metrics | `quantization_config={"type": "int8"}` |
| [Sparse vectors, text search, and hybrid search](sparse_and_hybrid_search.md) | `query()` and `explain()` |
| [A journal of the changes after a save](journaling.md) | `journal_to()`, `checkpoint()`, `backup()`, and `load(repair=True)` |
| The state of an index | [`identity`](saved_index_reference.md#identity) and [`recovery`](journaling.md#the-recovery-property) |

### Directories saved by earlier releases

`zeusdb` 0.3.0 opens the directories that earlier releases saved, and its next save writes format 5.0.0. Before you load one, read each row that matches it. To open format 5.0.0, an environment needs `zeusdb-vector-database` 0.14.0 or later, and `zeusdb` 0.1.0 and 0.2.0 install an earlier release.

| If | What happens | What to do |
|---|---|---|
| An earlier release must still open the directory | The next save replaces it with format 5.0.0. | Copy the directory before you save. |
| `zeusdb-vector-database` 0.6.0 or earlier saved it | The first load rebuilds the graph from the stored records. | Save the index after that load, so that later loads read the graph. |
| `zeusdb-vector-database` 0.7.0 or earlier saved it | Its manifest holds no checksums, so `load()` can open a file that has changed. | Check your records after that load, then save the index, so that later loads [compare each file with the manifest](saved_index_reference.md#checks-on-load). |
| `zeusdb-vector-database` 0.7.0 saved it, with product quantization under `cosine` | The index keeps its saved neighbor lists, which follow squared distance. | Load it once with `ZEUSDB_LOAD_REBUILD_GRAPH=1` set, and save it. |
| `zeusdb-vector-database` 0.11.0, 0.12.0, or 0.13.0 journaled it | The first load replays the journal, and saves the directory at format 5.0.0. A `<path>.zdbjournal` folder takes the place of the `<path>.zdbwal` file. | Copy the directory and its `.zdbwal` file before that load, if an earlier release must still open them. |
| It holds a setting that `create()` refuses, such as `l1` with product quantization, a `dim` above 65,536, or an `ef_construction` above 4,096 | `load()` raises `ValueError`. | Open it with `zeusdb-vector-database` 0.7.0, in a separate environment. Read every ID with `list(index.get_vector_count())`, and the records with `get_records(ids)`. Add them to a new index with settings and vectors that this release takes. A trained `quantized_only` index returns approximate vectors. |
| It holds a vector with NaN or infinity | `load()` raises `RuntimeError`. | Build the index again from your source data, with finite vectors. |
| It holds a vector whose Euclidean norm passes 2^62, under `l2`, `dot`, or `l1` | The index opens read only, with a `RuntimeWarning`. | Build the index again from scaled vectors. |

## Upgrading to 0.8.0

An application written against `zeusdb` 0.1.0, or against `zeusdb-vector-database` 0.5.0, 0.6.0, or 0.7.0, can observe the changes below.

### Breaking

Check your code against each row.

| Area | What changes | What to do |
|---|---|---|
| `dim` | `create()` raises `TypeError` without `dim`. | Pass the width your embedding model produces. |
| Filtered search | A filtered search returns the `top_k` nearest of the records that the filter matches. | Pass the `top_k` you want to receive, and update a test that expects a shorter page. See [Metadata Filtering](metadata_filtering.md). |
| Batches | `add()` raises `ValueError` for parallel lists of different lengths, and `TypeError` for `ids` that are not a `list`. | Pass `ids` as a `list`, and lists of the same length. See [Add Data](usage/add.md). |
| `l1` | `create()` refuses `l1` with product quantization. | Use `l2` with the same configuration, scalar quantization with `{"type": "int8"}`, or `l1` without quantization. See [Choose a type of quantization](product_quantization.md#choose-a-type-of-quantization). |
| Quantized `cosine` | A search ranks and scores by the cosine distance to the reconstruction. | Update a threshold or a test that holds earlier scores or an earlier order. |
| Quantized `l2` | Every search reports the Euclidean distance. | Derive again each threshold that held a squared distance. |
| Limits | `dim` is at most 65,536, `ef_construction` 4,096, `top_k` 65,536, and `ef_search` 131,072. | Keep each value within its limit. |
| Progress lines | `save()` and `load()` write their steps as `debug` log records. | Read the log in place of stdout. |
| Graph file | Since 0.7.0, `save()` writes the graph as one file, `hnsw_index.zdbgraph`. | Update code that lists the directory or reads `files_included`. |
| Wheels | Since 0.6.0, each platform has one wheel, built against the stable ABI. | Update a pinned wheel filename that carries an interpreter tag, such as `cp312-cp312`. |

### Changed

An application can also observe these differences.

| Area | What changes |
|---|---|
| Memory | An index without quantization holds each raw vector once, so `graph_memory_mb` and `total_memory_mb` read lower. A `quantized_with_raw` index holds more than an index without quantization, at every record count. |
| Saves | A save writes a sibling directory and renames it into place. `load()` raises `FileNotFoundError` where a file that the manifest names is missing. See the [Saved Index Reference](saved_index_reference.md#how-a-save-replaces-a-directory). |
| Record order | `list()` returns records in arrival order, and pages with `offset` and `after`. |
| Log levels | `warning`, `critical`, `warn`, `err`, `fatal`, and `error` each name a level. |
| Log file | An `atexit` hook drains the log file's writer when the process exits, and `shutdown_logging()` drains it on demand. |
| Warnings | The warnings on `quantized_only`, on `quantized_with_raw`, and on the compression ratio name your `create()` line. The warning on a low `dim` is removed. |

### Added

The page for each operation documents these additions.

| Area | What is new |
|---|---|
| Metric | `space="dot"` |
| Filters | `$and`, `$or`, and `$not`, and the operators `nin`, `any`, `all`, `exists`, `is_missing`, and `is_null` |
| Indexed fields | `create(indexed_fields=[...])` and `index.indexed_fields` |
| Counts and membership | `len(index)`, `id in index`, and `count()` |
| Removal | `remove_points()`, `remove_where()`, `delete()`, and `clear()` |
| Metadata | `update_metadata()` |
| Maintenance | `rebuild()` and `shrink_to_fit()` |
| Reading records | `list(after=...)` and `get_records(strict=True)` |
| Results of `add()` | `AddResult.ids` |
| Settings of an index | `index.space`, `index.m`, `index.ef_construction`, and `index.expected_size` |
| Logging | `shutdown_logging()` |

## Upgrading from 0.4.x

An application written against the 0.4 releases of `zeusdb-vector-database` can observe the changes below, which arrived in 0.5.0. The sections above apply as well.

### Search results

Both changes apply to a quantized index.

- A reranked search scores each record by its distance to the raw vector. Derive each threshold again, or pass `rerank=0` to rank and score by the codes alone.
- By default, a search of a `quantized_with_raw` index fetches and rescores more records than `top_k`, which costs query time that grows with the record count. See [Product Quantization](product_quantization.md).

### Filters

A filter evaluates these cases differently.

| Area | What changes |
|---|---|
| Unknown operators | A filter with an unknown operator raises `ValueError`. |
| Numbers | Every operator compares numbers by magnitude, so `eq`, `ne`, and `in` treat an integer and an equal float as one value. |
| Lists | A list compares for equality, so `{"tags": ["ai"]}` matches only records whose `tags` is exactly `["ai"]`. |

### Add and overwrite

`AddResult.summary()` returns a plain ASCII string.

### Validation

Check your code for these values.

- `add()` refuses a vector that holds NaN or infinity in an array, as it does in a `list`.
- `create()` raises `ValueError` for an `m` below 2, and for an `expected_size` above 100,000,000.

### Changed defaults

Two defaults follow the index you create.

| Parameter | Default | To keep the earlier value |
|---|---|---|
| `m` | 16 for an `expected_size` of up to 25,000, and 32 above it | Pass `m=16`. |
| `subvectors` | Follows `dim`, and compresses 128x where `dim` is a multiple of 32 from 256 to 6,144 | Pass `"subvectors": 8`. |

### Removed entry points

Replace each name on the left with the one beside it.

| Removed | What to use |
|---|---|
| `HNSWIndex()` as a constructor | `VectorDatabase().create()` or `VectorDatabase().load()` |
| `load_index` | `VectorDatabase().load()` |
| `get_next_id()` | `add()` without an ID, which generates one |
| `get_version_number()` and `get_code_version()` | `zeusdb_vector_database.__version__` |
| `benchmark_raw_concurrent_performance()` | `benchmark_concurrent_reads()` |
| `memory_savings` in `get_stats()` | `graph_memory_mb` and `total_memory_mb` |
| `insertion_speedup_expected`, `insertion_bottleneck`, `limitation`, and `recommendation` in `get_performance_info()` | `insertion_path` |

### Behavior changes that need no code changes

An upgrade alone brings these changes.

| Area | What changes |
|---|---|
| Persistence | `load()` reads the saved graph back, so a loaded index returns the same results as the index you saved. |
| Deletion | A search fills its `top_k` from the records that the index holds. `compact()` reclaims the graph nodes of removed and overwritten records. |
| Concurrency | `add()` and `search()` can run at the same time from different threads. |

### Logging

Two environment variables work differently.

- `ZEUSDB_LOG_FILE` is the exact path of the log file. Set `ZEUSDB_LOG_ROTATION=daily` for the previous behavior.
- `ZEUSDB_DISABLE_AUTO_LOGGING` disables automatic logging in the Python and Rust layers, where it is `true`, `1`, or `yes`. `ZEUSDB_DISABLE_AUTOLOG` is a deprecated alias.

## Platform support

PyPI has a wheel for each platform below, and each wheel serves Python 3.10 to 3.15. On any other platform, `pip` uses the source distribution.

| System | Architecture |
|---|---|
| Linux, with glibc or musl | x86_64 and aarch64 |
| macOS | Apple silicon |
| Windows | x86_64 |

## The `zeusdb` package

`zeusdb` re-exports the public names of `zeusdb-vector-database`: `VectorDatabase`, `HNSWIndex`, `AddResult`, `init_logging`, `init_file_logging`, `is_logging_initialized`, and `shutdown_logging`. The `zeusdb.logging_config` module holds two helpers, which [Logging](logging.md) documents.
