# Logging

ZeusDB writes log records of what its engine does, such as each addition, each save, and each search. Set environment variables before the first import of `zeusdb` to choose the level, the format, and the destination.

## See what ZeusDB does

Set the level to `info` to get a log record of each addition and each save, or to `debug` to get one of each search as well.

```bash
export ZEUSDB_LOG_LEVEL=info
```

```python
from zeusdb import VectorDatabase

index = VectorDatabase().create("hnsw", dim=3)
index.add({"id": "doc_001", "values": [0.1, 0.2, 0.3]})
```

*Output, the log record of `add()`*
```text
2026-12-27T09:30:15.654988Z  INFO add: Vector addition completed operation="add_vectors_complete" total_inserted=1 total_errors=0 success_rate=100.0 duration_ms=0 overwrite_mode=true final_storage_mode="raw_only" overwrite=true has_quantization=false is_quantized=false
```

## Write the log to a file

Name the file in `ZEUSDB_LOG_FILE`, and ZeusDB makes its folder. The `json` format writes one log record on each line, for a program to read.

```bash
export ZEUSDB_LOG_LEVEL=info
export ZEUSDB_LOG_FORMAT=json
export ZEUSDB_LOG_FILE=logs/zeusdb.log
```

```python
import json

import zeusdb

index = zeusdb.VectorDatabase().create("hnsw", dim=3)
index.add({"id": "doc_001", "values": [0.1, 0.2, 0.3]})
zeusdb.shutdown_logging()

with open("logs/zeusdb.log", encoding="utf-8") as log:
    for line in log:
        record = json.loads(line)
        print(record["level"], record["fields"].get("operation"))
```

*Output*
```text
INFO logging_init_file
INFO hnsw_creation
INFO index_creation_complete
INFO add_vectors_complete
```

ZeusDB writes the file in the background, and completes it when Python exits. To read the file from the same process, or to end the process with `os._exit()`, make `zeusdb.shutdown_logging()` your last ZeusDB call, which completes the file.

## Log from your own code

`get_logger()` returns a logger that takes your own fields as keywords, and `operation_context()` times a block of code. Their log records follow the level, the format, and the file that you set. The `json` format holds your fields and the duration, and the `human` format holds the time, the name, the level, and the message.

```bash
export ZEUSDB_LOG_LEVEL=info
export ZEUSDB_LOG_FORMAT=json
```

```python
from zeusdb.logging_config import get_logger, operation_context

logger = get_logger("myapp")
logger.warning("Empty embedding received", operation="add_texts", text_count=0)

with operation_context("reindex", source="nightly"):
    total = sum(range(1000))
```

*Output*
```json
{"level":"WARNING","logger":"zeusdb.vector.myapp","message":"Empty embedding received","module":"app","function":"<module>","line":4,"timestamp":"2026-12-27T09:30:15.204890Z","timestamp_epoch":1798363815.20489,"operation":"add_texts","text_count":0}
{"level":"INFO","logger":"zeusdb.vector","message":"reindex completed","module":"logging_config","function":"operation_context","line":125,"timestamp":"2026-12-27T09:30:15.205066Z","timestamp_epoch":1798363815.205066,"operation":"reindex","duration_ms":0.0118,"source":"nightly"}
```

| When the block | Message | Level | Fields beside your own |
|---|---|---|---|
| Starts | `reindex started` | `debug` | `operation` |
| Ends | `reindex completed` | `info` | `operation`, `duration_ms` |
| Raises an `Exception`, which also leaves the block | `reindex failed`, with the traceback | `error` | `operation`, `duration_ms`, `error` |

Give your fields names other than `level`, which raises `TypeError`, and the attributes of a `logging.LogRecord`, such as `name` and `message`, which raise `KeyError`. Pass the `str()` of a value that JSON has no type for, such as a path or a `datetime`, so that the `json` format can write it.

## Use your own handlers

Set up Python's `logging` before the first import of `zeusdb`, on the root logger or on the logger `zeusdb`. The log records of `get_logger()` then go to your handlers, at the level that you set there. Those of the engine go to the destination that you set for ZeusDB.

```python
import logging
import sys

logging.basicConfig(
    stream=sys.stdout, level=logging.INFO, format="%(name)s %(levelname)s %(message)s"
)

from zeusdb.logging_config import get_logger

get_logger("myapp").warning("Empty embedding received", operation="add_texts")
```

*Output*
```text
zeusdb.vector.myapp WARNING Empty embedding received
```

## Set up logging in code

Turn off the automatic setup before the first import of `zeusdb`, then call one function to set up the engine's logging.

```python
import os

os.environ["ZEUSDB_DISABLE_AUTO_LOGGING"] = "1"

import zeusdb

print(zeusdb.init_file_logging("logs", level="info", file_prefix="myapp"))
print(zeusdb.init_logging())
```

*Output*
```text
True
False
```

| Call | What it does | What it returns |
|---|---|---|
| `init_logging(level=None)` | It writes JSON to stdout, at `level`, or at `info` where you pass none. | `True` where it set up logging, or `False` where logging was set up before |
| `init_file_logging(log_dir, level=None, file_prefix=None)` | It writes JSON at the same levels to a new file in `log_dir` each day. The name is `file_prefix`, or `zeusdb` where you pass none, with the UTC date after it. | The same |
| `is_logging_initialized()` | It reports whether logging is set up. | `True` or `False` |
| `shutdown_logging()` | It writes the waiting log records and closes the file. | `True` where it closed a file, or `False` |

