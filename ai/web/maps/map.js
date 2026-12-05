import * as maplibregl from './vendor/maplibre-gl.js';
import { layers, namedFlavor } from './vendor/basemaps.js';

const archiveUrl = `${window.location.origin}/maps/data/north-america.pmtiles`;
const message = document.getElementById('map-message');
const planner = document.getElementById('planner');
const panelToggle = document.getElementById('panel-toggle');
const routeResult = document.getElementById('route-result');
const explainRoute = document.getElementById('explain-route');
const routeExplanation = document.getElementById('route-explanation');
const landmarkResults = document.getElementById('landmark-results');
const targetPicker = document.getElementById('click-target');
let map;
let lastRouteRequest;
let landmarkMarker;
let routeGeneration = 0;

const getLandmarks = async (args) => {
  const response = await fetch(`/api/landmarks?${new URLSearchParams(args)}`);
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || 'Place lookup is unavailable.');
  return payload.places;
};

const selectLandmark = (place, target = targetPicker.value) => {
  setPoint(target, place.latitude, place.longitude);
  landmarkMarker?.remove();
  if (map?.loaded()) {
    const coordinate = [place.longitude, place.latitude];
    landmarkMarker = new maplibregl.Marker()
      .setLngLat(coordinate)
      .setPopup(new maplibregl.Popup().setText(place.name))
      .addTo(map);
    landmarkMarker.togglePopup();
    map.flyTo({ center: coordinate, zoom: 15 });
  }
  const details = document.createElement('p');
  const description = [place.region, place.category, place.status].filter(Boolean).join(' · ');
  details.textContent = `${place.name} · ${description}. Set as ${targetPicker.selectedOptions[0].text.toLowerCase()}.`;
  const chat = document.createElement('a');
  const url = new URL(document.querySelector('.map-header .back').href);
  url.searchParams.set('landmark', place.id);
  chat.href = url.href;
  chat.textContent = `Ask AI about ${place.name}`;
  landmarkResults.replaceChildren(details, chat);
  if (target === 'origin') targetPicker.value = 'destination';
};

document.getElementById('landmark-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  try {
    const places = await getLandmarks({ q: document.getElementById('landmark-query').value });
    if (places.length === 1) {
      selectLandmark(places[0]);
      return;
    }
    if (!places.length) {
      landmarkResults.textContent = 'No matching offline landmark. Use coordinates or tap the map.';
      return;
    }
    const choices = places.map((place) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.textContent = [place.name, place.region, place.category, `${place.latitude.toFixed(4)}, ${place.longitude.toFixed(4)}`]
        .filter(Boolean).join(' · ');
      button.addEventListener('click', () => selectLandmark(place));
      return button;
    });
    landmarkResults.replaceChildren(...choices);
  } catch (error) {
    landmarkResults.textContent = error.message;
  }
});

const presentRoute = (payload) => {
  const summary = payload.summary;
  routeResult.textContent = `${Number(summary.length).toFixed(1)} miles · ${Math.round(Number(summary.time) / 60)} minutes. ${payload.warnings.join(' ')}`;
  const directions = document.createElement('ol');
  for (const maneuver of payload.maneuvers) {
    if (!maneuver.instruction) continue;
    const step = document.createElement('li');
    step.textContent = maneuver.instruction;
    directions.append(step);
  }
  routeResult.append(directions);
  const locations = payload.geometry.coordinates;
  if (map?.getSource('route') && locations.length > 1) {
    map.getSource('route').setData({ type: 'Feature', properties: {}, geometry: payload.geometry });
    const bounds = locations.reduce((box, point) => box.extend(point), new maplibregl.LngLatBounds(locations[0], locations[0]));
    map.fitBounds(bounds, { padding: 60, maxZoom: 13 });
  }
};

const coordinates = (prefix) => ({
  latitude: Number(document.getElementById(`${prefix}-lat`).value),
  longitude: Number(document.getElementById(`${prefix}-lon`).value),
});

const validPoint = (point) => Number.isFinite(point.latitude) && point.latitude >= -90 && point.latitude <= 90 && Number.isFinite(point.longitude) && point.longitude >= -180 && point.longitude <= 180;

