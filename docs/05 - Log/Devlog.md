---
updated: 2026-11-27
---
# Devlog

Append-only. Read the tail, never the whole note.

### 5:56 AM, Nov 27  Kickoff and research pass 1

- **What happened:** the vault was made and eleven research agents answered the spec's first open questions from the UE 5.9.0 source and the web. The architecture note was written with ten calls for the owner. Nothing was built and nothing was run in Unreal.
- **Why it matters:** the three questions the spec says "decide how slice 1 is built" now have answers with file and line evidence: Landscape, not Mesh Terrain. Build, not buy. Editor Python for the import, with no C++. Four requirements the owner added the same day are in the design: a generic verification loop, MCP tools as part of it, a language split chosen for agent iteration, and modules that make an idea an MVP and then a decision.
- **Evidence:** the eleven notes in `03 - Research`, indexed in [[Research Index]], each with a "Not verified" list. Checked by the orchestrator against the source: the landscape API (`LandscapeEditorSubsystem.h:36-191`, `.cpp:1084-1196`), the render checks (`LandscapeEditLayers.cpp:7082, 7989`), the missing mutex in DEEP's harness, and the MCP server already running in this project (the editor log of 2026-11-27).
- **Found on the way:** the Unreal project cannot build yet. The game module lost its `IMPLEMENT_PRIMARY_GAME_MODULE` line, and UE 5.9 needs Visual Studio 17.14 where the dev PC has 17.11 (`Engine/Config/Windows/Windows_SDK.json:87`). Both are on the [[Board]].
- **Not verified:** everything Unreal. The agents read source and ran nothing.
