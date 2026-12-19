
import asyncio  # Import asynchronous waiting
import time  # Import monotonic deadline measurement

import httpx  # Import asynchronous HTTP communication

from backend.app.core.config import settings  # Import Ollama configuration


class ModelResidencyService:  # Manage Ollama model residency

    def __init__(self):

        self.base_url = settings.ollama_base_url.rstrip("/")  # Preserve the configured Ollama URL

        self.timeout = settings.ollama_timeout  # Preserve the configured HTTP timeout


    async def list_loaded_models(self) -> list[dict]:  # Retrieve currently resident models

        async with httpx.AsyncClient(timeout=self.timeout) as client:  # Create the HTTP client

            response = await client.get(
                f"{self.base_url}/api/ps"
            )  # Request currently loaded models

            response.raise_for_status()  # Reject unsuccessful HTTP responses

            return response.json().get("models", [])  # Return the loaded model collection


    async def is_loaded(self, model: str) -> bool:  # Verify whether the selected model is resident

        models = await self.list_loaded_models()  # Retrieve currently loaded models

        return any(
            item.get("name") == model or item.get("model") == model
            for item in models
        )  # Check the exact configured model identifier


    async def wait_for_state(
        self,
        model: str,
        expected_loaded: bool,
        timeout_seconds: float = 30.0,
    ) -> None:  # Wait for the expected residency state

        deadline = time.monotonic() + timeout_seconds  # Calculate the polling deadline

        while True:  # Poll model residency until the expected state is observed

            remaining = deadline - time.monotonic()  # Calculate the remaining polling budget

            if remaining <= 0:  # Detect an expired polling deadline

                raise TimeoutError(
                    f"Model residency verification timed out: {model}"
                )  # Reject an unverified experimental condition

            async with asyncio.timeout(remaining):  # Bound the residency verification request

                loaded = await self.is_loaded(model)  # Retrieve the current model state

            if loaded == expected_loaded:  # Detect the required residency state

                return  # Complete successful verification

            await asyncio.sleep(
                min(0.5, max(0.0, deadline - time.monotonic()))
            )  # Wait briefly before checking again


    async def unload_model(self, model: str) -> None:  # Unload only the selected model

        if not await self.is_loaded(model):  # Check whether unloading is necessary

            return  # Avoid unnecessary unload requests

        async with httpx.AsyncClient(timeout=self.timeout) as client:  # Create the HTTP client

            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": "",
                    "stream": False,
                    "keep_alive": 0,
                },
            )  # Request immediate model unloading

            response.raise_for_status()  # Verify the unload request succeeded

            if response.json().get("error"):  # Detect an Ollama application error

                raise RuntimeError(
                    response.json()["error"]
                )  # Reject unsuccessful model unloading

        await self.wait_for_state(
            model=model,
            expected_loaded=False,
        )  # Verify that the model is no longer resident


model_residency_service = ModelResidencyService()  # Create the reusable model residency service
