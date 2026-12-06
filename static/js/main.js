// Показываем всплывающие уведомления Django после загрузки страницы
document.querySelectorAll(".toast").forEach(function (el) {
  new bootstrap.Toast(el).show();
});
