from langchain_core.messages import (
    HumanMessage,
    AIMessage,
    SystemMessage,
)

from langchain_core.chat_history import (
    InMemoryChatMessageHistory,
)


# Create conversation history
history = InMemoryChatMessageHistory()

# First interaction
history.add_message(
    HumanMessage(content="Investigate database timeout.")
)

history.add_message(
    AIMessage(content="Connection pool exhaustion detected.")
)

# Second interaction
history.add_message(
    HumanMessage(content="How can I fix it?")
)

# Display conversation history
for message in history.messages:

    print(
        f"{message.type}: {message.content}"
    )


# Verify stored messages
assert len(history.messages) == 3

assert history.messages[0].type == "human"
assert history.messages[1].type == "ai"
assert history.messages[2].type == "human"

print("\nAll chat history tests passed!")