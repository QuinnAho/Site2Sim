---
updated: 2026-11-27
type: research
source: a research agent (sonnet, medium effort) on 2026-11-27, from the UE 5.9.0 source on disk and the web. Nothing was run
---
# UE 5.9.0 MCP toolsets, and what belongs in a verification loop

> [!note] Orchestrator review, 2026-11-27
> - Checked against this project's own editor log (2026-11-27): the server started by itself on port 8000 and 83 toolsets were discoverable, with nothing added to the `.uproject`. `Engine/Config/BaseEditorPerProjectUserSettings.ini:1025` sets `bAutoStartServer=True`, and AllToolsets is on by default. So "off by default" in section 4 is the C++ default, not what this install does in the editor. A headless run still needs the explicit flag.


Source read on disk only, nothing run. R = D:\UnrealVersions\UE_5.9\Engine\Plugins\Experimental
MCP = R\ModelContextProtocol\Source\ModelContextProtocol    TS = R\Toolsets
Line numbers are the UFUNCTION line or the signature just under it (off by one at most).
Tool names are the C++ function names from the source. Python tools use the Python function name.
How a tool is marked: C++ `UFUNCTION(meta=(AICallable ...))` (editor only) or `AIRuntimeCallable` (also safe in cooked builds, ToolsetDefinition.h:20,70).
Headless column is from reading source, not from running: H = no UI or renderer dependency seen, R = needs a rendering host, I = needs an open interactive editor or viewport, ? = not determinable.

## 1. Recommendation, 3 tiers

Core (always on)
- ModelContextProtocol + ToolsetRegistry (the server and the registry)
- EditorToolset: level and actor state, properties, PIE start/stop, assets, validation, camera, TraceWorld. Also holds `execute_python` with `call_tool`.
- ConsoleToolset: RunConsoleCommand, CVars, GetLogEntries (the output log).
- SceneCaptureToolset: fixed-pose offscreen frames and PIE game-viewport frames. Pulls in MediaToolset, which pulls in FileSystemToolset.
- PerfToolset: GetFrameTimings, frame tree, GPU profile, CSV reduce.
- AutomationTestToolset: discover, run by filter, results.
- ConfigSettingsToolset: read/set Developer Settings sections.

Useful (on per lane)
- NavMeshToolset: read-only navmesh queries, if the level has nav.
- PCGToolset: only for lanes that use PCG graphs.
- InputToolset: inject input into PIE (not opened, see section 5).
- CheatsToolset: only in PIE, only if the game has cheats.
- LiveCodingToolset: C++ compile loop.
- PluginToolset: ListEnabledPlugins / IsEnabled as a preflight. It also has write tools, so block them (section 7).
- GeometryToolset: only if procedural meshes are authored through MCP.
- KnowledgeBaseToolset, MediaToolset (read image/video files), SlateInspectorToolset: maybe.

Skip: PhysicsToolsets (Physics Asset editing only, no traces), MovieRenderPipelineToolset (no tools, skills text only), and the 30 asset-authoring or other-domain toolsets in section 6.

Add a deny list: put write tools you do not want a loop to call into ToolsetRegistrySettings BlockedNames (section 7), for example ExitEditor.

## 2. Verification map

