
import platform  # Import operating system and Python information utilities

import httpx  # Import HTTP exception classes

from fastapi import APIRouter, HTTPException  # Import API routing and error handling tools

from backend.app.core.config import settings  # Import application configuration

from backend.app.schemas.chat import ChatRequest, ChatResponse  # Import request and response schemas

from backend.app.services.ollama_service import ollama_service  # Import the shared LLM service


router = APIRouter(prefix="/api/v1", tags=["VoxEval AI"])  # Define versioned application endpoints


@router.get("/models")  # Register the GET endpoint for installed AI models
async def get_models():  # Define the model listing endpoint

    try:  # Begin error handling

        models = await ollama_service.list_models()  # Retrieve available models from Ollama

        return {  # Return the model listing response
            "success": True,  # Indicate successful execution
            "count": len(models),  # Return the number of available models
            "models": models,  # Return the installed model information
        }

    except httpx.HTTPError as error:  # Handle communication failures

        raise HTTPException(  # Return a meaningful HTTP error
            status_code=503,  # Indicate that the dependent service is unavailable
            detail="Unable to retrieve models from Ollama.",
        ) from error


@router.post("/chat", response_model=ChatResponse)  # Register the chat generation endpoint
async def chat(request: ChatRequest):  # Accept and validate the incoming chat request

    if not request.prompt.strip():  # Reject prompts containing only whitespace

        raise HTTPException(status_code=422, detail="Prompt cannot be blank.")  # Return a validation error

    try:  # Begin error handling for AI generation

        return await ollama_service.generate(request)  # Generate and return the AI response

    except httpx.TimeoutException as error:  # Handle model response timeouts

        raise HTTPException(status_code=504, detail="Ollama response timed out.") from error  # Return a gateway timeout

    except httpx.ConnectError as error:  # Handle an unavailable Ollama server

        raise HTTPException(status_code=503, detail="Unable to connect to Ollama.") from error  # Return a service error

    except httpx.HTTPStatusError as error:  # Handle unsuccessful Ollama HTTP responses

        if error.response.status_code == 404:  # Check whether the requested model was not found

            raise HTTPException(status_code=404, detail="Requested model not found.") from error  # Return a model error

        raise HTTPException(status_code=502, detail="Ollama returned an unsuccessful response.") from error  # Return an upstream error

    except (httpx.HTTPError, ValueError) as error:  # Handle remaining HTTP and invalid response errors

        raise HTTPException(status_code=502, detail="Invalid response from Ollama.") from error  # Return an upstream response error


@router.get("/system")  # Register the system information endpoint
async def get_system():  # Define the system information function

    return {  # Return application and runtime information
        "application": settings.app_name,  # Return the application name
        "version": settings.app_version,  # Return the application version
        "environment": settings.app_env,  # Return the development environment
        "python_version": platform.python_version(),  # Return the active Python version
        "operating_system": platform.system(),  # Return the operating system
        "default_model": settings.ollama_model,  # Return the configured AI model
    }
