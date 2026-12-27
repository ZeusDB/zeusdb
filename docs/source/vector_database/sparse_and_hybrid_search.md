# Sparse and Hybrid Search

An index can hold a sparse space beside its dense vectors. The sparse space holds the terms of each record, which are words of a text or IDs from your own encoder. `query()` searches one space, or searches both and fuses the results.

## Search text

Declare a sparse space with the `simple` tokenizer, and give each record a `text`. Every hit shares a term with the query, and a higher score is a better match.

```python
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=4, sparse={"tokenizer": "simple"})

index.add([
    {"id": "doc_1", "values": [0.1, 0.9, 0.1, 0.1], "metadata": {"lang": "en"},
     "text": "Reset your password from the sign-in page"},
    {"id": "doc_2", "values": [0.3, 0.7, 0.2, 0.1], "metadata": {"lang": "en"},
     "text": "Choose a strong password"},
    {"id": "doc_3", "values": [0.9, 0.1, 0.1, 0.2], "metadata": {"lang": "en"},
     "text": "Download an invoice"},
    {"id": "doc_4", "values": [0.1, 0.8, 0.1, 0.1], "metadata": {"lang": "de"},
     "text": "So setzen Sie Ihr Passwort"},
])

for hit in index.query([{"text": "reset password"}]):
    print(hit["id"], round(hit["score"], 4))
```

*Output*
```text
doc_1 1.5232
doc_2 0.7549
```

The `simple` tokenizer lowercases a text, and makes a term of each run of letters and digits. The index keeps the terms of a text, so put the text in `metadata` as well to read it back.

## Combine text and vector search

Pass one arm to `query()` for each search. `query()` ranks each arm by itself, and fuses the ranks into one score.

```python
hits = index.query(
    [{"vector": [0.1, 0.9, 0.1, 0.1]}, {"text": "reset password"}],
    filter={"lang": "en"},
    top_k=2,
)
for hit in hits:
    print(hit["id"], round(hit["score"], 4), [(c["arm"], c["rank"]) for c in hit["contributions"]])
```

*Output*
```text
doc_1 0.0328 [(0, 1), (1, 1)]
doc_2 0.0323 [(0, 2), (1, 2)]
```

`contributions` names each arm that found the hit by its position in the list, with the rank and the score that the arm gave it.

## Search sparse vectors

Declare the space as `{"weighting": "dot"}` to store term IDs and weights from your own encoder. The score of a record adds up the products of the weights for each term ID that it shares with the query.

```python
encoded = vdb.create("hnsw", dim=4, sparse={"weighting": "dot"})

encoded.add([
    {"id": "doc_1", "values": [0.1, 0.9, 0.1, 0.1],
     "sparse": {"dims": [12, 977, 4021], "values": [0.4, 1.2, 0.1]}},
    {"id": "doc_2", "values": [0.9, 0.1, 0.1, 0.2],
     "sparse": {"dims": [12, 350], "values": [0.9, 0.2]}},
])

for hit in encoded.query([{"sparse": {"dims": [12, 977], "values": [0.9, 0.3]}}]):
    print(hit["id"], round(hit["score"], 2))
```

*Output*
```text
doc_2 0.81
doc_1 0.72
```

| Key | What it holds |
|---|---|
| `dims` | The term IDs, as whole numbers from 0 to 4,294,967,295, in increasing order, each once |
| `values` | One finite weight for each term ID. Under `bm25`, a record holds counts, which are whole numbers above zero. |

## Use your own tokenizer

To split a text your own way, pass a callable that takes a `str` and returns its terms, repeats included. Use one to match word forms, such as `password` and `passwords`, or to split a language that writes its words together, such as Japanese.

```python
def tokenize(text):
    return [word.strip(".,!?").lower().removesuffix("s") for word in text.split()]

articles = vdb.create("hnsw", dim=4, sparse={"tokenizer": tokenize})
articles.add({"id": "doc_1", "values": [0.1, 0.9, 0.1, 0.1], "text": "Reset your passwords."})
articles.save("articles.zdb")

articles = vdb.load("articles.zdb", tokenizer=tokenize)
print([hit["id"] for hit in articles.query([{"text": "password"}])])
```

*Output*
```text
['doc_1']
```

Pass `load()` the callable that split the records, so that the terms of a query match theirs. An exception from the callable becomes the error of its record in `add()`, and reaches the caller of `query()`.

## Add text and sparse vectors

Each form of input to [`add()`](usage/add.md) has a key for the sparse space.

| Input | Text | Sparse vectors |
|---|---|---|
| A record `dict`, or a list of them | `text`, a `str` | `sparse`, a `dict` of `dims` and `values` |
| A batch `dict` of parallel lists | `texts`, with one `str` or `None` for each record | `sparse`, with one `dict` or `None` for each record |

