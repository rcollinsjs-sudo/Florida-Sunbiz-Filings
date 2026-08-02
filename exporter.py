from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter

WIDTHS = {
    "Document Number": 14, "Entity Name": 34, "Status": 9, "Entity Type": 30,
    "Type Code": 9, "State Formed": 10, "Date Filed": 11, "FEI/EIN Number": 13,
    "Principal Address": 28, "Principal City": 18, "Principal Zip": 11,
    "Mailing Address": 28, "Mailing City": 18, "Mailing State": 10, "Mailing Zip": 11,
    "Country": 9, "Registered Agent Name": 24, "Registered Agent Type": 10,
    "Registered Agent Address": 26, "Registered Agent City": 18,
    "Registered Agent State": 10, "Registered Agent Zip": 11,
}


def export_to_xlsx(df, out_path, sheet_name="Filings"):
    df.to_excel(out_path, sheet_name=sheet_name, index=False, engine="openpyxl")

    wb = load_workbook(out_path)
    ws = wb[sheet_name]

    header_font = Font(name="Arial", bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    body_font = Font(name="Arial", size=10)

    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.font = body_font
            cell.number_format = "@"  # preserve leading zeros in FEI/zip

    ws.freeze_panes = "A2"
    if ws.dimensions != "A1:A1":
        ws.auto_filter.ref = ws.dimensions

    for idx, col_name in enumerate(df.columns, start=1):
        letter = get_column_letter(idx)
        if col_name in WIDTHS:
            ws.column_dimensions[letter].width = WIDTHS[col_name]
        elif "Name" in col_name:
            ws.column_dimensions[letter].width = 20
        elif "Address" in col_name:
            ws.column_dimensions[letter].width = 22
        elif "City" in col_name:
            ws.column_dimensions[letter].width = 16
        elif "Title" in col_name:
            ws.column_dimensions[letter].width = 10
        else:
            ws.column_dimensions[letter].width = 10

    ws.row_dimensions[1].height = 20
    wb.save(out_path)
