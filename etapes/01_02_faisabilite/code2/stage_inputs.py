"""Copy verified source definitions and TRAIN payloads into the isolated campaign."""
from pathlib import Path
import json
import shutil
from protect import ROOT, PROJECT, sha, save

AUDIT = "T1D_V4_V5_CONTROLLED_TRAINING_AUDIT"
PIDS = ("PAT1", "PAT2", "PAT3", "PAT4")

def stage():
    registry = json.loads((ROOT / "protection/before.json").read_bytes())["files"]
    sources = {}
    def copy(source, dest):
        file = PROJECT / source
        target = ROOT / dest
        expected = registry[source]["sha256"]
        assert sha(file) == expected, source
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(file, target)
        assert sha(target) == expected, target
        sources[dest] = dict(original=source, sha256=expected, bytes=file.stat().st_size)
    for name in ("v3_core.py","v5_final.py","historical.py","calibrate.py","stage.py"):
        copy(f"{AUDIT}/{name}", name)
    for file in (PROJECT / AUDIT / "sources").rglob("*.py"):
        dest = file.relative_to(PROJECT / AUDIT).as_posix()
        copy(f"{AUDIT}/{dest}", dest)
    for pid in PIDS:
        for tail in ("clinical.npz","support.npz","unreliable.npy"):
            dest=f"inputs/train/{pid}_{tail}"
            copy(f"{AUDIT}/{dest}", dest)
    for name in ("calibration_estimates.csv", "support_audit.csv"):
        copy(f"{AUDIT}/inputs/{name}", f"inputs/{name}")
    for name in ("calibration_v5","physiology_v5"):
        copy(f"T1D_V5/scripts/{name}.py",f"sources/gain/{name}.py")
    for name in ("models_g2v5","predictors_v5"):
        copy(f"T1D_V5_G2/scripts/{name}.py",f"sources/v5g2/{name}.py")
    for source in ("T1D_V5_G2/results/P11_SPECS.json","outputs/T1D_V4_FINAL/V4_FINAL_PROTOCOL_LOCK.json",
                   "outputs/T1D_V4_FINAL/V4_FINAL_RUN_LEDGER.csv","outputs/T1D_V4_G2/reports/G2_ARCHITECTURE_REPORT.md",
                   "outputs/T1D_V4_G2/reports/G2_PROTOCOL_HISTORY.md","outputs/T1D_V4_G3/reports/G3_FINAL_DECISION.md",
                   "T1D_SCIENTIFIC_FINAL_F1/SYNTHESE_SCIENTIFIQUE_V4_V5.md"):
        copy(source,"evidence/history/"+Path(source).name)
    save(ROOT/"evidence/SOURCE_SHA256.json", sources)
if __name__ == "__main__":
    stage()

