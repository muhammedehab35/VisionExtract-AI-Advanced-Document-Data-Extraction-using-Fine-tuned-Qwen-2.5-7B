import logging
import os
from datetime import UTC, datetime
from pathlib import Path

from .gdrive import upload_to_gdrive

log_file: str = ""


# Configure logging
log_dir = "logs"
Path(log_dir).mkdir(parents=True, exist_ok=True)

# Configure logging with more detailed format
log_file = str(Path(log_dir, f"app_{datetime.now(UTC).strftime('%Y%m%d')}.log"))

logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",  # Only show the message
    handlers=[logging.FileHandler(log_file), logging.StreamHandler()],
)

logger = logging.getLogger(__name__)

# Log the start of the application
logger.info("Application started")
logger.info("Log file location: %s", Path(log_file).resolve())


def save_output_to_file(  # noqa: PLR0913
    title: str,
    chapo: str,
    article_text: str,
    transitions: list[str],
    *,
    save_to_gdrive: bool,
    save_to_local: bool,
) -> str | None:
    # Generate filename with timestamp
    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    filename = f"article_{timestamp}.txt"

    # Prepare content
    content = f"Titre: {title}\n\n"
    content += f"Chapeau: {chapo}\n\n"
    content += "Article:\n"
    content += article_text.strip() + "\n\n"
    content += "Transitions générées:\n"
    for i, t in enumerate(transitions, 1):
        content += f"{i}. {t}\n"

    filepath = None
    if save_to_local:
        output_dir = os.environ.get("LOCAL_FOLDER", "").strip() or "outputs"
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        filepath = Path(output_dir, filename)

        # Write content to file
        with filepath.open("w", encoding="utf-8") as f:
            f.write(content)

        logger.info("Successfully saved article to %s", filepath)

    if save_to_gdrive:
        gdrive_file_id = upload_to_gdrive(content, filename)
        if gdrive_file_id:
            logger.info(
                "Successfully uploaded to Google Drive with file ID: %s",
                gdrive_file_id,
            )
        else:
            logger.warning("Upload to Google Drive failed")

    return str(filepath) if save_to_local else None
