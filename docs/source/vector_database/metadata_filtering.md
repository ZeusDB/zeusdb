# Metadata Filtering

A filter names the metadata that a record must have. A search with a filter ranks the records that match it.

```python
from zeusdb import VectorDatabase

vdb = VectorDatabase()
index = vdb.create("hnsw", dim=4)
index.add([
    {"id": "doc_1", "values": [0.1, 0.9, 0.1, 0.1],
     "metadata": {"author": "Alice", "year": 2024, "tags": ["ai", "science"], "lang": "en"}},
    {"id": "doc_2", "values": [0.3, 0.7, 0.2, 0.1],
     "metadata": {"author": "Bob", "year": 2025, "tags": ["cooking"], "lang": "de"}},
    {"id": "doc_3", "values": [0.9, 0.1, 0.1, 0.2],
     "metadata": {"author": "Alice", "year": 2026, "tags": ["ai"]}},
])


def matches(filter):
    return [hit["id"] for hit in index.search([0.1, 0.9, 0.1, 0.1], filter=filter)]


print(matches({"author": "Alice"}))
print(matches({"author": "Alice", "year": {"gte": 2025}}))
```

*Output*
```text
['doc_1', 'doc_3']
['doc_3']
```

A record matches a filter with several fields where every one of them holds. [`query()`](sparse_and_hybrid_search.md#arguments-of-query), and the calls that [count](utilities.md#count-records) and [remove](utilities.md#remove-records) records, take the same filters.

## Supported Types

A metadata value comes back as the type that you stored, and a NumPy scalar as its Python type. Convert a value of another type to one of these.

| Type | Example | Convert to it |
|---|---|---|
| `str` | `"Alice"` | A `datetime` or a `date` with `isoformat()`, and a `uuid.UUID` with `str()` |
| `int`, from -2^63 to 2^63 - 1 | `2024` | A larger number with `str()` |
| `float`, except NaN and infinity | `4.5` | A `Decimal` with `float()`, and a `datetime` that you filter by range with `timestamp()` |
| `bool` | `True` | |
| `None` | `None` | A float that is NaN |
| `list` | `["ai", "science"]` | A `tuple` or a `set` with `list()`, and a NumPy array with `tolist()` |
| `dict` with `str` keys | `{"kind": "web"}` | |

## Filter Operators Reference

A field of a filter takes a plain value, or a `dict` of operators that must all hold. Leave out a field that has no operator, since an empty `dict` matches every record.

| Operator | It takes | A record matches where the field | Example |
|---|---|---|---|
| A plain value | | Equals the value | `{"author": "Alice"}` |
| `eq` or `ne` | A value | Equals it, or differs from it | `{"source": {"eq": {"kind": "web"}}}` |
| `gt`, `gte`, `lt`, or `lte` | A number | Is above it, at least it, below it, or at most it | `{"year": {"gte": 2024, "lt": 2026}}` |
| `in` or `nin` | A list | Equals one of its values, or none of them | `{"lang": {"in": ["en", "de"]}}` |
| `contains` | A value | Is a `str` that contains it, or a list that holds it | `{"tags": {"contains": "ai"}}` |
| `startswith` or `endswith` | A `str` | Is a `str` that starts with it, or ends with it | `{"file": {"endswith": ".pdf"}}` |
| `any` or `all` | A list | Is a list that holds one of its values, or every one. A field with a single value counts as a list of one. | `{"tags": {"any": ["ai", "ml"]}}` |
| `exists` or `is_missing` | `True` or `False` | Is present, or is absent. `False` means the opposite. | `{"lang": {"exists": True}}` |
| `is_null` | `True` or `False` | Holds `None`. `False` matches every other record, with the field or without it. | `{"lang": {"is_null": True}}` |

Pass `in`, `nin`, `any`, and `all` a list for a single value as well, and match a nested `dict` with `eq`. Numbers compare by value, so `10` equals `10.0`.

## Match records without a field

`ne` and `nin` match records that have the field. To match the records without it as well, negate a filter with `$not`.

```python
print(matches({"lang": {"ne": "en"}}))
print(matches({"$not": {"lang": "en"}}))
print(matches({"lang": {"is_missing": True}}))
```

*Output*
```text
['doc_2']
['doc_2', 'doc_3']
['doc_3']
```

## Boolean composition

`$and`, `$or`, and `$not` combine whole filters, and can stand beside the fields of a filter.

```python
print(matches({"$or": [{"lang": "de"}, {"year": {"gte": 2026}}]}))
print(matches({"author": "Alice", "$or": [{"lang": "de"}, {"year": {"gte": 2026}}]}))
```

*Output*
```text
['doc_2', 'doc_3']
['doc_3']
```

| Key | It takes | A record matches where |
|---|---|---|
| `$and` | A list of filters | Every one of them matches. An empty list matches every record. |
| `$or` | A list of filters | At least one of them matches. An empty list matches none. |
| `$not` | One filter | That filter does not match. |

Groups nest up to 10 levels, with the whole filter as the first. Give a metadata field another name than these three, so that a filter can name it.

## Errors from a filter

A filter raises these errors before any record is read.

| What the filter holds | The error | What to do |
|---|---|---|
| An operator that the table above does not list, or a nested `dict` as a plain value | `ValueError` | Correct the name, or match the `dict` with `eq`. |
| `exists`, `is_missing`, or `is_null` with a value other than a `bool` | `ValueError` | Pass `True` or `False`. |
| NaN, infinity, or an `int` out of range | `ValueError` | Use a value that [Supported Types](#supported-types) lists. |
| A value of another type | `TypeError` | Convert the value, as [Supported Types](#supported-types) shows. |
| One filter in place of the list of `$and` or `$or`, a list for `$not`, or more than 10 levels | `ValueError` | Follow the table of [Boolean composition](#boolean-composition). |

## Declaring the fields you filter on

Pass the fields that you filter on to `create()` as `indexed_fields`. The index then answers a filter on them from columns, in place of reading the metadata of every record, and returns the same hits in less time.

```python
catalog = vdb.create("hnsw", dim=4, indexed_fields=["author", "year"])
catalog.add({"id": "doc_1", "values": [0.1, 0.9, 0.1, 0.1], "metadata": {"author": "Alice", "year": 2024}})

# The shape "bitmap" means that the filter reads the columns.
plan = catalog.explain([{"vector": [0.1, 0.9, 0.1, 0.1]}], filter={"author": "Alice"})
print(plan["admit"]["shape"])
```

*Output*
```text
bitmap
```

Declare only the fields that you filter on, up to 32, since each one takes memory for every record, and more where nearly every record has its own value. The first search that filters on another field writes a [log record](logging.md#log-records) that names it, so that you can declare it in your next index.

## How a filtered search runs

The filter decides which records the search ranks, so `top_k` stays the number of hits that you want. Where a filter matches up to 5,000 records, the search scores every one of them. Where it matches more, the search goes through the graph, and ranks the matching records that it reaches.
