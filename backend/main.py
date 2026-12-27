
import os
import re
import json
from io import BytesIO

import fitz
import pytesseract

from PIL import Image, ImageOps

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Form,
    HTTPException
)

from fastapi.middleware.cors import CORSMiddleware

from database import (
    initialize_database,
    add_student,
    add_document,
    get_eligible_scholarships,
    get_all_students,
    get_all_documents,
    get_database_stats
)


# =========================================================
# 1. APPLICATION CONFIGURATION
# =========================================================

app = FastAPI(
    title="ScholarSaathi AI",
    description=(
        "AI-powered scholarship and document assistance "
        "for Madhya Pradesh students."
    ),
    version="4.2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

initialize_database()


# =========================================================
# 2. TESSERACT CONFIGURATION
# =========================================================

TESSERACT_PATH = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

if os.path.exists(TESSERACT_PATH):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH


# =========================================================
# 3. DOCUMENT CONFIGURATION
# =========================================================

ALLOWED_DOCUMENTS = [
    "Income Certificate",
    "Caste Certificate",
    "10th/12th Marksheet",
    "Aadhaar Card",
    "Domicile Certificate"
]

ALLOWED_EXTENSIONS = [
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png"
]

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_DOCUMENTS = 5


# =========================================================
# 4. DOCUMENT TYPE PARSER
# =========================================================

def parse_document_types(
    document_types: str,
    file_count: int
):

    value = document_types.strip()

    if not value:
        raise HTTPException(
            status_code=400,
            detail="Please provide document types."
        )

    try:

        parsed = json.loads(value)

        if isinstance(parsed, list):
            selected_types = parsed

        elif isinstance(parsed, str):
            selected_types = [parsed]

        else:
            raise HTTPException(
                status_code=400,
                detail="Document types must be a JSON array or text."
            )

    except json.JSONDecodeError:

        selected_types = [
            item.strip()
            for item in value.split(",")
            if item.strip()
        ]

    selected_types = [
        str(item).strip()
        for item in selected_types
    ]

    if len(selected_types) != file_count:

        raise HTTPException(
            status_code=400,
            detail=(
                f"You uploaded {file_count} files but provided "
                f"{len(selected_types)} document types."
            )
        )

    invalid_types = [
        item
        for item in selected_types
        if item not in ALLOWED_DOCUMENTS
    ]

    if invalid_types:

        raise HTTPException(
            status_code=400,
            detail=f"Invalid document types: {invalid_types}"
        )

    return selected_types


# =========================================================
# 5. FILE VALIDATION
# =========================================================

async def validate_file(file: UploadFile):

    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="A file has no filename."
        )

    extension = os.path.splitext(
        file.filename
    )[1].lower()

    if extension not in ALLOWED_EXTENSIONS:

        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format: {extension}"
        )

    file_bytes = await file.read()

    if not file_bytes:

        raise HTTPException(
            status_code=400,
            detail=f"{file.filename} is empty."
        )

    if len(file_bytes) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=400,
            detail=f"{file.filename} exceeds the 10 MB limit."
        )

    await file.seek(0)

    return file_bytes


# =========================================================
# 6. OCR AND TEXT EXTRACTION
# =========================================================

def extract_text_from_file(
    file_bytes: bytes,
    filename: str
):

    extension = os.path.splitext(
        filename
    )[1].lower()

    try:

        # IMAGE OCR
        if extension in [".jpg", ".jpeg", ".png"]:

            image = Image.open(
                BytesIO(file_bytes)
            )

            image = ImageOps.grayscale(image)

            text = pytesseract.image_to_string(
                image,
                lang="eng"
            )

        # PDF TEXT EXTRACTION
        elif extension == ".pdf":

            pdf = fitz.open(
                stream=file_bytes,
                filetype="pdf"
            )

            if len(pdf) > 20:

                pdf.close()

                raise HTTPException(
                    status_code=400,
                    detail="PDF cannot contain more than 20 pages."
                )

            extracted_pages = []

            for page in pdf:

                page_text = page.get_text(
                    "text"
                ).strip()

                # OCR scanned PDF pages.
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

                extracted_pages.append(page_text)

            text = "\n".join(extracted_pages)

            pdf.close()

        else:

            raise HTTPException(
                status_code=400,
                detail="Unsupported document format."
            )

        if not text.strip():

            raise HTTPException(
                status_code=400,
                detail=f"No readable text found in {filename}."
            )

        return text

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"OCR extraction failed: {str(error)}"
        )


# =========================================================
# 7. STUDENT INFORMATION EXTRACTION
# =========================================================

