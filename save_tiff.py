import sys 
import pyhsafm.afmimproc as aip 
import threading
import cv2
import pathlib
import openpyxl
import numpy as np
from cvoverlayimg import CvOverlayImage
import math
from concurrent.futures import ThreadPoolExecutor
import tifffile

def preprocess_image(img: aip.AfmImg):
    filtered: aip.AfmImg = aip.tiltCorrection(img)
    #filtered2: aip.AfmImg = aip.heightCorrection(filtered) 
    return filtered

def export_tiff(path: pathlib.Path):
    print(f"process: {path.absolute()}")

    output_wb_path = path.with_name(path.stem + ".xlsx") 
    

    try:
    #if True:
        total_distance = []

        stack_imgs_a = []
        stack_imgs_b = []
        with aip.ASD_reader(path.absolute()) as imgs:
            for i, frame in enumerate(imgs):
                processed = preprocess_image(frame)
                stack_imgs_a.append(np.array(processed.data, dtype=np.float32)) 
            stack = np.stack(stack_imgs_a, axis=0) 
            tifffile.imwrite(path.with_name(path.stem + "_f32.tiff"), stack, imagej=True)

        

        

    except Exception as e:
        print(e)
        print("passed")
        path.with_name(path.stem + "_tiff.err").touch() 
        return



def trace_centroid2(path: pathlib.Path): 
    print(f"process: {path.absolute()}")
    output_wb_path = path.with_name(path.stem + ".xlsx") 
    wb: openpyxl.Workbook
    #Workbookがない場合は新規作成
    if not output_wb_path.exists():
        wb = openpyxl.Workbook()
    else:
        wb = openpyxl.load_workbook(output_wb_path) 
    
    if 'Trace_Centroid' in wb.sheetnames:
        print("sheet exist")
        #return 
    else:
        wb.create_sheet("Trace_Centroid")

    
    sheet = wb['Trace_Centroid'] 
    sheet['A1'] = "Frame"
    sheet['B1'] = "Time(ms)"
    sheet['C1'] = "X(nm)" 
    sheet['D1'] = "Y(nm)"
    sheet['E1'] = "Height(nm)"

    try: 
        with aip.ASD_reader(path.absolute()) as imgs:
            with aip.movieWriter(path.with_name(path.stem + "_centroid_solid" + ".mp4"), imgs.frame_time / 1000, (imgs[0].data.shape[0] * 3, imgs[0].data.shape[1] * 3)) as solid_writer:
                with aip.movieWriter(path.with_name(path.stem + "_centroid.mp4"), imgs.frame_time / 1000, (imgs[0].data.shape[0] * 3, imgs[0].data.shape[1] * 3)) as writer:
                    height, width = imgs[0].data.shape
                    previous = (-1,-1)
                    trace_image = np.zeros((height, width, 4), dtype=np.uint8)
                    for i, frame in enumerate(imgs):
                        print(i) 
                        processed = preprocess_image(frame)
                        #print(processed.zdata)  
                        #print(processed.data)  
                        cv2image = aip.binarize(processed, 0.6).getOpenCVimage()
                        cv2_gray = cv2.cvtColor(cv2image, cv2.COLOR_BGR2GRAY)
                        #ret, img_binary = cv2.threshold(cv2_gray, 175, 255, cv2.THRESH_BINARY)
                        contours, hierarchy = cv2.findContours(cv2_gray, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
                        img_contour = cv2.drawContours(processed.getOpenCVimage(), contours, -1, (255, 0, 0), 1)
                        centroids = []
                        for cnt in contours:
                                area = cv2.contourArea(cnt)
                                if area >= 100:
                                    print(f"面積: {area}")
                                    m = cv2.moments(cnt)
                                    img_contour = cv2.drawContours(img_contour, [cnt], -1, (0, 255, 0), 2) 
                                    cx = int(m["m10"] / m["m00"])
                                    cy = int(m["m01"] / m["m00"])
                                    img_contour = cv2.circle(img_contour, (cx, cy), 2, (0, 0, 255), -1)
                                    print(f"重心: ({cx}, {cy})")
                                    centroids.append((cx, cy))
                    
                        



                        #print(idx)
                        #if processed.zdata[1] > 1.5 and idx[0] > 2 and idx[0] < processed.data.shape[0] - 2 and idx[1] > 2 and idx[1] < processed.data.shape[1] - 2:
                        #    if previous != (-1,-1) :
                        #        cv2.line(trace_image, previous, (idx[1], idx[0]), color=(0,0,255, 255), thickness=2)
                        #    else:
                        #        cv2.line(trace_image, (idx[1], idx[0]), (idx[1], idx[0]), color=(0,0,255, 255), thickness=2)
                        #    previous = (idx[1], idx[0])
                        #else:
                        #    previous = (-1,-1)
                        #print(processed.data[idx[0]][idx[1]]) 
                        #sheet.cell(row = i + 2 , column= 1, value = processed.index)
                        #sheet.cell(row = i + 2 , column= 2, value = imgs.frame_time * i)
                        #sheet.cell(row = i + 2 , column= 3, value = idx[1] * frame.lenppixel)
                        #sheet.cell(row = i + 2 , column= 4, value = idx[0] * frame.lenppixel)
                        #sheet.cell(row = i + 2 , column= 5, value = processed.zdata[1])
                    
                        rgba = cv2.cvtColor(img_contour, cv2.COLOR_BGR2BGRA)
                        #print(rgba.shape)
                        #print(trace_image.shape)
                        #frame_image = CvOverlayImage.overlay(trace_image, rgba, (0,0))
                        frame_image = cv2.addWeighted(rgba, 1.0, trace_image, 1.0,  0, cv2.IMREAD_UNCHANGED)
                        rgb = img_contour 
                        frame_image_solid = rgb[0:rgba.shape[1], 0:rgb.shape[0]] * (1 - trace_image[:,:,3:] / 255) + trace_image[:,:,:3] * (trace_image[:,:,3:] / 255)
                        frame_image_solid = frame_image_solid.astype(np.uint8)
                        #if i > 0:
                            #cv2.imshow("1",frame_image)
                            #cv2.waitKey(0)
                        frame_image = cv2.resize(frame_image, None, fx = 3, fy = 3)
                        frame_image_solid = cv2.resize(frame_image_solid, None, fx = 3, fy = 3)
                        frame_image = aip.writeTime(frame_image, imgs.frame_time * i / 1000, frame_num=f"{i + 1}")
                        frame_image_solid = aip.writeTime(frame_image_solid, imgs.frame_time * i / 1000, frame_num=f"{i + 1}")
                        frame_image  = cv2.cvtColor(frame_image, cv2.COLOR_BGRA2BGR)
                        #frame_image_solid =  cv2.cvtColor(frame_image_solid, cv2.COLOR_BGRA2BGR)
                        writer.write(frame_image)  
                        solid_writer.write(frame_image_solid)  
                        cv2.imshow("img_edge",frame_image_solid)
                        cv2.waitKey(10000)
                        cv2.destroyAllWindows() 
        #wb.save(output_wb_path)
        #exit(0)
        
    except Exception as e: 
        print(e)
        print("passed")
        exit(10) 

        
        


def recursive_process(path: pathlib.Path, executor):
    if path.is_dir():
        for child in path.iterdir():
            recursive_process(child, executor)
    elif  path.suffix == ".asd":
        #list_highest(path)
        executor.submit(export_tiff, path) 


with ThreadPoolExecutor(max_workers=12, thread_name_prefix="thread") as executor:
    recursive_process(pathlib.Path("./"), executor) 
