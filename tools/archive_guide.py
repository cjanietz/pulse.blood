"""Apply only literal edits printed in the reader's guide."""
from pathlib import Path
import re

root = Path(__file__).resolve().parents[1]
guide = (root/"docs/archive.md").read_text()
edits = re.findall(r"^```edit (app|query|views)\n(.*?)\n=>\n(.*?)\n```$",guide,re.M|re.S)
assert len(edits)==guide.count("```edit ")==14
for file,before,after in edits:
    path = Path("client",file+".blood")
    text = path.read_text()
    assert text.count(before)==1, file
    assert not re.search(r"script|recipient|session|broadcast|socket|principal|unsafe",after,re.I)
    path.write_text(text.replace(before,after))
for file in ("pulse.js","pulse.css"):
    assert Path(file).read_bytes()==(root/"assets"/file).read_bytes()
for folder,src in (("pulse","."),("pulse_http","http")):
    for file in Path(folder).glob("*.blood"):
        assert file.read_bytes()==(root/src/file.name).read_bytes()
assert Path("client/server.blood").read_bytes()==(root/"examples/board/server.blood.example").read_bytes()
