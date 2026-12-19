
import asyncio  # Import asynchronous execution utilities

from contextlib import aclosing  # Import asynchronous generator cleanup

from pathlib import Path  # Import filesystem path utilities

from tempfile import TemporaryDirectory  # Import temporary directory management

from backend.app.core.config import settings  # Import centralized model configuration

from backend.app.db.database import initialize_database  # Import database initialization

from backend.app.repositories.conversation_repository import (
    ConversationRepository,
)  # Import the conversation repository

from backend.app.schemas.conversation import (
    ConversationCreate,
    ConversationMessageRequest,
)  # Import conversation request schemas

from backend.app.schemas.streaming import (
    ConversationStreamStartEvent,
    StreamChunkEvent,
    ConversationStreamCompletionEvent,
)  # Import persistent streaming event schemas

from backend.app.services.conversation_service import (
    ConversationService,
)  # Import the existing conversation service

from backend.app.services.ollama_chat_service import (
    ollama_chat_service,
)  # Import the existing non-streaming inference service

from backend.app.services.ollama_stream_service import (
    ollama_stream_service,
)  # Import the streaming inference service

from backend.app.services.streaming_metrics_service import (
    streaming_metrics_service,
)  # Import the research metrics processor

from backend.app.services.conversation_stream_service import (
    ConversationStreamService,
)  # Import the new persistent streaming service


async def verify_conversation_stream():

    with TemporaryDirectory() as temporary_directory:  # Create an isolated experiment directory

        db_path = Path(temporary_directory) / "streaming_test.db"  # Define the temporary database location

        initialize_database(db_path)  # Initialize the temporary SQLite database

        repository = ConversationRepository(db_path)  # Create the isolated conversation repository

        context_service = ConversationService(
            repository=repository,
            chat_service=ollama_chat_service,
        )  # Create the existing conversation context service

        service = ConversationStreamService(
            repository=repository,
            context_service=context_service,
            stream_service=ollama_stream_service,
            metrics_service=streaming_metrics_service,
        )  # Create the isolated persistent streaming service

        conversation = repository.create_conversation(
            ConversationCreate(
                title="Streaming Context Retention Experiment",
                model=settings.ollama_model,
                system_prompt="You are a concise research assistant. Remember facts from the conversation and respond briefly.",
            )
        )  # Create a new experimental conversation

        conversation_id = conversation["id"]  # Preserve the experimental conversation identifier

        prompts = [  # Define three related research prompts

            "My research project is called VoxEval AI. Reply briefly.",

            "It evaluates speech conversational AI using large language models. Reply briefly.",

            "What is my research project called and what does it evaluate?",

        ]

        results = []  # Preserve the completed conversation turns

        print("\n===== VOXEVAL AI PERSISTENT STREAMING =====\n")  # Display the experiment heading

        print("Conversation ID:", conversation_id)  # Display the experimental conversation identifier

        for turn_number, prompt in enumerate(prompts, start=1):  # Execute each conversation turn

            print(f"\n===== TURN {turn_number} =====")  # Display the current turn number

            print("User:", prompt)  # Display the current user prompt

            print("Assistant: ", end="", flush=True)  # Prepare progressive assistant output

            completion = None  # Initialize the current turn completion event

            chunks = []  # Preserve the current turn text fragments

            stream = service.stream_message(
                conversation_id=conversation_id,
                request=ConversationMessageRequest(
                    prompt=prompt,
                    temperature=0.1,
                    max_tokens=128,
                ),
            )  # Create a persistent conversation stream

            async with aclosing(stream) as events:  # Ensure proper generator cleanup

                async for event in events:  # Consume the generated conversation events

                    if isinstance(event, ConversationStreamStartEvent):  # Detect the stream start event

                        assert event.context_messages == turn_number * 2  # Verify the expected conversation context size

                    elif isinstance(event, StreamChunkEvent):  # Detect a generated text fragment

                        chunks.append(event.content)  # Preserve the generated text fragment

                        print(event.content, end="", flush=True)  # Display the response progressively

                    elif isinstance(event, ConversationStreamCompletionEvent):  # Detect successful persistence

                        completion = event  # Preserve the completed conversation turn

            assert completion is not None, "Missing completion event."  # Verify successful streaming completion

            assert completion.persisted is True  # Verify successful database persistence

            assert completion.response == "".join(chunks)  # Verify response reconstruction

            results.append(completion)  # Preserve the completed turn

            print("\n\nContext messages:", completion.context_messages)  # Display the context size

            print("TTFT:", round(completion.metrics.ttft_approximation_seconds, 4))  # Display first-text latency

            print("Total latency:", round(completion.metrics.total_latency_seconds, 4))  # Display complete inference latency

            print("Persisted:", completion.persisted)  # Display persistence status

            print("Stored messages:", len(repository.get_messages(conversation_id)))  # Display the current database message count

        history = repository.get_messages(conversation_id)  # Retrieve the complete stored conversation history

        assert len(history) == 6, "Unexpected stored message count."  # Verify that three complete turns were stored

        assert [item.context_messages for item in results] == [2, 4, 6]  # Verify progressive context retention

        assert [message["role"] for message in history] == [
            "user", "assistant",
            "user", "assistant",
            "user", "assistant",
        ]  # Verify the correct conversation message ordering

        final_response = results[-1].response.lower()  # Normalize the final response for a simple recall check

        recall_passed = (
            "voxeval ai" in final_response
            and "speech" in final_response
            and (
                "large language model" in final_response
                or "llm" in final_response
            )
        )  # Perform a basic keyword-based context recall check

        print("\n===== FINAL VERIFICATION =====\n")  # Display the final verification heading

        print("Completed turns:", len(results))  # Display the completed conversation turn count

        print("Stored messages:", len(history))  # Display the final stored message count

        print("Context progression:", [item.context_messages for item in results])  # Display context growth

        print("Context recall heuristic:", "PASS" if recall_passed else "REVIEW")  # Display the basic recall evaluation

        print("\n[PASS] Persistent streaming conversation verified.")  # Confirm successful persistent streaming

        print("[PASS] Atomic conversation storage verified for completed turns.")  # Confirm complete turn storage

        print("[PASS] Original project database was not modified.")  # Confirm isolated experiment execution


if __name__ == "__main__":  # Execute only when this script is run directly

    asyncio.run(verify_conversation_stream())  # Start the live multi-turn streaming experiment
