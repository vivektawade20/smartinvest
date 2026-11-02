
document.addEventListener("DOMContentLoaded", function () {
    const sidebar = document.querySelector(".sidebar");
    const menuButton = document.querySelector(".mobile-menu");
    const stockGroup = document.querySelector(".stock-nav-group");
    const stockToggle = document.querySelector(".stock-nav-toggle");

    // Stock Analysis submenu
    if (stockToggle && stockGroup) {
        stockToggle.addEventListener("click", function (event) {
            event.preventDefault();
            stockGroup.classList.toggle("open");
        });
    }

    // Mobile sidebar toggle
    if (menuButton && sidebar) {
        menuButton.addEventListener("click", function () {
            sidebar.classList.toggle("mobile-open");
        });
    }

    // Highlight current page
    const currentPage =
        window.location.pathname.split("/").pop() || "dashboard.html";

    document.querySelectorAll(".sidebar a[data-page]").forEach(function (link) {
        if (link.getAttribute("data-page") === currentPage) {
            link.classList.add("active");
        } else {
            link.classList.remove("active");
        }
    });

    // Close mobile sidebar after navigation
    document.querySelectorAll(".sidebar a").forEach(function (link) {
        link.addEventListener("click", function () {
            if (sidebar && window.innerWidth <= 950) {
                sidebar.classList.remove("mobile-open");
            }
        });
    });
});