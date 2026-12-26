<<<<<<< HEAD
const scholarships = [
  {
    name: "National Scholarship Portal (NSP) Merit Scheme",
    provider: "Government of India",
    amount: "₹20,000 / year",
    level: "UG",
    categories: ["General", "OBC", "SC/ST", "Minority"],
    maxIncome: 450000,
    deadline: "31 Jan 2027",
    tag: "Government"
  },
  {
    name: "Post-Matric Scholarship (MP State)",
    provider: "Madhya Pradesh Govt",
    amount: "₹35,000 / year",
    level: "UG",
    categories: ["OBC", "SC/ST"],
    maxIncome: 300000,
    deadline: "15 Feb 2027",
    tag: "State Govt"
  },
  {
    name: "Medhavi Vidyarthi Yojana (MMVY)",
    provider: "MP Higher Education Dept",
    amount: "Full Tuition Fee",
    level: "UG",
    categories: ["General", "OBC", "SC/ST"],
    maxIncome: 600000,
    deadline: "28 Feb 2027",
    tag: "Merit"
  },
  {
    name: "HDFC Bank Parivartan ECSS Scholarship",
    provider: "HDFC Bank",
    amount: "₹50,000 / year",
    level: "Class 11-12",
    categories: ["General", "OBC", "SC/ST", "Minority"],
    maxIncome: 250000,
    deadline: "10 Feb 2027",
    tag: "Private"
  },
  {
    name: "Reliance Foundation Undergraduate Scholarship",
    provider: "Reliance Foundation",
    amount: "₹2,00,000 (Total)",
    level: "UG",
    categories: ["General", "OBC", "SC/ST", "Minority"],
    maxIncome: 800000,
    deadline: "20 Jan 2027",
    tag: "Private"
  },
  {
    name: "AICTE PG (GATE/GPAT) Scholarship",
    provider: "AICTE",
    amount: "₹12,400 / month",
    level: "PG",
    categories: ["General", "OBC", "SC/ST", "Minority"],
    maxIncome: 800000,
    deadline: "05 Mar 2027",
    tag: "Government"
  }
];

const searchInput = document.getElementById("searchInput");
const levelFilter = document.getElementById("levelFilter");
const categoryFilter = document.getElementById("categoryFilter");
const incomeFilter = document.getElementById("incomeFilter");
const incomeValue = document.getElementById("incomeValue");
const resetBtn = document.getElementById("resetFilters");
const grid = document.getElementById("scholarshipGrid");
const resultCount = document.getElementById("resultCount");

function formatINR(num) {
  return "₹" + Number(num).toLocaleString("en-IN");
}

function renderScholarships() {
  const query = searchInput.value.toLowerCase().trim();
  const level = levelFilter.value;
  const category = categoryFilter.value;
  const maxIncome = Number(incomeFilter.value);

  incomeValue.textContent = formatINR(maxIncome);

  const filtered = scholarships.filter((item) => {
    const matchesSearch =
      item.name.toLowerCase().includes(query) ||
      item.provider.toLowerCase().includes(query) ||
      item.tag.toLowerCase().includes(query);
    const matchesLevel = level === "All" || item.level === level;
    const matchesCategory = category === "All" || item.categories.includes(category);
    const matchesIncome = item.maxIncome <= maxIncome || maxIncome === 800000;
    return matchesSearch && matchesLevel && matchesCategory && matchesIncome;
  });

  resultCount.textContent = `${filtered.length} Found`;

  if (filtered.length === 0) {
    grid.innerHTML = `
      <div class="col-span-full rounded-2xl border border-slate-800 bg-slate-900/40 p-10 text-center text-slate-400">
        No scholarships matched your filters. Try adjusting your income or category!
      </div>
    `;
    return;
  }

  grid.innerHTML = filtered
    .map(
      (item) => `
      <div class="scholarship-card flex flex-col justify-between rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
        <div>
          <div class="mb-3 flex items-center justify-between gap-2">
            <span class="rounded-full bg-red-500/15 px-2.5 py-1 text-xs font-semibold text-red-400">${item.tag}</span>
            <span class="text-xs text-slate-400">Due: ${item.deadline}</span>
          </div>
          <h3 class="text-lg font-bold text-white">${item.name}</h3>
          <p class="mt-1 text-sm text-slate-400">${item.provider}</p>
          <div class="mt-4 flex flex-wrap gap-2 text-xs text-slate-300">
            <span class="rounded-lg bg-slate-800 px-2.5 py-1">${item.level}</span>
            <span class="rounded-lg bg-slate-800 px-2.5 py-1">Max Income: ${formatINR(item.maxIncome)}</span>
          </div>
        </div>
        <div class="mt-5 flex items-center justify-between border-t border-slate-800 pt-4">
          <span class="text-base font-bold text-emerald-400">${item.amount}</span>
          <button onclick="alert('Opening details for: ${item.name}')" class="rounded-lg bg-red-600 px-3.5 py-1.5 text-xs font-semibold text-white transition hover:bg-red-500">
            View Details
          </button>
        </div>
      </div>
    `
    )
    .join("");
}

