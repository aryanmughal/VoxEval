
from datetime import datetime, timezone  # Import timezone-aware timestamp utilities

from pathlib import Path  # Import filesystem path utilities

from uuid import uuid4  # Import the function used to generate unique identifiers

from backend.app.core.config import settings  # Import application configuration

from backend.app.db.database import get_db_connection  # Import the managed database connection

from backend.app.schemas.conversation import (  # Import conversation and message schemas
    ConversationCreate,
    ConversationUpdate,
    MessageCreate,
)


def utc_now() -> str:  # Define a reusable UTC timestamp function

    return datetime.now(timezone.utc).isoformat()  # Return the current time in ISO 8601 format


class ConversationRepository:  # Define the repository responsible for database operations

    def __init__(self, db_path: Path | str | None = None):  # Initialize the repository

        self.db_path = db_path  # Store an optional custom database path


    def create_conversation(self, request: ConversationCreate) -> dict:  # Create a new conversation

        conversation_id = str(uuid4())  # Generate a unique conversation identifier

        timestamp = utc_now()  # Generate the conversation creation timestamp

        model_name = request.model or settings.ollama_model  # Select the requested or default model

        with get_db_connection(self.db_path) as connection:  # Open a managed database connection

            connection.execute(  # Insert the new conversation into the database
                """
                INSERT INTO conversations (
                    id, title, model, system_prompt,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    conversation_id,  # Store the unique identifier
                    request.title,  # Store the conversation title
                    model_name,  # Store the selected model
                    request.system_prompt,  # Store the assistant instructions
                    timestamp,  # Store the creation timestamp
                    timestamp,  # Store the initial modification timestamp
                ),
            )

            row = connection.execute(  # Retrieve the newly created conversation
                "SELECT * FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()

            return dict(row)  # Convert the SQLite row into a Python dictionary


    def get_conversation(self, conversation_id: str) -> dict | None:  # Retrieve a specific conversation

        with get_db_connection(self.db_path) as connection:  # Open the database connection

            row = connection.execute(  # Search for the requested conversation
                "SELECT * FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()

            return dict(row) if row is not None else None  # Return the record or None


    def list_conversations(self, limit: int = 50, offset: int = 0) -> list[dict]:  # Retrieve saved conversations

        if not 1 <= limit <= 100:  # Validate the maximum number of returned records

            raise ValueError("Limit must be between 1 and 100.")  # Reject invalid limits

        if offset < 0:  # Validate the pagination offset

            raise ValueError("Offset cannot be negative.")  # Reject invalid offsets

        with get_db_connection(self.db_path) as connection:  # Open the database connection

            rows = connection.execute(  # Retrieve conversations using pagination
                """
                SELECT *
                FROM conversations
                ORDER BY updated_at DESC, id DESC
                LIMIT ? OFFSET ?
                """,
                (limit, offset),
            ).fetchall()

            return [dict(row) for row in rows]  # Convert all database rows into dictionaries


    def update_conversation(  # Update an existing conversation
        self,
        conversation_id: str,
        request: ConversationUpdate,
    ) -> dict | None:

        timestamp = utc_now()  # Generate the modification timestamp

        with get_db_connection(self.db_path) as connection:  # Open the database connection

            cursor = connection.execute(  # Update the conversation title and timestamp
                """
                UPDATE conversations
                SET title = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    request.title,  # Store the updated title
                    timestamp,  # Store the modification timestamp
                    conversation_id,  # Identify the conversation to update
                ),
            )

            if cursor.rowcount == 0:  # Check whether a matching conversation exists

                return None  # Return None when the conversation does not exist

            row = connection.execute(  # Retrieve the updated conversation
                "SELECT * FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()

            return dict(row)  # Return the updated conversation


    def delete_conversation(self, conversation_id: str) -> bool:  # Delete an existing conversation

        with get_db_connection(self.db_path) as connection:  # Open the database connection

            cursor = connection.execute(  # Delete the conversation and its associated messages
                "DELETE FROM conversations WHERE id = ?",
                (conversation_id,),
            )

            return cursor.rowcount > 0  # Return True when a conversation was deleted


    def add_message(  # Add a new message to a conversation
        self,
        conversation_id: str,
        request: MessageCreate,
    ) -> dict:

        message_id = str(uuid4())  # Generate a unique message identifier

        timestamp = utc_now()  # Generate the message creation timestamp

        with get_db_connection(self.db_path) as connection:  # Open a managed database transaction

            connection.execute(  # Insert the message into the database
                """
                INSERT INTO messages (
                    id, conversation_id, role, content,
                    model, latency_seconds, generated_tokens,
                    tokens_per_second, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message_id,  # Store the message identifier
                    conversation_id,  # Link the message to its conversation
                    request.role,  # Store the message role
                    request.content,  # Store the message content
                    request.model,  # Store the language model
                    request.latency_seconds,  # Store response latency
                    request.generated_tokens,  # Store the output token count
                    request.tokens_per_second,  # Store generation throughput
                    timestamp,  # Store the creation timestamp
                ),
            )

            connection.execute(  # Update the parent conversation's modification timestamp
                """
                UPDATE conversations
                SET updated_at = ?
                WHERE id = ?
                """,
                (timestamp, conversation_id),
            )

            row = connection.execute(  # Retrieve the newly created message
                "SELECT * FROM messages WHERE id = ?",
                (message_id,),
            ).fetchone()

            return dict(row)  # Return the stored message as a dictionary


    def get_messages(self, conversation_id: str) -> list[dict]:  # Retrieve conversation message history

        with get_db_connection(self.db_path) as connection:  # Open the database connection

            rows = connection.execute(  # Retrieve messages in chronological order
                """
                SELECT *
                FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC, rowid ASC
                """,
                (conversation_id,),
            ).fetchall()

            return [dict(row) for row in rows]  # Convert database rows into dictionaries


    def get_conversation_detail(self, conversation_id: str) -> dict | None:  # Retrieve a conversation and its messages

        with get_db_connection(self.db_path) as connection:  # Open a single database connection

            connection.execute("BEGIN")  # Start a consistent read transaction

            row = connection.execute(  # Retrieve the requested conversation
                "SELECT * FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()

            if row is None:  # Check whether the conversation exists

                return None  # Return None for an unknown conversation

            messages = connection.execute(  # Retrieve all messages belonging to the conversation
                """
                SELECT *
                FROM messages
                WHERE conversation_id = ?
                ORDER BY created_at ASC, rowid ASC
                """,
                (conversation_id,),
            ).fetchall()

            conversation = dict(row)  # Convert the conversation into a dictionary

            conversation["messages"] = [dict(message) for message in messages]  # Attach the message history

            return conversation  # Return the complete conversation


    def save_turn(  # Save both messages as one atomic database transaction
        self,
        conversation_id: str,
        user_message: MessageCreate,
        assistant_message: MessageCreate,
        expected_updated_at: str,
    ) -> dict:

        if user_message.role != "user" or assistant_message.role != "assistant":  # Validate the conversation turn roles

            raise ValueError("Invalid conversation turn roles.")  # Reject incorrect message roles

        user_id = str(uuid4())  # Generate the user message identifier

        assistant_id = str(uuid4())  # Generate the assistant message identifier

        timestamp = utc_now()  # Generate the conversation turn timestamp

        with get_db_connection(self.db_path) as connection:  # Open a managed database transaction

            connection.execute("BEGIN IMMEDIATE")  # Acquire the database write lock

            conversation = connection.execute(  # Retrieve the current conversation version
                "SELECT updated_at FROM conversations WHERE id = ?",
                (conversation_id,),
            ).fetchone()

            if conversation is None:  # Check whether the conversation still exists

                raise LookupError("Conversation not found.")  # Reject a missing conversation

            if conversation["updated_at"] != expected_updated_at:  # Detect changes made during inference

                raise RuntimeError("Conversation changed during inference. Please retry.")  # Prevent conflicting conversation updates

            for message_id, message in (  # Process the user and assistant messages in order
                (user_id, user_message),
                (assistant_id, assistant_message),
            ):

                connection.execute(  # Insert the message into the database
                    """
                    INSERT INTO messages (
                        id, conversation_id, role, content,
                        model, latency_seconds, generated_tokens,
                        tokens_per_second, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        message_id,  # Store the message identifier
                        conversation_id,  # Store the parent conversation identifier
                        message.role,  # Store the message role
                        message.content,  # Store the message text
                        message.model,  # Store the language model name
                        message.latency_seconds,  # Store response latency
                        message.generated_tokens,  # Store generated tokens
                        message.tokens_per_second,  # Store generation throughput
                        timestamp,  # Store the creation timestamp
                    ),
                )

            connection.execute(  # Update the parent conversation timestamp
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (timestamp, conversation_id),
            )

            return {  # Return the identifiers of both saved messages
                "user_message_id": user_id,  # Return the user message identifier
                "assistant_message_id": assistant_id,  # Return the assistant message identifier
            }


conversation_repository = ConversationRepository()  # Create the shared repository instance
