"""Run an unchanged world-2 script (train2.py, evaluate2.py, gate2.py, ...) with v2c worlds available.

  python with2c.py [--train_triad] SCRIPT.py [script args...]

- Always: patches common2.make_world so checkpoints whose world_cfg has version "v2c" load as World2c.
- --train_triad: for train2.py --version v2, substitutes World2c / World2cConfig (held_out = "triad") for
  World2b / World2bConfig, so the saved checkpoint records version "v2c" and held_out "triad".
"""
import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common2  # noqa: E402
import world2b  # noqa: E402
import world2c  # noqa: E402

_orig = common2.make_world


def make_world(wcfg):
    if wcfg.get("version") == "v2c":
        wcfg = dict(wcfg); wcfg["new_pair"] = tuple(wcfg["new_pair"])
        return world2c.World2c(world2c.World2cConfig(**wcfg))
    return _orig(wcfg)


common2.make_world = make_world
argv = sys.argv[1:]
if argv and argv[0] == "--train_triad":
    world2b.World2b, world2b.World2bConfig = world2c.World2c, world2c.World2cConfig
    argv = argv[1:]
script = os.path.join(HERE, argv[0]) if not os.path.isabs(argv[0]) else argv[0]
sys.argv = [script] + argv[1:]
runpy.run_path(script, run_name="__main__")
