// Einsatzkarte (Issue #35) mit Leaflet und OpenStreetMap-Kacheln.
// OSM verlangt für Kacheln einen Referer (Tile Usage Policy), deshalb wird die
// Referrer-Policy der Kacheln ausdrücklich gesetzt, und der Hinweis auf OSM
// steht immer unten rechts in der Karte.
(function () {
  var TILES = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
  var ATTRIBUTION = '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a>';
  var DEFAULT_VIEW = [51.1657, 10.4515]; // Mitte Deutschland
  L.Icon.Default.imagePath = "/static/vendor/leaflet/images/";

  function baseMap(el, opts) {
    var map = L.map(el, opts || {});
    L.tileLayer(TILES, {
      maxZoom: 19,
      attribution: ATTRIBUTION,
      referrerPolicy: "strict-origin-when-cross-origin",
    }).addTo(map);
    return map;
  }

  // Übersicht aller Einsätze (Issue #40): farbige Punkte je Art, gruppiert
  window.einsatzMapOverview = function (el, points, colors) {
    var map = baseMap(el);
    var cluster = L.markerClusterGroup({ showCoverageOnHover: false, maxClusterRadius: 45 });
    var byArt = {};
    points.forEach(function (p) {
      var m = L.circleMarker([p.lat, p.lon], {
        radius: 8, weight: 2, color: "#fff", fillColor: colors[p.art] || "#888", fillOpacity: 0.95,
      });
      var div = document.createElement("div");
      var a = document.createElement("a");
      a.href = "/einsaetze/" + p.id;
      a.textContent = "Einsatz #" + p.nummer;
      var b = document.createElement("strong");
      b.appendChild(a);
      div.appendChild(b);
      [p.datum + " · " + p.art, p.stichwort, p.ort].forEach(function (t) {
        if (!t) return;
        div.appendChild(document.createElement("br"));
        div.appendChild(document.createTextNode(t));
      });
      m.bindPopup(div);
      (byArt[p.art] = byArt[p.art] || []).push(m);
    });
    function fit() {
      var layers = cluster.getLayers();
      if (layers.length) {
        map.fitBounds(L.featureGroup(layers).getBounds().pad(0.15), { maxZoom: 15 });
      } else {
        map.setView(DEFAULT_VIEW, 6);
      }
    }
    function show(arts) {
      cluster.clearLayers();
      arts.forEach(function (art) { cluster.addLayers(byArt[art] || []); });
      fit();
    }
    map.addLayer(cluster);
    window.addEventListener("beforeprint", function () { map.invalidateSize(); fit(); });
    return { show: show };
  };

  // Nur anzeigen (Einsatzdetail)
  window.einsatzMapView = function (el, lat, lon) {
    var map = baseMap(el, { scrollWheelZoom: false });
    map.setView([lat, lon], 16);
    L.marker([lat, lon]).addTo(map);
    window.addEventListener("beforeprint", function () { map.invalidateSize(); });
  };

  // Formular: Adresse suchen, Nadel per Ziehen oder Klick setzen
  window.einsatzMapPicker = function (cfg) {
    var latIn = cfg.lat, lonIn = cfg.lon, msg = cfg.message;
    var map = baseMap(cfg.el);
    var marker = null;

    function setPos(lat, lon, zoom) {
      latIn.value = lat.toFixed(6);
      lonIn.value = lon.toFixed(6);
      if (!marker) {
        marker = L.marker([lat, lon], { draggable: true }).addTo(map);
        marker.on("dragend", function () {
          var p = marker.getLatLng();
          latIn.value = p.lat.toFixed(6);
          lonIn.value = p.lng.toFixed(6);
        });
      } else {
        marker.setLatLng([lat, lon]);
      }
      if (zoom) map.setView([lat, lon], zoom);
      cfg.clear.hidden = false;
    }

    if (latIn.value && lonIn.value) {
      setPos(parseFloat(latIn.value), parseFloat(lonIn.value), 16);
    } else {
      map.setView(DEFAULT_VIEW, 6);
    }

    map.on("click", function (e) {
      setPos(e.latlng.lat, e.latlng.lng, null);
      msg.textContent = "Stecknadel gesetzt.";
    });

    cfg.clear.addEventListener("click", function () {
      if (marker) { map.removeLayer(marker); marker = null; }
      latIn.value = ""; lonIn.value = "";
      cfg.clear.hidden = true;
      msg.textContent = "Stecknadel entfernt, der Einsatz hat dann keine Karte.";
    });

    cfg.search.addEventListener("click", function () {
      var q = (cfg.address.value || "").trim() || (cfg.ort.value || "").trim();
      if (!q) { msg.textContent = "Bitte zuerst eine Adresse eintragen."; return; }
      msg.textContent = "Suche …";
      cfg.search.disabled = true;
      fetch("/geocode?q=" + encodeURIComponent(q), { credentials: "same-origin" })
        .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
        .then(function (res) {
          if (!res.ok) { msg.textContent = res.d.error || "Nicht gefunden."; return; }
          setPos(res.d.lat, res.d.lon, 16);
          msg.textContent = "Gefunden: " + res.d.name + ". Passt es nicht genau, zieh die Stecknadel an die richtige Stelle.";
        })
        .catch(function () { msg.textContent = "Suche gerade nicht möglich. Du kannst die Stecknadel von Hand setzen."; })
        .finally(function () { cfg.search.disabled = false; });
    });

    // Karte war evtl. unsichtbar beim Aufbau
    setTimeout(function () { map.invalidateSize(); }, 200);
  };
})();
