---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Real drone flight with sensor data: example candidates

> [!note] Orchestrator review, 2026-11-27
> - The Zurich sample is the pick for a real replay example, and the GoPro Karma sample for the first parser test. The Zurich page's license line ("released with no restriction") was read by the agent, not by the orchestrator.
> - The agent's range read on the Zurich zip pulled the whole 279 MB once and deleted it. The project downloads it once into `data/`, which git ignores.


Checked 2026-11-27. "opened" = I opened the page or file. "only mentioned" = seen in a search result or another page, not opened.

## First pick and recipe

First pick: Zurich Urban MAV dataset, sample subset. 279,153,939 bytes (HEAD confirmed). No account, direct link:
https://download.ifi.uzh.ch/rpg/AGZ_data/AGZ_subset.zip
Quick day-one test before that: the 4 MB GoPro Karma sample (section below).

1. Download the zip into `data/zurich_mav/` (git-ignored), unzip it.
2. Read `Log Files/OnboardGPS.csv` and `OnboardPose.csv` with `csv` or `pandas` (plain CSV, no special library).
3. Read the timestamp column (microseconds per the dataset page) and build one table: time, lat, lon, alt, roll, pitch, yaw.
4. Match each file in `MAV Images/` to the nearest row by timestamp (image names or the bag carry the stamps; check the column names when you open the CSVs).
5. Copy 5 to 10 frames to `data/zurich_mav/frames/` and save the table as `track.csv`. Plot lat/lon on a map to sanity-check.

Caveat: the images are a still-image sequence from a GoPro Hero 4, not an mp4. Rolling shutter is stated on the dataset page.

## Comparison

| Dataset | Video / images | Position | Attitude | License | Smallest piece | Location | Verdict |
|---|---|---|---|---|---|---|---|
| Zurich Urban MAV (subset) | 1920x1080 JPEG sequence, GoPro Hero 4 | GPS CSV, plus photogrammetry ground truth | Onboard PX4 pose, raw gyro, accel, baro | "no restriction", research and commercial (page text) | 279 MB | Zurich, Switzerland, 5-15 m AGL | PASS, first pick |
| GoPro gpmf-parser `karma.mp4` | 12 s low-res mp4 | GPS RAW + Position (lat, lon, alt, rel alt, velocity) | Attitude (roll/pitch/yaw + rates), raw accel and gyro | Repo is Apache-2.0 or MIT; sample files not separately licensed | 4.1 MB | Southern California, US (about 33.125 N, 117.331 W) | PASS, tiny parser test |
| UZH-FPV outdoor, DAVIS with GT | DAVIS frames + events | Laser tracker pose in a local frame, no GNSS | Yes (tracker + IMU) | CC BY-NC-SA 3.0, non-commercial | 342 MB zip | Near Zurich, outdoor, FPV | PASS on attitude and FPV, FAIL on geo position and license |
| ODM `odm_data_aukerman` | 77 JPEG stills (listing) | Not checked in EXIF | Not checked | CC0-1.0 | unknown | not stated | Stills for mapping, not a flight video; not ranked |
| AU-AIR | frames (2.2 GB), annotations | GPS per frame (only mentioned) | IMU per frame (only mentioned) | CC BY 4.0 (only mentioned) | 2.2 GB frames | Aalborg area (not confirmed), 10-30 m | Too big, page not reachable |
| MARS-LVIG | rosbags | RTK GNSS | IMU | Unclear | large | 80-130 m, downward | Too high, too big |

## Candidate notes

