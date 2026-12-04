import csv
from datetime import date
from hashlib import sha256
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
from urllib.parse import unquote, urlsplit
from urllib.request import urlopen

import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SOURCE_HOST = "public-prd-dgca.s3.ap-south-1.amazonaws.com"
SOURCE_PREFIX = "/InventoryList/dataReports/aviationDataStatistics/airTransport/domestic/airTraffic/"


def read_sources(path=ROOT / "data/sources.csv"):
    with path.open(encoding="utf-8", newline="") as file:
        sources = list(csv.DictReader(file))
    seen = set()
    if not sources:
        raise ValueError("Source manifest is empty")
    for source in sources:
        month = source["month"]
        url = urlsplit(source["url"])
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month) or month in seen:
            raise ValueError(f"Invalid or repeated source month: {month}")
        if (url.scheme != "https" or url.netloc != SOURCE_HOST
                or not url.path.startswith(SOURCE_PREFIX)
                or url.query or url.fragment
                or unquote(url.path.rsplit("/", 1)[1]) != source["filename"]):
            raise ValueError(f"{month}: invalid DGCA source reference")
        if not re.fullmatch(r"[a-f0-9]{64}", source["sha256"]):
            raise ValueError(f"{month}: invalid source checksum")
        date.fromisoformat(source["accessed_on"])
        seen.add(month)
    return sorted(sources, key=lambda source: source["month"])


def download_report(source, cache):
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / f"{source['month']}.pdf"
    if target.exists():
        content = target.read_bytes()
        if sha256(content).hexdigest() == source["sha256"]:
            return target

    with urlopen(source["url"], timeout=30) as response:
        content = response.read()
    if sha256(content).hexdigest() != source["sha256"]:
        raise ValueError(f"{source['month']}: DGCA PDF differs from the reviewed checksum")
    with pymupdf.open(stream=content, filetype="pdf") as report:
        if not report.is_pdf or report.needs_pass or not len(report):
            raise ValueError(f"{source['month']}: unreadable PDF")

    with NamedTemporaryFile(dir=cache, delete=False) as temp:
        temporary_path = Path(temp.name)
        temp.write(content)
    try:
        temporary_path.replace(target)
    finally:
        temporary_path.unlink(missing_ok=True)
    return target