| Check | Shipped tool | Notes |
|---|---|---|
| Run automation tests by filter, get results | AutomationTestToolset.DiscoverTests (:177), RunTestsByFilter (:209), GetTestResults (:214), GetTestStatus (:219) | Filter syntax `StartsWith:`, `^`, `$`, `Group:`, joined by `+`. Result has Passed, Failed, Skipped, Duration, Errors, Warnings per test. DiscoverTests takes seconds and has a 60 s timeout (AutomationTestToolset.h:~239). Needs the Session Frontend backend, not tried headless. |
| Frame from a given camera pose | SceneCaptureToolset.Capture (SceneCaptureToolset.h:454) with ListWorlds + Camera{Location, Rotation, FOV} + Mode + Options{Width, Height} | Offscreen render, fixed pose, no viewport needed. Errors if no renderer (SceneCaptureToolset.cpp:1348). Not a game-frame timing. Modes in GModeTable (cpp:347): Lit, Unlit, BaseColor, Normal, SceneDepth, Wireframe, etc. |
| Same pose, editor viewport | EditorAppToolset.SetCameraTransform (:296) + CaptureEditorImage (:228), or SceneCaptureToolset.CaptureEditorViewport (:576, takes CaptureTransform) | Needs a visible interactive level viewport (header comment at :558). |
| Game viewport in play | SceneCaptureToolset.CaptureGameViewport (:479) | Slate-drawn PNG of Game/PIE, MaxResolution default 1024. Errors if no readable game framebuffer. |
| Frame timings | PerfToolset StatsToolset.GetFrameTimings (StatsToolset.h:87), GetFrameTree (:100), GetStatCounters (:119); GpuProfilerToolset.TriggerGPUProfile (:48) | One sample of last frame, no smoothing. No "average N frames" tool: write it. |
| Timings from a recorded run | CsvProfilerToolset GetCsvInfo/ReduceStat/ReadStatValues/ListEvents/TopStats (:230-:307) | Reads an existing .csv path. Starting a capture is not a tool: use RunConsoleCommand (command name not checked). |
| Run a console command | ConsoleToolset.RunConsoleCommand (ConsoleToolset.h:64) | Returns the log CATEGORIES seen, not the output text. Read the text with GetLogEntries. Refuses any command containing the word `py` or `exec` (ConsoleToolset.cpp:263,269). |
| Read / set a console variable | ConsoleToolset GetCVarValue (:45), SetCVarValue (:54), SearchCVars (:28) | CVar changes are not saved to ini. |
| Read / set a config value | ConfigSettingsToolset GetSectionPropertyValues (:111), SetSectionProperties (:132), SaveSection (:146) | Only Developer Settings sections (container, category, section). Writes the Default*.ini. Arbitrary `[Section] Key` ini read: not found. |
| Line trace | EditorToolset LevelToolset.TraceWorld (LevelToolset.h:342) | One line trace, returns distance only (TOptional<float>), no hit actor, no normal. |
| Overlap / bounds query | LevelToolset.FindActors (:148) with Filter.Bounds and CollisionChannels | Native overlap on a world-space box. |
| Sphere/capsule sweep, multi-hit, hit normal | none | Write it (or `execute_python` with unreal.SystemLibrary). PhysicsToolsets is asset editing only. |
| Navmesh checks | NavMeshToolset ProjectPointToNavMesh, FindPath, RaycastNavMesh, GetNavMeshBuildStatus | Section 3 NavMesh. |
| Read actor and level state | LevelToolset.FindActors (:148), GetCurrentLevel (:132); ActorToolset GetActorTransform (:83), GetActorBounds (:179), GetComponents (:188), GetCanonicalActorState (:234); ObjectToolset ListProperties (:59), GetProperties (:87) | Canonical state string is good for diffing. |
| Asset validation | AssetToolset.ValidateAssets (:223), Exists (:168), GetReferencers (:332) | |
| Read the output log | ConsoleToolset LogsToolset.GetLogEntries (LogsToolset.h:35) | Args LogCategory, Pattern (regex), MaxEntries 1000 from the end, LogFilePath. Reads the session log file. Also SetVerbosity (:69). |
| Start / stop PIE | EditorAppToolset.StartPIE (:508), StopPIE (:515), IsPIERunning (:522) | StartPIE has a 30 s timeout and 2 s warmup default (EditorAppToolset.h:~500). Options: bSimulate, PlayMode, StartTransform. |
| Run a script, chain tools | EditorToolset python `execute_python` (python_scripting.py:636) | In-process, game thread, `call_tool` and `await` available. Rejects time.sleep, requests, subprocess.run. |
| Wait N frames / settle | none | Write it as a script using `await asyncio.sleep`. |
| Image diff against a golden frame | none | Write it outside the editor (PNG compare in the client). |
| Get image onto disk | setting only | Images come back inline as base64. `bDumpMediaToDisk` writes them to Saved/ModelContextProtocol (ModelContextProtocolSettings.h:~91). |
| Georeference / geo-coordinate checks | none | Project-specific, write it. |
| Save level | not found as a tool in LevelToolset (AssetToolset.SaveAsset :308 takes an asset path) | Not checked whether it saves a level package. |

## 3. Toolsets from step 1

