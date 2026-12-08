// Wedding Assistant — Веб-панель администратора
// Скрипты интерфейса

document.addEventListener("DOMContentLoaded", () => {
    // Инициализация всех интерактивных элементов
    initSearchForm();
    initStatusBadgeTooltips();
});

function initSearchForm() {
    const searchInputs = document.querySelectorAll(".search-group input");
    searchInputs.forEach((input) => {
        input.addEventListener("keypress", (e) => {
            if (e.key === "Enter") {
                e.preventDefault();
                const form = input.closest("form");
                if (form) {
                    form.requestSubmit();
                }
            }
        });
    });
}

function initStatusBadgeTooltips() {
    const badges = document.querySelectorAll(".status-badge");
    badges.forEach((badge) => {
        const statusMap = {
            new: "Новая заявка — ожидает обработки",
            confirmed: "Подтверждена — organisтор взял в работу",
            in_progress: "В работе — подготовка к свадьбе",
            completed: "Завершена — свадьба состоялась",
            cancelled: "Отменена — заявка отменена",
        };
        const statusKey = badge.className.match(/status-(\w+)/);
        if (statusKey && statusMap[statusKey[1]]) {
            badge.title = statusMap[statusKey[1]];
        }
    });
}

// Показать уведомление об успешном изменении статуса
function showStatusSaved() {
    const existing = document.querySelector(".status-saved-toast");
    if (existing) return;

    const toast = document.createElement("div");
    toast.className = "status-saved-toast alert alert-success";
    toast.textContent = "Статус заявки успешно обновлён";
    toast.style.position = "fixed";
    toast.style.top = "80px";
    toast.style.right = "24px";
    toast.style.zIndex = "1000";
    toast.style.minWidth = "250px";

    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transition = "opacity 0.3s ease";
        setTimeout(() => toast.remove(), 300);
    }, 2500);
}
