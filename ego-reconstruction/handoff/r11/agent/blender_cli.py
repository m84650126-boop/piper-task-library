"""Small headless runner for the Blender 5.1.1 Python wheel."""
from pathlib import Path
import sys,runpy,os
import bpy
print(bpy.app.version_string,flush=True)
assert bpy.app.version[:3]==(5,1,1)
script=sys.argv.pop(1)
assert script in ['render','compare']
sys.argv[0]=str(Path(__file__).with_name(script+'.py'))
runpy.run_path(sys.argv[0],run_name='__main__')
