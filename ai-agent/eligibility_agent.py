import sqlite3
from datetime import datetime

DB_PATH = "scholarsaathi.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def check_document_readiness(student_id):
    """Check karta hai ki student ke paas zaroori documents uploaded hain ya nahi"""
    required_docs = ["Aadhaar", "Income Certificate", "Domicile", "Marksheet"]
    
    if not student_id:
        return {"uploaded": [], "missing": required_docs}
        
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT doc_type FROM documents WHERE student_id = ? AND is_verified = 1", (student_id,))
    uploaded_docs = [row["doc_type"] for row in cursor.fetchall()]
    conn.close()
    
    missing_docs = [doc for doc in required_docs if doc not in uploaded_docs]
    return {"uploaded": uploaded_docs, "missing": missing_docs}

def run_eligibility_agent(student_profile):
    """
    Autonomous Eligibility & Matching Agent:
    Student profile ke basis par database se best scholarships nikalta hai,
    match score deta hai aur missing documents batata hai.
    """
    category = student_profile.get("category", "ALL").upper()
    annual_income = float(student_profile.get("annual_income", 0))
    marks_percentage = float(student_profile.get("marks_percentage", 0))
    domicile_state = student_profile.get("domicile_state", "MP").upper()
    student_id = student_profile.get("student_id", None)

    conn = get_db_connection()
    cursor = conn.cursor()

    # Step 1: Database se eligible scholarships filter karo
    cursor.execute("""
        SELECT * FROM scholarships
        WHERE (UPPER(eligible_category) = ? OR UPPER(eligible_category) = 'ALL')
          AND max_income >= ?
          AND min_marks <= ?
    """, (category, annual_income, marks_percentage))
    
    matched_rows = cursor.fetchall()
    conn.close()

    doc_status = check_document_readiness(student_id)
    recommendations = []

    # Step 2: Har scholarship ke liye AI Reasoning aur Match Score banao
    for row in matched_rows:
        sch = dict(row)
        score = 80  # Base eligibility score
        reasons = []

        # Marks bonus
        if marks_percentage >= sch["min_marks"] + 10:
            score += 10
            reasons.append(f"Strong academic score ({marks_percentage}% >= {sch['min_marks']}%)")
        else:
            reasons.append(f"Meets minimum marks criteria ({sch['min_marks']}%)")

        # Category priority bonus
        if sch["eligible_category"].upper() == category:
            score += 5
            reasons.append(f"Dedicated quota for {category} category")

        # MP State specific check
        if "MP" in sch["title"].upper() and domicile_state not in ["MP", "MADHYA PRADESH"]:
            continue  # Agar MP ki scheme hai aur student MP ka nahi hai toh skip karo

        # Deadline urgency check
        try:
            last_date = datetime.strptime(sch["last_date"], "%Y-%m-%d")
            days_left = (last_date - datetime.now()).days
            urgency = f"{days_left} days left" if days_left > 0 else "Closing soon"
        except Exception:
            urgency = "Open"

        recommendations.append({
            "scholarship_id": sch["id"],
            "title": sch["title"],
            "provider_type": sch["provider_type"],
            "amount": sch["amount"],
            "match_score": f"{min(score, 99)}%",
            "ai_reasoning": " | ".join(reasons),
            "deadline": sch["last_date"],
            "urgency": urgency,
            "official_link": sch["official_link"],
            "steps_guide": sch["steps_guide"],
            "missing_documents": doc_status["missing"]
        })

    # High match score wali schemes ko upar rakho
    recommendations.sort(key=lambda x: int(x["match_score"].replace("%", "")), reverse=True)

    return {
        "status": "success",
        "total_matched": len(recommendations),
        "document_vault_status": doc_status,
        "eligible_scholarships": recommendations
    }

# --- Test karne ke liye (Sirf jab file direct run karoge tab chalega) ---
if __name__ == "__main__":
    sample_student = {
        "category": "OBC",
        "annual_income": 250000,
        "marks_percentage": 75.5,
        "domicile_state": "MP"
    }
    result = run_eligibility_agent(sample_student)
    print(f"Total Matched Scholarships: {result['total_matched']}\n")
    for s in result["eligible_scholarships"]:
        print(f"- {s['title']} ({s['match_score']} Match) -> {s['amount']}")
        print(f"  Reason: {s['ai_reasoning']}\n")