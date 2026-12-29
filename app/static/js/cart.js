/* Add-to-cart buttons without a page jump.
 *
 * The Add buttons are normal POST forms. When JavaScript is on, the form is
 * sent with fetch instead, so the dish stays where it is. The cart count in the
 * top bar updates, and the button shows "Added" for a moment. On the cart page
 * itself, the page reloads once to show new totals, and keeps the scroll
 * position. If fetch fails, the form is submitted the normal way.
 */
(function () {
  "use strict";

  var cartLink = document.querySelector('a[href="/staff/cart"]');
  var SCROLL_KEY = "sfo_cart_scroll";

  function updateBadge(count) {
    if (!cartLink) return;
    var pill = cartLink.querySelector(".pill");
    if (count > 0) {
      if (!pill) {
        pill = document.createElement("span");
        pill.className = "pill";
        cartLink.appendChild(pill);
      }
      pill.textContent = String(count);
    } else if (pill) {
      pill.remove();
    }
  }

  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!form || form.getAttribute("action") !== "/staff/cart/add") return;

    event.preventDefault();
    var btn = form.querySelector('button[type="submit"]');
    var oldLabel = btn ? btn.textContent : "";

    fetch(form.action, {
      method: "POST",
      body: new FormData(form),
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
        updateBadge(result.count);

        // The cart page must show new totals. Reload but keep the scroll.
        if (window.location.pathname === "/staff/cart") {
          try {
            sessionStorage.setItem(SCROLL_KEY, String(window.scrollY));
          } catch (err) {
            /* storage off: just reload */
          }
          window.location.reload();
          return;
        }

        if (btn) {
          btn.textContent = "Added";
          btn.classList.add("is-added");
          setTimeout(function () {
            btn.textContent = oldLabel;
            btn.classList.remove("is-added");
          }, 1200);
        }
      })
      .catch(function () {
        form.submit();
      });
  });

  // Restore the cart scroll position after the reload above.
  try {
    if (window.location.pathname === "/staff/cart") {
      var saved = sessionStorage.getItem(SCROLL_KEY);
      if (saved !== null) {
        sessionStorage.removeItem(SCROLL_KEY);
        window.scrollTo(0, parseInt(saved, 10) || 0);
      }
    }
  } catch (err) {
    /* storage off: start at the top as usual */
  }
})();