def extract_student_details(
    text: str,
    document_type: str
):

    details = {
        "name": None,
        "date_of_birth": None,
        "income": None,
        "category": None,
        "percentage": None,
        "aadhaar_masked": None,
        "state": None,
        "district": None,
        "education_level": None,
        "gender": None
    }

    text = re.sub(
        r"\s+",
        " ",
        text
    )

    # -----------------------------------------------------
    # NAME
    # -----------------------------------------------------

    name_patterns = [
        r"(?i)(?:Student Name|Name of Student|Name)\s*[:\-]?\s*([A-Za-z]+(?:\s+[A-Za-z]+){1,3}?)(?=\s+(?:DOB|Date of Birth|Father|Mother|Address|Gender|Annual\s+Family(?:\s+Income)?|Annual\s+Income|Family\s+Income|Income|Category|Caste)\b|[,;]|\d|$)",

        r"(?:नाम)\s*[:\-]?\s*([A-Za-z ]{3,60})"
    ]

    for pattern in name_patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            name = match.group(1).strip()

            if name:

                details["name"] = name
                break

    # -----------------------------------------------------
    # DATE OF BIRTH
    # -----------------------------------------------------

    dob_patterns = [
        r"(?:DOB|Date of Birth|Birth Date)\s*[:\-]?\s*(\d{2}[/-]\d{2}[/-]\d{4})",

        r"\b(\d{2}/\d{2}/\d{4})\b"
    ]

    for pattern in dob_patterns:

        match = re.search(
            pattern,
            text,
            re.IGNORECASE
        )

        if match:

            details["date_of_birth"] = match.group(1)
            break

    # -----------------------------------------------------
    # ANNUAL INCOME
    # -----------------------------------------------------

    income_match = re.search(
        r"(?:Annual Family Income|Annual Income|Family Income|Income)\s*[:\-]?\s*(?:Rs\.?|INR|₹)?\s*([\d,]+)",
        text,
        re.IGNORECASE
    )

    if income_match:

        details["income"] = int(
            income_match.group(1).replace(",", "")
        )

    # -----------------------------------------------------
    # CATEGORY
    # -----------------------------------------------------

    category_match = re.search(
        r"(?:Category|Caste|Social Category)\s*[:\-]?\s*(SC/ST/OBC|SC/ST|SC|ST|OBC|GENERAL|EWS)",
        text,
        re.IGNORECASE
    )

    if category_match:

        details["category"] = (
            category_match.group(1).upper()
        )

    # -----------------------------------------------------
    # PERCENTAGE
    # -----------------------------------------------------

    percentage_match = re.search(
        r"(?:Percentage|Marks Percentage|Total Percentage|Result)\s*[:\-]?\s*(\d{1,3}(?:\.\d+)?)\s*%",
        text,
        re.IGNORECASE
    )

    if percentage_match:

        percentage = float(
            percentage_match.group(1)
        )

        if 0 <= percentage <= 100:
            details["percentage"] = percentage

    # -----------------------------------------------------
    # AADHAAR - STORE ONLY MASKED VALUE
    # -----------------------------------------------------

    masked_match = re.search(
        r"\bX{4}[-\s]?X{4}[-\s]?(\d{4})\b",
        text,
        re.IGNORECASE
    )

    if masked_match:

        last_four = masked_match.group(1)

        details["aadhaar_masked"] = (
            f"XXXX-XXXX-{last_four}"
        )

    else:

        aadhaar_match = re.search(
            r"(?<!\d)(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})(?!\d)",
            text
        )

        if aadhaar_match:

            last_four = aadhaar_match.group(3)

            details["aadhaar_masked"] = (
                f"XXXX-XXXX-{last_four}"
            )

    # -----------------------------------------------------
    # STATE
    # -----------------------------------------------------

    if re.search(
        r"Madhya Pradesh|\bMP\b",
        text,
        re.IGNORECASE
    ):

        details["state"] = "Madhya Pradesh"

    # -----------------------------------------------------
    # DISTRICT
    # -----------------------------------------------------

    districts = [
        "Bhopal",
        "Indore",
        "Jabalpur",
        "Gwalior",
        "Ujjain",
        "Sagar",
        "Rewa",
        "Satna",
        "Dewas",
        "Ratlam"
    ]

    for district in districts:

        if re.search(
            rf"\b{re.escape(district)}\b",
            text,
            re.IGNORECASE
        ):

            details["district"] = district
            break

    # -----------------------------------------------------
    # GENDER
    # -----------------------------------------------------

    gender_match = re.search(
        r"\bGender\s*[:\-]?\s*(Male|Female|Other)\b",
        text,
        re.IGNORECASE
    )

    if gender_match:

        details["gender"] = (
            gender_match.group(1).upper()
        )

    # -----------------------------------------------------
    # EDUCATION LEVEL
    # -----------------------------------------------------

    education_patterns = [
        (r"\bPost[\s-]?Matric\b", "Post Matric"),
        (r"\bUndergraduate\b", "Undergraduate"),
        (r"\bGraduate\b", "Graduate"),
        (r"\bPostgraduate\b", "Postgraduate"),
        (r"\bClass\s*12\b", "Class 12"),
        (r"\bClass\s*10\b", "Class 10")
    ]

    for pattern, level in education_patterns:

        if re.search(
            pattern,
            text,
            re.IGNORECASE
        ):

            details["education_level"] = level
            break

    return details


