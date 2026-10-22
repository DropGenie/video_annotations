# 3rd party imports
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client, Client
import os
import postgrest
from tqdm import tqdm
from collections import defaultdict

cacheDir = "cache"


class SupabaseDataManager:
    def __init__(self, testing: bool = False, readOnly: bool = False):
        self.testing = testing
        self.readOnly = readOnly
        load_dotenv()
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_KEY")
        self.client = create_client(url, key)

        self._authenticate()
        self.bucketName = "saved-frames"

    def _authenticate(self):
        """Authenticates or refreshes the existing session safely."""
        try:
            # Try to get the current session if it exists locally
            session = self.client.auth.get_session()
            if session and session.access_token:
                # Attempt to refresh the session to ensure validity
                res = self.client.auth.refresh_session()
                if res.session:
                    self.client.postgrest.auth(res.session.access_token)
                    return
        except Exception:
            pass  # Fall back to fresh sign-in if refresh fails or no session exists

        # Fallback: Sign in with password if no valid session/refresh token is available
        data = self.client.auth.sign_in_with_password(
            {"email": "dropgenienelumbo@gmail.com", "password": "lilypad08"}
        )
        if data.session:
            self.client.postgrest.auth(data.session.access_token)

    def sign_out(self):
        self.client.auth.sign_out()

    def upload_data(self, dataDictList, tableName):
        dataDictListSend = []
        for data in tqdm(dataDictList, desc="sending to cloud"):
            # Remove any key-value pairs where the value is None
            cleaned_data = {k: v for k, v in data.items() if v != ""}
            dataDictListSend.append(cleaned_data)

        try:
            response = self.client.table(tableName).insert(dataDictListSend).execute()
        except Exception as er:
            print("failed to send to the cloud")
            print(er)

    def download_drop_down_data(self):
        # Fetch the data
        response = self.client.table("movement-issues-drop-downs").select("*").execute()
        groupedIssues = defaultdict(list)
        for entry in response.data:
            title = entry["frame-title"]
            issue = entry["issue"]
            groupedIssues[title].append(issue)

        # Convert back to a regular dict (optional)
        dataDict = dict(groupedIssues)

        return dataDict

    def append_movement_issue(self, data):
        try:
            data = (
                self.client.table("movement-issues-drop-downs").insert([data]).execute()
            )
        except Exception as er:
            print("failed to send to the cloud")
            print(er)
