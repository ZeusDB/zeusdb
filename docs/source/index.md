# ZeusDB Documentation

The `zeusdb` package installs ZeusDB Vector Database, which stores vectors with their metadata, and finds records by vector, by text, or by both at once. Its engine, written in Rust, runs inside your Python process.

Use it for semantic search, for recommendations, or to retrieve context for a large language model (LLM), on its own or through [LangChain and LlamaIndex](vector_database/integrations/index.md).

::::{grid} 2
:::{grid-item-card}
:shadow: md
:text-align: center
:padding: 3
:link: installation
:link-type: doc


<img src="_static/zeusdb-core-logo.svg" alt="Installation" width="52" height="52" style="margin-bottom: 1rem;">

**[ZeusDB Core Installation](installation.md)**  
Install the `zeusdb` package.
:::

:::{grid-item-card}  
:shadow: md
:text-align: center
:padding: 3
:link: vector_database/index
:link-type: doc

<img src="_static/zeusdb-vector-database-logo.svg" alt="ZeusDB Vector Database" width="52" height="52" style="margin-bottom: 1rem;">

**[ZeusDB Vector Database](vector_database/index.md)**  
Create, fill, search, and save an index.
:::
::::

```{toctree}
:maxdepth: 3
:caption: Module Navigation
:hidden:
installation
vector_database/index.md
```
