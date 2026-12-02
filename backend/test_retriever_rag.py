from langchain_core.embeddings import Embeddings
from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.language_models.fake_chat_models import (
    FakeListChatModel,
)


# STEP 1: Create demonstration embeddings
class DemoEmbeddings(Embeddings):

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


embeddings = DemoEmbeddings()


# STEP 2: Prepare historical incident documents
documents = [
    Document(
        page_content=(
            "Incident 101: Database connection timeout. "
            "The connection pool maximum was configured "
            "to 5, causing connection exhaustion."
        ),
        metadata={"incident_id": 101},
    ),
    Document(
        page_content=(
            "Incident 102: Payment transaction failures "
            "were caused by an external payment gateway."
        ),
        metadata={"incident_id": 102},
    ),
    Document(
        page_content=(
            "Incident 103: Database connections failed "
            "because the connection pool was exhausted."
        ),
        metadata={"incident_id": 103},
    ),
]


# STEP 3: Create vector store
vector_store = InMemoryVectorStore(
    embedding=embeddings
)

vector_store.add_documents(documents)

print("TEST 1 PASSED: Historical incidents stored.")


# STEP 4: Convert vector store into a retriever
retriever = vector_store.as_retriever(
    search_kwargs={"k": 2}
)

query = "Why are database connections failing?"

retrieved_documents = retriever.invoke(query)

assert len(retrieved_documents) == 2

print("TEST 2 PASSED: Retriever found relevant documents.")

for document in retrieved_documents:
    print(
        "Incident:",
        document.metadata["incident_id"]
    )


# STEP 5: Prepare retrieved context
context = "\n\n".join(
    document.page_content
    for document in retrieved_documents
)

assert "database" in context.lower()

print("TEST 3 PASSED: Retrieved context prepared.")


# STEP 6: Create the RAG prompt
prompt = ChatPromptTemplate.from_template(
    """
    You are a FaultLens incident investigation assistant.

    Answer the question using only the provided context.

    If the context does not contain the answer,
    say that there is insufficient evidence.

    Context:
    {context}

    Question:
    {question}
    """
)

prompt_value = prompt.invoke(
    {
        "context": context,
        "question": query,
    }
)

print("TEST 4 PASSED: RAG prompt created.")


# STEP 7: Simulate the LLM response
fake_model = FakeListChatModel(
    responses=[
        "The historical incidents indicate that "
        "database connection failures were caused "
        "by connection-pool exhaustion. In one incident, "
        "the maximum pool size was configured to 5."
    ]
)

# Build a simple generation chain
rag_chain = prompt | fake_model | StrOutputParser()

answer = rag_chain.invoke(
    {
        "context": context,
        "question": query,
    }
)

assert "connection-pool exhaustion" in answer

print("TEST 5 PASSED: Simulated LLM generated an answer.")

print("\nRAG ANSWER:")
print(answer)

print("\nAll Retriever and RAG tests passed!")
