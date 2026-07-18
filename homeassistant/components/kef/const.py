"""Constants for the KEF integration."""

DOMAIN = "kef"

# Per-model source mappings: friendly name → raw protocol token.
# pykefcontrol tokens: wifi, bluetooth, tv, optic, coaxial, analog, usb
MODEL_SOURCES: dict[str, dict[str, str]] = {
    "XIO": {
        "Wifi": "wifi",
        "Bluetooth": "bluetooth",
        "TV": "tv",
        "Optical": "optic",
    },
    "LS50WII": {
        "Wifi": "wifi",
        "Bluetooth": "bluetooth",
        "TV": "tv",
        "Optical": "optic",
        "Coaxial": "coaxial",
        "Analog": "analog",
    },
    "LSXII": {
        "Wifi": "wifi",
        "Bluetooth": "bluetooth",
        "TV": "tv",
        "Optical": "optic",
        "Analog": "analog",
        "USB": "usb",
    },
    "LSXIILT": {
        "Wifi": "wifi",
        "Bluetooth": "bluetooth",
        "TV": "tv",
        "Optical": "optic",
        "USB": "usb",
    },
    "LS60": {
        "Wifi": "wifi",
        "Bluetooth": "bluetooth",
        "TV": "tv",
        "Optical": "optic",
        "Coaxial": "coaxial",
        "Analog": "analog",
    },
}

# Fallback for unknown models
DEFAULT_SOURCES: dict[str, str] = {
    "Wifi": "wifi",
    "Bluetooth": "bluetooth",
    "TV": "tv",
    "Optical": "optic",
    "Coaxial": "coaxial",
    "Analog": "analog",
    "USB": "usb",
}

# Model aliases used by pykefcontrol
MODEL_ALIASES: dict[str, str] = {
    "LS50W2": "LS50WII",
    "LSX2": "LSXII",
    "LSX2LT": "LSXIILT",
}

SOUND_MODES = ["default", "night", "movie", "music", "game"]
