
from backend.app.repositories.conversation_repository import ConversationRepository, conversation_repository  # Import conversation database operations

from backend.app.schemas.conversation import ConversationMessageRequest, ConversationTurnResponse, MessageCreate  # Import conversation schemas

from backend.app.services.ollama_chat_service import OllamaChatService, ollama_chat_service  # Import the Ollama chat service


class ConversationService:  # Define the multi-turn conversation business logic

    def __init__(  # Initialize the conversation service
        self,
        repository: ConversationRepository,
        chat_service: OllamaChatService,
        max_history_messages: int = 20,
    ):

        self.repository = repository  # Store the conversation repository

        self.chat_service = chat_service  # Store the LLM inference service

        self.max_history_messages = max_history_messages  # Limit the number of historical messages supplied


    def build_context(  # Construct the messages supplied to the language model
        self,
        conversation: dict,
        prompt: str,
    ) -> list[dict]:

        messages = [  # Start the conversation with its system instructions
            {
                "role": "system",  # Identify the system instruction role
                "content": conversation["system_prompt"],  # Retrieve the stored system prompt
            }
        ]

        history = [  # Select previous user and assistant messages
            message for message in conversation["messages"]
            if message["role"] in ("user", "assistant")
        ]

        history = history[-self.max_history_messages:]  # Select the most recent historical messages

        if history and history[0]["role"] == "assistant":  # Check for an incomplete first historical turn

            history = history[1:]  # Remove the leading assistant message

        for message in history:  # Iterate through the selected conversation history

            messages.append(  # Append each historical message
                {
                    "role": message["role"],  # Preserve the original message role
                    "content": message["content"],  # Preserve the original message text
                }
            )

        messages.append(  # Append the current user message
            {
                "role": "user",  # Identify the current message as user input
                "content": prompt,  # Supply the current user prompt
            }
        )

        return messages  # Return the constructed conversation context


    async def send_message(  # Process a complete conversation turn
        self,
        conversation_id: str,
        request: ConversationMessageRequest,
    ) -> ConversationTurnResponse:

        conversation = self.repository.get_conversation_detail(conversation_id)  # Retrieve the conversation and its history

        if conversation is None:  # Check whether the requested conversation exists

            raise LookupError("Conversation not found.")  # Reject an invalid conversation identifier

        messages = self.build_context(conversation, request.prompt)  # Construct the LLM conversation context

        result = await self.chat_service.chat(  # Generate a contextual response using Ollama
            model=conversation["model"],  # Select the conversation's language model
            messages=messages,  # Supply system instructions and conversation history
            temperature=request.temperature,  # Configure inference randomness
            max_tokens=request.max_tokens,  # Configure maximum output tokens
        )

        metrics = result["metrics"]  # Extract the actual inference performance metrics

        user_message = MessageCreate(  # Construct the user message record
            role="user",  # Identify the user message
            content=request.prompt,  # Store the current prompt
        )

        assistant_message = MessageCreate(  # Construct the generated assistant message record
            role="assistant",  # Identify the assistant response
            content=result["response"],  # Store the generated response
            model=result["model"],  # Store the language model used
            latency_seconds=metrics["response_time_seconds"],  # Store measured request latency
            generated_tokens=metrics["generated_tokens"],  # Store generated token count
            tokens_per_second=metrics["tokens_per_second"],  # Store generation throughput
        )

        saved = self.repository.save_turn(  # Save both messages atomically after successful inference
            conversation_id=conversation_id,
            user_message=user_message,
            assistant_message=assistant_message,
            expected_updated_at=conversation["updated_at"],
        )

        return ConversationTurnResponse(  # Return the complete conversation result
            conversation_id=conversation_id,
            model=result["model"],
            prompt=request.prompt,
            response=result["response"],
            context_messages=len(messages),
            user_message_id=saved["user_message_id"],
            assistant_message_id=saved["assistant_message_id"],
            metrics=metrics,
            success=True,
        )


conversation_service = ConversationService(  # Create the shared conversation service
    repository=conversation_repository,
    chat_service=ollama_chat_service,
)
