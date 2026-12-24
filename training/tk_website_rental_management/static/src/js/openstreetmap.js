/** @odoo-module **/
import { rpc } from "@web/core/network/rpc";
async function mainMapOSM() {
    function locationData(
        locationURL,
        locationImg,
        locationTitle,
        locationAddress,
        locationCategory,
        propertyAmount,
        locationRevievsCounter,
        locationStatus
    ) {
        return (
            '<div class="map-popup-wrap open-street-map">' +
                '<div class="map-popup">' +
                    '<div class="infoBox-close">' +
                        '<i class="fal fa-times"></i>' +
                    '</div>' +
                    '<a href="' + locationURL + '" class="listing-img-content fl-wrap">' +
                        '<div class="infobox-status ' + locationStatus + '">' +
                            locationStatus +
                        '</div>' +
                        '<img src="' + locationImg + '" alt="">' +
                        '<div class="card-popup-raining map-card-rainting">' +
                            '<span class="map-popup-reviews-count">' +
                                propertyAmount +
                            '</span>' +
                        '</div>' +
                    '</a>' +
                    '<div class="listing-content">' +
                        '<div class="listing-content-item fl-wrap">' +
                            '<div class="map-popup-location-category yg-bg">' +
                                '<i class="fal ' + locationCategory + ' map-prop-icon"></i>' +
                            '</div>' +
                            '<div class="listing-title fl-wrap">' +
                                '<h4>' +
                                    '<a href="' + locationURL + '">' +
                                        locationTitle +
                                    '</a>' +
                                '</h4>' +
                                '<div class="map-popup-location-info">' +
                                    '<i class="fas fa-map-marker-alt"></i>' +
                                    locationAddress +
                                '</div>' +
                            '</div>' +
                            '<div class="map-popup-footer">' +
                                '<a href="' + locationURL + '" class="main-link">' +
                                    'Details' +
                                '</a>' +
                            '</div>' +
                        '</div>' +
                    '</div>' +
                '</div>' +
            '</div>'
        );
    }

    // ============================================
    // GEOCODING HELPER (Nominatim / OpenStreetMap)
    // ============================================
    async function geocodeAddress(query) {
        try {
            const response = await fetch(
                'https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' +
                encodeURIComponent(query)
            );
            const data = await response.json();
            if (data && data.length > 0) {
                return [parseFloat(data[0].lat), parseFloat(data[0].lon)];
            }
        } catch (error) {
            console.error('Geocoding failed:', error);
        }
        return null;
    }

    let latitude;
    let longitude;
    let zoom_level;
    let map_center;
    let locations = [];
    let url_data = window.location.href.split(window.location.origin)[1];
    let query_str = url_data.split('?')[1];

    await rpc("/map" + window.location.pathname, {
        'param': query_str
    }).then(function (results) {
        if (results && results['properties']) {
            results['properties'].forEach(function (result) {
                locations.push([
                    locationData(
                        result[0],
                        result[1],
                        result[2],
                        result[3],
                        result[4],
                        result[5],
                        result[6],
                        result[7]
                    ),
                    result[8],  // latitude
                    result[9],  // longitude
                    result[10],
                    result[11]
                ]);
            });
            map_center = results['center'];
            latitude = results['latitude'];
            longitude = results['longitude'];
            zoom_level = results['zoom_level'];
        }
    });

    // ============================================
    // DETERMINE MAP CENTER
    // ============================================
    let centerCoords = null;
    if (map_center) {
        if (
            Array.isArray(map_center) &&
            map_center.length === 2 &&
            !isNaN(parseFloat(map_center[0])) &&
            !isNaN(parseFloat(map_center[1]))
        ) {
            centerCoords = [parseFloat(map_center[0]), parseFloat(map_center[1])];
        } else {
            centerCoords = await geocodeAddress(map_center);
        }
    }
    if (
        !centerCoords &&
        latitude !== undefined && latitude !== null &&
        longitude !== undefined && longitude !== null
    ) {
        centerCoords = [latitude, longitude];
    }
    if (!centerCoords && locations.length > 0) {
        centerCoords = [locations[0][1], locations[0][2]];
    }
    if (!centerCoords) {
        centerCoords = [0, 0];
    }

    // ============================================
    // DETERMINE ZOOM LEVEL
    // ============================================
    let initialZoom = zoom_level;
    if (initialZoom === undefined || initialZoom === null) {
        initialZoom = locations.length <= 1 ? 13 : 5;
    }

    // ============================================
    // MAP INIT
    // ============================================
    const map = L.map('open-street-map', {
        zoomControl: false,
        scrollWheelZoom: false,
        doubleClickZoom: false
        }).setView(centerCoords, initialZoom);

    // Create custom zoom control buttons dynamically
    const mapEl = document.getElementById('open-street-map');
    if (mapEl) {
        const zoomInBtn = document.createElement('div');
        zoomInBtn.className = 'mapzoom-in';
        const zoomOutBtn = document.createElement('div');
        zoomOutBtn.className = 'mapzoom-out';
        mapEl.appendChild(zoomInBtn);
        mapEl.appendChild(zoomOutBtn);
    }

    // ============================================
    // POPUP DOM-READY — close button handler
    // ============================================
    // Leaflet equivalent of google.maps.event.addListener(ib, 'domready', …)
    // Fires every time a popup is inserted into the DOM so the
    // .infoBox-close button is always wired up, even after re-opens.
    map.on('popupopen', function (e) {
        $(e.popup.getElement())
            .find('.infoBox-close')
            .off('click')           // remove any stale handler first
            .on('click', function (ev) {
                ev.preventDefault();
                e.popup._source.closePopup();   // close this specific popup
                $('.gm-marker-wrap').removeClass('clicked infoBox-opened');
            });
    });

    // ============================================
    // TILE LAYER — Google Maps style with automatic OSM fallback
    // ============================================
    // Primary  : Google Roadmap tiles (same look as Google Maps).
    // Fallback : Standard OpenStreetMap tiles, loaded automatically
    //            whenever a Google tile fails (blocked, no access, etc.).
    //
    // How it works:
    //   1. A single Google tile is fetched as a test before adding any layer.
    //   2. If it loads  → Google tile layer is used for the whole map.
    //   3. If it errors → OSM tile layer is used instead.
    //   4. Even after the Google layer is added, every tile that fails
    //      individually is swapped out for its OSM equivalent on the fly,
    //      so the map never shows broken/empty tiles.

    const GOOGLE_TILE_URL = 'https://mt{s}.google.com/vt/lyrs=m&x={x}&y={y}&z={z}';
    const OSM_TILE_URL    = 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png';

    const googleLayer = L.tileLayer(GOOGLE_TILE_URL, {
        subdomains : ['0', '1', '2', '3'],
        attribution: '&copy; <a href="https://maps.google.com">Google Maps</a>',
        maxZoom    : 20
    });

    const osmLayer = L.tileLayer(OSM_TILE_URL, {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom    : 19
    });

    // ---- per-tile fallback: swap any broken Google tile to OSM on the fly ----
    googleLayer.on('tileerror', function (errorEvent) {
        const tile = errorEvent.tile;
        if (tile && !tile.dataset.fallback) {
            tile.dataset.fallback = '1';
            const coords = errorEvent.coords;
            if (coords) {
                tile.src = OSM_TILE_URL
                    .replace('{s}', 'a')
                    .replace('{z}', coords.z)
                    .replace('{x}', coords.x)
                    .replace('{y}', coords.y);
            }
        }
    });

    // ---- initial connectivity test: probe one Google tile ----
    (function loadTileLayer() {
        const testZ = initialZoom || 5;
        const testX = Math.floor(Math.pow(2, testZ) / 2);
        const testY = Math.floor(Math.pow(2, testZ) / 2);
        const testURL =
            'https://mt0.google.com/vt/lyrs=m' +
            '&x=' + testX + '&y=' + testY + '&z=' + testZ;

        const img = new Image();
        img.onload  = function () { googleLayer.addTo(map); };  // Google OK
        img.onerror = function () { osmLayer.addTo(map);    };  // fallback
        img.src = testURL;
    })();

    // ============================================
    // CUSTOM ICON  — Google Maps bubble style
    // ============================================
    // Matches the style in your Google Maps screenshot:
    //   • White rounded pill/bubble containing a square property thumbnail
    //   • Green circular badge in the bottom-right corner showing the count
    //   • A small downward-pointing tail at the bottom centre of the bubble
    // ============================================
    function createMarkerIcon(markerImg, markerCount) {
        return L.divIcon({
            className: '',
            html:
                '<div class="gm-marker-wrap">' +
                    '<div class="gm-marker-bubble">' +
                        '<img src="' + markerImg + '" alt="" class="gm-marker-img">' +
                        '<span class="gm-marker-badge"> <span class="gm-marker-badge-text">' + markerCount + '</span> </span>' +
                    '</div>' +
                    '<div class="gm-marker-tail"></div>' +
                '</div>',
            // The icon is 64 px wide; the anchor sits at the bottom-centre
            // tip of the tail so the marker points precisely at the location.
            iconSize:   [64, 76],
            iconAnchor: [32, 76],
            popupAnchor:[0, -80]
        });
    }

    // ============================================
    // INJECT MARKER STYLES (once)
    // ============================================
    if (!document.getElementById('gm-marker-styles')) {
        const style = document.createElement('style');
        style.id = 'gm-marker-styles';
        style.textContent = `
            /* Outer wrapper — no background, just stacks bubble + tail */
            .gm-marker-wrap {
                display: flex;
                flex-direction: column;
                align-items: center;
                width: 64px;
                cursor: pointer;
                filter: drop-shadow(0 2px 6px rgba(0,0,0,0.30));
            }

            /* White rounded bubble containing the property image */
            .gm-marker-bubble {
                position: relative;
                width: 58px;
                height: 58px;
                background: #ffffff;
                border-radius: 50%;
                border: 2.5px solid #ffffff;
                overflow: visible;
            }

            /* Property thumbnail fills the bubble */
            .gm-marker-img {
                width: 100%;
                height: 100%;
                object-fit: cover;
                border-radius: 50%;
                display: block;
            }

            /* Green circular count badge — bottom-right corner */
            .gm-marker-badge {
                position: absolute;
                top: -5px;
                right: -5px;
                width: 22px;
                height: 22px;
                background: #4caf50;
                color: #ffffff;
                font-size: 11px;
                font-weight: 700;
                line-height: 22px;
                text-align: center;
                border-radius: 50%;
                border: 2px solid #ffffff;
                z-index: 10;
            }
            
            .gm-marker-badge-text {
                position: absolute;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
            }

            /* Downward-pointing triangle tail */
            .gm-marker-tail {
                width: 0;
                height: 0;
                border-left:  8px solid transparent;
                border-right: 8px solid transparent;
                border-top:   10px solid #ffffff;
                margin-top: -1px;
            }

            /* Highlighted state when clicked / hovered */
            .gm-marker-wrap.clicked .gm-marker-bubble {
                border-color: #4caf50;
                box-shadow: 0 0 0 3px rgba(76,175,80,0.35);
            }
            .gm-marker-wrap.clicked .gm-marker-tail {
                border-top-color: #4caf50;
            }
        `;
        document.head.appendChild(style);
    }

    // ============================================
    // CREATE MARKERS & CLICKING MARKER EFECT
    // ============================================
    let allMarkers = [];
    const markersByIndex = {};

    for (let i = 0; i < locations.length; i++) {
        let markerImg   = locations[i][4];
        let markerCount = locations[i][3] + 1;

        const marker = L.marker(
            [locations[i][1], locations[i][2]],
            { icon: createMarkerIcon(markerImg, markerCount) }
        ).addTo(map);

        marker.bindPopup(locations[i][0], {
            closeButton: false,
            offset: [0, -30],
            className: 'open-street-map-popup'
        });

        marker.on('click', function () {
            currentInfobox = i;
            map.flyTo(
                [locations[i][1], locations[i][2]],
                Math.max(map.getZoom(), 10),
                { duration: 1 }
            );
            $('.gm-marker-wrap').removeClass('clicked infoBox-opened');
            $(marker._icon)
                .find('.gm-marker-wrap')
                .addClass('clicked infoBox-opened');
        });

        allMarkers.push(marker);
        markersByIndex[i] = marker;
    }

    // ============================================
    // FIT TO DATA $ ADJUST THE MAP BASED ON MARKER
    // ============================================
    if (
        !map_center &&
        (zoom_level === undefined || zoom_level === null) &&
        allMarkers.length > 0
    ) {
        const group = L.featureGroup(allMarkers);
        map.fitBounds(group.getBounds().pad(0.2));
    }

    // ============================================
    // PROPERTY CARD HOVER
    // ============================================
    $(".property-card").hover(
        function () {
            const index = $(this).data("index") || 0;
            const marker = markersByIndex[index];
            if (!marker) { return; }
            map.flyTo(
                [locations[index][1], locations[index][2]],
                Math.max(map.getZoom(), 10),
                { duration: 1 }
            );
            marker.openPopup();
            $('.gm-marker-wrap').removeClass('clicked');
            if (marker._icon) {
                $(marker._icon).find('.gm-marker-wrap').addClass('clicked');
            }
        },
        function () {
            const index = $(this).data("index") || 0;
            const marker = markersByIndex[index];
            if (marker) { marker.closePopup(); }
            $('.gm-marker-wrap').removeClass('clicked');
        }
    );

    // ============================================
    // NEXT / PREVIOUS FOR SEE MARKER
    // ============================================
    let currentInfobox = 0;

    $('.nextmap-nav').on("click", function (e) {
        e.preventDefault();
        currentInfobox++;
        if (currentInfobox >= allMarkers.length) { currentInfobox = 0; }
        const marker = allMarkers[currentInfobox];
        map.flyTo(marker.getLatLng(), 15);
        marker.openPopup();
    });

    $('.prevmap-nav').on("click", function (e) {
        e.preventDefault();
        currentInfobox--;
        if (currentInfobox < 0) { currentInfobox = allMarkers.length - 1; }
        const marker = allMarkers[currentInfobox];
        map.flyTo(marker.getLatLng(), 15);
        marker.openPopup();
    });

    // ============================================
    // SCROLL ENABLE / DISABLE
    // ============================================
    $('.scrollContorl').on("click", function (e) {
        e.preventDefault();
        $(this).toggleClass("enabledsroll");
        if ($(this).hasClass("enabledsroll")) {
            map.scrollWheelZoom.enable();
        } else {
            map.scrollWheelZoom.disable();
        }
    });

    // ============================================
    // GEOLOCATION
    // ============================================
    $(".geoLocation, .input-with-icon.location a").on("click", function (e) {
        e.preventDefault();
        if (navigator.geolocation) {
            navigator.geolocation.getCurrentPosition(function (position) {
                const lat = position.coords.latitude;
                const lng = position.coords.longitude;
                map.flyTo([lat, lng], 12);
                const avrtimg = $(".avatar-img").attr("data-srcav");
                const userIcon = L.divIcon({
                    className: '',
                    html:
                        '<div class="user-map-marker">' +
                            '<img src="' + avrtimg + '">' +
                        '</div>',
                    iconSize:   [50, 50],
                    iconAnchor: [25, 25]
                });
                L.marker([lat, lng], { icon: userIcon }).addTo(map);
            });
        }
    });

    // ============================================
    // CUSTOM ZOOM BUTTONS
    // ============================================
    $('.mapzoom-in').on('click',  function () { map.zoomIn();  });
    $('.mapzoom-out').on('click', function () { map.zoomOut(); });

    // ============================================
    // RESIZE FIX
    // ============================================
    window.addEventListener('resize', function () { map.invalidateSize(); });
}

