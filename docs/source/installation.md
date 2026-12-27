# Installation

Install the `zeusdb` package with uv, or with pip.

```bash
uv pip install zeusdb
```

```bash
pip install zeusdb
```

## Python version support

`zeusdb` supports Python 3.10, 3.11, 3.12, 3.13, 3.14, and 3.15. [Platform support](vector_database/upgrading.md#platform-support) lists the systems that have a wheel.

## Dependencies

Installing `zeusdb` also installs these packages.

| Package | Version installed |
|---------|---------------------------|
| [zeusdb-vector-database](https://github.com/ZeusDB/zeusdb-vector-database) | 0.15.x (`>=0.15.0,<0.16.0`) |
| [NumPy](https://numpy.org/) | `>=2.2.6,<3.0.0` (required by the vector database) |
