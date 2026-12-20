"""Implementacoes da interface de varredura antimalware (ADR-023 e ADR-021)."""

from files_api.infrastructure.scanning.simulated_malware_scanner import (
    SimulatedMalwareScanner,
    SimulatedScanResult,
)
from files_api.infrastructure.scanning.unconfigured_malware_scanner import (
    UnconfiguredMalwareScanner,
)

__all__ = ["SimulatedMalwareScanner", "SimulatedScanResult", "UnconfiguredMalwareScanner"]
