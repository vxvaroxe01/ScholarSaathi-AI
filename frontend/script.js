
// ==================================================
// SCHOLARSAATHI AI - COMPLETE FRONTEND JAVASCRIPT
// ==================================================

const API_URL = "http://127.0.0.1:8000";

let currentStep = 0;
let latestVerificationData = null;
let latestScholarshipData = null;


// ==================================================
// DOCUMENT INPUT CONFIGURATION
// ==================================================

const documentInputs = [
    { id: "incomeFile", nameId: "incomeFileName", type: "Income Certificate" },
    { id: "casteFile", nameId: "casteFileName", type: "Caste Certificate" },
    { id: "marksFile", nameId: "marksFileName", type: "Marksheet" },
    { id: "aadhaarFile", nameId: "aadhaarFileName", type: "Aadhaar Card" },
    { id: "domicileFile", nameId: "domicileFileName", type: "Domicile Certificate" }
];


// ==================================================
// HELPER FUNCTIONS
// ==================================================

function getElement(id) {
    return document.getElementById(id);
}

function escapeHTML(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function setStatus(elementId, message, type = "") {
    const element = getElement(elementId);
    if (!element) return;

    element.textContent = message;
    element.className = type;
}

function formatValue(value) {
    if (value === null || value === undefined || value === "") {
        return "Not available";
    }

    return String(value);
}


// ==================================================
// SCREEN NAVIGATION
// ==================================================

const screenTitles = [
    "Welcome",
    "Student Profile",
    "Document Center",
    "AI Review",
    "Scholarship Matches",
    "Action Plan"
];

function showScreen(step) {

    if (!Number.isInteger(step) || step < 0 || step > 5) {
        return;
    }

    currentStep = step;

    // Activate the selected screen.
    document.querySelectorAll(".screen").forEach((screen, index) => {
        screen.classList.toggle("active", index === step);
    });

    // Update sidebar navigation.
    document.querySelectorAll(".step-link").forEach((item) => {
        const itemStep = Number(item.dataset.go);
        item.classList.toggle("active", itemStep === step);
    });

    // Update progress information.
    const progress = Math.round(((step + 1) / 6) * 100);

    const progressFill = getElement("progressFill");
    const stepCounter = getElement("stepCounter");
    const progressPercent = getElement("progressPercent");
    const topbarTitle = getElement("topbarTitle");

    if (progressFill) {
        progressFill.style.width = `${progress}%`;
    }

    if (stepCounter) {
        stepCounter.textContent = `Step ${step + 1} of 6`;
    }

    if (progressPercent) {
        progressPercent.textContent = `${progress}%`;
    }

    if (topbarTitle) {
        topbarTitle.textContent = screenTitles[step];
    }

    if (step === 2) {
        updateSelectedDocuments();
    }

    // Load matches if they have not already been loaded.
    if (step === 4 && !latestScholarshipData) {
        fetchScholarships();
    }

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });

    console.log(`ScholarSaathi: Opened screen ${step}`);
}


// ==================================================
// NEXT BUTTONS
// ==================================================

document.querySelectorAll("[data-next]").forEach((button) => {

    button.addEventListener("click", (event) => {

        event.preventDefault();

        if (currentStep === 1 && !validateProfile()) {
            return;
        }

        showScreen(currentStep + 1);
    });

});


// ==================================================
// PREVIOUS BUTTONS
// ==================================================

document.querySelectorAll("[data-prev]").forEach((button) => {

    button.addEventListener("click", (event) => {

        event.preventDefault();
        showScreen(currentStep - 1);

    });

});


// ==================================================
// SIDEBAR NAVIGATION
// ==================================================

document.querySelectorAll("[data-go]").forEach((button) => {

    button.addEventListener("click", (event) => {

        event.preventDefault();

        const targetStep = Number(button.dataset.go);

        if (targetStep === 1 && !validateProfile()) {
            return;
        }

        showScreen(targetStep);

    });

});


// ==================================================
// AI REVIEW → SCHOLARSHIP NAVIGATION
// ==================================================

const goScholarshipsBtn = getElement("goScholarships");

if (goScholarshipsBtn) {

    goScholarshipsBtn.addEventListener("click", (event) => {

        event.preventDefault();

        console.log("AI Review → Scholarship Matches");

        // Refresh matches using the latest profile.
        latestScholarshipData = null;

        showScreen(4);

    });

}


// ==================================================
// PROFILE VALIDATION
// ==================================================

