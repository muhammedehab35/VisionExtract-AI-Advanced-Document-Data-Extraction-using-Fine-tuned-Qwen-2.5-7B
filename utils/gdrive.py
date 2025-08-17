# pyright: reportUnknownVariableType=false, reportUnknownMemberType=false
# TODO(ayman): look into googleapiclient's type hints for better type checking  # noqa: E501, FIX002, TD003

import logging
import os
from io import BytesIO

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload

from utils.io import load_service_account

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


def upload_to_gdrive(
    content: str,
    file_name: str,
    folder_id: str | None = None,
) -> str | None:
    logger.info("Attempting to upload %s to Google Drive", file_name)

    # Use broader scope for full drive access
    scopes = ["https://www.googleapis.com/auth/drive"]

    service_account_info = load_service_account()
    logger.info("Service account email: %s", service_account_info.client_email)
    credentials = service_account.Credentials.from_service_account_info(
        service_account_info.model_dump(), scopes=scopes
    )

    service = build("drive", "v3", credentials=credentials)  # pyright: ignore[reportUnknownVariableType]

    folder_id = os.environ["GDRIVE_FOLDER_ID"]

    logger.info("Using folder ID: %s", folder_id)

    # Set folder permissions to be accessible to anyone with the link
    folder_permission = {"type": "anyone", "role": "reader"}
    service.permissions().create(
        fileId=folder_id,
        body=folder_permission,
        fields="id",
    ).execute()
    logger.info("Set folder permissions for folder ID: %s", folder_id)

    file_metadata = {"name": file_name, "parents": [folder_id] if folder_id else []}

    # Create a BytesIO object from the content
    fh = BytesIO(content.encode("utf-8"))
    media = MediaIoBaseUpload(fh, mimetype="text/plain", resumable=True)

    # Create the file
    file = (
        service.files()
        .create(
            body=file_metadata,
            media_body=media,
            fields="id, webViewLink",
            supportsAllDrives=True,
        )
        .execute()
    )

    # Set the file to be accessible to anyone with the link
    permission = {"type": "anyone", "role": "reader"}
    service.permissions().create(
        fileId=file.get("id"), body=permission, fields="id"
    ).execute()

    logger.info("Successfully uploaded %s to Google Drive", file_name)
    logger.info("File ID: %s", file.get("id"))  # pyright: ignore[reportUnknownArgumentType]
    logger.info("Web View Link: %s", file.get("webViewLink"))  # pyright: ignore[reportUnknownArgumentType]

    return file.get("id")
