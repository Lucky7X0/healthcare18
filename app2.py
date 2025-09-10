import streamlit as st
from PyPDF2 import PdfReader, PdfWriter
import io
import zipfile
import tempfile
import os

st.title("Patient PDF Splitter")

# Upload PDF
uploaded_file = st.file_uploader("Upload a PDF file", type="pdf")

if uploaded_file:
    reader = PdfReader(uploaded_file)
    num_pages = len(reader.pages)
    
    # Extract base name of uploaded file (without extension)
    base_name = os.path.splitext(uploaded_file.name)[0]
    
    # Keyword that marks the end of a patient report
    keyword = st.text_input("Enter the keyword that marks end of a patient report (e.g., 'End of Report'):")

    if keyword:
        patient_count = 0
        writer = PdfWriter()
        patient_pdfs = []

        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            writer.add_page(page)

            # If keyword found or last page, save current patient PDF
            if keyword.lower() in text.lower() or i == num_pages - 1:
                patient_count += 1
                pdf_bytes = io.BytesIO()
                writer.write(pdf_bytes)
                pdf_bytes.seek(0)
                patient_pdfs.append((f"patient_{patient_count}.pdf", pdf_bytes.read()))
                writer = PdfWriter()  # Reset for next patient

        # Create a temporary ZIP file for all patient PDFs
        with tempfile.NamedTemporaryFile(delete=False, suffix=".zip") as tmp:
            with zipfile.ZipFile(tmp, "w") as zip_file:
                for file_name, data in patient_pdfs:
                    zip_file.writestr(file_name, data)
            tmp_path = tmp.name

        # Provide download button for the ZIP
        with open(tmp_path, "rb") as f:
            st.download_button(
                label=f"Download All {patient_count} Patient PDFs",
                data=f,
                file_name=f"{base_name}_patients.zip",
                mime="application/zip"
            )

        st.success(f"Split completed! Total patients: {patient_count}")
