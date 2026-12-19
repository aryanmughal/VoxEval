import asyncio  # Execute asynchronous test workflows
import json  # Read exported datasets
from unittest.mock import AsyncMock  # Mock model metadata
from uuid import uuid4  # Generate test identifiers
import pytest  # Import test framework
from benchmarks.benchmark_config import BenchmarkConfig, BenchmarkPrompt  # Configure synthetic experiments
from benchmarks.comparison_research_pipeline import ComparisonResearchPipeline  # Import the pipeline
from benchmarks.research_exporter import ResearchExporter  # Use isolated exports
from benchmarks.streaming_comparison import StreamingComparison  # Mock inference only


@pytest.mark.parametrize('failure', [False, True])  # Verify complete and incomplete experiments
def test_export(tmp_path, monkeypatch, failure):
    pipeline = ComparisonResearchPipeline(exporter=ResearchExporter(tmp_path))  # Isolate dataset output
    monkeypatch.setattr(pipeline.metadata, 'collect', lambda **kw: {'experiment_id': str(uuid4()), **kw})  # Mock environment metadata
    monkeypatch.setattr(pipeline, 'get_model_identity', AsyncMock(return_value={'digest': 'test', 'verified': True}))  # Avoid network access
    async def fake_run(self, prompts, results):
        assert self.experiment_id == self.streaming.experiment_id == self.non_streaming.experiment_id  # Verify shared identity
        for pair in (1, 2):
            for position, mode in enumerate(self.execution_order(pair), 1):
                results.append(dict(experiment_id=self.experiment_id, pair_number=pair, prompt_id='P', repetition=pair, order_position=position, inference_mode=mode, success=True, request_attempted=True, eligible_for_comparison=True, metrics={'client_first_text_seconds': pair if mode == 'streaming' else pair * 3}))  # Add deterministic observations
            if failure:
                raise RuntimeError('Simulated failure')  # Preserve the first completed pair
        return results  # Return synthetic records
    monkeypatch.setattr(StreamingComparison, 'run', fake_run)  # Replace live inference
    result = asyncio.run(pipeline.run_comparison(BenchmarkConfig(repetitions=2), [BenchmarkPrompt(prompt_id='P', category='test', text='Test')]))  # Execute pipeline
    assert result['success'] is not failure  # Verify completeness classification
    assert result['integrity'] is True  # Verify checksums
    assert len(result['observations']) == 4  # Preserve every planned condition
    assert result['statistics']['complete_pair_count'] == (1 if failure else 2)  # Verify matched pairs
    assert all(r['experiment_id'] == result['experiment_id'] for r in result['observations'])  # Verify observation provenance
    manifest = json.loads((result['directory'] / 'manifest.json').read_text())  # Read exported manifest
    assert manifest['experiment_id'] == result['experiment_id'] == result['statistics']['experiment_id']  # Verify cross-file identity
    assert result['statistics']['missing_observations'] == (2 if failure else 0)  # Verify missing records
