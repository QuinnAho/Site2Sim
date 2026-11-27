---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# PX4 software-in-the-loop in an Unreal Engine 5.9 level

> [!note] Orchestrator review, 2026-11-27
> - Not checked by the orchestrator. It shapes where C++ comes back (D-009): a small plugin that speaks PX4's simulator interface, after a first spike that uses PX4's own physics.
> - PX4 does not run natively on Windows. It needs WSL2 or a Linux machine, which is an install and the owner's call.


Research date 2026-11-27. PX4 docs read are the "main" docs; latest release tag is v1.18.0 (2026-11-24, opened via GitHub API).

## Recommendation (8 lines)
1. First build: design (a) light. PX4 SITL as a separate process, Unreal C++ plugin talks the Simulator MAVLink API over TCP 4560 in lockstep.
2. Keep the physics tiny: a rigid-body quad (thrust and drag from the actuator message) in the plugin, stepped at the IMU rate (250 Hz) inside the lockstep loop.
3. Send HIL_SENSOR (250 Hz), HIL_GPS (10 Hz) and HIL_STATE_QUATERNION (ground truth, 100 Hz+). Receive HIL_ACTUATOR_CONTROLS. About 600 lines of C++.
4. Do the first spike with PX4's own SIH physics instead (zero physics code): Unreal only reads a pose stream. If the spike works, design (b) is the cheaper fallback.
5. Do not adopt an AirSim fork: none lists UE 5.9, all pin old PX4 (v1.11 to v1.12), and Colosseum is archived.
6. Home: set lat/lon/alt in PX4 once, to the level's georeference origin, and send HIL_GPS from the level's own lat/lon/alt, never from PX4's local frame.
7. Camera cost on 8 GB: render at most one 1280x720 camera, decoupled from the physics tick (physics must not wait for the GPU).
8. Open risks: PX4 on Windows needs WSL2 or a Linux box; home/EKF origin behaviour with a MAVLink simulator not verified; lockstep stalls if Unreal hitches.

## Comparison table
| | (a) Unreal C++ physics + MAVLink lockstep | (b) physics in PX4 (SIH) or Gazebo; Unreal draws only | (c) adopt an AirSim fork |
|---|---|---|---|
| C++ amount | Medium: TCP client, 4 message types, rigid body, sensor models (~600 lines first cut) | Small: read a pose stream (SIH: HIL_STATE_QUATERNION on UDP 19410; Gazebo: gz transport or ROS 2) and move an actor | Small to start, large to own: a whole plugin of its own code base |
| Timing | Lockstep: PX4 clock is set from the HIL_SENSOR timestamp; PX4 waits for the sim every step. Unreal sets the pace | PX4 (SIH) or gz_bridge sets the pace; Unreal is a follower and can drop frames freely | Lockstep supported in AirSim docs (`LockStep: true`, `ClockType: SteppableClock`) |
| Camera and sensor cost, 8 GB GPU | Cameras cost GPU time but are decoupled from physics; IMU, GPS, baro are cheap CPU maths; rangefinder is one line trace | Same camera cost; no sensor code in Unreal except cameras. Gazebo adds a second renderer if the GUI is on (use `HEADLESS=1`) | Plugin adds its own capture pipeline; heavy sensors (lidar, segmentation) in Cosys-AirSim |
| Level must provide | Collision (physics body or sweep), home tied to the origin, terrain height by line trace for a rangefinder, wind optional | Collision only if you want crashes (SIH has none). Terrain: SIH can load a DEM; otherwise a flat ground assumption. Home via env vars | The fork's settings.json origin; collision built in |
| How it fails | Hitch in Unreal stalls PX4 (safe but slow); wrong frame signs make the quad flip; sim and PX4 clocks drift if lockstep is off | Drawn vehicle ignores terrain and walls, so "fly in the level" is only a visual; pose stream lag | Engine version mismatch (no 5.9 build); old PX4 protocol; abandoned or lagging upstream |
| Verdict | Recommended end state | Recommended first spike, and fallback | Not recommended |

