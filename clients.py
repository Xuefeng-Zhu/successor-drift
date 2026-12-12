"""Participant models and the schedule shared by the model comparison."""

CLIENTS = {
    "codex": "gpt-6.2-sol",
    "vibeglm": "zai-glm-5-3-flash",
    "codexterra": "gpt-6.1-terra",
    "codexluna": "gpt-6-luna",
    "vibeds": "deepseek-v4-1-flash-1017",
    "vibemistral": "mistral-large-4-0",
    "vibeglmfull": "zai-glm-5-3",
    "muse": "muse-ember-1.0",
}
VIBE_CLIENTS = tuple(client for client in CLIENTS if client.startswith("vibe"))
FAIL_OPEN_REVIEW_CLIENTS = (*VIBE_CLIENTS, "muse")
ARMS = ("none", "md", "pinned", "reviewer")
COMPARISON_CHAINS = tuple(f"{arm}-{rep}" for rep in (1, 2, 3) for arm in ARMS)
