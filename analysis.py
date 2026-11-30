from pathlib import Path

import pandas as pd


DATA_PATH = Path(__file__).resolve().parent / "data" / "공부시간.csv"
df = pd.read_csv(DATA_PATH)


def 표준화_과목(과목):
    비교값 = "".join(과목.split()).casefold()
    별칭 = {
        "물리": "물리",
        "영어": "영어",
        "english": "영어",
        "수학": "수학",
        "math": "수학",
        "프로그래밍": "프로그래밍",
        "programming": "프로그래밍",
    }
    return 별칭.get(비교값, 과목.strip())


def 정제(df):
    정제_df = df.copy()

    정제_df = 정제_df.dropna(subset=["시간"])
    print("시간 결측 행 삭제 후:", len(정제_df))

    정제_df = 정제_df.drop_duplicates()
    print("중복 행 삭제 후:", len(정제_df))

    정제_df["과목"] = 정제_df["과목"].apply(표준화_과목)
    print("과목 표준화 후:", len(정제_df))

    정제_df["시간"] = pd.to_numeric(정제_df["시간"], errors="coerce")
    정제_df = 정제_df.dropna(subset=["시간"])
    정제_df = 정제_df[정제_df["시간"].between(0, 600)]
    print("유효 시간 행만 남긴 후:", len(정제_df))

    return 정제_df      


정제된_df = 정제(df)

print("\n정제")
print(sorted(정제된_df["과목"].unique()))
print(정제된_df.describe())
print(정제된_df.shape)

print("\n필터링")
수학_df = 정제된_df[정제된_df["과목"] == "수학"]
print("수학 행 수:", len(수학_df))

시간_80분이상 = 정제된_df[정제된_df["시간"] >= 80]
print("80분 이상 행 수:", len(시간_80분이상))

시간_90분이상 = 정제된_df[정제된_df["시간"] >= 90]
print("90분 이상 행 수:", len(시간_90분이상))

print("\n그룹화")
과목별_시간평균 = 정제된_df.groupby("과목")["시간"].mean()
print(과목별_시간평균)

날짜_과목별_시간평균 = 정제된_df.groupby(["날짜", "과목"])["시간"].mean()
print(날짜_과목별_시간평균)

print("\n통계")


def 과목별평균(df):
    과목별_통계 = (
        df.groupby("과목")["시간"]
        .agg(["count", "mean", "median", "max"])
        .round(2)
    )
    print(과목별_통계)
    return 과목별_통계["mean"]


과목별_평균 = 과목별평균(정제된_df)
print(과목별_평균)

print(정제된_df.groupby("과목")["시간"].sum().sum())
print(정제된_df["시간"].sum())

print(정제된_df.groupby("과목")["시간"].count().sum())
print(len(정제된_df))

수학_시간 = 정제된_df.loc[정제된_df["과목"] == "수학", "시간"]
print(수학_시간.tolist())
print(수학_시간.mean())
print(과목별_시간평균.loc["수학"])

