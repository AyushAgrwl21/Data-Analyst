"""
Data cleaning agent — handles missing values, duplicates, dtypes, and outliers.

Uses pandas for transformations and scikit-learn for imputation and outlier detection.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_datetime64_any_dtype, is_numeric_dtype
from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer

from app.schemas.cleaning import CleaningAction, CleaningResult, CleaningSummary

logger = logging.getLogger(__name__)

_DATETIME_PARSE_THRESHOLD = 0.8
_OUTLIER_CONTAMINATION = 0.05
_IQR_MULTIPLIER = 1.5


@dataclass
class _CleaningState:
    """Mutable tracking state during a cleaning run."""

    actions: list[CleaningAction] = field(default_factory=list)
    duplicates_removed: int = 0
    outliers_handled: int = 0
    columns_type_corrected: list[str] = field(default_factory=list)


class DataCleaningAgent:
    """Cleans a pandas DataFrame and produces a summary with a quality score."""

    def clean(self, dataframe: pd.DataFrame, dataset_id: str) -> tuple[pd.DataFrame, CleaningResult]:
        """
        Run the full cleaning pipeline on a DataFrame.

        Returns:
            Tuple of (cleaned DataFrame, structured CleaningResult).
        """
        logger.info(
            "Cleaning dataset_id=%s shape=(%d, %d)",
            dataset_id,
            dataframe.shape[0],
            dataframe.shape[1],
        )

        state = _CleaningState()
        working = dataframe.copy()
        original_row_count = int(working.shape[0])
        missing_before = int(working.isna().sum().sum())

        working = self._remove_duplicates(working, state)
        working = self._correct_dtypes(working, state)
        working = self._handle_outliers(working, state)
        working = self._impute_missing_values(working, state)

        missing_after = int(working.isna().sum().sum())
        cleaned_row_count = int(working.shape[0])

        quality_score = self._compute_quality_score(
            dataframe=dataframe,
            cleaned=working,
            duplicates_removed=state.duplicates_removed,
            missing_before=missing_before,
            missing_after=missing_after,
            outliers_handled=state.outliers_handled,
        )

        summary = CleaningSummary(
            original_row_count=original_row_count,
            cleaned_row_count=cleaned_row_count,
            duplicates_removed=state.duplicates_removed,
            missing_values_before=missing_before,
            missing_values_after=missing_after,
            outliers_handled=state.outliers_handled,
            columns_type_corrected=state.columns_type_corrected,
            actions=state.actions,
        )

        result = CleaningResult(
            dataset_id=dataset_id,
            cleaned_file_path="",
            quality_score=round(quality_score, 2),
            summary=summary,
        )

        logger.info(
            "Cleaning complete dataset_id=%s quality_score=%.2f rows=%d→%d",
            dataset_id,
            quality_score,
            original_row_count,
            cleaned_row_count,
        )

        return working, result

    def clean_and_save(
        self,
        dataframe: pd.DataFrame,
        dataset_id: str,
        output_dir: Path,
    ) -> tuple[pd.DataFrame, CleaningResult]:
        """Clean a DataFrame and persist the result as CSV."""
        cleaned, result = self.clean(dataframe, dataset_id)

        output_dir.mkdir(parents=True, exist_ok=True)
        cleaned_path = output_dir / f"cleaned_{dataset_id}.csv"
        cleaned.to_csv(cleaned_path, index=False)

        updated_result = result.model_copy(update={"cleaned_file_path": str(cleaned_path)})
        logger.info("Saved cleaned dataset to %s", cleaned_path)
        return cleaned, updated_result

    def _remove_duplicates(
        self,
        dataframe: pd.DataFrame,
        state: _CleaningState,
    ) -> pd.DataFrame:
        before = int(dataframe.shape[0])
        deduped = dataframe.drop_duplicates(keep="first")
        removed = before - int(deduped.shape[0])

        if removed > 0:
            state.duplicates_removed = removed
            state.actions.append(
                CleaningAction(
                    column=None,
                    action="removed_duplicates",
                    detail=f"Removed {removed} duplicate row(s)",
                    affected_count=removed,
                )
            )

        return deduped

    def _correct_dtypes(
        self,
        dataframe: pd.DataFrame,
        state: _CleaningState,
    ) -> pd.DataFrame:
        corrected = dataframe.copy()

        for column in corrected.columns:
            series = corrected[column]
            if is_datetime64_any_dtype(series.dtype) or is_numeric_dtype(series.dtype):
                continue

            if is_bool_dtype(series.dtype):
                continue

            if self._is_mostly_numeric(series):
                converted = pd.to_numeric(series, errors="coerce")
                corrected[column] = converted
                state.columns_type_corrected.append(str(column))
                state.actions.append(
                    CleaningAction(
                        column=str(column),
                        action="converted_dtype",
                        detail="Converted column to numeric type",
                        affected_count=int(series.notna().sum()),
                    )
                )
                continue

            if self._is_mostly_datetime(series):
                converted = pd.to_datetime(series, errors="coerce", utc=False)
                corrected[column] = converted
                state.columns_type_corrected.append(str(column))
                state.actions.append(
                    CleaningAction(
                        column=str(column),
                        action="converted_dtype",
                        detail="Converted column to datetime type",
                        affected_count=int(series.notna().sum()),
                    )
                )

        return corrected

    def _handle_outliers(
        self,
        dataframe: pd.DataFrame,
        state: _CleaningState,
    ) -> pd.DataFrame:
        cleaned = dataframe.copy()
        total_handled = 0

        for column in cleaned.select_dtypes(include=[np.number]).columns:
            if pd.api.types.is_integer_dtype(cleaned[column].dtype):
                cleaned[column] = cleaned[column].astype("float64")

            series = cleaned[column].dropna()
            if len(series) < 10:
                continue

            feature_matrix = series.to_numpy().reshape(-1, 1)
            detector = IsolationForest(
                contamination=_OUTLIER_CONTAMINATION,
                random_state=42,
            )
            predictions = detector.fit_predict(feature_matrix)
            outlier_mask = predictions == -1
            outlier_count = int(outlier_mask.sum())

            if outlier_count == 0:
                continue

            q1 = float(series.quantile(0.25))
            q3 = float(series.quantile(0.75))
            iqr = q3 - q1
            lower = q1 - _IQR_MULTIPLIER * iqr
            upper = q3 + _IQR_MULTIPLIER * iqr

            outlier_indices = series.index[outlier_mask]
            capped = (
                cleaned.loc[outlier_indices, column]
                .astype("float64")
                .clip(lower=lower, upper=upper)
            )
            cleaned.loc[outlier_indices, column] = capped.to_numpy()

            total_handled += outlier_count
            state.actions.append(
                CleaningAction(
                    column=str(column),
                    action="capped_outliers",
                    detail=(
                        f"Capped {outlier_count} outlier(s) using IsolationForest + IQR bounds "
                        f"[{lower:.4f}, {upper:.4f}]"
                    ),
                    affected_count=outlier_count,
                )
            )

        state.outliers_handled = total_handled
        return cleaned

    def _impute_missing_values(
        self,
        dataframe: pd.DataFrame,
        state: _CleaningState,
    ) -> pd.DataFrame:
        imputed = dataframe.copy()

        numeric_columns = imputed.select_dtypes(include=[np.number]).columns.tolist()
        if numeric_columns:
            imputed, numeric_filled = self._impute_column_group(
                imputed,
                numeric_columns,
                strategy="median",
            )
            if numeric_filled > 0:
                state.actions.append(
                    CleaningAction(
                        column=None,
                        action="imputed_missing",
                        detail=f"Imputed {numeric_filled} missing numeric value(s) with median",
                        affected_count=numeric_filled,
                    )
                )

        categorical_columns = [
            column
            for column in imputed.columns
            if column not in numeric_columns
            and not is_datetime64_any_dtype(imputed[column].dtype)
        ]
        if categorical_columns:
            imputed, categorical_filled = self._impute_column_group(
                imputed,
                categorical_columns,
                strategy="most_frequent",
            )
            if categorical_filled > 0:
                state.actions.append(
                    CleaningAction(
                        column=None,
                        action="imputed_missing",
                        detail=(
                            f"Imputed {categorical_filled} missing categorical value(s) "
                            "with mode"
                        ),
                        affected_count=categorical_filled,
                    )
                )

        datetime_columns = [
            column
            for column in imputed.columns
            if column not in numeric_columns
            and is_datetime64_any_dtype(imputed[column].dtype)
        ]
        for column in datetime_columns:
            missing_count = int(imputed[column].isna().sum())
            if missing_count == 0:
                continue

            imputed[column] = imputed[column].ffill().bfill()
            filled = missing_count - int(imputed[column].isna().sum())
            if filled > 0:
                state.actions.append(
                    CleaningAction(
                        column=str(column),
                        action="imputed_missing",
                        detail=f"Imputed {filled} missing datetime value(s) via forward/back fill",
                        affected_count=filled,
                    )
                )

        return imputed

    def _impute_column_group(
        self,
        dataframe: pd.DataFrame,
        columns: list[str],
        strategy: str,
    ) -> tuple[pd.DataFrame, int]:
        missing_before = int(dataframe[columns].isna().sum().sum())
        if missing_before == 0:
            return dataframe, 0

        if strategy == "median":
            for column in columns:
                if pd.api.types.is_integer_dtype(dataframe[column].dtype):
                    dataframe[column] = dataframe[column].astype("float64")

        imputer = SimpleImputer(strategy=strategy)
        imputed_values = imputer.fit_transform(dataframe[columns])
        dataframe[columns] = imputed_values

        missing_after = int(dataframe[columns].isna().sum().sum())
        return dataframe, missing_before - missing_after

    def _is_mostly_numeric(self, series: pd.Series) -> bool:
        non_null = series.dropna().astype(str)
        if non_null.empty:
            return False
        converted = pd.to_numeric(non_null, errors="coerce")
        return converted.notna().sum() / len(non_null) >= _DATETIME_PARSE_THRESHOLD

    def _is_mostly_datetime(self, series: pd.Series) -> bool:
        non_null = series.dropna()
        if non_null.empty:
            return False
        parsed = pd.to_datetime(non_null, errors="coerce", utc=False)
        return parsed.notna().sum() / len(non_null) >= _DATETIME_PARSE_THRESHOLD

    def _compute_quality_score(
        self,
        *,
        dataframe: pd.DataFrame,
        cleaned: pd.DataFrame,
        duplicates_removed: int,
        missing_before: int,
        missing_after: int,
        outliers_handled: int,
    ) -> float:
        """
        Compute a 0–100 quality score based on the cleaned dataset state.

        Weights: completeness 40%, uniqueness 25%, type validity 20%, outlier penalty 15%.
        """
        total_cells = max(int(cleaned.shape[0] * cleaned.shape[1]), 1)
        total_rows = max(int(cleaned.shape[0]), 1)

        completeness = 1.0 - (missing_after / total_cells)
        uniqueness = 1.0 - (
            int(cleaned.duplicated().sum()) / total_rows
        )

        type_validity = self._type_validity_score(cleaned)

        outlier_ratio = outliers_handled / max(total_cells, 1)
        outlier_component = max(0.0, 1.0 - outlier_ratio * 10)

        base_score = (
            completeness * 0.40
            + uniqueness * 0.25
            + type_validity * 0.20
            + outlier_component * 0.15
        ) * 100

        improvement_bonus = 0.0
        if missing_before > 0:
            improvement_bonus += min(5.0, (missing_before - missing_after) / missing_before * 5)
        if duplicates_removed > 0:
            improvement_bonus += min(5.0, duplicates_removed / max(int(dataframe.shape[0]), 1) * 5)

        return min(100.0, base_score + improvement_bonus)

    def _type_validity_score(self, dataframe: pd.DataFrame) -> float:
        if dataframe.shape[1] == 0:
            return 1.0

        valid_columns = 0
        for column in dataframe.columns:
            series = dataframe[column]
            if is_numeric_dtype(series.dtype) or is_datetime64_any_dtype(series.dtype):
                valid_columns += 1
            elif is_bool_dtype(series.dtype) or series.dtype == "object":
                valid_columns += 1

        return valid_columns / dataframe.shape[1]
