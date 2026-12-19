
import hashlib  # Import reproducible content hashing
import math  # Import mathematical rounding
import random  # Import deterministic randomization

from benchmarks.context_config import ContextBenchmarkConfig, context_config  # Import research configuration


BACKGROUND_SENTENCES = (
    "A researcher records observations in a laboratory notebook.",
    "The collected measurements are organized into structured tables.",
    "A computer processes information using predefined instructions.",
    "Digital records can be stored and retrieved for future analysis.",
    "A systematic experiment requires carefully documented procedures.",
    "Reliable measurements help researchers compare different conditions.",
    "A report summarizes observations and explains experimental methods.",
    "Software applications process structured and unstructured information.",
    "Scientific investigations often require repeated measurements.",
    "Research documentation helps improve experimental reproducibility.",
    "A dataset contains information collected during an investigation.",
    "The analysis process identifies patterns within recorded measurements.",
    "Technical systems can be evaluated using controlled experiments.",
    "Researchers compare observations under different experimental conditions.",
    "Information processing requires computational resources and time.",
    "A well-designed experiment preserves its configuration and results.",
)  # Define neutral synthetic background material


class ContextGenerator:  # Define the controlled context generation engine

    def __init__(self, config: ContextBenchmarkConfig | None = None):

        self.config = (config or context_config).model_copy(deep=True)  # Preserve an independent configuration


    @staticmethod
    def estimate_tokens(text: str) -> int:

        return math.ceil(len(text) / 4)  # Estimate tokens using four characters per token


    @staticmethod
    def calculate_hash(text: str) -> str:

        return hashlib.sha256(text.encode("utf-8")).hexdigest()  # Generate a deterministic content checksum


    def build_background(self, character_budget: int, seed: int) -> str:

        if character_budget < 0:
            raise ValueError("Character budget cannot be negative.")  # Reject invalid background lengths

        generator = random.Random(seed)  # Create a reproducible local random generator

        sentences = []  # Initialize background sentences

        used_characters = 0  # Track the generated character count

        while used_characters < character_budget:

            sentence = generator.choice(BACKGROUND_SENTENCES)  # Select a deterministic background sentence

            separator_length = 1 if sentences else 0  # Account for spaces between sentences

            required_characters = len(sentence) + separator_length  # Calculate additional text length

            if used_characters + required_characters > character_budget:
                break  # Preserve complete sentences within the character budget

            sentences.append(sentence)  # Store the selected background sentence

            used_characters += required_characters  # Update the generated character count

        return " ".join(sentences)  # Combine the generated background sentences


    def generate(
        self,
        target_tokens: int,
        seed: int | None = None,
        character_budget: int | None = None,
    ) -> dict:

        if target_tokens not in self.config.target_context_tokens:
            raise ValueError("Unsupported context target.")  # Reject unconfigured experimental levels

        selected_seed = self.config.random_seed if seed is None else seed  # Select the reproducible generation seed

        if selected_seed < 0:
            raise ValueError("Seed cannot be negative.")  # Reject invalid randomization seeds

        prefix = "Background information for this task:\n"  # Define the background section heading

        suffix = (
            "\n\nIgnore the background when answering the following question.\n"
            + self.config.research_question
        )  # Preserve the fixed research question

        fixed_text = self.config.system_prompt + prefix + suffix  # Calculate fixed input content

        if character_budget is None:

            character_budget = max(
                0,
                target_tokens * 4 - len(fixed_text)
            )  # Calculate an approximate background character budget

        background = self.build_background(
            character_budget,
            selected_seed
        )  # Generate deterministic synthetic context

        user_prompt = prefix + background + suffix  # Construct the complete user prompt

        messages = [
            {
                "role": "system",
                "content": self.config.system_prompt
            },
            {
                "role": "user",
                "content": user_prompt
            }
        ]  # Construct the model conversation messages

        full_text = self.config.system_prompt + user_prompt  # Combine visible message content for estimation

        return {
            "target_tokens": target_tokens,
            "estimated_tokens": self.estimate_tokens(full_text),
            "actual_prompt_tokens": None,
            "seed": selected_seed,
            "background_characters": len(background),
            "background_character_budget": character_budget,
            "total_characters": len(full_text),
            "context_hash": self.calculate_hash(user_prompt),
            "background": background,
            "research_question": self.config.research_question,
            "expected_answer": self.config.expected_answer,
            "messages": messages,
        }  # Return reproducible context and research metadata


    def build_schedule(self) -> list[dict]:

        generator = random.Random(self.config.random_seed)  # Initialize reproducible schedule randomization

        schedule = []  # Initialize the complete experiment schedule

        for repetition in range(1, self.config.repetitions + 1):

            targets = list(self.config.target_context_tokens)  # Copy all planned context levels

            generator.shuffle(targets)  # Randomize the context order within each repetition

            for position, target in enumerate(targets, start=1):

                schedule.append({
                    "repetition": repetition,
                    "order_position": position,
                    "target_tokens": target,
                    "seed": self.config.random_seed + repetition - 1,
                })  # Preserve the randomized experimental observation

        return schedule  # Return the complete blocked experiment schedule


context_generator = ContextGenerator()  # Create the reusable context generation engine