### EditorToolset (TS\EditorToolset)
About 290 C++ tools in 20 classes plus Python tools. Path TS\EditorToolset\Source\EditorToolset\Private\ (all editor-only, AICallable). Headless: mostly H (asset/object work). The viewport, camera, selection, notification and capture-image tools are I.
Key tools (header:line):
- ActorToolset.h: GetLabel :32, SetLabel :41, GetTags :49, HasTag :58, AddTag :66, GetActorTransform :83, SetActorTransform :96, GetComponentTransform :108, LookAt :133, GetActorBounds :179, GetComponents :188, AddComponent :198, Diff :219, GetCanonicalActorState :234.
- LevelToolset.h: LoadLevel :116, CreateLevel :125, GetCurrentLevel :132, GetCollisionChannels :139, FindActors :148 (Filter: Root, Name, ActorType, Tag, Bounds, CollisionChannels, DataLayer), LoadActors :156, AddToSceneFromClass :182, AddToSceneFromAsset :201, RemoveFromScene :247, GetFolders :261, SetActorFolder :285, IsActorHidden :293, SetActorHidden :305, TraceWorld :342, MergeActors :353, level instance tools :366-:421, GetActorAssetPath :430, Diff :440, SaveActor :447, data layer tools :461-:493.
- ObjectToolset.h: SearchSubclasses :28, GetClass :37, ListProperties :59, GetPropertySchema :76, GetProperties :87, SetProperties :104, ResetProperties :114.
- AssetToolset.h: CreateFolder :151, ListFolders :160, Exists :168, Duplicate :177, Move :186, Delete :193, FindAssets :215 (async), ValidateAssets :223, GetAssetTags :231, GetAssetClass :239, LoadAsset :301, SaveAsset :308, IsDirty :316, ReloadAsset :324, GetReferencers :332, GetDependencies :340, GetAssetContentRoots :354.
- EditorAppToolset.h (42 tools): ShowNotification :195, CaptureAssetImage :206, GetAssetThumbnails :219, CaptureEditorImage :228, GetSelectedActors :235, SelectActors :264, GetCameraTransform :287, SetCameraTransform :296 (TOptional Translation, Rotation), FocusOnActors :304, GetVisibleActors :326, WorldPosToScreenCoords :334, ScreenCoordsToWorld :343, SetViewportViewMode :351, ListShowFlags :358, GetShowFlag :367, SetShowFlag :376, content browser :383-:472, editor modes :480-:496, StartPIE :508, StopPIE :515, IsPIERunning :522, ExitEditor :531. StartPIE/StopPIE/IsPIERunning are hidden for restricted hosts (EditorAppToolset.cpp:2119).
- UndoHistoryToolset.h: GetRecentTransactions :159, SearchTransactions :173, GetTransactionDetails :194.
- Asset-type groups, not loop material: MaterialToolset.h (25), MaterialInstanceToolset.h (14), StaticMeshToolset.h (22: GetTriangleCount :73, GetBounds :90, GenerateLods :166, IsNaniteMesh :272 ...), SkeletalMeshToolset.h (22), TextureToolset.h (ImportFile :38, GetSize :48, ReadTexture :56, ExportPng :64), DataTableToolset.h (11), CurveTableToolset.h (10), CurveAtlasToolset.h (13), DataAssetToolset.h (2), StringTableToolset.h (9), SoundWaveToolset.h (2), UserDefinedEnumToolset.h (8), UserDefinedStructToolset.h (14), PrimitiveToolset.h (AddCube :33, AddSphere :45, AddCylinder :58, AddCone :72).
Python tools (TS\EditorToolset\Content\Python\editor_toolset\toolsets):
- python_scripting.py: `read_me` :618, `execute_python(script)` :636, `search_symbols` :659, `get_symbol(name)` :741. Runs on the game thread inside one undo transaction if fully synchronous.
- blueprint.py: get_graph_dsl_docs :130, write_graph_dsl :144, read_graph_dsl :236, diff :273. blueprint_diff.py: diff_blueprint_html :221, diff_blueprint_revisions_html :242, diff_changelist_blueprints_html :265 (calls p4, 120 s limit at :16).
- skills folder (analyze_widget_navigation, blueprint_basics, default_outdoor_lighting, placing_actors, ...) is guidance text, not tools.
Plugin deps: ToolsetRegistry, DataValidation, BlueprintMaterialTextureNodes, Interchange, InterchangeEditor (EditorToolset.uplugin:26-). Python needs the Python plugin; not listed as a dependency, not checked.

### AutomationTestToolset (TS\AutomationTestToolset\Source\AutomationTestToolset\Public\AutomationTestToolset.h)
| Tool | Does | Args | Headless |
|---|---|---|---|
| DiscoverTests :177 | Start worker discovery and load test list. Call once first. | bForceRediscover=false | ? needs Session Services, 60 s limit |
| ListTests :184 | List test paths | NameFilter, TagFilter, Limit=200 | ? |
| RunTests :191 | Run named tests, async until done | TestNames[] | ? |
| RunTestsByFilter :209 | Run by filter expression, async | FilterExpression | ? |
| GetTestResults :214 | Results of current/last run | none | ? |
| GetTestStatus :219 | State Ready/Running/Disabled, counts | none | ? |
| StopTests :225 | Abort | none | ? |
Hidden when the host is "restricted" (cpp:735). Nothing in the source mentions -unattended. It is an EditorSubsystem, so it needs an editor, not a plain commandlet.

