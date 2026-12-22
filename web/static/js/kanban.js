(function ($) {
  if (!$) return;

  $(function () {
    $(".js-deal-stage-select").on("change", function () {
      var $select = $(this);
      var url = $select.data("url");
      var stage = $select.val();
      var lostReason = "";

      if (stage === "lost") {
        var input = $select.closest("[data-deal-card]").find(".js-lost-reason-input").val();
        lostReason = (input || "").trim();
        if (!lostReason) {
          $select.closest("[data-deal-card]").find(".js-lost-reason-row").show();
          return;
        }
      }

      $.ajax({
        url: url,
        method: "POST",
        headers: {
          "X-CSRFToken": window.ZenoCRM.getCSRFToken(),
          "X-Requested-With": "XMLHttpRequest",
        },
        data: {
          stage: stage,
          lost_reason: lostReason,
        },
      })
        .done(function () {
          window.location.reload();
        })
        .fail(function (xhr) {
          var fallback = $select.data("error-fallback") || "Could not update deal stage.";
          var message = (xhr.responseJSON && xhr.responseJSON.error) || fallback;
          $select.closest("[data-deal-card]").find(".js-deal-error").text(message).show();
        });
    });
  });
})(window.jQuery);
