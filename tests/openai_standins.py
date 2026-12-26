"""
Stand-ins for the OpenAI classes that the integration guides use.

Each install function replaces the classes that a guide imports, for the length
of one test. An embedding depends on the letters of its text alone, and a chat
model returns a fixed answer or its own prompt. The key prompt returns a
placeholder, and a connection to any host other than this machine raises
ConnectionRefusedError.
"""

import getpass
import math
import socket
import zlib

DIMENSION = 1536
KEY = "not-a-key"
LOOPBACK = {"127.0.0.1", "::1", "localhost"}


def embed(text: str) -> list:
    """Return a unit vector that counts the three-letter runs of `text`."""
    padded = f"  {text.lower()} "
    vector = [0.0] * DIMENSION
    for start in range(len(padded) - 2):
        run = padded[start:start + 3].encode("utf-8")
        vector[zlib.crc32(run) % DIMENSION] += 1.0
    length = math.sqrt(sum(value * value for value in vector))
    return [value / length for value in vector]


def refuse_connections(monkeypatch):
    """Raise ConnectionRefusedError for a connection that leaves this machine."""
    connect = socket.socket.connect
    getaddrinfo = socket.getaddrinfo

    def check(host):
        name = host.decode() if isinstance(host, bytes) else host
        if name is not None and name not in LOOPBACK:
            raise ConnectionRefusedError(f"the guides reach no host, and a sample asked for {name}")

    def guarded_connect(self, address):
        if isinstance(address, tuple):
            check(address[0])
        return connect(self, address)

    def guarded_getaddrinfo(host, *args, **kwargs):
        check(host)
        return getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)
    monkeypatch.setattr(socket, "getaddrinfo", guarded_getaddrinfo)


def answer_the_key_prompt(monkeypatch):
    """Give the guides' key prompt a placeholder, and restore the variable it sets."""
    monkeypatch.setenv("OPENAI_API_KEY", KEY)
    monkeypatch.setattr(getpass, "getpass", lambda prompt="": KEY)


def install_for_langchain(monkeypatch):
    """Replace the classes of langchain-openai that the LangChain guide imports."""
    import langchain_openai
    from langchain_core.embeddings import Embeddings
    from langchain_core.language_models import FakeListChatModel

    class StandInEmbeddings(Embeddings):
        def __init__(self, model):
            self.model = model

        def embed_documents(self, texts):
            return [embed(text) for text in texts]

        def embed_query(self, text):
            return embed(text)

    def chat_model():
        return FakeListChatModel(responses=["A fixed answer."])

    refuse_connections(monkeypatch)
    answer_the_key_prompt(monkeypatch)
    monkeypatch.setattr(langchain_openai, "OpenAIEmbeddings", StandInEmbeddings)
    monkeypatch.setattr(langchain_openai, "ChatOpenAI", chat_model)


def install_for_llamaindex(monkeypatch):
    """Replace the OpenAI classes that the LlamaIndex guide imports."""
    import llama_index.embeddings.openai
    import llama_index.llms.openai
    from llama_index.core.embeddings import BaseEmbedding
    from llama_index.core.llms import MockLLM

    class StandInEmbedding(BaseEmbedding):
        def _get_text_embedding(self, text):
            return embed(text)

        def _get_query_embedding(self, query):
            return embed(query)

        async def _aget_query_embedding(self, query):
            return embed(query)

    def embedding(model):
        return StandInEmbedding(model_name=model)

    def language_model(model):
        return MockLLM()

    refuse_connections(monkeypatch)
    answer_the_key_prompt(monkeypatch)
    monkeypatch.setattr(llama_index.embeddings.openai, "OpenAIEmbedding", embedding)
    monkeypatch.setattr(llama_index.llms.openai, "OpenAI", language_model)
