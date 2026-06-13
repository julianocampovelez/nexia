"""Memory management configuration constants."""

# Maximum tokens allowed in the conversation window sent to the LLM.
# This leaves room for the system prompt (~500 tokens) and the response (~1000 tokens).
# For gpt-4o-mini with 128k context, we keep the window conservative for cost/speed.
MAX_CONTEXT_TOKENS = 4000

# Number of recent messages to always keep (never summarized).
# These provide immediate conversational context.
RECENT_MESSAGES_TO_KEEP = 10

# Threshold: when total messages exceed this, trigger summarization of older messages.
SUMMARIZATION_THRESHOLD = 16

# Token budget for the summary itself.
MAX_SUMMARY_TOKENS = 500
