from typing import Callable, Optional
from PySide6 import QtCore

from video_annotations.utils.supabase_tools import SupabaseDataManager
from video_annotations.gui.models.input_model import Issue


class InputViewModel(QtCore.QObject):
    on_issue_combo_downloaded = QtCore.Signal(dict)
    on_get_issue_ids = QtCore.Signal(list)
    on_issue_deleted_from_vm = QtCore.Signal(str)
    on_all_issues_deleted_from_vm = QtCore.Signal()

    def __init__(self):
        super().__init__()
        self.sdm = SupabaseDataManager()
        self.issues: dict[str, Issue] = {}

    def get_all_issues_options(self):
        data = self.sdm.download_drop_down_data()
        self.on_issue_combo_downloaded.emit(data)
        return data

    def append_issue_option(self, issue, frameTitle):
        data = {
            "issue": issue,
            "frame-title": frameTitle,
        }
        self.sdm.append_movement_issue(data)
        self.get_all_issues_options()

    def append_issue(self, issue):
        self.issues[issue.id] = issue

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
                _recursive_delete(child.get_dict())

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