### SceneCaptureToolset (TS\SceneCaptureToolset\Source\SceneCaptureToolset\Internal\SceneCaptureToolset.h)
Runtime tools (AIRuntimeCallable): Capture :454 (World, Camera, Mode, Options), CaptureGameViewport :479 (World?, MaxResolution=1024), ListModes :489 (bIncludeUnavailable), DescribeMode :497 (Mode), ListWorlds :504, ListViews :516 (World; actor and player cameras, ready to pass to Capture), StartViewportRecording :527, StopViewportRecording :535 (RecordingId), RecordViewport :545 (Options, DurationSeconds; MP4), ListViewportRecordings :549.
Editor-only (AICallable): ListEditorViewports :558, CaptureEditorViewport :576 (CaptureTransform?, Annotations?, bShowUI=false, ViewportId?), GetActiveEditorView :591 (needs interactive editor), CaptureActiveEditorView :602 (Mode, Options).
Structs: FSceneCaptureCamera {Location, Rotation, ProjectionMode, FOV=90, OrthoWidth, near/ortho clip} :151. FSceneCaptureOptions {Width=1024, Height=1024, ScreenPercentage=1, VisualizationSubMode} :303. Resolution cap is CVar `r.SceneCaptureToolset.MaxResolution` (cpp:139).
Headless: R. Needs `FApp::CanEverRender()` (cpp:1348, :1551), so it fails under -nullrhi. VisualizeColorGrading refuses unattended sessions (cpp:581). Recording is a viewport the user sees, I.
Deps: ToolsetRegistry, MediaToolset.

### PerfToolset (TS\PerfToolset\Source\PerfToolset\Private)
All AIRuntimeCallable, Read.
- StatsToolset.h: GetFrameTimings :87 (FrameMs, GameThreadMs, RenderThreadMs, RhiThreadMs, GpuMs), GetFrameTree :100 (MinInclusiveMs=0.05, MaxDepth=32, PathFilter), ListStatGroups :107, GetStatCounters :119 (GroupName, bIncludeZero).
- GpuProfilerToolset.h: TriggerGPUProfile :48 (MinInclusiveMs=0.05). 2-3 frame latency, empty if GPU profiling is not compiled in.
- CsvProfilerToolset.h: GetCsvInfo :230 (Path, StatNameFilter, bIncludeAllMetadata, GroupDepth), ReduceStat :248 (Path, StatNames, FrameStart, FrameEnd; avg, min, max, P50/90/95/99), ReadStatValues :265 (Path, StatName, FrameStart, Count), ListEvents :283, TopStats :307 (Count, ranking, StatNameFilter).
Headless: GetFrameTimings H but GPU numbers need a renderer; CSV tools H (file reads).

### ConsoleToolset (TS\ConsoleToolset\Source\ConsoleToolset\Private)
All AIRuntimeCallable. Hidden for restricted hosts (ConsoleToolset.cpp:339).
- ConsoleToolset.h: SearchCVars :28 (Name; JSON), SearchConsoleCommands :36 (Name), GetCVarValue :45, SetCVarValue :54 (Name, Value), RunConsoleCommand :64 (Command).
- LogsToolset.h: GetLogEntries :35, GetLogCategories :47 (Filter, LogFilePath), GetVerbosity :58, SetVerbosity :69 (LogCategory, Verbosity).
RunConsoleCommand uses the editor "Cmd" executor, else GEngine->Exec in the play world (cpp:277-283). Disabled in cooked shipping non-editor builds (cpp:249). Headless: H.

### ConfigSettingsToolset (TS\ConfigSettingsToolset\Source\ConfigSettingsToolset\Private\ConfigSettingsToolset.h)
ListContainers :56, ListCategories :64 (ContainerName), ListSections :73 (+CategoryName), SearchSettings :83 (Query), GetSectionSchema :97, GetSectionPropertyValues :111 (Container, Category, Section, PropertyNames[]), SetSectionProperties :132 (+PropertiesJson, all-or-nothing, saves), SaveSection :146, ResetSectionToDefaults :160, ListAvailablePlatforms :173, GetSupportedPlatforms :180, SetSupportedPlatforms :189. Editor only. Headless: H. Writes Default*.ini on set.

### FileSystemToolset (TS\FileSystemToolset\Source\FileSystemToolset\Public\FileSystemToolset.h)
ResolvePath :161, ReadTextFile :177 (Path, FirstLine, MaximumLines<=1000), ListDirectory :189, WriteTextFile :201 (Path, Contents, bOverwrite), EditTextByAnchor :216, EditTextByLineRange :231, DownloadUrl :244 (HTTPS), DeleteFile :254, CreateDirectory :263. Native paths are unrestricted (FileSystemToolsetPaths.h doc). Editor only. Headless: H. The loop's own client can read files directly, so it is only needed because MediaToolset depends on it.

