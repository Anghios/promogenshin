"""Modelos de datos del dominio."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class Reward:
    """Una recompensa concreta de un código (p. ej. 20x Primogem)."""

    item: str
    qty: int

    def __str__(self) -> str:
        return f"{self.qty}x {self.item}"


@dataclass
class Code:
    """Un código promocional de Genshin Impact.

    `code` es el principal; `variants` son códigos alternativos equivalentes
    que algunas fuentes publican para distintas plataformas/regiones.
    """

    code: str
    rewards: list[Reward] = field(default_factory=list)
    variants: list[str] = field(default_factory=list)
    expires: datetime | None = None
    added: datetime | None = None
    region_locked: str | None = None
    source_id: int | None = None

    # URL oficial de redención con el código ya rellenado.
    REDEEM_BASE = "https://genshin.hoyoverse.com/en/gift?code="

    @property
    def redeem_url(self) -> str:
        return f"{self.REDEEM_BASE}{self.code}"

    @property
    def is_expired(self) -> bool:
        if self.expires is None:
            return False
        # Comparamos en UTC; `expires` se guarda tz-aware.
        from datetime import timezone

        return self.expires < datetime.now(timezone.utc)

    @property
    def rewards_summary(self) -> str:
        if not self.rewards:
            return "Recompensa desconocida"
        return ", ".join(str(r) for r in self.rewards)

    def __str__(self) -> str:
        return f"{self.code} ({self.rewards_summary})"