function validateProfile() {

    const name = getElement("studentName")?.value.trim();
    const category = getElement("studentCategory")?.value;
    const income = getElement("annualIncome")?.value;
    const education = getElement("educationLevel")?.value;
    const domicile = getElement("domicileState")?.value.trim();

    if (!name) {
        alert("Please enter your full name.");
        getElement("studentName")?.focus();
        return false;
    }

    if (!category) {
        alert("Please select your category.");
        getElement("studentCategory")?.focus();
        return false;
    }

    if (
        income === "" ||
        income === undefined ||
        Number(income) < 0 ||
        !Number.isFinite(Number(income))
    ) {
        alert("Please enter a valid annual family income.");
        getElement("annualIncome")?.focus();
        return false;
    }

    if (!education) {
        alert("Please select your education level.");
        getElement("educationLevel")?.focus();
        return false;
    }

    if (!domicile) {
        alert("Please enter your domicile state.");
        getElement("domicileState")?.focus();
        return false;
    }

    const marks = getElement("marksPercentage")?.value;

    if (
        marks !== "" &&
        marks !== undefined &&
        (
            Number(marks) < 0 ||
            Number(marks) > 100 ||
            !Number.isFinite(Number(marks))
        )
    ) {
        alert("Please enter marks between 0 and 100.");
        getElement("marksPercentage")?.focus();
        return false;
    }

    return true;
}


// ==================================================
// DOCUMENT FILE SELECTION
// ==================================================

documentInputs.forEach((documentInput) => {

    const input = getElement(documentInput.id);
    const nameLabel = getElement(documentInput.nameId);

    if (!input) return;

    input.addEventListener("change", () => {

        const file = input.files[0];

        if (!file) {

            if (nameLabel) {
                nameLabel.textContent = "No file selected";
            }

            updateSelectedDocuments();
            return;
        }

        const allowedExtensions = ["pdf", "jpg", "jpeg", "png"];
        const extension = file.name.split(".").pop().toLowerCase();

        if (!allowedExtensions.includes(extension)) {

            alert("Please upload only PDF, JPG, JPEG or PNG files.");

            input.value = "";

            if (nameLabel) {
                nameLabel.textContent = "No file selected";
            }

            updateSelectedDocuments();
            return;
        }

        const maxSize = 10 * 1024 * 1024;

        if (file.size > maxSize) {

            alert("File size must not exceed 10 MB.");

            input.value = "";

            if (nameLabel) {
                nameLabel.textContent = "No file selected";
            }

            updateSelectedDocuments();
            return;
        }

        if (nameLabel) {
            nameLabel.textContent = file.name;
        }

        updateSelectedDocuments();

    });

});


// ==================================================
// UPDATE SELECTED DOCUMENTS
// ==================================================

function updateSelectedDocuments() {

    const container = getElement("selectedDocuments");

    if (!container) return;

    const selected = documentInputs.filter((item) => {
        return (getElement(item.id)?.files?.length || 0) > 0;
    });

    if (selected.length === 0) {

        container.innerHTML = `
            <p class="empty-state">
                No documents selected yet.
            </p>
        `;

        return;
    }

    container.innerHTML = `
        <h3>Selected Documents (${selected.length})</h3>

        <ul>
            ${selected.map((item) => {

                const file = getElement(item.id).files[0];

                return `
                    <li>
                        <strong>${escapeHTML(item.type)}</strong>
                        — ${escapeHTML(file.name)}
                    </li>
                `;

            }).join("")}
        </ul>
    `;

}


// ==================================================
// GET STUDENT PROFILE
// ==================================================

function getStudentProfile() {

    return {
        name: getElement("studentName")?.value.trim() || "",
        category: getElement("studentCategory")?.value || "",
        annual_income: getElement("annualIncome")?.value || "",
        marks_percentage: getElement("marksPercentage")?.value || "",
        education_level: getElement("educationLevel")?.value || "",
        domicile_state: getElement("domicileState")?.value.trim() || "",
        gender: "ALL"
    };

}


// ==================================================
// AI DOCUMENT VERIFICATION
// ==================================================

const verifyBtn = getElement("verifyBtn");