### PhysicsToolsets (TS\PhysicsToolsets\Source\PhysicsToolsets\Private\PhysicsToolsets\PhysicsAssetToolset.h)
Physics Asset editing only: CreateFromMesh :158, GetBodyNames :166, GetBodyShapes :175, SetSphere :188, SetCapsule :206, SetBox :224, RemoveShape :236, AddBody :249, RemoveBody :258, GetBodyPhysicsMode :270, SetBodyPhysicsMode :280, GetBodyMassScale :289, SetBodyMassScale :298, GetConstraints :311, AddConstraint :320, SetConstraintLimits :329, RemoveConstraint :338. No line traces or queries. Skip.

### NavMeshToolset (TS\NavMeshToolset\Source\NavMeshToolset\Private\NavMeshToolset.h)
21 read-only AIRuntimeCallable tools (UFUNCTION lines): ListWorlds :38, GetNavigationSystemInfo :48, ListSupportedAgents :56, ListNavData :65, DescribeNavMesh :76, GetNavMeshBuildStatus :88, ListNavBoundsVolumes :101, ListNavModifiers :114, QueryNavOctree :126 (Center, Radius), ListNavAreas :135, ListNavInvokers :144, ListNavLinks :162, ProjectPointToNavMesh :183 (Point, extents), DescribePolyAtLocation :194, FindDistanceToWall :207, FindPath :230 (Start, End, AreaCostOverrides, ExcludedAreaClasses, bAllowPartialPath), RaycastNavMesh :242 (Start, End), GetReachableArea :257 (Origin, MaxCost), GetTileInfo :272, ListNavAgentActors :288, GetActorNavInfo :299. Headless: H (editor world navmesh must be built). A NoRecast source file exists (NavMeshToolsetNoRecast.cpp).

### GeometryToolset (TS\GeometryToolset\Content\Python\geometry_toolset\geometry_ops.py)
Python, all WRITE: append_box :16, append_cylinder :39, append_sphere :62, append_cone :83, append_torus :111, append_disc :137. Plugin description also mentions spawning DynamicMesh actors (not found as a tool in this file). Depends on GeometryScripting. Headless: H likely. Not a verification tool.

### PCGToolset (TS\PCGToolset\Source\PCGToolset\Public\PCGToolset.h and PCGSpatialToolset.h)
33 tools. Graph: CreateGraph :30, GetGraphStructure :41, SetGraphParams :51, RemoveGraphParams :61, GetGraphSchema :70, Get/SetGraphDescription :79/:89. Instances: ListGraphInstances :98, SpawnGraphInstance :112 (Graph, Name, Transform, JsonParams), ExecuteGraphInstance :123 (async), WaitForGraphInstance :131, Get/Set/ResetGraphInstanceParams :140/:150/:160. Nodes: ListNativeNodes :169, ListAvailableSubgraphs :178, GetNativeNodeSchema :188, AddNode :204, AddSubgraphNode :228, UpdateNode :247, SetNodeComment :257, GetNodeInfo :266, RepositionNode :277, RemoveNode :287, ConnectNodePins :299, DisconnectNodePins :312. Debug: GetExecutionSources :319, GetNodeDataView :340 (inspect data at a node). Comment boxes :362/:376/:391. DrawSpline :402. PCGSpatialToolset.h:25 RunPCGInstantGraph (Graph, Params). Editor only. Headless: H likely (graph execution may need a loaded world). Useful for a PCG lane: ExecuteGraphInstance then GetNodeDataView to check output counts.

### PluginToolset (TS\PluginToolset\Source\PluginToolset\Private\PluginToolset.h)
Read: ListEnabledPlugins :190, ListDiscoveredPlugins :197, GetPluginInfo :206, IsEnabled :214, GetPluginDependencies :222, GetPluginDependents :230, GetPluginForAsset :239, GetPluginTemplateDescriptions :248, IsPluginCreationAllowed :257, IsPluginModificationAllowed :312, GetPluginDescriptor :333, GetDisallowedPlugins :386, GetAdditionalPluginDirectories :413. Write: ValidateNewPluginNameAndLocation :271, CreatePlugin :296, SetPluginEnabled :323, UpdatePluginDescriptor :343, Add/Update/RemovePluginDependency :356/:369/:378, Add/RemoveDisallowedPlugin :396/:404, Add/RemoveAdditionalPluginDirectory :421/:429. Headless: H. Depends on PluginUtils.

### LiveCodingToolset (TS\LiveCodingToolset\Source\LiveCodingToolset\Public\LiveCodingToolset.h)
CompileLiveCoding :45 (async, returns string), IsLiveCodingReady :49, EnableLiveCoding :53. Windows editor with Live Coding. Headless: ? (needs the Live Coding console running).

