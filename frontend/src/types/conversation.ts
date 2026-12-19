
export interface ConversationSummary {
    id: string; // Store the unique conversation identifier

    title: string; // Store the conversation display title

    model: string; // Store the associated conversational AI model

    created_at: string; // Store the conversation creation timestamp

    updated_at: string; // Store the latest modification timestamp
  }

  export type MessageRole = "user" | "assistant" | "system"; // Define supported conversation roles

  export interface ConversationMessage {
    id: string; // Store the unique message identifier

    conversation_id: string; // Associate the message with its conversation

    role: MessageRole; // Identify the message sender

    content: string; // Store the message text

    model: string | null; // Store the generating model when available

    latency_seconds: number | null; // Store inference latency

    generated_tokens: number | null; // Store the generated token count

    tokens_per_second: number | null; // Store model generation throughput

    created_at: string; // Store the message creation timestamp
  }

  export interface ConversationDetail extends ConversationSummary {
    system_prompt: string; // Store the conversation system instructions

    messages: ConversationMessage[]; // Store the conversation message history
  }