The key is optional: a search of the sparse space covers the records that have it, and a dense search covers every record. `AddResult.errors` names a record that has the key of the other kind of space, such as `sparse` where the space has a tokenizer.

## Declare a sparse space

The `sparse` argument of [`create()`](usage/create.md#arguments-of-create) is a `dict` of these keys.

| Key | Default | Meaning |
|---|---|---|
| `tokenizer` | `None` | `"simple"` or a callable makes a space that takes text. `None` makes a space that takes sparse vectors. |
| `weighting` | `"bm25"` for text, `"dot"` for sparse vectors | `"bm25"` scores a term by its count in the record, the length of the record, and its rarity. `"dot"` multiplies the weights. `{"type": "bm25", "k1": 1.2, "b": 0.75}` sets the parameters of `bm25`, and shows their defaults. |
| `name` | `"sparse"` | The name of the space, and of its folder in a saved directory. Choose one that is a valid folder name on Windows, macOS, and Linux. |
| `unlink` | `"lazy"` | What happens to the postings of a removed record, where a posting is one term of one record. `"eager"` drops them at once, `"lazy"` drops them when they pass `lazy_threshold_percent` of the postings of a term, and `"strand"` leaves them for `compact()` to drop. |
| `lazy_threshold_percent` | `10` | The threshold of `"lazy"` |

`create()` raises `ValueError` for any other key, tokenizer name, weighting, or `unlink`.

## Arguments of query()

`query()` takes these arguments, and returns a list of hits, best match first.

| Argument | Default | Meaning |
|---|---|---|
| `arms` | Required | A list of one to eight [arms](#arms) |
| `filter` | `None` | A [metadata filter](metadata_filtering.md#filter-operators-reference) that applies to every arm |
| `top_k` | `10` | The most hits to return |
| `fetch` | `top_k` for one arm, five times `top_k` for several | The number of candidates that each arm gives the fusion |
| `fusion` | `"rrf"` | Reciprocal rank fusion. `{"type": "rrf", "k": 60.0}` sets its constant, and shows the default. |

### Arms

Each arm is a `dict` that holds one query, and any options for it.

| Query | Options |
|---|---|
| `vector`, a dense vector | `ef_search` and `rerank`, as [`search()`](usage/search.md#arguments-of-search) takes them |
| `text`, a `str`, or `sparse`, a `dict` of `dims` and `values` | `idf`, which says where `bm25` counts the rarity of a term. `"corpus"`, the default, counts over the records that the filter admits, and `"global"` over every record. |

### Hits

Each hit is a `dict` of these keys.

| Key | Value |
|---|---|
| `id` | The record ID |
| `score` | With several arms, the sum of `1 / (k + rank)` over the arms that found the record. With one arm, the arm's own score, which is a distance for `vector`, lowest first. |
| `metadata` | The metadata of the record |
| `contributions` | One `dict` for each arm that found the record, with its `arm`, `rank`, and `score` |

## Inspect a query with explain()

`explain()` takes the arguments of `query()`, and returns the plan of the query in place of its hits.

```python
plan = index.explain(
    [{"vector": [0.1, 0.9, 0.1, 0.1]}, {"text": "reset password"}],
    filter={"lang": "en"},
)
print(plan["admit"])
print([(arm["space"], arm["fetch"], arm["exact"]) for arm in plan["arms"]])
print(plan["fusion"])
```

*Output*
```text
{'shape': 'sorted', 'admitted': 3}
[('default', 50, True), ('sparse', 50, True)]
{'type': 'rrf', 'k': 60.0}
```

| Key | Value |
|---|---|
| `admit` | How the query applies the filter. The shape `all` admits every record, and `bitmap` reads the columns of [`indexed_fields`](metadata_filtering.md#declaring-the-fields-you-filter-on). The shapes `sorted`, `bounded`, and `predicate` read the metadata of records, for a filter that names a field outside `indexed_fields`. |
| `arms` | One `dict` for each arm. The space `default` holds the dense vectors. `exact` is `True` where the arm scores every record that the filter admits, and `False` where it searches the graph. `cost_ns` estimates the work of the arm, to compare the arms of one query. |
| `fusion` | The fusion, or `None` for one arm |

## Statistics

[`get_stats()`](utilities.md#statistics) adds these keys for an index with a sparse space. Each value is a string.

| Key | Value |
|---|---|
| `sparse_space` | The name of the space |
| `sparse_weighting` | `bm25` or `dot` |
| `sparse_records` | The number of records in the space |
| `sparse_postings` | The number of postings |
| `sparse_dead_postings` | The number of those postings that belong to removed records |
| `sparse_memory_mb` | The memory that the postings take, in megabytes |
| `sparse_tokenizer` | `simple`, or `external` for a callable. A space with a tokenizer has this key and the next two. |
| `term_count` | The number of distinct terms |
| `dictionary_memory_mb` | The memory that the terms take, in megabytes |