searchInput.addEventListener("input", renderScholarships);
levelFilter.addEventListener("change", renderScholarships);
categoryFilter.addEventListener("change", renderScholarships);
incomeFilter.addEventListener("input", renderScholarships);

resetBtn.addEventListener("click", () => {
  searchInput.value = "";
  levelFilter.value = "All";
  categoryFilter.value = "All";
  incomeFilter.value = 800000;
  renderScholarships();
});

renderScholarships();
=======

// ===================================
// SCHOLARSAATHI AI - JAVASCRIPT
// ===================================

// 1. Website Loading Message
console.log("Welcome to ScholarSaathi AI!");
console.log("JavaScript Connected Successfully!");


// 2. Smooth Scroll Navigation

document.querySelectorAll('nav a[href^="#"]').forEach(link => {

    link.addEventListener("click", function(event) {

        const targetId = this.getAttribute("href");
        const target = document.querySelector(targetId);

        if (target) {
            event.preventDefault();

            target.scrollIntoView({
                behavior: "smooth"
            });
        }

    });

});


// 3. Scroll Animation

const observer = new IntersectionObserver((entries) => {

    entries.forEach(entry => {

        if (entry.isIntersecting) {

            entry.target.classList.add("show");

            observer.unobserve(entry.target);

        }

    });

}, {
    threshold: 0.15
});

document.querySelectorAll(
    ".problem-card, .solution-card, .agent-card, .step"
).forEach(element => {

    element.classList.add("hidden");

    observer.observe(element);

});


// 4. Back To Top Button

const topButton = document.createElement("button");

topButton.innerHTML = "↑";

topButton.id = "backToTop";

topButton.title = "Back to top";

document.body.appendChild(topButton);

topButton.style.cssText = `
    position: fixed;
    bottom: 25px;
    right: 25px;
    width: 48px;
    height: 48px;
    border: none;
    border-radius: 50%;
    background: #1746a2;
    color: white;
    font-size: 25px;
    cursor: pointer;
    display: none;
    z-index: 999;
    box-shadow: 0 5px 15px rgba(0,0,0,0.2);
`;

window.addEventListener("scroll", () => {

    if (window.scrollY > 300) {
        topButton.style.display = "block";
    } else {
        topButton.style.display = "none";
    }

});

topButton.addEventListener("click", () => {

    window.scrollTo({
        top: 0,
        behavior: "smooth"
    });

});


// 5. Dynamic Footer Year

const footer = document.querySelector("footer");

if (footer) {

    const yearText = footer.querySelector(".copyright");

    if (yearText) {
        yearText.textContent =
            `© ${new Date().getFullYear()} ScholarSaathi AI. All Rights Reserved.`;
    }

}


// 6. Website Loaded Successfully

window.addEventListener("load", () => {

    console.log("ScholarSaathi AI Website is Ready!");

});
>>>>>>> ede50f8f807273edf02306a5fda99a4b935ff923
