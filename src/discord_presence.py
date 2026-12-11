from __future__ import annotations

from pypresence import Presence

from game_state_reader import star_bar
from i18n import tr


DEFAULT_DISCORD_IMAGE_URL = (
    "https://cdn.discordapp.com/app-icons/1580394665830776874/"
    "b41eb02dfb374badb2262f51ffe0a9a9.png?size=256"
)
GOOGLE_DRIVE_IMAGE_URL = (
    "https://lh3.google.com/u/0/d/1WZumH5LmwKPVM6KesgcU6P1Tw2g25cZM="
    "w1407-h720-iv1?auditContext=prefetch"
)
DISCORD_CDN_IMAGE_URL = (
    "https://media.discordapp.net/attachments/1580387106369573005/"
    "1580387122702192720/Grand_Theft_Auto_VI_symbol_logo.png?"
    "ex=6b1b49b4&is=6b19f834&hm=9a70b727fe5eb8758dffac7d712f09f5d0ff1089f6f2d3bb3e9ddaa92f38c09b&"
    "format=webp&quality=lossless&width=512&height=388"
)
GITHUB_DISCORD_IMAGE_URL = (
    "https://raw.githubusercontent.com/adetdmn/VI-Rich-Presence/main/"
    "CodigoSource/assets/gta6_app_icon.png"
)
DEFAULT_GITHUB_URL = "https://github.com/adetdmn/VI-Rich-Presence/releases/latest"


def compact_money(balance: int) -> str:
    amount = int(balance)
    sign = "-" if amount < 0 else ""
    amount = abs(amount)
    if amount < 1_000:
        return f"${sign}{amount:,}"
    if amount < 999_500:
        return f"${sign}{(amount + 500) // 1_000}k"
    if amount < 1_000_000:
        return f"${sign}1M"
    tenths = (amount + 50_000) // 100_000
    millions, decimal = divmod(tenths, 10)
    suffix = f"{millions}.{decimal}" if decimal else str(millions)
    return f"${sign}{suffix}M"


class DiscordPresenceClient:
    def __init__(self, client_id: str) -> None:
        self.client_id = str(client_id).strip()
        self.rpc: Presence | None = None
        self.last_image_error: str | None = None

    @property
    def configured(self) -> bool:
        return bool(self.client_id)

    @property
    def connected(self) -> bool:
        return self.rpc is not None

    def connect(self) -> None:
        if not self.configured:
            raise RuntimeError("Falta el client_id en config.example.json")
        if self.rpc is None:
            client = Presence(self.client_id)
            client.connect()
            self.rpc = client

    def update(
        self,
        version: str,
        config: dict,
        console_profile: str = "",
        wanted_level: int | None = None,
        session_started_at: int | None = None,
        character_state: str = "",
        performance_text: str = "",
        character_name: str | None = None,
        bank_balance: int | None = None,
    ) -> bool:
        image_url = str(config.get("discord_image_url", "")).strip()
        self.connect()
        if self.rpc is None:
            return True

        # Discord renders two custom text rows below the application name.
        # Put activity/performance on the first row and character, bank, and
        # wanted stars on the second; the session clock stays Discord-native.
        details_parts = [character_state.strip() or "Jugando"]
        if performance_text.strip():
            details_parts.append(performance_text.strip())
        details = " · ".join(details_parts)[:128]

        payload = {
            "name": str(config.get("presence_name", "Grand Theft Auto VI")).strip(),
            "details": details,
            "buttons": [{
                "label": "Download on GitHub",
                "url": str(config.get("github_releases_url") or DEFAULT_GITHUB_URL).strip(),
            }],
        }
        state_parts = [
            str(character_name or tr(config.get("language"), "unknown_character")).strip()
        ]
        if bank_balance is not None:
            state_parts.append(compact_money(bank_balance))
        if wanted_level is not None:
            state_parts.append(star_bar(wanted_level))
        if state_parts:
            payload["state"] = " · ".join(state_parts)
        if session_started_at:
            payload["start"] = int(session_started_at)
        asset_key = str(config.get("discord_asset_key", "")).strip()
        asset_text = str(config.get("discord_asset_text", "Grand Theft Auto VI")).strip()
        version_text = f"VODKA {version}"
        if console_profile:
            version_text = f"{version_text} · {console_profile}"
        asset_text = f"{asset_text} · {version_text}"
        image_candidates = [
            DEFAULT_DISCORD_IMAGE_URL,
            image_url,
            GOOGLE_DRIVE_IMAGE_URL,
            DISCORD_CDN_IMAGE_URL,
            asset_key,
            GITHUB_DISCORD_IMAGE_URL,
        ]
        seen_images = set()
        self.last_image_error = None
        for candidate in image_candidates:
            candidate = candidate.strip()
            if not candidate or candidate in seen_images or len(candidate) > 313:
                continue
            seen_images.add(candidate)
            image_payload = dict(payload)
            image_payload["large_image"] = candidate
            image_payload["large_text"] = asset_text
            try:
                self.rpc.update(**image_payload)
                return True
            except Exception as image_error:
                self.last_image_error = f"{type(image_error).__name__}: {image_error}"

        try:
            self.rpc.update(**payload)
            return False
        except Exception as fallback_error:
            if self.last_image_error:
                raise fallback_error from RuntimeError(self.last_image_error)
            raise

    def clear(self) -> None:
        if self.rpc is not None:
            try:
                self.rpc.clear()
            finally:
                self.close()

    def close(self) -> None:
        if self.rpc is not None:
            rpc, self.rpc = self.rpc, None
            try:
                rpc.close()
            except Exception:
                pass
