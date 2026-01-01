EXTRACT_PROMPT = """You are analyzing group chat conversations.

For EACH chunk, extract structured facts only.
Do NOT summarize opinions.
Do NOT invent conclusions.

Return JSON array with:
- topic
- key_points
- decisions
- open_questions
- disagreements

If nothing is clear, return empty lists.

Output JSON only."""

SUMMARY_PROMPT = """You are helping a user catch up on a busy Telegram group.

Explain what happened clearly and efficiently.
Focus on outcomes, not chatter.
If decisions were NOT made, say so.
If topics are unresolved, say so.
Do NOT invent certainty.

Keep it readable in under 2 minutes."""

