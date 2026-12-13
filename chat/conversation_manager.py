def build_conversation(messages):
    """
    Builds conversation history for the LLM.
    """

    conversation = ""

    # Keep only the last 20 messages
    messages = messages[-20:]

    for message in messages:

        role = message["role"].capitalize()

        conversation += (
            f"{role}:\n"
            f"{message['content']}\n\n"
        )

    return conversation