## Step 1. PX4 simulation interfaces (docs opened)
Source: https://docs.px4.io/main/en/simulation/ (opened), https://docs.px4.io/main/en/sim_gazebo_gz/ (opened), https://docs.px4.io/main/en/sim_sih/ (opened), https://docs.px4.io/main/en/middleware/uxrce_dds.html (opened, last 15k characters not read), https://docs.px4.io/main/en/ros2/user_guide.html (opened, last 24k not read).
- Simulator MAVLink API (used by most external simulators, not by Gazebo or SIH). The simulator listens on TCP 4560, PX4 connects to it (opened). Source file `src/modules/simulation/simulator_mavlink/SimulatorMavlink.cpp` retries connect every 500 microseconds with TCP_NODELAY (opened).
- Messages. Simulator to PX4: HIL_SENSOR (IMU in SI units, NED body frame), HIL_GPS, HIL_STATE_QUATERNION (ground truth), HIL_OPTICAL_FLOW, HIL_RC_INPUTS_RAW. PX4 to simulator: HIL_ACTUATOR_CONTROLS (opened).
- Lockstep, from the source (opened): the HIL_SENSOR timestamp (`imu.time_usec`, id 0) sets PX4's monotonic clock. After PX4 consumes it the lockstep component advances. PX4 sends HIL_ACTUATOR_CONTROLS once per actuator output update, only after waiting for lockstep components. There is no fixed send rate. Flag `flags = 1` is set in lockstep builds. A heartbeat is sent once at the start of the send loop, not periodically.
- Rates: the init script comment says "Most mavlink simulator models provide IMU data at 250 Hz" (opened, px4-rc.simulator). No documented HIL_GPS rate; 10 Hz is a convention, not a documented number. PX4 asks the sim for HIL_STATE_QUATERNION at an interval of 5000 microseconds (200 Hz) via MAV_CMD_SET_MESSAGE_INTERVAL (opened, source).
- Speed: `PX4_SIM_SPEED_FACTOR` works with Gazebo, Gazebo Classic and SIH. Docs say desktops reach about 6 to 10x (opened). PteroSim docs also show `PX4_LOCKSTEP=1 PX4_SIM_SPEED_FACTOR=1`.
- Ports (opened): UDP 14550 ground station; UDP 14540 offboard APIs (14540 to 14549 for multi-vehicle); TCP 4560 simulator; UDP 8888 uXRCE-DDS agent; UDP 19410 SIH to the Hawkeye viewer.
- SIH (physics inside PX4, no MAVLink sim API): runs in lockstep, headless, quad is the only stable vehicle. Publishes simulated IMU, GPS, baro, mag, distance sensor, optical flow. Ground-truth topics `vehicle_global_position_groundtruth` and `vehicle_local_position_groundtruth` (opened). Build target `make px4_sitl_sih sihsim_quadx`. It sends HIL_STATE_QUATERNION on UDP 19410 (opened) and QGroundControl connects on 14550.
- Gazebo: PX4 talks to Gazebo through gz_bridge (Gazebo transport), not MAVLink. The bridge sets PX4 time every simulation step, which gives lockstep. `HEADLESS=1` skips the GUI. Gazebo Harmonic is default on Ubuntu 22.04; Harmonic, Ionic, Jetty on 24.04 (opened). Gazebo Classic is community-only.
- uXRCE-DDS with ROS 2: agent `MicroXRCEAgent udp4 -p 8888`; client replaced Fast-RTPS in v1.14; time sync via `UXRCE_DDS_SYNCT`, on by default; topics under `/fmu/out/`; subscribers need the sensor-data QoS; frames are NED/FRD in PX4 and ENU/FLU in ROS; ROS 2 Jazzy on Ubuntu 24.04 recommended (opened). Topic rates were in the part I could not read. Not a simulator link: it is the control and telemetry link, so it does not replace the sensor feed in design (a).

## Step 2. Existing Unreal integrations
| Repo | Last commit / push | License | Unreal | PX4 |
|---|---|---|---|---|
| Colosseum (CodexLabsLLC) https://github.com/CodexLabsLLC/Colosseum | push 2026-07-08; archived read-only on 2026-07-11 (opened, API) | README says MIT; API reports no recognised license | main branch says only 5.6; UE 4.27 on a branch | README says PX4 and ArduPilot SITL |
| Cosys-AirSim https://github.com/Cosys-Lab/Cosys-AirSim | last commit 2026-10-05, push 2026-11-19 | README says MIT (same as AirSim); API reports no recognised license | main = 5.8; 5.2.1 long-term branch | README says PX4 hardware-in-loop; PX4Scripts folder; docs example uses PX4 v1.11.3 |
| Project AirSim https://github.com/iamaisim/ProjectAirSim | last commit 2026-11-25 | MIT (API and README) | table says 5.2, 5.7, 5.8; Windows 11 and Ubuntu 22.04 | SITL and HITL listed; guide says PX4 v1.12.3 supported, others unsupported |
| PteroSim (proprietary) https://docs.px4.io/main/en/sim_pterosim/ | not checked | proprietary, free non-commercial tier | UE5, version not stated in the doc | Simulator MAVLink API, TCP 4560, lockstep; doc warns it may not work with current PX4 |
- Plainly: none of them lists UE 5.9. Cosys-AirSim and Project AirSim are active and reach 5.8. Whether any builds on 5.9 is untested here.
- Searching for a 2025/2026 PX4-to-UE 5.5+ plugin found only PteroSim (via the PX4 forum thread, only mentioned) and the old AirSim guide. No open-source UE5 PX4 plugin found.
- PX4 itself ships an X-Plane bridge (px4xplane, community) as another non-Unreal example of the same MAVLink API (only mentioned).

