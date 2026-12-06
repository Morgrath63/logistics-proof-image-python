"""Run the successful delivered-shipment path."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.shipment_proof import (
    ProofRequest,
    ShipmentEvent,
    ShipmentStatus,
    generate_proof,
    production_service,
)


def main() -> None:
    client, store = production_service(Path("artifacts"))
    request = ProofRequest(
        event=ShipmentEvent(
            shipment_id="SHP-1001",
            status=ShipmentStatus.DELIVERED,
            recipient="Mina Chen",
            location="18 Harbor Road loading bay",
            note="Package handed to recipient",
        )
    )
    result = generate_proof(request, client, store)
    print(f"{result.decision.value}: {result.path}")


if __name__ == "__main__":
    main()
