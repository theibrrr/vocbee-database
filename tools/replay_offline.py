"""Sadece önbellekten (API'siz, $0) yeniden çalıştırma: kod/kural değişikliğinin mevcut LLM
yanıtlarına etkisini görmek için. Pipeline DB'nin KOPYASI üzerinde çalışır; önbellekte olmayan
her çağrı "boom" hatası verir (o kelime failed olur = yeni API çağrısı gerekirdi).

Kullanım (repo kökünden):
  python tools/replay_offline.py --pilot            # pilot kelimeleri
  python tools/replay_offline.py --limit 500        # tabakalı 500 kelime (run ile aynı seçim)
Çıktı: build/replay/pipeline_replay.db + build/replay/content.db (export) — orijinallere dokunmaz."""
import argparse, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from wabeely.config import load_config
from wabeely.llm.providers import FakeProvider, ProviderError, provider_spec
from wabeely.stages.run import run_ai
from wabeely import export as ex

ap = argparse.ArgumentParser()
ap.add_argument("--pilot", action="store_true"); ap.add_argument("--limit", type=int)
a = ap.parse_args()
cfg = load_config(ROOT / "config.yaml", root=ROOT)
out = ROOT / "build" / "replay"; out.mkdir(parents=True, exist_ok=True)
src = cfg.path("pipeline_db"); dst = out / "pipeline_replay.db"
shutil.copyfile(src, dst)
cfg.raw["paths"]["pipeline_db"] = str(dst.relative_to(ROOT))
cfg.raw["paths"]["content_db"] = str((out / "content.db").relative_to(ROOT))
cfg.raw["run"]["max_cost_usd"] = 0.0001

def boom(prompt_name, variables, role):
    raise ProviderError(f"boom: {role}/{prompt_name} önbellekte yok", retryable=False)
providers = {r: FakeProvider(provider_spec(cfg, r), boom) for r in ("deepseek", "openai", "arbiter")}
rc = run_ai(cfg, limit=a.limit, yes=True, redo=True, pilot=a.pilot, providers=providers)
print("run rc:", rc, "→", dst)
ex.run_export(cfg)
print("export →", cfg.path("content_db"), "| karşılaştır: python tools/dump_content.py ... ve diff")
