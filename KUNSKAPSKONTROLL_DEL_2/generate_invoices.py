import os
import random
import csv
import json
import datetime
from dateutil.relativedelta import relativedelta
from faker import Faker
from PIL import Image, ImageDraw, ImageFont

# Initialize Faker with Swedish locale
fake = Faker('sv_SE')

# Configuration
OUTPUT_DIR = "Dataset/images"
CSV_PATH = "Dataset/synthetic_data.csv"
NUM_INVOICES = 3000
IMAGE_WIDTH = 1250
IMAGE_HEIGHT = 1754  # A4 Aspect Ratio approx

def ensure_directories():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
    csv_dir = os.path.dirname(CSV_PATH)
    if csv_dir and not os.path.exists(csv_dir):
        os.makedirs(csv_dir)

def get_fonts():
    # Helper to load fonts with fallbacks
    fonts = {}
    
    # Check multiple paths for standard available fonts
    path_candidates = [
        # Linux / Standard paths
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        # Windows paths
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf",
        "C:\\Windows\\Fonts\\consola.ttf",
        # macOS paths
        "/System/Library/Fonts/Helvetica.ttc",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Menlo.ttc"
    ]

    def load_font(path_list, size, default_obj=None):
        for path in path_list:
            if os.path.exists(path):
                try:
                    return ImageFont.truetype(path, size)
                except:
                    continue
        # If specific paths fail, try generic names
        try:
            return ImageFont.truetype("Arial", size)
        except:
            return default_obj or ImageFont.load_default()

    # Randomize header font size to prevent overfitting
    header_size = random.randint(70, 95)
    fonts['header'] = load_font(["/Library/Fonts/Arial Bold.ttf", "C:\\Windows\\Fonts\\arialbd.ttf"], header_size)
    fonts['bold_med'] = load_font(["/Library/Fonts/Arial Bold.ttf", "C:\\Windows\\Fonts\\arialbd.ttf"], 36)
    fonts['regular'] = load_font(["/Library/Fonts/Arial.ttf", "C:\\Windows\\Fonts\\arial.ttf"], 30)
    fonts['small'] = load_font(["/Library/Fonts/Arial.ttf", "C:\\Windows\\Fonts\\arial.ttf"], 24)
    fonts['tiny'] = load_font(["/Library/Fonts/Arial.ttf", "C:\\Windows\\Fonts\\arial.ttf"], 20)
    
    # OCR Font needs to be monospaced
    fonts['ocr'] = load_font(["/Library/Fonts/Andale Mono.ttf", "C:\\Windows\\Fonts\\consola.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"], 42)
    
    return fonts

