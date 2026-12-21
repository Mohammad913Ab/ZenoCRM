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
    var moreBtn = document.getElementById("mobile-more-toggle");
    var closeBtn = document.getElementById("mobile-sheet-close");
    var sheet = document.getElementById("mobile-sheet");
    var backdrop = document.getElementById("mobile-sheet-backdrop");

    function openSheet() {
      if (!sheet || !backdrop) return;
      backdrop.classList.add("open");
      sheet.classList.add("open");
      sheet.setAttribute("aria-hidden", "false");
      if (moreBtn) moreBtn.setAttribute("aria-expanded", "true");
    }

    function closeSheet() {
      if (!sheet || !backdrop) return;
      backdrop.classList.remove("open");
      sheet.classList.remove("open");
      sheet.setAttribute("aria-hidden", "true");
      if (moreBtn) moreBtn.setAttribute("aria-expanded", "false");
    }

    if (moreBtn) {
      moreBtn.addEventListener("click", function () {
        if (sheet && sheet.classList.contains("open")) {
          closeSheet();
        } else {
          openSheet();
        }
      });
    }
    if (closeBtn) closeBtn.addEventListener("click", closeSheet);
    if (backdrop) backdrop.addEventListener("click", closeSheet);

    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") closeSheet();
    });

    window.addEventListener("resize", function () {
      if (window.innerWidth > 900) closeSheet();
    });

    var mobileThemeBtn = document.getElementById("mobile-theme-toggle");
    var desktopThemeBtn = document.getElementById("theme-toggle");
    if (mobileThemeBtn && desktopThemeBtn) {
      mobileThemeBtn.addEventListener("click", function () {
        desktopThemeBtn.click();
      });
    }
  });
})();