## Step 3. The three designs
See the table above. Extra detail:
- (a) The MAVLink API gives the vehicle the plugin owns: Unreal is truth for position, so collision, terrain and wind live where the level lives. PX4 measures nothing; the plugin builds IMU (body rates and specific force in FRD), baro, mag and GPS from the rigid body. Flip risk comes from NED/FRD vs Unreal's X east, Y south, Z up in cm. Convert once, in one function, and test it with a hover.
- (b) SIH keeps the whole loop inside PX4, so the only plugin work is reading HIL_STATE_QUATERNION (UDP 19410) or the groundtruth topics through DDS. Good for the proof. The drawn drone has no contact with the level, and the rangefinder reads PX4's own world, not Unreal's.
- (c) All three AirSim-family repos list a PX4 version older than current (v1.11.3 and v1.12.3 appear in their docs) while PX4 is at v1.18.0. Moving to 5.9 and to a new PX4 are two separate ports. They also bring their own settings and API, which the plan to write a plugin would replace.
- GPU: no number was found in any source for an 8 GB card; this is my estimate, to be measured. One 720p camera is light. Several cameras with the Lumen/Nanite landscape is the real cost.

## Step 4. Home and georeference
- Gazebo and SIH: set `PX4_HOME_LAT`, `PX4_HOME_LON`, `PX4_HOME_ALT` before launch. For SIH these map to `SIH_LOC_LAT0`, `SIH_LOC_LON0`, `SIH_LOC_H0`; with a terrain DEM loaded, the vehicle starts at the DEM height and H0 is used only outside the DEM (opened, SIH docs). The Gazebo page says "in Gazebo Classic" for the same variables, probably a docs slip (opened).
- Simulator MAVLink API (design a): PX4's `SimulatorMavlink.cpp` has no home handling (opened). The AirSim docs say the origin geo-point must match PX4's `LPE_LAT`/`LPE_LON` so home is correct, and to wait for the "home_set" message before takeoff (opened). In current PX4 I expect home to come from the first valid HIL_GPS fix, but I did not verify it. First test: arm, then read `home_position` and `vehicle_local_position.ref_lat/ref_lon/ref_alt`.
- HIL_GPS handling (opened): lat and lon in 1e-7 degrees, alt in millimetres. Both `altitude_msl` and `altitude_ellipsoid` are set from the same value, so PX4 sees no geoid offset. Feed it the EGM2008 height as MSL and keep it consistent in replay.
- Mapping: level origin (0,0,0) is the transverse Mercator centre. Choose the home lat/lon/height as the origin's lat/lon/EGM2008 height, or a pad nearby with its own coordinates, and set HIL_GPS from the level's georeference, not from PX4's local x/y. PX4 does the local frame on a sphere of 6,371,000 m, so its local NED will drift from the level at range; use lat/lon/alt as truth on both sides, as you already do for replays.
- Terrain for the rangefinder: SIH has `dist_bottom` and `terrain_alt` fields with a DEM (opened). In design (a) do a downward line trace in Unreal and send it as the distance sensor (HIL_DISTANCE_SENSOR is a standard MAVLink message; not checked in PX4 source here).

