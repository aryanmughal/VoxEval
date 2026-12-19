
import asyncio  # Import asynchronous timeout support
import math  # Import mathematical rounding

import httpx  # Import asynchronous HTTP communication

from backend.app.core.config import settings  # Import existing application settings
from benchmarks.context_config import ContextBenchmarkConfig, context_config  # Import context configuration
from benchmarks.context_generator import ContextGenerator  # Import controlled context generation

class ContextCalibrationError(RuntimeError):  # Define calibration-specific errors
    pass

class ContextCalibration:  # Define the reusable context calibration engine

    def __init__(
        self,
        config: ContextBenchmarkConfig | None = None,
        max_attempts: int = 6,
        transport: httpx.AsyncBaseTransport | None = None,
    ):

        if not 1 <= max_attempts <= 20:
            raise ValueError("Calibration attempts must be between 1 and 20.")  # Validate the attempt limit

        self.config = (config or context_config).model_copy(deep=True)  # Preserve independent configuration
        self.generator = ContextGenerator(self.config)  # Initialize the context generator
        self.max_attempts = max_attempts  # Preserve the calibration attempt limit
        self.transport = transport  # Allow mocked HTTP communication during tests
        self.base_url = settings.ollama_base_url.rstrip("/")  # Retrieve the configured Ollama URL

    def token_bounds(self, target_tokens: int) -> tuple[int, int]:

        if target_tokens not in self.config.target_context_tokens:
            raise ValueError("Unsupported context target.")  # Reject unknown context levels

        tolerance = self.config.token_tolerance  # Retrieve the configured tolerance

        lower = math.ceil(target_tokens * (1 - tolerance))  # Calculate the minimum acceptable token count
        upper = math.floor(target_tokens * (1 + tolerance))  # Calculate the maximum acceptable token count

        return lower, upper  # Return the inclusive calibration boundaries

    async def measure(self, candidate: dict) -> dict:

        payload = {
            "model": self.config.model,
            "messages": candidate["messages"],
            "stream": False,
            "options": {
                "temperature": 0.0,
                "num_predict": 8,
                "num_ctx": self.config.context_window,
            },
        }  # Construct a short diagnostic inference request

        try:

            async with asyncio.timeout(300.0):  # Apply an overall diagnostic timeout

                async with httpx.AsyncClient(
                    timeout=300.0,
                    transport=self.transport,
                ) as client:  # Initialize asynchronous HTTP communication

                    response = await client.post(
                        f"{self.base_url}/api/chat",
                        json=payload,
                    )  # Submit the candidate context to Ollama

                    response.raise_for_status()  # Verify successful HTTP communication

                    data = response.json()  # Parse the diagnostic response

        except (httpx.HTTPError, TimeoutError, ValueError) as exc:

            raise ContextCalibrationError(str(exc)) from exc  # Convert communication failures into calibration errors

        if not isinstance(data, dict):
            raise ContextCalibrationError("Invalid Ollama response.")  # Reject malformed response structures

        if data.get("error"):
            raise ContextCalibrationError(str(data["error"]))  # Preserve Ollama error information

        if data.get("done") is not True:
            raise ContextCalibrationError("Diagnostic inference did not complete.")  # Reject incomplete requests

        count = data.get("prompt_eval_count")  # Retrieve the reported prompt token count

        if type(count) is not int or count <= 0:
            raise ContextCalibrationError("Invalid reported prompt token count.")  # Reject invalid token measurements

        message = data.get("message")  # Retrieve the generated message

        if not isinstance(message, dict):
            raise ContextCalibrationError("Invalid diagnostic message.")  # Reject malformed messages

        content = message.get("content")  # Retrieve the diagnostic answer

        if not isinstance(content, str):
            raise ContextCalibrationError("Invalid diagnostic answer.")  # Reject invalid answer content

        return {
            "reported_prompt_tokens": count,
            "response": content,
            "prompt_eval_duration": data.get("prompt_eval_duration"),
            "load_duration": data.get("load_duration"),
            "total_duration": data.get("total_duration"),
            "generated_tokens": data.get("eval_count"),
            "completion_reason": data.get("done_reason"),
        }  # Preserve diagnostic measurements without fabricating missing values

    async def calibrate(
        self,
        target_tokens: int,
        seed: int | None = None,
        initial_character_budget: int | None = None,
    ) -> dict:

        lower, upper = self.token_bounds(target_tokens)  # Calculate acceptable token boundaries

        candidate = self.generator.generate(
            target_tokens,
            seed=seed,
            character_budget=initial_character_budget,
        )  # Generate context using an optional calibrated starting budget

        budget = candidate["background_character_budget"]  # Retrieve the starting character budget

        history = []  # Preserve every calibration attempt


        seen_hashes = set()  # Track previously measured candidate prompts

        best_candidate = None  # Initialize the closest measured candidate

        best_error = math.inf  # Initialize the smallest observed token deviation

        failure_reason = "Maximum calibration attempts reached."  # Define the default failure reason

        for attempt in range(1, self.max_attempts + 1):

            candidate = self.generator.generate(
                target_tokens,
                seed=seed,
                character_budget=budget,
            )  # Generate the candidate using the adjusted character budget

            context_hash = candidate["context_hash"]  # Retrieve candidate identity

            if context_hash in seen_hashes:

                failure_reason = "Calibration repeated a previously measured context."  # Record calibration stagnation

                break  # Prevent repeated measurements of the same candidate

            seen_hashes.add(context_hash)  # Register the candidate identity

            try:

                measurement = await self.measure(candidate)  # Measure the reported prompt tokens

            except ContextCalibrationError as exc:

                failure_reason = f"Attempt {attempt} failed: {exc}"  # Preserve the diagnostic failure reason

                break  # Return previous successful measurements instead of discarding them

            actual = measurement["reported_prompt_tokens"]  # Retrieve the observed token count

            error = actual - target_tokens  # Calculate the signed token deviation

            percentage_error = error / target_tokens * 100  # Calculate relative calibration deviation

            candidate["actual_prompt_tokens"] = actual  # Preserve the reported token measurement

            history.append({
                "attempt": attempt,
                "character_budget": budget,
                "background_characters": candidate["background_characters"],
                "context_hash": context_hash,
                "reported_prompt_tokens": actual,
                "percentage_error": percentage_error,
                "measurement": measurement,
            })  # Preserve the calibration attempt record

            if abs(error) < best_error:

                best_error = abs(error)  # Update the closest observed deviation

                best_candidate = candidate  # Preserve the closest measured context

            safe_capacity = (
                actual
                + self.config.max_tokens
                + self.config.safety_margin_tokens
                <= self.config.context_window
            )  # Check the reported token budget against context capacity

            if lower <= actual <= upper and safe_capacity:

                return {
                    "success": True,
                    "target_tokens": target_tokens,
                    "lower_bound": lower,
                    "upper_bound": upper,
                    "attempt_count": len(history),
                    "candidate": candidate,
                    "history": history,
                    "failure_reason": None,
                }  # Return the successfully calibrated context

            adjustment = max(
                80,
                round(abs(error) * candidate["total_characters"] / actual),
            )  # Estimate a correction large enough to change sentence selection

            if error < 0:

                budget += adjustment  # Increase the background when reported tokens are insufficient

            else:

                budget = max(0, budget - adjustment)  # Reduce the background when reported tokens are excessive

            maximum_budget = self.config.context_window * 4  # Apply a conservative character-budget ceiling

            budget = min(budget, maximum_budget)  # Prevent unbounded background growth

        return {
            "success": False,
            "target_tokens": target_tokens,
            "lower_bound": lower,
            "upper_bound": upper,
            "attempt_count": len(history),
            "candidate": best_candidate,
            "history": history,
            "failure_reason": failure_reason,
        }  # Return unsuccessful calibration with available diagnostic history

context_calibration = ContextCalibration()  # Create the reusable calibration engine