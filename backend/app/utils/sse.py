
import json  # Import JSON serialization utilities

from pydantic import BaseModel  # Import Pydantic model support


def encode_sse(event: str, data: BaseModel | dict) -> str:  # Convert structured data into an SSE message

    if not event or "\n" in event or "\r" in event:  # Validate the event name
        raise ValueError("Invalid SSE event name.")  # Reject malformed event names

    if isinstance(data, BaseModel):  # Detect a Pydantic data model
        payload = data.model_dump(mode="json")  # Convert the model into JSON-compatible data
    else:
        payload = data  # Preserve the supplied dictionary

    serialized = json.dumps(payload, ensure_ascii=False, allow_nan=False)  # Serialize valid Unicode JSON

    return f"event: {event}\ndata: {serialized}\n\n"  # Construct the complete SSE event
