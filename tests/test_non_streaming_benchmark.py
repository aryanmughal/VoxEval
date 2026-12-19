
import asyncio  # Import asynchronous test execution
import json  # Import HTTP payload inspection

import httpx  # Import the controlled HTTP mock transport
import pytest  # Import the automated testing framework

from benchmarks.benchmark_config import BenchmarkConfig, BenchmarkPrompt  # Import research configuration
from benchmarks.non_streaming_benchmark import NonStreamingBenchmark  # Import the new benchmark engine


@pytest.fixture
def config():
    return BenchmarkConfig()  # Provide an independent research configuration


@pytest.fixture
def prompt():
    return BenchmarkPrompt(
        prompt_id="TEST001",
        category="factual",
        text="Define artificial intelligence.",
    )  # Provide a standardized test prompt


@pytest.fixture
def valid_response():
    return {
        "model": "qwen2.5:3b",
        "message": {
            "role": "assistant",
            "content": "Artificial intelligence enables machines to perform intelligent tasks.",
        },
        "done": True,
        "done_reason": "stop",
        "total_duration": 4_000_000_000,
        "load_duration": 100_000_000,
        "prompt_eval_count": 20,
        "prompt_eval_duration": 400_000_000,
        "eval_count": 30,
        "eval_duration": 3_000_000_000,
    }  # Provide deterministic Ollama research measurements


def execute(config, prompt, handler):
    transport = httpx.MockTransport(handler)  # Replace the real HTTP connection with a controlled mock

    benchmark = NonStreamingBenchmark(
        config=config,
        transport=transport,
    )  # Initialize the isolated test benchmark

    return asyncio.run(benchmark.run_single(prompt, 1))  # Execute one controlled inference request


def test_successful_inference(config, prompt, valid_response):
    result = execute(
        config,
        prompt,
        lambda request: httpx.Response(200, json=valid_response),
    )  # Execute a successful mocked inference

    assert result["success"] is True  # Verify successful inference
    assert result["response"] == valid_response["message"]["content"]  # Verify response preservation
    assert result["error_type"] is None  # Verify absence of errors


def test_request_payload(config, prompt, valid_response):
    def handler(request):
        payload = json.loads(request.content)  # Decode the outgoing HTTP request

        assert request.url.path == "/api/chat"  # Verify the equivalent Ollama endpoint
        assert payload["stream"] is False  # Verify non-streaming execution
        assert payload["model"] == config.model  # Verify the configured model
        assert payload["options"]["temperature"] == config.temperature  # Verify temperature consistency
        assert payload["options"]["num_predict"] == config.max_tokens  # Verify output-token consistency
        assert payload["messages"][0]["content"] == config.system_prompt  # Verify the standardized system prompt
        assert payload["messages"][1]["content"] == prompt.text  # Verify the standardized user prompt

        return httpx.Response(200, json=valid_response)  # Return a successful mocked response

    result = execute(config, prompt, handler)  # Execute the payload validation
    assert result["success"] is True  # Verify successful completion


def test_duration_conversion(config, prompt, valid_response):
    result = execute(config, prompt, lambda request: httpx.Response(200, json=valid_response))  # Execute mocked inference

    metrics = result["metrics"]  # Extract normalized measurements

    assert metrics["server_total_duration_seconds"] == 4.0  # Verify server duration conversion
    assert metrics["model_load_time_seconds"] == 0.1  # Verify model loading conversion
    assert metrics["prompt_processing_seconds"] == 0.4  # Verify prompt processing conversion
    assert metrics["generation_time_seconds"] == 3.0  # Verify generation duration conversion


def test_token_throughput(config, prompt, valid_response):
    result = execute(config, prompt, lambda request: httpx.Response(200, json=valid_response))  # Execute mocked inference

    assert result["metrics"]["tokens_per_second"] == 10.0  # Verify throughput calculation
    assert result["metrics"]["generated_tokens"] == 30  # Verify generated token count
    assert result["metrics"]["prompt_tokens"] == 20  # Verify prompt token count


