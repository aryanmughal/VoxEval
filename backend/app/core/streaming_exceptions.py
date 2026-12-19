
class StreamingDeadlineError(RuntimeError):  # Define the base streaming deadline exception

    code = "streaming_timeout"  # Define the default machine-readable error code


class FirstTextTimeoutError(StreamingDeadlineError):  # Represent a delayed first response

    code = "first_text_timeout"  # Identify first-text timeout failures


class StreamIdleTimeoutError(StreamingDeadlineError):  # Represent stalled text generation

    code = "stream_idle_timeout"  # Identify idle timeout failures


class StreamTotalTimeoutError(StreamingDeadlineError):  # Represent excessive total inference duration

    code = "stream_total_timeout"  # Identify total timeout failures