// ============================================
// INIT
// ============================================
$(document).ready(function () {
    const map = document.getElementById('open-street-map');
    if (map) { mainMapOSM(); }
});


// /** @odoo-module **/
// import { rpc } from "@web/core/network/rpc";
// async function mainMapOSM() {
//     function locationData(
//         locationURL,
//         locationImg,
//         locationTitle,
//         locationAddress,
//         locationCategory,
//         propertyAmount,
//         locationRevievsCounter,
//         locationStatus
//     ) {
//         return (
//             '<div class="map-popup-wrap open-street-map">' +
//                 '<div class="map-popup">' +
//                     '<div class="infoBox-close">' +
//                         '<i class="fal fa-times"></i>' +
//                     '</div>' +
//                     '<a href="' + locationURL + '" class="listing-img-content fl-wrap">' +
//                         '<div class="infobox-status ' + locationStatus + '">' +
//                             locationStatus +
//                         '</div>' +
//                         '<img src="' + locationImg + '" alt="">' +
//                         '<div class="card-popup-raining map-card-rainting">' +
//                             '<span class="map-popup-reviews-count">' +
//                                 propertyAmount +
//                             '</span>' +
//                         '</div>' +
//                     '</a>' +
//                     '<div class="listing-content">' +
//                         '<div class="listing-content-item fl-wrap">' +
//                             '<div class="map-popup-location-category yg-bg">' +
//                                 '<i class="fal ' + locationCategory + ' map-prop-icon"></i>' +
//                             '</div>' +
//                             '<div class="listing-title fl-wrap">' +
//                                 '<h4>' +
//                                     '<a href="' + locationURL + '">' +
//                                         locationTitle +
//                                     '</a>' +
//                                 '</h4>' +
//                                 '<div class="map-popup-location-info">' +
//                                     '<i class="fas fa-map-marker-alt"></i>' +
//                                     locationAddress +
//                                 '</div>' +
//                             '</div>' +
//                             '<div class="map-popup-footer">' +
//                                 '<a href="' + locationURL + '" class="main-link">' +
//                                     'Details' +
//                                 '</a>' +
//                             '</div>' +
//                         '</div>' +
//                     '</div>' +
//                 '</div>' +
//             '</div>'
//         );
//     }
//
//     // ============================================
//     // GEOCODING HELPER (Nominatim / OpenStreetMap)
//     // ============================================
//     async function geocodeAddress(query) {
//         try {
//             const response = await fetch(
//                 'https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' +
//                 encodeURIComponent(query)
//             );
//             const data = await response.json();
//             if (data && data.length > 0) {
//                 return [parseFloat(data[0].lat), parseFloat(data[0].lon)];
//             }
//         } catch (error) {
//             console.error('Geocoding failed:', error);
//         }
//         return null;
//     }
//
//     let latitude;
//     let longitude;
//     let zoom_level;
//     let map_center;
//     let locations = [];
//     let url_data = window.location.href.split(window.location.origin)[1];
//     let query_str = url_data.split('?')[1];
//
//     await rpc("/map" + window.location.pathname, {
//         'param': query_str
//     }).then(function (results) {
//         if (results && results['properties']) {
//             results['properties'].forEach(function (result) {
//                 locations.push([
//                     locationData(
//                         result[0],
//                         result[1],
//                         result[2],
//                         result[3],
//                         result[4],
//                         result[5],
//                         result[6],
//                         result[7]
//                     ),
//                     result[8],  // latitude
//                     result[9],  // longitude
//                     result[10],
//                     result[11]
//                 ]);
//             });
//             map_center = results['center'];
//             latitude = results['latitude'];
//             longitude = results['longitude'];
//             zoom_level = results['zoom_level'];
//         }
//     });
//
//     // ============================================
//     // DETERMINE MAP CENTER
//     // ============================================
//     let centerCoords = null;
//     if (map_center) {
//         if (
//             Array.isArray(map_center) &&
//             map_center.length === 2 &&
//             !isNaN(parseFloat(map_center[0])) &&
//             !isNaN(parseFloat(map_center[1]))
//         ) {
//             centerCoords = [parseFloat(map_center[0]), parseFloat(map_center[1])];
//         } else {
//             centerCoords = await geocodeAddress(map_center);
//         }
//     }
//     if (
//         !centerCoords &&
//         latitude !== undefined && latitude !== null &&
//         longitude !== undefined && longitude !== null
//     ) {
//         centerCoords = [latitude, longitude];
//     }
//     if (!centerCoords && locations.length > 0) {
//         centerCoords = [locations[0][1], locations[0][2]];
//     }
//     if (!centerCoords) {
//         centerCoords = [0, 0];
//     }
//
//     // ============================================
//     // DETERMINE ZOOM LEVEL
//     // ============================================
//     let initialZoom = zoom_level;
//     if (initialZoom === undefined || initialZoom === null) {
//         initialZoom = locations.length <= 1 ? 13 : 5;
//     }
//
//     // ============================================
//     // MAP INIT
//     // ============================================
//     const map = L.map('open-street-map', {
//         zoomControl: false,
//         scrollWheelZoom: false
//     }).setView(centerCoords, initialZoom);
//
//     // ============================================
//     // POPUP DOM-READY — close button handler
//     // ============================================
//     // Leaflet equivalent of google.maps.event.addListener(ib, 'domready', …)
//     // Fires every time a popup is inserted into the DOM so the
//     // .infoBox-close button is always wired up, even after re-opens.
//     map.on('popupopen', function (e) {
//         $(e.popup.getElement())
//             .find('.infoBox-close')
//             .off('click')           // remove any stale handler first
//             .on('click', function (ev) {
//                 ev.preventDefault();
//                 e.popup._source.closePopup();   // close this specific popup
//                 $('.gm-marker-wrap').removeClass('clicked infoBox-opened');
//             });
//     });
//
//     // ============================================
//     // TILE LAYER
//     // ============================================
//     L.tileLayer(
//         'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
//         {
//             attribution: '&copy; OpenStreetMap contributors'
//         }
//     ).addTo(map);
//
//     // ============================================
//     // CUSTOM ICON  — Google Maps bubble style
//     // ============================================
//     // Matches the style in your Google Maps screenshot:
//     //   • White rounded pill/bubble containing a square property thumbnail
//     //   • Green circular badge in the bottom-right corner showing the count
//     //   • A small downward-pointing tail at the bottom centre of the bubble
//     // ============================================
//     function createMarkerIcon(markerImg, markerCount) {
//         return L.divIcon({
//             className: '',
//             html:
//                 '<div class="gm-marker-wrap">' +
//                     '<div class="gm-marker-bubble">' +
//                         '<img src="' + markerImg + '" alt="" class="gm-marker-img">' +
//                         '<span class="gm-marker-badge">' + markerCount + '</span>' +
//                     '</div>' +
//                     '<div class="gm-marker-tail"></div>' +
//                 '</div>',
//             // The icon is 64 px wide; the anchor sits at the bottom-centre
//             // tip of the tail so the marker points precisely at the location.
//             iconSize:   [64, 76],
//             iconAnchor: [32, 76],
//             popupAnchor:[0, -80]
//         });
//     }
//
//     // ============================================
//     // INJECT MARKER STYLES (once)
//     // ============================================
//     if (!document.getElementById('gm-marker-styles')) {
//         const style = document.createElement('style');
//         style.id = 'gm-marker-styles';
//         style.textContent = `
//             /* Outer wrapper — no background, just stacks bubble + tail */
//             .gm-marker-wrap {
//                 display: flex;
//                 flex-direction: column;
//                 align-items: center;
//                 width: 64px;
//                 cursor: pointer;
//                 filter: drop-shadow(0 2px 6px rgba(0,0,0,0.30));
//             }
//
//             /* White rounded bubble containing the property image */
//             .gm-marker-bubble {
//                 position: relative;
//                 width: 58px;
//                 height: 58px;
//                 background: #ffffff;
//                 border-radius: 14px;
//                 border: 2.5px solid #ffffff;
//                 overflow: visible;
//             }
//
//             /* Property thumbnail fills the bubble */
//             .gm-marker-img {
//                 width: 100%;
//                 height: 100%;
//                 object-fit: cover;
//                 border-radius: 11px;
//                 display: block;
//             }
//
//             /* Green circular count badge — bottom-right corner */
//             .gm-marker-badge {
//                 position: absolute;
//                 bottom: -8px;
//                 right: -8px;
//                 width: 22px;
//                 height: 22px;
//                 background: #4caf50;
//                 color: #ffffff;
//                 font-size: 11px;
//                 font-weight: 700;
//                 line-height: 22px;
//                 text-align: center;
//                 border-radius: 50%;
//                 border: 2px solid #ffffff;
//                 z-index: 10;
//             }
//
//             /* Downward-pointing triangle tail */
//             .gm-marker-tail {
//                 width: 0;
//                 height: 0;
//                 border-left:  8px solid transparent;
//                 border-right: 8px solid transparent;
//                 border-top:   10px solid #ffffff;
//                 margin-top: -1px;
//             }
//
//             /* Highlighted state when clicked / hovered */
//             .gm-marker-wrap.clicked .gm-marker-bubble {
//                 border-color: #4caf50;
//                 box-shadow: 0 0 0 3px rgba(76,175,80,0.35);
//             }
//             .gm-marker-wrap.clicked .gm-marker-tail {
//                 border-top-color: #4caf50;
//             }
//         `;
//         document.head.appendChild(style);
//     }
//
//     // ============================================
//     // MARKERS
//     // ============================================
//     let allMarkers = [];
//     const markersByIndex = {};
//
//     for (let i = 0; i < locations.length; i++) {
//         let markerImg   = locations[i][4];
//         let markerCount = locations[i][3] + 1;
//
//         const marker = L.marker(
//             [locations[i][1], locations[i][2]],
//             { icon: createMarkerIcon(markerImg, markerCount) }
//         ).addTo(map);
//
//         marker.bindPopup(locations[i][0], {
//             closeButton: false,
//             offset: [0, -30]
//         });
//
//         marker.on('click', function () {
//             currentInfobox = i;
//             map.flyTo(
//                 [locations[i][1], locations[i][2]],
//                 Math.max(map.getZoom(), 10),
//                 { duration: 1 }
//             );
//             $('.gm-marker-wrap').removeClass('clicked infoBox-opened');
//             $(marker._icon)
//                 .find('.gm-marker-wrap')
//                 .addClass('clicked infoBox-opened');
//         });
//
//         allMarkers.push(marker);
//         markersByIndex[i] = marker;
//     }
//
//     // ============================================
//     // FIT TO DATA
//     // ============================================
//     if (
//         !map_center &&
//         (zoom_level === undefined || zoom_level === null) &&
//         allMarkers.length > 0
//     ) {
//         const group = L.featureGroup(allMarkers);
//         map.fitBounds(group.getBounds().pad(0.2));
//     }
//
//     // ============================================
//     // PROPERTY CARD HOVER
//     // ============================================
//     $(".property-card").hover(
//         function () {
//             const index = $(this).data("index") || 0;
//             const marker = markersByIndex[index];
//             if (!marker) { return; }
//             map.flyTo(
//                 [locations[index][1], locations[index][2]],
//                 Math.max(map.getZoom(), 10),
//                 { duration: 1 }
//             );
//             marker.openPopup();
//             $('.gm-marker-wrap').removeClass('clicked');
//             if (marker._icon) {
//                 $(marker._icon).find('.gm-marker-wrap').addClass('clicked');
//             }
//         },
//         function () {
//             const index = $(this).data("index") || 0;
//             const marker = markersByIndex[index];
//             if (marker) { marker.closePopup(); }
//             $('.gm-marker-wrap').removeClass('clicked');
//         }
//     );
//
//     // ============================================
//     // NEXT / PREVIOUS
//     // ============================================
//     let currentInfobox = 0;
//
//     $('.nextmap-nav').on("click", function (e) {
//         e.preventDefault();
//         currentInfobox++;
//         if (currentInfobox >= allMarkers.length) { currentInfobox = 0; }
//         const marker = allMarkers[currentInfobox];
//         map.flyTo(marker.getLatLng(), 15);
//         marker.openPopup();
//     });
//
//     $('.prevmap-nav').on("click", function (e) {
//         e.preventDefault();
//         currentInfobox--;
//         if (currentInfobox < 0) { currentInfobox = allMarkers.length - 1; }
//         const marker = allMarkers[currentInfobox];
//         map.flyTo(marker.getLatLng(), 15);
//         marker.openPopup();
//     });
//
//     // ============================================
//     // SCROLL ENABLE / DISABLE
//     // ============================================
//     $('.scrollContorl').on("click", function (e) {
//         e.preventDefault();
//         $(this).toggleClass("enabledsroll");
//         if ($(this).hasClass("enabledsroll")) {
//             map.scrollWheelZoom.enable();
//         } else {
//             map.scrollWheelZoom.disable();
//         }
//     });
//
//     // ============================================
//     // GEOLOCATION
//     // ============================================
//     $(".geoLocation, .input-with-icon.location a").on("click", function (e) {
//         e.preventDefault();
//         if (navigator.geolocation) {
//             navigator.geolocation.getCurrentPosition(function (position) {
//                 const lat = position.coords.latitude;
//                 const lng = position.coords.longitude;
//                 map.flyTo([lat, lng], 12);
//                 const avrtimg = $(".avatar-img").attr("data-srcav");
//                 const userIcon = L.divIcon({
//                     className: '',
//                     html:
//                         '<div class="user-map-marker">' +
//                             '<img src="' + avrtimg + '">' +
//                         '</div>',
//                     iconSize:   [50, 50],
//                     iconAnchor: [25, 25]
//                 });
//                 L.marker([lat, lng], { icon: userIcon }).addTo(map);
//             });
//         }
//     });
//
//     // ============================================
//     // CUSTOM ZOOM BUTTONS
//     // ============================================
//     $('.mapzoom-in').on('click',  function () { map.zoomIn();  });
//     $('.mapzoom-out').on('click', function () { map.zoomOut(); });
//
//     // ============================================
//     // RESIZE FIX
//     // ============================================
//     window.addEventListener('resize', function () { map.invalidateSize(); });
// }
//
// // ============================================
// // INIT
// // ============================================
// $(document).ready(function () {
//     const map = document.getElementById('open-street-map');
//     if (map) { mainMapOSM(); }
// });
//
//
//
//
//
//
//
//
//
// // /** @odoo-module **/
// // import { rpc } from "@web/core/network/rpc";
// // async function mainMapOSM() {
// //     function locationData(
// //         locationURL,
// //         locationImg,
// //         locationTitle,
// //         locationAddress,
// //         locationCategory,
// //         propertyAmount,
// //         locationRevievsCounter,
// //         locationStatus
// //     ) {
// //         return (
// //             '<div class="map-popup-wrap open-street-map">' +
// //                 '<div class="map-popup">' +
// //                     '<div class="infoBox-close">' +
// //                         '<i class="fal fa-times"></i>' +
// //                     '</div>' +
// //                     '<a href="' + locationURL + '" class="listing-img-content fl-wrap">' +
// //                         '<div class="infobox-status ' + locationStatus + '">' +
// //                             locationStatus +
// //                         '</div>' +
// //                         '<img src="' + locationImg + '" alt="">' +
// //                         '<div class="card-popup-raining map-card-rainting">' +
// //                             '<span class="map-popup-reviews-count">' +
// //                                 propertyAmount +
// //                             '</span>' +
// //                         '</div>' +
// //                     '</a>' +
// //                     '<div class="listing-content">' +
// //                         '<div class="listing-content-item fl-wrap">' +
// //                             '<div class="map-popup-location-category yg-bg">' +
// //                                 '<i class="fal ' + locationCategory + ' map-prop-icon"></i>' +
// //                             '</div>' +
// //                             '<div class="listing-title fl-wrap">' +
// //                                 '<h4>' +
// //                                     '<a href="' + locationURL + '">' +
// //                                         locationTitle +
// //                                     '</a>' +
// //                                 '</h4>' +
// //                                 '<div class="map-popup-location-info">' +
// //                                     '<i class="fas fa-map-marker-alt"></i>' +
// //                                     locationAddress +
// //                                 '</div>' +
// //                             '</div>' +
// //                             '<div class="map-popup-footer">' +
// //                                 '<a href="' + locationURL + '" class="main-link">' +
// //                                     'Details' +
// //                                 '</a>' +
// //                             '</div>' +
// //                         '</div>' +
// //                     '</div>' +
// //                 '</div>' +
// //             '</div>'
// //         );
// //     }
// //
// //     // ============================================
// //     // GEOCODING HELPER (Nominatim / OpenStreetMap)
// //     // ============================================
// //     async function geocodeAddress(query) {
// //         try {
// //             const response = await fetch(
// //                 'https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' +
// //                 encodeURIComponent(query)
// //             );
// //             const data = await response.json();
// //             if (data && data.length > 0) {
// //                 return [parseFloat(data[0].lat), parseFloat(data[0].lon)];
// //             }
// //         } catch (error) {
// //             console.error('Geocoding failed:', error);
// //         }
// //         return null;
// //     }
// //
// //     let latitude;
// //     let longitude;
// //     let zoom_level;
// //     let map_center;
// //     let locations = [];
// //     let url_data = window.location.href.split(window.location.origin)[1];
// //     let query_str = url_data.split('?')[1];
// //
// //     await rpc("/map" + window.location.pathname, {
// //         'param': query_str
// //     }).then(function (results) {
// //         if (results && results['properties']) {
// //             results['properties'].forEach(function (result) {
// //                 locations.push([
// //                     locationData(
// //                         result[0],
// //                         result[1],
// //                         result[2],
// //                         result[3],
// //                         result[4],
// //                         result[5],
// //                         result[6],
// //                         result[7]
// //                     ),
// //                     result[8],  // latitude
// //                     result[9],  // longitude
// //                     result[10],
// //                     result[11]
// //                 ]);
// //             });
// //             map_center = results['center'];
// //             latitude = results['latitude'];
// //             longitude = results['longitude'];
// //             zoom_level = results['zoom_level'];
// //         }
// //     });
// //
// //     // ============================================
// //     // DETERMINE MAP CENTER
// //     // ============================================
// //     let centerCoords = null;
// //     if (map_center) {
// //         if (
// //             Array.isArray(map_center) &&
// //             map_center.length === 2 &&
// //             !isNaN(parseFloat(map_center[0])) &&
// //             !isNaN(parseFloat(map_center[1]))
// //         ) {
// //             centerCoords = [parseFloat(map_center[0]), parseFloat(map_center[1])];
// //         } else {
// //             centerCoords = await geocodeAddress(map_center);
// //         }
// //     }
// //     if (
// //         !centerCoords &&
// //         latitude !== undefined && latitude !== null &&
// //         longitude !== undefined && longitude !== null
// //     ) {
// //         centerCoords = [latitude, longitude];
// //     }
// //     if (!centerCoords && locations.length > 0) {
// //         centerCoords = [locations[0][1], locations[0][2]];
// //     }
// //     if (!centerCoords) {
// //         centerCoords = [0, 0];
// //     }
// //
// //     // ============================================
// //     // DETERMINE ZOOM LEVEL
// //     // ============================================
// //     let initialZoom = zoom_level;
// //     if (initialZoom === undefined || initialZoom === null) {
// //         initialZoom = locations.length <= 1 ? 13 : 5;
// //     }
// //
// //     // ============================================
// //     // MAP INIT
// //     // ============================================
// //     const map = L.map('open-street-map', {
// //         zoomControl: false,
// //         scrollWheelZoom: false
// //     }).setView(centerCoords, initialZoom);
// //
// //     // ============================================
// //     // TILE LAYER
// //     // ============================================
// //     L.tileLayer(
// //         'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
// //         {
// //             attribution: '&copy; OpenStreetMap contributors'
// //         }
// //     ).addTo(map);
// //
// //     // ============================================
// //     // CUSTOM ICON  — Google Maps bubble style
// //     // ============================================
// //     // Matches the style in your Google Maps screenshot:
// //     //   • White rounded pill/bubble containing a square property thumbnail
// //     //   • Green circular badge in the bottom-right corner showing the count
// //     //   • A small downward-pointing tail at the bottom centre of the bubble
// //     // ============================================
// //     function createMarkerIcon(markerImg, markerCount) {
// //         return L.divIcon({
// //             className: '',
// //             html:
// //                 '<div class="gm-marker-wrap">' +
// //                     '<div class="gm-marker-bubble">' +
// //                         '<img src="' + markerImg + '" alt="" class="gm-marker-img">' +
// //                         '<span class="gm-marker-badge">' + markerCount + '</span>' +
// //                     '</div>' +
// //                     '<div class="gm-marker-tail"></div>' +
// //                 '</div>',
// //             // The icon is 64 px wide; the anchor sits at the bottom-centre
// //             // tip of the tail so the marker points precisely at the location.
// //             iconSize:   [64, 76],
// //             iconAnchor: [32, 76],
// //             popupAnchor:[0, -80]
// //         });
// //     }
// //
// //     // ============================================
// //     // INJECT MARKER STYLES (once)
// //     // ============================================
// //     if (!document.getElementById('gm-marker-styles')) {
// //         const style = document.createElement('style');
// //         style.id = 'gm-marker-styles';
// //         style.textContent = `
// //             /* Outer wrapper — no background, just stacks bubble + tail */
// //             .gm-marker-wrap {
// //                 display: flex;
// //                 flex-direction: column;
// //                 align-items: center;
// //                 width: 64px;
// //                 cursor: pointer;
// //                 filter: drop-shadow(0 2px 6px rgba(0,0,0,0.30));
// //             }
// //
// //             /* White rounded bubble containing the property image */
// //             .gm-marker-bubble {
// //                 position: relative;
// //                 width: 58px;
// //                 height: 58px;
// //                 background: #ffffff;
// //                 border-radius: 14px;
// //                 border: 2.5px solid #ffffff;
// //                 overflow: visible;
// //             }
// //
// //             /* Property thumbnail fills the bubble */
// //             .gm-marker-img {
// //                 width: 100%;
// //                 height: 100%;
// //                 object-fit: cover;
// //                 border-radius: 11px;
// //                 display: block;
// //             }
// //
// //             /* Green circular count badge — bottom-right corner */
// //             .gm-marker-badge {
// //                 position: absolute;
// //                 bottom: -8px;
// //                 right: -8px;
// //                 width: 22px;
// //                 height: 22px;
// //                 background: #4caf50;
// //                 color: #ffffff;
// //                 font-size: 11px;
// //                 font-weight: 700;
// //                 line-height: 22px;
// //                 text-align: center;
// //                 border-radius: 50%;
// //                 border: 2px solid #ffffff;
// //                 z-index: 10;
// //             }
// //
// //             /* Downward-pointing triangle tail */
// //             .gm-marker-tail {
// //                 width: 0;
// //                 height: 0;
// //                 border-left:  8px solid transparent;
// //                 border-right: 8px solid transparent;
// //                 border-top:   10px solid #ffffff;
// //                 margin-top: -1px;
// //             }
// //
// //             /* Highlighted state when clicked / hovered */
// //             .gm-marker-wrap.clicked .gm-marker-bubble {
// //                 border-color: #4caf50;
// //                 box-shadow: 0 0 0 3px rgba(76,175,80,0.35);
// //             }
// //             .gm-marker-wrap.clicked .gm-marker-tail {
// //                 border-top-color: #4caf50;
// //             }
// //         `;
// //         document.head.appendChild(style);
// //     }
// //
// //     // ============================================
// //     // MARKERS
// //     // ============================================
// //     let allMarkers = [];
// //     const markersByIndex = {};
// //
// //     for (let i = 0; i < locations.length; i++) {
// //         let markerImg   = locations[i][4];
// //         let markerCount = locations[i][3] + 1;
// //
// //         const marker = L.marker(
// //             [locations[i][1], locations[i][2]],
// //             { icon: createMarkerIcon(markerImg, markerCount) }
// //         ).addTo(map);
// //
// //         marker.bindPopup(locations[i][0], {
// //             closeButton: false,
// //             offset: [0, -30]
// //         });
// //
// //         marker.on('click', function () {
// //             currentInfobox = i;
// //             map.flyTo(
// //                 [locations[i][1], locations[i][2]],
// //                 Math.max(map.getZoom(), 10),
// //                 { duration: 1 }
// //             );
// //             $('.gm-marker-wrap').removeClass('clicked infoBox-opened');
// //             $(marker._icon)
// //                 .find('.gm-marker-wrap')
// //                 .addClass('clicked infoBox-opened');
// //         });
// //
// //         allMarkers.push(marker);
// //         markersByIndex[i] = marker;
// //     }
// //
// //     // ============================================
// //     // FIT TO DATA
// //     // ============================================
// //     if (
// //         !map_center &&
// //         (zoom_level === undefined || zoom_level === null) &&
// //         allMarkers.length > 0
// //     ) {
// //         const group = L.featureGroup(allMarkers);
// //         map.fitBounds(group.getBounds().pad(0.2));
// //     }
// //
// //     // ============================================
// //     // PROPERTY CARD HOVER
// //     // ============================================
// //     $(".property-card").hover(
// //         function () {
// //             const index = $(this).data("index") || 0;
// //             const marker = markersByIndex[index];
// //             if (!marker) { return; }
// //             map.flyTo(
// //                 [locations[index][1], locations[index][2]],
// //                 Math.max(map.getZoom(), 10),
// //                 { duration: 1 }
// //             );
// //             marker.openPopup();
// //             $('.gm-marker-wrap').removeClass('clicked');
// //             if (marker._icon) {
// //                 $(marker._icon).find('.gm-marker-wrap').addClass('clicked');
// //             }
// //         },
// //         function () {
// //             const index = $(this).data("index") || 0;
// //             const marker = markersByIndex[index];
// //             if (marker) { marker.closePopup(); }
// //             $('.gm-marker-wrap').removeClass('clicked');
// //         }
// //     );
// //
// //     // ============================================
// //     // NEXT / PREVIOUS
// //     // ============================================
// //     let currentInfobox = 0;
// //
// //     $('.nextmap-nav').on("click", function (e) {
// //         e.preventDefault();
// //         currentInfobox++;
// //         if (currentInfobox >= allMarkers.length) { currentInfobox = 0; }
// //         const marker = allMarkers[currentInfobox];
// //         map.flyTo(marker.getLatLng(), 15);
// //         marker.openPopup();
// //     });
// //
// //     $('.prevmap-nav').on("click", function (e) {
// //         e.preventDefault();
// //         currentInfobox--;
// //         if (currentInfobox < 0) { currentInfobox = allMarkers.length - 1; }
// //         const marker = allMarkers[currentInfobox];
// //         map.flyTo(marker.getLatLng(), 15);
// //         marker.openPopup();
// //     });
// //
// //     // ============================================
// //     // SCROLL ENABLE / DISABLE
// //     // ============================================
// //     $('.scrollContorl').on("click", function (e) {
// //         e.preventDefault();
// //         $(this).toggleClass("enabledsroll");
// //         if ($(this).hasClass("enabledsroll")) {
// //             map.scrollWheelZoom.enable();
// //         } else {
// //             map.scrollWheelZoom.disable();
// //         }
// //     });
// //
// //     // ============================================
// //     // GEOLOCATION
// //     // ============================================
// //     $(".geoLocation, .input-with-icon.location a").on("click", function (e) {
// //         e.preventDefault();
// //         if (navigator.geolocation) {
// //             navigator.geolocation.getCurrentPosition(function (position) {
// //                 const lat = position.coords.latitude;
// //                 const lng = position.coords.longitude;
// //                 map.flyTo([lat, lng], 12);
// //                 const avrtimg = $(".avatar-img").attr("data-srcav");
// //                 const userIcon = L.divIcon({
// //                     className: '',
// //                     html:
// //                         '<div class="user-map-marker">' +
// //                             '<img src="' + avrtimg + '">' +
// //                         '</div>',
// //                     iconSize:   [50, 50],
// //                     iconAnchor: [25, 25]
// //                 });
// //                 L.marker([lat, lng], { icon: userIcon }).addTo(map);
// //             });
// //         }
// //     });
// //
// //     // ============================================
// //     // CUSTOM ZOOM BUTTONS
// //     // ============================================
// //     $('.mapzoom-in').on('click',  function () { map.zoomIn();  });
// //     $('.mapzoom-out').on('click', function () { map.zoomOut(); });
// //
// //     // ============================================
// //     // RESIZE FIX
// //     // ============================================
// //     window.addEventListener('resize', function () { map.invalidateSize(); });
// // }
// //
// // // ============================================
// // // INIT
// // // ============================================
// // $(document).ready(function () {
// //     const map = document.getElementById('open-street-map');
// //     if (map) { mainMapOSM(); }
// // });
// //
// //
// //
// //
// //
// //
// //
// //
// //
// // // /** @odoo-module **/
// // // import { rpc } from "@web/core/network/rpc";
// // // async function mainMapOSM() {
// // //     function locationData(
// // //         locationURL,
// // //         locationImg,
// // //         locationTitle,
// // //         locationAddress,
// // //         locationCategory,
// // //         propertyAmount,
// // //         locationRevievsCounter,
// // //         locationStatus
// // //     ) {
// // //         return (
// // //             '<div class="map-popup-wrap">' +
// // //                 '<div class="map-popup">' +
// // //                     '<div class="infoBox-close">' +
// // //                         '<i class="fal fa-times"></i>' +
// // //                     '</div>' +
// // //                     '<a href="' + locationURL + '" class="listing-img-content fl-wrap">' +
// // //                         '<div class="infobox-status ' + locationStatus + '">' +
// // //                             locationStatus +
// // //                         '</div>' +
// // //                         '<img src="' + locationImg + '" alt="">' +
// // //                         '<div class="card-popup-raining map-card-rainting">' +
// // //                             '<span class="map-popup-reviews-count">' +
// // //                                 propertyAmount +
// // //                             '</span>' +
// // //                         '</div>' +
// // //                     '</a>' +
// // //                     '<div class="listing-content">' +
// // //                         '<div class="listing-content-item fl-wrap">' +
// // //                             '<div class="map-popup-location-category yg-bg">' +
// // //                                 '<i class="fal ' + locationCategory + ' map-prop-icon"></i>' +
// // //                             '</div>' +
// // //                             '<div class="listing-title fl-wrap">' +
// // //                                 '<h4>' +
// // //                                     '<a href="' + locationURL + '">' +
// // //                                         locationTitle +
// // //                                     '</a>' +
// // //                                 '</h4>' +
// // //                                 '<div class="map-popup-location-info">' +
// // //                                     '<i class="fas fa-map-marker-alt"></i>' +
// // //                                     locationAddress +
// // //                                 '</div>' +
// // //                             '</div>' +
// // //                             '<div class="map-popup-footer">' +
// // //                                 '<a href="' + locationURL + '" class="main-link">' +
// // //                                     'Details' +
// // //                                 '</a>' +
// // //                             '</div>' +
// // //                         '</div>' +
// // //                     '</div>' +
// // //                 '</div>' +
// // //             '</div>'
// // //         );
// // //     }
// // //     // ============================================
// // //     // GEOCODING HELPER (Nominatim / OpenStreetMap)
// // //     // ============================================
// // //     // Turns an address / place-name string into [lat, lng].
// // //     // Returns null when nothing usable is found.
// // //     async function geocodeAddress(query) {
// // //         try {
// // //             const response = await fetch(
// // //                 'https://nominatim.openstreetmap.org/search?format=json&limit=1&q=' +
// // //                 encodeURIComponent(query)
// // //             );
// // //             const data = await response.json();
// // //             if (data && data.length > 0) {
// // //                 return [parseFloat(data[0].lat), parseFloat(data[0].lon)];
// // //             }
// // //         } catch (error) {
// // //             console.error('Geocoding failed:', error);
// // //         }
// // //         return null;
// // //     }
// // //     let latitude;
// // //     let longitude;
// // //     let zoom_level;
// // //     let map_center;
// // //     let locations = [];
// // //     let url_data = window.location.href.split(window.location.origin)[1];
// // //     let query_str = url_data.split('?')[1];
// // //     await rpc("/map" + window.location.pathname, {
// // //         'param': query_str
// // //     }).then(function (results) {
// // //         if (results && results['properties']) {
// // //             results['properties'].forEach(function (result) {
// // //                 locations.push([
// // //                     locationData(
// // //                         result[0],
// // //                         result[1],
// // //                         result[2],
// // //                         result[3],
// // //                         result[4],
// // //                         result[5],
// // //                         result[6],
// // //                         result[7]
// // //                     ),
// // //                     result[8], // latitude
// // //                     result[9], // longitude
// // //                     result[10],
// // //                     result[11]
// // //                 ]);
// // //             });
// // //             map_center = results['center'];
// // //             latitude = results['latitude'];
// // //             longitude = results['longitude'];
// // //             zoom_level = results['zoom_level'];
// // //         }
// // //     });
// // //     // ============================================
// // //     // DETERMINE MAP CENTER
// // //     // ============================================
// // //     // Priority:
// // //     //   1. map_center via geocoding (if it is an address string)
// // //     //   2. map_center used directly (if it is already [lat, lng])
// // //     //   3. latitude / longitude from the RPC payload
// // //     //   4. the first marker, or [0, 0] as a last resort
// // //     let centerCoords = null;
// // //     if (map_center) {
// // //         if (
// // //             Array.isArray(map_center) &&
// // //             map_center.length === 2 &&
// // //             !isNaN(parseFloat(map_center[0])) &&
// // //             !isNaN(parseFloat(map_center[1]))
// // //         ) {
// // //             // map_center already holds coordinates
// // //             centerCoords = [parseFloat(map_center[0]), parseFloat(map_center[1])];
// // //         } else {
// // //             // map_center is an address / place name -> geocode it
// // //             centerCoords = await geocodeAddress(map_center);
// // //         }
// // //     }
// // //     if (
// // //         !centerCoords &&
// // //         latitude !== undefined && latitude !== null &&
// // //         longitude !== undefined && longitude !== null
// // //     ) {
// // //         centerCoords = [latitude, longitude];
// // //     }
// // //     if (!centerCoords && locations.length > 0) {
// // //         centerCoords = [locations[0][1], locations[0][2]];
// // //     }
// // //     if (!centerCoords) {
// // //         centerCoords = [0, 0];
// // //     }
// // //     // ============================================
// // //     // DETERMINE ZOOM LEVEL (according to data)
// // //     // ============================================
// // //     // Use the zoom supplied by the RPC payload when present.
// // //     // Otherwise pick a sensible default that fitBounds() will
// // //     // refine below based on how spread out the markers are.
// // //     let initialZoom = zoom_level;
// // //     if (initialZoom === undefined || initialZoom === null) {
// // //         initialZoom = locations.length <= 1 ? 13 : 5;
// // //     }
// // //     // ============================================
// // //     // MAP INIT
// // //     // ============================================
// // //     const map = L.map('open-street-map', {
// // //         zoomControl: false,
// // //         scrollWheelZoom: false
// // //     }).setView(centerCoords, initialZoom);
// // //     // ============================================
// // //     // TILE LAYER
// // //     // ============================================
// // //     L.tileLayer(
// // //         'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',
// // //         {
// // //             attribution: '&copy; OpenStreetMap contributors'
// // //         }
// // //     ).addTo(map);
// // //     // ============================================
// // //     // CUSTOM ICON
// // //     // ============================================
// // //     function createMarkerIcon(markerImg, markerCount) {
// // //         return L.divIcon({
// // //             className: '',
// // //             html:
// // //                 '<div class="map-marker-container">' +
// // //                     '<div class="marker-container">' +
// // //                         '<span class="marker-count">' +
// // //                             markerCount +
// // //                         '</span>' +
// // //                         '<div class="marker-card">' +
// // //                             '<div class="marker-holder">' +
// // //                                 '<img src="' + markerImg + '" alt="">' +
// // //                             '</div>' +
// // //                         '</div>' +
// // //                     '</div>' +
// // //                 '</div>',
// // //             iconSize: [50, 50],
// // //             iconAnchor: [25, 50],
// // //             popupAnchor: [0, -45]
// // //         });
// // //     }
// // //     // ============================================
// // //     // MARKERS
// // //     // ============================================
// // //     let allMarkers = [];
// // //     const markersByIndex = {};
// // //     for (let i = 0; i < locations.length; i++) {
// // //         let markerImg = locations[i][4];
// // //         let markerCount = locations[i][3] + 1;
// // //         const marker = L.marker(
// // //             [locations[i][1], locations[i][2]],
// // //             {
// // //                 icon: createMarkerIcon(markerImg, markerCount)
// // //             }
// // //         ).addTo(map);
// // //         marker.bindPopup(locations[i][0], {
// // //             closeButton: false,
// // //             offset: [0, -30]
// // //         });
// // //         marker.on('click', function () {
// // //             currentInfobox = i;
// // //             map.flyTo(
// // //                 [locations[i][1], locations[i][2]],
// // //                 Math.max(map.getZoom(), 10),
// // //                 {
// // //                     duration: 1
// // //                 }
// // //             );
// // //             $('.map-marker-container').removeClass(
// // //                 'clicked infoBox-opened'
// // //             );
// // //             $(marker._icon)
// // //                 .find('.map-marker-container')
// // //                 .addClass('clicked infoBox-opened');
// // //         });
// // //         allMarkers.push(marker);
// // //         markersByIndex[i] = marker;
// // //     }
// // //     // ============================================
// // //     // FIT TO DATA (zoom according to data)
// // //     // ============================================
// // //     // When neither an explicit map_center nor an explicit zoom_level
// // //     // was supplied, frame all markers so the zoom matches the data
// // //     // spread automatically.
// // //     if (
// // //         !map_center &&
// // //         (zoom_level === undefined || zoom_level === null) &&
// // //         allMarkers.length > 0
// // //     ) {
// // //         const group = L.featureGroup(allMarkers);
// // //         map.fitBounds(group.getBounds().pad(0.2));
// // //     }
// // //     // ============================================
// // //     // PROPERTY CARD HOVER
// // //     // ============================================
// // //     $(".property-card").hover(
// // //         function () {
// // //             const index = $(this).data("index") || 0;
// // //             const marker = markersByIndex[index];
// // //             if (!marker) {
// // //                 return;
// // //             }
// // //             map.flyTo(
// // //                 [locations[index][1], locations[index][2]],
// // //                 Math.max(map.getZoom(), 10),
// // //                 {
// // //                     duration: 1
// // //                 }
// // //             );
// // //             marker.openPopup();
// // //             $('.map-marker-container').removeClass('clicked');
// // //             if (marker._icon) {
// // //                 $(marker._icon)
// // //                     .find('.map-marker-container')
// // //                     .addClass('clicked');
// // //             }
// // //         },
// // //         function () {
// // //             const index = $(this).data("index") || 0;
// // //             const marker = markersByIndex[index];
// // //             if (marker) {
// // //                 marker.closePopup();
// // //             }
// // //             $('.map-marker-container').removeClass('clicked');
// // //         }
// // //     );
// // //     // ============================================
// // //     // NEXT / PREVIOUS
// // //     // ============================================
// // //     let currentInfobox = 0;
// // //     $('.nextmap-nav').on("click", function (e) {
// // //         e.preventDefault();
// // //         currentInfobox++;
// // //         if (currentInfobox >= allMarkers.length) {
// // //             currentInfobox = 0;
// // //         }
// // //         const marker = allMarkers[currentInfobox];
// // //         map.flyTo(
// // //             marker.getLatLng(),
// // //             15
// // //         );
// // //         marker.openPopup();
// // //     });
// // //     $('.prevmap-nav').on("click", function (e) {
// // //         e.preventDefault();
// // //         currentInfobox--;
// // //         if (currentInfobox < 0) {
// // //             currentInfobox = allMarkers.length - 1;
// // //         }
// // //         const marker = allMarkers[currentInfobox];
// // //         map.flyTo(
// // //             marker.getLatLng(),
// // //             15
// // //         );
// // //         marker.openPopup();
// // //     });
// // //     // ============================================
// // //     // SCROLL ENABLE / DISABLE
// // //     // ============================================
// // //     $('.scrollContorl').on("click", function (e) {
// // //         e.preventDefault();
// // //         $(this).toggleClass("enabledsroll");
// // //         if ($(this).hasClass("enabledsroll")) {
// // //             map.scrollWheelZoom.enable();
// // //         } else {
// // //             map.scrollWheelZoom.disable();
// // //         }
// // //     });
// // //     // ============================================
// // //     // GEOLOCATION
// // //     // ============================================
// // //     $(".geoLocation, .input-with-icon.location a").on(
// // //         "click",
// // //         function (e) {
// // //             e.preventDefault();
// // //             if (navigator.geolocation) {
// // //                 navigator.geolocation.getCurrentPosition(
// // //                     function (position) {
// // //                         const lat = position.coords.latitude;
// // //                         const lng = position.coords.longitude;
// // //                         map.flyTo([lat, lng], 12);
// // //                         const avrtimg = $(".avatar-img")
// // //                             .attr("data-srcav");
// // //                         const userIcon = L.divIcon({
// // //                             className: '',
// // //                             html:
// // //                                 '<div class="user-map-marker">' +
// // //                                     '<img src="' + avrtimg + '">' +
// // //                                 '</div>',
// // //                             iconSize: [50, 50],
// // //                             iconAnchor: [25, 25]
// // //                         });
// // //                         L.marker(
// // //                             [lat, lng],
// // //                             {
// // //                                 icon: userIcon
// // //                             }
// // //                         ).addTo(map);
// // //                     }
// // //                 );
// // //             }
// // //         }
// // //     );
// // //     // ============================================
// // //     // CUSTOM ZOOM BUTTONS
// // //     // ============================================
// // //     $('.mapzoom-in').on('click', function () {
// // //         map.zoomIn();
// // //     });
// // //     $('.mapzoom-out').on('click', function () {
// // //         map.zoomOut();
// // //     });
// // //     // ============================================
// // //     // RESIZE FIX
// // //     // ============================================
// // //     window.addEventListener('resize', function () {
// // //         map.invalidateSize();
// // //     });
// // // }
// // // // ============================================
// // // // INIT
// // // // ============================================
// // // $(document).ready(function () {
// // //     const map = document.getElementById('open-street-map');
// // //     if (map) {
// // //         mainMapOSM();
// // //     }
// // // });
