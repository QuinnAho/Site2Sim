"""lane gp step 3 part 2: the plant poses, read off the package's height image and cover maps.

run with the pipeline's python, from pipeline/:
    uv run python ../tools/site2sim-ue/probes/make_plant_poses.py ../sites/hocking_hills <out.json>
keeps the four scatter poses and adds six: a lawn, a dry ridge and a mesic cove at eye height, a cliff foot
with talus looking at the wall, a stream bed, and one from 60 m up. each eye pose stands 1.7 m over the ground
8 m back from the spot whose 9 x 9 m mean score is highest inside the patch (20 m in from its edge), looking
at that spot. the scores are the cover groups the pose is for, so the frame shows what the group placed.
"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import scatter_judge as S  # noqa: E402

EYE_CM = 170.0
BACK_CM = 800.0
INSET_M = 20
WINDOW = 9
FRAME = {"fov": 60, "mode": "Lit", "width": 1280, "height": 720}
# a pose's score: the sum of these groups' cover, minus the others named with a minus
KINDS = {
    "plants_eye_lawn": ({"lawn": 1.0, "rough_grass": 0.5}, "the patch's most lawn"),
    "plants_eye_dry_ridge": ({"ridge_heath": 1.0, "floor_fern": -0.5}, "the most ridge heath and least fern"),
    "plants_eye_mesic_cove": ({"floor_fern": 1.0, "moss": 1.0, "floor_forb": 0.5}, "the most fern and moss"),
    "plants_eye_cliff_foot": ({"talus_near": 1.0, "talus_apron": 0.5}, "the most talus, looking at the wall"),
    "plants_eye_stream_bed": ({"stream_stones": 1.0}, "the most stream stones"),
    # lawn and litter both near: the window mean of their product peaks where the two meet
    "plants_eye_lawn_edge": ({"lawn*litter": 1.0}, "where the lawn meets the forest floor"),
}


def window_mean(a, k):
    pad = k // 2
    p = np.pad(a, pad, mode="edge")
    c = np.cumsum(np.cumsum(p, 0), 1)
    c = np.pad(c, ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


def main():
    pkg = S.load_package(sys.argv[1])
    b = pkg["build"]
    org = (b["location_cm"]["x"], b["location_cm"]["y"])
    q = b["scale_cm"]["x"]
    patch = b["scatter"]["patch"]
    c0, c1 = int((patch["x_min_cm"] - org[0]) / q) + INSET_M, int((patch["x_max_cm"] - org[0]) / q) - INSET_M
    r0, r1 = int((patch["y_min_cm"] - org[1]) / q) + INSET_M, int((patch["y_max_cm"] - org[1]) / q) - INSET_M
    ground = pkg["ground_cm"]

    def z(x, y):
        return float(S.sample(ground, np.array([x]), np.array([y]), org, q)[0])

    def pose(name, why, tx, ty, yaw):
        lx = tx - BACK_CM * np.cos(np.radians(yaw))
        ly = ty - BACK_CM * np.sin(np.radians(yaw))
        lz, tz = z(lx, ly) + EYE_CM, z(tx, ty)
        pitch = float(np.degrees(np.arctan2(tz - lz, BACK_CM)))
        target = {"x": round(tx, 1), "y": round(ty, 1), "z": round(tz, 1)}
        return {"name": name, "why": why, "target_cm": target,
                "location": {"x": round(lx, 1), "y": round(ly, 1), "z": round(lz, 1)},
                "rotation": {"pitch": round(pitch, 2), "yaw": round(float(yaw), 1), "roll": 0.0}, **FRAME}

    out = json.loads((HERE.parent / "poses" / "hocking_hills_scatter.json").read_text(encoding="utf-8"))
    out["how"] += ". lane gp step 3 part 2 adds six, made by probes/make_plant_poses.py from the cover maps"
    for name, (weights, what) in KINDS.items():
        if "lawn*litter" in weights:
            both = window_mean(pkg["cover"]["lawn"], 15) * window_mean(pkg["cover"]["litter"], 15)
            m = both[r0:r1, c0:c1]
        else:
            score = sum(w * pkg["cover"][g] for g, w in weights.items())
            m = window_mean(score, WINDOW)[r0:r1, c0:c1]
        r, c = np.unravel_index(int(np.argmax(m)), m.shape)
        r, c = r + r0, c + c0
        tx, ty = org[0] + c * q, org[1] + r * q
        if name == "plants_eye_cliff_foot":
            # look uphill, at the wall: the steepest rise over 15 m among 16 ways
            yaws = np.arange(0, 360, 22.5)
            rise = [z(tx + 1500 * np.cos(np.radians(a)), ty + 1500 * np.sin(np.radians(a))) for a in yaws]
            yaw = float(yaws[int(np.argmax(rise))])
            # stand back from the foot, so the camera looks at the talus and up the wall
            tx -= 400 * np.cos(np.radians(yaw))
            ty -= 400 * np.sin(np.radians(yaw))
        else:
            # look along the flattest way, so the ground fills the frame
            yaws = np.arange(0, 360, 45)
            here = z(tx, ty)
            drop = [abs(z(tx - BACK_CM * np.cos(np.radians(a)), ty - BACK_CM * np.sin(np.radians(a))) - here)
                    for a in yaws]
            yaw = float(yaws[int(np.argmin(drop))])
        print(f"{name}: score {m.max():.3f} at row {r} col {c}, yaw {yaw}")
        if name == "plants_eye_lawn":
            lawn = (tx, ty)
        why = f"1.7 m up, 8 m back from {what} in the patch (9 x 9 m mean)"
        out["poses"].append(pose(name, why, tx, ty, yaw))
    cx, cy = (patch["x_min_cm"] + patch["x_max_cm"]) / 2, (patch["y_min_cm"] + patch["y_max_cm"]) / 2
    gz = z(cx, cy + 8000)
    lz = gz + 6000
    pitch = float(np.degrees(np.arctan2(z(cx, cy) - lz, 8000)))
    out["poses"].append({"name": "plants_above_60m", "why": "60 m above the ground 80 m south of the patch "
                         "centre, looking north at its middle",
                         "target_cm": {"x": cx, "y": cy, "z": round(z(cx, cy), 1)},
                         "location": {"x": cx, "y": cy + 8000, "z": round(lz, 1)},
                         "rotation": {"pitch": round(pitch, 2), "yaw": -90.0, "roll": 0.0}, **FRAME})
    # the lawn from 60 m up, 80 m back to the south, looking at it
    tx, ty = lawn
    lz = z(tx, ty + 8000) + 6000
    why = "60 m above the ground 80 m south of the lawn spot, looking north at it"
    out["poses"].append({"name": "plants_above_lawn_60m", "why": why,
                         "target_cm": {"x": tx, "y": ty, "z": round(z(tx, ty), 1)},
                         "location": {"x": tx, "y": ty + 8000, "z": round(lz, 1)},
                         "rotation": {"pitch": round(float(np.degrees(np.arctan2(z(tx, ty) - lz, 8000))), 2),
                                      "yaw": -90.0, "roll": 0.0}, **FRAME})
    Path(sys.argv[2]).write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(f"{len(out['poses'])} poses in {sys.argv[2]}")


if __name__ == "__main__":
    main()