if (verifyBtn) {

    verifyBtn.addEventListener("click", async () => {

        if (!validateProfile()) {
            showScreen(1);
            return;
        }

        const selectedFiles = documentInputs.filter((item) => {
            return (getElement(item.id)?.files?.length || 0) > 0;
        });

        if (selectedFiles.length === 0) {

            setStatus(
                "verificationStatus",
                "Please upload at least one document before starting the review.",
                "error"
            );

            return;
        }

        const formData = new FormData();
        const documentTypes = [];

        selectedFiles.forEach((item) => {

            const file = getElement(item.id).files[0];

            formData.append("files", file);
            documentTypes.push(item.type);

        });

        formData.append(
            "document_types",
            JSON.stringify(documentTypes)
        );

        const profile = getStudentProfile();

        formData.append("education_level", profile.education_level);
        formData.append("gender", profile.gender);

        verifyBtn.disabled = true;

        const verifyBtnText = getElement("verifyBtnText");

        if (verifyBtnText) {
            verifyBtnText.textContent = "Reviewing Documents...";
        }

        setStatus(
            "verificationStatus",
            "Uploading documents and processing them. Please wait...",
            "loading"
        );

        const resultsContainer = getElement("verificationResults");

        if (resultsContainer) {
            resultsContainer.innerHTML = "";
            resultsContainer.hidden = true;
        }

        try {

            const response = await fetch(
                `${API_URL}/verify-documents`,
                {
                    method: "POST",
                    body: formData
                }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    data.detail || data.message || "Document review failed."
                );
            }

            latestVerificationData = data;

            displayVerificationResults(data);

            setStatus(
                "verificationStatus",
                "Document processing completed. Review the results below.",
                "success"
            );

            // Retrieve possible matches after document processing.
            await fetchScholarships();

        } catch (error) {

            console.error("Document verification error:", error);

            setStatus(
                "verificationStatus",
                `Error: ${error.message}. Check that the backend server is running.`,
                "error"
            );

        } finally {

            verifyBtn.disabled = false;

            if (verifyBtnText) {
                verifyBtnText.textContent = "Start AI Review";
            }

        }

    });

}


// ==================================================
// DISPLAY DOCUMENT VERIFICATION RESULTS
// ==================================================

function displayVerificationResults(data) {

    const container = getElement("verificationResults");

    if (!container) return;

    const extracted =
        data.extracted_details ||
        data.student_details ||
        data.details ||
        {};

    const verification =
        data.verification ||
        data.verification_result ||
        data.results ||
        {};

    const checks =
        verification.checks ||
        verification.verification_checks ||
        data.checks ||
        [];

    const summary =
        verification.summary ||
        data.summary ||
        {};

    const detailsHTML = Object.entries(extracted).map(([key, value]) => {

        const label = key
            .replace(/_/g, " ")
            .replace(/\b\w/g, letter => letter.toUpperCase());

        return `
            <div class="detail-item">
                <span>${escapeHTML(label)}</span>
                <strong>${escapeHTML(formatValue(value))}</strong>
            </div>
        `;

    }).join("");

    let checksHTML = "";

    if (Array.isArray(checks) && checks.length > 0) {

        checksHTML = checks.map((check) => {

            if (typeof check === "string") {
                return `<li>${escapeHTML(check)}</li>`;
            }

            const name =
                check.field ||
                check.name ||
                check.document_type ||
                "Document check";

            const status =
                check.status ||
                check.result ||
                check.message ||
                "Requires review";

            return `
                <li>
                    <strong>${escapeHTML(name)}</strong>:
                    ${escapeHTML(status)}
                </li>
            `;

        }).join("");

    } else if (typeof checks === "object" && checks !== null) {

        checksHTML = Object.entries(checks).map(([key, value]) => {

            return `
                <li>
                    <strong>${escapeHTML(key.replace(/_/g, " "))}</strong>:
                    ${escapeHTML(
                        typeof value === "object"
                            ? JSON.stringify(value)
                            : value
                    )}
                </li>
            `;

        }).join("");

    }

    const matched = summary.matched ?? verification.matched ?? "—";
    const mismatches = summary.mismatches ?? verification.mismatches ?? "—";
    const totalChecks = summary.total_checks ?? verification.total_checks ?? "—";

    const manualReview =
        summary.manual_review_required ??
        verification.manual_review_required ??
        data.manual_review_required;

    const studentId = data.student_id ?? "Not provided";

    container.innerHTML = `

        <div class="summary-cards">

            <div class="summary-card">
                <h3>${escapeHTML(totalChecks)}</h3>
                <p>Total Checks</p>
            </div>

            <div class="summary-card">
                <h3>${escapeHTML(matched)}</h3>
                <p>Matched</p>
            </div>

            <div class="summary-card">
                <h3>${escapeHTML(mismatches)}</h3>
                <p>Possible Mismatches</p>
            </div>

        </div>

        <div class="result-section">

            <h3>Extracted Student Information</h3>

            <p>Student record ID: ${escapeHTML(studentId)}</p>

            <div class="document-details">
                ${detailsHTML || "<p>No extracted details were returned.</p>"}
            </div>

        </div>

        <div class="result-section">

            <h3>Document Consistency Checks</h3>

            ${
                checksHTML
                    ? `<ul>${checksHTML}</ul>`
                    : "<p>No individual checks were returned by the backend.</p>"
            }

        </div>

        <div class="important-notice">

            <strong>Manual review:</strong>

            ${
                manualReview === true
                    ? "Some information requires manual review."
                    : "Please review extracted information before relying on it."
            }

            OCR and consistency checks do not authenticate documents
            or establish official scholarship eligibility.

        </div>

    `;

    // Make the previously hidden results visible.
    container.hidden = false;

}


