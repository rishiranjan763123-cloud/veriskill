import csv
import io

from app.core.errors import BadRequest

ROSTER_REQUIRED = ["email", "full_name", "roll_no", "branch", "batch"]
ROSTER_OPTIONAL = ["program", "cgpa", "backlogs", "gender", "category", "phone"]


def decode_upload(raw: bytes) -> str:
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise BadRequest("File must be UTF-8 encoded CSV")


def read_csv_text(text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise BadRequest("CSV has no header row")
    reader.fieldnames = [f.strip().lower() for f in reader.fieldnames]
    missing = [c for c in ROSTER_REQUIRED if c not in reader.fieldnames]
    if missing:
        raise BadRequest(f"Missing required columns: {', '.join(missing)}")
    return [{k: (v or "").strip() for k, v in row.items() if k} for row in reader]
