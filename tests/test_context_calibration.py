
import asyncio  # Import asynchronous execution
from unittest.mock import AsyncMock  # Import mocked asynchronous measurements

import httpx  # Import mocked HTTP transport
import pytest  # Import automated testing support

from benchmarks.context_calibration import ContextCalibration, ContextCalibrationError  # Import calibration functionality

def measurement(tokens):

    return {
        "reported_prompt_tokens": tokens,
        "response": "Paris",
    }  # Create a synthetic calibration measurement

def make_engine(tokens, max_attempts=6):

    engine = ContextCalibration(max_attempts=max_attempts)  # Create an independent calibration engine

    engine.measure = AsyncMock(
        side_effect=[measurement(count) for count in tokens]
    )  # Replace live inference with deterministic measurements

    return engine  # Return the mocked calibration engine

def test_default_attempt_limit():

    assert ContextCalibration().max_attempts == 6  # Verify the default attempt limit

def test_invalid_attempt_limit():

    with pytest.raises(ValueError):

        ContextCalibration(max_attempts=0)  # Reject an invalid attempt limit

def test_token_bounds():

    assert ContextCalibration().token_bounds(128) == (116, 140)  # Verify inclusive calibration boundaries

def test_invalid_target():

    with pytest.raises(ValueError):

        ContextCalibration().token_bounds(300)  # Reject unsupported context targets

def test_first_attempt_success():

    engine = make_engine([128])  # Simulate immediate successful calibration

    result = asyncio.run(engine.calibrate(128))  # Execute calibration

    assert result["success"] is True  # Verify successful calibration

    assert result["attempt_count"] == 1  # Verify immediate completion

def test_lower_boundary():

    engine = make_engine([116])  # Simulate the minimum acceptable count

    result = asyncio.run(engine.calibrate(128))  # Execute calibration

    assert result["success"] is True  # Verify inclusive lower boundary

def test_upper_boundary():

    engine = make_engine([140])  # Simulate the maximum acceptable count

    result = asyncio.run(engine.calibrate(128))  # Execute calibration

    assert result["success"] is True  # Verify inclusive upper boundary

def test_increase_background():

    engine = make_engine([80, 128])  # Simulate insufficient context followed by success

    result = asyncio.run(engine.calibrate(128))  # Execute calibration

    assert result["success"] is True  # Verify successful correction

    assert result["history"][1]["character_budget"] > result["history"][0]["character_budget"]  # Verify increased background budget

def test_decrease_background():

    engine = make_engine([180, 128])  # Simulate excessive context followed by success

    result = asyncio.run(engine.calibrate(128))  # Execute calibration

    assert result["success"] is True  # Verify successful correction

    assert result["history"][1]["character_budget"] < result["history"][0]["character_budget"]  # Verify reduced background budget

def test_attempt_limit():

    engine = make_engine([80, 90], max_attempts=2)  # Simulate unsuccessful bounded calibration

    result = asyncio.run(engine.calibrate(128))  # Execute calibration

    assert result["success"] is False  # Verify unsuccessful calibration

    assert result["attempt_count"] == 2  # Verify the attempt limit

def test_best_candidate_preserved():

    engine = make_engine([100, 200], max_attempts=2)  # Simulate two unsuccessful measurements

    result = asyncio.run(engine.calibrate(128))  # Execute calibration

    assert result["candidate"]["actual_prompt_tokens"] == 100  # Verify the closest measured candidate

def test_measurement_history():

    engine = make_engine([80, 128])  # Simulate a two-attempt calibration

    result = asyncio.run(engine.calibrate(128))  # Execute calibration

    assert len(result["history"]) == 2  # Verify complete attempt history

    assert result["history"][0]["reported_prompt_tokens"] == 80  # Verify the initial measurement

    assert result["history"][1]["reported_prompt_tokens"] == 128  # Verify the corrected measurement

def test_http_measurement():

    def handler(request):

        return httpx.Response(
            200,
            json={
                "done": True,
                "prompt_eval_count": 128,
                "message": {"content": "Paris"},
            },
        )  # Simulate a successful Ollama HTTP response

    engine = ContextCalibration(
        transport=httpx.MockTransport(handler)
    )  # Initialize the engine with mocked HTTP communication

    candidate = engine.generator.generate(128)  # Generate the diagnostic context

    result = asyncio.run(engine.measure(candidate))  # Execute the mocked diagnostic request

    assert result["reported_prompt_tokens"] == 128  # Verify the extracted token measurement

def test_invalid_token_measurement():

    def handler(request):

        return httpx.Response(
            200,
            json={
                "done": True,
                "prompt_eval_count": True,
                "message": {"content": "Paris"},
            },
        )  # Simulate an invalid Boolean token measurement

    engine = ContextCalibration(
        transport=httpx.MockTransport(handler)
    )  # Initialize mocked HTTP communication

    with pytest.raises(ContextCalibrationError):

        asyncio.run(engine.measure(engine.generator.generate(128)))  # Reject invalid reported tokens

def test_incomplete_inference():

    def handler(request):

        return httpx.Response(
            200,
            json={"done": False},
        )  # Simulate incomplete diagnostic inference

    engine = ContextCalibration(
        transport=httpx.MockTransport(handler)
    )  # Initialize mocked HTTP communication

    with pytest.raises(ContextCalibrationError):

        asyncio.run(engine.measure(engine.generator.generate(128)))  # Reject incomplete inference


def test_custom_initial_character_budget():

    engine = make_engine([128])  # Simulate immediate successful calibration

    result = asyncio.run(
        engine.calibrate(
            128,
            initial_character_budget=524,
        )
    )  # Execute calibration using a previously verified budget

    assert result["success"] is True  # Verify successful calibration

    assert result["history"][0]["character_budget"] == 524  # Verify the custom starting budget


def test_negative_initial_character_budget():

    engine = make_engine([128])  # Create a mocked calibration engine

    with pytest.raises(ValueError):

        asyncio.run(
            engine.calibrate(
                128,
                initial_character_budget=-1,
            )
        )  # Reject invalid starting character budgets


def test_measurement_failure_preserves_history():

    engine = ContextCalibration()  # Create an independent calibration engine

    engine.measure = AsyncMock(
        side_effect=[
            measurement(80),
            ContextCalibrationError("Simulated connection failure"),
        ]
    )  # Simulate a failure after a completed measurement

    result = asyncio.run(
        engine.calibrate(128)
    )  # Execute the interrupted calibration

    assert result["success"] is False  # Verify unsuccessful calibration status

    assert result["attempt_count"] == 1  # Verify the completed measurement count

    assert len(result["history"]) == 1  # Verify earlier measurement history is retained

    assert result["candidate"]["actual_prompt_tokens"] == 80  # Verify the closest candidate is retained

    assert "Simulated connection failure" in result["failure_reason"]  # Verify failure provenance


def test_initial_measurement_failure():

    engine = ContextCalibration()  # Create an independent calibration engine

    engine.measure = AsyncMock(
        side_effect=ContextCalibrationError(
            "Simulated initial failure"
        )
    )  # Simulate failure before any successful measurement

    result = asyncio.run(
        engine.calibrate(128)
    )  # Execute the unsuccessful calibration

    assert result["success"] is False  # Verify unsuccessful calibration status

    assert result["candidate"] is None  # Verify no measured candidate is fabricated

    assert result["history"] == []  # Verify no completed measurements are fabricated
