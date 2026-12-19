import time  # Measure experiment runtime
from datetime import datetime, timezone  # Record UTC timestamps
from benchmarks.streaming_comparison import StreamingComparison  # Reuse controlled inference
from benchmarks.comparison_analysis import comparison_analysis, PRIMARY_METRIC  # Reuse paired statistics
from benchmarks.research_pipeline import ResearchPipeline  # Reuse metadata and export services


class ComparisonResearchPipeline(ResearchPipeline):  # Extend the existing research infrastructure
    async def run_comparison(self, config, prompts):
        config = config.model_copy(deep=True)  # Freeze the benchmark settings
        prompts = [p.model_copy(deep=True) for p in prompts]  # Freeze the prompt dataset
        if not prompts or len({p.prompt_id for p in prompts}) != len(prompts):
            raise ValueError('A nonempty set of unique prompts is required.')  # Reject invalid plans
        benchmark = StreamingComparison(config)  # Initialize the paired engines
        plan = {}  # Index every planned condition
        pair = 0  # Initialize pair numbering
        for repetition in range(1, config.repetitions + 1):
            for prompt in prompts:
                pair += 1  # Match the existing engine traversal
                for position, mode in enumerate(benchmark.execution_order(pair), 1):
                    plan[pair, mode] = dict(pair_number=pair, inference_mode=mode, order_position=position, prompt_id=prompt.prompt_id, repetition=repetition, prompt=prompt.text, category=prompt.category)  # Preserve planned conditions
        metadata = self.metadata.collect(experiment_name=config.experiment_name, model=config.model, configuration={'benchmark': config.model_dump(mode='json'), 'prompts': [p.model_dump(mode='json') for p in prompts], 'design': 'alternating_order_warm_paired', 'prompt_cache_controlled': False, 'os_cache_controlled': False, 'data_source': 'live_benchmark', 'non_streaming_total_timeout_seconds': config.streaming_policy.total_timeout_seconds})  # Capture reproducibility metadata
        eid = metadata['experiment_id']  # Select the master identifier
        benchmark.experiment_id = eid  # Synchronize the comparison engine
        benchmark.streaming.experiment_id = eid  # Synchronize streaming records
        benchmark.non_streaming.experiment_id = eid  # Synchronize non-streaming records
        metadata['model_identity'] = await self.get_model_identity(config.model)  # Capture initial model digest
        metadata['experiment_started_at_utc'] = datetime.now(timezone.utc).isoformat()  # Record start time
        started = time.perf_counter()  # Start runtime measurement
        records = []  # Retain observations across ordinary exceptions
        error = None  # Initialize execution error
        try:
            await benchmark.run(prompts, results=records)  # Execute the existing controlled experiment
        except Exception as exc:
            error = {'error_type': type(exc).__name__, 'error_message': str(exc)}  # Preserve execution failure
        metadata['experiment_runtime_seconds'] = round(time.perf_counter() - started, 4)  # Record inference runtime
        metadata['experiment_finished_at_utc'] = datetime.now(timezone.utc).isoformat()  # Record finish time
        metadata['execution_error'] = error  # Preserve failure information
        indexed = {}  # Index recorded observations
        for record in records:
            key = (record['pair_number'], record['inference_mode'])  # Identify the planned condition
            if key not in plan or key in indexed or record['experiment_id'] != eid:
                raise ValueError('Invalid or duplicate observation identity.')  # Reject corrupt provenance
            if any(record.get(k) != plan[key][k] for k in ('prompt_id', 'repetition', 'order_position')):
                raise ValueError('Observation does not match the experiment plan.')  # Reject mismatched conditions
            indexed[key] = record  # Preserve the original observation
        observations = []  # Construct the complete planned dataset
        for key, planned in plan.items():
            observations.append(indexed.get(key, {**planned, 'experiment_id': eid, 'request_attempted': None, 'success': False, 'eligible_for_comparison': False, 'metrics': None, 'error_type': 'MissingObservation', 'error_message': 'No completed observation recorded; attempt status unknown.'}))  # Represent missing observations without guessing attempt status
        pairs = []  # Collect complete eligible pairs
        for number in range(1, pair + 1):
            a, b = (indexed.get((number, mode)) for mode in ('streaming', 'non_streaming'))  # Retrieve both conditions
            if all(r and r.get('success') is True and r.get('eligible_for_comparison') is True for r in (a, b)):
                pairs.append((a, b))  # Preserve valid paired observations
        report = comparison_analysis.analyze(pairs)  # Calculate advanced statistics
        report['experiment_id'] = eid  # Preserve identity even when no pairs qualify
        report['planned_observations'] = len(plan)  # Count planned conditions
        report['recorded_observations'] = len(records)  # Count completed records
        report['attempted_observations'] = sum(r.get('request_attempted') is True for r in records)  # Count known attempts
        report['missing_observations'] = len(plan) - len(records)  # Count unknown conditions
        complete = error is None and len(pairs) == pair and report['metrics'][PRIMARY_METRIC]['pair_count'] == pair  # Require complete primary measurements
        metadata['experiment_status'] = 'completed' if complete else 'incomplete'  # Classify experiment completeness
        directory = self.exporter.export(metadata, observations, report)  # Export all planned records and statistics
        integrity = self.exporter.verify_export(directory)  # Verify file checksums
        if not integrity:
            raise RuntimeError('Research dataset integrity verification failed.')  # Reject corrupted exports
        return dict(experiment_id=eid, directory=directory, metadata=metadata, observations=observations, statistics=report, integrity=integrity, success=complete)  # Return the verified dataset


comparison_research_pipeline = ComparisonResearchPipeline()  # Initialize the reusable pipeline
