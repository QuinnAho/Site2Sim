---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# UE 5.9 landscape from files: Python only?

> [!note] Orchestrator review, 2026-11-27
> - Checked against the source by the orchestrator: the Python-callable API (`LandscapeEditorSubsystem.h:36-191`), `CreateLandscape` (`LandscapeEditorSubsystem.cpp:1084-1196`) and the render checks (`LandscapeEditLayers.cpp:7082, 7989`).
> - A 2017-vertex landscape does fit under World Partition: 16 components x 2 sections x 63 quads + 1 = 2017. The 16-per-axis limit is on components, not vertices (`cpp:1124-1133, 1147-1148`). The recipe line that gives 2017 as 32 components is for 1 section per component.
> - The bFlipY advice is a guess. With engine Y pointing south ([[Georeferencing and Frames]]) a north-up image should need no flip. An orientation fixture decides it.
> - [[Agent Iteration and Custom Tools]] recommends the commandlet form instead of `-ExecutePythonScript`. The first Unreal experiment runs both and keeps the one whose saved level holds the terrain.
> - **Run on 2026-11-27 in experiment x3 ([[x3 landscape probe]]): the recipe works on a fixture.** Three corrections to this note. The form to use is the commandlet with `-AllowCommandletRendering`, not `-ExecutePythonScript`, which also works but is slower. The landscape subsystem does exist under `-run=pythonscript`. A north-up image needs no flip. Two additions: after a reload, load every World Partition actor before reading landscape data, and add each target layer before setting its layer info.


Root = D:\UnrealVersions\UE_5.9\Engine. Paths below are relative to it.

ANSWER (3 lines)
1. Pure editor Python is enough. 5.9 has ULandscapeEditorSubsystem (experimental, PythonCallable): CreateLandscape, CreateTargetLayerInfo, SetTargetLayerInfo, ImportHeightmapFromFile, ImportWeightmapFromFile. No C++ module needed.
2. Headless: use (b) UnrealEditor-Cmd.exe <uproject> -ExecutePythonScript=... -unattended, with a REAL GPU (no -nullrhi). -run=pythonscript does not get the subsystem reliably, and -nullrhi/commandlet never runs the edit-layer merge, so the saved landscape would not hold the imported terrain (see step 6).
3. Heights are stored as uint16, 32768 + (h - Z0) * 128 / ScaleZ, so ScaleZ sets the precision. Under World Partition CreateLandscape allows at most 16 components per axis.

RECIPE
1. Pick layout. 1 section/component, 63 quads/section: N components give 63N+1 vertices. Example 32 comps = 2017. Under WP N <= 16 (1009 at 63 quads, 2033 at 127, 4081 at 255).
2. Pick ScaleZ from relief R metres: ScaleZ >= R*100/512 cm, round up, centre Z0 on mid relief. R=100 -> 25 (step 0.195 cm). R=600 -> 120 (step 0.94 cm). R=2000 -> 400 (step 3.1 cm).
3. Python (site build) writes the heightmap as 16-bit grayscale PNG, size exactly N*63+1 square, value = round(32768 + (h_m*100 - Z0_cm) * 128 / ScaleZ), clamped 0..65535. Weight masks: 8-bit grayscale PNG, same size, 0..255. Same flip convention (use bFlipY if north is up in the file).
4. Editor python: new level (LevelEditorSubsystem.new_level(path, is_partitioned_world)), then ls = unreal.get_editor_subsystem(unreal.LandscapeEditorSubsystem).
5. lscape = ls.create_landscape(Location(centre, Z0), Rotator(0,0,0), Vector(Xcm, Ycm, ScaleZ), IntPoint(N,N), 1, 63, material, world_partition_grid_size=2). Material must sample the layer names (LayerSample nodes) so target layers appear.
6. For each name in ls.get_target_layer_names(lscape): info = ls.create_target_layer_info(name, "/Game/Site/LayerInfos"); ls.set_target_layer_info(lscape, name, info); save with unreal.EditorAssetLibrary.save_loaded_asset(info).
7. ls.import_heightmap_from_file(lscape, "Layer", png) then per layer ls.import_weightmap_from_file(lscape, "Layer", name, png). Edit layer "Layer" is created by CreateLandscape.
8. Set lscape.set_editor_property("enable_nanite", True) if wanted. Merge runs on next ticks, and OnPreSave flushes it. Then LevelEditorSubsystem.save_current_level() (and save layer infos).
9. Run: UnrealEditor-Cmd.exe <uproject> -ExecutePythonScript="build.py <args>" -unattended -nosplash (no -nullrhi). Exit code 1 on script failure (EditorPythonExecuter.cpp:138-151).
10. Verify by reading back: get_heightmap_data(lscape, "Layer") (named layer works without render) and compare to the source.