### CheatsToolset (TS\CheatsToolset\Source\CheatsToolset\Public\CheatsToolset.h; tools in Private\CheatsToolsetDefinition.h)
ListCheats :52 (NameFilter), CallCheat :61 (CheatName, Args as one space-separated string). Runs on the local player's CheatManager, so only with a player (PIE). Hidden for restricted hosts and the VKCreateUGC role (cpp:340). Headless: ? needs PIE.

### MovieRenderPipelineToolset
No tools. Content\Python\movie_render_pipeline_toolset\skills has two agent skills (MovieRenderGraphSkill movie_render_graph.py:312, MovieRenderQueueSkill movie_render_queue.py:278): guidance for writing Python against MRQ/MRG. No Source folder. Skip.

### KnowledgeBaseToolset (TS\KnowledgeBaseToolset\Source\KnowledgeBaseToolset\Public\KnowledgeBaseTools.h)
ListKnowledgeBases :127, ListKnowledgeBaseTags :139, QueryKnowledgeBase :155, GetKnowledgeEntry :170 (Alias, EntryId), WriteKnowledge :189, CreateMarkdownKnowledgeBase :209. A searchable note store, not a check. Depends on the KnowledgeBase plugin. Headless: H likely.

## 4. The server

- It is plugin ModelContextProtocol (EnabledByDefault true, Experimental, NoRedist), modules ModelContextProtocol, ModelContextProtocolEngine, ModelContextProtocolEditor plus test modules. Depends on ToolsetRegistry.
- Start: off by default. `bAutoStartServer=false` (ModelContextProtocolSettings.h:~66). On with `-ModelContextProtocolStartServer` (old name `-StartModelContextProtocolServer`, deprecated) (ModelContextProtocolSettings.cpp:35-45), or bAutoStartServer=True, or console `ModelContextProtocol.StartServer [port]`, `ModelContextProtocol.StopServer`, `ModelContextProtocol.RefreshTools` (ModelContextProtocolModule.cpp:25-). Commandlets (`-run=`) skip config auto-start and need the flag (Settings.cpp:49-58). Started after PostEngineInit (Module.cpp:269-285).
- Port: `-ModelContextProtocolPort=N` (1-65535) beats config (Settings.cpp:21). Config key `ServerPortNumber`, default 8000 (ModelContextProtocol.h:20, Settings.h:62). Path key `ServerUrlPath`, default `/mcp` (ModelContextProtocol.h:21). Settings class `UModelContextProtocolSettings`, config=EditorPerProjectUserSettings, so the section is `[/Script/ModelContextProtocol.ModelContextProtocolSettings]` in the per-user editor ini (section name inferred from the class, not checked in a real ini). Port-bind failure logs an error and hints at the flag (Server.cpp:542).
- Bind: loopback. The HTTP server default BindAddress is "localhost" (Engine\Source\Runtime\Online\HTTPServer\Private\HttpServerConfig.h:13), overridable by `DefaultBindAddress` in Engine ini (HttpServerConfig.cpp:73).
- Auth: none found. grep for Authorization, bearer and oauth in the plugin source found nothing. Protection is an Origin allow-list: localhost, 127.0.0.1, [::1] plus `AdditionalAllowedOrigins` (Server.cpp:105-205; Settings.h:~70). Requests with no Origin header (a CLI client) pass.
- Tool mode: `bEnableToolSearch` default true (ModelContextProtocol.h:57). tools/list then shows only `list_toolsets`, `describe_toolsets`, `describe_tools`, `call_tool` (Settings.h:~82; ModelContextProtocolToolSearch.cpp:100,228,233). If false, every tool is registered as a native MCP tool.
- Threading and modals: tool code runs on the game thread (Server.cpp:1424-1433). While a modal dialog or slow task is up, tools/call is refused with a tool error "Not run: the Unreal Editor is showing a modal dialog ... This call made no changes" (Server.cpp:364-375), and other methods get JSON-RPC error data reason `modalDialogOpen` or `slowTaskInProgress` (:205-221). So in 5.9.0 it is not silent, but a client that ignores isError would miss it. tools/list, ping, initialize still answer (:107-112). A modal pump (ModelContextProtocolEditor\Private\ModelContextProtocolModalDialogPump.cpp) keeps the HTTP listener ticking during modals.
- Per-call time limit: not found. No timeout in the MCP or ToolsetRegistry source (grep). The 120 s you saw is probably the client's. Tool-level limits that exist: StartPIE 30 s (EditorAppToolset.h:~500), test discovery 60 s (AutomationTestToolset.h:~239), p4 diff 120 s (blueprint_diff.py:16, unrelated). Long tools (RunTests, ExecuteGraphInstance, StartPIE) are async results; the editor stays responsive between ticks.
- Launch modes: the plugin has no code that reads -unattended, -ExecutePythonScript or -RenderOffscreen. The listener is ticked by the engine (Server.cpp:755). So it should run in any editor process that ticks, including -unattended and -RenderOffscreen. Whether it is reachable while -ExecutePythonScript is still running is not checked. Tool-side limits: capture needs a renderer (not -nullrhi), and VisualizeColorGrading refuses -unattended.
- Extras folder: Extras\Proxy and Extras\Tests hold only third-party licence notices (.tps files for the Go MCP SDK v1.8.0 and Go libs). No proxy source or binary ships. Config folder: DefaultModelContextProtocol.ini holds one class redirect (ModelContextProtocolEngine.ModelContextProtocolSettings to ModelContextProtocol.ModelContextProtocolSettings). Resources holds Icon128.png.
- Commandlet: `-run=ModelContextProtocolToolHashMapping` writes Build/ModelContextProtocol/ToolHashMapping.json (ModelContextProtocolToolHashMappingCommandlet.h:16).

