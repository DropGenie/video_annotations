from typing import Callable, Optional
from PySide6 import QtCore

from video_annotations.utils.supabase_tools import SupabaseDataManager


class InputViewModel(QtCore.QObject):
    on_issue_combo_downloaded = QtCore.Signal(dict)
    on_get_issue_ids = QtCore.Signal(list)

    def __init__(self):
        super().__init__()
        self.sdm = SupabaseDataManager()
        self.issues = []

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
        self.issues.append(issue)

    def get_all_issues_id(self):
        issueIds = []
        for issue in self.issues:
            issueIds.append(issue.id)

        self.on_get_issue_ids.emit(issueIds)

        return issueIds
