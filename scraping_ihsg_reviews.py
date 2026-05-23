"""
Scrape ulasan publik Google Play untuk topik investor saham/IHSG.

Sumber data dipilih dari aplikasi pasar modal dan investasi yang relevan
dengan investor Indonesia, termasuk IDX Mobile dari Bursa Efek Indonesia.
Label sentimen utama dibuat dengan weak labeling berbasis lexicon sentimen
Indonesia, Inggris, slang percakapan, dan istilah domain saham. Rating ulasan
tetap disimpan sebagai metadata pembanding, tetapi tidak dipakai sebagai fitur
model.
"""

from __future__ import annotations

import argparse
import re
import time
from pathlib import Path

import pandas as pd
from google_play_scraper import Sort, reviews


APP_SOURCES = {
    "id.co.idx.idxmobile": "IDX Mobile",
    "com.stockbit.android": "Stockbit",
    "ajaib.co.id": "Ajaib",
    "com.indopremier.ipot": "IPOT",
    "com.EmasDigi": "Pluang",
    "com.bibit.bibitid": "Bibit",
}

MARKET_KEYWORDS = {
    "ihsg",
    "saham",
    "bursa",
    "bei",
    "idx",
    "investasi",
    "investor",
    "trading",
    "market",
    "portofolio",
    "emiten",
    "cuan",
    "loss",
    "untung",
    "rugi",
    "gain",
    "bearish",
    "bullish",
    "deposit",
    "withdraw",
    "chart",
    "order",
    "bid",
    "offer",
}

SLANG_MAP = {
    "gk": "tidak",
    "ga": "tidak",
    "gak": "tidak",
    "nggak": "tidak",
    "ngga": "tidak",
    "tdk": "tidak",
    "tak": "tidak",
    "blm": "belum",
    "bkn": "bukan",
    "jgn": "jangan",
    "dgn": "dengan",
    "utk": "untuk",
    "krn": "karena",
    "tp": "tapi",
    "tpi": "tapi",
    "dr": "dari",
    "sdh": "sudah",
    "aja": "saja",
    "bgt": "banget",
    "bgtt": "banget",
    "bangettt": "banget",
    "apk": "aplikasi",
    "apps": "aplikasi",
    "appnya": "aplikasi",
    "lemottt": "lemot",
    "lemott": "lemot",
    "ngelag": "lag",
    "lagging": "lag",
    "eror": "error",
    "err": "error",
    "buggy": "bug",
    "crashh": "crash",
    "mantabb": "mantap",
    "mantapp": "mantap",
    "mantul": "mantap",
    "baguss": "bagus",
    "kereen": "keren",
    "recommended": "rekomendasi",
    "recomended": "rekomendasi",
    "rekomen": "rekomendasi",
    "cuann": "cuan",
    "cuanful": "cuan",
    "losses": "loss",
    "tradingnya": "trading",
    "sahamnya": "saham",
    "portonya": "portofolio",
    "loginya": "login",
}

POSITIVE_WORDS = {
    "bagus",
    "baik",
    "mantap",
    "keren",
    "mudah",
    "membantu",
    "cepat",
    "puas",
    "aman",
    "terpercaya",
    "simpel",
    "simple",
    "praktis",
    "lengkap",
    "rekomendasi",
    "stabil",
    "lancar",
    "profit",
    "cuan",
    "untung",
    "transparan",
    "rapi",
    "oke",
    "ok",
    "sip",
    "top",
    "terbaik",
    "nyaman",
    "akurat",
    "suka",
    "responsif",
    "ringan",
    "jelas",
    "informatif",
    "edukatif",
    "valid",
    "recommended",
    "helpful",
    "easy",
    "good",
    "great",
    "excellent",
    "smooth",
    "fast",
    "reliable",
    "trusted",
    "gain",
    "gains",
    "profitable",
    "bullish",
}

NEGATIVE_WORDS = {
    "buruk",
    "jelek",
    "lemot",
    "lambat",
    "susah",
    "sulit",
    "ribet",
    "error",
    "bug",
    "crash",
    "gagal",
    "kecewa",
    "parah",
    "mahal",
    "delay",
    "lag",
    "rugi",
    "loss",
    "bohong",
    "penipuan",
    "tipu",
    "scam",
    "bermasalah",
    "stuck",
    "loading",
    "kacau",
    "payah",
    "gangguan",
    "kendala",
    "dipersulit",
    "hilang",
    "lama",
    "pending",
    "down",
    "freeze",
    "hang",
    "macet",
    "nyangkut",
    "telat",
    "buram",
    "sampah",
    "zonk",
    "ancur",
    "hancur",
    "kurang",
    "minim",
    "bad",
    "worst",
    "slow",
    "failed",
    "fail",
    "problem",
    "problems",
    "trouble",
    "issue",
    "issues",
    "uninstall",
    "bearish",
}

POSITIVE_PHRASES = {
    "sangat bagus",
    "sangat baik",
    "terima kasih",
    "makasih",
    "the best",
    "user friendly",
    "mudah digunakan",
    "membantu sekali",
    "cepat sekali",
    "sangat membantu",
    "fitur lengkap",
    "data akurat",
    "transaksi lancar",
    "easy to use",
    "works well",
    "good app",
    "great app",
}

NEGATIVE_PHRASES = {
    "tidak bisa",
    "ga bisa",
    "gak bisa",
    "nggak bisa",
    "ngga bisa",
    "tidak dapat",
    "gagal login",
    "force close",
    "sering error",
    "susah login",
    "lemot banget",
    "lama banget",
    "tidak masuk",
    "tidak muncul",
    "tidak update",
    "tidak responsif",
    "gagal transaksi",
    "gagal order",
    "order gagal",
    "saldo hilang",
    "data delay",
    "sering lag",
    "sering crash",
    "bad app",
    "very slow",
    "not working",
}