// ==================================================
// SCHOLARSHIP MATCHING
// ==================================================

async function fetchScholarships() {

    const profile = getStudentProfile();

    if (
        !profile.category ||
        profile.annual_income === "" ||
        !profile.domicile_state
    ) {

        setStatus(
            "scholarshipStatus",
            "Complete your student profile first.",
            "error"
        );

        return;
    }

    setStatus(
        "scholarshipStatus",
        "Finding potential scholarship matches...",
        "loading"
    );

    const params = new URLSearchParams();

    params.append("category", profile.category);
    params.append("annual_income", profile.annual_income);
    params.append("domicile_state", profile.domicile_state);
    params.append("education_level", profile.education_level);
    params.append("gender", profile.gender);

    if (profile.marks_percentage !== "") {
        params.append("marks_percentage", profile.marks_percentage);
    }

    try {

        const response = await fetch(
            `${API_URL}/scholarships/match?${params.toString()}`
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || "Could not retrieve scholarship matches."
            );
        }

        latestScholarshipData = data;

        displayScholarships(data);

        setStatus(
            "scholarshipStatus",
            `${data.total_matches ?? data.scholarships?.length ?? 0} potential match(es) found in the available catalogue.`,
            "success"
        );

    } catch (error) {

        console.error("Scholarship matching error:", error);

        latestScholarshipData = null;

        setStatus(
            "scholarshipStatus",
            `Unable to load scholarships: ${error.message}`,
            "error"
        );

    }

}


// ==================================================
// DISPLAY SCHOLARSHIPS
// ==================================================

function displayScholarships(data) {

    const container = getElement("scholarshipResults");

    if (!container) return;

    const scholarships = Array.isArray(data.scholarships)
        ? data.scholarships
        : [];

    if (scholarships.length === 0) {

        container.innerHTML = `
            <div class="empty-state">
                <h3>No potential matches found</h3>
                <p>
                    No records in the current catalogue matched the
                    information entered. This does not mean that you
                    are ineligible for every scholarship.
                </p>
            </div>
        `;

        return;
    }

    container.innerHTML = scholarships.map((scholarship) => {

        const name =
            scholarship.scholarship_name ||
            scholarship.title ||
            "Scholarship";

        const category =
            scholarship.eligible_category ||
            scholarship.category ||
            "Not specified";

        const amount =
            scholarship.amount ||
            "Not specified in the available record";

        const income =
            scholarship.max_income !== null &&
            scholarship.max_income !== undefined
                ? `₹${Number(scholarship.max_income).toLocaleString("en-IN")}`
                : "Not specified";

        const education =
            scholarship.education_level || "Not specified";

        const status =
            scholarship.eligibility_status === "potential_match"
                ? "Potential match — confirm official rules"
                : "Manual review required";

        const source = scholarship.official_source || "";

        const sourceLink = /^https:\/\/[^\s]+$/i.test(source)
            ? `
                <a href="${escapeHTML(source)}"
                   target="_blank"
                   rel="noopener noreferrer">
                    Official source ↗
                </a>
            `
            : "<span>Official source not available</span>";

        const missing = Array.isArray(scholarship.missing_information)
            ? scholarship.missing_information
            : [];

        const missingHTML = missing.length
            ? `
                <div class="missing-information">
                    <strong>Information needing confirmation:</strong>
                    <ul>
                        ${missing.map(item => `
                            <li>${escapeHTML(String(item).replace(/_/g, " "))}</li>
                        `).join("")}
                    </ul>
                </div>
            `
            : "";

        return `
            <article class="scholarship-card">

                <div class="scholarship-card-header">
                    <h3>${escapeHTML(name)}</h3>
                    <span class="scholarship-status">
                        ${escapeHTML(status)}
                    </span>
                </div>

                <div class="scholarship-details">

                    <p>
                        <strong>Category:</strong>
                        ${escapeHTML(category)}
                    </p>

                    <p>
                        <strong>Education:</strong>
                        ${escapeHTML(education)}
                    </p>

                    <p>
                        <strong>Maximum listed income:</strong>
                        ${escapeHTML(income)}
                    </p>

                    <p>
                        <strong>Amount:</strong>
                        ${escapeHTML(amount)}
                    </p>

                    <p>
                        <strong>Deadline:</strong>
                        ${escapeHTML(formatValue(scholarship.deadline))}
                    </p>

                    <p>
                        <strong>Provider:</strong>
                        ${escapeHTML(formatValue(scholarship.provider))}
                    </p>

                </div>

                ${missingHTML}

                <div class="scholarship-source">
                    ${sourceLink}
                </div>

                <p class="source-status">
                    ${escapeHTML(
                        scholarship.source_status ||
                        "Current scheme conditions need confirmation."
                    )}
                </p>

            </article>
        `;

    }).join("");

}


