"""python -m vocbee <command>"""

from __future__ import annotations

import argparse

from vocbee import db
from vocbee.config import load_config

NOT_YET = {
    "curriculum": "müfredat",
}


def cmd_ingest(args: argparse.Namespace) -> int:
    from vocbee.ingest import run_ingest

    cfg = load_config(args.config)
    conn = db.connect(cfg.path("pipeline_db"))
    res = run_ingest(cfg, conn, args.lang)
    print(f"ingest [{res.lang}] kaynaklar: {', '.join(res.sources)}")
    print(f"  ham satır:            {res.raw_rows}")
    print(f"  aday lexeme:          {res.candidates}  (yeni: {res.new_lexemes})")
    print(f"  kelime (yazılış):     {res.words}  (yeni: {res.new_words})")
    print(f"  birleştirilen tekrar: {res.merged_duplicates}")
    print(f"  seviyeye göre:        {res.by_level}")
    print(f"  çarka uygun uzunluk:  {res.game_length_ok}")
    print(f"  elenen:               {sum(res.rejections_by_reason.values())} {res.rejections_by_reason}")
    for w in res.warnings:
        print(f"  UYARI: {w}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    from vocbee.stages.run import run_ai

    return run_ai(load_config(args.config), limit=args.limit, yes=args.yes, estimate_only=args.estimate_only,
                  redo=args.redo, pilot=args.pilot)


def cmd_smoke(args: argparse.Namespace) -> int:
    """One tiny call per role to verify keys, model names and params (< $0.01)."""
    import threading

    from vocbee.llm import LLMGateway

    cfg = load_config(args.config)
    conn = db.connect(cfg.path("pipeline_db"))
    llm = LLMGateway(cfg, conn, threading.Lock())
    if not args.yes:
        ans = input("3 küçük ücretli çağrı yapılacak (toplam < $0.01). Devam? [e/H] ").strip().lower()
        if ans not in ("e", "evet", "y", "yes"):
            return 1
    v = {"target_lang_name": "English", "native_lang_name": "Turkish", "lemma": "tea", "pos": "noun",
         "sense_key": "drink", "gloss": "a hot drink made from dried leaves", "cefr": "A1"}
    rc = 0
    for role in ("deepseek", "openai", "arbiter"):
        spec = llm.spec(role)
        try:
            out = llm.call(role, "translate", v, stage="smoke")
            print(f"  OK   {role:8} {spec.model:18} → {out['translation']}")
        except Exception as e:  # message never contains the key
            rc = 1
            print(f"  HATA {role:8} {spec.model:18} → {e}")
    print(f"Maliyet: ${llm.totals.cost_usd:.5f}")
    return rc


def cmd_export(args: argparse.Namespace) -> int:
    from vocbee.export import run_export

    return run_export(load_config(args.config))


def cmd_puzzles(args: argparse.Namespace) -> int:
    from vocbee.puzzle.stage import run_puzzles

    return run_puzzles(load_config(args.config), force=args.force)


def cmd_report(args: argparse.Namespace) -> int:
    from vocbee.report import run_report

    return run_report(load_config(args.config))


def cmd_apply_fixes(args: argparse.Namespace) -> int:
    from vocbee.fixes import run_apply_fixes
    return run_apply_fixes(load_config(args.config), args.file)


def cmd_review(args: argparse.Namespace) -> int:
    from vocbee.review import export_review, import_review

    cfg = load_config(args.config)
    return import_review(cfg, args.import_file) if args.import_file else export_review(cfg)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vocbee")
    parser.add_argument("--config", default=None, help="config.yaml yolu")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ingest", help="Aşama 1: kaynakları oku, normalize et, kelime ve lexeme adaylarını yaz")
    p.add_argument("--lang", default=None, help="hedef dil (varsayılan: config languages.target)")
    p.set_defaults(func=cmd_ingest)

    p = sub.add_parser("run", help="Aşama 2–3 (senses + content): ücretli API çağrıları")
    p.add_argument("--pilot", action="store_true", help="pilot.word_list'teki sabit kelimeler (pilot 1–2 ile aynı)")
    p.add_argument("--limit", type=int, default=None, help="tabakalı N kelime (ör. 100)")
    p.add_argument("--yes", action="store_true", help="onay sorma")
    p.add_argument("--estimate-only", action="store_true", help="sadece maliyet tahmini göster")
    p.add_argument("--redo", action="store_true", help="seçili kelimelerin aşama 2–3 sonuçlarını silip yeniden üret")
    p.set_defaults(func=cmd_run)

    p = sub.add_parser("smoke", help="anahtar/model/parametre kontrolü: rol başına 1 küçük çağrı")
    p.add_argument("--yes", action="store_true")
    p.set_defaults(func=cmd_smoke)

    p = sub.add_parser("report", help="uyuşma oranları, hakem/kuyruk, maliyet, 50 sense'lik kontrol CSV'si")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("export", help="dist/content.db üret (onaylı anlamlar + ipuçları) ve özet yaz")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("puzzles", help="bulmacaları üret (data/puzzles/<dil>.json, kalıcı) ve dist/content.db'ye yaz; API yok")
    p.add_argument("--force", action="store_true", help="dondurulmuş bulmacaları yeniden üret (ID'ler değişir)")
    p.set_defaults(func=cmd_puzzles)

    p = sub.add_parser("apply-fixes", help="incelenmiş düzeltmeleri (JSONL) pipeline veritabanına uygula")
    p.add_argument("file", help="ör. reports/claude_fixes.jsonl")
    p.set_defaults(func=cmd_apply_fixes)

    p = sub.add_parser("review", help="inceleme kuyruğunu CSV'ye ver / --import ile geri al")
    p.add_argument("--import", dest="import_file", default=None)
    p.set_defaults(func=cmd_review)

    for name, desc in NOT_YET.items():
        sp = sub.add_parser(name, help=f"{desc} (henüz yok)")
        sp.add_argument("--limit", type=int, default=None)
        sp.add_argument("--import", dest="import_file", default=None)
        sp.set_defaults(func=lambda a, d=desc: (print(f"'{a.command}' ({d}) henüz uygulanmadı."), 2)[1])

    args = parser.parse_args(argv)
    return args.func(args)
