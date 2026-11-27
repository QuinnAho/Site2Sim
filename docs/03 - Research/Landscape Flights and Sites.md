---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Natural-landscape flight examples and first sites

> [!note] Orchestrator review, 2026-11-27
> - Not checked by the orchestrator. The three sites are candidates for the owner to pick from, and their land cover and ownership were not verified.
> - No open-license flight over natural terrain was found in the United States, so the replay example and the first site will be different places.


Date checked: 2026-11-27. "opened" = I fetched the page or API. "only mentioned" = seen in a search result or inferred.

## Recommendations (6 lines)
1. Flight example: PX4 Flight Review log `4ea1e0d1-30f2-4140-bdc1-e9ee733b7980` (hexarotor-class quad, 17 min, forest road, GNSS + full ULog attitude, CC BY 4.0). Caveat: it is in Zhejiang, China, so no US 1 m elevation. Download is 104 MB.
2. Runner-up with video: Zenodo "DJI Mavic 3 Thermal flights over Lithuanian forests #2" (CC BY 4.0, 1.5 GB zip, SRT with lat/lon/height at 30 Hz, but only gimbal angles).
3. Site: Hocking Hills area, Ohio (39.43, -82.54): 1 m DEM tile exists, 89 m relief in the 2 km box, forest plus open ground, public state land.
4. Runner-up sites: Jackson Demo State Forest, California (180 m relief) and Looking Glass Rock, Pisgah NF, North Carolina (356 m relief, a bit steep).
5. No flight example sits at any of the 3 sites. I found no public PX4 log or other open-licence natural flight in the US. Plan for a replay in a "borrowed" site or fly one ourselves.
6. If a US flight is required, ODM photo sets (Ohio, CC0) are the only US natural-ish flights found, but they are nadir mapping photos with no attitude and no log.

## Flight examples

| Dataset | Terrain | Position | Attitude | Video | License | Size | Location | Verdict |
|---|---|---|---|---|---|---|---|---|
| PX4 log 4ea1e0d1 | forest road, hills | GNSS (EKF + raw GPS) | yes (ULog) | no | CC BY 4.0 (Flight Review public share) | 104 MB | 29.985N 120.305E, China | best PX4 pick |
| PX4 log 5fb6a0f3 | coast, tidal flats, 31 min, 8.8 km | GNSS | yes | no | CC BY 4.0 | 65 MB | 37.601N 126.561E, Korea | good, long, open terrain |
| Zenodo Mavic 3T forest #2 (17311014) | forest, Lithuania | SRT 30 Hz | gimbal yaw/pitch/roll only | thermal + RGB MP4 | CC BY 4.0 | 1.5 GB zip (SRT inside is 9-50 KB) | 55.42N 25.40E, about 69 m AGL | runner-up |
| Zenodo Mavic 3T forest #1 (17310544) | forest | SRT | gimbal | yes | CC BY 4.0 | 2.0 GB | Lithuania | same family |
| MARS-LVIG (AMvalley, HKisland) | valley, island | raw GNSS 5-10 Hz + RTK truth | IMU | camera + LiDAR | CC BY-NC-SA 4.0 | not listed, Google Drive | Hong Kong / Guangdong | non-commercial, skip |
| UAVScenes | same scenes as MARS-LVIG | poses | poses | images | CC BY-NC-SA 4.0 | not listed | same | non-commercial |
| MUN-FRL | quarry, lighthouse (Newfoundland, not stated on page) | RTK-GNSS 5 Hz + PPK | IMU 400 Hz | 20 Hz cams + LiDAR | CC BY 4.0 (data) | 27-90 GB per bag | Canada (only mentioned) | too big |
| ODM odm_data_* | mostly farmland, some forest | EXIF GPS in photos | none | photos | mixed, see below | 70 MB - 4 GB | mostly US | mapping, not flights |
| VPAIR | farm, forest, urban from light aircraft | GPS reference | poses | down images | academic only | 0.86 GB sample | Bonn-Eifel, Germany | >300 m AGL, no |
| TreeScope | orchards, forestry | GPS | IMU | RGBD, thermal | CC BY-NC-SA 4.0 | not stated | not stated | non-commercial |
| Zero-shot forest paper arXiv 2602.07101 | forest | n/a | n/a | n/a | n/a | n/a | n/a | no dataset link on the abs page (opened) |

## Sites

Box is 2 km (0.0092 deg either side of the centre). `total` is the count from the TNM Access products call with the exact URL pattern in the brief. Relief is max minus min of a 5 x 5 grid of USGS EPQS point heights over the box (25 points each).