const setPoint = (prefix, latitude, longitude) => {
  document.getElementById(`${prefix}-lat`).value = latitude.toFixed(6);
  document.getElementById(`${prefix}-lon`).value = longitude.toFixed(6);
};

const setMessage = (title, detail) => {
  message.replaceChildren();
  const strong = document.createElement('strong');
  const span = document.createElement('span');
  strong.textContent = title;
  span.textContent = detail;
  message.append(strong, span);
  message.classList.remove('hidden');
};

panelToggle.addEventListener('click', () => {
  const collapsed = planner.classList.toggle('collapsed');
  panelToggle.setAttribute('aria-expanded', String(!collapsed));
});

const refreshIncidents = async () => {
  const response = await fetch('/api/incidents', { cache: 'no-store' });
  const collection = await response.json();
  if (!response.ok) throw new Error(collection.error || 'Could not load incidents');
  if (map?.getSource('incidents')) map.getSource('incidents').setData(collection);
  const list = document.getElementById('incidents-list');
  list.replaceChildren();
  collection.features.forEach((feature) => {
    const item = document.createElement('div');
    const text = document.createElement('span');
    const remove = document.createElement('button');
    text.textContent = `${feature.properties.name}: ${feature.properties.planning_radius_km} km planning radius`;
    remove.type = 'button';
    remove.textContent = 'Remove';
    remove.addEventListener('click', async () => {
      await fetch(`/api/incidents/${encodeURIComponent(feature.properties.id)}`, { method: 'DELETE' });
      await refreshIncidents();
      if (lastRouteRequest) await calculateRoute(lastRouteRequest);
    });
    item.append(text, remove);
    list.append(item);
  });
};

const addOperationalLayers = () => {
  map.addSource('incidents', { type: 'geojson', data: { type: 'FeatureCollection', features: [] } });
  map.addLayer({ id: 'incident-fill', type: 'fill', source: 'incidents', paint: { 'fill-color': '#b84232', 'fill-opacity': 0.24 } });
  map.addLayer({ id: 'incident-line', type: 'line', source: 'incidents', paint: { 'line-color': '#9e2d21', 'line-width': 3 } });
  map.addSource('route', { type: 'geojson', data: { type: 'Feature', properties: {}, geometry: { type: 'LineString', coordinates: [] } } });
  map.addLayer({ id: 'route-casing', type: 'line', source: 'route', paint: { 'line-color': '#ffffff', 'line-width': 8 } });
  map.addLayer({ id: 'route-line', type: 'line', source: 'route', paint: { 'line-color': '#06738b', 'line-width': 5 } });
  refreshIncidents().catch((error) => setMessage('Incident data unavailable', error.message));
};

const startMap = () => {
  const protocol = new pmtiles.Protocol();
  maplibregl.addProtocol('pmtiles', protocol.tile);
  map = new maplibregl.Map({
    container: 'map', center: [-98.5, 39.5], zoom: 3.4, maxZoom: 15, hash: true,
    attributionControl: true,
    style: {
      version: 8,
      glyphs: `${window.location.origin}/maps/vendor/fonts/{fontstack}/{range}.pbf`,
      sprite: `${window.location.origin}/maps/vendor/sprites/v4/light`,
      sources: { protomaps: { type: 'vector', url: `pmtiles://${archiveUrl}`, attribution: '© OpenStreetMap contributors · © Protomaps' } },
      layers: layers('protomaps', namedFlavor('light'), { lang: 'en' }),
    },
  });
  map.addControl(new maplibregl.NavigationControl({ showCompass: true }), 'top-right');
  map.addControl(new maplibregl.ScaleControl({ maxWidth: 130, unit: 'imperial' }), 'bottom-right');
  map.on('load', async () => {
    message.classList.add('hidden');
    addOperationalLayers();
    const params = new URLSearchParams(location.search);
    if (params.has('chat')) {
      try {
        const saved = JSON.parse(sessionStorage.getItem('aifeow-route'));
        if (saved) {
          for (const key of ['origin', 'destination']) {
            setPoint(key, saved[key].latitude, saved[key].longitude);
          }
          document.getElementById('route-mode').value = saved.mode;
          for (const key of ['highways', 'tolls', 'ferries']) {
            document.getElementById(`avoid-${key}`).checked = saved[`avoid_${key}`];
          }
          await calculateRoute(saved);
        }
      } catch {
        routeResult.textContent = 'Calculate the route again using the planner.';
      }
    } else if (params.has('place')) {
      try {
        const places = await getLandmarks({ id: params.get('place') });
        if (places[0]) {
          targetPicker.value = 'destination';
          selectLandmark(places[0]);
        }
      } catch (error) {
        landmarkResults.textContent = error.message;
      }
    }
  });
  map.on('click', (event) => {
    const target = document.getElementById('click-target').value;
    setPoint(target, event.lngLat.lat, event.lngLat.lng);
    new maplibregl.Popup().setLngLat(event.lngLat).setText(`${target}: ${event.lngLat.lat.toFixed(5)}, ${event.lngLat.lng.toFixed(5)}`).addTo(map);
    if (target === 'origin') document.getElementById('click-target').value = 'destination';
  });
};