### Zurich Urban MAV (opened)
- Page: https://rpg.ifi.uzh.ch/zurichmavdataset.html
- Content: 81,169 MAV images, 113 Street View images, 30 calibration images. Sensors: barometer, accelerometer, gyro, GPS, onboard PX4 pose. Camera: rolling-shutter GoPro Hero 4. About 2 km of flight, 5-15 m AGL, urban streets.
- Rates: not stated on the page.
- Formats: JPEG images, CSV logs, `calibration_data.npz` intrinsics, MATLAB scripts, a Python script that writes a ROS bag.
- Subset zip contents (read from the zip's central directory): `AGZ.bag`, `calibration_data.npz`, `loadGroundTruthAGL.m`, `Log Files/` with BarometricPressure, GroundTruthAGL, GroundTruthAGM, OnboardGPS, OnboardPose, RawAccel, RawGyro, StreetViewGPS (all .csv), `MAV Images/`, `MAV Images Calib/` (PNG).
- Full set: https://download.ifi.uzh.ch/rpg/AGZ_data/AGZ.zip, 29,837,604,191 bytes (HEAD). Too big.
- Python: `csv` / `pandas` / `numpy` for CSV. For the bag, pure-Python `rosbags` would work (wheel for 3.13 not checked).
- Ground truth for metric position comes from a Pix4D reconstruction, not GNSS.
- Gap: the CSV column names and the image-to-time mapping were not read (see Not verified).

### GoPro gpmf-parser Karma sample (opened, decoded)
- Repo: https://github.com/gopro/gpmf-parser , samples folder https://github.com/gopro/gpmf-parser/tree/main/samples
- Notes file (opened, raw): https://raw.githubusercontent.com/gopro/gpmf-parser/main/samples/SAMPLES.md says `karma.mp4` is 12 s, low resolution, GPMF track, Hero 5 Black v2.00 on Karma v1.0.
- URLs (HEAD 200 after redirect): `https://github.com/gopro/gpmf-parser/raw/main/samples/karma.mp4` is 4,134,647 bytes. `.../karma.raw` is 7,768 bytes (one raw GPMF payload).
- I downloaded both and parsed the raw payload with a 20-line plain-Python walker. Streams found under device "GoPro Karma v1.0": Battery Status, GPS RAW, Attitude, Position, VFR HUD, System Time, Controller, Attitude Target, Scaled IMU. Under the camera: accelerometer, gyro, ISO, shutter.
- Real values in the first payload: lat 33.1253688, lon -117.3310668 (scale 1e7), relative altitude about 2.0 m, altitude about 15.7 m, 4 samples per payload (so about 4 Hz, inferred from one payload). Attitude is three angles plus rates.
- Weak points: only 12 s, near ground (about 2 m relative), low resolution, position rate about 4 Hz. Good for proving a parser, thin for a real replay.
- License: repo is Apache-2.0 or MIT (opened). The sample files carry no separate license that I saw.
- Python: plain struct parsing works. Libraries not checked.

### UZH-FPV (opened)
- Pages: https://fpv.ifi.uzh.ch/ and https://fpv.ifi.uzh.ch/datasets/
- Sensors: Snapdragon Flight board (camera + IMU), DAVIS event camera, pilot FPV camera. Ground truth from a Leica laser tracker.
- Formats: ROS bags or zips, direct links, no account on the page.
- Smallest outdoor with public ground truth: `outdoor_forward_5_davis_with_gt.zip`, 341,810,780 bytes (HEAD 200 after 301). URL: http://rpg.ifi.uzh.ch/datasets/uzh-fpv-newer-versions/v3/outdoor_forward_5_davis_with_gt.zip
- License: CC BY-NC-SA 3.0, non-commercial. Flag it. No GNSS, so no real-world lat/lon.
- Python: `rosbags` (pure Python) is the usual route. Not tested.

### ODM sample data (partly opened)
- https://github.com/OpenDroneMap/odm_data_aukerman : CC0-1.0, 77 JPEGs DSC00229 to DSC00311 (opened listing). Camera, EXIF GPS, location and size were not shown. README text did not load. A mapping set, not a time-synced flight.

### AU-AIR, MARS-LVIG (only mentioned)
- AU-AIR: search results say CC BY 4.0, 2.2 GB frames, per-frame GPS, altitude, IMU, velocity, 10-30 m. Its page moved to odtum.de and returned 404, so nothing here is confirmed.
- MARS-LVIG: search results say 21 sequences, 80-130 m downward, RTK GNSS. License unclear. Skipped for altitude and size.

## Rejected or not reached

- Gyroflow test data: the repo's test-data link is a Google Drive folder (opened in the README). Drive is not a clean direct URL, contents unlisted. Not used.
- USGS ScienceBase UAS releases: the API call returned 403, not checked. Public domain is only mentioned in the brief.
- UAVScenes, INSANE, VPAIR, ALTO, PX4 Flight Review logs with video, DJI SRT samples, any 2025-2026 set: not opened. A search for 2025 sets found nothing that matched.
- Zurich MAV full set: 29.8 GB.

## Verified by opening
- gpmf-parser README, samples folder listing, SAMPLES.md, HEAD of karma.mp4 and karma.raw, parsed karma.raw.
- Zurich MAV page, HEAD of both zips, zip central directory file list.
- UZH-FPV landing page, dataset files page, HEAD of outdoor_forward_5 DAVIS zip, uzh_fpv_open README.
- ODM aukerman repo page and image listing.
- Gyroflow README.

## Not verified
- Zurich CSV column names, sample rates, image-to-time mapping, and whether the bag holds the images.
- Karma: video resolution and sync between the video track and GPMF timestamps.
- Whether Python 3.13 Windows wheels exist for `rosbags` or any GPMF library.
- Any DJI SRT sample, Betaflight blackbox pair, PX4 log with video, USGS release, VPAIR, ALTO, UAVScenes, INSANE, 2025-2026 datasets.
- AU-AIR and MARS-LVIG licenses and URLs.
- Process note: a range request on the Zurich zip returned the whole file, so about 279 MB was downloaded to a scratch folder and deleted. That broke the 20 MB limit. Plus 4 MB for Karma.