## Step 1. Callable functions (all in one header unless noted)
Editor\LandscapeEditor\Public\LandscapeEditorSubsystem.h. Class is UE_EXPERIMENTAL(6.0) (line 30): may change without deprecation. All are meta=(PythonCallable), not BlueprintCallable. None appear in editor Blueprint.
- :37 GetLandscapes() const -> TArray<ALandscape*>
- :58 CreateLandscape(FVector Location, FRotator Rotation, FVector Scale, FIntPoint ComponentCount, int32 SectionsPerComponent, int32 QuadsPerSection, UMaterialInterface* Material=nullptr, int32 WorldPartitionGridSize=2) -> ALandscape*
- :70 DeleteLandscape(ALandscape*)
- :78 GetLandscapeComponentCount, :82 GetLandscapeResolution -> FIntPoint
- :91 static RetrieveTargetLayerNamesFromMaterial(UMaterialInterface*) -> TArray<FName>
- :95 GetTargetLayerNames, :102 AddTargetLayer(L, Name, LayerInfo=nullptr), :106 RemoveTargetLayer
- :114 GetTargetLayerInfo, :122 SetTargetLayerInfo(L, Name, LayerInfo)
- :130 CreateTargetLayerInfo(FName PaintLayerName, const FString& FolderPath="") -> ULandscapeLayerInfoObject* (named <Name>_LayerInfo, not saved, raises if exists)
- :134 GetTargetLayerInfoDefaultFolder()
- :149 ExportHeightmapToFile(L, EditLayerName, FilePath, bSingleFile=true); :161 ExportWeightmapToFile
- :177 ImportHeightmapFromFile(ALandscape*, FName EditLayerName, const FString& FilePath, bool bResample=false, bool bFlipY=false)
- :191 ImportWeightmapFromFile(ALandscape*, FName EditLayerName, FName PaintLayerName, const FString& FilePath, bool bResample=false, bool bFlipY=false)
- :206 GetHeightmapData -> TArray<double> (cm); :217 SetHeightmapData(L, EditLayer, TArray<double>)
- :227 GetWeightmapData -> TArray<float>; :240 SetWeightmapData(L, EditLayer, Paint, TArray<float>)
- :249 CreateEditLayer, :257 GetEditLayerNames, then rename/delete/move/visible/lock/alpha/active (:272-340).
Other callables (not file import): Runtime\Landscape\Classes\Landscape.h:333 GetLoadedBounds (PythonCallable), :345 SetGrassEnabled, :356 RenderHeightmap, :550 ForceLayersFullUpdate (BlueprintCallable). LandscapeProxy.h:1259 LandscapeExportHeightmapToRenderTarget, :1578 LandscapeImportHeightmapFromRenderTarget, :1585 LandscapeImportWeightmapFromRenderTarget (BlueprintCallable, need a render target). LandscapeLayerInfoObject.h:121-207 getters/setters for blend method, physical material, hardness (PythonCallable).
LandscapePatch plugin and Landmass: not searched. Not needed.
Implementation: Editor\LandscapeEditor\Private\LandscapeEditorSubsystem.cpp (CreateLandscape :1084-1196, ImportHeightmapFromFile :1640, ImportWeightmapFromFile :1657, file load :663-706, write :709-725).

