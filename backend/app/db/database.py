
import sqlite3  # Import Python's built-in SQLite database library

from contextlib import contextmanager  # Import tools for managing database connections safely

from pathlib import Path  # Import filesystem path utilities

PROJECT_ROOT = Path(__file__).resolve().parents[3]  # Locate the VoxEvalAI project root

DATA_DIR = PROJECT_ROOT / "data"  # Define the local data storage directory

DATABASE_PATH = DATA_DIR / "voxeval.db"  # Define the SQLite database file location

@contextmanager  # Convert the function into a managed database connection
def get_db_connection(db_path: Path | str | None = None):

    target_path = Path(db_path) if db_path is not None else DATABASE_PATH  # Select the requested database or the default database

    target_path.parent.mkdir(parents=True, exist_ok=True)  # Create the database directory if required

    connection = sqlite3.connect(str(target_path), timeout=10.0)  # Open a connection to the SQLite database

    connection.row_factory = sqlite3.Row  # Allow database rows to be accessed using column names

    try:  # Begin safe database connection management

        connection.execute("PRAGMA foreign_keys = ON")  # Enable foreign key constraint enforcement

        connection.execute("PRAGMA busy_timeout = 10000")  # Allow up to ten seconds for temporary database locks

        yield connection  # Provide the active database connection to the calling function

        connection.commit()  # Save successful database operations

    except Exception:  # Handle errors occurring during database operations

        connection.rollback()  # Undo incomplete database transactions

        raise  # Re-raise the original error for proper error handling

    finally:  # Execute cleanup whether the operation succeeds or fails

        connection.close()  # Close the database connection safely

def initialize_database(db_path: Path | str | None = None) -> None:  # Define the database initialization function

    with get_db_connection(db_path) as connection:  # Open a managed database connection

        connection.execute("PRAGMA journal_mode = WAL")  # Enable write-ahead logging for improved local concurrency

        connection.execute(  # Create the conversations table
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                model TEXT NOT NULL,
                system_prompt TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        connection.execute(  # Create the messages table
            """
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK (
                    role IN ('system', 'user', 'assistant')
                ),
                content TEXT NOT NULL,
                model TEXT,
                latency_seconds REAL,
                generated_tokens INTEGER,
                tokens_per_second REAL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id)
                    REFERENCES conversations(id)
                    ON DELETE CASCADE
            )
            """
        )

        connection.execute(  # Create an index for efficient conversation history retrieval
            """
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id, created_at)
            """
        )

def get_database_info(db_path: Path | str | None = None) -> dict:  # Define a database information function

    target_path = Path(db_path) if db_path is not None else DATABASE_PATH  # Select the database to inspect

    with get_db_connection(target_path) as connection:  # Open the database connection

        tables = connection.execute(  # Retrieve the names of all application tables
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
            """
        ).fetchall()

        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]  # Verify database integrity

        foreign_keys = connection.execute("PRAGMA foreign_keys").fetchone()[0]  # Verify foreign key enforcement

        journal_mode = connection.execute("PRAGMA journal_mode").fetchone()[0]  # Retrieve the current journal mode

        return {  # Return database verification information
            "database_path": str(target_path),  # Return the database file location
            "database_exists": target_path.exists(),  # Confirm whether the database file exists
            "sqlite_version": sqlite3.sqlite_version,  # Return the SQLite runtime version
            "tables": [row["name"] for row in tables],  # Convert database rows into a list of table names
            "integrity": integrity,  # Return the database integrity result
            "foreign_keys_enabled": bool(foreign_keys),  # Return the foreign key enforcement status
            "journal_mode": journal_mode,  # Return the configured journal mode
        }