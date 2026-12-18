/* Top bar location picker.
 *
 * "Use your location" asks the browser for the device position and names the
 * place with OpenStreetMap Nominatim. "Select your location" opens a map
 * (Leaflet + OpenStreetMap tiles) where the user clicks their place. The chosen
 * place is kept in localStorage and shown in the top bar. The map also offers
 * an "Open in Google Maps" link for the picked point.
 */
(function () {
  "use strict";

  var STORE_KEY = "sfo_location";
  var DEFAULT_CENTER = [11.5564, 104.9282]; // Phnom Penh
  var DEFAULT_ZOOM = 13;

  var menu = document.querySelector("[data-location-menu]");
  if (!menu) return;

  var toggle = menu.querySelector("[data-location-toggle]");
  var dropdown = menu.querySelector("[data-location-dropdown]");
  var label = menu.querySelector("[data-location-label]");
  var status = menu.querySelector("[data-location-status]");
  var useBtn = menu.querySelector("[data-location-use]");
  var pickBtn = menu.querySelector("[data-location-pick]");

  var modal = document.querySelector("[data-loc-modal]");
  var mapEl = modal ? modal.querySelector("[data-loc-map]") : null;
  var hint = modal ? modal.querySelector("[data-loc-hint]") : null;
  var gmaps = modal ? modal.querySelector("[data-loc-gmaps]") : null;
  var saveBtn = modal ? modal.querySelector("[data-loc-save]") : null;
  var closeBtn = modal ? modal.querySelector("[data-loc-close]") : null;
  var cancelBtn = modal ? modal.querySelector("[data-loc-cancel]") : null;

  var map = null;
  var marker = null;
  var picked = null; // { name, lat, lng }

  function readSaved() {
    try {
      var raw = localStorage.getItem(STORE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (e) {
      return null;
    }
  }

  function savePlace(place) {
    try {
      localStorage.setItem(STORE_KEY, JSON.stringify(place));
    } catch (e) {
      /* storage can be off; the label still updates for this page */
    }
    label.textContent = place.name;
  }

  function setStatus(text) {
    if (status) status.textContent = text || "";
  }

  function closeDropdown() {
    dropdown.hidden = true;
    toggle.setAttribute("aria-expanded", "false");
  }

  function openDropdown() {
    dropdown.hidden = false;
    toggle.setAttribute("aria-expanded", "true");
  }

  function shortName(data) {
    var a = (data && data.address) || {};
    var parts = [
      a.road || a.pedestrian || a.neighbourhood || a.suburb,
      a.city || a.town || a.village || a.state || a.county
    ].filter(Boolean);
    if (parts.length) return parts.slice(0, 2).join(", ");
    var display = (data && data.display_name) || "";
    return display.split(",").slice(0, 2).join(", ").trim() || "Your location";
  }

  function reverseGeocode(lat, lng) {
    var url = "https://nominatim.openstreetmap.org/reverse?format=jsonv2&zoom=16&lat=" +
      encodeURIComponent(lat) + "&lon=" + encodeURIComponent(lng);
    return fetch(url, { headers: { Accept: "application/json" } })
      .then(function (res) { return res.ok ? res.json() : null; })
      .then(function (data) { return shortName(data); })
      .catch(function () { return "Your location"; });
  }

  function showSaved() {
    var saved = readSaved();
    if (saved && saved.name) label.textContent = saved.name;
  }

  /* --- dropdown ---------------------------------------------------------- */

  toggle.addEventListener("click", function () {
    if (dropdown.hidden) openDropdown(); else closeDropdown();
  });

  document.addEventListener("click", function (event) {
    if (!menu.contains(event.target)) closeDropdown();
  });

  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape") {
      closeDropdown();
      if (modal && !modal.hidden) closeModal();
    }
  });

  useBtn.addEventListener("click", function () {
    if (!("geolocation" in navigator)) {
      setStatus("This browser has no location support. Select your location on the map.");
      return;
    }
    setStatus("Finding your location...");
    navigator.geolocation.getCurrentPosition(
      function (pos) {
        var lat = pos.coords.latitude;
        var lng = pos.coords.longitude;
        reverseGeocode(lat, lng).then(function (name) {
          savePlace({ name: name, lat: lat, lng: lng });
          setStatus("");
          closeDropdown();
        });
      },
      function (err) {
        if (err && err.code === 1) {
          setStatus("Location is off. Allow location in your browser, or select your location on the map.");
        } else {
          setStatus("We can not find your location. Select your location on the map.");
        }
      },
      { enableHighAccuracy: true, timeout: 10000, maximumAge: 60000 }
    );
  });

  /* --- map modal --------------------------------------------------------- */

  function openModal() {
    closeDropdown();
    modal.hidden = false;
    picked = null;
    if (saveBtn) saveBtn.disabled = true;
    if (gmaps) gmaps.hidden = true;
    if (hint) hint.textContent = "Click on the map to choose your place.";
    if (typeof window.L === "undefined") {
      if (hint) hint.textContent = "The map can not load. Check your internet connection.";
      return;
    }
    if (!map) {
      map = window.L.map(mapEl).setView(DEFAULT_CENTER, DEFAULT_ZOOM);
      window.L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 19,
        attribution: "&copy; OpenStreetMap contributors"
      }).addTo(map);
      map.on("click", function (event) {
        setPick(event.latlng.lat, event.latlng.lng);
      });
    }
    // The dialog was hidden while the map was created, so the size is stale.
    setTimeout(function () { map.invalidateSize(); }, 50);
  }

  function closeModal() {
    if (modal) modal.hidden = true;
  }

  function setPick(lat, lng) {
    picked = { name: "Picked place", lat: lat, lng: lng };
    if (marker) marker.setLatLng([lat, lng]);
    else marker = window.L.marker([lat, lng]).addTo(map);
    if (saveBtn) saveBtn.disabled = false;
    if (gmaps) {
      gmaps.href = "https://www.google.com/maps/search/?api=1&query=" +
        encodeURIComponent(lat + "," + lng);
      gmaps.hidden = false;
    }
    if (hint) hint.textContent = "Finding the place name...";
    reverseGeocode(lat, lng).then(function (name) {
      if (!picked || picked.lat !== lat || picked.lng !== lng) return;
      picked.name = name;
      if (hint) hint.textContent = name;
    });
  }

  if (pickBtn && modal) {
    pickBtn.addEventListener("click", openModal);
  }
  if (closeBtn) closeBtn.addEventListener("click", closeModal);
  if (cancelBtn) cancelBtn.addEventListener("click", closeModal);
  if (modal) {
    modal.addEventListener("click", function (event) {
      if (event.target === modal) closeModal();
    });
  }
  if (saveBtn) {
    saveBtn.addEventListener("click", function () {
      if (!picked) return;
      savePlace(picked);
      closeModal();
    });
  }

  showSaved();
})();
