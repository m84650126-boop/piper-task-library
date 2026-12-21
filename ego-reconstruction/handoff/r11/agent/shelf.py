from pathlib import Path
exec(compile(Path(__file__).with_name("seed_shelf.py").read_text(encoding="utf8"),"seed_shelf.py","exec"))
from cycle import revise
revise(p,sys.argv[1])
done()
