import json
import random
import re

import requests
from django.conf import settings

TONES = [
    ("friendly", "Friendly"),
    ("urgent", "Urgent / limited stock"),
    ("premium", "Premium"),
    ("playful", "Playful"),
]

HOOKS = {
    "friendly": ("👋", ["Meet your new favourite:", "Say hello to"]),
    "urgent": ("🔥", ["Selling fast:", "Limited stock:"]),
    "premium": ("✨", ["Crafted with care:", "Introducing"]),
    "playful": ("😍", ["Guess what just landed?", "Treat yourself to"]),
}

CTA = {
    "instagram": "Tap the link in bio or send us a DM to order.",
    "tiktok": "Comment ORDER or tap the link in bio!",
    "whatsapp": "Reply to this message to place your order.",
    "facebook": "Send us a message or visit our shop page to order.",
    "direct": "Get in touch to place your order.",
}

CHANNEL_TAGS = {
    "instagram": ["#InstaShop", "#ShopSmall"],
    "tiktok": ["#fyp", "#SmallBusinessTok"],
    "whatsapp": [],
    "facebook": ["#ShopLocal"],
    "direct": [],
}

TAG_LIMIT = {"instagram": 12, "tiktok": 8, "whatsapp": 3, "facebook": 6, "direct": 5}


def _tag(text):
    return "#" + re.sub(r"[^A-Za-z0-9]", "", text.title())


def _short(text, limit=140):
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= limit:
        return text
    return text[:limit].rsplit(" ", 1)[0] + "…"


def build_hashtags(product, business, channel):
    tags = [_tag(business.name), _tag(product.name)]
    tags += [_tag(word) for word in re.findall(r"[A-Za-z]{4,}", product.name)]
    if product.category_id:
        tags.append(_tag(product.category.name))
    if business.city:
        tags.append(_tag(business.city))
    tags += CHANNEL_TAGS.get(channel, [])
    tags.append("#SupportLocal")
    seen, unique = set(), []
    for tag in tags:
        if len(tag) > 1 and tag.lower() not in seen:
            seen.add(tag.lower())
            unique.append(tag)
    return " ".join(unique[: TAG_LIMIT.get(channel, 6)])


def _promo(tone, product, business):
    if tone == "urgent":
        if product.stock:
            return f"Only {product.stock} left in stock. Order today before it is gone!"
        return "Pre-order now and be first in line when stock lands."
    if tone == "premium":
        return f"Quality you can feel. Available now at {business.name}."
    if tone == "playful":
        return f"Your cart called. It says {product.name} is waiting for you! 🛒"
    return f"Order today and enjoy friendly service from {business.name}."


def template_copy(product, business, channel, tone="friendly"):
    emoji, hooks = HOOKS.get(tone, HOOKS["friendly"])
    hook = random.choice(hooks)
    price = f"KES {product.price:,.0f}"
    desc = _short(product.description) or f"Quality {product.name.lower()} from {business.name}."
    cta = CTA.get(channel, CTA["direct"])
    location = f" in {business.city}" if business.city else ""

    if channel == "tiktok":
        caption = f"{emoji} {hook} {product.name}! {price} only.\n{cta}"
    elif channel == "whatsapp":
        caption = f"{emoji} *{product.name}* – {price}\n{desc}\n\n{cta}\n— {business.name}"
    elif channel == "facebook":
        caption = (
            f"{emoji} {hook} {product.name}\n\n{desc}\n\nPrice: {price}\n"
            f"Visit {business.name}{location}. {cta}"
        )
    else:
        caption = f"{emoji} {hook} {product.name}\n\n{desc}\n\n{price} · {business.name}\n{cta}"

    return {
        "caption": caption,
        "hashtags": build_hashtags(product, business, channel),
        "promo_text": _promo(tone, product, business),
    }


def claude_copy(product, business, channel, tone):
    prompt = (
        "Write social media ad copy for a small Kenyan business. Respond with ONLY a JSON object "
        'with the keys "caption", "hashtags" (one string, space separated) and "promo_text".\n'
        f"Business: {business.name}, {business.city}. Tagline: {business.tagline}\n"
        f"Product: {product.name}. Price: KES {product.price:,.0f}. "
        f"Description: {_short(product.description, 400)}\n"
        f"Channel: {channel}. Tone: {tone}. Keep the caption natural for that channel, include a "
        "clear call to action, and use at most 10 hashtags."
    )
    response = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": settings.ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": settings.ANTHROPIC_MODEL,
            "max_tokens": 800,
            "messages": [{"role": "user", "content": prompt}],
        },
        timeout=25,
    )
    response.raise_for_status()
    blocks = response.json().get("content", [])
    text = "".join(block.get("text", "") for block in blocks if block.get("type") == "text")
    match = re.search(r"\{.*\}", text, re.DOTALL)
    data = json.loads(match.group(0))
    hashtags = data["hashtags"]
    if isinstance(hashtags, list):
        hashtags = " ".join(hashtags)
    return {
        "caption": str(data["caption"]).strip(),
        "hashtags": str(hashtags).strip()[:500],
        "promo_text": str(data.get("promo_text", "")).strip(),
    }


def generate(product, business, channel, tone, use_ai=True):
    if use_ai and settings.ANTHROPIC_API_KEY:
        try:
            return claude_copy(product, business, channel, tone), "ai", ""
        except Exception:
            data = template_copy(product, business, channel, tone)
            return data, "template", "Claude was unavailable, so the built-in generator was used."
    return template_copy(product, business, channel, tone), "template", ""
