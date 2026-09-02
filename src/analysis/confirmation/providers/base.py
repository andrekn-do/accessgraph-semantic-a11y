from __future__ import annotations

from typing import Protocol

from ..models import ConfirmationPrompt, ConfirmationProviderResponse


class ConfirmationClient(Protocol):
  provider: str
  model: str

  def confirm(self, prompt: ConfirmationPrompt) -> ConfirmationProviderResponse:
    ...
