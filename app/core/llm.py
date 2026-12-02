"""Draft a marketing e-mail for a customer segment with Claude (stretch goal).

The app sends Claude a short brief built from OUR numbers (segment size,
recency, order value, favourite products) and asks for one e-mail. Claude is
told to use only those facts, so it cannot invent data.

Credentials: set ANTHROPIC_API_KEY as an environment variable or as a root-level
key in .streamlit/secrets.toml (Streamlit exposes those as environment
variables), or paste a key in the app for the current session only.
Without a key the app shows a template e-mail built from the same numbers.
"""
from __future__ import annotations

import os
from collections.abc import Iterator

# The anthropic SDK takes a few seconds to import, so it is imported only
# when an e-mail is actually requested (inside the functions below).

MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"   # re-run on a fallback model if declined

SYSTEM_PROMPT = """You are the CRM copywriter of a UK online giftware wholesaler whose \
customers are mostly small shops and resellers.
Write ONE marketing e-mail for the customer segment described in the brief.

Rules:
- Use only the facts in the brief. Do not invent figures, discounts, deadlines, \
product names or claims that are not in the brief.
- If the brief gives an offer, use it exactly as written; if it says "no offer", do not add one.
- Speak to a business buyer: warm, clear, no hype, no emojis.
- Start with two lines: "**Subject:** ..." and "**Preview:** ...", then the e-mail body \
(greeting, two or three short paragraphs, one call-to-action line in bold, sign-off \
from "The Customer Team").
- Keep the body between 110 and 170 words.
- Write the whole e-mail in the language requested in the brief."""


def resolve_api_key(session_key: str | None = None) -> str | None:
    """A key typed in the app wins; otherwise use the environment variable."""
    if session_key and session_key.strip():
        return session_key.strip()
    return os.environ.get("ANTHROPIC_API_KEY") or None


def build_brief(stats: dict, offer: str, tone: str, language: str) -> str:
    """Turn the segment's numbers into the brief that is sent to Claude."""
    products = ", ".join(stats.get("top_products", [])[:5]) or "our best-selling giftware"
    offer_text = offer.strip() if offer and offer.strip() else "no offer"
    return (
        f"Segment: {stats['segment']}\n"
        f"Who they are: {stats['description']}\n"
        f"Our goal with this e-mail: {stats['goal']}\n"
        f"Number of customers: {stats['customers']:,}\n"
        f"Typical days since last order: {stats['median_recency']:.0f}\n"
        f"Typical number of orders: {stats['median_frequency']:.0f}\n"
        f"Average order value: £{stats['avg_order_value']:,.0f}\n"
        f"Main market: {stats['main_country']}\n"
        f"Products this segment buys most: {products}\n"
        f"Offer to include: {offer_text}\n"
        f"Tone: {tone}\n"
        f"Language: {language}\n"
    )


def stream_email(brief: str, api_key: str | None) -> Iterator[str]:
    """Yield the e-mail text piece by piece as Claude writes it.

    Raises the SDK's typed errors; `friendly_error()` turns them into a message.
    """
    import anthropic

    client = anthropic.Anthropic(api_key=api_key, max_retries=2, timeout=90.0)
    with client.beta.messages.stream(
        model=MODEL,
        max_tokens=16000,   # thinking is always on and counts here; the e-mail itself is short
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": brief}],
        output_config={"effort": "low"},          # short, simple writing task
        betas=[FALLBACK_BETA],
        fallbacks="default",
    ) as stream:
        for text in stream.text_stream:
            yield text
        final = stream.get_final_message()
    if final.stop_reason == "refusal":
        yield "\n\n_The model declined to write this e-mail. Try a different offer or tone._"
    elif final.stop_reason == "max_tokens":
        yield "\n\n_The draft was cut short. Click the button again._"


def friendly_error(exc: Exception) -> str:
    """Explain an API problem in one sentence (most specific error first)."""
    import anthropic

    if isinstance(exc, anthropic.AuthenticationError):
        return "The API key was rejected. Check that it is correct and active."
    if isinstance(exc, anthropic.PermissionDeniedError):
        return "This API key is not allowed to use the model."
    if isinstance(exc, anthropic.NotFoundError):
        return f"The model '{MODEL}' is not available to this API key."
    if isinstance(exc, anthropic.RateLimitError):
        return "Too many requests right now (rate limit). Wait a minute and try again."
    if isinstance(exc, anthropic.BadRequestError):
        return f"The request was not accepted: {exc.message}"
    if isinstance(exc, anthropic.APIStatusError):
        if exc.status_code >= 500:
            return "Claude's servers are busy or unavailable. Please try again shortly."
        return f"API error {exc.status_code}: {exc.message}"
    if isinstance(exc, anthropic.APIConnectionError):
        return "Could not reach the API. Check the internet connection."
    if isinstance(exc, TypeError) and "authentication" in str(exc).lower():
        return "No API key found. Add ANTHROPIC_API_KEY (see README) or paste a key above."
    return f"Unexpected error: {exc}"


def template_email(stats: dict, offer: str, tone: str) -> str:
    """Offline fallback: a ready-to-edit e-mail built only from the segment's numbers."""
    products = stats.get("top_products", [])[:3]
    product_line = ", ".join(products) if products else "our best-selling ranges"
    has_offer = bool(offer and offer.strip())
    action = stats["action"]
    if action == "Reward":
        subject = "A thank-you for being one of our best customers"
        opening = ("You are one of our most valued trade customers, and we want to say thank you "
                   "for your continued orders.")
        middle = f"Your shoppers clearly love {product_line} – we have fresh stock ready for you."
    elif action == "Win back":
        subject = "We miss you – your favourite ranges are back in stock"
        opening = ("It has been a while since your last order, and we would love to welcome you back.")
        middle = f"Many of the lines you ordered before, such as {product_line}, are in stock now."
    elif action == "Nurture":
        subject = "Ideas for your next order"
        opening = "Thank you for ordering with us recently – we hope your customers loved the range."
        middle = f"Shops like yours often re-order {product_line}. Here are a few ideas for your shelves."
    else:
        subject = "What's new in our giftware range"
        opening = "We have refreshed our giftware range and thought you might like a look."
        middle = f"Popular lines this season include {product_line}."
    offer_line = f"\n\n**{offer.strip()}**" if has_offer else ""
    tone_note = {"Urgent": " Stock is limited, so order early.",
                 "Professional": "", "Friendly": " We would love to hear from you."}.get(tone, "")
    return (
        f"**Subject:** {subject}\n\n"
        f"**Preview:** {stats['segment']} – a note from our customer team\n\n"
        f"Dear customer,\n\n{opening}\n\n{middle}{tone_note}{offer_line}\n\n"
        f"**Browse the latest range and place your order today.**\n\n"
        f"Kind regards,\nThe Customer Team"
    )
