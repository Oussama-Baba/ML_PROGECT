"""Train all models from the command line:  python -m ml.train"""
from ml.pipeline import train_all

if __name__ == "__main__":
    meta = train_all(progress=lambda m: print("->", m))
    print(f"\nCleaned rows: {meta['cleaning']['rows_after']}  (train {meta['train_rows']} / test {meta['test_rows']})")
    print(f"{'Model':<22}{'Acc':>8}{'Prec':>8}{'Rec':>8}{'F1':>8}{'AUC':>8}")
    for key, r in meta["models"].items():
        m = r["metrics"]
        star = " *" if key == meta["best"] else ""
        print(f"{r['name']:<22}{m['accuracy']:>8.3f}{m['precision']:>8.3f}{m['recall']:>8.3f}{m['f1']:>8.3f}{m['roc_auc']:>8.3f}{star}")
    print(f"\nBest model: {meta['models'][meta['best']]['name']}  | active: {meta['active']}")
