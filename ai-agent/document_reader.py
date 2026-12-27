
import re
from io import BytesIO
from pathlib import Path

import fitz
import pytesseract
from PIL import Image, ImageOps


# =====================================================
# CONFIGURATION
# =====================================================

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

if Path(TESSERACT_PATH).exists():
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png"
}

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PDF_PAGES = 20


# =====================================================
# TEXT CLEANING
# =====================================================

def clean_text(text):

    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return text.strip()


# =====================================================
# DOCUMENT TEXT EXTRACTION
# =====================================================

def extract_text(file_bytes, filename):

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            "Only PDF, JPG, JPEG and PNG files are supported."
        )

    if not file_bytes:
        raise ValueError("Uploaded document is empty.")

    if len(file_bytes) > MAX_FILE_SIZE:
        raise ValueError("Document size must be below 10 MB.")

    # IMAGE OCR

    if extension in {".jpg", ".jpeg", ".png"}:

        try:

            image = Image.open(BytesIO(file_bytes))
            image = ImageOps.exif_transpose(image)
            image = image.convert("RGB")

            text = pytesseract.image_to_string(
                image,
                lang="eng"
            )

            return clean_text(text)

        except Exception as error:

            raise ValueError(
                f"Image reading failed: {error}"
            )

    # PDF EXTRACTION

    if extension == ".pdf":

        try:

            pdf = fitz.open(
                stream=file_bytes,
                filetype="pdf"
            )

            pages_text = []

            try:

                if len(pdf) > MAX_PDF_PAGES:
                    raise ValueError(
                        "PDF cannot contain more than 20 pages."
                    )

                for page in pdf:

                    # First try normal PDF text extraction.

                    page_text = page.get_text("text").strip()

                    # If scanned, use OCR.

                    if not page_text:

                        pix = page.get_pixmap(
                            matrix=fitz.Matrix(2, 2),
                            alpha=False
                        )

                        image = Image.open(
                            BytesIO(pix.tobytes("png"))
                        )

                        page_text = pytesseract.image_to_string(
                            image,
                            lang="eng"
                        )

                    pages_text.append(page_text)

            finally:

                pdf.close()

            return clean_text(
                "\n".join(pages_text)
            )

        except Exception as error:

            raise ValueError(
                f"PDF reading failed: {error}"
            )


# =====================================================
# REGEX HELPER
# =====================================================

def find_match(pattern, text):

    match = re.search(
        pattern,
        text,
        re.IGNORECASE
    )

    if match:
        return match.group(1).strip()

    return None


# =====================================================
# STUDENT INFORMATION EXTRACTION
# =====================================================

def extract_student_details(text, document_type=None):

    details = {
        "name": None,
        "income": None,
        "category": None,
        "percentage": None,
        "date_of_birth": None,
        "aadhaar_masked": None,
        "state": None,
        "district": None
    }

    # STUDENT NAME

    name = find_match(
        r"(?:Student Name|Applicant Name|Name of Student|Name)"
        r"\s*[:\-]\s*([A-Za-z][A-Za-z .'-]{1,59})",
        text
    )

    if name:
        details["name"] = name.strip(" .-")


    # DATE OF BIRTH

    dob = find_match(
        r"(?:Date of Birth|DOB|Birth Date)"
        r"\s*[:\-]?\s*(\d{1,2}[/-]\d{1,2}[/-]\d{4})",
        text
    )

    if dob:
        details["date_of_birth"] = dob


    # INCOME CERTIFICATE

    if document_type in (None, "Income Certificate"):

        income = find_match(
            r"(?:Annual Family Income|Family Income|Annual Income|Income)"
            r"\s*[:\-]?\s*(?:Rs\.?|INR|₹)?\s*([\d,]+)",
            text
        )

        if income:

            try:
                details["income"] = int(
                    income.replace(",", "")
                )
            except ValueError:
                pass


    # CASTE CERTIFICATE

    if document_type in (None, "Caste Certificate"):

        category = find_match(
            r"(?:Category|Caste|Social Category)"
            r"\s*[:\-]\s*(General|OBC|SC|ST|Minority)",
            text
        )

        if category:
            details["category"] = category.upper()


    # MARKSHEET

    if document_type in (None, "10th/12th Marksheet"):

        percentage = find_match(
            r"(?:Percentage|Aggregate Percentage|Marks Percentage)"
            r"\s*[:\-]?\s*(\d+(?:\.\d+)?)\s*%?",
            text
        )

        if percentage:

            try:

                value = float(percentage)

                if 0 <= value <= 100:
                    details["percentage"] = value

            except ValueError:
                pass


    # AADHAAR - MASKED OUTPUT ONLY

    if document_type in (None, "Aadhaar Card"):

        aadhaar = re.search(
            r"(?<!\d)(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})(?!\d)",
            text
        )

        if aadhaar:

            details["aadhaar_masked"] = (
                "XXXX-XXXX-" + aadhaar.group(3)
            )


    # DOMICILE CERTIFICATE

    if document_type in (None, "Domicile Certificate"):

        state = find_match(
            r"(?:State|State Name)\s*[:\-]\s*([A-Za-z ]+)",
            text
        )

        district = find_match(
            r"(?:District|District Name)\s*[:\-]\s*([A-Za-z ]+)",
            text
        )

        if state:
            details["state"] = state.strip()

        if district:
            details["district"] = district.strip()

    return details


# =====================================================
# DOCUMENT CONSISTENCY VERIFICATION
# =====================================================

def verify_documents(documents):

    fields = [
        "name",
        "date_of_birth",
        "income",
        "category",
        "percentage",
        "state",
        "district"
    ]

    checks = []

    for field in fields:

        values = []

        for document in documents:

            value = document["details"].get(field)

            if value is not None:

                values.append({
                    "document": document["document_type"],
                    "value": value
                })

        if not values:

            status = "missing"
            message = "Information was not extracted."

        elif len(values) == 1:

            status = "review"
            message = "Information found in one document only."

        else:

            unique_values = {
                str(item["value"]).strip().lower()
                for item in values
            }

            if len(unique_values) == 1:

                status = "matched"
                message = "Extracted information matches."

            else:

                status = "mismatch"
                message = "Different values found. Manual review required."

        checks.append({
            "field": field,
            "status": status,
            "message": message,
            "values": values
        })

    return checks
