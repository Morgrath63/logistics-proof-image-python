import base64
from pathlib import Path

from src.shipment_proof import (
    LocalProofStore,
    ProofDecision,
    ProofRequest,
    ShipmentEvent,
    ShipmentStatus,
    generate_proof,
)


class NeverCalledImageClient:
    def create(self, *, prompt: str) -> str:
        raise AssertionError("exception events must not request an image")


def test_exception_event_is_rejected_without_storing_proof(tmp_path: Path) -> None:
    request = ProofRequest(
        event=ShipmentEvent(
            shipment_id="SHP-1002",
            status=ShipmentStatus.EXCEPTION,
            recipient="Mina Chen",
            location="18 Harbor Road loading bay",
            note="Parcel damaged in transit",
        )
    )

    result = generate_proof(
        request,
        NeverCalledImageClient(),
        LocalProofStore(tmp_path),
    )

    assert result.decision is ProofDecision.REJECTED
    assert result.path is None
    assert list(tmp_path.rglob("*")) == []


def test_delivered_event_stores_the_generated_bytes(tmp_path: Path) -> None:
    class FakeImageClient:
        def create(self, *, prompt: str) -> str:
            assert "SHP-1003" in prompt
            return base64.b64encode(b"png-bytes").decode("ascii")

    request = ProofRequest(
        event=ShipmentEvent(
            shipment_id="SHP-1003",
            status=ShipmentStatus.DELIVERED,
            recipient="Mina Chen",
            location="18 Harbor Road loading bay",
            note="Package handed to recipient",
        )
    )

    result = generate_proof(request, FakeImageClient(), LocalProofStore(tmp_path))

    assert result.decision is ProofDecision.APPROVED
    assert result.path == tmp_path / "SHP-1003" / "proof.png"
    assert result.path.read_bytes() == b"png-bytes"
