
import asyncio  # Import asynchronous test execution

import pytest  # Import the automated testing framework

from pydantic import ValidationError  # Import configuration validation errors

from backend.app.core.streaming_policy import StreamingTimeoutPolicy  # Import the streaming policy

from backend.app.core.streaming_exceptions import (  # Import expected timeout exceptions
    FirstTextTimeoutError,
    StreamIdleTimeoutError,
    StreamTotalTimeoutError,
)

from backend.app.services.streaming_deadline_service import StreamingDeadlineController  # Import the deadline controller


def test_default_policy():

    policy = StreamingTimeoutPolicy()  # Create the default timeout policy

    assert policy.first_text_timeout_seconds == 30.0  # Verify the first-text timeout

    assert policy.idle_timeout_seconds == 15.0  # Verify the idle timeout

    assert policy.total_timeout_seconds == 300.0  # Verify the total timeout


def test_negative_timeout():

    with pytest.raises(ValidationError):  # Expect invalid configuration rejection

        StreamingTimeoutPolicy(first_text_timeout_seconds=-1)  # Submit an invalid timeout


def test_invalid_first_text_relationship():

    with pytest.raises(ValidationError):  # Expect inconsistent configuration rejection

        StreamingTimeoutPolicy(first_text_timeout_seconds=60, total_timeout_seconds=30)  # Submit incompatible deadlines


def test_invalid_idle_relationship():

    with pytest.raises(ValidationError):  # Expect inconsistent configuration rejection

        StreamingTimeoutPolicy(idle_timeout_seconds=60, total_timeout_seconds=30)  # Submit incompatible deadlines


def test_successful_event():

    async def run():

        async def source():

            yield "Hello"  # Produce a successful text fragment

        controller = StreamingDeadlineController(StreamingTimeoutPolicy())  # Create a deadline controller

        stream = source()  # Create the simulated upstream stream

        try:

            result = await controller.next_event(stream)  # Retrieve the next event

            assert result == "Hello"  # Verify successful event delivery

        finally:

            await stream.aclose()  # Release the simulated stream

    asyncio.run(run())  # Execute the asynchronous test


def test_first_text_timeout():

    async def run():

        async def source():

            await asyncio.sleep(1)  # Simulate delayed inference

            yield "Late response"  # Produce text after the deadline

        policy = StreamingTimeoutPolicy(first_text_timeout_seconds=0.05, idle_timeout_seconds=0.5, total_timeout_seconds=2)  # Create short test deadlines

        controller = StreamingDeadlineController(policy)  # Create the deadline controller

        stream = source()  # Create the simulated delayed stream

        try:

            with pytest.raises(FirstTextTimeoutError):  # Expect a first-text timeout

                await controller.next_event(stream)  # Wait for delayed text

        finally:

            await stream.aclose()  # Release the upstream generator

    asyncio.run(run())  # Execute the asynchronous test


def test_idle_timeout():

    async def run():

        async def source():

            yield "First text"  # Produce the initial response

            await asyncio.sleep(1)  # Simulate stalled generation

            yield "Late text"  # Produce text after the idle deadline

        policy = StreamingTimeoutPolicy(first_text_timeout_seconds=0.5, idle_timeout_seconds=0.05, total_timeout_seconds=2)  # Configure an idle timeout

        controller = StreamingDeadlineController(policy)  # Create the deadline controller

        stream = source()  # Create the simulated stream

        try:

            assert await controller.next_event(stream) == "First text"  # Retrieve the first response

            controller.mark_text_received()  # Start the idle timeout clock

            with pytest.raises(StreamIdleTimeoutError):  # Expect stalled generation rejection

                await controller.next_event(stream)  # Wait for the delayed fragment

        finally:

            await stream.aclose()  # Release the simulated stream

    asyncio.run(run())  # Execute the asynchronous test


def test_total_timeout():

    async def run():

        async def source():

            yield "First text"  # Produce the initial response

            await asyncio.sleep(1)  # Simulate prolonged inference

            yield "Late text"  # Produce text after the total deadline

        policy = StreamingTimeoutPolicy(first_text_timeout_seconds=0.2, idle_timeout_seconds=0.2, total_timeout_seconds=0.2)  # Configure a strict total deadline

        controller = StreamingDeadlineController(policy)  # Create the deadline controller

        stream = source()  # Create the simulated stream

        try:

            assert await controller.next_event(stream) == "First text"  # Retrieve the first response

            controller.mark_text_received()  # Update the idle timer

            with pytest.raises(StreamTotalTimeoutError):  # Expect the overall deadline to expire

                await controller.next_event(stream)  # Wait for the prolonged inference

        finally:

            await stream.aclose()  # Release the upstream generator

    asyncio.run(run())  # Execute the asynchronous test


def test_cancellation_propagation():

    async def run():

        entered = asyncio.Event()  # Track entry into the upstream generator

        released = asyncio.Event()  # Track upstream resource cleanup

        async def source():

            try:

                entered.set()  # Notify the test that inference has started

                await asyncio.sleep(10)  # Simulate active inference

                yield "Response"  # Define a simulated response

            finally:

                released.set()  # Record upstream cleanup

        controller = StreamingDeadlineController(StreamingTimeoutPolicy())  # Create a deadline controller

        stream = source()  # Create the upstream generator

        task = asyncio.create_task(controller.next_event(stream))  # Start asynchronous inference

        await entered.wait()  # Wait until inference has actually started

        task.cancel()  # Simulate cancellation of the active request

        try:

            with pytest.raises(asyncio.CancelledError):  # Verify cancellation propagation

                await task  # Await the cancelled inference task

            assert released.is_set()  # Verify upstream cleanup

        finally:

            await stream.aclose()  # Ensure the generator is closed

    asyncio.run(run())  # Execute the asynchronous test


def test_upstream_timeout_preserved():

    async def run():

        async def source():

            raise TimeoutError("Upstream timeout")  # Simulate an independent upstream timeout

            yield "Unused"  # Preserve asynchronous generator semantics

        controller = StreamingDeadlineController(StreamingTimeoutPolicy())  # Create a deadline controller

        stream = source()  # Create the simulated upstream stream

        try:

            with pytest.raises(TimeoutError, match="Upstream timeout"):  # Verify the original error is preserved

                await controller.next_event(stream)  # Execute the failing upstream request

        finally:

            await stream.aclose()  # Release the upstream generator

    asyncio.run(run())  # Execute the asynchronous test