## Step 2. C++ fallback
Not needed. For the record, the subsystem itself does what the New Landscape panel does:
- ALandscape::Import(FGuid, 0, 0, W-1, H-1, SectionsPerComponent, QuadsPerSection, HeightDataPerLayer, TEXT(""), MaterialLayerDataPerLayer, ELandscapeImportAlphamapType::Additive, TArrayView<const FLandscapeLayer>()) at LandscapeEditorSubsystem.cpp:1181. Empty height array = flat at mid height.
- File read: FLandscapeTiledImage::Load<T> and Read<T>(Data, bFlipY) (:670, :695); resample via FLandscapeImportHelper::TransformImportData<T> (:702).
- Write: FHeightmapAccessor<false>::SetData, TAlphamapAccessor<false> inside FScopedSetLandscapeEditingLayer, then RequestLayersContentUpdate(Update_Heightmap_All) (:709-725).
- WP grid: ULandscapeSubsystem::ChangeGridSize(LandscapeInfo, N) (:1194).
If Epic removes the experimental API, a wrapper would be:
 UFUNCTION(CallInEditor) static ALandscape* ImportSite(const FString& PackageDir, ...) in a UBlueprintFunctionLibrary of an Editor module. Not needed now.

## Step 3. Valid sizes
- Formula (cpp:1147-1148): quadsPerComponent = SectionsPerComponent * QuadsPerSection; vertices per axis = ComponentCount * quadsPerComponent + 1.
- Allowed: SectionsPerComponent {1,2}, QuadsPerSection {7,15,31,63,127,255} (Runtime\Landscape\Private\LandscapeConfigHelper.cpp:23-24).
- Component count: 1 .. min(ULandscapeSettings::MaxComponents = 256 (Runtime\Landscape\Public\LandscapeSettings.h:93), 8191 / quadsPerComponent), cpp:347. Max 8191 quads = 8192 vertices per axis (cpp:329). A project setting can restrict resolution (cpp:355-366).
- Sizes 505..8129 for 1 section: 63 quads: 505 (8), 1009 (16), 2017 (32), 4033 (64), 8065 (128). 127 quads: 1017 (8), 2033 (16), 4065 (32), 8129 (64). 255 quads: 2041 (8), 4081 (16), 8161 (32). Header example list "505, 1009, 2017, 4033" (.h:44-45). Any N*Q+1 is valid, these are the usual ones.
- World Partition (cpp:1124-1140): if IsGridBased, ComponentCount per axis must be <= ULandscapeEditorObject::WorldPartitionRegionSize, default 16 (LandscapeEditorObject.h:660, clamp 4..64 in UI). Larger needs "landscape regions", not supported by this API. WorldPartitionGridSize = components per streaming proxy per axis, 1..16, default 2 (:657). One ALandscape plus streaming proxies, all made by this one call. So under WP the biggest single call is 16 comps: 1009 (63q), 2033 (127q), 4081 (255q), 8161 (255q x 2 sections, 16 comps = 510 q each).
- Not verified: whether raising WorldPartitionRegionSize on the editor-object CDO from Python is honoured.

## Step 4. Height encoding
Runtime\Landscape\Public\LandscapeDataAccess.h:13-14, 26-38:
- LANDSCAPE_ZSCALE = 1/128; MidValue 32768; MaxValue 65535.
- GetLocalHeight(u16) = (u16 - 32768) / 128 (local units, cm before actor scale).
- GetTexHeight(h) = round(clamp(h*128 + 32768, 0, 65535)).
- World height = ActorZ + local * ScaleZ. Header doc (Subsystem.h:138): stored = 32768 + (Height - Location.Z) * 128 / Scale.Z. Range: Location.Z +/- 256 * ScaleZ cm (.h:49). Clamped outside.
- Metres to uint16: u = round(32768 + (h_m*100 - Z0_cm) * 128 / ScaleZ). Step = ScaleZ/128 cm.
- ScaleZ >= R_m*100/512, with Z0 at mid relief.
  - R=100 m: min 19.5; use 25 -> range +/-64 m, step 0.195 cm. (Default 100 also works: step 0.78 cm, range +/-256 m.)
  - R=600 m: min 117.2; use 120 -> +/-307 m, step 0.94 cm.
  - R=2000 m: min 390.6; use 400 -> +/-1024 m, step 3.1 cm.
