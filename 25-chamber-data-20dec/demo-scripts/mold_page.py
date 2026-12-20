"""The live page with version C, which also learned from green-mould photos (banks/c-more/CAMx-C-more.pt).
  python -I -B mold_page.py --folder photos/cam1-masked --prefix CAM1 --bank banks/c-more/CAM1-C-more.pt --port 8766
Same page and arguments as live_demo.py, which it does not change. ./demo.sh chamber-run CAMx still runs version B."""
import pathlib
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import compare_banks as C  # noqa: E402  (also puts the demo code on the path)
import torch  # noqa: E402
import live_demo as L  # noqa: E402


class MoldDetector(C.D.Detector):
    """Per patch: distance to healthy, raised near green mould and lowered when like neither (score_compare)."""

    def __init__(self, path, extractor, dev):
        blob = torch.load(path, map_location="cpu", weights_only=True)
        super().__init__(blob["healthy_bank"].to(dev).float(), blob["meta"]["threshold"], None, extractor, dev)
        self.disease = blob["disease_bank"].to(dev).float()

    def score(self, path):
        f = self.ex(path)
        dh, dd = C.nearest(self.bank, f, self.dev), C.nearest(self.disease, f, self.dev)
        side = int(round(len(dh) ** 0.5))
        dist = (dh * 2 * dh / (dh + dd).clamp_min(1e-6)).cpu().numpy().reshape(side, side)
        return dict(score=float(dist.max()), dist=dist, threshold=self.threshold, light_warning=None)


if __name__ == "__main__":
    L.build_bank.load = MoldDetector
    L.main()
