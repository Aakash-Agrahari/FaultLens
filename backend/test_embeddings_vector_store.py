from langchain_core.embeddings import Embeddings
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore

class DemoEmbeddings(Embeddings):
    """
    Demonstration embeddings.

    These predefined vectors simulate similar meanings.
    They are NOT production semantic embeddings.
    """

    def embed_documents(self, texts):
        return [self._embed(text) for text in texts]

    def embed_query(self, text):
        return self._embed(text)

    def _embed(self, text):

        text = text.lower()

        if "database" in text or "connection" in text:
            return [1.0, 0.0, 0.0]

        if "pool" in text or "timeout" in text:
            return [0.9, 0.1, 0.0]

        if "payment" in text or "transaction" in text:
            return [0.0, 1.0, 0.0]

        return [0.0, 0.0, 1.0]

# STEP 1: Create embedding instance
embeddings = DemoEmbeddings()

print("TEST 1 PASSED: Embedding model initialized.")

# STEP 2: Create sample incident documents
documents = [
    Document(
        page_content="Database connection timeout detected.",
        metadata={"incident_id": 101, "category": "database"},
    ),
    Document(
        page_content="Connection pool exhausted.",
        metadata={"incident_id": 102, "category": "database"},
    ),
    Document(
        page_content="Payment transaction failed.",
        metadata={"incident_id": 103, "category": "payment"},
    ),
]

# STEP 3: Create an in-memory vector store
vector_store = InMemoryVectorStore(
    embedding=embeddings
)

print("TEST 2 PASSED: Vector store initialized.")

# STEP 4: Add documents to vector store
ids = vector_store.add_documents(documents)

assert len(ids) == 3

print("TEST 3 PASSED: Documents stored as vectors.")

# STEP 5: Search for similar documents
results = vector_store.similarity_search(
    query="Database connection failure",
    k=2,
)

assert len(results) == 2

print("TEST 4 PASSED: Similarity search executed.")

# STEP 6: Verify retrieved metadata
for document in results:
    print(
        document.metadata["incident_id"],
        document.page_content,
    )

assert all(
    document.metadata["category"] == "database"
    for document in results
)

print("TEST 5 PASSED: Relevant database records retrieved.")

print("\nAll Embeddings and Vector Store tests passed!")