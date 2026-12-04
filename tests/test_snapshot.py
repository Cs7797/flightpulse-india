from collections import Counter
from calendar import month_abbr
import re
import csv

import pymupdf

from src.download import ROOT, read_sources
from src.pipeline import process_reports
from src.validate import FILES


def page_lines(page):
    return [(line["bbox"], "".join(span["text"] for span in line["spans"]).strip())
            for block in page.get_text("dict")["blocks"] for line in block.get("lines", [])]


def test_published_snapshot_reproduces_and_chart_labels_align(tmp_path):
    cache = ROOT / "data/cache"
    quality = process_reports(ROOT / "data/sources.csv", cache, tmp_path)
    assert quality["accepted_records"] == 564
    assert quality["unexplained_rejections"] == 0
    for name in [*FILES.values(), "quality.json", "report_sources.csv",
                 "rejected_records.csv", "source_discrepancies.csv"]:
        assert (tmp_path / name).read_text() == (ROOT / "data/verified" / name).read_text()

    with (tmp_path / "raw_records.csv").open(newline="", encoding="utf-8") as file:
        raw = list(csv.DictReader(file))

    for source in read_sources():
        month = source["month"]
        with pymupdf.open(cache / f"{month}.pdf") as doc:
            for number in [2, 6, 7, 8, 9]:
                rows = [r for r in raw if r["source_month"] == month
                        and int(r["page"]) == number and r["method"] == "pdf_chart"]
                lines = page_lines(doc[number - 1])
                values = [(box, value) for box, value in lines if re.fullmatch(r"\d+\.\d+", value)]
                expected = Counter((r["airport"] or r["airline"], r["value"]) for r in rows)
                geometric = Counter(
                    (label, value)
                    for label_box, label in lines if label in {label for label, _ in expected}
                    for value_box, value in values
                    if abs(label_box[1] - value_box[1]) < 6 and value_box[0] > label_box[2]
                )
                assert geometric == expected, (month, number)

            month_total = next(r["value"] for r in raw if r["source_month"] == month
                               and r["grain"] == "market" and r["metric"] == "passengers")
            page_one = page_lines(doc[0])
            monthly_bars = [(box[0], label) for box, label in page_one
                            if 375 < box[0] < 445 and 260 < box[1] < 395
                            and re.fullmatch(r"\d+\.\d+", label)]
            assert len(monthly_bars) == 2
            assert max(monthly_bars)[1] == month_total

            for number in (3, 17):
                table = doc[number - 1].find_tables().tables[0].extract()
                label = month_abbr[int(month[-2:])]
                index = next(i for i, row in enumerate(table) if row[0] == label)
                if number == 3:
                    metrics = [("passengers", table[index]), ("market_share", table[index + 1])]
                else:
                    metrics = [("load_factor", table[index])]
                for metric, row in metrics:
                    actual = [cell for cell in row if cell and re.fullmatch(r"\d+\.\d+", cell)]
                    expected = [r["value"] for r in raw if r["month"] == r["source_month"] == month
                                and r["grain"] == "airline" and r["metric"] == metric]
                    assert actual == expected, (month, metric)
