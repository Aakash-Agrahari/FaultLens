from pydantic import BaseModel, Field

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.language_models.fake_chat_models import (
    FakeListChatModel,
)
from langchain_core.exceptions import OutputParserException


# STEP 1: Define the expected response structure
class IncidentAnalysis(BaseModel):

    root_cause: str

    confidence: int = Field(
        ge=0,
        le=100,
        description="Confidence score between 0 and 100"
    )

    evidence: list[str]


# STEP 2: Create a Pydantic output parser
parser = PydanticOutputParser(
    pydantic_object=IncidentAnalysis
)

print("TEST 1 PASSED: Output schema and parser created.")


# STEP 3: Test valid structured output
valid_response = """
{
    "root_cause": "Connection pool exhaustion",
    "confidence": 90,
    "evidence": [
        "Connection pool exhausted",
        "Database connection timeout"
    ]
}
"""

parsed_result = parser.parse(valid_response)

assert parsed_result.root_cause == "Connection pool exhaustion"
assert parsed_result.confidence == 90
assert len(parsed_result.evidence) == 2

print("TEST 2 PASSED: Valid output parsed.")


# STEP 4: Test invalid confidence value
invalid_response = """
{
    "root_cause": "Connection pool exhaustion",
    "confidence": 150,
    "evidence": ["Database timeout"]
}
"""

try:
    parser.parse(invalid_response)

    raise AssertionError(
        "Invalid confidence value was accepted."
    )

except (OutputParserException, ValueError):
    print("TEST 3 PASSED: Invalid output rejected.")


# STEP 5: Create a prompt
prompt = PromptTemplate(
    template=(
        "Analyze this incident: {incident}\n\n"
        "{format_instructions}"
    ),
    input_variables=["incident"],
    partial_variables={
        "format_instructions": parser.get_format_instructions()
    },
)


# STEP 6: Simulate an LLM that initially returns invalid output
fake_model = FakeListChatModel(
    responses=[
        "This is not valid JSON.",
        """
        {
            "root_cause": "Connection pool exhaustion",
            "confidence": 95,
            "evidence": [
                "Connection pool exhausted",
                "Database connection timeout"
            ]
        }
        """
    ]
)


# STEP 7: Build the validation chain
chain = prompt | fake_model | parser

# Retry when parsing fails.
retry_chain = chain.with_retry(
    retry_if_exception_type=(OutputParserException,),
    stop_after_attempt=2,
    wait_exponential_jitter=False,
)


# STEP 8: Execute
result = retry_chain.invoke(
    {
        "incident": "Database connection timeout"
    }
)

assert isinstance(result, IncidentAnalysis)

assert result.confidence == 95

assert result.root_cause == "Connection pool exhaustion"

print("TEST 4 PASSED: Invalid first response retried successfully.")

print("\nVALIDATED RESULT:")
print(result.model_dump())

print("\nAll Output Validation and Retry tests passed!")
