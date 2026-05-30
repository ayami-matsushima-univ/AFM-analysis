import plotly.express as px
import pathlib
import pandas as pd
import openpyxl

def draw_line_plot(path: pathlib.Path):
    wb = openpyxl.load_workbook(path)
    sheet = wb['Highest']

    data = []

    for row in sheet.iter_rows(min_row=1, max_row=sheet.max_row, min_col=1, max_col=sheet.max_column):
            data.append(
                {
                     "Time(ms)": row[1].value,
                     "Height(nm)": row[2].value
                }
            )
    df = pd.DataFrame(data)

    fig = px.line(df, x ="Time(ms)", y = "Height(nm)") 
    fig.write_image(path.with_name(path.stem + "_highest_plot.png"))


def recursive_process(path: pathlib.Path):
    if path.is_dir():
        for child in path.iterdir():
            recursive_process(child)
    elif  path.suffix == ".xlsx": 
        draw_line_plot(path)

recursive_process(pathlib.Path("."))