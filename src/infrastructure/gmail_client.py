from googleapiclient.discovery import build 
from googleapiclient.discovery import  Resource
from authorization.google_auth import GoogleAuth

class GmailClientProvider:
    @staticmethod
    def get_client(user_id: str) -> Resource:
        creds = GoogleAuth().get_google_credentials(user_id)
        return build("gmail", "v1", credentials=creds)