# =========================================================
# 8. DOCUMENT CONSISTENCY VERIFICATION
# =========================================================

def verify_documents(documents):

    fields = [
        "name",
        "date_of_birth",
        "income",
        "category",
        "percentage",
        "aadhaar_masked",
        "state",
        "district"
    ]

    results = []

    for field in fields:

        values = []

        for document in documents:

            value = document["student_details"].get(
                field
            )

            if value is not None:

                values.append({
                    "document_type": document["document_type"],
                    "value": value
                })

        unique_values = list({
            str(item["value"])
            for item in values
        })

        if not values:

            status = "missing"

            message = (
                "This information was not extracted."
            )

        elif (
            len(unique_values) == 1
            and len(values) >= 2
        ):

            status = "matched"

            message = (
                "Information matches across uploaded documents."
            )

        elif len(unique_values) > 1:

            status = "mismatch"

            message = (
                "Different values found. Manual review required."
            )

        else:

            status = "review"

            message = (
                "Found in one document. Manual review recommended."
            )

        results.append({
            "field": field,
            "status": status,
            "message": message,
            "values": values
        })

    return results


# =========================================================
# 9. COMBINE STUDENT DETAILS
# =========================================================

def combine_student_details(documents):

    fields = [
        "name",
        "date_of_birth",
        "income",
        "category",
        "percentage",
        "aadhaar_masked",
        "state",
        "district",
        "education_level",
        "gender"
    ]

    combined = {
        field: None
        for field in fields
    }

    for document in documents:

        details = document["student_details"]

        for field in fields:

            if (
                combined[field] is None
                and details.get(field) is not None
            ):

                combined[field] = details[field]

    return combined


# =========================================================
# 10. SAVE STUDENT AND DOCUMENTS
# =========================================================

def save_student_records(
    documents,
    details
):

    student_id = add_student(
        full_name=(
            details["name"] or "Name not extracted"
        ),
        category=details["category"],
        annual_income=details["income"],
        marks_percentage=details["percentage"],
        domicile_state=details["state"]
    )

    saved_documents = []

    for document in documents:

        doc_type = document["document_type"]

        masked_number = (
            details["aadhaar_masked"]
            if doc_type == "Aadhaar Card"
            else None
        )

        document_id = add_document(
            student_id,
            doc_type,
            masked_number
        )

        saved_documents.append({
            "document_id": document_id,
            "document_type": doc_type,
            "status": "pending_manual_review"
        })

    return student_id, saved_documents


# =========================================================
# 11. SCHOLARSHIP MATCHING
# =========================================================

def find_scholarship_matches(details):

    income = details.get("income")
    marks = details.get("percentage")
    category = details.get("category")

    domicile = details.get("state")
    education_level = details.get("education_level")
    gender = details.get("gender")

    if not category:
        category = "UNKNOWN"

    try:

        matches = get_eligible_scholarships(
            category=category,
            annual_income=income,
            marks_percentage=marks,
            domicile_state=domicile,
            education_level=education_level,
            gender=gender
        )

        return matches or []

    except Exception as error:

        print(
            "Scholarship matching error:",
            repr(error)
        )

        return []


# =========================================================
# 12. BASIC APPLICATION ROUTES
# =========================================================

@app.get("/")
def home():

    return {
        "success": True,
        "project": "ScholarSaathi AI",
        "version": "4.2.0",
        "message": "Scholarship assistance API is running."
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "ocr_available": os.path.exists(TESSERACT_PATH)
    }


# =========================================================
# 13. SINGLE DOCUMENT UPLOAD
# =========================================================

@app.post("/upload-document")
async def upload_document(
    file: UploadFile = File(...),
    document_type: str = Form(
        "10th/12th Marksheet"
    )
):

    if document_type not in ALLOWED_DOCUMENTS:

        raise HTTPException(
            status_code=400,
            detail="Invalid document type."
        )

    file_bytes = await validate_file(file)

    extracted_text = extract_text_from_file(
        file_bytes,
        file.filename
    )

    details = extract_student_details(
        extracted_text,
        document_type
    )

    return {
        "success": True,
        "filename": file.filename,
        "document_type": document_type,
        "extracted_text_available": True,
        "student_details": details,
        "notice": (
            "Extraction is preliminary and requires manual review."
        )
    }