def test_unavailable_streaming_metrics(config, prompt, valid_response):
    result = execute(config, prompt, lambda request: httpx.Response(200, json=valid_response))  # Execute mocked inference

    metrics = result["metrics"]  # Extract normalized research measurements

    assert metrics["ttft_approximation_seconds"] is None  # Verify unavailable internal first-token timing
    assert metrics["chunk_count"] is None  # Verify unavailable chunk count
    assert metrics["mean_inter_chunk_seconds"] is None  # Verify unavailable inter-chunk latency
    assert metrics["client_first_text_seconds"] == metrics["total_latency_seconds"]  # Verify complete-response availability


def test_missing_server_metrics(config, prompt, valid_response):
    valid_response.pop("eval_duration")  # Remove generation duration
    valid_response.pop("prompt_eval_duration")  # Remove prompt processing duration

    result = execute(config, prompt, lambda request: httpx.Response(200, json=valid_response))  # Execute mocked inference

    assert result["success"] is True  # Verify that missing optional measurements are accepted
    assert result["metrics"]["generation_time_seconds"] is None  # Preserve missing generation duration
    assert result["metrics"]["prompt_processing_seconds"] is None  # Preserve missing prompt duration
    assert result["metrics"]["tokens_per_second"] is None  # Avoid inventing throughput


def test_truncated_response(config, prompt, valid_response):
    valid_response["done_reason"] = "length"  # Simulate output-token-limit termination

    result = execute(config, prompt, lambda request: httpx.Response(200, json=valid_response))  # Execute mocked inference

    assert result["success"] is True  # Verify protocol completion
    assert result["metrics"]["response_truncated"] is True  # Verify truncation detection


def test_empty_response(config, prompt, valid_response):
    valid_response["message"]["content"] = "   "  # Simulate an empty generated response

    result = execute(config, prompt, lambda request: httpx.Response(200, json=valid_response))  # Execute mocked inference

    assert result["success"] is False  # Verify rejection of empty responses
    assert result["metrics"] is None  # Verify that successful metrics are not fabricated


def test_incomplete_response(config, prompt, valid_response):
    valid_response["done"] = False  # Simulate an incomplete inference response

    result = execute(config, prompt, lambda request: httpx.Response(200, json=valid_response))  # Execute mocked inference

    assert result["success"] is False  # Verify rejection of incomplete inference


def test_http_failure(config, prompt):
    result = execute(config, prompt, lambda request: httpx.Response(503))  # Simulate an unavailable Ollama service

    assert result["success"] is False  # Verify HTTP failure preservation
    assert result["error_type"] == "HTTPStatusError"  # Verify the recorded failure category


def test_invalid_json(config, prompt):
    result = execute(
        config,
        prompt,
        lambda request: httpx.Response(200, content=b"invalid JSON"),
    )  # Simulate a malformed HTTP response

    assert result["success"] is False  # Verify malformed response rejection


def test_invalid_duration(config, prompt, valid_response):
    valid_response["eval_duration"] = -100  # Simulate an invalid negative duration

    result = execute(config, prompt, lambda request: httpx.Response(200, json=valid_response))  # Execute mocked inference

    assert result["success"] is False  # Verify invalid metric rejection
    assert result["error_type"] == "ValueError"  # Verify the recorded validation failure


def test_transport_timeout(config, prompt):
    def handler(request):
        raise httpx.ReadTimeout("Simulated timeout", request=request)  # Simulate an HTTP transport timeout

    result = execute(config, prompt, handler)  # Execute the controlled timeout test

    assert result["success"] is False  # Verify timeout failure preservation
    assert result["error_type"] == "ReadTimeout"  # Verify the recorded timeout category


def test_total_deadline(config, prompt, valid_response):
    config.streaming_policy = type(config.streaming_policy)(
        first_text_timeout_seconds=0.01,
        idle_timeout_seconds=0.01,
        total_timeout_seconds=0.01,
    )  # Configure a short controlled test deadline

    async def handler(request):
        await asyncio.sleep(0.1)  # Simulate a response exceeding the total deadline
        return httpx.Response(200, json=valid_response)  # Return a delayed response

    result = execute(config, prompt, handler)  # Execute the application deadline test

    assert result["success"] is False  # Verify application-level timeout enforcement
    assert result["error_type"] == "TimeoutError"  # Verify the recorded deadline failure


def test_configuration_snapshot(config):
    benchmark = NonStreamingBenchmark(config)  # Initialize the research benchmark

    config.temperature = 0.9  # Modify the original configuration after initialization

    assert benchmark.config.temperature == 0.1  # Verify independent configuration preservation
