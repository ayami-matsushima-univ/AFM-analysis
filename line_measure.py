import tkinter as tk
import cv2 
from PIL import Image, ImageTk
import pyhsafm.afmimproc as aip 
import pathlib
import openpyxl
import tkinter.filedialog as fd
import numpy as np
import plotly.express as px
import pandas as pd
import plotly.io as pio
import io

img_width = 300
img_height = 300
current_path = None

current_asd: aip.ASD_reader = None
current_frame = -1

root = tk.Tk()
root.title("Line measure")  
does_show_time = tk.BooleanVar()

canv_preview = None
canv_plot = None

tk_img = None
plot_img = None

points = [(-1,-1), (-1,-1)]
is_drawing_line = False

def make_image(frame_num, for_save = False):
    processed = preprocess_image(current_asd[frame_num])
    processed_cv = processed.getOpenCVimage()

    if points[0] != (-1,-1) and points[1] != (-1,-1):
        if for_save:
            processed_cv = cv2.line(processed_cv, points[0], points[1], (0,0,255), 5) 
        else:
            processed_cv = cv2.line(processed_cv, points[0], points[1], (0,0,255), 1) 
        if not is_drawing_line:
            draw_line_plot(processed, processed_cv)

    if for_save:

        processed_cv = cv2.resize(processed_cv, (900 , 900 ))

        if does_show_time.get():
            processed_cv = aip.writeTime(processed_cv, current_asd.frame_time * frame_num / 1000, f"{frame_num + 1}")
    else:
        processed_cv = cv2.resize(processed_cv, (img_width , img_height ))

        if does_show_time.get():
            processed_cv = aip.writeTime(processed_cv, current_asd.frame_time * frame_num / 1000, f"{frame_num + 1}")

    return processed_cv

def render_frame(frame_num):
    global tk_img, img_height, img_width
    #print("render: ")
    processed = preprocess_image(current_asd[frame_num])
    processed_cv =  make_image(frame_num)



    #print(processed_cv)
    tk_img = convert_cv_to_tk(processed_cv)
    #print(tk_img)
    img_width = processed.shape[1]
    img_height = processed.shape[0]

    canv_preview.config(width=img_width, height=img_height)

    canv_preview.create_image(0, 0, anchor='nw', image=tk_img)

def extract_data_on_line(processed: aip.AfmImg):
    length = int(np.hypot(points[1][0] - points[0][0], points[1][1]-points[0][1]))

    x_indices = np.linspace(points[0][0], points[1][0], length).astype(int)
    y_indices = np.linspace(points[0][1], points[1][1], length).astype(int)

    data = processed.data[y_indices, x_indices]
    distance = np.hypot(x_indices - points[0][0], y_indices - points[0][1]) * processed.lenppixel

    fig_data = []

    for i, d in enumerate(data):
        fig_data.append({
            "Distance(nm)": distance[i],
            "Height(nm)": d
        })

    df = pd.DataFrame(fig_data)
    return df

def save_plot(frame_num, line_img, path):
    processed = preprocess_image(current_asd[frame_num])
    mask_cond = (line_img[:,:,0] == 0) & (line_img[:,:,1] == 0) & (line_img[:,:,2] == 255)
    df = extract_data_on_line(processed)
    fig = px.line(df, x ="Distance(nm)", y = "Height(nm)")  
    
    fig_aray = pio.to_image(fig, format="png", width = 1500, height=450)  

    img = Image.open(io.BytesIO(fig_aray))

    img.save(path.absolute())

    

def draw_line_plot(processed: aip.AfmImg, line_img):
    global plot_img
    print("drawing line plot")
    #Line座標の抽出
    mask_cond = (line_img[:,:,0] == 0) & (line_img[:,:,1] == 0) & (line_img[:,:,2] == 255)
    #print(mask_cond)
    mask = mask_cond.astype(np.uint8) * 255 
    #print(mask)  

    df = extract_data_on_line(processed)

    fig = px.line(df, x ="Distance(nm)", y = "Height(nm)")  
    
    fig_aray = pio.to_image(fig, format="png", width = 1500, height=450)  

    img = Image.open(io.BytesIO(fig_aray))


    #img_array = np.frombuffer(fig_aray, dtype=np.uint8)

    #cv_img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)

    #print(cv_img)

    #cv2.imshow("aaaa",cv_img)

    plot_img = ImageTk.PhotoImage(img)

    canv_plot.create_image(0, 0, anchor='nw', image=plot_img)



def preprocess_image(img: aip.AfmImg):
    filtered: aip.AfmImg = aip.tiltCorrection(img)
    #filtered2: aip.AfmImg = aip.heightCorrection(filtered) 
    return filtered

def convert_cv_to_tk(img):
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    pil = Image.fromarray(rgb)
    img_tk = ImageTk.PhotoImage(pil)
    return img_tk

tx_now_opened = tk.Label(root, text="Now open: None")
tx_now_opened.pack()

def on_open_asd_clicked():
    global current_asd, current_frame, tx_now_opened, current_path
    root.title("Line measurAe")
    path = fd.askopenfilename(filetypes=[("HS-AFM", ".asd")])
    current_path = path
    tx_now_opened['text'] = path
    if path != None:
        print("try to load asd")
        current_asd = aip.ASD_reader(path)
        does_show_time.set(False)
        current_frame = 0
        render_frame(0)
        update_frame_count()
    

def on_time_checked_changed():
    render_frame(current_frame) 
    pass

