---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Coordinate contract: site frame, UE 5.9 GeoReferencing, heights, rasters, NED

> [!note] Orchestrator review, 2026-11-27
> - No corrections. One consequence to check in the first Unreal lane: origin Up = 0 puts the level at its true altitude, so a site at 2,000 m sits at Z = 200,000 cm. Sky, fog and cloud defaults assume ground near Z = 0.
> - One correction, found by lane 1a's hand-worked test: in the worked example of step 6 the northing is 1000.24 m, not 1000.19 m, so engine Y is -100,024 cm. A point off the central meridian gains a small transverse Mercator term, about 0.05 m here. 1000.19 m is the value for a point due north.


Tags: [src] = read in plugin source. [calc] = computed here (formula shown). [url] = from a page I opened.
P = D:\UnrealVersions\UE_5.9\Engine\Plugins\Runtime\GeoReferencing
cpp = P\Source\GeoReferencing\Private\GeoReferencingSystem.cpp ; h = P\Source\GeoReferencing\Public\GeoReferencingSystem.h

## Recommended contract (6 lines)
1. CRS: site-centred transverse Mercator, k=1, WGS84, metres. ProjectedCRS = `+proj=tmerc +lat_0=<lat0> +lon_0=<lon0> +k=1 +x_0=0 +y_0=0 +datum=WGS84 +units=m +no_defs +type=crs` (lat0/lon0 = site centre, rounded to 1e-6 deg, stored in the manifest). Not UTM.
2. Origin: FlatPlanet, bOriginLocationInProjectedCRS=true, Easting=0, Northing=0, Up=0. Whole numbers by construction, because the projection itself is centred on the site.
3. Axes: engine X = east, Y = SOUTH (-north), Z = up; 1 uu = 1 cm. engine = (E*100, -N*100, Up*100) [src cpp:205, 235].
4. Vertical: Up = metres above the EGM2008 geoid (EPSG:3855), same as Copernicus GLO-30. Convert 3DEP and flight-log heights offline. Manifest records the datum and the undulation at the centre.
5. Grid: pitch p m, vertex i at x = x0 + i*p, row j at y = ytop - j*p, x0 = -1008p, ytop = +1008p (2017 x 2017). Warp with a pixel-is-area transform whose pixel CENTRES sit on the vertices (step 5).
6. Replay from logged lat/lon/alt through pyproj, NOT the log's local NED (wrong by up to 7 m at 2.5 km, step 6). Yaw_UE = (heading_true - gamma) - 90 deg; gamma <= 0.03 deg at 5 km, skip it.

## Step 1. Plugin source (v1.0, not experimental; P\GeoReferencing.uplugin)

Settings on AGeoReferencingSystem (h):
- PlanetShape FlatPlanet (default) / RoundPlanet: h:349
- ProjectedCRS FString, default "EPSG:32631": h:356. GeographicCRS, default "EPSG:4326": h:363
- bOriginAtPlanetCenter (Round only) h:374; bOriginLocationInProjectedCRS (default true) h:385
- OriginLatitude / OriginLongitude / OriginAltitude (used when the projected flag is false): h:391, 397, 403
- OriginProjectedCoordinatesEasting (default 500000) / Northing (default 5000000) / Up (default 0): h:409, 415, 421
- All doubles. The "integer values" warning (h:381) is a doc comment about authoring in external tools. Code copies the doubles unchanged (cpp:771-781); nothing rounds or checks.
- Geographic structs: FGeographicCoordinates(Longitude, Latitude, Altitude) GeographicCoordinates.h:22-27. The 3-double ctor is (Lon, Lat, Alt) but the FVector ctor is X=Lat, Y=Lon, Z=Alt (h:19-20): a trap.

Conversion functions (C++ -> Blueprint node; header line):
- EngineToProjected / ProjectedToEngine: nodes "Engine To Projected" / "Projected To Engine" h:63, 69 (C++ h:168, 173)
- EngineToGeographic / GeographicToEngine: BlueprintCallable h:193, 199
- ProjectedToGeographic / GeographicToProjected: nodes h:91, 97 (C++ h:207, 212)
- EngineToECEF / ECEFToEngine h:77, 83; ProjectedToECEF / ECEFToProjected h:105, 111; GeographicToECEF / ECEFToGeographic h:119, 125
- GetENUVectorsAt Engine/Projected/Geographic/ECEF Location h:244, 133, 255, 139; GetECEFENUVectorsAtECEFLocation h:145
- GetTangentTransformAt Engine/Projected/Geographic/ECEF Location h:271, 151, 282, 157; GetPlanetCenterTransform h:293
- IsCRSStringValid(FString, FString& Error) h:301 (cpp:587)
- Get{Geographic,Projected}Ellipsoid{Max,Min}Radius h:310-326; ApplySettings ("Apply Runtime Changes") h:336 (cpp:686); static GetGeoReferencingSystem(WorldContext) h:51
- Python: the K2_ functions are UFUNCTIONs, so they should be reachable from unreal Python under snake_case K2 names (e.g. k2_engine_to_projected). Assumed from UHT naming, not tried. EngineToGeographic and GeographicToEngine have no K2_ prefix.

