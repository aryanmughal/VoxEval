
import sqlite3  # Import SQLite database exception classes

import pytest  # Import the automated testing framework

from backend.app.db.database import initialize_database  # Import the database initialization function

from backend.app.db.database import get_db_connection  # Import the managed database connection function

from backend.app.db.database import get_database_info  # Import the database information function

@pytest.fixture  # Create an isolated database fixture for automated tests
def test_db(tmp_path):

    database_path = tmp_path / "test_voxeval.db"  # Define a temporary database location

    initialize_database(database_path)  # Initialize the temporary test database

    return database_path  # Return the isolated database path

def test_database_creation(test_db):  # Test whether the database file is created

    assert test_db.exists()  # Verify that the database file exists

def test_database_tables(test_db):  # Test whether all required tables exist

    info = get_database_info(test_db)  # Retrieve temporary database information

    assert "conversations" in info["tables"]  # Verify the conversations table

    assert "messages" in info["tables"]  # Verify the messages table

def test_database_integrity(test_db):  # Test the database integrity

    info = get_database_info(test_db)  # Retrieve database verification information

    assert info["integrity"] == "ok"  # Verify that SQLite reports no integrity problems

def test_foreign_key_enforcement(test_db):  # Test whether foreign key constraints are enabled

    info = get_database_info(test_db)  # Retrieve database configuration information

    assert info["foreign_keys_enabled"] is True  # Verify that foreign keys are enforced

def test_invalid_conversation_reference(test_db):  # Test whether orphan messages are rejected

    with pytest.raises(sqlite3.IntegrityError):  # Expect SQLite to reject an invalid foreign key

        with get_db_connection(test_db) as connection:  # Open the isolated test database

            connection.execute(  # Attempt to insert a message linked to a nonexistent conversation
                """
                INSERT INTO messages (
                    id,
                    conversation_id,
                    role,
                    content,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "message-001",  # Define the test message ID
                    "nonexistent-session",  # Reference a conversation that does not exist
                    "user",  # Define the message role
                    "Test message",  # Define the message content
                    "2026-12-05T00:00:00Z",  # Define a fixed test timestamp
                ),
            )

def test_cascade_delete(test_db):  # Test automatic deletion of conversation messages

    with get_db_connection(test_db) as connection:  # Open the isolated test database

        connection.execute(  # Insert a temporary conversation
            """
            INSERT INTO conversations (
                id, title, model, system_prompt,
                created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                "session-001",  # Define the test conversation ID
                "Test Conversation",  # Define the conversation title
                "qwen2.5:3b",  # Define the test model
                "You are a helpful assistant.",  # Define the system prompt
                "2026-12-05T00:00:00Z",  # Define the creation timestamp
                "2026-12-05T00:00:00Z",  # Define the update timestamp
            ),
        )

        connection.execute(  # Insert a message linked to the test conversation
            """
            INSERT INTO messages (
                id, conversation_id, role,
                content, created_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "message-001",  # Define the test message ID
                "session-001",  # Link the message to the test conversation
                "user",  # Define the message role
                "Hello",  # Define the message content
                "2026-12-05T00:00:00Z",  # Define the creation timestamp
            ),
        )

        connection.execute(  # Delete the test conversation
            "DELETE FROM conversations WHERE id = ?",
            ("session-001",),
        )

        count = connection.execute(  # Count remaining messages for the deleted conversation
            "SELECT COUNT(*) FROM messages WHERE conversation_id = ?",
            ("session-001",),
        ).fetchone()[0]

        assert count == 0  # Verify that cascade deletion removed the associated message