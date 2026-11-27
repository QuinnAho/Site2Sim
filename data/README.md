# data

Downloaded example data. Everything in this folder except this file is ignored by git, so nothing here is ever pushed.

Each example lives in its own folder and keeps the license files it came with. Fetch commands are listed so a new machine can rebuild the folder.

## flights/gopro_karma

A 12 second clip from a GoPro Hero 5 Black on a GoPro Karma drone, in southern California. The MP4 carries a GPMF telemetry track with the drone's own flight data: position, altitude, attitude, velocity and raw IMU, at about 4 Hz for position.

- Source: the `samples` folder of GoPro's `gpmf-parser` repository, https://github.com/gopro/gpmf-parser
- License: the repository is dual licensed, Apache-2.0 or MIT. The sample files carry no separate license.
- Size: 4.1 MB (`karma.mp4`), plus `karma.raw`, one raw telemetry payload of 7.8 KB.
- Use: the first test of the flight log reader. Short and close to the ground, so it is thin for a real replay.

```
curl -L -o karma.mp4 https://github.com/gopro/gpmf-parser/raw/main/samples/karma.mp4
curl -L -o karma.raw https://github.com/gopro/gpmf-parser/raw/main/samples/karma.raw
```

See it: build the track table, 12 frames and a preview page, then open `flights/gopro_karma/out/preview.html`.

```
cd pipeline
uv run python -m site2sim.flightlog ../data/flights/gopro_karma/karma.mp4 --out ../data/flights/gopro_karma/out
```

## flights/zurich_mav

The sample subset of the Zurich Urban Micro Aerial Vehicle Dataset: a real flight through city streets at 5 to 15 m above ground, with a GoPro Hero 4 image sequence (1920 x 1080), GPS, the onboard pose from the flight controller, raw gyro and accelerometer, barometer, and ground truth from photogrammetry.

- Source: https://rpg.ifi.uzh.ch/zurichmavdataset.html (Robotics and Perception Group, University of Zurich)
- License, as the page states it: "This dataset is released with no restriction. It can be used for research, evaluation, and commercial purposes." Cite the paper when used in an academic context: Majdik, Till and Scaramuzza, "The Zurich Urban Micro Aerial Vehicle Dataset", International Journal of Robotics Research, 2017.
- The `readme.txt` inside the zip is older and narrower: it says the MAV images "can be used for academic research without any limitations", and that the Street View images are Google's property. So the `Street View Images` folder is never copied, published or used as a fixture.
- Size: 279 MB (`AGZ_subset.zip`), 384 MB unzipped. The full dataset is 29.8 GB.
- Use: the example for a real replay, and a candidate first site.

What the sample holds, measured on 2026-11-27:

| Part | Content |
|---|---|
| `Log Files/OnboardGPS.csv` | The whole flight: 81,169 rows over 2,714 s (one row per video frame, 29.9 per second). GPS fixes at about 5 Hz, 5 to 10 satellites, horizontal accuracy estimate 8.7 m on average. Path length 2.3 km |
| `Log Files/OnboardPose.csv` | The flight controller's state at 50 Hz: attitude quaternion, angular rates, acceleration, velocity |
| `Log Files/RawGyro.csv`, `RawAccel.csv`, `BarometricPressure.csv` | Raw sensors at 10 Hz |
| `Log Files/GroundTruthAGL.csv` | Camera position and orientation from photogrammetry for every 30th frame (2,708 poses, about 1 per second), in UTM zone 32N, with the GPS position beside it |
| `MAV Images/` | Only the first 350 frames, 1920 x 1080, covering the first 11.6 s. The other 80,819 frames are in the full dataset |
| `calibration_data.npz`, `MAV Images Calib/` | Camera intrinsics and the calibration shots |

GPS against the photogrammetry ground truth over the whole flight: 3.6 m apart horizontally on average and up to 24.5 m, with height off by between -16 and +39 m. That is a real measure of how far consumer GPS drifts between buildings.

```
curl -L -o AGZ_subset.zip https://download.ifi.uzh.ch/rpg/AGZ_data/AGZ_subset.zip
```

## Rules

- Nothing here goes in git. Small pieces that tests need, and whose license allows it, are copied to `fixtures/` with a note on their source.
- Record the source and the license of every new example in this file before using it.
- Real flights of the owner's own never go in a public folder or fixture.
