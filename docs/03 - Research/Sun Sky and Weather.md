---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Sun, sky and weather from a date, time and place (UE 5.9.0)

> [!note] Orchestrator review, 2026-11-27
> - Checked by the orchestrator, by hand: the worked sun position (elevation 72.67, azimuth 154.7 for 39.4 N, 82.5 W on 21 June at 17:00 UTC) and the light rotation (pitch = -elevation, yaw = azimuth + 90). The rotation agrees with the frame maths, where yaw is heading minus 90.
> - The design point: the sun position is a pure function in the pipeline with its own test, and the level only reads the result. No engine plugin is needed for it.
> - Nothing was run in Unreal. The light and exposure numbers are general photographic knowledge, not read from the engine.


Paths are engine-relative (`Engine/...` under the 5.9.0 install). Read from source on 2026-11-27. Nothing was run in Unreal.

## First-version recipe (8 lines)

1. Compute sun azimuth A and elevation E in the pipeline (Python port of the plugin's NOAA formula, section 1). Use UTC with time zone 0. It then needs no plugin and the gate can test it.
2. Write A, E, UTC time, cloud class and visibility into the site package. The Unreal step only reads them.
3. Level: start from the engine default sky set (section 2): DirectionalLight, SkyAtmosphere, SkyLight, ExponentialHeightFog, VolumetricCloud.
4. Sun rotation for X=east, Y=south, Z=up: `Rotator(pitch=-E, yaw=A+90, roll=0)`. Set `bAtmosphereSunLight=true`, index 0.
5. Exposure: Post Process Volume, unbound, Auto Exposure Method = Manual, Apply Physical Camera Exposure on, ISO 100, f/8, shutter set for EV100 15 (clear) or 12 (overcast). Bloom, vignette, local exposure off. Sun at 120000 lux clear.
6. SkyLight: real-time capture on. Wait 30 or more frames before a capture so temporal parts settle.
7. Weather class from hourly airport report (section 6): CLR/FEW = clear, SCT = partly, BKN/OVC = overcast. Overcast starts as: sun 15000 lux, cloud coverage up, fog density up (section 4).
8. Prove with the smallest experiment in section 7 before building on it.

## 1. Sun

Plugin `SunPosition` exists: `Engine/Plugins/Runtime/SunPosition/`. Disabled by default (`SunPosition.uplugin:12` `"EnabledByDefault": false`). The project `.uproject` does not list it, so it must be enabled to use it. A Blueprint-only project loads it as a runtime plugin, no C++ needed.

- Function: `USunPositionFunctionLibrary::GetSunPosition(float Latitude, float Longitude, float TimeZone, bool bIsDaylightSavingTime, int32 Year, Month, Day, Hours, Minutes, Seconds, FSunPositionData& Out)`. `Source/SunPosition/Public/SunPosition.h:53-54`. It is `static`, `UFUNCTION(BlueprintCallable)`, so Blueprint can call it. Python name `unreal.SunPositionFunctionLibrary.get_sun_position(...)` is expected from the UFUNCTION macro but is not proven (not run).
- Output `FSunPositionData` (`SunPosition.h:12-44`): `Elevation`, `CorrectedElevation` (refraction applied), `Azimuth`, `SunriseTime`, `SunsetTime`, `SolarNoon`.
- Code: `Source/SunPosition/Private/SunPosition.cpp:11-149`. NOAA solar calculator algorithm (comment at line 186). Details that matter:
  - Longitude is positive east (`cpp:92`, `cpp:97` use `4.0 * Longitude`). 82.5 W is -82.5.
  - TimeZone is hours east of UTC; DST adds 1 (`cpp:25-29`). Pass UTC with TimeZone 0 and DST false.
  - Julian day comes from the date and time as given, not shifted to UTC (`cpp:34`). With UTC input this is exact.
  - Azimuth is degrees clockwise from north (`cpp:139`).
  - `Elevation` and `CorrectedElevation` are stored as `180 + elevation` ("fit UE coords", `cpp:143-144`). Subtract 180 before use.
  - Inputs are `float`; about 1e-5 degree resolution, fine.
  - No input for altitude or north offset. North offset lives in the `SunSky` Blueprint, not in this function.
  - The built-in self test is commented out (`cpp:13-15`). Its Sydney rows use longitude -151 with zone +10 and look inconsistent, so do not trust them as a reference.
- No north offset needed here: engine X is east, so true north is -Y. Georeferencing (`Engine/Plugins/Runtime/GeoReferencing`, confirmed, has `AGeoReferencingSystem` with ENU transforms, `GeoReferencingSystem.h:62-243`) is only needed if the level is rotated against ENU. Not needed for the sun.
- `SunSky` Blueprint (`SunPosition/Content/SunSky.uasset`, binary). Only name strings were scanned, not logic: variables Latitude, Longitude, North Offset, Current Year/Month/Day, DST start/end, Solar Time, components DirectionalLight, SkyAtmosphere, SkyLight, BP_Sky_Sphere ("Clouds"). It is a ready actor but its rotation maths is unreadable here. Not recommended as the build path.

### Mapping to a directional light (derived by hand, not read from the engine)

UE is left-handed. Rotator forward = (cosP cosY, cosP sinY, sinP). Yaw 0 points +X (east), yaw 90 points +Y (south). A light shines along its forward vector, so forward must point from the sun to the ground.

- Direction to sun (X east, Y south, Z up): `S = (sinA cosE, -cosA cosE, sinE)`.
- Light forward = -S, giving **Pitch = -E, Yaw = A + 90, Roll = 0**.
- Checks: A=0 (sun north) gives yaw 90, light travels +Y (south). Correct. A=90 (sun east) gives yaw 180, light travels -X (west). Correct.

### Worked example (39.4 N, 82.5 W, 21 June 2026, 17:00:00 UTC)

Plugin formula ported line by line to Python and run (a small script, no Unreal). Inputs: lat 39.4, lon -82.5, zone 0.

- Declination 23.438 deg, equation of time -1.87 min, hour angle -7.97 deg (sun before solar noon, which is near 17:32 UTC).
- **Elevation 72.67 deg** (geometric, no refraction; at this height refraction adds under 0.01 deg).
- **Azimuth 154.73 deg** (south-east).
- Plugin outputs would read `Elevation = 252.67`, `Azimuth = 154.73`.
- Light rotation: pitch -72.67, yaw 244.73 (same as -115.27). Direction check gives forward = (-0.1275, -0.2688, -0.9547).
- Sanity: solar noon max elevation = 90 - 39.4 + 23.44 = 74.04. 72.67 at 8 deg before noon fits.
- Other test points: 16:00 UTC gives el 64.86, az 122.59. 18:00 UTC gives el 72.96, az 202.54. 21 Dec 17:00 UTC gives el 26.82, az 172.76.
- Tolerance for a test: 0.5 deg against an independent NOAA calculator.

## 2. Sky and atmosphere actors

What the default new level has:
- `Engine/Maps/Templates/Template_Default.umap` (binary; actor names read from the name table only): DirectionalLight, ExponentialHeightFog, SkyAtmosphere, SkyLight, VolumetricCloud, Floor, PlayerStart. `TimeOfDay_Default.umap` has the same set.
- Editor startup map is `/Engine/Maps/Templates/OpenWorld` (`Engine/Config/BaseEngine.ini:14`). Its actors sit in external files, so its contents are not known. A script building its own level should spawn what it needs and not rely on a template.
- Property values inside those maps cannot be read.

| Actor | Class (file:line) | Matters for a render |
|---|---|---|
| Sun | `ADirectionalLight`, `Classes/Engine/DirectionalLight.h:17` | `Intensity` (lux; constructor default 10, `Private/Components/DirectionalLightComponent.cpp:303`), `bAtmosphereSunLight` (`DirectionalLightComponent.h:164`), `AtmosphereSunLightIndex` (170), `LightSourceAngle` (138, sun is about 0.5 deg), `bCastCloudShadows` (198), `CloudScatteredLuminanceScale` (241) |
| Sky | `ASkyAtmosphere`, `Classes/Components/SkyAtmosphereComponent.h:339` | Earth defaults in the constructor (`Private/Components/SkyAtmosphereComponent.cpp:103-110`). `TransformMode` default PlanetTopAtAbsoluteWorldOrigin (`cpp:109`): ground at Z=0 touches the planet top. Rayleigh and Mie scale/colour (header 94-128), `AerialPespectiveViewDistanceScale` (156), `HeightFogContribution` (160) |
| Ambient | `ASkyLight`, `Classes/Engine/SkyLight.h:11`; component `SkyLightComponent.h` | `bRealTimeCapture` (123), `SourceType` (127), `SetIntensity` (249), `RecaptureSky()` (318), `bCloudAmbientOcclusion` (196) |
| Fog | `AExponentialHeightFog`, `Classes/Engine/ExponentialHeightFog.h:14` | `FogDensity` (`ExponentialHeightFogComponent.h:23`), `FogHeightFalloff` (30), `FogInscatteringLuminance` (43), `FogMaxOpacity` (116), `bEnableVolumetricFog` (136) |
| Clouds | `AVolumetricCloud`, `Classes/Components/VolumetricCloudComponent.h:257` | `LayerBottomAltitude` 5 km, `LayerHeight` 10 km, `TracingMaxDistance` 50 km, `ViewSampleCountScale` 1.0 (defaults at `Private/Components/VolumetricCloudComponent.cpp:38-68`). Default material `m_SimpleVolumetricCloud_Inst` (`cpp:72`) |
| Mixer | "Sun and Sky" = the `SunSky` Blueprint above (placement entry in `Private/SunPositionPlacement.cpp:15-34`) | Only an actor of that Blueprint; no C++ "environment light mixer" class was found in these headers. |

Spawning from Python: an existing project note already records `unreal.EditorActorSubsystem.spawn_actor_from_class(cls, location)` (`docs/03 - Research/Landscape Material Grass and Water.md:172`). Class names `unreal.DirectionalLight`, `SkyAtmosphere`, `SkyLight`, `ExponentialHeightFog`, `VolumetricCloud` follow from the C++ names. Setters are BlueprintCallable on the components (for example `SetIntensity`, `SetFogDensity` `ExponentialHeightFogComponent.h:251`, `SetLayerBottomAltitude` `VolumetricCloudComponent.h:155`), so Python reaches them. Not run, so unproven.

Sun-to-atmosphere link: the atmosphere takes its light direction from the directional light flagged `bAtmosphereSunLight`. It can also be overridden (`SkyAtmosphereComponent.h:179-186`). Only one light should have index 0.

## 3. Exposure and colour

- Fixed exposure: Post Process settings `AutoExposureMethod = AEM_Manual` (`Classes/Engine/Scene.h:33-42`, property at line 1495, override flag `bOverride_AutoExposureMethod` line 917). Needs an unbound Post Process Volume or a camera post-process override.
- Manual value (`Source/Runtime/Renderer/Private/PostProcess/PostProcessEyeAdaptation.cpp:517-532`): if `AutoExposureApplyPhysicalCameraExposure` is on, `EV100 = log2(F^2 * ShutterSpeed * 100 / ISO)`. `ShutterSpeed` is in 1/s (`Scene.h:1913`). If it is off, EV100 = 0. `AutoExposureBias` (`Scene.h:1936`) still adds on top (line 620).
- Example: F 8, ISO 100, shutter 1/125 (value 125) gives log2(64*125) = 12.97. For EV100 15 use F 16, ISO 100, shutter 1/125: log2(256*125) = 14.97. Standard photo rule: sunny about 15, overcast about 12-13 (general knowledge, not from the source).
- Light units: sun default is 10 lux. With physical EV100 15 the sun needs about 100000-120000 lux to look normal (standard physical-lighting convention; not checked in the docs). Use one calibration shot to set it.
- Repeatable runs: Manual exposure, no bias drift, bloom and vignette off, local exposure off (`bOverride_LocalExposure*`, `Scene.h:959-995`), same resolution, same wait of N frames (TSR, Lumen, cloud shadow map and sky capture are all temporal, see `r.VolumetricCloud.ShadowMap.TemporalFiltering.NewFrameWeight`, `VolumetricCloudRendering.cpp:216`). Freeze cloud animation (wind) at a set time. The project default for auto exposure is `r.DefaultFeature.AutoExposure` (`RendererSettings.h:827`), also set it off.
- Colour: `WhiteTemp` (Scene.h:1510) can match a camera's white balance. Real drone video has its own tone curve and white balance, so compare after a per-clip gain, not raw.

## 4. Clouds, haze, overcast

- Clear to overcast, what a script can set:
  - Material params on the cloud material: `Cloud_GlobalCoverage`, `Cloud_GlobalDensity`, `Cloud_AlbedoColor` exist as names in `Content/EngineSky/VolumetricClouds/m_SimpleVolumetricCloud.uasset` (name table scan only; default values and ranges unread). Set through a Material Instance Dynamic or an edited instance.
  - `SetLayerBottomAltitude`, `SetLayerHeight` for a low overcast deck.
  - Directional light lower intensity (overcast lux is roughly 10x lower, general knowledge) plus higher sky light intensity.
  - Fog density up and `FogMaxOpacity` for haze; low visibility maps to density.
- Cost: no GPU time figure is in the source. What exists: clouds off at the lowest scalability level and fewer samples at medium (`Engine/Config/BaseScalability.ini:866-867, 897-898`); ray sample caps `ViewRaySampleMaxCount` 768 and reflection 80 (`VolumetricCloudRendering.cpp:68, 73`); `ViewSampleCountScale` range 0.05-8 (`VolumetricCloudComponent.h:88`). On an 8 GB GPU with Lumen and ray tracing, measure it. Start `ViewSampleCountScale` at 0.5.
- Cheaper stand-ins: (a) no volumetric cloud, a flat sky and fog tuned for overcast; (b) the engine's panning cloud sky material `Content/EngineSky/M_Sky_Panning_Clouds2.uasset` on a dome (the `SunSky` BP uses a sky sphere with "Clouds"); (c) shorten `TracingMaxDistance` (default 50 km). The drone sees little sky at 2-120 m, so (a) is probably enough for most frames.

## 5. Seasons (short)

- No ready season parameter was found in the engine. Plugins list has Water and ProceduralVegetationEditor under `Plugins/Experimental`; nothing named snow or season.
- What changes: foliage material colour and leaf coverage (leaf-off needs a trunk-only mesh or an opacity switch), grass and understory colour, ground layer weights (the project plan already has Snow and ForestFloor layers, `docs/03 - Research/Landscape Look.md:19`), snow cover on canopy and ground, sun elevation (already in sections 1 and 2).
- Standard route: one Material Parameter Collection scalar (for example `Season` or `SnowAmount`) read by the landscape and foliage masters. Script sets it with `SetScalarParameterValue` (`Classes/Kismet/KismetMaterialLibrary.h:29-30`). That is a project-built parameter, not an engine-provided one.

## 6. Open data for past weather (US)

- **Iowa Environmental Mesonet ASOS archive**, keyless, hourly or finer, airport observations back decades. Ran this on 2026-11-27 and got data:
  `https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py?station=LHQ&data=skyc1&data=skyl1&data=skyc2&data=skyl2&data=vsby&data=wxcodes&data=tmpf&year1=2026&month1=6&day1=21&hour1=15&minute1=0&year2=2026&month2=6&day2=21&hour2=19&minute2=0&tz=Etc/UTC&format=onlycomma&latlon=yes&missing=M&report_type=3&report_type=4`
  Returned 4 rows: `LHQ,2026-06-21 17:53,-82.6571,39.7556,CLR,M,M,M,10.00,M,76.00` (station, UTC time, lon, lat, cover layer 1, base ft, layer 2, base, visibility miles, weather codes, deg F). Station id is the 3-letter US code (K dropped). Pick the station nearest the site; several can be queried in one call.
  License: site disclaimer says the materials are public domain, free for any lawful use, attribution appreciated (`https://mesonet.agron.iastate.edu/disclaimer.php`, opened).
- **Aviation Weather Center data API** (`https://aviationweather.gov/api/data/metar?ids=KLHQ&format=json`), keyless, official US source. Only the previous 30 days (docs page opened), 100 requests per minute, 400 rows max. A dated query for June gave "Invalid value for date" when I tried the `date=YYYYMMDD_HHMMSSZ` form. Use it for recent flights only.
- Cover codes: CLR/SKC clear, FEW 1-2 oktas, SCT 3-4, BKN 5-7, OVC 8. ASOS ceilometers see only up to 12,000 ft (general knowledge), so high cloud can be missed.
- Not checked: NOAA NCEI archives, ERA5 (needs an account key), Open-Meteo.

## 7. Risks and first experiment

Biggest risks:
1. Exposure and sun lux calibration. A wrong lux against the manual EV gives a black or white frame. Mitigation: one calibration frame, then freeze.
2. Real video has unknown camera exposure, tone curve and white balance, so pixel comparison with renders is fragile. Compare shape and contrast after normalising, not raw colour.
3. Weather is a guess from an airport tens of km away, and clouds in the render cannot match the real sky pattern. Treat cloud class as a coarse bucket (clear, partly, overcast).

Smallest experiment (one Unreal slot, one small level, no terrain):
1. Python script spawns the five actors and the post process volume (recipe 3-6) and sets the light rotation from the 17:00 UTC example (pitch -72.67, yaw 244.73).
2. Read back the directional light rotation with `get_actor_rotation()`. Pass: pitch -72.67 +/- 0.01, yaw within 0.01 of 244.73 (mod 360). Fail: anything else.
3. Place a 2 m vertical post. Render one frame; the shadow must point away from the sun, towards north-west (azimuth 154.73 + 180 = 334.73), and its length be about `2 / tan(72.67) = 0.63 m`. Pass: shadow bearing within 3 deg and length within 15 percent. Fail: otherwise.
4. Repeatability: render twice after 30 frames each. Pass: mean pixel difference under 0.5 percent of range with exposure Manual. Fail: auto exposure drift or higher.
5. If the plugin is enabled, also call `get_sun_position` for the same input. Pass: Azimuth 154.73 +/- 0.5, Elevation 252.67 +/- 0.5. Fail: otherwise (then use the pipeline value).
6. Gate on the pure part now: unit test of the Python sun port against 154.73 / 72.67 (0.5 deg).

## Verified by opening
- `SunPosition.h`, `SunPosition.cpp`, `SunPosition.uplugin`, `SunPositionPlacement.cpp`, `SunPosition.build.cs`.
- `GeoReferencingSystem.h` (function list), `GeoReferencing.uplugin`.
- `SkyAtmosphereComponent.h`, `VolumetricCloudComponent.h`/`.cpp`, `SkyLightComponent.h`, `ExponentialHeightFogComponent.h`, `ExponentialHeightFog.h`, `DirectionalLightComponent.h`/`.cpp:303`, `Scene.h` exposure parts, `PostProcessEyeAdaptation.cpp:517-532, 612-665`, `VolumetricCloudRendering.cpp` console variable list, `BaseScalability.ini` cloud lines, `BaseEngine.ini:14`.
- The sun numbers were computed by running a Python port of the plugin formula (not Unreal).
- IEM request (ran, got rows), IEM disclaimer, AWC API page.

## Not verified
- Any Python call into Unreal (spawn, setters, `get_sun_position` Python name and out-param return shape). Nothing was run in the engine.
- Contents of binary assets: `SunSky.uasset` logic and defaults, the template maps' property values, cloud material default parameter values.
- Whether `SunPosition` loads without a C++ build in this Blueprint-only project (should; not tried).
- The rotation mapping is derived, not tested in the editor.
- Sun lux for a given EV100 and overcast lux ratio (general photographic knowledge, not from the docs or source).
- Cloud GPU cost in ms on the 8 GB card.
- Whether the sun disk and sky look right with Lumen and hardware ray tracing on.
