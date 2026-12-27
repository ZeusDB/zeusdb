# Journaling, Backup, and Recovery

A journal records each change to an index on disk as you make it. When a process stops between two [saves](persistence.md), `load()` opens the last save and replays the journal over it. `backup()` writes a copy of an index into another directory.

## Journal an index

`journal_to()` saves the index into a directory, and records each later change in a journal beside it. `load()` replays those changes, and the index that it returns goes on journaling.

```python
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=4)
index.add({"id": "doc_1", "values": [0.1, 0.2, 0.3, 0.4]})

index.journal_to("documents.zdb")
index.add({"id": "doc_2", "values": [0.4, 0.3, 0.2, 0.1]})

del index  # Stands in for a process that stops between two saves.

index = vdb.load("documents.zdb")
print(len(index))
print(index.recovery["replayed"])
```

*Output*
```text
2
1
```

The journal holds every kind of change, such as a removal, a metadata update, `clear()`, `rebuild()`, and quantization training. Call `journal_to()` once, when you [create the index](usage/create.md), and `load()` at each later start of your application.

## Choose a durability policy

`durability` sets what the disk holds when a call returns, which is what a power loss or a crash of the operating system leaves. When the process stops and the machine keeps running, `load()` opens the changes of every call that returned, under each policy.

| `durability` | On the disk when a call returns | Choose it when |
|---|---|---|
| `"call"`, the default | Every change of the call | Every change has to survive a power loss. |
| `"interval"` | Every change up to the last flush. A flush comes `interval_ms` milliseconds after the first new change, 10 by default. | After a power loss, you can make the changes since the last flush again. |
| `"none"` | Every change up to the last checkpoint | After a power loss, you can make the changes since the last checkpoint again, as in a bulk load that ends with `checkpoint()`. |

```python
notes = vdb.create("hnsw", dim=4)
notes.journal_to("notes.zdb", durability="interval", interval_ms=50)
print(notes.get_stats()["journal_durability"])
```

*Output*
```text
interval
```

`load()` opens the directory under `"call"`, so pass it `durability` and `interval_ms` to keep another policy.

## Take a checkpoint

`checkpoint()` saves the index into its own directory, and starts the journal again. The next load then has fewer changes to replay.

```python
print(index.get_stats()["journal_records"])
index.checkpoint()
print(index.get_stats()["journal_records"])
```

*Output*
```text
1
0
```

The index takes a checkpoint when you call `checkpoint()` or `save()`, and changes wait while it runs. Call `checkpoint()` at the end of a bulk load, and on a schedule in a process that runs for long.

## Back up an index

