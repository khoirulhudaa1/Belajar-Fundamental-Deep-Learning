# 📊 Analisis Sentimen Investor terhadap Pergerakan IHSG Menggunakan Machine Learning

Proyek ini dibuat untuk submission analisis sentimen dengan data hasil scraping mandiri.

## 📁 Isi Folder

- 🐍 `scraping_ihsg_reviews.py`: kode scraping ulasan publik Google Play.
- 📄 `dataset/ihsg_investor_reviews_raw.csv`: dataset mentah hasil scraping.
- 🧾 `dataset/ihsg_investor_sentiment_reviews.csv`: dataset seimbang untuk training.
- 📓 `training_ihsg_sentiment.ipynb`: notebook preprocessing, ekstraksi fitur, training, evaluasi, dan inference.
- 📦 `requirements.txt`: daftar dependensi Python.
- 🤖 `models/`: output model terbaik dari notebook.

## 🌐 Sumber Data

Data diambil dari ulasan publik aplikasi investasi dan pasar modal:

- 📈 IDX Mobile
- 💬 Stockbit
- 💰 Ajaib
- 🏦 IPOT
- 🚀 Pluang
- 🌱 Bibit

## 🏷️ Label Sentimen

Label sentimen utama dibuat dengan weak labeling berbasis lexicon sentimen Indonesia, Inggris, slang percakapan, dan istilah domain saham.

- 🔴 `negatif`: teks memuat lebih banyak indikator negatif.
- ⚪ `netral`: teks tidak dominan positif maupun negatif.
- 🟢 `positif`: teks memuat lebih banyak indikator positif.

## 🛠️ Perbaikan Berdasarkan Review

- ✅ Stopword Indonesia dan Inggris digabung, tetapi kata negasi tetap dipertahankan.
- 🗣️ Daftar slang diperluas, seperti `gak`, `nggak`, `tdk`, `bgt`, `lemott`, `eror`, `mantul`, `rekomen`, dan `cuann`.
- 📚 Lexicon diperluas dengan kata/frasa sentimen Indonesia, Inggris, dan domain investasi/saham.
- ⚖️ Dataset training diseimbangkan menjadi 15.000 sampel.
- 🔎 Ekstraksi fitur memakai gabungan TF-IDF dan fitur numerik lexicon/domain.
- 🧪 Notebook menjalankan 4 skema pelatihan berbeda.
- 🧠 Ditambahkan skema deep learning menggunakan Multi-layer Perceptron neural network.

## 📊 Ringkasan Hasil Notebook

| Skema | Split | Akurasi Training | Akurasi Testing |
| --- | --- | ---: | ---: |
| 🤖 Logistic Regression + Word TF-IDF + Lexicon | 80/20 | 99.71% | 99.33% |
| ⚡ Linear SVM + Word/Char TF-IDF + Lexicon | 75/25 | 99.95% | 96.48% |
| 🌲 Random Forest + Word TF-IDF + Lexicon | 70/30 | 100.00% | 98.48% |
| 🧠 Deep Learning MLP + Word TF-IDF + Lexicon | 70/30 | 100.00% | 98.95% |

Seluruh skema memiliki akurasi training dan testing di atas 92%, serta testing accuracy minimum tetap di atas kriteria 85%.

## 🔁 Cara Menjalankan Scraping Ulang

```bash
python scraping_ihsg_reviews.py --count-per-score 750 --min-total 10500