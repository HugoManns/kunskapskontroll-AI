import streamlit as st
import os
import shutil
import pytesseract
from PIL import Image
from ultralytics import YOLO
import time
from pdf2image import convert_from_bytes

# --- 1. CONFIGURATION ---
MITT_FORETAG = "Manns-Software"
BASE_DIR = os.getcwd()
INCOME_MAPP = os.path.join(BASE_DIR, "processed", "income")
EXPENSE_MAPP = os.path.join(BASE_DIR, "processed", "expense")

os.makedirs(INCOME_MAPP, exist_ok=True)
os.makedirs(EXPENSE_MAPP, exist_ok=True)

st.set_page_config(page_title="Smart Document Sorter", layout="wide")

# --- 2. FUNCTIONS ---
@st.cache_resource
def load_model():
    try:
        model = YOLO('best.pt') 
        return model
    except Exception:
        return None

def extract_text_from_box(image, box, padding=10):
    try:
        x1, y1, x2, y2 = box.xyxy[0].tolist()
        width, height = image.size
        x1 = max(0, x1 - padding); y1 = max(0, y1 - padding)
        x2 = min(width, x2 + padding); y2 = min(height, y2 + padding)
        cropped = image.crop((x1, y1, x2, y2))
        try:
            return pytesseract.image_to_string(cropped, config='--psm 6 -l swe').strip()
        except pytesseract.TesseractError:
            return pytesseract.image_to_string(cropped, config='--psm 6').strip()
    except Exception:
        return ""

def convert_pdf_to_image(uploaded_file):
    try:
        poppler_path = os.path.join(os.getcwd(), "poppler", "Library", "bin")
        if not os.path.exists(poppler_path):
            st.error(f"Poppler not found: {poppler_path}")
            return None
        images = convert_from_bytes(uploaded_file.read(), poppler_path=poppler_path)
        if images:
            uploaded_file.seek(0)
            return images[0]
    except Exception as e:
        st.error(f"PDF Error: {e}")
    return None

def save_file_locally(uploaded_file, target_folder):
    os.makedirs(target_folder, exist_ok=True)
    file_path = os.path.join(target_folder, uploaded_file.name)
    if os.path.exists(file_path):
        timestamp = int(time.time())
        file_path = os.path.join(target_folder, f"{timestamp}_{uploaded_file.name}")
    with open(file_path, "wb") as f:
        uploaded_file.seek(0)
        f.write(uploaded_file.getbuffer())
    return file_path

# --- 3. UI ---
st.title("Local AI Bookkeeper")
st.markdown(f"**Logged in as:** {MITT_FORETAG}")

model = load_model()
if model is None:
    st.error("The file 'best.pt' is missing!")
    st.stop()

uploaded_file = st.file_uploader("Upload invoice", type=['png', 'jpg', 'jpeg', 'pdf'])

if uploaded_file is not None:
    col1, col2 = st.columns([1, 1])
    image = convert_pdf_to_image(uploaded_file) if uploaded_file.type == "application/pdf" else Image.open(uploaded_file)

    if image:
        with col1:
            st.image(image, width="stretch")

        with col2:
            st.markdown("### Analysis")
            if st.button("Analyze"):
                with st.spinner('AI is working...'):
                    # 1. OCR
                    try:
                        full_text = pytesseract.image_to_string(image, lang='swe').lower()
                    except pytesseract.TesseractError:
                         full_text = pytesseract.image_to_string(image).lower()
                    
                    doc_type = "unknown"
                    target_folder = os.path.join(BASE_DIR, "processed", "unknown")
                    
                    if "lönespecifikation" in full_text:
                        doc_type = "Salary Specification"; target_folder = INCOME_MAPP
                    elif any(x in full_text for x in ["faktura", "invoice", "avi", "specifikation", "betala"]):
                        doc_type = "Outgoing Invoice" if MITT_FORETAG.lower() in full_text else "Incoming Invoice"
                        target_folder = INCOME_MAPP if doc_type == "Outgoing Invoice" else EXPENSE_MAPP
                    
                    # 2. YOLO
                    results = model(image)
                    data = {}
                    for result in results:
                        for box in result.boxes:
                            cls_id = int(box.cls[0])
                            label = model.names[cls_id] 
                            data[label] = extract_text_from_box(image, box)

                    time.sleep(0.5)

                    # 3. Results
                    st.success(f"Category: **{doc_type}**")
                    st.markdown("#### Found values:")
                    c1, c2 = st.columns(2)
                    c1.metric("Seller", data.get('seller_name', 'Not found'))
                    c2.metric("Date", data.get('invoice_date', 'Not found'))
                    c3, c4 = st.columns(2)
                    c3.metric("Invoice Number", data.get('invoice_number', 'Not found'))
                    
                    c4.metric("To Pay (Total)", data.get('total_amount', 'Not found'))

                    save_file_locally(uploaded_file, target_folder)
                    st.divider()
                    st.caption(f"Saved in: {os.path.basename(target_folder)}")