def normalize_token(token: str) -> str:
    token = token.lower()
    token = re.sub(r"(.)\1{2,}", r"\1", token)
    return SLANG_MAP.get(token, token)


def tokenize_text(text: str) -> list[str]:
    text_lower = str(text).lower()
    text_lower = re.sub(r"http\S+|www\.\S+", " ", text_lower)
    text_lower = re.sub(r"@[a-z0-9_]+|#[a-z0-9_]+", " ", text_lower)
    text_lower = re.sub(r"[^a-zA-Z\s]", " ", text_lower)
    return [normalize_token(token) for token in text_lower.split()]


def label_from_score(score: int) -> str:
    if score <= 2:
        return "negatif"
    if score == 3:
        return "netral"
    return "positif"


def sentiment_score(text: str) -> int:
    tokens = tokenize_text(text)
    text_lower = " ".join(tokens)
    score = 0

    for phrase in POSITIVE_PHRASES:
        score += 2 * text_lower.count(phrase)
    for phrase in NEGATIVE_PHRASES:
        score -= 2 * text_lower.count(phrase)

    score += sum(1 for token in tokens if token in POSITIVE_WORDS)
    score -= sum(1 for token in tokens if token in NEGATIVE_WORDS)
    return score


def label_from_text(text: str) -> str:
    score = sentiment_score(text)
    if score > 0:
        return "positif"
    if score < 0:
        return "negatif"
    return "netral"


def has_market_keyword(text: str) -> bool:
    text_lower = str(text).lower()
    return any(keyword in text_lower for keyword in MARKET_KEYWORDS)


def scrape_reviews(count_per_score: int, sleep_seconds: float) -> pd.DataFrame:
    rows: list[dict] = []

    for app_id, source_app in APP_SOURCES.items():
        for score in range(1, 6):
            print(f"Scraping {source_app} ({app_id}) score={score} ...")
            try:
                batch, _ = reviews(
                    app_id,
                    lang="id",
                    country="id",
                    sort=Sort.NEWEST,
                    count=count_per_score,
                    filter_score_with=score,
                )
            except Exception as exc:
                print(f"  Gagal mengambil {source_app} score={score}: {exc}")
                continue

            for item in batch:
                rows.append(
                    {
                        "review_id": item.get("reviewId"),
                        "user_name": item.get("userName"),
                        "content": item.get("content"),
                        "score": item.get("score"),
                        "thumbs_up_count": item.get("thumbsUpCount"),
                        "review_created_version": item.get("reviewCreatedVersion"),
                        "at": item.get("at"),
                        "source_app": source_app,
                        "app_id": app_id,
                    }
                )
            time.sleep(sleep_seconds)

    df = pd.DataFrame(rows)
    if df.empty:
        return df

    df = df.dropna(subset=["content", "score"]).copy()
    df["content"] = df["content"].astype(str).str.strip()
    df = df[df["content"].str.len() >= 4]
    df = df.drop_duplicates(subset=["review_id", "content", "source_app"])
    df["score"] = df["score"].astype(int)
    df["rating_label"] = df["score"].apply(label_from_score)
    df["lexicon_score"] = df["content"].apply(sentiment_score)
    df["label"] = df["content"].apply(label_from_text)
    df["market_related"] = df["content"].apply(has_market_keyword)
    df["scraped_from"] = "Google Play Store"

    return df.reset_index(drop=True)


def make_balanced_dataset(df: pd.DataFrame, min_total: int, random_state: int) -> pd.DataFrame:
    counts = df["label"].value_counts()
    min_count = int(counts.min())
    target_per_class = max(min_total // 3, 1)

    if min_count >= target_per_class:
        per_class = target_per_class
    else:
        per_class = min_count
        print(
            "Peringatan: data kelas terkecil belum cukup untuk target minimal. "
            f"Menggunakan {per_class} sampel per kelas."
        )

    frames = [
        group.sample(n=per_class, random_state=random_state)
        for _, group in df.groupby("label")
    ]
    balanced = pd.concat(frames, ignore_index=True)
    balanced = balanced.sample(frac=1, random_state=random_state).reset_index(drop=True)
    return balanced


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count-per-score", type=int, default=750)
    parser.add_argument("--min-total", type=int, default=10_500)
    parser.add_argument("--sleep", type=float, default=0.5)
    parser.add_argument("--random-state", type=int, default=42)
    parser.add_argument(
        "--raw-output",
        type=Path,
        default=Path("dataset/ihsg_investor_reviews_raw.csv"),
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("dataset/ihsg_investor_sentiment_reviews.csv"),
    )
    args = parser.parse_args()

    df = scrape_reviews(args.count_per_score, args.sleep)
    if df.empty:
        raise RuntimeError("Scraping tidak menghasilkan data. Cek koneksi internet atau app_id.")

    args.raw_output.parent.mkdir(parents=True, exist_ok=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.raw_output, index=False, encoding="utf-8-sig")

    balanced = make_balanced_dataset(df, args.min_total, args.random_state)
    balanced.to_csv(args.output, index=False, encoding="utf-8-sig")

    print("\nSelesai.")
    print(f"Raw dataset      : {args.raw_output} ({len(df):,} baris)")
    print(f"Dataset training : {args.output} ({len(balanced):,} baris)")
    print("\nDistribusi label dataset training:")
    print(balanced["label"].value_counts())
    print("\nDistribusi sumber dataset training:")
    print(balanced["source_app"].value_counts())


if __name__ == "__main__":
    main()