- Numbers computed by me from the formula, not run in the engine.

## Step 5. Weight layers
- File: 8-bit .png, .r8 or .raw (0..255), size = loaded resolution unless bResample (Subsystem.h:180-191). 8-bit-heightmap or colour PNG imports with a warning (cpp:679-683). Non-square .r8/.r16 carry no size and cannot be imported (.h:166-167). Use PNG.
- Layer names: CreateLandscape makes one target layer per material layer (cpp:1150-1158, 1189-1192), without layer info. Names come from the material's LayerSample/blend nodes (RetrieveTargetLayerNamesFromMaterial).
- Layer info: CreateTargetLayerInfo(name, folder) -> asset <name>_LayerInfo, unsaved (.h:125-130). Then SetTargetLayerInfo(L, name, info) (.h:119-122). Must have layer name == paint layer name, and be unique in the landscape. Import raises if no layer info (.h:183). Save assets with EditorAssetLibrary.
- Edit layers: required in 5.9. CreateLandscape makes edit layer "Layer" (.h:40). Non-edit-layer landscapes were removed in 5.7 (LandscapeDataAccess.h:16 deprecation text). Import writes to a named edit layer; heights on the bottom layer are the terrain.
- Blending: layer weights are stored as given per edit layer; blending (layer info blend method) is applied only in the merged result (.h:229-232). Masks that overlap are not normalised on import.

## Step 6. Headless
PythonScriptCommandlet (Plugins\Experimental\PythonScriptPlugin\Source\PythonScriptPlugin\Private\PythonScriptCommandlet.cpp:15-78): parses -Script=, ForceEnablePythonAtRuntime, RunStartupScripts, ExecPythonCommandEx with Unattended flag, returns 0/-1. Run as -run=pythonscript -script=....
-ExecutePythonScript (Private\EditorUtilities\EditorPythonExecuter.cpp:186-278): refuses commandlets ("Use -run=PythonScript instead", :237-240). Registers a ticker; once GWorld, GEngine, GEditor exist and the asset registry has finished loading (:86-97) it runs the script as "PY ...", then quits the editor (:158-161). Script failure exits code 1 (UE59_COMPAT block :138-151). Lines marked UE59_COMPAT are in this tree; they are 5.9-specific.

| | (a) -run=pythonscript | (b) Cmd -ExecutePythonScript | (c) UnrealEditor.exe -unattended -RenderOffscreen |
|---|---|---|---|
| Editor subsystems | Partly. PyEditor.cpp:306-314 says an editor subsystem whose module loads late has no instance "typical under -run=pythonscript" and recommends (b) with -unattended -nullrhi. LandscapeEditor is such a module (not confirmed it is late). | Yes, full editor starts first (same PyEditor.cpp message) | Yes, same path as (b) |
| Editor world | GEditor exists in a commandlet, but CreateLandscape needs GEditor->GetEditorWorldContext().World() (cpp:112-119). No map loaded by default; you would load one | Yes, the project's startup map loads (editor world) | Yes |
| Save WP map | Not verified | Should work: LevelEditorSubsystem::SaveCurrentLevel (LevelEditorSubsystem.h:217). Not run | Same as (b) |
| Edit-layer merge | Never. CanUpdateLayersContent() needs FApp::CanEverRender() (LandscapeEditLayers.cpp:7076-7083) and commandlet = no render. Merged-read raises (cpp:464-469) | Only if not -nullrhi | Yes, real RHI |
| Use it? | No | YES, without -nullrhi | Works if a GPU is present. -RenderOffscreen is in source only as a switch appended in Core\Private\Misc\AgentMode.cpp:183. Not read further |