# =========================================================
# 14. MULTIPLE DOCUMENT VERIFICATION
# =========================================================

@app.post("/verify-documents")
async def verify_uploaded_documents(
    files: list[UploadFile] = File(...),
    document_types: str = Form(...),
    education_level: str | None = Form(None),
    gender: str | None = Form(None)
):

    if not files:

        raise HTTPException(
            status_code=400,
            detail="Please upload at least one document."
        )

    if len(files) > MAX_DOCUMENTS:

        raise HTTPException(
            status_code=400,
            detail=(
                f"You can upload a maximum of "
                f"{MAX_DOCUMENTS} documents."
            )
        )

    selected_types = parse_document_types(
        document_types,
        len(files)
    )

    processed_documents = []

    try:

        # PROCESS EACH DOCUMENT
        for file, doc_type in zip(
            files,
            selected_types
        ):

            file_bytes = await validate_file(file)

            extracted_text = extract_text_from_file(
                file_bytes,
                file.filename
            )

            student_details = extract_student_details(
                extracted_text,
                doc_type
            )

            processed_documents.append({
                "filename": file.filename,
                "document_type": doc_type,
                "student_details": student_details
            })

        # VERIFY DOCUMENT INFORMATION
        verification_results = verify_documents(
            processed_documents
        )

        # COMBINE STUDENT DETAILS
        combined_details = combine_student_details(
            processed_documents
        )

        # APPLY OPTIONAL PROFILE INFORMATION
        if education_level and education_level.strip():

            combined_details["education_level"] = (
                education_level.strip()
            )

        if gender and gender.strip():

            normalized_gender = gender.strip().upper()

            if normalized_gender in [
                "MALE",
                "FEMALE",
                "OTHER"
            ]:

                combined_details["gender"] = (
                    normalized_gender
                )

        # SAVE TO DATABASE
        student_id, saved_documents = save_student_records(
            processed_documents,
            combined_details
        )

        # SCHOLARSHIP MATCHING
        scholarship_matches = find_scholarship_matches(
            combined_details
        )

        matched_count = sum(
            1
            for item in verification_results
            if item["status"] == "matched"
        )

        mismatch_count = sum(
            1
            for item in verification_results
            if item["status"] == "mismatch"
        )

        return {
            "success": True,

            "message": (
                "Documents processed and saved successfully."
            ),

            "student_id": student_id,

            "documents_processed": len(
                processed_documents
            ),

            "documents": processed_documents,

            "saved_documents": saved_documents,

            "student_details": combined_details,

            "verification": verification_results,

            "summary": {
                "total_checks": len(
                    verification_results
                ),
                "matched": matched_count,
                "mismatches": mismatch_count,
                "manual_review_required": True
            },

            "scholarships": scholarship_matches,

            "eligible_scholarships": scholarship_matches,

            "scholarship_matches": scholarship_matches,

            "notice": (
                "OCR and consistency checks are preliminary only. "
                "They do not establish certificate authenticity "
                "or official scholarship eligibility. "
                "Manual review is required."
            )
        }

    except HTTPException:
        raise

    except Exception as error:

        print(
            "Document processing error:",
            repr(error)
        )

        raise HTTPException(
            status_code=500,
            detail=f"Processing failed: {str(error)}"
        )


# =========================================================
# 15. ADMIN DASHBOARD APIs
# =========================================================
@app.get("/scholarships/match")
def match_scholarships(
    category: str,
    annual_income: float,
    marks_percentage: float,
    domicile_state: str = "Madhya Pradesh",
    education_level: str = "Undergraduate",
    gender: str = "ALL"
):
    try:
        matches = get_eligible_scholarships(
            category=category,
            annual_income=annual_income,
            marks_percentage=marks_percentage,
            domicile_state=domicile_state,
            education_level=education_level,
            gender=gender
        )

        return {
            "success": True,
            "total_matches": len(matches),
            "scholarships": matches
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    
@app.get("/admin/stats")
def admin_stats():

    return get_database_stats()


@app.get("/admin/students")
def admin_students():

    students = get_all_students()

    return {
        "total": len(students),
        "students": students
    }


@app.get("/admin/documents")
def admin_documents():

    documents = get_all_documents()

    return {
        "total": len(documents),
        "documents": documents
    }


# =========================================================
# 16. RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        reload=True
    )
