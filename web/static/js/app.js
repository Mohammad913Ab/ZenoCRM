(function () {
  function getCookie(name) {
    var value = "; " + document.cookie;
    var parts = value.split("; " + name + "=");
    if (parts.length === 2) return parts.pop().split(";").shift();
    return "";
  }

  window.ZenoCRM = window.ZenoCRM || {};
  window.ZenoCRM.getCSRFToken = function () {
    return getCookie("csrftoken");
  };

  document.addEventListener("DOMContentLoaded", function () {
    var menuToggle = document.getElementById("mobile-menu-toggle");
    var sidebar = document.getElementById("app-sidebar");
    if (menuToggle && sidebar) {
      menuToggle.addEventListener("click", function () {
        sidebar.classList.toggle("open");
      });
    }
  });
})();
