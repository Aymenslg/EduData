import pandas as pd
import pytest
from backend.processing.data_normalizer import normalize_columns
from backend.processing.fusion_engine import merge_sources
from backend.processing.statistical_analyzer import analyze_dataframe

def test_normalize_columns():
    df = normalize_columns(pd.DataFrame({"Student Name": ["A"]}))
    assert list(df.columns) == ["student_name"]

def test_merge_sources():
    a = pd.DataFrame({"student_id": [1], "grade": [15]})
    b = pd.DataFrame({"student_id": [1], "course": ["Maths"]})
    result = merge_sources(a, b, "student_id")
    assert result.loc[0, "course"] == "Maths"

def test_merge_missing_key():
    with pytest.raises(ValueError):
        merge_sources(pd.DataFrame({"a":[1]}), pd.DataFrame({"b":[1]}), "id")

def test_analyze_educational_metrics_and_quality():
    result = analyze_dataframe(pd.DataFrame({
        "note_sur_20": [10, 16, 25],
        "taux_presence_pct": [80, 100, None],
        "devoirs_realises_pct": [50, 75, 100],
    }))
    assert result["rows"] == 3
    assert result["educational_metrics"]["note_sur_20"]["mean"] == 13
    assert result["educational_metrics"]["note_sur_20"]["invalid_count"] == 1
    assert result["columns"]["taux_presence_pct"]["missing_count"] == 1
    assert result["warnings"]

def test_analyze_empty_table_is_json_safe():
    result = analyze_dataframe(pd.DataFrame({"note_sur_20": pd.Series(dtype=float)}))
    assert result["rows"] == 0
    assert result["numeric_statistics"]["note_sur_20"]["mean"] is None