| Site | Centre lat, lon | Terrain and cover | total | One tile (size) | Relief (25 pts) |
|---|---|---|---|---|---|
| Hocking Hills, Ohio (Hocking Hills SP / State Forest) | 39.4300, -82.5400 | sandstone gorges and ridges, hardwood forest, trails, small streams | 1 | USGS 1 Meter 17 x36y437 OH_Statewide_Phase2_2020_B20 (362 MB) | 89 m |
| Jackson Demo State Forest, California | 39.3500, -123.6500 | redwood and fir forest, logging roads, Big River drainage | 1 | USGS one meter x44y436 CA FEMA R9 Mendocino HF 2017 (552 MB) | 180 m |
| Looking Glass Rock, Pisgah NF, North Carolina | 35.3000, -82.7900 | granite dome, hardwood and hemlock forest, creeks, forest road | 1 | USGS 1 Meter 17 x33y391 NC_Phase5_2018_A18 (334 MB) | 356 m |

Rejected after checking: Elwha / Hurricane Ridge WA (relief 582 m, tile only 6 MB), Coconino NF near Sedona AZ (721 m, total 5), Mt Rainier Paradise (total 0, so no 1 m DEM), Shenandoah Hawksbill (the TNM call timed out, not retried), Tahoe Emerald Bay (total 2, relief not measured).

Land cover and "few buildings" are my reading of the place, not checked against NLCD or a map.

## Candidates

### PX4 Flight Review (opened)
- List: `GET https://review.px4.io/browse_data_retrieval?draw=1&start=0&length=100&order[0][column]=1&order[0][dir]=desc&columns[0][data]=0` returns JSON, one row per log: id, date, map image, vehicle type, airframe, hardware, version, duration, start time, flight modes. It needs the `order` and `columns` params (without them: HTTP 400). Page size above 100 was not tried. Filtering by location is not possible, only by hardware, type, rating, etc. Most public logs are bench tests, SITL or Chinese / Korean / Indian sites. I scanned the first 400 rows.
- Page: `https://review.px4.io/plot_app?log=<id>` (stats: duration, distance, max altitude difference).
- Download: `https://review.px4.io/download?log=<id>` redirects (302) to `https://cdn.logs.px4.io/<id>.ulg`. HEAD gives Content-Length. Range requests return 206.
- Terms: the upload form says a "Public Share by Link" log is made public under CC BY 4.0. Logs may contain location data.
- 4ea1e0d1: hardware CUAV X7PRO, PX4 1.15.4, 17 min 4 s, distance 469 m, max altitude difference 27 m, Position mode. First GPS fix 29.9854N 120.3047E, 79 m MSL. The map overview shows a forest road in dense wood (viewed). Short travel, so it is mostly a hover or small orbit.
- 5fb6a0f3: hexarotor, PX4_FMU_V5, v1.15.4, 31 min 42 s, 8.78 km, max altitude difference 89 m, max speed 40.5 km/h. Starts 37.6009N 126.5608E, Ganghwa island coast, flies over water and tidal flat (map viewed). 65 MB.
- Many other 2026 logs were shown; I did not open them all. Eight logs near the top are in Korea, China, Iran, India (urban or campus).
- Read in Python: `pip install pyulog`, then `ULog(path).get_dataset('vehicle_gps_position')` (older name `sensor_gps`) and `vehicle_attitude`. pyulog was NOT installed here. I checked the GPS only with a 30-line hand-written ULog reader over the first 1.5 to 6 MB of the file, which works through a range request.
- Rates: not measured. PX4 default log rate for attitude is about 50 Hz, GPS 5-10 Hz (from memory, not verified).

