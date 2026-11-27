"""editor startup: register the VerifyKit toolset with the toolset registry."""
import unreal
from verify_kit import toolset

if not toolset.REGISTRATION.register():
    unreal.log_warning("VerifyKit: the toolset registry is not available, tools not registered")
