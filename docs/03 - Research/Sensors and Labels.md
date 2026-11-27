---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# Sensors and labels in a data-built UE 5.9 level

> [!note] Orchestrator review, 2026-11-27
> - Not checked by the orchestrator. The design point: the level build has to write labels from the start, because adding them later means baking the scatter again. That is a class id on every scatter mesh entry, a surface type on every ground layer, and a class table in the manifest.
> - Nothing was run. Three unknowns sit under the recipe: a capture from editor Python outside play mode, a class id read back exactly through a post process, and class ids on skinned instances, which are the trees that sway.


Paths are relative to the engine root (UE 5.9.0 source). Read in source only. Nothing was run.

## First-version recipe (8 lines)

1. Camera: one USceneCaptureComponent2D per sensor, spawned by editor Python, `CaptureScene()` per frame (Components/SceneCaptureComponent2D.h:299), `bCaptureEveryFrame=false`, `bAlwaysPersistRenderingState=true` (SceneCaptureComponent.h:132, needed for Lumen and TAA state).
2. Color: Capture Source FinalColorLDR into an RTF_RGBA8 target for the picture, or FinalColorHDR into RGBA16f/32f if raw is wanted.
3. Depth: second capture, Capture Source SceneDepth (cm, view-space Z in R) into RTF_RGBA32f, export as EXR. Never RTF_R32f (it exports as PNG).
4. Lens: v1 pinhole at 90 deg and ordinary FOV. Fisheye 150 deg = cube capture, 6 faces of 1024 px, remapped to equidistant fisheye in numpy. No engine fisheye exists.
5. Labels, scattered objects: `bRenderCustomDepth=true` plus a class stencil value 2..255 on each PCG descriptor. Read it with a post process material (SceneTexture CustomStencil) in a capture with RGBA32f target.
6. Labels, ground: give the Landscape stencil 1 (one value for the whole actor). Ground class per pixel is found offline: depth plus pose gives world XY, then look up the site package land-cover raster. Material route is the v2.
7. Ranges: `LineTraceSingleByChannel` with `bReturnPhysicalMaterial=true`. Landscape layers map to physical materials, so the ground class comes free.
8. Build must write: stencil per class on every ISM descriptor, collision profile per mesh class, a physical material on each Landscape layer info, r.CustomDepth=3 in project settings.

---

## 1. Camera capture

| Route | Needs play? | Same as viewport? | Source |
|---|---|---|---|
| USceneCaptureComponent2D `CaptureScene()` | not stated as needing it; BlueprintCallable so Python can call it | Not identical. Own renderer pass, own view state, motion blur forced off in constructor (Private/Components/SceneCaptureComponent.cpp:186), TAA off for 2D by default (:685). Lumen works only with a persistent view state (Renderer/Private/SceneCaptureRendering.cpp:1491-1499). Nanite works (same scene renderer). | Components/SceneCaptureComponent2D.h:288-299 |
| `bMainViewFamily` / `bMainViewCamera` flags on the same component | same | Closest to the viewport: renders with main view family, resolution, camera and inherited post process | SceneCaptureComponent2D.h:166-186 |
| SceneCaptureToolset (the MCP capture) | editor only | Own offscreen family built with `ESFIM_Game` flags. Pose is explicit. Returns 8-bit PNG (FColor, ReadPixels), alpha forced opaque. Max size set by `r.SceneCaptureToolset.MaxResolution`. Good for pictures, useless for metric depth. | Plugins/Experimental/Toolsets/SceneCaptureToolset/.../SceneCaptureToolset.cpp:979-1070, 1507-1525, 139 |
| `AutomationLibrary.TakeHighResScreenshot(ResX,ResY,File,Camera,...,Delay,bForceGameView)` | editor task, async, several frames | Is the viewport render (full post, Lumen, Nanite). Returns an editor task, not a pixel array. | Source/Developer/FunctionalTesting/Public/AutomationBlueprintFunctionLibrary.h:144 |
| Movie Render Queue | needs a sequence and an executor; heavy startup | Full quality, accumulation passes | Plugins/MovieScene/MovieRenderPipeline (not opened in depth) |
| CineCameraSceneCapture plugin (experimental) | n/a | Mirrors a CineCamera into a capture, `bFollowSceneCaptureRenderPath` to choose path | Plugins/Experimental/CineCameraSceneCapture/.../CineCameraSceneCaptureComponent.h:16-45 |

