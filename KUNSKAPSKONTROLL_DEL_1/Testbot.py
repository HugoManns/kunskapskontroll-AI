# pip install streamlit google-generativeai pdf2image pillow

import streamlit as st
import google.generativeai as genai
from pdf2image import convert_from_bytes
from PIL import Image
import io
import os

# --- 1. Konfiguration ---
st.set_page_config(page_title="AI Kvitto-läsare", layout="centered")
st.title(" AI Kvitto-analys")
st.write("Ladda upp en PDF eller bild av en faktura så extraherar AI:n beloppet.")

# Hämta API-nyckel från secrets
if "GOOGLE_API_KEY" in st.secrets:
    genai.configure(api_key=st.secrets["GOOGLE_API_KEY"])
else:
    st.warning("Ingen API-nyckel hittades. Lägg till GOOGLE_API_KEY i .streamlit/secrets.toml")
    st.stop()

# --- 2. Filuppladdning ---
uploaded_file = st.file_uploader("Ladda upp faktura/kvitto", type=["pdf", "jpg", "png", "jpeg"])

def process_image_with_gemini(image_input):
    """Skickar bilden till Gemini för analys"""
    try:
        # Använd Gemini 2.5 Flash - nyaste versionen med bildstöd
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        prompt = """
        Analyze this image of a bill/receipt. 
        Extract the following information:
        1. The Company Name
        2. The Total Amount (including currency)
        3. The Date of the bill
        
        Return the answer in a clean, summarized format.
        """
        
        # Gemini tar emot en lista där vi kan blanda text och bilder
        response = model.generate_content([prompt, image_input])
        return response.text
        
    except Exception as e:
        return f"Error connecting to AI: {e}"

# --- 3. Huvudlogik ---
if uploaded_file is not None:
    
    image_to_process = None
    
    with st.spinner('Bearbetar filen...'):
        # Om det är en PDF -> Konvertera första sidan till bild
        if uploaded_file.type == "application/pdf":
            st.info("PDF-stöd kräver Poppler. Ladda gärna upp bilden direkt istället (.jpg/.png)")
            st.warning("För att aktivera PDF-stöd: Ladda ner Poppler från https://github.com/oschwaldp/poppler-windows/releases/ och lägg bin-mappen i PATH")
            # Skippa PDF-konvertering om Poppler saknas
            image_to_process = None
        
        # Om det redan är en bild -> Öppna direkt
        else:
            image_to_process = Image.open(uploaded_file)
            st.image(image_to_process, caption="Uppladdad bild", use_container_width=True)

    # --- 4. Skicka till AI ---
    if image_to_process:
        if st.button("Analysera med AI"):
            with st.spinner('AI läser av bilden...'):
                result = process_image_with_gemini(image_to_process)
                
                st.markdown("### Resultat")
                st.success("Analys klar!")
                st.write(result)