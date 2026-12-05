# Axiom landmark coordinates for the United States and Puerto Rico

This offline gazetteer covers the 50 U.S. states, the District of Columbia, and Puerto Rico. It includes historic buildings and districts, monuments, schools, civic buildings, cultural sites, parks, and named geographic features. The data was collected on December 4, 2026.

## Open the data

- `landmarks.sqlite` is the searchable catalog installed on the Pi. The `places` table contains coordinates, names, categories, and the primary source ID. The `place_sources` table connects each place to the source records kept for it. The `datasets` table identifies the publishers and data terms.
- `coverage.json` gives the measured record counts. `landmarks-release.json` records the SHA-256 of the full database and of each compressed download.
- To open the [GitHub release snapshot](https://github.com/Joe-CST/axiom-recovery-library/releases/tag/landmarks-us-pr-2026-12-04) outside Axiom, decompress the five numbered `.xz` files and concatenate their binary contents in numerical order into `landmarks.sqlite`. Verify the result using `landmarks-release.json`.

With SQLite, use the text index to find landmarks. Spanish names can be searched with or without accent marks.

```sql
SELECT p.name, p.category, p.state, p.locality, p.latitude, p.longitude
FROM place_search
JOIN places AS p ON p.id = place_search.rowid
WHERE place_search MATCH '"San Felipe del Morro"' AND p.state = 'PR'
ORDER BY bm25(place_search)
LIMIT 10;
```

The catalog indexes coordinates by jurisdiction for map-window searches. A point may mark a feature's center or a reported location. For trails, parks, districts, airports, and other large features, use the map to identify a usable entrance. Some archive entries represent historical or closed places.

## Sources and reuse

- [USGS GNIS current and legacy files](https://www.usgs.gov/us-board-on-geographic-names/download-gnis-data) supply named natural, cultural, and populated features. Archive-only features come from the August 2021 snapshot and carry a legacy or historical status. Current GNIS was downloaded from the November 2026 national extract.
- [USGS National Structures Dataset](https://catalog.data.gov/dataset/usgs-national-structures-dataset-usgs-national-map-downloadable-data-collection) supplies structures from state and territory packages. The catalog retains the geographic coordinates from the source's NAD83 GeoPackages. Other datasets use geographic coordinates in WGS84.
- [National Park Service public National Register points](https://mapservices.nps.gov/arcgis/rest/services/cultural_resources/nrhp_locations/MapServer/0) supply historic property coordinates for general reference. The upstream dataset has its own coverage and positional limitations. [NPS data downloads](https://www.nps.gov/subjects/nationalregister/data-downloads.htm)
- [GeoNames](https://www.geonames.org/export/) supplied US and Puerto Rico gazetteer data and alternate names used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- [Overture Maps Places](https://docs.overturemaps.org/guides/places/) supplied additional named points such as museums, retail, places of worship, and other amenities where the release supplied U.S. state or Puerto Rico address evidence. The release is `2026-11-18.0`. The catalog retains Overture record IDs and provider license labels. [Overture source attribution](https://docs.overturemaps.org/attribution/)
- [U.S. Census Bureau 2025 TIGER/Line boundaries](https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.2025.html) were used to exclude points whose coordinates fall outside the state, D.C., or Puerto Rico reported by the source.

The build uses the source's jurisdiction assignment, normalizes names for lookup, and combines same-name points in the same roughly 11-meter coordinate cell. Similar records can remain when the publisher used different names or point locations. Source records are kept for traceability. Overture data was filtered, flattened, and combined with other public data for this catalog. Overture includes Foursquare data, copyright 2024 Foursquare Labs, Inc., under Apache 2.0. The licenses folder contains source license texts and notices.
