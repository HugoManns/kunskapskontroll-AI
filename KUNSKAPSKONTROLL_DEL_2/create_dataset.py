import pandas as pd
import json
import os
import shutil
import cv2
import glob
import pytesseract
from pytesseract import Output
import numpy as np
from sklearn.model_selection import train_test_split
import difflib
import re

DATASET_DIR = "Dataset"
IMAGES_DIR = "Dataset/images"
OUTPUT_DIR = "yolo_dataset"

# Keys to extract
TARGET_KEYS = {
    "seller_name": 0,    
    "invoice_date": 1,   
    "invoice_number": 2, 
    "total_amount": 3   
}

def clean_price(text):
    """Removes spaces and standardizes decimal separator."""
    if not text: return ""
    text = re.sub(r'\s+', '', str(text))
    text = text.replace(',', '.')
    return text

def normalize_bbox(x, y, w, h, img_w, img_h):
    """Converts pixels to YOLO format (0.0 - 1.0)"""
    x_center = (x + (w / 2)) / img_w
    y_center = (y + (h / 2)) / img_h
    norm_w = w / img_w
    norm_h = h / img_h
    return x_center, y_center, norm_w, norm_h

def process_dataset():
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    
    for split in ['train', 'val']:
        os.makedirs(os.path.join(OUTPUT_DIR, 'images', split), exist_ok=True)
        os.makedirs(os.path.join(OUTPUT_DIR, 'labels', split), exist_ok=True)

    print("Searching for CSV files...")
    csv_pattern = os.path.join(DATASET_DIR, "*.csv")
    csv_files = glob.glob(csv_pattern)
    
    if not csv_files:
        print(f"Error: No .csv files found in '{DATASET_DIR}'!")
        return

    print(f"Found {len(csv_files)} CSV files. Merging...")
    
    df_list = []
    for filename in csv_files:
        try:
            print(f"  - Reading {filename}...")
            temp_df = pd.read_csv(filename)
            df_list.append(temp_df)
        except Exception as e:
            print(f"    Could not read {filename}: {e}")

    if not df_list:
        return
        
    df = pd.concat(df_list, ignore_index=True)
    print(f"Total rows: {len(df)}")
    
    train_df, val_df = train_test_split(df, test_size=0.2, random_state=42)

    for split_name, dataset in [('train', train_df), ('val', val_df)]:
        print(f"Processing {split_name} set...")
        
        for index, row in dataset.iterrows():
            filename = row['File Name']
            
            try:
                json_str = row['Json Data'].strip()
                if json_str.startswith('"') and json_str.endswith('"'):
                    json_str = json_str[1:-1].replace('""', '"')
                
                data = json.loads(json_str)
                invoice_data = data.get('invoice', {})
                subtotal_data = data.get('subtotal', {})
            except Exception as e:
                continue

            img_path = os.path.join(IMAGES_DIR, filename)
            
            if not os.path.exists(img_path):
                continue

            img = cv2.imread(img_path)
            if img is None: continue
            
            height, width, _ = img.shape
            
            # Run OCR
            # Added -l swe ensures ÅÄÖ and semantic context is understood better
            try:
                custom_config = r'--oem 3 --psm 11 -l swe'
                d = pytesseract.image_to_data(img, output_type=Output.DICT, config=custom_config)
            except pytesseract.TesseractError:
                # Fallback to English if Swedish language pack is missing
                # print("Warning: Swedish language pack not found. Falling back to English.") # Reduced spam
                custom_config = r'--oem 3 --psm 11' 
                d = pytesseract.image_to_data(img, output_type=Output.DICT, config=custom_config)

            n_boxes = len(d['text'])
            
            labels = []

            for key, class_id in TARGET_KEYS.items():
                
                # Handle different JSON structures
                target_value = ""
                
                if key == "total_amount":
                    if "total_amount" in invoice_data: target_value = invoice_data["total_amount"]
                    elif "total" in subtotal_data: target_value = subtotal_data["total"]
                elif key == "invoice_date":
                    # Handle both "invoice_date" and "date"
                    target_value = invoice_data.get("invoice_date") or invoice_data.get("date", "")
                else:
                    target_value = invoice_data.get(key, "")

                if not target_value: continue
                
                # Clean target for comparison
                clean_target = clean_price(target_value).lower()
                
                i = 0
                while i < n_boxes:
                    # Skip empty boxes
                    if not d['text'][i].strip():
                        i += 1
                        continue

                    # --- SEQUENCE MATCHER ---
                    # Check sequence of words to handle split values (e.g. "6 234", "Company AB").
                    
                    match_indices = []
                    current_text_joined = ""
                    
                    # Look ahead up to 6 words
                    for k in range(6):
                        if i + k >= n_boxes: break
                        
                        word = d['text'][i+k].strip()
                        if not word: continue
                        
                        # Build word sequence and clean
                        current_text_joined += clean_price(word).lower()
                        
                        # Check match
                        is_match = False
                        
                        if key == "total_amount":
                            # Exact match for amounts
                            if current_text_joined == clean_target:
                                is_match = True
                        else:
                            # Fuzzy match for text (names/dates)
                            # Lower threshold to handle OCR errors (e.g. Åberg -> Aberg)
                            ratio = difflib.SequenceMatcher(None, current_text_joined, clean_target).ratio()
                            if ratio > 0.70: # Changed from 0.90 to 0.70
                                is_match = True
                        
                        if is_match:
                            # Found sequence. Save indices.
                            match_indices = [idx for idx in range(i, i+k+1) if d['text'][idx].strip()]
                            break
                    
                    if match_indices:
                        # Combine boxes for sequence
                        min_x = min(d['left'][idx] for idx in match_indices)
                        min_y = min(d['top'][idx] for idx in match_indices)
                        max_x = max(d['left'][idx] + d['width'][idx] for idx in match_indices)
                        max_y = max(d['top'][idx] + d['height'][idx] for idx in match_indices)
                        
                        w_box = max_x - min_x
                        h_box = max_y - min_y
                        
                        # Normalize and save
                        xc, yc, nw, nh = normalize_bbox(min_x, min_y, w_box, h_box, width, height)
                        labels.append(f"{class_id} {xc} {yc} {nw} {nh}")
                        
                        # Skip processed words
                        i = match_indices[-1] + 1
                    else:
                        i += 1 # Nothing found, move next

            if labels:
                shutil.copy(img_path, os.path.join(OUTPUT_DIR, 'images', split_name, filename))
                
                txt_name = os.path.splitext(filename)[0] + ".txt"
                label_path = os.path.join(OUTPUT_DIR, 'labels', split_name, txt_name)
                
                with open(label_path, "w") as f:
                    f.write("\n".join(labels))

    print(f"\nDone! Dataset updated in '{OUTPUT_DIR}'")

if __name__ == "__main__":
    process_dataset()