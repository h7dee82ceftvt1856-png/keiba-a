import streamlit as st
import pandas as pd
import numpy as np
import itertools
import random

st.set_page_config(page_title="競馬期待値AI", layout="wide")

st.title("競馬 期待値予測AI")

# =========================
# 入力UI
# =========================

st.header("レース情報")

grade = st.selectbox("レースグレード", ["G1", "G2", "G3"])
num_horses = st.slider("頭数", 5, 18, 10)

st.subheader("馬データ入力")

data = []

for i in range(num_horses):
    cols = st.columns(5)

    name = cols[0].text_input(f"馬名{i+1}", f"Horse{i+1}")
    popularity = cols[1].number_input(f"人気{i+1}", 1, 18, i+1)
    odds = cols[2].number_input(f"単勝オッズ{i+1}", 1.0, 200.0, 10.0)
    jockey = cols[3].slider(f"騎手評価{i+1}", -5, 5, 0)
    aptitude = cols[4].slider(f"適性{i+1}", -5, 5, 0)

    data.append({
        "馬名": name,
        "人気": popularity,
        "オッズ": odds,
        "騎手": jockey,
        "適性": aptitude
    })

race_df = pd.DataFrame(data)

# =========================
# スコア計算
# =========================

def calc_score(row, grade):
    score = 0

    score += 100 / row["人気"]
    score += row["騎手"] * 2
    score += row["適性"] * 2

    if grade == "G1":
        score *= 1.1
    elif grade == "G2":
        score *= 1.0
    else:
        score *= 0.9

    return score


def add_random(score, grade):
    if grade == "G1":
        return score + random.uniform(-1, 1)
    elif grade == "G2":
        return score + random.uniform(-2, 2)
    else:
        return score + random.uniform(-3, 3)

# =========================
# シミュレーション
# =========================

def simulate(df, grade, trials=3000):
    results = {horse: [0, 0, 0] for horse in df["馬名"]}

    for _ in range(trials):
        scores = []

        for _, row in df.iterrows():
            s = calc_score(row, grade)
            s = add_random(s, grade)
            scores.append((row["馬名"], s))

        scores.sort(key=lambda x: x[1], reverse=True)

        for i in range(3):
            results[scores[i][0]][i] += 1

    probs = {}
    for horse, counts in results.items():
        probs[horse] = [c / trials for c in counts]

    return probs

# =========================
# 期待値
# =========================

def ev(p, o):
    return p * o

# =========================
# 買い目生成
# =========================

def generate_bets(probs, df):
    horses = list(probs.keys())
    odds_dict = dict(zip(df["馬名"], df["オッズ"]))

    wide = []
    trifuku = []
    trifecta = []

    # ワイド
    for A, B in itertools.combinations(horses, 2):
        pA = sum(probs[A])
        pB = sum(probs[B])
        p = pA * pB * 0.6

        o = (odds_dict[A] + odds_dict[B]) / 2

        if ev(p, o) > 1.1:
            wide.append((A, B, round(ev(p, o), 2)))

    # 三連複
    for A, B, C in itertools.combinations(horses, 3):
        p = sum(probs[A]) * sum(probs[B]) * sum(probs[C]) * 0.4

        o = (odds_dict[A] * odds_dict[B] * odds_dict[C]) ** (1/3)

        if ev(p, o) > 1.2:
            trifuku.append((A, B, C, round(ev(p, o), 2)))

    # 三連単
    for A, B, C in itertools.permutations(horses, 3):
        p = probs[A][0] * probs[B][1] * probs[C][2]

        o = odds_dict[A] * odds_dict[B] * odds_dict[C] * 0.1

        if ev(p, o) > 1.5:
            trifecta.append((A, B, C, round(ev(p, o), 2)))

    return wide, trifuku, trifecta

# =========================
# 実行
# =========================

if st.button("予測スタート"):
    probs = simulate(race_df, grade)

    st.subheader("各馬の3着以内確率")
    st.dataframe(pd.DataFrame(probs).T.rename(columns={0:"1着",1:"2着",2:"3着"}))

    wide, trifuku, trifecta = generate_bets(probs, race_df)

    st.subheader("ワイド（期待値順）")
    st.write(sorted(wide, key=lambda x: x[2], reverse=True)[:10])

    st.subheader("三連複（期待値順）")
    st.write(sorted(trifuku, key=lambda x: x[3], reverse=True)[:10])

    st.subheader("三連単（期待値順）")
    st.write(sorted(trifecta, key=lambda x: x[3], reverse=True)[:10])
