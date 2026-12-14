from pathlib import Path

import config
import main
import pytest


# 공부시간을 선택하면 해당 설정을 반환하는지 확인한다.
def test_config_uses_study_time_settings(monkeypatch):
    monkeypatch.setattr(config, "사용할_도메인", "공부시간")
    설정 = config.설정()

    assert 설정["이름"] == "공부시간"
    assert 설정["파일"] == "data/공부시간.csv"
    assert 설정["날짜열"] == "날짜"
    assert 설정["분류열"] == "과목"
    assert 설정["수치열"] == "시간"
    assert 설정["단위"] == "분"
    assert 설정["최댓값"] == 600


# 등록되지 않은 도메인을 선택하면 FileNotFoundError가 발생하는지 확인한다.
def test_config_raises_file_not_found_error(monkeypatch):
    monkeypatch.setattr(config, "사용할_도메인", "")

    with pytest.raises(FileNotFoundError):
        config.설정()


# 정상 CSV를 읽으면 딕셔너리 목록을 반환하는지 확인한다.
def test_read_returns_rows_from_csv():
    경로 = Path(__file__).resolve().parent / "data" / "공부시간.csv"
    행들 = main.읽기(경로)

    assert isinstance(행들, list)
    assert 행들
    assert isinstance(행들[0], dict)
    assert {"날짜", "과목", "시간"} <= 행들[0].keys()


# 파일이 실제로 없는 경로에서 FileNotFoundError가 발생하는지 확인한다.
def test_read_raises_file_not_found_error(tmp_path):
    경로 = tmp_path / "missing.csv"
    assert not 경로.exists()

    with pytest.raises(FileNotFoundError):
        main.읽기(경로)


# 과목 별칭은 표준 이름으로, 그 외 과목은 앞뒤 공백만 제거되는지 확인한다.
@pytest.mark.parametrize(
    ("입력", "기대값"),
    [
        ("물 리", "물리"),
        ("English", "영어"),
        ("영 어", "영어"),
        ("math", "수학"),
        ("수학 ", "수학"),
        ("Programming", "프로그래밍"),
        ("  사회 과학  ", "사회 과학"),
    ],
)
def test_normalize_subject_aliases(입력, 기대값):
    assert main.표준화_분류(입력) == 기대값


# 잘못된 시간은 버리고, 경계값 0과 600은 남기는지 확인한다.
def test_cleaning_counts_invalid_rows_and_keeps_boundaries():
    설정 = {
        "날짜열": "날짜",
        "분류열": "과목",
        "수치열": "시간",
        "최댓값": 600,
    }
    행들 = [
        {"날짜": "2026-01-01", "과목": "English", "시간": "0"},
        {"날짜": "2026-01-02", "과목": "Programming", "시간": "600"},
        {"날짜": "2026-01-03", "과목": "수학", "시간": ""},
        {"날짜": "2026-01-04", "과목": "수학", "시간": "abc"},
        {"날짜": "2026-01-05", "과목": "수학", "시간": "-1"},
        {"날짜": "2026-01-06", "과목": "수학", "시간": "601"},
    ]

    남김, 버림 = main.정제(행들, 설정)

    assert 남김 == [
        ("2026-01-01", "영어", 0),
        ("2026-01-02", "프로그래밍", 600),
    ]
    assert 버림 == {
        "수치가 비어 있음": 1,
        "숫자가 아님": 1,
        "범위 밖": 2,
    }


# 분류별 합계·건수·최댓값과 전체 평균을 출력하는지 확인한다.
def test_analysis_prints_summary(capsys):
    남김 = [
        ("2026-01-01", "수학", 100),
        ("2026-01-02", "수학", 200),
        ("2026-01-03", "영어", 50),
    ]

    main.분석하고_출력하기(남김, {"단위": "분"})
    출력 = capsys.readouterr().out

    assert "[분류별 합계]" in 출력
    assert "[분류별 건수]" in 출력
    assert "[분류별 최댓값]" in 출력
    assert "300" in 출력
    assert "2 건" in 출력
    assert "200 분" in 출력
    assert "전체 평균: 116.7 분" in 출력


# 분석할 행이 없을 때 안내 문구를 출력하는지 확인한다.
def test_analysis_prints_message_when_no_rows(capsys):
    main.분석하고_출력하기([], {"단위": "분"})

    assert "전체 평균: 분석할 행이 없습니다" in capsys.readouterr().out


# 대소문자와 앞뒤 공백이 달라도 같은 과목의 정제 데이터만 찾는지 확인한다.
@pytest.mark.parametrize(
    ("입력과목", "기대과목"),
    [
        ("  mAtH  ", "수학"),
        (" ENGLISH ", "영어"),
        ("  pRoGrAmMiNg  ", "프로그래밍"),
        ("  sOcIaL sCiEnCe  ", "Social Science"),
    ],
)
def test_find_subject_ignores_case_and_outer_whitespace(입력과목, 기대과목):
    남김 = [
        ("2026-01-01", "수학", 100),
        ("2026-01-02", "영어", 50),
        ("2026-01-03", "프로그래밍", 60),
        ("2026-01-04", "Social Science", 70),
    ]

    assert main.과목별_데이터_찾기(남김, 입력과목) == [
        행 for 행 in 남김 if 행[1] == 기대과목
    ]


# 찾은 과목 데이터만 출력하고 존재하지 않는 과목은 안내하는지 확인한다.
def test_find_subject_prints_only_matching_data_or_not_found(capsys):
    남김 = [
        ("2026-01-01", "수학", 100),
        ("2026-01-02", "영어", 50),
    ]
    설정 = {"단위": "분"}

    main.과목별_데이터_출력하기(남김, "  MATH  ", 설정)
    출력 = capsys.readouterr().out
    assert "수학 데이터" in 출력
    assert "2026-01-01" in 출력
    assert "2026-01-02" not in 출력
    assert "영어" not in 출력

    main.과목별_데이터_출력하기(남김, "생물", 설정)
    assert "해당하는 데이터가 없습니다." in capsys.readouterr().out


# 해당 과목의 그래프를 파일로 저장하고, 데이터가 없을 때 안내하는지 확인한다.
def test_subject_study_time_chart_saves_file_and_handles_no_data(tmp_path, capsys):
    남김 = [
        ("2026-01-02", "수학", 120),
        ("2026-01-01", "수학", 90),
        ("2026-01-01", "영어", 60),
    ]

    그래프경로 = main.과목별_공부시간_그래프_그리기(
        남김, " MATH ", tmp_path
    )

    assert 그래프경로 == tmp_path / "수학_공부시간.png"
    assert 그래프경로.is_file()
    assert 그래프경로.stat().st_size > 0
    assert 그래프경로.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    assert "그래프 저장 위치:" in capsys.readouterr().out

    assert main.과목별_공부시간_그래프_그리기(
        남김, "생물", tmp_path
    ) is None
    assert "해당 과목의 그래프를 그릴 데이터가 없습니다." in (
        capsys.readouterr().out
    )
    assert not (tmp_path / "생물_공부시간.png").exists()