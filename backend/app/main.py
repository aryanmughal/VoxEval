
import httpx  # Import the HTTP client for checking Ollama connectivity

from fastapi import FastAPI  # Import the FastAPI application framework

from fastapi.responses import JSONResponse  # Import custom JSON response support

from backend.app.api.routes import router  # Import the versioned API routes

from backend.app.core.config import settings  # Import centralized application configuration

from backend.app.api.conversation_routes import router as conversation_router  # Import the conversation REST API router
from backend.app.api.streaming_routes import router as streaming_router  # Import the real-time streaming REST router
from backend.app.api.speech_routes import router as speech_router  # Import speech recognition endpoints
from backend.app.api.voice_routes import router as voice_router  # Import voice conversation endpoints
from backend.app.api.tts_routes import router as tts_router  # Import the Piper TTS API router

app = FastAPI(  # Initialize the VoxEval AI backend
    title=settings.app_name,  # Define the API documentation title
    version=settings.app_version,  # Define the application version
    description="LLM-Based Evaluation of Speech Conversational AI",  # Define the project description
    debug=settings.debug,  # Configure development debugging
)


app.include_router(router)  # Register the versioned API endpoints
app.include_router(conversation_router)  # Register the conversation REST API endpoints
app.include_router(streaming_router)  # Register the new real-time streaming REST APIs
app.include_router(speech_router)  # Register speech recognition endpoints
app.include_router(voice_router)  # Register voice conversation endpoints
app.include_router(tts_router)  # Register the text-to-speech REST endpoints
from backend.app.api.evaluation_routes import router as evaluation_router  # Import evaluation endpoints
app.include_router(evaluation_router)  # Register evaluation endpoints
@app.get("/", tags=["Application"])  # Register the root endpoint
async def root():  # Define the application information function

    return {  # Return basic application information
        "application": settings.app_name,  # Return the application name
        "version": settings.app_version,  # Return the application version
        "message": "Welcome to VoxEval AI",  # Return a welcome message
        "documentation": "/docs",  # Provide the Swagger documentation path
        "health": "/health",  # Provide the health monitoring endpoint
    }


@app.get("/health", tags=["Application"])  # Register the health monitoring endpoint
async def health_check():  # Define the application health check

    ollama_status = "unavailable"  # Initialize the dependent service status

    try:  # Begin the Ollama connectivity check

        async with httpx.AsyncClient(timeout=5.0) as client:  # Create a short-timeout HTTP client

            response = await client.get(f"{settings.ollama_base_url}/api/tags")  # Check the Ollama API

            response.raise_for_status()  # Verify that Ollama returned a successful response

            ollama_status = "connected"  # Mark the Ollama service as available

    except httpx.HTTPError:  # Handle unavailable or unsuccessful Ollama responses

        ollama_status = "unavailable"  # Preserve the unavailable service status

    healthy = ollama_status == "connected"  # Determine overall application readiness

    return JSONResponse(  # Return health information with the appropriate HTTP status
        status_code=200 if healthy else 503,  # Return success or service unavailable
        content={  # Define the JSON response body
            "status": "healthy" if healthy else "degraded",  # Report overall readiness
            "backend": "running",  # Confirm that FastAPI is responding
            "ollama": ollama_status,  # Report Ollama connectivity
            "default_model": settings.ollama_model,  # Report the configured model name
            "translation_model": settings.translation_model or settings.ollama_model,  # Report the model used for interpretation
        },
    )

from backend.app.api.benchmark_routes import router as benchmark_router  # Register research platform
app.include_router(benchmark_router)

from backend.app.api.validation_routes import router as validation_router  # Register final research validation
app.include_router(validation_router)

from backend.app.api.translation_routes import router as translation_router  # Register two-way conversation translation
app.include_router(translation_router)

from backend.app.api.studio_routes import router as studio_router  # Register AI Conversation Studio speech input
app.include_router(studio_router)

from backend.app.api.drive_routes import router as drive_router
app.include_router(drive_router)
