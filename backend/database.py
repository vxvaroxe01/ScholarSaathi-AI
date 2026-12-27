
import sqlite3
import json
from pathlib import Path


# ==================================================
# DATABASE PATHS
# ==================================================

DB_PATH = Path(__file__).resolve().parent / "scholarsaathi.db"

SCHOLARSHIP_JSON = (
    DB_PATH.parent.parent / "data" / "scholarships.json"
)


# ==================================================
# DATABASE CONNECTION
# ==================================================

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ==================================================
# DATABASE INITIALIZATION AND MIGRATION
# ==================================================

def initialize_database():
    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (
                student_id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                category TEXT,
                annual_income INTEGER,
                marks_percentage REAL,
                domicile_state TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                document_id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                doc_type TEXT NOT NULL,
                doc_number TEXT,
                is_verified INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id)
                    REFERENCES students(student_id)
                    ON DELETE CASCADE
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS scholarships (
                scholarship_id INTEGER PRIMARY KEY AUTOINCREMENT,
                scholarship_name TEXT NOT NULL,
                eligible_category TEXT DEFAULT 'ALL',
                max_income INTEGER,
                min_marks REAL,
                education_level TEXT,
                official_source TEXT,
                last_checked DATE
            )
        """)

        # Safely add new columns to existing databases.
        existing_columns = {
            row["name"]
            for row in cursor.execute(
                "PRAGMA table_info(scholarships)"
            ).fetchall()
        }

        new_columns = {
            "provider": "TEXT",
            "amount": "TEXT",
            "deadline": "TEXT",
            "domicile": "TEXT",
            "gender": "TEXT DEFAULT 'ALL'",
            "steps_guide": "TEXT",
            "source_status": "TEXT DEFAULT 'Needs verification'"
        }

        for column, data_type in new_columns.items():
            if column not in existing_columns:
                cursor.execute(
                    f"""
                    ALTER TABLE scholarships
                    ADD COLUMN {column} {data_type}
                    """
                )

        conn.commit()

        print("Database initialized successfully!")

    finally:
        conn.close()


# ==================================================
# ADD STUDENT
# ==================================================

def add_student(
    full_name,
    category,
    annual_income,
    marks_percentage,
    domicile_state
):
    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO students (
                full_name,
                category,
                annual_income,
                marks_percentage,
                domicile_state
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            full_name,
            category,
            annual_income,
            marks_percentage,
            domicile_state
        ))

        student_id = cursor.lastrowid
        conn.commit()

        return student_id

    finally:
        conn.close()


# ==================================================
# ADD DOCUMENT
# ==================================================

def add_document(student_id, doc_type, doc_number=None):
    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO documents (
                student_id,
                doc_type,
                doc_number,
                is_verified
            )
            VALUES (?, ?, ?, 0)
        """, (
            student_id,
            doc_type,
            doc_number
        ))

        document_id = cursor.lastrowid
        conn.commit()

        return document_id

    finally:
        conn.close()


# ==================================================
# GET SINGLE STUDENT
# ==================================================

def get_student(student_id):
    conn = get_connection()

    try:
        row = conn.execute("""
            SELECT *
            FROM students
            WHERE student_id = ?
        """, (student_id,)).fetchone()

        return dict(row) if row else None

    finally:
        conn.close()


# ==================================================
# GET STUDENT DOCUMENTS
# ==================================================

def get_student_documents(student_id):
    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT *
            FROM documents
            WHERE student_id = ?
        """, (student_id,)).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


# ==================================================
# GET ALL STUDENTS
# ==================================================

def get_all_students():
    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT
                s.student_id,
                s.full_name,
                s.category,
                s.annual_income,
                s.marks_percentage,
                s.domicile_state,
                s.created_at,
                COUNT(d.document_id) AS total_documents

            FROM students s

            LEFT JOIN documents d
                ON s.student_id = d.student_id

            GROUP BY s.student_id

            ORDER BY s.student_id DESC
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


# ==================================================
# GET ALL DOCUMENTS
# ==================================================

def get_all_documents():
    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT *
            FROM documents
            ORDER BY document_id DESC
        """).fetchall()

        return [dict(row) for row in rows]

    finally:
        conn.close()


