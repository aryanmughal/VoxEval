
from fastapi.testclient import TestClient  # Import FastAPI's automated testing client

from backend.app.main import app  # Import the main FastAPI application

client = TestClient(app)  # Create a local API testing client

def test_root_endpoint():  # Define a test for the application root endpoint

    response = client.get("/")  # Send a GET request to the root endpoint

    assert response.status_code == 200  # Verify that the endpoint returns HTTP 200

    assert response.json()["application"] == "VoxEval AI"  # Verify the application name

def test_system_endpoint():  # Define a test for system information

    response = client.get("/api/v1/system")  # Request system information

    assert response.status_code == 200  # Verify successful execution

    assert "python_version" in response.json()  # Verify that Python information exists

def test_empty_prompt():  # Define a test for an invalid empty prompt

    response = client.post("/api/v1/chat", json={"prompt": ""})  # Send an invalid chat request

    assert response.status_code == 422  # Verify that validation rejects the empty prompt

def test_blank_prompt():  # Define a test for a whitespace-only prompt

    response = client.post("/api/v1/chat", json={"prompt": "   "})  # Send a blank prompt

    assert response.status_code == 422  # Verify that the application rejects blank input

def test_invalid_temperature():  # Define a test for an invalid generation temperature

    response = client.post(  # Send a request containing an invalid temperature
        "/api/v1/chat",  # Specify the chat endpoint
        json={"prompt": "Hello", "temperature": 5.0},  # Provide an out-of-range value
    )

    assert response.status_code == 422  # Verify that schema validation rejects the request

def test_invalid_max_tokens():  # Define a test for excessive output token limits

    response = client.post(  # Send a request with an invalid token limit
        "/api/v1/chat",  # Specify the chat endpoint
        json={"prompt": "Hello", "max_tokens": 99999},  # Provide an excessive token count
    )

    assert response.status_code == 422  # Verify that validation rejects the token limit