Flat Planet axis map, exact:
- cpp:165-170 builds WorldFrameToUEFrame; comment: "Northing (Y) is UE World -Y because of left-handed convention".
- EngineToProjected, FlatPlanet (cpp:200-209): `UEWorld = Engine * (0.01, -0.01, 0.01); Projected = UEWorld + WorldOriginLocationProjected`.
- ProjectedToEngine, FlatPlanet (cpp:227-236): `Engine = (Projected - WorldOriginLocationProjected) * (100, -100, 100)`.
- So X_uu = (E-E0)*100, Y_uu = -(N-N0)*100, Z_uu = (Up-Up0)*100. Translation + Y flip + cm scale. No curvature, no convergence.
- Up passes through PROJ unchanged for 2D CRSs (proj_coord x,y,z, cpp:360-376). No vertical transform; "Altitude" is whatever datum you feed in.
- ENU vectors in flat mode (cpp:467-488) do apply grid convergence (finite difference in the projection) and flip Y.
- Bug to know: cpp:449-453, 494-498, 532-535 declare `FEllipsoid& Ellipsoid = Impl->GeographicEllipsoid` then assign `Ellipsoid = Impl->ProjectedEllipsoid`. The reference assignment overwrites the stored geographic ellipsoid. Harmless when both CRSs are WGS84. Not tested at runtime.
- ProjectedCRS is also converted to EPSG:4978 (ECEF) at cpp:702 (define cpp:33). So the string must be a full CRS with a datum, or ApplySettings fails (error toast, cpp:719-727, editor only).

## Step 2. PROJ bundled
- Version 9.1.1: proj.h in Source\ThirdParty\vcpkg-installed\overlay-x64-windows\include\proj.h (PROJ_VERSION 9.1.1); proj.db metadata PROJ.VERSION=9.1.1, PROJ_DATA.VERSION=1.12, EPSG v10.076 (2022-08-31), read read-only with sqlite3. The overlay port's vcpkg.json says 7.2.1 (Source\ThirdParty\overlay-ports\proj4): stale, header and db say 9.1.1. Static proj.lib 172 MB.
- Data: P\Resources\PROJ\proj.db (8,282,112 bytes), proj.ini, nad.lst, small text files (CH, GL27, ITRF2000/2008/2014, nad27, nad83, world, other.extra). NO .tif/.gtx/.gsb grid files. proj.ini: network off ("network = on" is commented out).
  => No geoid in the plugin. Do not use compound CRSs like EPSG:4326+3855 there. Convert vertical in Python.
- How the string gets there: cpp:805-875 InitPROJLibrary: proj_context_create, search path = <PluginBase>/Resources/PROJ (cpp:821-831), proj.db set read-only (cpp:837), packaged builds use a UFS file API + sqlite VFS "unreal-fs" (cpp:867-872; UFSProjSupport.cpp). Then GetPROJProjection (cpp:904-936): proj_create_crs_to_crs(ctx, source, dest, nullptr), then proj_normalize_for_visualization. The ProjectedCRS string goes to PROJ unchanged. h:352 says: code, WKT, or PROJ strings.
- Custom PROJ string or WKT as ProjectedCRS: should work (proj_create_crs_to_crs accepts what proj_create accepts; "+proj=tmerc ... +type=crs" is valid in PROJ 9). NOT run in the engine (editor open). Test for the owner: paste the string, watch for the toast "Error in one CRS definition string" (cpp:719-727) or call IsCRSStringValid. GetEllipsoid (cpp:639-680) runs proj_get_ellipsoid on the string; fine for +datum=WGS84.
- Use `+datum=WGS84` (or WKT), not bare `+ellps=WGS84`, so the ECEF step has a datum.

