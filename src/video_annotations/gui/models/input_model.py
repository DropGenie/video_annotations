import csv
import secrets
import uuid
from datetime import datetime
from dataclasses import dataclass, field
from collections import defaultdict

COLOR_MAP = {
    "A": "#FF9AA2",  # Vibrant Pastel Pink
    "B": "#FFB7B2",  # Vibrant Pastel Peach
    "C": "#FDFFB6",  # Vibrant Pastel Yellow
    "D": "#CAFFBF",  # Vibrant Pastel Mint Green
    "E": "#9BF6FF",  # Vibrant Pastel Cyan / Aqua
    "F": "#A0C4FF",  # Vibrant Pastel Sky Blue
    "G": "#BDB2FF",  # Vibrant Pastel Lavender
    "H": "#FFC6FF",  # Vibrant Pastel Orchid / Magenta
}


@dataclass
class Issue:
    id: str
    run_id: str
    chip_id: str
    family: str
    droplet_id: str
    high_level_operation: str
    droplet_type: str
    issue_type: str
    parent_id: str
    children_issues: list
    is_root: bool
    caused_by_mismatch: bool
    notes: str
    color: str
    step: int

    @classmethod
    def generate(
        cls,
        family,
        droplet_id,
        high_level_operation,
        droplet_type,
        issue_type,
        parent_id,
        is_root,
        caused_by_mismatch,
        notes,
        step,
        run_id,
        chip_id,
    ):
        return cls(
            id=str(uuid.uuid4()),
            droplet_id=droplet_id,
            family=family,
            high_level_operation=high_level_operation,
            droplet_type=droplet_type,
            issue_type=issue_type,
            parent_id=parent_id,
            is_root=is_root,
            caused_by_mismatch=caused_by_mismatch,
            notes=notes,
            color=COLOR_MAP[family],
            children_issues=[],
            step=step,
            run_id=run_id,
            chip_id=chip_id,
        )

    def get_dict(self):
        data = {
            "id": self.id,
            "droplet_id": self.droplet_id,
            "family": self.family,
            "high_level_operation": self.high_level_operation,
            "droplet_type": self.droplet_type,
            "issue_type": self.issue_type,
            "parent_id": self.parent_id,
            "is_root": self.is_root,
            "caused_by_mismatch": self.caused_by_mismatch,
            "notes": self.notes,
            "step": self.step,
            "run_id": self.run_id,
            "chip_id": self.chip_id,
        }
        keyOrder = [
            "id",
            "parent_id",
            "issue_type",
            "droplet_id",
            "family",
            "droplet_type",
            "is_root",
            "notes",
            "step",
            "high_level_operation",
            "caused_by_mismatch",
            "run_id",
            "chip_id",
        ]
        return data, keyOrder
