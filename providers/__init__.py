from providers.epic import EpicProvider
from providers.steam import SteamProvider

PROVIDERS = {
    "steam": SteamProvider(),
    "epic": EpicProvider(),
}

__all__ = ["PROVIDERS", "SteamProvider", "EpicProvider"]
