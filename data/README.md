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

## flights/zurich_mav

The sample subset of the Zurich Urban Micro Aerial Vehicle Dataset: a real flight through city streets at 5 to 15 m above ground, with a GoPro Hero 4 image sequence (1920 x 1080), GPS, the onboard pose from the flight controller, raw gyro and accelerometer, barometer, and ground truth from photogrammetry.

- Source: https://rpg.ifi.uzh.ch/zurichmavdataset.html (Robotics and Perception Group, University of Zurich)
- License, as the page states it: "This dataset is released with no restriction. It can be used for research, evaluation, and commercial purposes." Cite the paper when used in an academic context: Majdik, Till and Scaramuzza, "The Zurich Urban Micro Aerial Vehicle Dataset", International Journal of Robotics Research, 2017.
- Size: 279 MB (`AGZ_subset.zip`). The full dataset is 29.8 GB and is not needed.
- Use: the example for a real replay, and a candidate first site.

```
curl -L -o AGZ_subset.zip https://download.ifi.uzh.ch/rpg/AGZ_data/AGZ_subset.zip
```

## Rules

- Nothing here goes in git. Small pieces that tests need, and whose license allows it, are copied to `fixtures/` with a note on their source.
- Record the source and the license of every new example in this file before using it.
- Real flights of the owner's own never go in a public folder or fixture.
