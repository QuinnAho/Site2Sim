# finishes cleanly but never writes the sentinel, the run must fail
import unreal

unreal.log("uekit probe: finished without a sentinel")
