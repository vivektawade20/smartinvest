
function applyTheme(theme) {
    const isLight = theme === "light";

    // theme.css uses the data-theme attribute
    document.documentElement.setAttribute(
        "data-theme",
        isLight ? "light" : "dark"
    );

   

    
}

document.addEventListener("DOMContentLoaded", function () {
    const savedTheme = localStorage.getItem("smartinvest-theme") || "dark";

    applyTheme(savedTheme);

    

    if (themeButton) {
        themeButton.addEventListener("click", function () {
            const currentTheme =
                document.documentElement.getAttribute("data-theme") || "dark";

            const newTheme = currentTheme === "light" ? "dark" : "light";

            localStorage.setItem("smartinvest-theme", newTheme);
            applyTheme(newTheme);
        });
    }
});