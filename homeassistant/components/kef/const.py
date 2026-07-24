"""Constants for the KEF integration."""

DOMAIN = "kef"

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

DEFAULT_SOURCES: dict[str, str] = {
    "Wifi": "wifi",
    "Bluetooth": "bluetooth",
    "TV": "tv",
    "Optical": "optic",
    "Coaxial": "coaxial",
    "Analog": "analog",
    "USB": "usb",
}

MODEL_ALIASES: dict[str, str] = {
    "LS50W2": "LS50WII",
    "LSX2": "LSXII",
    "LSX2LT": "LSXIILT",
}

SOUND_MODES = ["default", "night", "movie", "music", "game"]
