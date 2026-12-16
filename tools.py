import pandas as pd


def _check_column(df, column):
    if column not in df.columns:
        return {"error": f"Колонка '{column}' не найдена. Доступны: {list(df.columns)}"}
    return None


def get_column_stats(df, column):
    """Базовая статистика по колонке: тип, пропуски, уникальные, min/max/mean для чисел."""
    err = _check_column(df, column)
    if err:
        return err
    s = df[column]
    result = {
        "column": column,
        "dtype": str(s.dtype),
        "total": len(s),
        "missing": int(s.isna().sum()),
        "missing_pct": round(s.isna().mean() * 100, 2),
        "unique": int(s.nunique()),
    }
    numeric = pd.to_numeric(s, errors="coerce")
    if numeric.notna().sum() > 0:
        result.update({
            "min": float(numeric.min()),
            "max": float(numeric.max()),
            "mean": round(float(numeric.mean()), 2),
            "non_numeric_count": int(s.notna().sum() - numeric.notna().sum()),
        })
    return result


def check_missing(df, column):
    """Пропуски в колонке + примеры строк."""
    err = _check_column(df, column)
    if err:
        return err
    mask = df[column].isna()
    return {
        "column": column,
        "missing_count": int(mask.sum()),
        "missing_pct": round(mask.mean() * 100, 2),
        "examples": df[mask].head(5).to_dict(orient="records"),
    }


def check_duplicates(df, columns):
    """Дубликаты по указанным колонкам."""
    for c in columns:
        err = _check_column(df, c)
        if err:
            return err
    mask = df.duplicated(subset=columns, keep=False)
    return {
        "columns": columns,
        "duplicate_rows": int(mask.sum()),
        "examples": df[mask].head(10).to_dict(orient="records"),
    }


def check_range(df, column, min_value=None, max_value=None):
    """Значения вне диапазона (только для чисел)."""
    err = _check_column(df, column)
    if err:
        return err
    s = pd.to_numeric(df[column], errors="coerce")
    mask = pd.Series(False, index=df.index)
    if min_value is not None:
        mask |= s < min_value
    if max_value is not None:
        mask |= s > max_value
    return {
        "column": column,
        "range": [min_value, max_value],
        "out_of_range_count": int(mask.sum()),
        "examples": df[mask].head(5).to_dict(orient="records"),
    }


def check_format(df, column, pattern):
    """Несоответствие regex-формату (только для непустых значений)."""
    err = _check_column(df, column)
    if err:
        return err
    try:
        mask = df[column].notna() & ~df[column].astype(str).str.match(pattern)
    except Exception as e:
        return {"error": f"Некорректный regex '{pattern}': {e}"}
    return {
        "column": column,
        "pattern": pattern,
        "mismatch_count": int(mask.sum()),
        "examples": df[mask].head(5).to_dict(orient="records"),
    }


def check_domain(df, column, allowed_values):
    """Значения вне допустимого списка."""
    err = _check_column(df, column)
    if err:
        return err
    mask = df[column].notna() & ~df[column].isin(allowed_values)
    return {
        "column": column,
        "allowed": allowed_values,
        "invalid_count": int(mask.sum()),
        "examples": df[mask].head(5).to_dict(orient="records"),
    }


def check_type_consistency(df, column, expected_type="numeric"):
    """Проверяет, что непустые значения соответствуют ожидаемому типу.
    Ищет текст в числовой колонке или не-даты в датовой.
    """
    err = _check_column(df, column)
    if err:
        return err
    s = df[column].dropna()
    if expected_type == "numeric":
        coerced = pd.to_numeric(s, errors="coerce")
        bad = s[coerced.isna()]
    elif expected_type == "datetime":
        coerced = pd.to_datetime(s, errors="coerce")
        bad = s[coerced.isna()]
    else:
        return {"error": f"Неизвестный expected_type: {expected_type}"}
    return {
        "column": column,
        "expected_type": expected_type,
        "bad_count": int(len(bad)),
        "examples": bad.head(5).to_dict(),
    }


def get_sample_rows(df, n=5):
    """Первые N строк для контекста."""
    return df.head(n).to_dict(orient="records")