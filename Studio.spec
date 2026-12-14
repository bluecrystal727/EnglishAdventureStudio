# PyInstaller build. Keep the author database and private key outside the executable.
import sys
from pathlib import Path

studio = Path(SPECPATH)
root = studio.parents[1]
work = root / "work"
app = root / "outputs/EnglishAdventure/app/src/main"
deps = work / "voice-deps"
data = [(str(work / name), "resources") for name in
        ("lj.onnx", "lj.onnx.json", "libri.onnx", "libri.onnx.json")]
data += [
    (str(app / "assets/publisher.bin"), "resources"),
    (str(work / "zipa-evaluation-bundle/assets/speech/tokens.txt"), "resources"),
    (str(deps / "piper/espeak-ng-data"), "piper/espeak-ng-data"),
    (str(deps / "piper_tts-1.3.0.dist-info/licenses"), "licenses/piper"),
    (str(deps / "onnxruntime/LICENSE"), "licenses/onnxruntime"),
    (str(Path(sys.base_prefix) / "LICENSE.txt"), "licenses/python"),
]
a = Analysis(
    [str(studio / "Studio.pyw")], pathex=[str(studio), str(deps)],
    binaries=[(str(deps / "onnxruntime/capi/*.dll"), "onnxruntime/capi")],
    datas=data, hiddenimports=["piper.espeakbridge"],
    excludes=["IPython","pytest","torch","tensorflow","pandas","matplotlib","scipy",
              "sklearn","sympy","onnx","onnxruntime.tools","notebook","jupyter"],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [],
    name="EnglishAdventureStudio", console=False, upx=False,
    icon=str(app / "res/drawable-nodpi/pip.png"),
)
