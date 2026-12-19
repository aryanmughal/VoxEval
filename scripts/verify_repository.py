
import json  # Import JSON formatting utilities

from pathlib import Path  # Import filesystem path utilities

from tempfile import TemporaryDirectory  # Import temporary directory management

from backend.app.db.database import initialize_database  # Import database initialization

from backend.app.repositories.conversation_repository import ConversationRepository  # Import the repository class

from backend.app.schemas.conversation import (  # Import validated data schemas
    ConversationCreate,
    ConversationUpdate,
    MessageCreate,
)


def main():  # Define the repository verification function

    print("\n===== VOXEVAL AI REPOSITORY VERIFICATION =====")  # Display the verification heading

    with TemporaryDirectory() as temp_dir:  # Create an isolated temporary directory

        db_path = Path(temp_dir) / "repository_test.db"  # Define the temporary database path

        initialize_database(db_path)  # Initialize the temporary database

        repository = ConversationRepository(db_path)  # Create a repository using the temporary database

        conversation = repository.create_conversation(  # Create a sample conversation
            ConversationCreate(
                title="AI Research Discussion",  # Define the conversation title
                model="qwen2.5:3b",  # Select the local language model
                system_prompt="You are an AI research assistant.",  # Define assistant behaviour
            )
        )

        conversation_id = conversation["id"]  # Extract the unique conversation identifier

        print("\n[1] CONVERSATION CREATED")  # Display the creation result
        print(json.dumps(conversation, indent=4))  # Display the stored conversation

        repository.add_message(  # Store a sample user message
            conversation_id,
            MessageCreate(
                role="user",  # Identify the message as user input
                content="What is speech recognition?",  # Define the sample question
            ),
        )

        repository.add_message(  # Store a simulated assistant response
            conversation_id,
            MessageCreate(
                role="assistant",  # Identify the message as an AI response
                content="Speech recognition converts spoken language into text.",  # Define sample response text
                model="qwen2.5:3b",  # Record the example model name
                latency_seconds=5.2,  # Store illustrative latency
                generated_tokens=12,  # Store an illustrative token count
                tokens_per_second=6.0,  # Store illustrative throughput
            ),
        )

        print("\n[2] MESSAGE HISTORY SAVED")  # Display message storage confirmation

        detail = repository.get_conversation_detail(conversation_id)  # Retrieve the conversation and messages

        print(json.dumps(detail, indent=4))  # Display the complete conversation history

        assert len(detail["messages"]) == 2  # Verify that both messages were stored

        updated = repository.update_conversation(  # Update the conversation title
            conversation_id,
            ConversationUpdate(title="Speech AI Research"),
        )

        assert updated["title"] == "Speech AI Research"  # Verify that the title was updated

        print("\n[3] CONVERSATION UPDATED")  # Display update confirmation

        print(updated["title"])  # Display the updated title

        conversations = repository.list_conversations()  # Retrieve all saved conversations

        assert len(conversations) == 1  # Verify that the conversation list contains one record

        print("\n[4] CONVERSATIONS RETRIEVED")  # Display retrieval confirmation

        print(f"Total conversations: {len(conversations)}")  # Display the record count

        deleted = repository.delete_conversation(conversation_id)  # Delete the sample conversation

        assert deleted is True  # Verify successful deletion

        assert repository.get_conversation(conversation_id) is None  # Verify that the conversation was removed

        assert repository.get_messages(conversation_id) == []  # Verify cascade deletion of messages

        print("\n[5] CONVERSATION AND MESSAGES DELETED")  # Display deletion confirmation

        print("\n[SUCCESS] All repository CRUD operations verified.")  # Display final success message


if __name__ == "__main__":  # Execute the verification when the module runs directly

    main()  # Run the repository verification function
