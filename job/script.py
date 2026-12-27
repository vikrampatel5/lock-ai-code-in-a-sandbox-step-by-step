"""A harmless stand-in for a script your AI wrote: add up sales, using /tmp for a note."""
import csv
import tempfile
from pathlib import Path

rows = list(csv.DictReader((Path(__file__).parent / "sales.csv").open(encoding="utf-8")))
total = sum(int(r["cups"]) * int(r["price"]) for r in rows)
with tempfile.TemporaryDirectory() as scratch:      # inside the box this is under /tmp
    note = Path(scratch) / "total.txt"
    note.write_text(str(total), encoding="utf-8")
    print(f"{len(rows)} days, total {note.read_text(encoding='utf-8')} rupees")
