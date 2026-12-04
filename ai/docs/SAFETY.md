# Safety model and non-goals

## What the system can do

- Summarize and connect information from stored references.
- Cite the stored sources used for an answer.
- Preserve an offline conversation during an internet outage.
- Calculate a route over a stored OpenStreetMap graph.
- Avoid user-entered polygons during route calculation.
- Expose uncertainty and missing capabilities.

## What it cannot know while offline

- Current radiation measurements, fallout plume, wind, or precipitation.
- Current fire, flood, chemical, meteor, conflict, or structural-damage boundaries.
- Live road closures, traffic, checkpoints, bridge condition, or fuel availability.
- Current emergency orders or shelter status.
- A person's diagnosis, exact exposure, or individual medical risk.

## Incident boundaries

The UI requires a known radius and permits an additional uncertainty buffer. It does not derive a damage radius from an incident label. The active polygon stores its basis as “user supplied radius plus uncertainty buffer.” Future integrations may import signed or otherwise verifiable official GeoJSON, but imported data must show its source and timestamp.

## Route wording

The product uses “candidate route,” “lower-exposure planning route,” or “route avoiding the entered boundaries.” It must never say “safe route.” If the user asks to avoid highways and Valhalla reports highway use, the UI and answer must say so.

## Answer behavior

For high-stakes requests, the model prompt requires it to:

- separate immediate protective actions from longer-term planning;
- cite local references;
- state what is unknown;
- avoid invented measurements or official orders;
- recommend following emergency authorities when they are available.

Small local models can still misunderstand instructions. The original documents remain available so the user can verify consequential guidance.