## 5. Enabling

- Toolset plugins are separate; most are `EnabledByDefault: false` (SceneCapture, Automation, FileSystem, Physics, NavMesh, Geometry, PCG, LiveCoding, Cheats, MovieRenderPipeline, Media, SlateInspector, ToolsetRegistry itself) and some leave it unset (Editor, Perf, Console, ConfigSettings, Plugin, KnowledgeBase, Input), which also means off. AllToolsets says EnabledByDefault true, but your DEEP finding was that a new project had everything off until it was enabled, so enable it explicitly.
- Project file: add to the .uproject `"Plugins"` array `{ "Name": "ModelContextProtocol", "Enabled": true }` and `{ "Name": "AllToolsets", "Enabled": true }`. The editor writes these when you tick the plugins in the Plugins window.
- AllToolsets (R\Toolsets\AllToolsets\AllToolsets.uplugin, EditorOnly): enables 48 plugins, which are the folders in the list minus AllToolsets and AllMetaHumanToolsets, plus SlateDebugger and WidgetFinder; MCPClientToolset is optional. It also pulls in everything those depend on: PCG, GeometryScripting, Interchange, MovieRenderPipeline, KnowledgeBase, DataValidation and more, so editor start gets slower and startup warnings from unused domains appear.
- Narrower: yes. Each toolset plugin lists only ToolsetRegistry plus its own deps (checked for the 16: EditorToolset needs DataValidation, BlueprintMaterialTextureNodes, Interchange, InterchangeEditor; SceneCapture needs MediaToolset which needs FileSystemToolset; Geometry needs GeometryScripting; PCG needs PCG; Plugin needs PluginUtils; MRP needs MovieRenderPipeline; KnowledgeBase needs KnowledgeBase). So the core set is: ModelContextProtocol, EditorToolset, ConsoleToolset, SceneCaptureToolset, PerfToolset, AutomationTestToolset, ConfigSettingsToolset. Dependencies come in automatically.
- Hide tools inside enabled toolsets: DefaultGame.ini, `UToolsetRegistrySettings` (config=Game, defaultconfig; ToolsetRegistrySettings.h): `BlockedNames` and `AllowedNames` (case-insensitive substring, or /regex/; block wins), plus `AgentSkillBlockedNames`/`AllowedNames`, `SetObjectPropertiesBlockedClasses`, `SetObjectPropertiesBlockedProperties`. Section name inferred as `[/Script/ToolsetRegistry.ToolsetRegistrySettings]`, not checked.
- MCP settings: bAutoStartServer, ServerPortNumber, ServerUrlPath, bEnableToolSearch, bDumpMediaToDisk, AdditionalAllowedOrigins, Instructions (sent to clients) in UModelContextProtocolSettings; project-wide `Instructions` in UModelContextProtocolProjectSettings (config=Game, defaultconfig).

## 6. The other toolsets (step 2)

