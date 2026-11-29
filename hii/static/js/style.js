
// MOBILE NAV TOGGLE (if used)
function toggleMenu() {
    const menu = document.querySelector(".nav-menu");
    menu.classList.toggle("active");
}

// SMOOTH SCROLL
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', function (e) {
        e.preventDefault();
        document.querySelector(this.getAttribute('href')).scrollIntoView({
            behavior: 'smooth'
        });
    });
});

// SIMPLE ALERT (optional feedback)
function showAlert(message) {
    alert(message);
}

// AUTO HIDE MESSAGES (if using Django messages)
setTimeout(() => {
    document.querySelectorAll('.success-msg').forEach(el => {
        el.style.display = 'none';
    });
}, 3000);