## Step 3. Frame comparison (lat 45, WGS84: N=6388838 m, M=6367382 m, R=sqrt(MN)=6378101 m [calc])
Formulas [calc]: TM scale k = k0 (1 + x^2/(2R^2)); convergence gamma = x tan(lat)/N; flat-frame height drop d^2/(2R); AEQD tangential scale 1 + (d/R)^2/6.
x: "edge" = half width, "corner" = half width * sqrt2.

(a) UTM, k0 = 0.9996:
- scale error: -40.0 cm/km on the central meridian; -32.4 at 79 km off; -9.4 at 158 km; +28.7 at the zone edge (237 km).
- convergence: 0 on the CM, up to 2.12 deg at the zone edge (3 deg * sin45).
- heights: flat, no drop.
(b) site-centred TM, k=1:
- scale error, edge / corner: 2 km 0.0012 / 0.0025 cm/km; 5 km 0.0077 / 0.0154; 20 km 0.123 / 0.246.
- convergence, edge / corner: 2 km 0.0090 / 0.0127 deg; 5 km 0.0224 / 0.0317 deg (1.35 / 1.90 arcmin); 20 km 0.090 / 0.127 deg.
- heights: flat, no drop.
(c) local tangent plane ENU (topocentric, Z = height above the plane):
- scale: 0 at the centre; horizontal ground distance is chord-like, arc-vs-chord error is the same order as (d), under 0.1 cm/km at 20 km.
- convergence: same as (b) (axes parallel to the centre ENU).
- heights: Earth drops d^2/(2R): 2 km edge 0.078 m / corner 0.157 m; 5 km 0.49 / 0.98 m; 20 km 7.84 / 15.68 m. DEM heights (above geoid) must have the drop subtracted, GNSS must go via ECEF to ENU.
(d) azimuthal equidistant at the centre (+proj=aeqd):
- radial scale exactly 1; tangential 5 km edge 0.0026, corner 0.0051 cm/km; 20 km 0.041 / 0.082.
- convergence: same order as (b). Flat Z, no drop.

Error at the site edge in metres [calc]:
- UTM, site on the CM: 2 km 0.40 m, 5 km 1.00 m, 20 km 4.00 m (= 0.0004 * half width). Site 1.5 deg off the CM: 0.23, 0.57, 2.28 m. Site at the zone edge: 0.29, 0.72, 2.87 m. UTM fails 2 m at 20 km and eats 25-50 percent of it at 5 km.
- (b): 5 km edge 0.0002 m; 20 km edge 0.012 m; 20 km corner 0.035 m.
- (d): 20 km corner 0.012 m.
FlatPlanet only translates (cpp:205), so (c) would put all curvature handling in Python for no gain. Plugin has no aeqd-specific support beyond the PROJ string.

Recommendation: (b). Error under 0.1 m up to 20 km, origin (0,0,0), the PROJ string works in the plugin, same math as UTM (PROJ tmerc, proj.ini tmerc_default_algo=poder_engsager), convergence 0 at the centre. Runner-up (d) if exact radial distance matters; untested in the plugin.
Plugin settings: ProjectedCRS = the tmerc string; GeographicCRS = EPSG:4326; PlanetShape = FlatPlanet; bOriginLocationInProjectedCRS = true; Easting 0, Northing 0, Up 0.
Caveat: 3DEP horizontal datum is NAD83 (from memory, not verified). NAD83 vs WGS84 differ by 1-2 m in CONUS; PROJ's default EPSG:4269 -> 4326 ensemble gives no shift. Record the source datum in the manifest.

