/* WealthTrack Global Frontend Helpers */

document.addEventListener("DOMContentLoaded", function () {
    const sidebarToggle = document.getElementById("wtSidebarToggle");
    const sidebar = document.getElementById("wtSidebar");
    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener("click", function () {
            sidebar.classList.toggle("show");
        });
    }

    // Auto-dismiss flash alerts after 6 seconds
    document.querySelectorAll(".alert.wt-auto-dismiss").forEach(function (el) {
        setTimeout(function () {
            const bsAlert = bootstrap.Alert.getOrCreateInstance(el);
            bsAlert.close();
        }, 6000);
    });
});

function wtChartColors() {
    const isDark = document.documentElement.getAttribute("data-bs-theme") === "dark";
    return {
        grid: isDark ? "rgba(148, 163, 184, 0.15)" : "rgba(15, 23, 42, 0.08)",
        text: isDark ? "#cbd5e1" : "#475569",
    };
}
