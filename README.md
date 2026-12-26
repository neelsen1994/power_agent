---
title: Template Final Assignment for Neel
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

Check out the configuration reference at https://huggingface.co/docs/hub/spaces-config-reference

## Leaked answers are blocked

GAIA questions and answers are public, so an agent with web access could copy an answer instead of working it out.
Both web tools in `agent.py` therefore:

- refuse pages on huggingface.co, hf.co and hf.space
- drop search results and pages that mention GAIA benchmark copies or course solutions

This is a keyword filter, so a copy that uses none of those words would get through. Traces are checked by hand for that.
