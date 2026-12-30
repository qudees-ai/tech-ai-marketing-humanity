"""Read the cached values Excel saved in a workbook, at full double precision.

Excel stores each formula's last result with 17 significant digits, which is all
the analysis needs. Copying cells out of Excel as text loses digits, so always work
from the saved .xlsx file.
"""
import openpyxl


def read_column(path, column, first_row=1, last_row=None, sheet=None):
    """Return the cached values of one column as a list of floats (rows with no value are skipped)."""
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    values = []
    for (cell,) in ws.iter_rows(min_col=column_index(column), max_col=column_index(column),
                                min_row=first_row, max_row=last_row):
        if isinstance(cell.value, (int, float)) and not isinstance(cell.value, bool):
            values.append(float(cell.value))
    wb.close()
    return values


def read_rows(path, column, first_row=1, last_row=None, sheet=None):
    """Return {row number: value} for one column."""
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    ws = wb[sheet] if sheet else wb.worksheets[0]
    out = {}
    for row in ws.iter_rows(min_col=column_index(column), max_col=column_index(column),
                            min_row=first_row, max_row=last_row):
        cell = row[0]
        if isinstance(cell.value, (int, float)) and not isinstance(cell.value, bool):
            out[cell.row] = float(cell.value)
    wb.close()
    return out


def column_index(column):
    n = 0
    for ch in column.upper():
        n = n * 26 + ord(ch) - 64
    return n
