/* Favorite hearts without a page reload.
 *
 * The hearts are normal POST forms. When JavaScript is on, the form is sent
 * with fetch instead, so the page stays where it is (no jump to the top), and
 * the button and the top bar heart update in place. If fetch fails, the form
 * is submitted the normal way.
 */
(function () {
  "use strict";

  var barHeart = document.querySelector('.topbar-icon[href="/staff/favorites"]');

  function updateCount(count) {
    if (!barHeart) return;
    barHeart.classList.toggle("is-active", count > 0);
    var pill = barHeart.querySelector(".icon-pill");
    if (count > 0) {
      if (!pill) {
        pill = document.createElement("span");
        pill.className = "pill icon-pill";
        barHeart.appendChild(pill);
      }
      pill.textContent = String(count);
    } else if (pill) {
      pill.remove();
    }
  }

  function setButton(btn, active, itemName) {
    btn.classList.toggle("is-active", active);
    btn.setAttribute("aria-pressed", active ? "true" : "false");
    btn.title = active ? "Remove from favorites" : "Add to favorites";
    if (itemName) {
      btn.setAttribute(
        "aria-label",
        (active ? "Remove " : "Add ") + itemName +
          (active ? " from favorites" : " to favorites")
      );
    }
  }

  function itemNameFrom(btn) {
    var label = btn.getAttribute("aria-label") || "";
    var match = label.match(/^(?:Add|Remove) (.+?) (?:to|from) favorites$/);
    return match ? match[1] : "";
  }

  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!form || form.getAttribute("action") !== "/staff/favorites/toggle") return;

    event.preventDefault();
    var data = new FormData(form);
    var itemId = String(data.get("item_id") || "");

    fetch(form.action, {
      method: "POST",
      body: data,
      credentials: "same-origin",
      headers: { "X-Requested-With": "fetch" }
    })
      .then(function (res) {
        return res.ok ? res.json() : null;
      })
      .then(function (result) {
        if (!result) {
          form.submit();
          return;
        }
        updateCount(result.count);

        var forms = document.querySelectorAll('form[action="/staff/favorites/toggle"]');
        forms.forEach(function (other) {
          var input = other.querySelector('input[name="item_id"]');
          if (!input || input.value !== itemId) return;
          var btn = other.querySelector(".fav-btn");
          if (!btn) return;
          setButton(btn, result.active, itemNameFrom(btn));
        });

        // On the favorites page, a removed dish leaves the list in place.
        if (!result.active && window.location.pathname === "/staff/favorites") {
          var card = form.closest("article");
          if (card) card.remove();
          if (!document.querySelector(".grid article")) window.location.reload();
        }
      })
      .catch(function () {
        form.submit();
      });
  });
})();
