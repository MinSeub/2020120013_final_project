# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py
    요약을 본 뒤 찾을 과목명을 입력하면 해당 과목의 정제된 데이터가 출력됩니다.

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import os
import re
from pathlib import Path

import config

import sys


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    try:
        if not os.path.isabs(경로):
            경로 = os.path.join(os.path.dirname(os.path.abspath(__file__)), 경로)
        with open(경로, encoding="utf-8") as f:
            for 행 in csv.DictReader(f):
                행들.append(행)
    except FileNotFoundError:
        raise
    except:
        return []
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 표준화_분류(행[설정["분류열"]])
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 묶기(남김):
    """분류별로 [합계, 건수, 최댓값] 을 한 번에 구한다."""
    결과 = {}
    for 날짜, 분류, 값 in 남김:
        if 분류 not in 결과:
            결과[분류] = [0, 0, 값] # [합계, 건수, 최댓값]
        결과[분류][0] = 결과[분류][0] + 값
        결과[분류][1] = 결과[분류][1] + 1
        if 값 > 결과[분류][2]:
            결과[분류][2] = 값
    return 결과

def 표_찍기(제목, 표, 단위=""):
    """분류별 숫자 하나를 큰 값부터 줄 세워 찍는다."""
    print()
    print("[%s]" % 제목)
    for 분류 in sorted(표, key=lambda k: -표[k]):
        print(" %-12s %10s %s" % (분류, format(표[분류], ","), 단위))


def 분석하고_출력하기(남김, 설정):
    묶음 = 묶기(남김)
    표_찍기("분류별 합계", {k: v[0] for k, v in 묶음.items()}, 설정["단위"])
    표_찍기("분류별 건수", {k: v[1] for k, v in 묶음.items()}, "건")
    표_찍기("분류별 최댓값", {k: v[2] for k, v in 묶음.items()}, 설정["단위"])

    전체합 = sum(값[0] for 값 in 묶음.values())
    전체건수 = sum(값[1] for 값 in 묶음.values())
    if 전체건수:
        print("\n전체 평균: %.1f %s" % (전체합 / 전체건수, 설정["단위"]))
    else:
        print("\n전체 평균: 분석할 행이 없습니다")


def 과목별_데이터_찾기(남김, 입력과목):
    """입력한 과목과 일치하는 정제된 데이터만 돌려준다."""
    비교과목 = "".join(표준화_분류(입력과목).split()).casefold()
    return [
        행 for 행 in 남김
        if "".join(표준화_분류(행[1]).split()).casefold() == 비교과목
    ]


def 과목별_데이터_출력하기(남김, 입력과목, 설정):
    """입력한 과목의 정제된 데이터를 출력하거나 없음을 안내한다."""
    결과 = 과목별_데이터_찾기(남김, 입력과목)
    if not 결과:
        print("해당하는 데이터가 없습니다.")
        return

    print("\n[%s 데이터]" % 결과[0][1])
    print(" 날짜         과목                 시간")
    for 날짜, 과목, 값 in 결과:
        print(" %-12s %-12s %10s %s" % (
            날짜, 과목, format(값, ","), 설정["단위"]))


def 과목별_공부시간_그래프_그리기(남김, 입력과목, 저장폴더=None):
    """과목의 날짜별 공부시간 그래프를 PNG 파일로 저장한다."""
    결과 = 과목별_데이터_찾기(남김, 입력과목)
    if not 결과:
        print("해당 과목의 그래프를 그릴 데이터가 없습니다.")
        return None

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    결과.sort(key=lambda 행: 행[0])
    날짜들 = [행[0] for 행 in 결과]
    공부시간들 = [행[2] for 행 in 결과]

    과목 = 결과[0][1]
    파일명과목 = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", 과목).strip(" .")
    if not 파일명과목:
        파일명과목 = "과목"

    if 저장폴더 is None:
        저장폴더 = Path(__file__).resolve().parent / "graphs"
    else:
        저장폴더 = Path(저장폴더)
    저장폴더.mkdir(parents=True, exist_ok=True)
    그래프경로 = 저장폴더 / ("%s_공부시간.png" % 파일명과목)

    그림, 축 = plt.subplots(figsize=(10, 5))
    축.plot(날짜들, 공부시간들, marker="o")
    축.set_title("Study Time by Date")
    축.set_xlabel("Date")
    축.set_ylabel("Study time (minutes)")
    축.tick_params(axis="x", labelrotation=45)
    그림.tight_layout()
    try:
        그림.savefig(그래프경로, dpi=150)
    finally:
        plt.close(그림)

    print("그래프 저장 위치: %s" % 그래프경로)
    return 그래프경로


def 표준화_분류(분류):
    # 별칭 비교 시 공백과 영문 대소문자를 무시한다.
    비교값 = "".join(분류.split()).casefold()
    별칭 = {
        "물리": "물리",
        "영어": "영어",
        "english": "영어",
        "수학": "수학",
        "math": "수학",
        "프로그래밍": "프로그래밍",
        "programming": "프로그래밍",
    }
    return 별칭.get(비교값, 분류.strip())


def main():

    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    행들 = 읽기(설정["파일"])
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    입력과목 = input("\n찾을 과목명을 입력하세요: ")
    if 과목별_데이터_찾기(남김, 입력과목):
        과목별_데이터_출력하기(남김, 입력과목, 설정)
        과목별_공부시간_그래프_그리기(남김, 입력과목)
    else:
        print("해당하는 데이터가 없습니다.")


if __name__ == "__main__":
    main()