Render checks found (Runtime\Landscape\Private): LandscapeEditLayers.cpp:1774 (readback copy skipped), :1861 (PrepareTextureResources returns false), :7082 (CanUpdateLayersContent), :7989 (IsUpToDate returns true without render, so a wait loop passes falsely), Landscape.cpp:3889 (RenderMergedTexture refuses). On save, OnPreSave -> FlushLayerContentThisFrame -> ForceUpdateLayersContent only if CanUpdateLayersContent (LandscapeEditLayers.cpp:7615-7632). So under -nullrhi the save would skip the merge. Whether the saved composite textures then stay flat, I did not prove, but it is the risk. Named-layer reads/writes work without render (Subsystem.cpp:458-473).
Practical plan: (b), real GPU, no -nullrhi. Do not rely on IsUpToDate() under -nullrhi.
Windows: UnrealEditor-Cmd.exe is the console build of the same editor.

## Step 7. Collision and Nanite
- Collision: ULandscapeComponent::UpdateCollisionHeightData (LandscapeEdit.cpp:1517) fills the heightfield collision from the component heightmap, using CollisionMipLevel / SimpleCollisionMipLevel (LandscapeProxy.h:847-851). Collision components exist from Import. After file import the heights go through the edit-layer merge, which updates collision. I did not trace that call path to the line. Check by reading get_heightmap_data and a line trace after save.
- Nanite: ALandscapeProxy::bEnableNanite, UPROPERTY(EditAnywhere), not Blueprint-writable (LandscapeProxy.h:490-491). Set from Python with set_editor_property("enable_nanite", True). In editor, PostEditChangeProperty calls InvalidateOrUpdateNaniteRepresentation + UpdateRenderingMethod (LandscapeEdit.cpp:6782-6790); Python set_editor_property fires that, not checked in the Python plugin. Streaming proxies inherit ("LandscapeInherited"). Nanite meshes are built on map save or explicit build (LandscapeSubsystem.h:203-204), or via UE::Landscape::BuildNanite(EBuildFlags) (LandscapeSubsystem.h:42), a C++ free function, not Python-callable. Extra: NaniteLODIndex, NaniteSkirt, etc. (LandscapeProxy.h:498-512). NaniteComponentMaxSide 8 (:1089).

## Verified by opening
- LandscapeEditorSubsystem.h (all) and .cpp lines 108-130, 320-473, 655-725, 1085-1230, 1636-1675
- PythonScriptCommandlet.cpp (all), EditorPythonExecuter.cpp 20-296, PyEditor.cpp 285-329
- LandscapeDataAccess.h 10-40, LandscapeEditLayers.cpp 1765-1875, 7076-7085, 7612-7660, 7987-8002; Landscape.cpp 3880-3900
- LandscapeSubsystem.h 30-50, 138-150; LandscapeProxy.h grep hits (Nanite, collision), LandscapeConfigHelper.cpp:23-24, LandscapeSettings.h:93, LandscapeEditorObject.h:657-660

## Not verified
- Nothing was run (no editor start, per brief). Every behavior is from reading source.
- That the saved merged textures and collision are wrong/flat when saved under -nullrhi (only that the merge is skipped).
- That -RenderOffscreen works with the editor on this PC, and that LandscapeEditor's subsystem exists under -run=pythonscript.
- Saving a World Partition map headless (SaveCurrentLevel, one-file-per-actor proxies).
- Python-side PostEditChange firing for bEnableNanite; Nanite build on save in headless.
- Collision update call path after merge; PNG row order vs bFlipY on a real file; LandscapePatch and Landmass (not read).
- The API is marked experimental for 6.0, so a later engine may change it.