## Step 4. Heights
- Copernicus GLO-30: EGM2008 (EPSG:3855) vertical, WGS84-G1150 horizontal [url: dataspace.copernicus.eu COP-DEM collection page].
- USGS 3DEP: the USGS products page does NOT state the datum (only horizontal CRS per product). From memory NAVD88 (GEOID18 in CONUS). Not verified; read each tile's XML.
- PX4: vehicle_global_position has `alt` "Altitude AMSL" and `alt_ellipsoid` "Altitude above ellipsoid" (msg/versioned/VehicleGlobalPosition.msg). vehicle_local_position has ref_lat, ref_lon, ref_alt "Reference altitude AMSL". Which geoid PX4 uses: not verified (believed EGM96).
- ArduPilot: log POS.Alt is "Canonical vehicle altitude", RelHomeAlt relative to home (ardupilot.org/plane/docs/logmessages.html). GPS.Alt datum not read. MAVLink common.xml GPS_RAW_INT: alt = MSL, alt_ellipsoid = "above WGS84, EGM96 ellipsoid" (sic).
- DJI: not opened. From memory: height relative to takeoff plus a GPS altitude, datum unknown. Require takeoff lat/lon/alt.
- Geoid models differ (EGM96 vs EGM2008, GEOID18 vs EGM2008) by tens of cm to about a metre or more [not verified], so store the geoid per log.
Recommendation: site vertical = EGM2008 orthometric. Manifest fields: vertical_datum="EGM2008", vertical_epsg=3855, horizontal_datum="WGS84", proj_string, origin_lat, origin_lon, origin_up_m=0, geoid_undulation_centre_m (N = h_ellipsoid - H), dem_source, dem_native_vertical_datum, dem_native_horizontal_datum, per-log alt_kind in {ellipsoid, egm96_msl, egm2008, navd88, relative_takeoff}, home_lat/lon/alt.
Offline with pyproj (sizes from HTTP HEAD on cdn.proj.org, opened):
- us_nga_egm08_25.tif 80,585,622 bytes (80.6 MB), EGM2008 25': https://cdn.proj.org/us_nga_egm08_25.tif
- us_nga_egm96_15.tif 2,710,815 bytes (2.7 MB), EGM96: https://cdn.proj.org/us_nga_egm96_15.tif
- us_noaa_g2018u0.tif 16,742,155 bytes (16.7 MB), GEOID18 CONUS: https://cdn.proj.org/us_noaa_g2018u0.tif
- Place them in the pyproj data dir (`pyproj.datadir.get_data_dir()`) or set PROJ_DATA, or run once with PROJ_NETWORK=ON and copy the cache.
- `Transformer.from_crs("EPSG:4979", "EPSG:4326+3855", always_xy=True)` maps ellipsoid height to EGM2008 height. Test that the output differs from the input (a missing grid can silently give no shift: a false green).
- pyproj and rasterio are not installed in this Python, so none of this was run.

## Step 5. Raster alignment
- Copernicus GLO-30: the page lists "RasterPixelIsPoint" for the DGED/DTED GeoTIFF (area only for INSPIRE); tile 1x1 deg at 1 arcsec [url COP-DEM page]. I did not open a real tile. Rule: never hand-shift; read `src.transform` through rasterio and log `src.tags()['AREA_OR_POINT']` for one real tile.
- GDAL: AREA_OR_POINT=Point is stored in the GeoTIFF RasterPixelIsPoint key; GTIFF_POINT_GEO_IGNORE (default off) controls how the geotransform treats it (gdal.org GTiff page; the page does not state the shift, see RFC 33). From memory: GDAL shifts the geotransform by half a pixel so it behaves as pixel-is-area and keeps the tag as metadata. Pitfall: tools that ignore the tag land half a pixel (about 15 m for GLO-30) off, and a double shift is easy.
- Output grid (rasterio.warp.reproject with explicit dst_transform, dst_crs = the tmerc string, width = height = 2017):
  p = pitch in m (2016 quads cover 2016*p; 5 km site -> p = 2.5 m, 5040 m).
  transform = Affine(p, 0, x0 - p/2, 0, -p, ytop + p/2), x0 = -1008p, ytop = +1008p.
  Check [calc]: centre of col i, row j = (x0 - p/2 + (i+0.5)p, ytop + p/2 - (j+0.5)p) = (x0 + i p, ytop - j p). Assert `transform * (i+0.5, j+0.5) == (x0 + i*p, ytop - j*p)` in a test.
- Landscape side (not checked in UE source): row j increases with engine +Y = south, so row 0 = north, which matches. Landscape actor X = x0*100, Y = -ytop*100 (cm), Scale X = Y = p*100. Z: 16-bit heights, check the scale and offset in source; do not assume.
- Resampling (from GDAL practice, no page opened): elevation bilinear, or `average` when the source is finer than 2x the target (3DEP 1 m to 2.5 m); avoid cubic (overshoot). Class rasters: `nearest` up, `mode` down, never interpolate. Canopy height: bilinear up, `average` down, with nodata masked out of the average.