`backup()` writes a copy of the index into another directory, and returns the [identity](saved_index_reference.md#identity) of the copy. Searches run while it writes, and changes wait.

```python
copy = index.backup("documents-backup.zdb")
print(copy["parent"] == index.identity["snapshot"])

restored = vdb.load("documents-backup.zdb")
print(len(restored), restored.journal_path)
```

*Output*
```text
True
2 None
```

To journal the copy, load it and call `journal_to()`. Use `save()` to write a journaled index into its own directory, and `backup()` to write it into another one.

## The lock on a journaled directory

A journaled index holds the lock on its directory. A second `load()` of the directory raises `RuntimeError`, in the same process or in another.

```python
try:
    vdb.load("documents.zdb")
except RuntimeError as error:
    print(type(error).__name__)
```

*Output*
```text
RuntimeError
```

The index releases the lock when Python frees the index, such as after `del index`, or when its process ends. To search the same records from another process, load a backup.

## Repair a journal

`load()` opens a journal that ends partway through a call, as a stopped process can leave it, up to its last whole call. Where earlier bytes have changed, `load()` raises `RuntimeError` and names `repair=True`. A repair keeps every whole call before the changed bytes, and moves the rest into the `quarantine` folder of the journal.

```python
del index
index = vdb.load("documents.zdb", repair=True)
print(index.recovery["repair"])
```

*Output*
```text
None
```

This journal is whole, so the value is `None`. [The recovery property](#the-recovery-property) lists what it holds after a repair.

## Arguments of load()

These arguments of `load()` apply to a journaled directory. For any other directory, pass `durability` and `interval_ms` to `journal_to()`, since `load()` raises `ValueError` for them.

| Argument | Default | Meaning |
|---|---|---|
| `durability` | `"call"` | The policy of the index that the load returns |
| `interval_ms` | `10` | The interval of the `"interval"` policy |
| `checkpoint_only` | `False` | `True` opens the last save, and leaves the journal as it is. The index that the load returns keeps new changes in memory until you save it. Save it into another directory, so that a later `load()` of this directory replays the journal. `True` also opens a directory that you copied apart from its journal, for which `load()` raises `FileNotFoundError` until you put the journal beside it. |
| `repair` | `False` | `True` repairs a journal, and opens what the repair keeps. |

## The recovery property

`index.recovery` is a `dict` of what a load did, or `None` on an index that `create()` returned. Each entry of a journal has a sequence number, which some of the keys give.

| Key | Value |
|---|---|
| `format_version` | The format version of the directory when the load read it |
| `journaled` | `True` where the load read a journal |
| `checkpoint_sequence` | The sequence number of the last journal entry that a journaled directory holds, and 0 for any other directory |
| `first_sequence` | The next sequence number, where the replay starts, and 0 where `journaled` is `False` |
| `records_in_journal` | The number of changes in the journal from there on |
| `replayed` | The number of changes that the load applied |
| `withdrawn` | The number of changes that the journal withdrew after their call reported an error |
| `skipped` | The number of changes in the journal that the directory already holds |
| `segments` | The number of journal files |
| `damage` | Where the whole part of the journal ends, as a `dict` of `kind`, `segment`, `at`, `sequence`, and `detail`, or `None` for a whole journal |
| `restored_from_aside` | `True` where the load [put back a directory](saved_index_reference.md#how-a-save-replaces-a-directory) that a stopped save moved |
| `graph_rebuilt` | `True` where the load built the graph again |
| `upgraded_from` | The earlier format version of a directory that the load saved again, or `None` |
| `checkpoint_taken` | Why the load saved the directory, such as `"upgrade"` or `"repair"`, or `None` |
| `read_only` | `True` where the load opened the index read-only |
| `read_only_reason` | The reason, or `None` |
| `repair` | A `dict` of `kept_through`, `discarded_from`, `records_discarded`, `bytes_discarded`, and `quarantine`, or `None` |
| `replaced` | A list of the values that the load replaced in a directory of an earlier format |

## Handle errors from a change

In each of these cases, `add()` names the record in [`AddResult.errors`](usage/add.md#check-the-result), and any other change raises `RuntimeError`.

| Case | What happens | What to do |
|---|---|---|
| The error names `checkpoint()`. | The index answers [searches](usage/search.md), and takes changes again after a checkpoint. | Call `checkpoint()`, and make the change again. |
| The directory is read-only for the process, and `load()` gave a `RuntimeWarning`. | The index answers searches. | Pass `save()` or `backup()` a directory that the process can write, and load that one. |
| A process forks while it holds a journaled index. | The parent takes changes, and a change in the child reports an error. | Make each change in the parent. |

## Statistics

[`get_stats()`](utilities.md#statistics) adds these keys for a journaled index. Each value is a string.

| Key | Value |
|---|---|
| `journal_durability` | The policy |
| `journal_interval_ms` | The interval, under the `"interval"` policy |
| `journal_records` | The number of changes that the next load replays |
| `journal_sequence` | The sequence number of the last journal entry that the directory holds |
| `journal_bytes` | The size of the journal, in bytes |
| `journal_segments` | The number of journal files |

## Files beside the directory

An index in `documents.zdb` can have these files beside it.

| Path | What it holds |
|---|---|
| `documents.zdb.zdbjournal` | The journal, as one or more files, each named for its first sequence number. `journal_path` returns this path. |
| `documents.zdb.zdbjournal/quarantine` | One folder for each repair, with the part of the journal that it set aside, and a `repair.json` that describes it |
| `documents.zdb.zdblock` | The lock. The file stays on disk after the index releases the lock. |

Copy or move the journal together with the directory, after each index on the directory has released the lock. The upgrading page covers [directories that earlier releases journaled](upgrading.md#directories-saved-by-earlier-releases).
