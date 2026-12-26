"""Step 1: the smallest useful agent. No tools yet, only a model that can write and run Python."""
import os

from dotenv import load_dotenv
from smolagents import CodeAgent, OpenAIModel

load_dotenv()  # reads .env on your computer; does nothing on the Space

# Settings that are safe to publish. The keys themselves live in .env or in Space Secrets.
# "rpm" = requests per minute, kept just below each provider's free limit.
PROVIDERS = {
    "groq": {
        "model_id": "qwen/qwen3.8-27b",
        "api_base": "https://api.groq.com/openai/v1",
        "key_name": "GROQ_API_KEY",
        "rpm": 8,
    },
    "cerebras": {
        "model_id": "qwen-3.8-27b",
        "api_base": "https://api.cerebras.ai/v1",
        "key_name": "CEREBRAS_API_KEY",
        "rpm": 60,
    },
    "claude": {
        "model_id": "claude-haiku-5-5",
        "api_base": "https://api.anthropic.com/v1/",
        "key_name": "ANTHROPIC_API_KEY",
        "rpm": 60,
    },
}

# GAIA is graded by text match, so the format of the answer matters as much as the content.
ANSWER_RULES = """
Your final answer is graded by exact text match. Call final_answer with ONLY the answer:
- no explanation, no full sentence, no "FINAL ANSWER", no full stop at the end
- numbers: digits only, no thousands separators, no units unless the question asks for them
- lists: separated by a comma and a space, in the order the question asks for
- follow every formatting instruction in the question
"""


def build_model():
    """Pick the provider with PROVIDER=... in .env. MODEL_ID is optional and overrides the default."""
    name = os.getenv("PROVIDER", "groq").lower()
    if name not in PROVIDERS:
        raise SystemExit(f"Unknown PROVIDER '{name}'. Choose one of: {', '.join(PROVIDERS)}")
    provider = PROVIDERS[name]
    api_key = os.getenv(provider["key_name"])
    if not api_key:
        raise SystemExit(f"{provider['key_name']} is missing. Add it to your .env file.")
    return OpenAIModel(
        model_id=os.getenv("MODEL_ID") or provider["model_id"],
        api_base=provider["api_base"],
        api_key=api_key,
        requests_per_minute=provider["rpm"],
    )


class GaiaAgent:
    def __init__(self, model=None):
        self.agent = CodeAgent(
            tools=[],  # Step 2: web search and a page reader go here
            model=model or build_model(),
            instructions=ANSWER_RULES,
            max_steps=8,  # stops an agent that is going in circles
        )

    def __call__(self, question: str) -> str:
        return str(self.agent.run(question)).strip()