## Step 6. NED to Unreal
Facts: PX4 local NED x=North, y=East, z=Down, origin ref_lat/ref_lon/ref_alt (VehicleLocalPosition.msg). PX4 lat/lon<->local is azimuthal equidistant on a SPHERE R=6,371,000 m (src/lib/geo/geo.cpp:57-101, geo.h:55). ArduPilot lat/lng -> NE: 1e-7 deg = 0.011131884502145034 m (AP_Math/definitions.h:52, R = 6,378,100 m at definitions.h:48) times cos(mean lat) (AP_Common/Location.cpp:276, 421-422).
Consequence [calc, lat 45]: local-NED metres vs true ground metres: PX4 north x1.000568, east x0.997208; ArduPilot north x1.001683, east x0.998319. At 2.5 km: PX4 north +1.42 m, east -6.98 m; ArduPilot north +4.21 m, east -4.20 m. That breaks the 2 m goal. So replay from lat/lon/alt. Use local NED only live in SITL, where the sim is in the same NED frame as the vehicle.
Exact map from NED (n, e, d in m; psi = heading clockwise from true north, degrees):
1. (E_p, N_p, Up_p) = the NED origin in the site frame (pyproj from ref_lat/lon; ref_alt converted to EGM2008).
2. E = E_p + e; N = N_p + n; Up = Up_p - d.
3. Engine X = E*100, Y = -N*100, Z = Up*100 cm [cpp:235].
4. Yaw_UE = psi - 90 deg. Reason: UE forward = (cos t, sin t); true heading psi gives forward (sin psi, -cos psi) in (X, Y); so t = psi - 90. Checks: north 0 -> -90, east 90 -> 0, south 180 -> 90, west 270 -> 180. UE yaw is positive from X toward Y, clockwise seen from above.
5. Grid convergence: grid bearing = psi - gamma, gamma = x tan(lat)/N, positive east of the CM (true = grid + gamma). Site-centred TM: gamma <= 0.032 deg at a 5 km corner, 0.127 deg at a 20 km corner [calc], so skip. UTM: up to 2.12 deg.
6. Magnetic headings need declination (east positive) added first. Which log fields are magnetic: not verified.
Worked example [calc]: TM origin lat0 = 45.0000, lon0 = 6.0000, E0 = N0 = 0. Log point lat 45.0090, lon 6.0100, ellipsoid height 520 m with undulation 50 m, so Up = 470.0 m; heading 135 deg true.
- dN = rad(0.0090) * M(45.0045) = 1000.19 m; dE = rad(0.0100) * N * cos(45.009 deg) = 788.34 m (TM at k=1 differs by ~1e-8, ignored).
- Engine X = 78,834 cm, Y = -100,019 cm, Z = 47,000 cm. Yaw = 135 - 90 = 45 deg (forward = X+, Y+: east and south, so south-east: correct).
- Same point via PX4 local NED: N = 1000.75, E = 786.14 (+0.56 m, -2.20 m wrong). Via ArduPilot NED: N = 1001.87, E = 787.08 (+1.68 m, -1.26 m wrong).

## Contradictions with the spec's plan (spec file not read, only the plan as briefed)
- "Whole-number origin": only a doc comment (h:381), code uses doubles. A site-centred TM makes it moot.
- "Y flip": confirmed (cpp:205, 235).
- If the CRS is UTM the 2 m target fails (up to 4 m at 20 km, 1 m at 5 km on the CM).
- Plugin has no geoid grids and PROJ network is off: vertical conversion cannot happen in the plugin.
- Local NED is not a metric frame (up to 7 m at 2.5 km).

## Verified by opening
- Plugin: GeoReferencingSystem.h (all); GeoReferencingSystem.cpp (150-240, 360-490, 686-936 and greps); UFSProjSupport.cpp; GeographicCoordinates.h; GeoReferencingBFL.*; both Build.cs; Proj.Build.cs; GeoReferencing.uplugin; proj.ini; Resources/PROJ listing; proj.db metadata; proj.h version; overlay-ports vcpkg.json.
- PX4 geo.cpp/geo.h (grep), VehicleLocalPosition.msg, VehicleGlobalPosition.msg. ArduPilot Location.cpp, definitions.h (grep); logmessages page (POS, GPS section start). MAVLink common.xml GPS_RAW_INT.
- Copernicus COP-DEM page; GDAL GTiff driver page; USGS 3DEP page (no datum on it); cdn.proj.org file sizes (HEAD).

## Not verified
- Any custom PROJ string loading in the engine; IsCRSStringValid on it; Python K2_ names.
- A real GLO-30 tile's transform and AREA_OR_POINT; 3DEP datums; DJI altitude meaning; PX4 geoid; ArduPilot GPS.Alt datum; true vs magnetic heading per field.
- Landscape 16-bit scale and vertex placement in UE source; resampling advice (no page opened).
- pyproj geoid-grid recipe (pyproj not installed); geoid-model difference magnitudes.
