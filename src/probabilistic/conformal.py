"""G6: hiệu chỉnh quantile bằng conformal trên phần dư backtest.

Lựa chọn thiết kế
-----------------
- Phần dư TỈ LỆ: r = (y - yhat) / scale, scale = trung bình y của 52 tuần gần nhất tính tại ngày cắt (có sàn).
  Lý do: quy mô các mã chênh nhau hàng trăm lần và ~81% tuần = 0; phần dư tuyệt đối bị mã lớn lấn át,
  phần dư theo y (sai số %) vô nghĩa khi y = 0. Chia cho mức trung bình gần đây giữ được dấu, giữ y = 0.
- Quantile thực nghiệm của r theo (segment x horizon_bucket); ô ít mẫu (< min_n) lùi về gộp theo segment,
  rồi gộp toàn cục. Dự báo xác suất: q_k = max(0, yhat + scale * r_k), sau đó ép đơn điệu p10<=...<=p90.
- Kiểm định: chia cutoff theo thời gian (nửa đầu hiệu chỉnh, nửa sau đo). Mục tiêu: P90 phủ 85-95%.

Chạy: python -m src.probabilistic.conformal [--cv ...] [--panel ...] [--segments ...] [--out ...]
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src import config

QCOLS = [f"p{int(round(q * 100))}" for q in config.QUANTILES]      # p10 p25 p50 p75 p90
RCOLS = [f"r{int(round(q * 100))}" for q in config.QUANTILES]
SCALE_WINDOW = 52
SCALE_FLOOR = 1.0
MIN_N = 50
DEFAULT_CV = config.RUNS_DIR / "round1_latest" / "cv_selected.parquet"


def horizon_bucket(h: pd.Series | np.ndarray) -> pd.Series:
    """horizon 1..13 -> '1-4' / '5-9' / '10-13'."""
    h = pd.Series(np.asarray(h))
    out = pd.Series(index=h.index, dtype=object)
    for name, (lo, hi) in config.HORIZON_BUCKETS.items():
        out[(h >= lo) & (h <= hi)] = name
    return out


def trailing_scale(panel: pd.DataFrame, keys: pd.DataFrame, window: int = SCALE_WINDOW,
                   floor: float = SCALE_FLOOR) -> np.ndarray:
    """Trung bình y của `window` tuần kết thúc tại ngày cắt, cho từng hàng của keys [unique_id, cutoff].

    Chỉ dùng dữ liệu <= cutoff nên không rò rỉ. Sàn `floor` để tránh chia cho 0.
    """
    wide = panel.pivot_table(index="ds", columns="unique_id", values="y", aggfunc="sum").sort_index()
    roll = wide.rolling(window, min_periods=1).mean()
    # cutoff có thể không nằm trong lưới ds của panel -> lấy dòng gần nhất <= cutoff
    idx = roll.index.searchsorted(pd.to_datetime(keys["cutoff"]).to_numpy(), side="right") - 1
    idx = np.clip(idx, 0, len(roll) - 1)
    cols = roll.columns.get_indexer(keys["unique_id"].astype(str))
    vals = np.where(cols >= 0, roll.to_numpy()[idx, np.clip(cols, 0, None)], np.nan)
    return np.maximum(np.nan_to_num(vals, nan=0.0), floor)


def add_scale(cv: pd.DataFrame, panel: pd.DataFrame, window: int = SCALE_WINDOW) -> pd.DataFrame:
    """Thêm cột scale và bucket vào cv [unique_id, ds, cutoff, horizon, segment, y, yhat]."""
    out = cv.copy()
    out["unique_id"] = out["unique_id"].astype(str)
    out["scale"] = trailing_scale(panel.assign(unique_id=panel["unique_id"].astype(str)), out, window)
    out["bucket"] = horizon_bucket(out["horizon"]).to_numpy()
    return out


def _quantiles(r: np.ndarray, qs: list[float]) -> list[float]:
    return [float(np.quantile(r, q)) for q in qs]


def fit_conformal(cv: pd.DataFrame, quantiles: list[float] = config.QUANTILES, min_n: int = MIN_N) -> pd.DataFrame:
    """cv có cột segment, bucket, y, yhat, scale -> bảng [segment, bucket, n, source, r10..r90].

    Dòng đặc biệt segment='__all__', bucket='__all__' là fallback toàn cục.
    """
    rcols = [f"r{int(round(q * 100))}" for q in quantiles]
    r_all = ((cv["y"] - cv["yhat"]) / cv["scale"]).to_numpy()
    seg = cv["segment"].astype(str).to_numpy()
    bk = cv["bucket"].astype(str).to_numpy()
    rows = [dict(segment="__all__", bucket="__all__", n=len(r_all), source="global", **dict(zip(rcols, _quantiles(r_all, quantiles))))]
    for s in sorted(set(seg)):
        ms = seg == s
        for b in config.HORIZON_BUCKETS:
            mc = ms & (bk == b)
            if mc.sum() >= min_n:
                r, src = r_all[mc], "cell"
            elif ms.sum() >= min_n:
                r, src = r_all[ms], "segment"
            else:
                r, src = r_all, "global"
            rows.append(dict(segment=s, bucket=b, n=len(r), source=src, **dict(zip(rcols, _quantiles(r, quantiles)))))
    return pd.DataFrame(rows)


def apply_conformal(fc: pd.DataFrame, table: pd.DataFrame, quantiles: list[float] = config.QUANTILES) -> pd.DataFrame:
    """fc [unique_id, segment, horizon, yhat, scale] -> thêm p10..p90 (>=0, đơn điệu)."""
    qcols = [f"p{int(round(q * 100))}" for q in quantiles]
    rcols = [f"r{int(round(q * 100))}" for q in quantiles]
    out = fc.copy()
    if "bucket" not in out:
        out["bucket"] = horizon_bucket(out["horizon"]).to_numpy()
    glob = table[table["segment"] == "__all__"].iloc[0]
    t = table[table["segment"] != "__all__"][["segment", "bucket"] + rcols]
    out = out.merge(t, on=["segment", "bucket"], how="left")
    for r in rcols:
        out[r] = out[r].fillna(glob[r])
    vals = np.column_stack([out["yhat"].to_numpy() + out["scale"].to_numpy() * out[r].to_numpy() for r in rcols])
    vals = np.maximum.accumulate(np.maximum(vals, 0.0), axis=1)     # >=0 và đơn điệu theo quantile
    for i, c in enumerate(qcols):
        out[c] = vals[:, i]
    return out.drop(columns=rcols)


def pinball(y: np.ndarray, qhat: np.ndarray, q: float) -> np.ndarray:
    d = y - qhat
    return np.maximum(q * d, (q - 1) * d)


def evaluate(test: pd.DataFrame, quantiles: list[float] = config.QUANTILES) -> dict:
    """test có y, yhat, p10..p90 -> độ phủ và pinball (hiệu chỉnh vs không hiệu chỉnh)."""
    y = test["y"].to_numpy()
    qcols = [f"p{int(round(q * 100))}" for q in quantiles]
    pin = np.mean([pinball(y, test[c].to_numpy(), q).mean() for c, q in zip(qcols, quantiles)])
    pin0 = np.mean([pinball(y, test["yhat"].to_numpy(), q).mean() for q in quantiles])
    ym = y.mean() if y.mean() > 0 else np.nan
    return {
        "n": len(test),
        "cov_p10": float((y <= test["p10"]).mean()),
        "cov_p90": float((y <= test["p90"]).mean()),
        "cov_p10_p90": float(((y >= test["p10"]) & (y <= test["p90"])).mean()),
        "pinball": float(pin), "pinball_uncal": float(pin0),
        "pinball_rel": float(pin / ym), "pinball_uncal_rel": float(pin0 / ym),
    }


def split_evaluate(cv: pd.DataFrame, panel: pd.DataFrame, calib_frac: float = 0.5,
                   min_n: int = MIN_N, gap_weeks: int = 0) -> pd.DataFrame:
    """Hiệu chỉnh trên các cutoff sớm, đo trên các cutoff muộn. Trả bảng độ phủ theo segment x bucket.

    gap_weeks > 0: chỉ đo ở các cutoff >= cutoff hiệu chỉnh cuối + gap_weeks (>= h => cửa sổ dự báo của phần đo không
    chồng lên cửa sổ hiệu chỉnh; bỏ các cutoff ở giữa). gap_weeks = 0: giao thức cũ (chồng lắp ~h-step tuần)."""
    d = add_scale(cv, panel)
    cuts = sorted(d["cutoff"].unique())
    k = max(1, int(np.ceil(len(cuts) * calib_frac)))
    if len(cuts) < 2:
        raise ValueError("cần >= 2 cutoff để chia hiệu chỉnh/kiểm định")
    test_cuts = [c for c in cuts[k:] if c >= cuts[k - 1] + pd.Timedelta(weeks=gap_weeks)]
    if not test_cuts:
        raise ValueError("không còn cutoff đo sau khoảng cách gap_weeks")
    cal, test = d[d["cutoff"].isin(cuts[:k])], d[d["cutoff"].isin(test_cuts)]
    table = fit_conformal(cal, min_n=min_n)
    scored = apply_conformal(test, table)
    rows = []
    groups = [("all", "all", scored)]
    groups += [(s, "all", g) for s, g in scored.groupby("segment")]
    groups += [("all", b, g) for b, g in scored.groupby("bucket")]
    groups += [(s, b, g) for (s, b), g in scored.groupby(["segment", "bucket"])]
    for s, b, g in groups:
        rows.append({"segment": s, "horizon_bucket": b, **evaluate(g),
                     "n_cutoff_calib": k, "n_cutoff_test": len(test_cuts), "gap_weeks": gap_weeks})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cv", default=str(DEFAULT_CV))
    ap.add_argument("--panel", default=str(config.PROCESSED_DIR / "panel_item.parquet"))
    ap.add_argument("--segments", default=str(config.TABLES_DIR / "series_segments.csv"))
    ap.add_argument("--out", default=str(config.TABLES_DIR / "calibration_coverage.csv"))
    ap.add_argument("--calib-frac", type=float, default=0.4)
    ap.add_argument("--gap-weeks", type=int, default=config.H,
                    help="khoảng cách tối thiểu giữa cutoff hiệu chỉnh cuối và cutoff đo (mặc định h, không chồng lắp)")
    a = ap.parse_args()
    cv = pd.read_parquet(a.cv)
    if "model" in cv.columns and cv["model"].nunique() > 1:
        raise ValueError("cv có nhiều model; truyền cv_selected (một yhat mỗi dòng)")
    if "segment" not in cv.columns:
        seg = pd.read_csv(a.segments, dtype={"unique_id": str})[["unique_id", "segment"]]
        cv = cv.assign(unique_id=cv["unique_id"].astype(str)).merge(seg, on="unique_id", how="left")
    panel = pd.read_parquet(a.panel)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    res = split_evaluate(cv, panel, a.calib_frac, gap_weeks=a.gap_weeks)          # không chồng lắp: file chính
    res.to_csv(a.out, index=False)
    old = split_evaluate(cv, panel, 0.5, gap_weeks=0)                              # giao thức cũ để đối chiếu
    old.to_csv(Path(a.out).with_name(Path(a.out).stem + "_overlap.csv"), index=False)
    print(res[(res.horizon_bucket == "all")].round(3).to_string(index=False))
    print("overlap protocol (all):", old[(old.segment == "all") & (old.horizon_bucket == "all")].round(3).to_dict("records"))


if __name__ == "__main__":
    main()
