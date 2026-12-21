from pathlib import Path
exec(compile(Path(__file__).with_name("seed_blanket.py").read_text(encoding="utf8"),"seed_blanket.py","exec"))
from cycle import revise
revise(p,stage)
done()
