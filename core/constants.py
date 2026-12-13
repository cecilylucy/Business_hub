CHANNEL_CHOICES = [
    ("instagram", "Instagram"),
    ("tiktok", "TikTok"),
    ("whatsapp", "WhatsApp"),
    ("facebook", "Facebook"),
    ("direct", "Direct / Other"),
]

CHANNEL_KEYS = [key for key, _ in CHANNEL_CHOICES]
DEFAULT_CHANNEL = "direct"
