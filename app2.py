import streamlit as st
from PyPDF2 import PdfReader, PdfWriter
import io
import zipfile
import tempfile
import os
import re
from pdf2image import convert_from_bytes
import pytesseract

st.title("Patient PDF Splitter & Renamer (OCR-based)")

uploaded_file = st.file_uploader("Upload a PDF file", type="pdf")

if uploaded_file:
    reader = PdfReader(uploaded_file)
    num_pages = len(reader.pages)
    base_name = os.path.splitext(uploaded_file.name)[0]
    
    keyword = st.text_input("Enter the keyword that marks end of a patient report (e.g., 'End of Report'):")

    if keyword:
        # Step 1: Split PDF into numbered PDFs
        patient_count = 0
        writer = PdfWriter()
        temp_patient_pdfs = []

        for i, page in enumerate(reader.pages):
            writer.add_page(page)
            text = page.extract_text() or ""

            if keyword.lower() in text.lower() or i == num_pages - 1:
                patient_count += 1
                pdf_bytes = io.BytesIO()
                writer.write(pdf_bytes)
                pdf_bytes.seek(0)
                temp_patient_pdfs.append((f"patient_{patient_count}.pdf", pdf_bytes))
                writer = PdfWriter()

        st.success(f"Step 1 done: {patient_count} patient PDFs created.")

        # Step 2: OCR to extract patient name and rename
        with tempfile.TemporaryDirectory() as temp_dir:
            renamed_files = []

            for original_name, pdf_bytes in temp_patient_pdfs:
                # Convert first page to image
                images = convert_from_bytes(pdf_bytes.getvalue(), first_page=1, last_page=1)
                text_ocr = pytesseract.image_to_string(images[0])

                # Search for 'Name:' in OCR text
                patient_name = None
                for line in text_ocr.splitlines():
                    line = line.strip()
                    if line.lower().startswith("name:"):
                        patient_name = line.split(":", 1)[1].strip()
                        patient_name = re.sub(r'[\\/*?:"<>|]', "_", patient_name)
                        break

                if not patient_name:
                    patient_name = original_name.replace(".pdf", "")

                # Save renamed PDF
                pdf_reader = PdfReader(io.BytesIO(pdf_bytes.getvalue()))
                pdf_writer = PdfWriter()
                for page in pdf_reader.pages:
                    pdf_writer.add_page(page)

                new_path = os.path.join(temp_dir, f"{patient_name}.pdf")
                with open(new_path, "wb") as f_out:
                    pdf_writer.write(f_out)
                renamed_files.append(new_path)

            # Step 3: Zip renamed PDFs
            zip_path = os.path.join(temp_dir, f"{base_name}_patients_renamed.zip")
            with zipfile.ZipFile(zip_path, "w") as zipf:
                for file_path in renamed_files:
                    zipf.write(file_path, os.path.basename(file_path))

            # Step 4: Download button
            with open(zip_path, "rb") as f:
                st.download_button(
                    label="Download ZIP of Renamed PDFs",
                    data=f,
                    file_name=f"{base_name}_patients_renamed.zip",
                    mime="application/zip"
                )

        st.success("All PDFs renamed and zipped successfully.")
