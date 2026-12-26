"""A CodeAgent that writes and runs Python, with two web tools that filter out leaked answers."""
import os
import re
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from markdownify import markdownify
from smolagents import CodeAgent, DuckDuckGoSearchTool, OpenAIModel, VisitWebpageTool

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

# Some models fall back to their own tool-call syntax, which runs nothing, and then make up the result.
TOOL_RULES = """
Use tools only by writing Python inside <code></code> tags, never <invoke> syntax.
Never write a tool's result yourself; wait for it.
"""

# GAIA answers are public. An agent that reads them is copying, not solving, so both web tools
# refuse Hugging Face pages and any page that looks like a copy of GAIA or a course solution.
BLOCKED_HOSTS = ("huggingface.co", "hf.co", "hf.space")
LEAK_MARKERS = ("gaia benchmark", "gaia dataset", "gaia agent", "gaia level", "agents course", "final assignment template")


# Wikipedia and others refuse clients that do not say what they are.
USER_AGENT = "gaia-course-agent/0.1 (educational project)"


def is_blocked_url(url: str) -> bool:
    host = urlparse(url).hostname or ""
    return any(host == blocked or host.endswith("." + blocked) for blocked in BLOCKED_HOSTS)


def looks_leaked(text: str) -> bool:
    words = re.sub(r"(%20|[-_\s])+", " ", text.lower())  # "GAIA-benchmark" matches "gaia benchmark"
    return any(marker in words for marker in LEAK_MARKERS)


# Free search engines block scrapers without warning. "auto" lets ddgs try whichever others respond.
SEARCH_BACKENDS = ("yahoo", "auto")


class FilteredSearchTool(DuckDuckGoSearchTool):
    def forward(self, query: str) -> str:
        self._enforce_rate_limit()
        for backend in SEARCH_BACKENDS:
            try:
                # Ask for twice as many, as spares for the ones the filter drops.
                results = self.ddgs.text(query, max_results=self.max_results * 2, backend=backend)
                break
            except Exception as error:
                failure = error
        else:  # every backend failed
            return f"Search failed: {failure}. Try a different or shorter query."
        kept = [
            f"[{r['title']}]({r['href']})\n{r['body']}"
            for r in results
            if not is_blocked_url(r["href"]) and not looks_leaked(f"{r['href']} {r['title']} {r['body']}")
        ]
        if not kept:
            return "No usable results. Try a different or shorter query."
        return "## Search Results\n\n" + "\n\n".join(kept[: self.max_results])


class FilteredVisitTool(VisitWebpageTool):
    # The model only knows what the description says, so tell it about the limit.
    description = VisitWebpageTool.description + " Only the first 20000 characters are returned."

    def forward(self, url: str) -> str:
        refusal = "This page is blocked. Use a different source."
        if is_blocked_url(url) or looks_leaked(url):
            return refusal  # nothing is downloaded
        try:
            response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=20)
            response.raise_for_status()
        except requests.RequestException as error:
            return f"Error fetching the webpage: {error}"
        if is_blocked_url(response.url):  # the address can redirect to a blocked site
            return refusal

        # Menus and link addresses would fill the whole limit before the article even starts.
        page = BeautifulSoup(response.text, "html.parser")
        for tag in page(["script", "style", "nav", "header", "footer", "aside"]):
            tag.decompose()
        body = page.find("main") or page
        content = re.sub(r"\n\s*\n+", "\n\n", markdownify(str(body), strip=["a", "img"])).strip()

        if looks_leaked(content):
            return refusal
        return self._truncate_content(content, self.max_output_length)


class CodeOnlyModel(OpenAIModel):
    """Cuts the model off when it starts a tool call that would run nothing."""

    def generate(self, messages, stop_sequences=None, **kwargs):
        stop_sequences = list(stop_sequences or []) + ["<invoke"]  # keeps the agent's own, such as </code>
        message = super().generate(messages, stop_sequences=stop_sequences, **kwargs)
        if not (message.content or "").strip():  # an empty message in the history can break the next request
            message.content = "(Stopped: that was not a Python code block.)"
        return message


def build_model():
    """Pick the provider with PROVIDER=... in .env. MODEL_ID is optional and overrides the default."""
    name = os.getenv("PROVIDER", "groq").lower()
    if name not in PROVIDERS:
        raise SystemExit(f"Unknown PROVIDER '{name}'. Choose one of: {', '.join(PROVIDERS)}")
    provider = PROVIDERS[name]
    api_key = os.getenv(provider["key_name"])
    if not api_key:
        raise SystemExit(f"{provider['key_name']} is missing. Add it to your .env file.")
    return CodeOnlyModel(
        model_id=os.getenv("MODEL_ID") or provider["model_id"],
        api_base=provider["api_base"],
        api_key=api_key,
        requests_per_minute=provider["rpm"],
    )


class GaiaAgent:
    def __init__(self, model=None):
        self.agent = CodeAgent(
            # Whatever the model prints from a tool result is sent again on every later step, so keep these modest.
            tools=[FilteredSearchTool(max_results=5), FilteredVisitTool(max_output_length=20000)],
            model=model or build_model(),
            instructions=ANSWER_RULES + TOOL_RULES,
            max_steps=8,  # stops an agent that is going in circles
        )

    def __call__(self, question: str) -> str:
        return str(self.agent.run(question)).strip()