A call raises `ValueError` for an unknown `level`, and `OSError` where it fails to make `log_dir`. Correct the value, then call it again.

## Defaults by environment

ZeusDB takes the default level and format from the first row of this table that holds, and looks for an import after every variable. Set `ENVIRONMENT` to choose one yourself.

| Environment | Where ZeusDB finds it | Level | Format |
|---|---|---|---|
| Testing | `ENVIRONMENT=testing`, `PYTEST_CURRENT_TEST`, or an import of `pytest` | `critical` | `human` |
| Jupyter | `JUPYTER_SERVER_ROOT`, `JPY_PARENT_PID`, or an import of `IPython` | `info` | `human` |
| CI | `CI`, `GITHUB_ACTIONS`, or `GITLAB_CI` | `warning` | `human` |
| Production | `ENVIRONMENT=production`, `KUBERNETES_SERVICE_HOST`, or `DOCKER_CONTAINER` | `error` | `json` |
| Development | `ENVIRONMENT=development`, or none of the above | `warning` | `human` |

## Environment variables

A variable goes ahead of the default of the environment.

| Variable | Values | Default | Meaning |
|---|---|---|---|
| `ZEUSDB_LOG_LEVEL` | `trace`, `debug`, `info`, `warning`, `error`, or `critical` | By environment | The lowest level that is logged. The engine reads `critical` as `error`. |
| `ZEUSDB_LOG_FORMAT` | `human` or `json` | By environment | The format of a log record |
| `ZEUSDB_LOG_FILE` | The path of a file | `zeusdb.log` for the engine, where the target is `file` | The log file |
| `ZEUSDB_LOG_TARGET` | `stdout`, `stderr`, or `file` | `file` where `ZEUSDB_LOG_FILE` is set, or `stderr` | The destination of the engine's log records. A file can miss the last ones of a process that is killed, so choose `stderr` where you need them. |
| `ZEUSDB_LOG_ROTATION` | `never` or `daily` | `never` | With `daily`, the engine's log records go to a new file each day, named after `ZEUSDB_LOG_FILE` and the UTC date. |
| `ZEUSDB_LOG_CONSOLE` | `true` or `false` | `false` in production and testing, or `true` | With `true`, the log records of `get_logger()` go to stderr, beside the log file. In production without a log file, set it to `true` to get them in the format and at the level that you set. |
| `ZEUSDB_DISABLE_AUTO_LOGGING` | `true`, `1`, or `yes` | Unset | Leaves the setup to [your code](#set-up-logging-in-code) |
| `RUST_LOG` | A filter, such as `zeusdb_vector_database=debug` | Unset | The filter of the engine's log records, which goes ahead of `ZEUSDB_LOG_LEVEL` and of `level` |

For an unknown value of a `ZEUSDB_LOG_` variable, ZeusDB uses the default. Where the log file fails to open, the engine's log records go to stderr, so look there when the file is missing.

## Log records

Find an operation in the log by the field `operation` of its log record.

| `operation` | Level | Written | Fields |
|---|---|---|---|
| `index_creation_complete` | `info` | By `create()` | The settings of the index, `duration_ms` |
| `add_vectors_complete` | `info` | By `add()` | `total_inserted`, `total_errors`, `success_rate`, `duration_ms` |
| `add_single_vector` | `warning` | By `add()` with `overwrite=False`, for each record whose ID the index holds | `vector_id`, `reason` |
| `pq_training_complete`, `int8_training_complete` | `info` | When a quantized index trains | `duration_ms` |
| `compact_complete` | `info` | By `compact()`, where it reclaims a node | `nodes_before`, `nodes_after`, `nodes_reclaimed`, `duration_ms` |
| `rebuild_complete` | `info` | By `rebuild()` | `m_before`, `m_after`, `duration_ms` |
| `save_complete` | `info` | By `save()`, `checkpoint()`, and `journal_to()` | `path`, `duration_ms` |
| `backup_complete` | `info` | By `backup()` | `path`, `duration_ms` |
| `search_complete` | `debug` | By each `search()` | `results_count`, `duration_ms` |
| `batch_search_complete` | `debug` | By `search()` with several vectors, beside `search_complete` | `batch_size`, `duration_ms` |
| `query_complete` | `debug` | By `query()` | `results_count`, `duration_ms` |
| `filter_field_not_indexed` | `warning` | By the first search that filters on another field, in an index with [`indexed_fields`](metadata_filtering.md#declaring-the-fields-you-filter-on) | `field` |
| `expected_size_exceeded` | `warning` | When an index grows past twice its [`expected_size`](usage/create.md#choose-the-settings) | `live_records`, `expected_size` |
| No `operation` | `error` | When `add()`, `search()`, `query()`, `save()`, `checkpoint()`, `journal_to()`, or `backup()` raises | `error`, which holds the exception |

In JSON, a log record of the engine and one of `get_logger()` hold these parts in different ways.

| Part | The engine | `get_logger()` |
|---|---|---|
| The fields and the message | Under `fields` | At the top level |
| The level `warning` | `WARN` | `WARNING` |
| `duration_ms` | A string of whole milliseconds, in each log record above | A number |
