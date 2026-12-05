"""Lightweight, extensible trajectory-auditor infrastructure."""
from .trajectory_io import load_trajectory, normalize_trajectory, register_adapter, list_adapters
from .chunker import chunk_trajectory
from .candidate_scanner import scan_candidates, load_candidate_rules
from .evidence_extractor import extract_evidence
from .report_validator import validate_report
__all__ = ["load_trajectory", "normalize_trajectory", "register_adapter", "list_adapters",
           "chunk_trajectory", "scan_candidates", "load_candidate_rules",
           "extract_evidence", "validate_report"]
