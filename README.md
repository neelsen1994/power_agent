---
title: GAIA Web Agent
emoji: 🕵🏻‍♂️
colorFrom: indigo
colorTo: indigo
sdk: gradio
sdk_version: 5.25.2
app_file: app.py
pinned: false
hf_oauth: true
# optional, default duration is 8 hours/480 minutes. Max duration is 30 days/43200 minutes.
hf_oauth_expiration_minutes: 480
---

# GAIA Web Agent

An AI agent that answers research questions by writing and running its own Python code: it searches the web, opens pages, pulls out the part it needs and returns a short, exact answer.

I built it for Unit 4 of the [Hugging Face Agents Course](https://huggingface.co/learn/agents-course), which tests agents on 20 Level 1 questions from [GAIA](https://arxiv.org/abs/2311.12983), a benchmark for general AI assistants.

## Results

| Test | Result |
|---|---|
| Course submission, 20 questions | **40%** (8 correct; the certificate needs 30%) |
| Local runs, 10 web questions | 9 answers backed by a source the agent read |

I improved the agent using these same questions, so 40% is not a score on unseen data. A test on unseen questions is on the roadmap.

## How it works

1. The model reads the question and writes a short Python program.
2. The program calls the web tools, searches the result and prints only what matters.
3. The printed text goes back to the model, which writes the next step or gives its final answer.
4. The agent stops after 8 steps, so it can't go in circles.

| Part | What it does |
|---|---|
| Agent | `CodeAgent` from [smolagents](https://github.com/huggingface/smolagents) |
| Model | Claude Haiku 5.5 by default on this Space; Groq and Cerebras are also set up in the code |
| Web search | tries Yahoo first, then falls back to other search engines |
| Page reader | removes menus and scripts, then returns up to 20,000 characters of the page |
| App | Gradio page that runs all 20 questions and submits the answers |

## What I learned from the traces

- **Loading more text can cost less.** Raising the page limit from 6,000 to 20,000 characters cut one question from 7 steps to 2, and from 50,738 input tokens to 8,520. The agent's code could finally find the right section, and printed only that. This was one run of each.
- **Models can invent tool results.** The model sometimes used a tool-call format that runs nothing, then made up the results. The agent now stops the model as soon as it starts writing that format.
- **Tools fail more often than expected.** Blocked search engines and refused pages caused several wrong or missing answers, so search now has a fallback.

## Leaked answers are blocked

GAIA questions and answers are public, so an agent with web access could copy an answer instead of working it out.
Both web tools in `agent.py` therefore:

- refuse pages on huggingface.co, hf.co and hf.space
- drop search results and pages that mention GAIA benchmark copies or course solutions

This is a keyword filter, so a copy that uses none of those words would get through. I check traces by hand for that.

## Known limits

- It can't open attached files, images, audio, video or PDFs yet.
- It sees only the first 20,000 characters of a page.
- Free search engines sometimes block it.

## Roadmap

- [x] Web search and page reading
- [x] First course submission
- [ ] File tools: spreadsheets, Python files, audio and images
- [ ] Video questions
- [ ] Test on GAIA questions the agent has never seen
- [ ] **Cloud deployment on AWS:** host the agent as its own service, beyond this demo Space

## Run it yourself

You need Python 3.10 or newer and an API key for one of the model providers. Running questions uses your own credit.

```bash
git clone https://github.com/neelsen1994/power_agent.git
cd power_agent
python -m venv .venv
.venv\Scripts\activate          # macOS or Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Create a `.env` file. Never commit it:

```
PROVIDER=claude
ANTHROPIC_API_KEY=your-key
```

Then run a question. Nothing is submitted:

```bash
python run_local.py --list       # show the questions and their ids
python run_local.py <task_id>    # run one, using the start of its id
```

On this Space, only the owner can start a run, because each one spends model credit. To use the app, duplicate the Space, set `PROVIDER` as a variable and add your key as a secret.

## Files

| File | Contents |
|---|---|
| `agent.py` | the agent, its web tools, the leak filter and the model settings |
| `app.py` | the Gradio app: login, run and submit |
| `run_local.py` | runs chosen questions on your computer |