// ==================================================
// LOAD SCHOLARSHIPS BUTTON
// ==================================================

const loadScholarshipsBtn = getElement("loadScholarshipsBtn");

if (loadScholarshipsBtn) {

    loadScholarshipsBtn.addEventListener("click", (event) => {
        event.preventDefault();
        latestScholarshipData = null;
        fetchScholarships();
    });

}


// ==================================================
// CLEAR VERIFICATION RESULTS
// ==================================================

const clearBtn = getElement("clearBtn");

if (clearBtn) {

    clearBtn.addEventListener("click", (event) => {

        event.preventDefault();

        latestVerificationData = null;

        const results = getElement("verificationResults");

        if (results) {
            results.innerHTML = "";
            results.hidden = true;
        }

        setStatus(
            "verificationStatus",
            "Review results cleared. Your selected files have not been removed.",
            "success"
        );

    });

}


// ==================================================
// RESTART APPLICATION
// ==================================================

const restartBtn = getElement("restartBtn");

if (restartBtn) {

    restartBtn.addEventListener("click", (event) => {

        event.preventDefault();

        const confirmed = confirm(
            "Start a new session? This will clear the current form and selected files."
        );

        if (!confirmed) return;

        document.querySelectorAll("input").forEach((input) => {

            if (input.type === "file" || input.type === "checkbox") {
                input.checked = false;
                input.value = "";
            } else if (
                input.type === "text" ||
                input.type === "number"
            ) {
                input.value = "";
            }

        });

        const domicile = getElement("domicileState");
        const category = getElement("studentCategory");
        const education = getElement("educationLevel");

        if (domicile) domicile.value = "Madhya Pradesh";
        if (category) category.value = "";
        if (education) education.value = "";

        documentInputs.forEach((item) => {

            const label = getElement(item.nameId);

            if (label) {
                label.textContent = "No file selected";
            }

        });

        latestVerificationData = null;
        latestScholarshipData = null;

        const verificationResults = getElement("verificationResults");
        const scholarshipResults = getElement("scholarshipResults");

        if (verificationResults) {
            verificationResults.innerHTML = "";
            verificationResults.hidden = true;
        }

        if (scholarshipResults) {
            scholarshipResults.innerHTML = "";
        }

        setStatus("verificationStatus", "");
        setStatus("scholarshipStatus", "");

        updateSelectedDocuments();

        showScreen(0);

    });

}


// ==================================================
// BACKEND HEALTH CHECK
// ==================================================

async function checkBackendHealth() {

    try {

        const response = await fetch(`${API_URL}/health`);

        if (!response.ok) {
            throw new Error("Backend health check failed.");
        }

        const data = await response.json();

        console.log("ScholarSaathi backend status:", data);

    } catch (error) {

        console.error("Backend connection error:", error);

        console.warn(
            "Make sure the FastAPI backend is running at http://127.0.0.1:8000"
        );

    }

}


// ==================================================
// APPLICATION STARTUP
// ==================================================

document.addEventListener("DOMContentLoaded", () => {

    console.log("ScholarSaathi AI frontend loaded successfully.");

    showScreen(0);

    updateSelectedDocuments();

    checkBackendHealth();

});
