# Integrations

Two packages connect ZeusDB to AI frameworks. Each provides a `ZeusDBVectorStore` that implements the framework's vector store interface.

- ✅ **[LangChain](langchain.md)**: Similarity and MMR search, metadata filtering, quantization, persistence, and async support.
- ✅ **[LlamaIndex](llamaindex.md)**: Direct queries, MMR search, metadata filtering with `AND`, `OR`, and `NOT`, deletion by document, quantization, persistence, and async support.

## Compatibility

Each package declares the releases it works with.

| Integration | Package Name | ZeusDB | Framework Version |
|---|---|---|---|
| LangChain | `langchain-zeusdb` | `zeusdb>=0.3.0,<0.4.0` | `langchain-core>=1.3.3,<2.0.0` |
| LlamaIndex | `llama-index-vector-stores-zeusdb` | `zeusdb>=0.3.0,<0.4.0` | `llama-index-core>=0.14.6,<0.15` |

## Contribute / Request
To ask for an integration, open an issue in the [zeusdb repository](https://github.com/ZeusDB/zeusdb/issues). To add a guide, open a pull request there.




```{toctree}
:maxdepth: 1
:hidden:

langchain
llamaindex
```
