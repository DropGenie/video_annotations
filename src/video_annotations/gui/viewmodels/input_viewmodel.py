from os import pardir
from typing import Callable, Optional
from PySide6 import QtCore

from video_annotations.utils.supabase_tools import SupabaseDataManager
from video_annotations.gui.models.input_model import Issue


class InputViewModel(QtCore.QObject):
    on_issue_combo_downloaded = QtCore.Signal(dict)
    on_get_issue_ids = QtCore.Signal(list)
    on_issue_deleted_from_vm = QtCore.Signal(str)
    on_all_issues_deleted_from_vm = QtCore.Signal()
    on_hard_failures_generated = QtCore.Signal(list)

    def __init__(self):
        super().__init__()
        self.issues: dict[str, Issue] = {}
        self.rootIssues: list[Issue] = []  # ordered left -> right

    def get_all_issues_options(self):
        sdm = SupabaseDataManager()
        data = sdm.download_drop_down_data()
        self.on_issue_combo_downloaded.emit(data)
        return data

    def append_issue_option(self, issue, frameTitle):
        sdm = SupabaseDataManager()
        data = {
            "issue": issue,
            "frame-title": frameTitle,
        }
        sdm.append_movement_issue(data)
        self.get_all_issues_options()

    def append_issue(self, issue):
        self.issues[issue.id] = issue
        if issue.is_root:
            self.rootIssues.append(issue)

    def get_all_issues_id(self):
        issueIds = []
        for id, issue in self.issues.items():
            issueIds.append(issue.id)

        self.on_get_issue_ids.emit(issueIds)

        return issueIds

    def append_children(self, parentIssue, childIssue):
        self.issues[parentIssue.id].children_issues.append(childIssue)

    def delete_issue(self, issueDictData):
        # 1. Define a helper function to handle the recursion internally
        def _recursive_delete(data):
            issueID = data["id"]

            # Guard clause: check if the issue actually exists to prevent KeyError
            if issueID not in self.issues:
                return

            issue = self.issues[issueID]

            # Create a list copy of children to safely iterate without mutation issues
            children = list(issue.children_issues)

            # Recursively delete all children first
            for child in children:
                childData, _ = child.get_dict()
                _recursive_delete(childData)

            # Finally, delete the target issue itself
            print(f"DELETING VM ->{issueID}")
            self.on_issue_deleted_from_vm.emit(issueID)
            del self.issues[issueID]

        # 2. Trigger the recursion starting from the root item
        _recursive_delete(issueDictData)

        # 3. 🚀 THIS CODE ONLY RUNS ONCE when the entire recursive tree is completely finished!
        print("Entire issue tree deletion completed!")
        self.get_all_issues_id()
        self.on_all_issues_deleted_from_vm.emit()

    def generate_hard_failure_data(self):
        def _recursive_visit(data, locations, hardFailures, rootIssue):
            issueID = data["id"]

            # Guard clause: check if the issue actually exists to prevent KeyError
            if issueID not in self.issues:
                return

            issue = self.issues[issueID]

            # Create a list copy of children to safely iterate without mutation issues
            children = list(issue.children_issues)

            # Recursively delete all children first
            for child in children:
                childData, _ = child.get_dict()
                _recursive_visit(childData, locations, hardFailures, rootIssue)

            # Finally, get the location
            if data["droplet_id"] not in locations:
                locations.append(data["droplet_id"])

            if data["droplet_id"] not in hardFailures:
                if data["high_level_operation"] in [
                    "row-1-2-3-formed",
                    "row-4-5-6-formed",
                    "offloaded",
                ]:
                    hardFailureData = {
                        "run_id": data["run_id"],
                        "chip_id": data["chip_id"],
                        "droplet_id": data["droplet_id"],
                        "is_hard_failure": True,
                        "root_issue_id": rootIssue.id,
                        "issue_type": rootIssue.issue_type,
                    }
                    hardFailures.append(hardFailureData)

        hardFailures = []
        locations = []
        for rootIssue in self.rootIssues:
            rootData, _ = rootIssue.get_dict()
            _recursive_visit(rootData, locations, hardFailures, rootIssue)

        # order by droplet-id
        hardFailures.sort(key=lambda x: x["droplet_id"])

        self.on_hard_failures_generated.emit(hardFailures)

        return hardFailures
