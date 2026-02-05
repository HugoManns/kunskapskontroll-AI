import sys
import json
import os
import pytesseract
from ultralytics import YOLO
from PIL import Image

# Configuration matching app.py
MITT_FORETAG = "Manns-Software"

def load_model():
    try:
        # Assumes best.pt is in the same directory or current working directory
        model_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'best.pt')
        if not os.path.exists(model_path):
             model_path = 'best.pt' # Fallback to CWD
        return YOLO(model_path)
    except Exception as e:
        return None

def extract_text_from_box(image, box, padding=10):
    try:
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        width, height = image.size
        # Clamp to image bounds
        x1 = max(0, x1 - padding)
        y1 = max(0, y1 - padding)
        x2 = min(width, x2 + padding)
        y2 = min(height, y2 + padding)
        
        cropped = image.crop((x1, y1, x2, y2))
        try:
             return pytesseract.image_to_string(cropped, config='--psm 6 -l swe').strip()
        except pytesseract.TesseractError:
             return pytesseract.image_to_string(cropped, config='--psm 6').strip()
    except Exception:
        return ""

def analyze_invoice(image_path):
    result_data = {
        "success": False,
        "error": None,
        "classification": "unknown",
        "fields": {}
    }

    try:
        if not os.path.exists(image_path):
            result_data["error"] = f"File not found: {image_path}"
            return result_data

        image = Image.open(image_path)
        
        # 1. OCR for Classification (Rule-based)
        try:
            full_text = pytesseract.image_to_string(image, lang='swe').lower()
        except pytesseract.TesseractError:
            full_text = pytesseract.image_to_string(image).lower()
        
        doc_type = "unknown"
        if "lönespecifikation" in full_text:
            doc_type = "Salary Specification"
        elif "faktura" in full_text or "invoice" in full_text:
             # Basic logic: If MY company name is in the text, it's likely OUTGOING (I sent it)
             # Otherwise INCOMING (I received it)
            if MITT_FORETAG.lower() in full_text:
                doc_type = "Outgoing Invoice"
            else:
                doc_type = "Incoming Invoice"
        
        result_data["classification"] = doc_type

        # 2. YOLO Detection for Fields
        model = load_model()
        if not model:
            result_data["error"] = "Model could not be loaded"
            return result_data

        results = model(image, verbose=False)
        
        extracted_fields = {}
        # Iterate results (usually just 1 image)
        for result in results:
            for box in result.boxes:
                cls_id = int(box.cls[0])
                label = model.names[cls_id] 
                text_content = extract_text_from_box(image, box)
                extracted_fields[label] = text_content
        
        result_data["fields"] = extracted_fields
        result_data["success"] = True

    except Exception as e:
        result_data["error"] = str(e)

    return result_data

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"success": False, "error": "No image path provided"}))
        sys.exit(1)
        
    img_path = sys.argv[1]
    output = analyze_invoice(img_path)
    print(json.dumps(output, ensure_ascii=False, indent=2))
