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
        data = self.client.auth.sign_in_with_password(
            {"email": "dropgenienelumbo@gmail.com", "password": "lilypad08"}
        )
        self.client.postgrest.auth(data.session.access_token)

        self.bucketName = "saved-frames"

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
