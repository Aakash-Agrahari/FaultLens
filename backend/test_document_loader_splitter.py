from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter


# STEP 1: Load the document
loader = TextLoader(
    "sample_incident.txt",
    encoding="utf-8"
)

documents = loader.load()

assert len(documents) == 1

print("TEST 1 PASSED: Document loaded.")

# STEP 2: Inspect document content and metadata
document = documents[0]

assert "Database Connection Failure" in document.page_content

print("TEST 2 PASSED: Document content retrieved.")

print("Metadata:", document.metadata)

# STEP 3: Create a text splitter
splitter = RecursiveCharacterTextSplitter(
    chunk_size=200,
    chunk_overlap=40
)

# STEP 4: Split the document
chunks = splitter.split_documents(documents)

assert len(chunks) > 1

print("TEST 3 PASSED: Document split into chunks.")

# STEP 5: Verify the chunks
for index, chunk in enumerate(chunks):

    print(f"\nCHUNK {index + 1}")
    print(chunk.page_content)

    assert len(chunk.page_content) <= 200

    assert chunk.metadata["source"].endswith(
        "sample_incident.txt"
    )

print("\nTEST 4 PASSED: Chunk content and metadata verified.")

print("\nAll Document Loader and Text Splitter tests passed!")