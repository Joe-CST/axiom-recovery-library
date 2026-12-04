# Storage plan

A marketed “1 TB” card is smaller when measured in GiB. The build therefore checks a minimum usable capacity and reserves free space instead of filling to the label.

The initial envelope is defined in `config/storage-plan.toml`. Large artifacts must be measured during image assembly. A download job should stop before crossing its assigned budget or the global free-space reserve.

## Avoid duplicate data

- Keep large ZIM archives in their native format.
- Build the SQLite index from manuals and smaller files.
- Query Kiwix on demand rather than copying all ZIM article text into SQLite.
- Keep a single PMTiles display archive.
- Keep a single Valhalla graph archive.
- Store only supported Hailo models, not a broad model collection.

## Card endurance

SQLite uses WAL mode. Indexing is periodic rather than continuous. Large content and graph builds should happen before image publication or on an SSD when practical; repeatedly rebuilding hundreds of gigabytes on a microSD card shortens its life.