document.getElementById('route-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const origin = coordinates('origin');
  const destination = coordinates('destination');
  if (!validPoint(origin) || !validPoint(destination)) {
    routeResult.textContent = 'Enter valid start and destination coordinates, or tap them on the map.';
    return;
  }
  await calculateRoute({
    origin, destination,
    mode: document.getElementById('route-mode').value,
    avoid_highways: document.getElementById('avoid-highways').checked,
    avoid_tolls: document.getElementById('avoid-tolls').checked,
    avoid_ferries: document.getElementById('avoid-ferries').checked,
  });
});

async function calculateRoute(plan) {
  const currentGeneration = ++routeGeneration;
  lastRouteRequest = null;
  map?.getSource('route')?.setData({ type: 'FeatureCollection', features: [] });
  routeResult.textContent = 'Calculating entirely on this Pi…';
  explainRoute.hidden = true;
  routeExplanation.hidden = true;
  try {
    const response = await fetch('/api/route', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(plan) });
    const payload = await response.json();
    if (currentGeneration !== routeGeneration) return;
    if (!response.ok) throw new Error(payload.error || `HTTP ${response.status}`);
    presentRoute(payload);
    lastRouteRequest = payload.request;
    explainRoute.hidden = false;
  } catch (error) {
    if (currentGeneration === routeGeneration) routeResult.textContent = `Route unavailable: ${error.message}`;
  }
}

document.getElementById('incident-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const payload = {
    name: document.getElementById('incident-name').value,
    kind: document.getElementById('incident-kind').value,
    latitude: Number(document.getElementById('incident-lat').value),
    longitude: Number(document.getElementById('incident-lon').value),
    radius_km: Number(document.getElementById('incident-radius').value),
    uncertainty_km: Number(document.getElementById('incident-uncertainty').value),
  };
  try {
    const response = await fetch('/api/incidents', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
    await refreshIncidents();
    if (lastRouteRequest) await calculateRoute(lastRouteRequest);
  } catch (error) {
    setMessage('Could not add boundary', error.message);
  }
});

explainRoute.addEventListener('click', async () => {
  if (!lastRouteRequest) return;
  explainRoute.disabled = true;
  routeExplanation.hidden = false;
  routeExplanation.textContent = 'The local AI is reading the route…';
  try {
    const response = await fetch('/api/chat', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: 'Explain this route step by step, call out any highway use, and state the incident-boundary assumptions.', route_request: lastRouteRequest }),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || `HTTP ${response.status}`);
    if (payload.route) presentRoute(payload.route);
    routeExplanation.textContent = payload.answer;
  } catch (error) {
    routeExplanation.textContent = `AI explanation unavailable: ${error.message}`;
  } finally {
    explainRoute.disabled = false;
  }
});

fetch(archiveUrl, { method: 'HEAD', cache: 'no-store' })
  .then((response) => { if (!response.ok) throw new Error(`Map archive returned HTTP ${response.status}`); startMap(); })
  .catch((error) => setMessage('Offline map is not ready', error.message));
