"""Inspect the submission form structure to find writable cells."""
from openpyxl import load_workbook
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
wb = load_workbook(os.path.join(ROOT, "IncuBrix_Assessment_3_Script_to_Broll_Video_Engine_Submission_Form.xlsx"))

for sheet_name in wb.sheetnames:
    ws = wb[sheet_name]
    print(f"\n{'='*60}")
    print(f"SHEET: {sheet_name}")
    print(f"{'='*60}")
    for r in range(1, min(ws.max_row + 1, 60)):
        row_data = []
        for c in range(1, min(ws.max_column + 1, 10)):
            cell = ws.cell(row=r, column=c)
            v = str(cell.value or "").strip()
            if v:
                row_data.append(f"  R{r}C{c}={v[:40]!r}")
        if row_data:
            print("|".join(row_data))
