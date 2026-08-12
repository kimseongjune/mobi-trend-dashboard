"""
Google Drive 업로드 모듈 (서비스 계정 + 공유 드라이브 방식)
"""

import os
from dotenv import load_dotenv
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/drive"]
SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE")
FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID")


def get_drive_service():
    """서비스 계정 인증 후 Drive API 클라이언트를 반환한다."""
    credentials = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_FILE, scopes=SCOPES
    )
    return build("drive", "v3", credentials=credentials)


def find_file_id_by_name(service, filename: str, folder_id: str) -> str | None:
    """같은 이름의 파일이 폴더에 이미 있으면 그 파일 ID를 반환한다 (덮어쓰기용)."""
    query = f"name = '{filename}' and '{folder_id}' in parents and trashed = false"
    results = service.files().list(
        q=query,
        fields="files(id, name)",
        supportsAllDrives=True,
        includeItemsFromAllDrives=True,
    ).execute()
    files = results.get("files", [])
    return files[0]["id"] if files else None


def upload_file(local_path: str, drive_filename: str = None) -> str:
    """
    로컬 파일을 지정된 공유 드라이브 폴더에 업로드한다.
    같은 이름의 파일이 이미 있으면 새 버전으로 덮어쓴다 (업데이트).
    반환값: 업로드된 파일의 Google Drive ID
    """
    if not SERVICE_ACCOUNT_FILE or not FOLDER_ID:
        raise ValueError("GOOGLE_SERVICE_ACCOUNT_FILE 또는 GOOGLE_DRIVE_FOLDER_ID가 .env에 설정되지 않았습니다.")

    service = get_drive_service()
    filename = drive_filename or os.path.basename(local_path)

    media = MediaFileUpload(local_path, resumable=True)
    existing_file_id = find_file_id_by_name(service, filename, FOLDER_ID)

    if existing_file_id:
        # 기존 파일 업데이트 (덮어쓰기)
        file = service.files().update(
            fileId=existing_file_id,
            media_body=media,
            supportsAllDrives=True,
        ).execute()
        print(f"[Drive 업데이트] {filename} (파일 ID: {file['id']})")
    else:
        # 신규 업로드
        file_metadata = {"name": filename, "parents": [FOLDER_ID]}
        file = service.files().create(
            body=file_metadata,
            media_body=media,
            supportsAllDrives=True,
            fields="id",
        ).execute()
        print(f"[Drive 신규 업로드] {filename} (파일 ID: {file['id']})")

    return file["id"]


if __name__ == "__main__":
    # 단독 테스트용: data 폴더에 테스트 파일을 만들어서 업로드해본다
    test_path = "data/_upload_test.txt"
    os.makedirs("data", exist_ok=True)
    with open(test_path, "w", encoding="utf-8") as f:
        f.write("구글 드라이브 업로드 테스트입니다.")

    upload_file(test_path)