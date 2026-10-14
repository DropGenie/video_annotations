import csv
import secrets
import uuid
from datetime import datetime
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class Issue:
    id: str
    droplet_id: str
    high_level_operation: str
    droplet_type: str
    issue_type: str
    parent_id: str
    is_root: bool
    caused_by_mismatch: bool
    notes: str

    @classmethod
    def generate(
        cls,
        droplet_id,
        high_level_operation,
        droplet_type,
        issue_type,
        parent_id,
        is_root,
        caused_by_mismatch,
        notes,
    ):
        return cls(
            id=f"{droplet_id}-{str(secrets.token_hex(4))}",
            droplet_id=droplet_id,
            high_level_operation=high_level_operation,
            droplet_type=droplet_type,
            issue_type=issue_type,
            parent_id=parent_id,
            is_root=is_root,
            caused_by_mismatch=caused_by_mismatch,
            notes=notes,
        )

    def get_dict(self):
        return {
            "id": self.id,
            "droplet_id": self.droplet_id,
            "high_level_operation": self.high_level_operation,
            "droplet_type": self.droplet_type,
            "issue_type": self.issue_type,
            "parent_id": self.parent_id,
            "is_root": self.is_root,
            "caused_by_mismatch": self.caused_by_mismatch,
            "notes": self.notes,
        }
