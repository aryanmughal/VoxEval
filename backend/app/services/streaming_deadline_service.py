
import asyncio  # Import asynchronous timeout management

import time  # Import monotonic performance timing

from backend.app.core.streaming_policy import StreamingTimeoutPolicy  # Import timeout configuration

from backend.app.core.streaming_exceptions import (  # Import structured timeout exceptions
    FirstTextTimeoutError,
    StreamIdleTimeoutError,
    StreamTotalTimeoutError,
)


class StreamingDeadlineController:  # Manage the deadlines of one inference request

    def __init__(self, policy: StreamingTimeoutPolicy):

        self.policy = policy  # Preserve the request-specific timeout configuration

        self.started_at = time.monotonic()  # Record the beginning of inference

        self.last_text_at = None  # Track the most recent nonempty text fragment

    def mark_text_received(self) -> None:  # Record the arrival of generated text

        self.last_text_at = time.monotonic()  # Reset the idle timeout clock

    def remaining_budget(self):  # Determine the earliest active deadline

        now = time.monotonic()  # Read the current monotonic time

        total_remaining = self.policy.total_timeout_seconds - (now - self.started_at)  # Calculate the remaining total budget

        if self.last_text_at is None:  # Determine whether generation has produced its first text

            phase_remaining = self.policy.first_text_timeout_seconds - (now - self.started_at)  # Calculate the first-text budget

            phase_error = FirstTextTimeoutError  # Select the first-text exception

        else:

            phase_remaining = self.policy.idle_timeout_seconds - (now - self.last_text_at)  # Calculate the remaining idle budget

            phase_error = StreamIdleTimeoutError  # Select the idle exception

        if total_remaining <= phase_remaining:  # Determine whether the total deadline expires first

            return total_remaining, StreamTotalTimeoutError  # Return the total deadline and exception

        return phase_remaining, phase_error  # Return the active generation deadline and exception

    async def next_event(self, iterator):  # Read the next upstream event within the remaining deadline

        remaining, error_class = self.remaining_budget()  # Retrieve the earliest active deadline

        if remaining <= 0:  # Detect an already-expired deadline

            raise error_class("Streaming deadline exceeded.")  # Reject the expired inference

        timeout_context = asyncio.timeout(remaining)  # Create an asynchronous deadline context

        try:

            async with timeout_context:  # Enforce the calculated deadline

                return await anext(iterator)  # Retrieve the next asynchronous event

        except TimeoutError as exc:  # Handle timeout exceptions

            if timeout_context.expired():  # Confirm that this controller caused the timeout

                raise error_class("Streaming deadline exceeded.") from exc  # Raise the correct structured deadline error

            raise  # Preserve unrelated upstream timeout exceptions
