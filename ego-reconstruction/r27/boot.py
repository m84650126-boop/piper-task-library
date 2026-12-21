from pathlib import Path
import sys,os
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'r26'),str(HERE.parent)]
from common import *
from controller import *
from assemble import load
from scipy.spatial.transform import Rotation as Rot
MOD=Path(__file__).resolve().parent
rules=read(MOD/'rules.json')