# ==================================================
# DATABASE STATISTICS
# ==================================================

def get_database_stats():
    conn = get_connection()

    try:
        total_students = conn.execute(
            "SELECT COUNT(*) FROM students"
        ).fetchone()[0]

        total_documents = conn.execute(
            "SELECT COUNT(*) FROM documents"
        ).fetchone()[0]

        verified_documents = conn.execute("""
            SELECT COUNT(*)
            FROM documents
            WHERE is_verified = 1
        """).fetchone()[0]

        pending_documents = conn.execute("""
            SELECT COUNT(*)
            FROM documents
            WHERE is_verified = 0
        """).fetchone()[0]

        total_scholarships = conn.execute(
            "SELECT COUNT(*) FROM scholarships"
        ).fetchone()[0]

        return {
            "total_students": total_students,
            "total_documents": total_documents,
            "verified_documents": verified_documents,
            "pending_documents": pending_documents,
            "total_scholarships": total_scholarships
        }

    finally:
        conn.close()


# ==================================================
# IMPORT SCHOLARSHIPS FROM JSON
# ==================================================

def import_scholarships_from_json():

    if not SCHOLARSHIP_JSON.exists():
        raise FileNotFoundError(
            f"Scholarship JSON not found: {SCHOLARSHIP_JSON}"
        )

    with open(
        SCHOLARSHIP_JSON,
        "r",
        encoding="utf-8"
    ) as file:
        scholarships = json.load(file)

    if not isinstance(scholarships, list):
        raise ValueError(
            "Scholarship JSON must contain a list."
        )

    conn = get_connection()

    imported = 0
    updated = 0
    skipped = 0

    try:
        cursor = conn.cursor()

        for item in scholarships:

            if not isinstance(item, dict):
                skipped += 1
                continue

            # JSON supports both category field names.
            scholarship_category = (
                item.get("eligible_category")
                or item.get("category")
            )

            if not item.get("title") or not scholarship_category:
                skipped += 1
                continue

            values = (
                item["title"],
                scholarship_category,
                item.get("max_income"),
                item.get("min_marks"),
                item.get("education_level"),
                item.get("official_source"),
                item.get("last_checked"),
                item.get("provider"),
                item.get("amount"),
                item.get("deadline"),
                item.get("domicile"),
                item.get("gender", "ALL"),
                item.get("steps_guide"),
                item.get(
                    "source_status",
                    "Needs verification"
                )
            )

            existing = cursor.execute("""
                SELECT scholarship_id
                FROM scholarships
                WHERE scholarship_name = ?
            """, (item["title"],)).fetchone()

            if existing:

                cursor.execute("""
                    UPDATE scholarships SET

                        eligible_category = ?,
                        max_income = ?,
                        min_marks = ?,
                        education_level = ?,
                        official_source = ?,
                        last_checked = ?,
                        provider = ?,
                        amount = ?,
                        deadline = ?,
                        domicile = ?,
                        gender = ?,
                        steps_guide = ?,
                        source_status = ?

                    WHERE scholarship_id = ?
                """, (
                    *values[1:],
                    existing["scholarship_id"]
                ))

                updated += 1

            else:

                cursor.execute("""
                    INSERT INTO scholarships (
                        scholarship_name,
                        eligible_category,
                        max_income,
                        min_marks,
                        education_level,
                        official_source,
                        last_checked,
                        provider,
                        amount,
                        deadline,
                        domicile,
                        gender,
                        steps_guide,
                        source_status
                    )
                    VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?
                    )
                """, values)

                imported += 1

        conn.commit()

        return {
            "imported": imported,
            "updated": updated,
            "skipped": skipped,
            "total_in_json": len(scholarships)
        }

    finally:
        conn.close()