Pick: scene capture component for sensors (numeric targets, several outputs per pose). MCP capture for eyeballing frames.
`bRenderInMainRenderer` (SceneCaptureComponent2D.h:134) is a cheap path for depth, normal, base color but disables lighting and shadows.

## 2. Lens models

- Rectilinear only for 2D capture: `FOVAngle` UI max 170, clamp max 360 (SceneCaptureComponent2D.h:43). A 150 deg rectilinear image stretches badly at the edge (tan 75 deg = 3.7). Not a fisheye. `bUseCustomProjectionMatrix` exists (:104) but a projection matrix cannot make a fisheye.
- Lens distortion: `LensDistortion` plugin is marked Deprecated (Plugins/Compositing/LensDistortion/LensDistortion.uplugin). Replacement is `CameraCalibrationCore` + `LensComponent`, both Beta (Plugins/VirtualProduction/*/*.uplugin). Models found: Spherical (K1 K2 K3 P1 P2, Models/SphericalLensModel.h:24-41), Anamorphic, BrownConrady DU/UD. All are Brown-Conrady style, i.e. small rectilinear distortion. LensComponent applies it as a post process material on a CineCamera (LensComponent.cpp:201-210) and you can set the state by code (`SetDistortionState`, LensComponent.h:193). Not found: a fisheye model there.
- OpenCV: Plugins/Compositing/OpenCVLensDistortion has `cv::fisheye::initUndistortRectifyMap` (Private/OpenCVLensDistortionParameters.cpp:37-40). That makes a CPU undistort map, not a render-time fisheye.
- Cube capture: USceneCaptureComponentCube, `CaptureScene()` BlueprintCallable (Components/SceneCaptureComponentCube.h:71). `r.SceneCapture.CubeSinglePass=1` default renders six faces in one pass (SceneCaptureRendering.cpp:72). Output is a cube render target.
- Panoramic Capture plugin: console variables `SP.*` (SP.CaptureHorizontalFOV, SP.StepCaptureWidth 4096), made for stereo 360 slices, can output SceneDepth (`SP.OutputSceneDepth`) (Plugins/Experimental/PanoramicCapture/.../StereoPanoramaManager.cpp:15-42). Heavier than needed.
- Cheapest 150 deg fisheye: six 90 deg faces (cube) then remap offline. For a real action camera use the Kannala-Brandt model (the OpenCV fisheye one: r = theta + k1 t^3 + ...) in numpy; calibration values come from the camera, not the engine.
- A scripted setting: FOVAngle, TextureTarget size, ShowFlagSettings, PostProcessSettings, CompositeMode. All UPROPERTY on the component.

## 3. Depth

- Enum ESceneCaptureSource (Classes/Engine/EngineTypes.h:534-548): SceneDepth "in R", DeviceDepth "in RGB", also Normal, BaseColor, SceneColorSceneDepth (depth in A).
- Shader (Shaders/Private/SceneCapturePixelShader.usf:47-52):
  - SceneDepth: `OutColor = float4(CalcSceneDepth(UV),0,0,0)`. World units, so cm. It is view-space Z (distance along the optical axis), not radial range. For a pinhole, range = Z * sqrt(1 + x^2 + y^2) with x,y the normalized image-plane coordinates.
  - DeviceDepth: writes `EncodeFloatRGBA(1 - DeviceZ)`, a 4 x 8-bit packing. Not a usable float. Use SceneDepth.
- Render target format list: Classes/Engine/TextureRenderTarget2D.h:20-37 includes RTF_R32f and RGBA16f/32f. Capture pixel shader is forced to 128-bit output on platforms that require it (SceneCaptureRendering.cpp:217, 305).
- Precision: 16-bit half floats give about 8 cm steps near 100 m (2^13 range, 10-bit mantissa; my arithmetic, not source). Use 32-bit.
- Save: `KismetRenderingLibrary.ExportRenderTarget` writes EXR (or .hdr) only for RTF_RGBA16f / RGBA32f, and falls back to PNG for every other format (Private/KismetRenderingLibrary.cpp:266-281). So R32f would lose the data. Use RGBA32f, depth in R. Raw floats in Python: `ReadRenderTargetRawUVArea` (KismetRenderingLibrary.h:198) returns linear colors.
- Far range: nothing stops 120 m. Far plane is the engine default unless `MaxViewDistanceOverride` + `bFiniteFarPlane` are set (SceneCaptureComponent.h:125-156). Sky pixels return a huge depth; mask them.

## 4. Semantic labels

Source of facts below: Classes/Components/PrimitiveComponent.h:716, 843-866, 2100-2108; Renderer/Private/CustomDepthRendering.cpp; Landscape/Classes/LandscapeProxy.h:821-831; ISMPartition/ISMComponentDescriptor.h.

a. Custom depth + stencil
- Stencil is a 0-255 value, so at most 255 classes plus 0 = none (PrimitiveComponent.h:864 "0-255"). Needs project setting `r.CustomDepth=3` ("EnabledWithStencil", Classes/Engine/RendererSettings.h:56-62, 784-786). Value 1 or 2 give no stencil.
- Component level: `bRenderCustomDepth`, `CustomDepthStencilValue`, `CustomDepthStencilWriteMask`. One value per component, not per instance. In PCG every mesh descriptor makes its own ISM component, so one value per mesh class works.
- Instanced static mesh: yes, the descriptor carries `bRenderCustomDepth` (ISMComponentDescriptor.h:180), `CustomDepthStencilValue` (:112), mask (:85) and applies them to the component (Private/ISMPartition/ISMComponentDescriptor.cpp:400-427).
- Nanite: custom depth has a Nanite draw list (CustomDepthRendering.cpp:188-211). Supported.
- Landscape: one `bRenderCustomDepth` + one stencil value for the whole landscape actor (LandscapeProxy.h:821-831). Cannot be per layer. With Nanite landscape active the non-Nanite relevance flag is cleared (LandscapeRender.cpp:2166-2170); how the Nanite landscape path writes custom depth I did not trace.
- Skinned instances: `FSoftSkinnedMeshComponentDescriptor` / `FSkinnedMeshComponentDescriptorBase` (Classes/Animation/AnimBank.h:371, 538) have no CustomDepth or stencil field (searched, none). The component still inherits the properties from UPrimitiveComponent; the descriptor does not copy them. So set them in a second pass after spawn. Whether InstancedSkinnedMeshSceneProxy honors them: proxy desc has the fields (Public/PrimitiveSceneProxyDesc.h:72,107,119); full path not traced.
- Occlusion: the custom depth pass has its own depth buffer (SceneTexturesConfig.h:34,52). A labeled tree behind a hill that is not itself in custom depth will still show a stencil value. Fix: also render the Landscape into custom depth (stencil 1), then the nearest labeled surface wins. Or compare PPI_CustomDepth with SceneDepth in the material. Not tested.
- Reading it: post process material, SceneTexture node `CustomStencil` (Public/MaterialSceneTextureId.h:64-65). Needs a blendable on the capture's PostProcessSettings. Blend location `BL_ReplacingTonemapper` (Classes/Engine/BlendableInterface.h:66) so tonemap does not change the value, TAA off, output stencil as raw float into a RGBA32f target. Not tested.

b. Label pass with replaced materials / view mode
- SCS_BaseColor capture returns the GBuffer base color, no lighting (usf:56-60, "Deferred only" in the enum text). Show flags for capture: `ShowFlagSettings` (SceneCaptureComponent.h:185). With `bRenderInMainRenderer`, lighting and shadows are off and base color is the output (SceneCaptureComponent2D.h:134).
- Per-capture switch for materials: capture `PostProcessSettings.UserFlags` (Engine/Classes/Engine/Scene.h:1310, 2566) feeds the material node `PostVolumeUserFlagTest` (Materials/MaterialExpressionPostVolumeUserFlagTest.h). Capture code copies it for the custom render pass (SceneCaptureRendering.cpp:~1418). So one landscape/tree material can output a label color only when the capture sets a flag.
- A global material override view is the usual route, but I did not find a scene-capture material override property. Not found.
- Label colors through GBuffer are 8-bit per channel; palette must be exact k/255. Untested.

c. Movie render pipeline ObjectId / cryptomatte
- Plugin MoviePipelineMaskRenderPass: Beta, "ObjectId pass (Editor Only)", "some limitations" (MoviePipelineMaskRenderPass.uplugin:6,14). Grouping choices: Material, Actor, Actor with folder hierarchy, Actor Layer (Private/MoviePipelineObjectIdUtils.h:25-46). IDs are per actor/component/material, not per instance and not per landscape paint layer. Output is Cryptomatte-style EXR. Verdict: wrong tool for per-pixel classes, adds MRQ startup. Skip.

d. Landscape paint layers (per pixel)
- Stencil cannot (one value per actor).
- Physical material per layer: `ULandscapeLayerInfoObject::PhysMaterial` (Landscape/Classes/LandscapeLayerInfoObject.h:69). Landscape collision stores a dominant layer per sample (Private/LandscapeCollision.cpp:1163-1196, 871). A trace with `bReturnPhysicalMaterial` (Public/CollisionQueryParams.h:60) gets the dominant layer's class. Good for rangefinder and for sampling points, too slow for every pixel of an image.
- Label material: landscape material outputs dominant-layer color (argmax of layer weights, hard select, not blend) when the capture's UserFlag is set. Works in capture with SCS_BaseColor. Needs a landscape material change; at layer borders a blend would give mixed colors, so argmax is required. Not tested.
- Offline lookup: depth + pose gives the world XY of every ground pixel; classify from the same land-cover raster that fed the paint layers. No engine work, exact to the raster. Cost: Python/numpy per frame.

Recommendation
- Scattered objects (trees, rocks): custom stencil, one value per class on the PCG descriptor.
- Ground classes: v1 raster lookup from depth; v2 landscape material with argmax color under a UserFlag, if the match with paint-layer blends matters.

## 5. Range sensors

- `UWorld::LineTraceSingleByChannel(OutHit, Start, End, Channel, Params, ResponseParam)` (Classes/Engine/World.h:2162). Channels: ECC_Visibility etc. (EngineTypes.h:1109).
- Landscape: has collision from the heightmap (user's fact; the component reads heightfield samples in LandscapeCollision.cpp). Traces hit it.
- Instanced meshes: hit only when the component has query collision enabled and a body (descriptor `BodyInstance` ISMComponentDescriptor.h:88, `bUseDefaultCollision` :227). Foliage or ISM with collision off: no hit. Simple vs complex collision: not looked up here.
- Skinned instances: `GetBodyInstance(BoneName,bGetWelded,Index)` override exists (InstancedSkinnedMeshComponent.h:213); whether bodies are created per instance: not traced.
- Cost per frame: no note in source or docs that I found for trace counts. Not found. Measure it: a 16x1800 lidar is 28,800 traces per sweep.
- GPU alternative: a depth capture converted to ranges (this note section 3) is cheap and common for dense lidar; I did not find a built-in engine lidar (only Plugins/Enterprise/LidarPointCloud, which is a point cloud viewer, not a sensor). That GPU depth lidar is "usual" is general knowledge, not read here.

## 6. What the level build must write

1. Project setting `r.CustomDepth=3` (RendererSettings.h:784). Needs an editor restart; check by reading the cvar.
2. Each PCG mesh entry descriptor (`FPCGSoftISMComponentDescriptor`, Plugins/PCG/Source/PCG/Public/MeshSelectors/PCGISMDescriptor.h:13, base FSoftISMComponentDescriptor ISMComponentDescriptor.h:316): `bRenderCustomDepth=true`, `CustomDepthStencilValue=<class id>`, `CustomDepthStencilWriteMask` default. Entry list is `FPCGMeshSelectorWeightedEntry.Descriptor` (MeshSelectors/PCGMeshSelectorWeighted.h:35-36).
3. Same descriptors: `BodyInstance` collision profile (BlockAll query, or a custom channel) for trunks and rocks.
4. Per-attribute override exists: `StaticMeshComponentPropertyOverrides` maps a point attribute onto a descriptor field, but only with SelectByAttribute mesh selection (PCGStaticMeshSpawner.h:93-95). Fine for stencil from a class attribute.
5. Landscape actor: `bRenderCustomDepth=true`, stencil 1.
6. Each Landscape layer info asset: `PhysMaterial` set (one physical material per class; surface type in project settings).
7. Skinned instances: no descriptor field; after PCG, loop the components and call `set_render_custom_depth` / `set_custom_depth_stencil_value` (PrimitiveComponent.h:2100-2104).
8. Class table: write class id, name and color into the site package manifest so label images decode.

## 7. First version, risks, smallest experiment

Numbers: capture 1280x720 for color, same size depth RGBA32f (14.7 MB per frame); fisheye cube face 1024x1024 x6; stencil 8-bit exact in float.
Risks:
1. Stencil through post process into a float target loses exactness (TAA, tonemapper, AA, 8-bit blend). Could need a different output route.
2. Scene capture in the editor without play (no game ticking, no persistent Lumen state, deferred completion) may return stale or dark frames.
3. Instanced skinned meshes and Nanite landscape may not write custom depth, leaving holes in labels.
Smallest experiment (one run, one Unreal slot, about 5 min after start):
- Small level: landscape stencil 1, 3 cubes as ISM with stencil 5, 6, 7, one occluding hill, r.CustomDepth=3.
- Spawn two scene captures at one pose: SceneDepth to RGBA32f, FinalColorHDR with the stencil post process to RGBA32f. Export EXR.
- Pass: the EXR depth at a cube-center pixel equals the known distance within 1 cm times Z; stencil EXR holds exactly 5, 6, 7 on cube pixels and 1 elsewhere with zero other values; a cube behind the hill reads 1, not 5; reading back two repeated calls gives identical bytes.
- Fail: any stencil value off by non-integers, a hidden cube showing its value, or the depth EXR being a PNG/8-bit.

## Verified by opening
- ESceneCaptureSource list, SceneCapturePixelShader.usf depth outputs, SceneCaptureComponent(2D/Cube) properties and CaptureScene.
- SceneCaptureToolset offscreen render and ReadPixels, PNG output.
- ExportRenderTarget format branch.
- PrimitiveComponent stencil properties, RendererSettings r.CustomDepth meaning, Landscape stencil properties, ISM descriptor fields and their application.
- Lens plugins: LensDistortion deprecated, CameraCalibrationCore and LensComponent Beta, OpenCV fisheye map, CineCameraSceneCapture, PanoramicCapture CVars.
- MoviePipelineMaskRenderPass grouping and "editor only".
- PostProcess UserFlags fields, SceneTexture CustomStencil id.
- Skinned descriptor has no stencil field.

## Not verified
- Anything running: no capture, no export, no trace was executed.
- That CaptureScene works from editor Python without play mode and gives a lit frame.
- That a scene capture fills the custom stencil buffer and a post process can read it in the same capture.
- Cube capture supporting SceneDepth or stencil.
- LensComponent distortion carrying into a scene capture.
- Nanite landscape and instanced skinned mesh custom depth.
- Trace cost numbers; complex versus simple collision for ISM traces.
- Movie render pipeline internals beyond the ObjectId pass.
- Binary assets (materials, descriptor values saved in the project) not readable.
