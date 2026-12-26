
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