# ==================================================
# GET ELIGIBLE / POTENTIAL SCHOLARSHIPS
# ==================================================

def get_eligible_scholarships(
    category,
    annual_income,
    marks_percentage,
    domicile_state=None,
    education_level=None,
    gender=None
):

    conn = get_connection()

    try:
        rows = conn.execute("""
            SELECT *
            FROM scholarships
            ORDER BY scholarship_id
        """).fetchall()

        results = []

        student_category = (
            (category or "").strip().upper()
        )

        student_domicile = (
            (domicile_state or "").strip().lower()
        )

        student_gender = (
            (gender or "").strip().upper()
        )

        student_education = (
            (education_level or "").strip().lower()
        )

        for row in rows:

            scholarship = dict(row)

            # Category matching.
            allowed_categories = [
                value.strip().upper()
                for value in (
                    scholarship["eligible_category"] or "ALL"
                ).split("/")
            ]

            if (
                "ALL" not in allowed_categories
                and student_category not in allowed_categories
            ):
                continue

            # Income filtering.
            if (
                scholarship["max_income"] is not None
                and annual_income is not None
                and annual_income > scholarship["max_income"]
            ):
                continue

            # Marks filtering.
            if (
                scholarship["min_marks"] is not None
                and marks_percentage is not None
                and marks_percentage < scholarship["min_marks"]
            ):
                continue

            # Domicile filtering.
            required_domicile = (
                scholarship.get("domicile") or ""
            ).strip().lower()

            if (
                required_domicile
                and student_domicile
                and required_domicile != student_domicile
            ):
                continue

            # Gender filtering.
            required_gender = (
                scholarship.get("gender") or "ALL"
            ).strip().upper()

            if (
                required_gender != "ALL"
                and student_gender
                and required_gender != student_gender
            ):
                continue

            # Education filtering.
            required_education = (
                scholarship.get("education_level") or ""
            ).strip().lower()

            if (
                required_education
                and student_education
                and required_education != student_education
            ):
                continue

            # Identify missing information.
            missing_information = []

            if annual_income is None:
                missing_information.append("annual_income")

            if marks_percentage is None:
                missing_information.append("marks_percentage")

            if not student_category:
                missing_information.append("category")

            if required_domicile and not student_domicile:
                missing_information.append("domicile")

            if (
                required_gender != "ALL"
                and not student_gender
            ):
                missing_information.append("gender")

            if required_education and not student_education:
                missing_information.append("education_level")

            if scholarship["max_income"] is None:
                missing_information.append(
                    "income_criteria_confirmation"
                )

            if scholarship["min_marks"] is None:
                missing_information.append(
                    "marks_criteria_confirmation"
                )

            scholarship["missing_information"] = (
                missing_information
            )

            # Never claim confirmed eligibility.
            if (
                missing_information
                or scholarship.get("source_status") != "Verified"
            ):
                scholarship["eligibility_status"] = (
                    "needs_manual_review"
                )
            else:
                scholarship["eligibility_status"] = (
                    "potential_match"
                )

            results.append(scholarship)

        return results

    finally:
        conn.close()


# ==================================================
# ADD SINGLE SCHOLARSHIP
# ==================================================

def add_scholarship(
    scholarship_name,
    eligible_category,
    max_income,
    min_marks,
    education_level=None,
    official_source=None,
    last_checked=None
):

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO scholarships (
                scholarship_name,
                eligible_category,
                max_income,
                min_marks,
                education_level,
                official_source,
                last_checked
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            scholarship_name,
            eligible_category,
            max_income,
            min_marks,
            education_level,
            official_source,
            last_checked
        ))

        scholarship_id = cursor.lastrowid

        conn.commit()

        return scholarship_id

    finally:
        conn.close()


# ==================================================
# RUN DATABASE
# ==================================================

if __name__ == "__main__":

    initialize_database()

    print("\nImporting scholarship records...")

    result = import_scholarships_from_json()

    print(result)

    print("\nDatabase Statistics:")

    print(get_database_stats())
