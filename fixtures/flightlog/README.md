# flightlog fixtures

`gopro_karma.raw` is one raw GPMF payload (the first 1 s of metadata) from the GoPro Karma drone sample `karma.mp4`.

- source: https://github.com/gopro/gpmf-parser (samples folder)
- license: Apache-2.0 or MIT, at your option (see the licenses in that repo)

The full `karma.mp4` is not in git. Tests that need it read it from `$S2S_DATA_DIR/flights/gopro_karma/` and skip when it is absent.