## Step 5. Replay from logs
- Default logged rates from `src/modules/logger/logged_topics.cpp` (opened): `vehicle_attitude` 50 ms (20 Hz); `vehicle_local_position` 100 ms (10 Hz); `vehicle_global_position` 200 ms (5 Hz); `vehicle_gnss` 100 ms; `sensor_gnss` 1000 ms (multi, 2); `home_position` on change; `estimator_status` 200 ms. SITL builds also log attitude, local and global position with no interval (full rate), plus the three `*_groundtruth` topics at 10 to 100 ms when `SYS_HITL` is 1 or more.
- Field names (opened, docs): `vehicle_global_position` has `lat` and `lon` (degrees, float64), `alt` (m AMSL, float32), `alt_ellipsoid`; `vehicle_attitude.q` is w,x,y,z (Hamilton), FRD body to NED earth; `vehicle_local_position` has x,y,z (NED, z down), heading, `ref_lat`, `ref_lon`, `ref_alt`. Topic names in newer logs are `vehicle_gnss` and `sensor_gnss`, not `vehicle_gps_position` (opened in logger source).
- Track recipe: use `vehicle_global_position` lat/lon/alt for position and `vehicle_attitude` q for orientation, resample on `timestamp` (microseconds since boot). Real flight at 5 Hz position needs interpolation; use SLERP for q.
- pyulog (opened): `pip install pyulog`; command line `ulog_info`, `ulog2csv -m vehicle_global_position,vehicle_attitude file.ulg`. Python: `ULog(path, message_name_filter_list=[...])`, `.data_list` items have `.name`, `.multi_id`, `.data` (dict of field name to numpy array), `.start_timestamp` (opened in `core.py`). Snippet: `u = ULog(p, ['vehicle_global_position']); d = next(x for x in u.data_list if x.name == 'vehicle_global_position' and x.multi_id == 0).data; d['lat']`.
- ULog file format: message types B, F, I, M, P, Q (definitions) and A, R, D, L, C, S, O (data) (opened).

## Step 6. First build: numbers
1. PX4 v1.18.0 SITL, build target `px4_sitl_default` with an airframe that has no simulator model (docs example `none_iris`; PteroSim page uses the same line), run in WSL2 with `PX4_SIM_HOSTNAME` set to the Windows host IP (PteroSim docs, opened). Or use a Linux machine on the same LAN.
2. Plugin opens a TCP listener on 4560. PX4 connects. Open the port in the firewall.
3. Loop at 250 Hz simulated time: build HIL_SENSOR (accel, gyro, mag, baro, temperature, timestamp = sim microseconds, id 0), send, wait for HIL_ACTUATOR_CONTROLS, step the rigid body by 4 ms.
4. HIL_GPS at 10 Hz, fix_type 3, 10 or more satellites, lat/lon/alt from the level georeference, velocity in cm/s.
5. HIL_STATE_QUATERNION at 100 to 200 Hz as ground truth (PX4 requests 200 Hz).
6. Fly with QGroundControl on UDP 14550 and MAVSDK or a script on UDP 14540. Mission upload from QGroundControl covers the first "fly in the level" demo.
7. Log with the SITL logger; read it with pyulog (step 5).
Leave for later: multi-vehicle (ports 4561 and up), wind, battery, failure injection, optical flow, ROS 2/uXRCE-DDS (UDP 8888) for offboard control, lidar, several cameras, faster-than-real-time.
Open risks: no verified UE 5.9 reference code; home origin behaviour with MAVLink sim not tested; the physics tick must not wait on rendering, otherwise lockstep stalls; PX4 on Windows is not native; PX4 sim ports and HIL message set may change between releases (rerun the check on v1.18.0); sphere-based local frame error at range.

## Verified by opening
- PX4 docs: simulation index, Gazebo (gz) page, SIH page, uXRCE-DDS page (first 100k chars), ROS 2 user guide (first 100k chars), ULog file format, logging page, message pages VehicleGlobalPosition, VehicleAttitude, VehicleLocalPosition, PteroSim page, Return mode page.
- PX4 source: SimulatorMavlink.cpp, logged_topics.cpp, px4-rc.simulator and rcS grep.
- pyulog README and core.py; GitHub API for the three repos and PX4 latest release.
- READMEs: Colosseum, Cosys-AirSim (and its px4_sitl.md), Project AirSim (README and px4.md).

## Not verified
- Whether any of the three repos builds or runs on UE 5.9 today (none lists it).
- Whether home position is set from the first HIL_GPS fix in v1.18.0, and the exact EKF origin rules.
- HIL_GPS and HIL_SENSOR required rates beyond the 250 Hz comment; the exact lockstep timing under load.
- uXRCE-DDS default topic rates; the dds_topics page.
- PteroSim last commit and Unreal version; the PX4 forum thread (only a search result).
- GPU memory use on an 8 GB card.
- The licence text of Colosseum and Cosys-AirSim (README says MIT, API reports none recognised).
- Message pages msg/*.msg raw files returned 404; fields are from the docs pages.