| Toolset | For | Call |
|---|---|---|
| AIModuleToolset | AIModule systems (behavior trees, EQS style) | skip |
| AgentPluginToolset | Reads Claude and Codex agent plugins and instruction files | skip |
| AllMetaHumanToolsets | Aggregator for MetaHuman toolsets | skip |
| AllToolsets | Aggregator of all toolsets | maybe (easy but heavy) |
| AnimationAssistantToolset | Animation systems | skip |
| BlueprintToolsets | Blueprint assets and the Graph DSL | skip |
| CaptureManagerToolset | Ingest Capture Manager takes | skip |
| ChaosClothAssetToolset | Cloth assets for skeletal meshes | skip |
| CommonUIToolset | CommonUI activation and focus debugging | skip |
| ConversationToolset | Conversation systems | skip |
| DataRegistryToolset | Query Data Registries | skip |
| DataflowAgent | Edit Dataflow graphs | skip |
| GASToolsets | Gameplay Ability System | skip |
| GameFeaturesToolset | List/create Game Feature plugins | skip |
| GameplayTagsToolset | Read and manage gameplay tags | skip |
| InputToolset | Inject Enhanced Input and legacy keys into live PIE or standalone game | maybe (drive input during frame checks; tools not opened) |
| MCPClientToolset | Lets the editor's assistant call other local MCP servers | skip |
| MVVMToolset | MVVM data | skip |
| MediaToolset | Read images and sample video; shared writer other toolsets use | maybe (on anyway via SceneCapture) |
| 6 MetaHuman toolsets (MetaHumanAnimator, CalibrationProcessing, DepthGenerator, Generator, ToolsetCore, plus the aggregator) | MetaHuman authoring | skip |
| MetaSoundToolset | MetaSound graphs | skip |
| NiagaraToolsets | Niagara | skip |
| RewindDebuggerToolset | Read-only Rewind Debugger recordings | skip |
| SequencerAnimMixerToolset | Sequencer animation mixer | skip |
| SlateInspectorToolset | Slate UI automation and inspection | maybe (editor UI only; modal-dialog diagnosis) |
| StateTreeToolset | StateTree inspection | skip |
| TextureGraphToolset | TextureGraph assets | skip |
| WidgetAnimationToolset | UMG widget animations | skip |
| WidgetStaticAnalysisToolset | Static analysis of UMG widgets | skip |
| WorldConditionsToolset | WorldConditions inspection | skip |

## 7. Notes for building the loop

- The loop client should call `list_toolsets`, `describe_toolsets`, then `call_tool` with toolset_name and tool_name (ToolSearch.cpp:228-233). Parameter names are as in the C++ signature; confirm with `describe_tools` before scripting.
- Check `isError` on every response: modal and slow-task refusals are tool errors, and RunConsoleCommand with `py` or `exec` is a script error.
- RunConsoleCommand returns categories, not text. Pair it with GetLogEntries, filtered by Pattern, to capture output.
- Images arrive as base64 in the result. Turn on bDumpMediaToDisk or have the client decode and save them.
- Reduce big results inside the editor with `execute_python` and `await call_tool(...)` instead of shipping them to the client.

## Verified by opening
- Plugin descriptors: MCP, AllToolsets, and the 16 toolsets' EnabledByDefault, module types, Plugins deps. All 50 toolsets' Description strings.
- MCP source: ModelContextProtocolSettings.h/.cpp, ModelContextProtocol.h:20-57, Module.cpp:25-70 and 255-295, Server.cpp:100-125, 205-225, 364-376, 514-584, 953, Config/DefaultModelContextProtocol.ini, Extras folder listing.
- ToolsetRegistrySettings.h in full; ToolsetDefinition.h header comment on AICallable/AIRuntimeCallable.
- Full declaration lists (grep of AICallable/AIRuntimeCallable with the line under it) for Automation, SceneCapture, Perf, Console, ConfigSettings, FileSystem, Physics, NavMesh, PCG, Plugin, LiveCoding, Cheats, KnowledgeBase and all EditorToolset headers.
- Doc comments in full: AutomationTestToolset.h, SceneCaptureToolset.h:300-600, StatsToolset.h, GpuProfilerToolset.h, LogsToolset.h, ConfigSettingsToolset.h, CheatsToolsetDefinition.h, ConsoleToolset.cpp (RunConsoleCommand), EditorAppToolset.h:495-535, LevelToolset.h:28-148 and TraceWorld, python_scripting.py:36-128 and 600-660 and 800-840.
- GeometryToolset python tool list; MovieRenderPipelineToolset has skills only.
- HttpServerConfig.h:13 (bind default "localhost").

## Not verified
- Nothing was run. No tool was called on a live editor, so every "Headless" mark is from source reading.
- Tool argument names for MCP calls (JSON field names) are the C++ names; the exact JSON schema was not read via describe_tools. Struct and enum field names may differ in the schema.
- Whether AutomationTestToolset discovery works in an `-unattended` or no-window editor, and under -ExecutePythonScript timing of the server start.
- The per-call 120 s limit: not in this source; may be client side.
- Exact ini section names for ModelContextProtocolSettings, ToolsetRegistrySettings and the HTTP listener default bind key's section (inferred from class names).
- InputToolset, MediaToolset, SlateInspectorToolset, StateTree, Niagara and the other toolsets in section 6: descriptions come from the .uplugin only, tools not read.
- EditorToolset counts are from a grep and include a few doc-comment mentions; asset-type groups were listed by count, not tool by tool.
- Whether Python (PythonScriptPlugin) is auto-enabled for EditorToolset's Python tools.
- CSV capture start command name; whether any tool saves a level package.
- AllToolsets count of 48 plugins was counted by reading the file, then reasoned, not machine-counted.
