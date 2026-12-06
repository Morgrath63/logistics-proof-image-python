"""Typed shipment events and the proof-of-delivery image decision."""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Protocol

from openai import OpenAI
from pydantic import BaseModel, Field


class ShipmentStatus(str, Enum):
    DELIVERED = "delivered"
    EXCEPTION = "exception"


class ProofDecision(str, Enum):
    APPROVED = "approved"
    REJECTED = "rejected"


class ShipmentEvent(BaseModel):
    shipment_id: str = Field(min_length=1)
    status: ShipmentStatus
    recipient: str = Field(min_length=1)
    location: str = Field(min_length=1)
    note: str = Field(min_length=1)


class ProofRequest(BaseModel):
    event: ShipmentEvent
    visual_detail: str = "delivery handoff at the stated location"


@dataclass(frozen=True)
class StoredProof:
    decision: ProofDecision
    path: Path | None


class ImageClient(Protocol):
    def create(self, *, prompt: str) -> str:
        """Return the generated image as base64 data."""


class InfraiImageClient:
    def __init__(self, api_key: str) -> None:
        self._client = OpenAI(
            base_url="https://api.infrai.cc/v1",
            api_key=api_key,
        )

    def create(self, *, prompt: str) -> str:
        result = self._client.images.generate(
            model="auto",
            prompt=prompt,
            size="1024x1024",
        )
        image = result.data[0]
        if not image.b64_json:
            raise ValueError("image response did not contain image data")
        return image.b64_json


class LocalProofStore:
    def __init__(self, root: Path) -> None:
        self._root = root

    def save(self, shipment_id: str, encoded_image: str) -> Path:
        destination = self._root / shipment_id / "proof.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(base64.b64decode(encoded_image))
        return destination


def proof_prompt(request: ProofRequest) -> str:
    event = request.event
    return (
        f"Logistics proof-of-delivery image for shipment {event.shipment_id}. "
        f"Recipient: {event.recipient}. Location: {event.location}. "
        f"Note: {event.note}. Show {request.visual_detail}."
    )


def generate_proof(
    request: ProofRequest,
    image_client: ImageClient,
    store: LocalProofStore,
) -> StoredProof:
    if request.event.status is not ShipmentStatus.DELIVERED:
        return StoredProof(decision=ProofDecision.REJECTED, path=None)
    encoded = image_client.create(prompt=proof_prompt(request))
    path = store.save(request.event.shipment_id, encoded)
    return StoredProof(decision=ProofDecision.APPROVED, path=path)


def production_service(root: Path) -> tuple[InfraiImageClient, LocalProofStore]:
    key = os.environ["INFRAI_API_KEY"]
    return InfraiImageClient(key), LocalProofStore(root)
