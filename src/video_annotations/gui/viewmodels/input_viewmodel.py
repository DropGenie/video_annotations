from typing import Callable, Optional
from PySide6 import QtCore

from video_annotations.utils.supabase_tools import SupabaseDataManager


class InputViewModel(QtCore.QObject):
    on_issue_combo_downloaded = QtCore.Signal(dict)

    def __init__(self):
        super().__init__()
        self.sdm = SupabaseDataManager()

    def get_all_issues(self):
        data = self.sdm.download_drop_down_data()
        self.on_issue_combo_downloaded.emit(data)
        return data

    def append_issue(self, issue, frameTitle):
        data = {
            "issue": issue,
            "frame-title": frameTitle,
        }
        self.sdm.append_movement_issue(data)
        self.get_all_issues()