def on_left_pressed():
    global current_frame
    if current_frame > 0:
        current_frame -= 1 
        render_frame(current_frame) 
        update_frame_count()
    

def on_right_pressed():
    global current_frame
    if current_frame + 1 < len(current_asd):
        current_frame += 1 
        render_frame(current_frame) 
        update_frame_count()

def on_key_pressed(e):
    print(f"on_key_pressed: {e}")
    match e.keycode:
        case 113:
            on_left_pressed()
        case 114:
            on_right_pressed()

def draw_line():
    render_frame(current_frame)


def on_MLB_click(e):
    global points, is_drawing_line
    if is_drawing_line:
        points[1] = (e.x, e.y) 
        is_drawing_line = False
    else:
        points = [(e.x, e.y), (-1, -1)]
        is_drawing_line = True
        root.after(20, draw_line)


def on_MLB_drag(e):
    print("drag")
    global points, is_drawing_line
    if is_drawing_line:
        points[1] = (e.x, e.y)   
        root.after(20, draw_line)

def on_MLB_up(e):
    global points, is_drawing_line 
    is_drawing_line = False 
    root.after(20, draw_line)
    

def on_save_current_click():
    global tx_frame
    tx_frame["text"] = f"保存中: {current_frame + 1}/{len(current_asd)}"
    current = pathlib.Path(current_path)
    save_path_str = fd.asksaveasfilename(initialdir=current.parent.absolute(), initialfile=current.stem + ".jpg")
    save_path = pathlib.Path(save_path_str)
    save_image_path = save_path.with_suffix(".jpg")
    save_graph_path = save_path.with_stem(save_path.stem + "_plot").with_suffix(".png")
    save_xlsx_path = save_path.with_stem(save_path.stem + "_plot").with_suffix(".xlsx")

    img = make_image(current_frame)
    cv2.imwrite(save_image_path.absolute(), img)
    save_plot(current_frame, img, save_graph_path)

    processed = preprocess_image(current_asd[current_frame])
    df = extract_data_on_line(processed) 
    df.to_excel(save_xlsx_path.absolute())

    tx_frame["text"] = f"{current_frame}/{len(current_asd)}"


def on_save_all_click():
    global tx_frame 
    current = pathlib.Path(current_path)
    save_path_str = fd.askdirectory(initialdir=current.parent.absolute().with_name("_line") )
    
    current_save_frame = 0

    save_path = pathlib.Path(save_path_str)
    if not save_path.exists():
        save_path.mkdir(parents=True)

    wb = openpyxl.Workbook()
    wb.create_sheet("Line")
    sheet = wb["Line"]

    sheet.cell(1, 1, "Start to end(x,y)")

    sheet.cell(1, 2, points[0][0])

    sheet.cell(1, 3, points[0][1])

    sheet.cell(1, 4, points[1][0])

    sheet.cell(1, 5, points[1][1])

    for i in range(0, len(current_asd)):
        tx_frame["text"] = f"保存中: {i + 1}/{len(current_asd)}" 
        root.update()
        save_image_path = pathlib.Path(save_path.absolute(), f"frame_{str(i + 1).zfill(4)}.jpg")
        save_graph_path = pathlib.Path(save_path.absolute(), f"frame_{str(i + 1).zfill(4)}_plot.png")
        save_xlsx_path = pathlib.Path(save_path.absolute(), f"frame_{str(i + 1).zfill(4)}_plot.xlsx")
        

        img = make_image(i)
        cv2.imwrite(save_image_path.absolute(), img)
        save_plot(i, img, save_graph_path)

        processed = preprocess_image(current_asd[i])
        df = extract_data_on_line(processed) 

        sheet.cell(2, i + 2, f"frame {str(i + 1)}")
        if i == 0:
            for j, d in enumerate(df["Distance(nm)"]): 
                sheet.cell(3+j, 1, d)
        for j, d in enumerate(df["Height(nm)"]): 
                sheet.cell(3+j, i + 2, d)
        df.to_excel(save_xlsx_path.absolute())


    wb.save(save_path.absolute(), f"all_frame_plot.xlsx")
    tx_frame["text"] = f"{current_frame}/{len(current_asd)}"
    pass



btn_open_asd = tk.Button(root, text="ASDを開く", command=on_open_asd_clicked)
btn_open_asd.pack()



canv_preview = tk.Canvas(root, width = img_width, height = img_height)
canv_preview.pack(padx=10, pady = 10) 
canv_preview.bind("<ButtonPress-1>", on_MLB_click)
canv_preview.bind("<B1-Motion>", on_MLB_drag)
canv_preview.bind("<ButtonRelease-1>", on_MLB_up)

canv_plot = tk.Canvas(root, width = 1600, height = 450)
canv_plot.pack(padx=10, pady = 10) 

tx_frame = tk.Label(root, text="Frame NaN/NaN")
tx_frame.pack()

def update_frame_count():
    global tx_frame
    tx_frame["text"] = f"{current_frame + 1}/{len(current_asd)}"
 


check_time = tk.Checkbutton(root, text="時間の表示", variable=does_show_time, command= on_time_checked_changed)
check_time.pack()

btn_save_current = tk.Button(root, text="このフレームを保存", command=on_save_current_click)
btn_save_current.pack()

btn_save_all = tk.Button(root, text="すべてのフレームを保存", command=on_save_all_click)
btn_save_all.pack()

root.bind("<KeyPress>", on_key_pressed)

root.mainloop()