def generate_invoice(index):
    img = Image.new('RGB', (IMAGE_WIDTH, IMAGE_HEIGHT), 'white')
    draw = ImageDraw.Draw(img)
    f = get_fonts()
    
    # ================= Data Generation =================
    
    # Randomized Seller Data
    seller_name = fake.company()
    seller_address_lines = [fake.street_address(), f"{random.randint(100, 999)} {random.randint(10, 99)} {fake.city()}"]
    seller_org = fake.ssn()
    seller_bg = f"{random.randint(1000, 9999)}-{random.randint(1000, 9999)}"
    seller_web = f"www.{fake.domain_name()}"
    
    # Recipient
    buyer_gender = random.choice(["M", "F"])
    buyer_first = fake.first_name_male() if buyer_gender == "M" else fake.first_name_female()
    buyer_last = fake.last_name()
    buyer_name = f"{buyer_first} {buyer_last}"
    buyer_address = fake.street_address()
    buyer_zip = f"{random.randint(100, 999)} {random.randint(10, 99)}"
    buyer_city = fake.city()
    
    # Dates
    today = datetime.date.today()
    invoice_date = fake.date_between(start_date='-1M', end_date='today')
    # Standard Swedish salary/bill payment day is often 27th-31st
    due_date = invoice_date + relativedelta(day=31) 
    
    period_start = invoice_date.replace(day=1)
    period_end = due_date
    period_str = f"{period_start} - {period_end}"
    
    # Member Number (Medlemsnr)
    member_nr = str(random.randint(1900000000, 2005000000)) # Fake SSN style
    
    # Randomized Amounts
    amount = round(random.uniform(150.00, 5000.00), 2)  # Random amount between 150-5000 kr
    amount_kr = str(int(amount))
    amount_ore = f"{int((amount % 1) * 100):02d}"
    
    # OCR Generation (Simulated logic)
    # Structure often: [Length][Reference][CheckDigit]
    ref_raw = str(random.randint(1000000000, 9999999999))
    ocr_display = ref_raw
    
    # ================= 1. HEADER & LOGO (Top) =================
    
    # Randomize position to reduce overfitting
    logo_x = random.randint(40, 90)
    logo_y = random.randint(40, 90)

    # Logo Area (Top Left)
    draw.text((logo_x, logo_y), seller_name, fill="black", font=f['header'])
    
    # ADDED: Explicit "FAKTURA" label for classification
    draw.text((IMAGE_WIDTH - 400, 80), "FAKTURA", fill="black", font=f['header'])

    # Return Address (Small, under logo)
    # Adjust relative to logo so it doesn't overlap
    y_ret = logo_y + 130
    draw.text((logo_x, y_ret), "Box 34, 623 11 Hemse", fill="black", font=f['tiny'])
    
    # Header Table (Top Right) - moved down to avoid overlap with logo
    # "Utskriftsdatum" | "Medlemsnr"
    x_header_table = 600
    y_header_table = 220
    
    draw.text((x_header_table, y_header_table), "Utskriftsdatum", fill="black", font=f['bold_med'])
    draw.text((x_header_table + 350, y_header_table), "Medlemsnr", fill="black", font=f['bold_med'])
    
    draw.text((x_header_table, y_header_table + 45), str(invoice_date), fill="black", font=f['regular'])
    draw.text((x_header_table + 350, y_header_table + 45), member_nr, fill="black", font=f['regular'])

    # Recipient Address Block (Window Envelope Position)
    y_addr = 520
    draw.text((100, y_addr), buyer_name, fill="black", font=f['regular'])
    draw.text((100, y_addr+40), buyer_address, fill="black", font=f['regular'])
    draw.text((100, y_addr+80), f"{buyer_zip} {buyer_city}", fill="black", font=f['regular'])

    # ================= SPECIFICATION TABLE =================
    
    y_spec = 750
    draw.text((60, y_spec), "SPECIFIKATION", fill="black", font=f['bold_med'])
    
    # Headers
    headers_y = y_spec + 50
    draw.text((60, headers_y), "Avseende", fill="black", font=f['small'])
    draw.text((320, headers_y), "Period", fill="black", font=f['small'])
    draw.text((650, headers_y), "Förfallodag", fill="black", font=f['small'])
    draw.text((850, headers_y), "Belopp", fill="black", font=f['small'])
    
    draw.line((60, headers_y + 35, 940, headers_y + 35), fill="black", width=1)
    
    # Row
    row_y = headers_y + 50
    draw.text((60, row_y), "Månadsavgift", fill="black", font=f['regular'])
    draw.text((300, row_y), period_str, fill="black", font=f['regular'])
    draw.text((600, row_y), str(due_date), fill="black", font=f['regular'])
    draw.text((800, row_y), f"{amount:.2f}", fill="black", font=f['regular'])
    
    # Total
    draw.line((60, row_y + 50, 940, row_y + 50), fill="black", width=1)
    draw.text((60, row_y + 60), "Att betala", fill="black", font=f['bold_med'])
    draw.text((800, row_y + 60), f"{amount:.2f}", fill="black", font=f['bold_med'])
    
    # Standard footer note
    note = "Det är viktigt att du betalar den summa som står på inbetalningskortet."
    draw.text((60, row_y + 120), note, fill="black", font=f['small'])

    # ================= PAYMENT SLIP (AVI) =================
    # Bottom 1/3rd section
    
    y_avi = IMAGE_HEIGHT - 450
    
    # Perforation Line (Dashed)
    for x in range(0, IMAGE_WIDTH, 20):
        draw.line((x, y_avi, x+10, y_avi), fill="gray", width=2)
    
    draw.text((40, y_avi + 15), "INBETALNING/GIRERING AVI", fill="black", font=f['small'])
    
    # Layout Grid Lines for Avi
    # Vertical divider
    draw.line((550, y_avi, 550, IMAGE_HEIGHT), fill="black", width=2)
    
    # --- LEFT SIDE (Payer Info) ---
    draw.text((60, y_avi + 60), "Betalningsavsändare", fill="black", font=f['tiny'])
    draw.text((60, y_avi + 90), buyer_name, fill="black", font=f['regular'])
    draw.text((60, y_avi + 125), buyer_address, fill="black", font=f['regular'])
    draw.text((60, y_avi + 160), f"{buyer_zip} {buyer_city}", fill="black", font=f['regular'])
    
    # --- RIGHT SIDE (Bank details) ---
    # [Source: 23]
    # Top box: Bankgiro info
    draw.text((570, y_avi + 60), "Till Bankgironr", fill="black", font=f['tiny'])
    draw.text((570, y_avi + 85), seller_bg, fill="black", font=f['bold_med'])
    
    draw.text((750, y_avi + 60), "Betalningsmottagare", fill="black", font=f['tiny'])
    draw.text((750, y_avi + 85), seller_name.upper(), fill="black", font=f['small'])
    
    # Amount Boxes (Kronor | Öre) [Source: 1]
    y_amount_box = y_avi + 150
    # Draw boxes
    draw.rectangle([570, y_amount_box, 850, y_amount_box + 80], outline="black", width=2) # Kronor
    draw.rectangle([850, y_amount_box, 950, y_amount_box + 80], outline="black", width=2) # Öre
    
    draw.text((580, y_amount_box + 10), "Kronor", fill="black", font=f['tiny'])
    draw.text((860, y_amount_box + 10), "öre", fill="black", font=f['tiny'])
    
    # Fill Amount
    draw.text((600, y_amount_box + 35), f"# {amount_kr}", fill="black", font=f['ocr'])
    draw.text((870, y_amount_box + 35), amount_ore, fill="black", font=f['ocr'])
    
    # OCR Box
    y_ocr_box = y_amount_box + 100
    draw.text((570, y_ocr_box), "OCR-nummer", fill="black", font=f['tiny'])
    draw.rectangle([570, y_ocr_box + 25, 950, y_ocr_box + 80], outline="black", width=1)
    draw.text((590, y_ocr_box + 35), ocr_display, fill="black", font=f['ocr'])

    # ================= OCR SCAN LINE =================
    # Bottom Machine Readable Zone
    
    bg_clean = seller_bg.replace("-", "")
    ocr_bottom_y = IMAGE_HEIGHT - 80
    
    # White background for OCR area
    draw.rectangle([0, ocr_bottom_y - 20, IMAGE_WIDTH, IMAGE_HEIGHT], fill="#FFFFFF")
    
    # Constructing the string based on Source 1 format
    # # OCR # Amount(ore) Code > BG # Code #
    ocr_line = f"# {ocr_display} # {amount_kr} {amount_ore} 1 > {bg_clean}#41#"
    
    draw.text((150, ocr_bottom_y), ocr_line, fill="black", font=f['ocr'])

    # ================= Save Data =================
    
    data = {}
    data['invoice_number'] = member_nr  # Using member nr as primary ID here
    data['date'] = str(invoice_date)
    data['due_date'] = str(due_date)
    data['total_amount'] = f"{amount:.2f}"
    data['ocr'] = ocr_display
    data['bankgiro'] = seller_bg
    data['seller'] = seller_name
    data['buyer'] = buyer_name

    filename = f"synthetic_se_avi_{index}.jpg"
    img.save(os.path.join(OUTPUT_DIR, filename))
    
    return filename, data

def main():
    ensure_directories()
    print(f"Generating {NUM_INVOICES} Swedish Avi-style invoices...")
    
    with open(CSV_PATH, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['File Name', 'Json Data'])
        
        for i in range(NUM_INVOICES):
            try:
                fname, invoice_data = generate_invoice(i)
                row_json = {"invoice": invoice_data}
                json_str = json.dumps(row_json, ensure_ascii=False)
                writer.writerow([fname, json_str])
                
                if (i + 1) % 5 == 0:
                    print(f"  ... {i+1} generated")
                    
            except Exception as e:
                print(f"Error generating invoice {i}: {e}")
                import traceback
                traceback.print_exc()

    print(f"Done! Saved to {CSV_PATH}")

if __name__ == "__main__":
    main()