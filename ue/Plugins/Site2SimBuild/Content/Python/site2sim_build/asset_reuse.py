"""load an asset when it is already there, else create it (lane gg block 3b).

a step's folder is cleared each run, but an asset the level still points at survives the clear, and a
create on its name is refused and logged as an error. pure: the libraries are passed in, so the gate tests it.
"""


def load_or_create(eal, tools, name, folder, cls, factory):
    path = f"{folder}/{name}"
    if eal.does_asset_exist(path):
        asset = eal.load_asset(path)
        if asset is None:
            raise RuntimeError(f"{path} exists but could not be loaded")
        return asset
    asset = tools.create_asset(name, folder, cls, factory)
    if asset is None:
        raise RuntimeError(f"could not create {path}")
    return asset
