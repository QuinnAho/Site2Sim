"""lane 2d probe, runs inside unreal: the python names the scatter graph needs, read off the engine.

makes one transient graph with every node type the scatter uses, and writes each node's pin labels and a
few property reads to the sentinel. nothing is saved. it fails when a class or a call is missing.
"""
import json
import os
import traceback

import unreal

NODES = ("PCGGetLandscapeSettings", "PCGSurfaceSamplerSettings", "PCGCreatePointsSettings",
         "PCGCopyPointsSettings", "PCGProjectionSettings", "PCGAttributeFilteringRangeSettings",
         "PCGMetadataMathsSettings", "PCGAttributeNoiseSettings", "PCGDensityFilterSettings",
         "PCGTransformPointsSettings", "PCGStaticMeshSpawnerSettings", "PCGGenericUserParameterGetSettings",
         "PCGCullPointsOutsideActorBoundsSettings", "PCGNormalToDensitySettings")


def pins(node):
    def labels(pins):
        return [str(p.get_editor_property("properties").get_editor_property("label")) for p in pins]
    return {"in": labels(node.input_pins), "out": labels(node.output_pins)}


def main():
    out, error = {}, None
    try:
        graph = unreal.new_object(unreal.PCGGraph, name="S2SProbe")
        for n in NODES:
            cls = getattr(unreal, n, None)
            if cls is None:
                out[n] = "missing class"
                continue
            node, settings = graph.add_node_of_type(cls)
            out[n] = pins(node)
            out[n]["props"] = sorted(p for p in dir(settings) if not p.startswith("_"))[:400]
        pt = unreal.PCGPoint()
        out["PCGPoint"] = sorted(p for p in dir(pt) if not p.startswith("_"))
        d = unreal.PCGSoftISMComponentDescriptor()
        out["descriptor"] = sorted(p for p in dir(d) if not p.startswith("_"))
        bi = d.get_editor_property("body_instance")
        out["body_instance"] = sorted(p for p in dir(bi) if not p.startswith("_"))
        e = unreal.PCGMeshSelectorWeightedEntry()
        out["entry"] = sorted(p for p in dir(e) if not p.startswith("_"))
        out["toolset"] = sorted(p for p in dir(unreal.PCGToolset) if not p.startswith("_"))[:200]
        out["enums"] = {k: [str(x) for x in dir(getattr(unreal, k)) if x.isupper()]
                        for k in ("PCGMetadataTypes", "PCGMedadataMathsOperation", "PCGCoordinateSpace",
                                  "PCGComponentGenerationTrigger", "PCGMetadataFilterMode")
                        if hasattr(unreal, k)}
        out["has_math_enum"] = [k for k in dir(unreal) if "MathsOp" in k or "MedadataMaths" in k]
        comp = unreal.PCGComponent
        out["component"] = sorted(p for p in dir(comp) if not p.startswith("_"))[:300]
    except Exception as ex:  # report what broke
        error = f"{type(ex).__name__}: {ex}"
        out["traceback"] = traceback.format_exc()[-1500:]
    with open(os.environ["UEKIT_SENTINEL"], "w", encoding="utf-8") as f:
        json.dump({"note": error or "api probe read", "metrics": out}, f, indent=1)
    if error:
        raise RuntimeError(error)


main()