### Zenodo Mavic 3 Thermal forests, Lithuania (opened via Zenodo API)
- Records (all cc-by-4.0, published 2025-10-10): 17310544 (#1, 2.0 GB), 17311014 (#2, 1.5 GB), 17311327 (#4, 5.6 GB, files in zip are only MP4), 17311890 (#5, 633 MB, MP4 only, no SRT; checked the zip directory).
- URL pattern: `https://zenodo.org/records/17311014/files/DJI_202502142211_059.zip?download=1`. Range requests work (206), so one can read the zip directory from the last 60 KB and fetch a single SRT (8.7 KB compressed) without the video. I did this for `DJI_20250214223122_0004_S.SRT`.
- SRT line per frame (30 fps): `[latitude: 55.422065] [longitude: 25.402973] [rel_alt: 69.192 abs_alt: 263.846] [gb_yaw -158.1 gb_pitch -89.9 gb_roll 0.0]`. That is gimbal angle, not body attitude. Location 55.42N 25.40E is flat Baltic lowland; relief is low, so it suits forest texture but not hills.
- Read: stdlib `zipfile` + a regex per SRT block.
- The abstract says "unhealthy forest areas", flights are thermal-camera surveys at 40-70 m.

### ODM sample sets, GitHub OpenDroneMap (list and trees opened, via GitHub API)
Image counts are files ending jpg/jpeg/tif in the repo tree. GPS: only seneca's page says "geotagged JPEGs" (opened); the others are not verified.
- aukerman 77 photos 542 MB CC0; seneca 168 / 376 MB CC0 (Ohio farm fields, fixed wing, 2013); lewis 145 / 639 MB CC0 (riding arena); garfield_msp 140 / 335 MB CC0; bellus 122 / 752 MB CC0; zoo 524 / 3.7 GB CC0; rv_nir 566 / 3.0 GB CC0; monterey_road_bend 395 / 4.3 GB CC-BY-SA-4.0; helenenschacht 176 / 2.5 GB GPL-3.0; buergewald 145 / 624 MB licence unclear; langley 200 / 739 MB, waterbury, toledo, glam, benchmark, apt: no licence listed (unclear); pacifica, caliterra, copr: NOASSERTION (unclear).
- Natural-ish: seneca and aukerman (farmland), buergewald (name suggests forest, not opened). None have a flight log or attitude.

### Others checked
- MARS-LVIG (opened, mars.hku.hk/dataset.html): 22 sequences incl. AMvalley01-03 (natural valley, 545-1200 s), HKisland, HKairport; Livox Avia, Hikvision camera, u-blox ZED-F9P GNSS, DJI M300 RTK; flights at 80-130 m (search result, only mentioned). CC BY-NC-SA 4.0, Google Drive links.
- UAVScenes (opened, GitHub README): same four scenes, CC BY-NC-SA 4.0, also on Hugging Face (key-frame set).
- TreeScope (opened): CC BY-NC-SA 4.0, orchard and forestry LiDAR with GPS; no location or size on the page.
- MUN-FRL (opened, readthedocs): CC BY 4.0 data, ROS bags 27-90 GB each, so over our limit.
- VPAIR (opened): licence academic only, >300 m AGL.
- arXiv 2602.07101 (opened): relightable Gaussian splatting forest navigation paper; the abs page links no dataset.
- Only mentioned in search results, not opened: a 2026 forest UAV RTK dataset from a Lithuanian university (journals.vilniustech.lt), PASTEL (Zenodo 14796964), ForVis under-canopy VIO dataset, Caltech Aerial RGB-Thermal (natural landscapes, ROS bags).
- USGS UAS data: `usgs.gov/centers/uas/data` returned 404; ScienceBase search returned 403. Not checked.
- WildUAV, ALTO: WildUAV GitHub guess returned 404; ALTO not fetched.

## Verified by opening
- Flight Review upload page terms (CC BY 4.0 public share), browse JSON endpoint, download redirect and sizes, plot_app stats of 2 logs, 4 overview maps.
- GPS positions of logs 4ea1e0d1 and 5fb6a0f3 (range download of 6 MB and 1.5 MB, own parser).
- Zenodo API pages and zip directories of records 17310544, 17311014, 17311327-ish (#4 only by listing), 17311890; one SRT extracted and read.
- GitHub API trees of 19 odm_data repos; READMEs of seneca and aukerman.
- MARS-LVIG, UAVScenes, TreeScope, MUN-FRL, VPAIR, arXiv 2602.07101 pages.
- TNM Access calls and EPQS grids for the sites in the table.
- Total downloaded about 8 MB.

## Not verified
- Any US natural-terrain PX4 or other flight; I did not scan beyond 400 recent Flight Review rows.
- Flight Review log rates, and that pyulog reads these files (not installed).
- Land cover, building counts and land ownership of the three sites (not checked on a map or in NLCD / PAD-US).
- Relief is from 25 sample points, not the DEM tiles.
- Zenodo #4 contents, Vilnius forest dataset, PASTEL, ForVis, Caltech, USGS UAS releases, WildUAV, ALTO, buergewald photos GPS, GPS in ODM photos other than seneca.
- Whether the MARS-LVIG Google Drive files are individually under 500 MB (sizes not listed).
