
import json  # Import tools for displaying structured JSON information

from backend.app.db.database import initialize_database  # Import the database initialization function

from backend.app.db.database import get_database_info  # Import the database verification function

def main():  # Define the main database verification function

    print("\n===== VOXEVAL AI DATABASE VERIFICATION =====")  # Display the verification heading

    initialize_database()  # Create the database and required tables

    database_info = get_database_info()  # Retrieve database verification information

    print(json.dumps(database_info, indent=4))  # Display database information in readable JSON format

    required_tables = {"conversations", "messages"}  # Define the required application tables

    existing_tables = set(database_info["tables"])  # Convert the available table names into a set

    success = (  # Evaluate the database verification conditions
        database_info["database_exists"]  # Confirm that the database file exists
        and required_tables.issubset(existing_tables)  # Confirm that all required tables exist
        and database_info["integrity"] == "ok"  # Confirm that the database integrity check passed
        and database_info["foreign_keys_enabled"]  # Confirm that foreign key enforcement is enabled
    )

    if success:  # Check whether all verification conditions passed

        print("\n[SUCCESS] VoxEval AI database initialized successfully.")  # Display successful verification

    else:  # Handle unsuccessful database verification

        print("\n[FAILED] Database verification failed.")  # Display the verification failure

    return success  # Return the final verification result

if __name__ == "__main__":  # Execute this block when the script is run directly

    success = main()  # Execute the database verification function

    raise SystemExit(0 if success else 1)  # Return the appropriate process exit code