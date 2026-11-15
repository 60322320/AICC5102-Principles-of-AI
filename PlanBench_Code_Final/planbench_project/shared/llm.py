"""
llm.py - the ONLY place where the model is called.

Because every part uses this one function, the model, temperature and seed
are guaranteed to be the same in Parts A, B and C.
"""
from shared import settings

_client = None   # the OpenAI connection


def _get_client():
    global _client
    if _client is None:
        try:
            from openai import OpenAI
        except ImportError:
            raise SystemExit("Install the requirements first: pip install -r requirements.txt")
        _client = OpenAI()   # uses OPENAI_API_KEY from the .env file
    return _client


def chat(messages, seed, client=None):
    """Send a conversation to the model.

    messages : is the conversation, as a list of turns {"role": "system"/"user"/"assistant", "content": "..."}:
        system: the instruction to the model (“You are the planner assistant…”)
        user: what we send (the PlanBench prompt, or the feedback)
        assistant: what the model said earlier (used in B and C, so the model sees its own first plan)

    seed     : run number (1, 2 or 3)
    client   : only used by the offline test, which passes a fake model

    Returns (answer text, token counts, extra info about the model version).
    """
    client = client or _get_client()
    reply = client.chat.completions.create(model=settings.MODEL, messages=messages,
                                           temperature=settings.TEMPERATURE, seed=seed)
    usage = getattr(reply, "usage", None)
    tokens = {"input_tokens": getattr(usage, "prompt_tokens", None),
              "output_tokens": getattr(usage, "completion_tokens", None)}
    info = {"model_returned": getattr(reply, "model", None),
            "system_fingerprint": getattr(reply, "system_fingerprint", None)}


    return reply.choices[0].message.content or "", tokens, info
