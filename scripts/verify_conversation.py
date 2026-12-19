
import asyncio  # Import asynchronous execution utilities

from pathlib import Path  # Import filesystem path utilities

from tempfile import TemporaryDirectory  # Import temporary database directory management

from backend.app.db.database import initialize_database  # Import database initialization

from backend.app.repositories.conversation_repository import ConversationRepository  # Import the conversation repository

from backend.app.schemas.conversation import ConversationCreate, ConversationMessageRequest  # Import conversation request schemas

from backend.app.services.ollama_chat_service import OllamaChatService  # Import the live Ollama chat service

from backend.app.services.conversation_service import ConversationService  # Import the multi-turn conversation service


async def main():  # Define the asynchronous verification function

    print("\n===== VOXEVAL AI MULTI-TURN VERIFICATION =====")  # Display the verification heading

    with TemporaryDirectory() as temp_dir:  # Create an isolated temporary database directory

        db_path = Path(temp_dir) / "conversation_test.db"  # Define the temporary database path

        initialize_database(db_path)  # Initialize the temporary database

        repository = ConversationRepository(db_path)  # Create an isolated conversation repository

        service = ConversationService(repository, OllamaChatService())  # Create the live conversation service

        conversation = repository.create_conversation(  # Create a research conversation
            ConversationCreate(
                title="Context Retention Experiment",
                model="qwen2.5:3b",
                system_prompt="You are a concise assistant. Answer accurately using the conversation history.",
            )
        )

        conversation_id = conversation["id"]  # Extract the unique conversation identifier

        prompts = [  # Define the multi-turn research experiment
            "My research project is called VoxEval AI. Remember this project name.",
            "The project evaluates speech conversational AI using large language models.",
            "What is the name of my research project and what does it evaluate?",
        ]

        results = []  # Create a list for the actual inference results

        for index, prompt in enumerate(prompts, start=1):  # Execute each conversation turn

            print(f"\n===== TURN {index} =====")  # Display the current turn number

            print(f"USER: {prompt}")  # Display the user prompt

            result = await service.send_message(  # Generate a contextual AI response
                conversation_id,
                ConversationMessageRequest(
                    prompt=prompt,
                    temperature=0.1,
                    max_tokens=128,
                ),
            )

            results.append(result)  # Retain the measured inference result

            print(f"ASSISTANT: {result.response}")  # Display the actual assistant response

            print(f"Context messages: {result.context_messages}")  # Display the supplied context size

            print(result.metrics.model_dump_json(indent=4))  # Display actual inference performance metrics

        history = repository.get_messages(conversation_id)  # Retrieve the complete saved conversation

        assert len(history) == 6  # Verify that all three complete turns were saved

        assert [item.context_messages for item in results] == [2, 4, 6]  # Verify correct context growth using Pydantic object attributes

        print("\n===== CONVERSATION VERIFICATION =====")  # Display the verification summary

        print(f"Stored messages: {len(history)}")  # Display the stored message count

        print(f"Completed turns: {len(results)}")  # Display the completed turn count

        name_recalled = "voxeval" in results[-1].response.lower()  # Perform a basic project-name recall check

        print(f"Project name recall: {'PASS' if name_recalled else 'FAIL'}")  # Display the recall check result

        print("[SUCCESS] Multi-turn storage and context pipeline verified.")  # Confirm successful technical verification

        if not name_recalled:  # Check whether the model failed the recall experiment

            print("[RESEARCH OBSERVATION] The model failed the basic name recall check.")  # Report model quality separately


if __name__ == "__main__":  # Execute the script when run as a module

    asyncio.run(main())  # Start the asynchronous verification function
