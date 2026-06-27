"""
Chat With Data agent — interprets questions and runs allow-listed pandas operations.

Security model:
  - Never uses eval/exec or dynamic code generation
  - LLM (optional) selects only from AllowedOperation enum + known column names
  - All column names validated against the dataframe schema before execution
"""

from __future__ import annotations

import logging
import re
from typing import Any

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field

from app.core.exceptions import DataProcessingError, DataValidationError
from app.schemas.chat import (
    AllowedOperation,
    ChatIntent,
    ChatQueryResponse,
    QueryPlan,
)
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)

_COLUMN_NAME_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_MAX_RESULT_ROWS = 100

_ANOMALY_KEYWORDS = ("anomal", "outlier", "unusual", "abnormal", "spike")
_TIME_KEYWORDS = ("monthly", "weekly", "daily", "yearly", "over time", "trend", "per month")
_HIGHEST_KEYWORDS = ("highest", "maximum", "max", "top", "most", "largest", "best")
_LOWEST_KEYWORDS = ("lowest", "minimum", "min", "smallest", "least", "worst")
_SUM_KEYWORDS = ("total", "sum", "revenue", "sales")
_MEAN_KEYWORDS = ("average", "mean", "avg")
_COUNT_KEYWORDS = ("count", "how many", "number of")

# Question concepts mapped to likely column name fragments
_CONCEPT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "region": ("region", "area", "territory", "state", "country", "city", "location", "market", "zone"),
    "sales": ("sales", "sale", "revenue", "amount", "turnover", "income", "price", "value", "total"),
    "time": ("date", "time", "month", "year", "day", "period", "week", "joined", "created", "timestamp"),
    "product": ("product", "item", "sku", "category", "department"),
    "customer": ("customer", "client", "user", "buyer", "account"),
}


class _GeminiQueryPlanPayload(BaseModel):
    """LLM output schema — mapped to allow-listed operations only."""

    intent: str
    operation: str
    group_column: str | None = None
    value_column: str | None = None
    date_column: str | None = None
    filter_value: str | None = None
    frequency: str = "monthly"
    limit: int = Field(default=10, ge=1, le=100)
    explanation: str = ""


CHAT_SYSTEM_PROMPT = """You are a data query planner. Given a dataset schema and a user question,
select ONE operation from the allow-list and identify column names from the schema ONLY.

Allowed operations:
- groupby_max, groupby_min, groupby_sum, groupby_mean, groupby_count
- time_series_sum, time_series_mean, time_series_count
- anomaly_iqr, anomaly_zscore
- filter_equals, sort_desc, describe, value_counts, head

Rules:
- Use ONLY column names provided in the schema
- Never suggest Python code or formulas
- For "highest/top/most" questions use groupby_max
- For monthly/weekly trends use time_series_sum or time_series_mean
- For anomaly/outlier questions use anomaly_iqr
- Return valid JSON matching the schema
"""


def build_chat_user_prompt(
    *,
    question: str,
    columns: list[str],
    dtypes: dict[str, str],
    numerical_columns: list[str],
    categorical_columns: list[str],
    datetime_columns: list[str],
) -> str:
    """Build the user prompt for Gemini query planning."""
    return (
        f"Question: {question}\n\n"
        f"Columns: {columns}\n"
        f"Dtypes: {dtypes}\n"
        f"Numerical: {numerical_columns}\n"
        f"Categorical: {categorical_columns}\n"
        f"Datetime: {datetime_columns}\n"
    )


class SafePandasExecutor:
    """Executes only pre-defined, allow-listed pandas operations."""

    def execute(self, dataframe: pd.DataFrame, plan: QueryPlan) -> tuple[pd.DataFrame, list[str]]:
        """Run a validated plan and return (result_df, columns_used)."""
        self._validate_columns(dataframe, plan)
        op = plan.operation

        dispatch: dict[AllowedOperation, Any] = {
            AllowedOperation.GROUPBY_MAX: self._groupby_agg,
            AllowedOperation.GROUPBY_MIN: self._groupby_agg,
            AllowedOperation.GROUPBY_SUM: self._groupby_agg,
            AllowedOperation.GROUPBY_MEAN: self._groupby_agg,
            AllowedOperation.GROUPBY_COUNT: self._groupby_agg,
            AllowedOperation.TIME_SERIES_SUM: self._time_series,
            AllowedOperation.TIME_SERIES_MEAN: self._time_series,
            AllowedOperation.TIME_SERIES_COUNT: self._time_series,
            AllowedOperation.ANOMALY_IQR: self._anomaly_iqr,
            AllowedOperation.ANOMALY_ZSCORE: self._anomaly_zscore,
            AllowedOperation.FILTER_EQUALS: self._filter_equals,
            AllowedOperation.SORT_DESC: self._sort_desc,
            AllowedOperation.DESCRIBE: self._describe,
            AllowedOperation.VALUE_COUNTS: self._value_counts,
            AllowedOperation.HEAD: self._head,
        }

        handler = dispatch.get(op)
        if handler is None:
            raise DataValidationError(
                "Unsupported operation",
                detail=f"Operation {op} is not allow-listed.",
            )

        try:
            return handler(dataframe, plan)
        except (KeyError, TypeError, ValueError) as exc:
            raise DataProcessingError(
                "Query execution failed",
                detail=str(exc),
            ) from exc

    def _validate_columns(self, dataframe: pd.DataFrame, plan: QueryPlan) -> None:
        valid = set(dataframe.columns.astype(str))
        for col in (
            plan.group_column,
            plan.value_column,
            plan.date_column,
        ):
            if col is not None:
                self._assert_column(col, valid)

    @staticmethod
    def _assert_column(name: str, valid: set[str]) -> None:
        if not _COLUMN_NAME_PATTERN.match(name):
            raise DataValidationError(
                "Invalid column name",
                detail=f"Column '{name}' contains disallowed characters.",
            )
        if name not in valid:
            raise DataValidationError(
                "Unknown column",
                detail=f"Column '{name}' does not exist in the dataset.",
            )

    def _groupby_agg(
        self, dataframe: pd.DataFrame, plan: QueryPlan
    ) -> tuple[pd.DataFrame, list[str]]:
        group_col = plan.group_column
        value_col = plan.value_column
        if not group_col or not value_col:
            raise DataValidationError(
                "Missing columns",
                detail="groupby operations require group_column and value_column.",
            )

        agg_map = {
            AllowedOperation.GROUPBY_MAX: "max",
            AllowedOperation.GROUPBY_MIN: "min",
            AllowedOperation.GROUPBY_SUM: "sum",
            AllowedOperation.GROUPBY_MEAN: "mean",
            AllowedOperation.GROUPBY_COUNT: "count",
        }
        agg_func = agg_map[plan.operation]
        grouped = (
            dataframe.groupby(group_col, dropna=False)[value_col]
            .agg(agg_func)
            .reset_index()
            .rename(columns={value_col: agg_func})
        )
        grouped = grouped.sort_values(by=agg_func, ascending=False).head(plan.limit)
        return grouped, [group_col, value_col]

    def _time_series(
        self, dataframe: pd.DataFrame, plan: QueryPlan
    ) -> tuple[pd.DataFrame, list[str]]:
        date_col = plan.date_column
        value_col = plan.value_column
        if not date_col:
            raise DataValidationError(
                "Missing date column",
                detail="Time series operations require date_column.",
            )

        freq_map = {
            "daily": "D",
            "weekly": "W",
            "monthly": "M",
            "yearly": "Y",
        }
        freq = freq_map.get(plan.frequency.lower(), "M")

        series = pd.to_datetime(dataframe[date_col], errors="coerce")
        working = dataframe.copy()
        working["_period"] = series.dt.to_period(freq).astype(str)

        if plan.operation == AllowedOperation.TIME_SERIES_COUNT:
            result = working.groupby("_period", dropna=False).size().reset_index(name="count")
            cols = [date_col]
        elif value_col:
            agg_func = "sum" if plan.operation == AllowedOperation.TIME_SERIES_SUM else "mean"
            result = (
                working.groupby("_period", dropna=False)[value_col]
                .agg(agg_func)
                .reset_index()
                .rename(columns={value_col: agg_func})
            )
            cols = [date_col, value_col]
        else:
            result = working.groupby("_period", dropna=False).size().reset_index(name="count")
            cols = [date_col]

        result = result.rename(columns={"_period": "period"}).head(plan.limit)
        return result, cols

    def _anomaly_iqr(
        self, dataframe: pd.DataFrame, plan: QueryPlan
    ) -> tuple[pd.DataFrame, list[str]]:
        value_col = plan.value_column or self._first_numeric(dataframe)
        if not value_col:
            raise DataValidationError(
                "No numeric column",
                detail="Anomaly detection requires a numerical column.",
            )

        series = pd.to_numeric(dataframe[value_col], errors="coerce")
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        mask = (series < lower) | (series > upper)
        result = dataframe.loc[mask].head(plan.limit).copy()
        result["_anomaly_score"] = (series.loc[mask] - series.mean()).abs()
        return result, [value_col]

    def _anomaly_zscore(
        self, dataframe: pd.DataFrame, plan: QueryPlan
    ) -> tuple[pd.DataFrame, list[str]]:
        value_col = plan.value_column or self._first_numeric(dataframe)
        if not value_col:
            raise DataValidationError(
                "No numeric column",
                detail="Anomaly detection requires a numerical column.",
            )

        series = pd.to_numeric(dataframe[value_col], errors="coerce")
        mean = series.mean()
        std = series.std()
        if std == 0 or np.isnan(std):
            return pd.DataFrame(columns=list(dataframe.columns)), [value_col]

        z_scores = ((series - mean) / std).abs()
        mask = z_scores >= 2.0
        result = dataframe.loc[mask].head(plan.limit).copy()
        result["_z_score"] = z_scores.loc[mask].round(3)
        return result, [value_col]

    def _filter_equals(
        self, dataframe: pd.DataFrame, plan: QueryPlan
    ) -> tuple[pd.DataFrame, list[str]]:
        group_col = plan.group_column or plan.value_column
        if not group_col or plan.filter_value is None:
            raise DataValidationError(
                "Missing filter parameters",
                detail="filter_equals requires group_column and filter_value.",
            )
        result = dataframe[dataframe[group_col].astype(str) == plan.filter_value].head(
            plan.limit
        )
        return result, [group_col]

    def _sort_desc(
        self, dataframe: pd.DataFrame, plan: QueryPlan
    ) -> tuple[pd.DataFrame, list[str]]:
        value_col = plan.value_column or self._first_numeric(dataframe)
        if not value_col:
            raise DataValidationError(
                "No sort column",
                detail="sort_desc requires a numerical value_column.",
            )
        result = dataframe.sort_values(by=value_col, ascending=False).head(plan.limit)
        return result, [value_col]

    def _describe(
        self, dataframe: pd.DataFrame, plan: QueryPlan
    ) -> tuple[pd.DataFrame, list[str]]:
        if plan.value_column:
            result = dataframe[[plan.value_column]].describe().reset_index()
            return result, [plan.value_column]
        numeric = dataframe.select_dtypes(include="number")
        if numeric.empty:
            raise DataValidationError(
                "No numeric columns",
                detail="describe requires at least one numerical column.",
            )
        return numeric.describe().reset_index(), list(numeric.columns)

    def _value_counts(
        self, dataframe: pd.DataFrame, plan: QueryPlan
    ) -> tuple[pd.DataFrame, list[str]]:
        group_col = plan.group_column or self._first_categorical(dataframe)
        if not group_col:
            raise DataValidationError(
                "No categorical column",
                detail="value_counts requires a categorical column.",
            )
        counts = dataframe[group_col].value_counts(dropna=False).head(plan.limit)
        result = counts.reset_index()
        result.columns = [group_col, "count"]
        return result, [group_col]

    def _head(
        self, dataframe: pd.DataFrame, plan: QueryPlan
    ) -> tuple[pd.DataFrame, list[str]]:
        return dataframe.head(plan.limit), list(dataframe.columns.astype(str))

    @staticmethod
    def _first_numeric(dataframe: pd.DataFrame) -> str | None:
        numeric = dataframe.select_dtypes(include="number").columns
        return str(numeric[0]) if len(numeric) else None

    @staticmethod
    def _first_categorical(dataframe: pd.DataFrame) -> str | None:
        for col in dataframe.columns:
            if dataframe[col].dtype == "object" or str(dataframe[col].dtype) == "category":
                return str(col)
        return None


class IntentInterpreter:
    """Maps natural-language questions to validated QueryPlan objects."""

    def interpret(
        self,
        question: str,
        dataframe: pd.DataFrame,
    ) -> QueryPlan:
        """Rule-based intent interpretation (offline / fallback)."""
        q = question.lower().strip()
        columns = [str(c) for c in dataframe.columns]
        numerical = list(dataframe.select_dtypes(include="number").columns.astype(str))
        categorical = [
            str(c)
            for c in dataframe.columns
            if c not in numerical and not pd.api.types.is_datetime64_any_dtype(dataframe[c])
        ]
        datetime_cols = [
            str(c)
            for c in dataframe.columns
            if pd.api.types.is_datetime64_any_dtype(dataframe[c])
            or self._looks_like_date(dataframe[c])
        ]

        group_col = self._find_column(q, categorical) or self._find_by_concept(q, categorical, "region", "product", "customer")
        value_col = self._find_column(q, numerical) or self._find_by_concept(q, numerical, "sales")
        date_col = self._find_column(q, datetime_cols) or self._find_by_concept(q, datetime_cols, "time")

        if not date_col:
            date_col = self._find_date_by_name(q, columns)

        if any(k in q for k in _ANOMALY_KEYWORDS):
            return QueryPlan(
                intent=ChatIntent.ANOMALY,
                operation=AllowedOperation.ANOMALY_IQR,
                value_column=value_col,
                limit=20,
                explanation="Detected anomaly/outlier intent",
            )

        if any(k in q for k in _TIME_KEYWORDS) or "monthly" in q or "month" in q:
            frequency = "monthly"
            if "week" in q:
                frequency = "weekly"
            elif "day" in q:
                frequency = "daily"
            elif "year" in q:
                frequency = "yearly"
            return QueryPlan(
                intent=ChatIntent.TIME_SERIES,
                operation=AllowedOperation.TIME_SERIES_SUM,
                date_column=date_col,
                value_column=value_col,
                frequency=frequency,
                limit=_MAX_RESULT_ROWS,
                explanation="Detected time-series aggregation intent",
            )

        if any(k in q for k in _HIGHEST_KEYWORDS):
            return QueryPlan(
                intent=ChatIntent.RANKING,
                operation=AllowedOperation.GROUPBY_MAX,
                group_column=group_col,
                value_column=value_col,
                limit=10,
                explanation="Detected ranking / maximum intent",
            )

        if any(k in q for k in _LOWEST_KEYWORDS):
            return QueryPlan(
                intent=ChatIntent.RANKING,
                operation=AllowedOperation.GROUPBY_MIN,
                group_column=group_col,
                value_column=value_col,
                limit=10,
                explanation="Detected minimum ranking intent",
            )

        if any(k in q for k in _SUM_KEYWORDS):
            return QueryPlan(
                intent=ChatIntent.AGGREGATION,
                operation=AllowedOperation.GROUPBY_SUM,
                group_column=group_col,
                value_column=value_col,
                limit=10,
                explanation="Detected sum aggregation intent",
            )

        if any(k in q for k in _MEAN_KEYWORDS):
            return QueryPlan(
                intent=ChatIntent.AGGREGATION,
                operation=AllowedOperation.GROUPBY_MEAN,
                group_column=group_col,
                value_column=value_col,
                limit=10,
                explanation="Detected mean aggregation intent",
            )

        if any(k in q for k in _COUNT_KEYWORDS):
            return QueryPlan(
                intent=ChatIntent.AGGREGATION,
                operation=AllowedOperation.VALUE_COUNTS,
                group_column=group_col,
                limit=10,
                explanation="Detected count intent",
            )

        if "show" in q or "display" in q:
            return QueryPlan(
                intent=ChatIntent.SUMMARY,
                operation=AllowedOperation.HEAD,
                limit=10,
                explanation="Default preview of dataset rows",
            )

        return QueryPlan(
            intent=ChatIntent.SUMMARY,
            operation=AllowedOperation.DESCRIBE,
            value_column=value_col,
            explanation="Fallback to column summary statistics",
        )

    def check_question_relevance(
        self,
        question: str,
        dataframe: pd.DataFrame,
        plan: QueryPlan,
    ) -> str | None:
        """Return a helpful message when the question references columns not in the dataset."""
        q = question.lower()
        columns = [str(c) for c in dataframe.columns]

        missing_concepts: list[str] = []
        for concept, keywords in _CONCEPT_KEYWORDS.items():
            if not any(k in q for k in keywords):
                continue
            if self._column_matches_concept(columns, concept):
                continue
            missing_concepts.append(concept)

        if missing_concepts:
            return (
                f"Your question mentions {', '.join(missing_concepts)}, but this dataset has no "
                f"matching columns. Available columns: {', '.join(columns)}. "
                f"Try rephrasing using those column names."
            )

        if plan.operation in (
            AllowedOperation.GROUPBY_MAX,
            AllowedOperation.GROUPBY_MIN,
            AllowedOperation.GROUPBY_SUM,
            AllowedOperation.GROUPBY_MEAN,
            AllowedOperation.GROUPBY_COUNT,
        ):
            if not plan.group_column or not plan.value_column:
                return (
                    f"I couldn't identify which columns to group and measure. "
                    f"Available columns: {', '.join(columns)}. "
                    f"Try: 'Which {columns[0]} has the highest {self._first_numeric_name(dataframe)}?'"
                )

        if plan.operation in (
            AllowedOperation.TIME_SERIES_SUM,
            AllowedOperation.TIME_SERIES_MEAN,
            AllowedOperation.TIME_SERIES_COUNT,
        ):
            if not plan.date_column:
                return (
                    f"No date/time column found for a trend question. "
                    f"Available columns: {', '.join(columns)}."
                )

        return None

    @staticmethod
    def _first_numeric_name(dataframe: pd.DataFrame) -> str:
        numeric = dataframe.select_dtypes(include="number").columns
        return str(numeric[0]) if len(numeric) else "value"

    @staticmethod
    def _column_matches_concept(columns: list[str], concept: str) -> bool:
        keywords = _CONCEPT_KEYWORDS.get(concept, ())
        for col in columns:
            col_lower = col.lower()
            if any(k in col_lower for k in keywords):
                return True
        return False

    @staticmethod
    def _find_by_concept(
        question: str,
        columns: list[str],
        *concepts: str,
    ) -> str | None:
        """Pick the best column for one or more semantic concepts."""
        keywords: list[str] = []
        for concept in concepts:
            keywords.extend(_CONCEPT_KEYWORDS.get(concept, ()))

        best_col: str | None = None
        best_score = 0
        for col in columns:
            col_lower = col.lower()
            score = sum(2 if k in col_lower else 0 for k in keywords)
            if score > best_score:
                best_score = score
                best_col = col
        return best_col if best_score > 0 else None

    def suggest_questions(self, dataframe: pd.DataFrame) -> list[str]:
        """Generate example questions tailored to the dataset schema."""
        columns = [str(c) for c in dataframe.columns]
        numerical = list(dataframe.select_dtypes(include="number").columns.astype(str))
        categorical = [
            str(c)
            for c in dataframe.columns
            if c not in numerical and not pd.api.types.is_datetime64_any_dtype(dataframe[c])
        ]
        datetime_cols = [
            str(c)
            for c in dataframe.columns
            if pd.api.types.is_datetime64_any_dtype(dataframe[c])
            or self._looks_like_date(dataframe[c])
        ]

        suggestions: list[str] = []

        if categorical and numerical:
            suggestions.append(
                f"Which {categorical[0]} has the highest {numerical[0]}?"
            )
        if datetime_cols and numerical:
            suggestions.append(f"Show monthly {numerical[0]} by {datetime_cols[0]}.")
        if numerical:
            suggestions.append(f"Find anomalies in {numerical[0]}.")
        if not suggestions:
            suggestions.append(f"Show the first 10 rows.")
            suggestions.append(f"Summarize column statistics.")
        return suggestions[:3]

    def payload_to_plan(
        self,
        payload: _GeminiQueryPlanPayload,
        dataframe: pd.DataFrame,
    ) -> QueryPlan:
        """Convert validated LLM payload to QueryPlan with allow-list enforcement."""
        try:
            operation = AllowedOperation(payload.operation)
        except ValueError as exc:
            raise DataValidationError(
                "Invalid LLM operation",
                detail=f"Operation '{payload.operation}' is not allow-listed.",
            ) from exc

        try:
            intent = ChatIntent(payload.intent)
        except ValueError:
            intent = ChatIntent.UNKNOWN

        plan = QueryPlan(
            intent=intent,
            operation=operation,
            group_column=payload.group_column,
            value_column=payload.value_column,
            date_column=payload.date_column,
            filter_value=payload.filter_value,
            frequency=payload.frequency,
            limit=min(payload.limit, _MAX_RESULT_ROWS),
            explanation=payload.explanation or "LLM-generated plan",
        )
        SafePandasExecutor()._validate_columns(dataframe, plan)
        return plan

    @staticmethod
    def _find_column(question: str, columns: list[str]) -> str | None:
        q = question.lower()
        tokens = set(re.findall(r"[a-z_]+", q))

        best_col: str | None = None
        best_score = 0

        for col in columns:
            col_lower = col.lower()
            normalized = col_lower.replace("_", " ")

            if normalized in q or col_lower in q:
                return col

            col_tokens = set(re.findall(r"[a-z_]+", col_lower))
            score = len(tokens & col_tokens)

            for token in tokens:
                if len(token) >= 3 and token in col_lower:
                    score += 2

            if score > best_score:
                best_score = score
                best_col = col

        return best_col if best_score > 0 else None

    @staticmethod
    def _find_date_by_name(question: str, columns: list[str]) -> str | None:
        date_hints = ("date", "time", "month", "year", "day", "joined", "created")
        for col in columns:
            if any(h in col.lower() for h in date_hints):
                return col
        return None

    @staticmethod
    def _looks_like_date(series: pd.Series) -> bool:
        if pd.api.types.is_datetime64_any_dtype(series):
            return True
        sample = series.dropna().astype(str).head(20)
        if sample.empty:
            return False
        if sample.str.contains(r"[-/]", regex=True).mean() < 0.5:
            return False
        parsed = pd.to_datetime(sample, errors="coerce")
        return parsed.notna().mean() >= 0.8


class ChatWithDataAgent:
    """Interprets questions, plans safe operations, executes, and formats answers."""

    def __init__(self, llm_service: LLMService | None = None) -> None:
        self._interpreter = IntentInterpreter()
        self._executor = SafePandasExecutor()
        self._llm = llm_service or LLMService()

    async def query(
        self,
        *,
        dataframe: pd.DataFrame,
        dataset_id: str,
        question: str,
        use_gemini: bool = False,
    ) -> ChatQueryResponse:
        """Answer a natural-language question about a dataset."""
        logger.info(
            "Chat query dataset_id=%s question=%r use_gemini=%s",
            dataset_id,
            question,
            use_gemini,
        )

        plan = await self._build_plan(question, dataframe, use_gemini=use_gemini)

        relevance_message = self._interpreter.check_question_relevance(question, dataframe, plan)
        if relevance_message:
            return ChatQueryResponse(
                dataset_id=dataset_id,
                question=question,
                intent=plan.intent,
                operation=plan.operation,
                answer=relevance_message,
                plan=plan,
                columns_used=[],
                row_count=0,
                data=[],
            )

        result_df, columns_used = self._executor.execute(dataframe, plan)
        data = self._serialize_rows(result_df)
        answer = self._format_answer(question, plan, result_df, columns_used)

        response = ChatQueryResponse(
            dataset_id=dataset_id,
            question=question,
            intent=plan.intent,
            operation=plan.operation,
            answer=answer,
            plan=plan,
            columns_used=columns_used,
            row_count=len(data),
            data=data,
        )
        logger.info(
            "Chat answer dataset_id=%s intent=%s operation=%s rows=%d",
            dataset_id,
            plan.intent,
            plan.operation,
            len(data),
        )
        return response

    async def _build_plan(
        self,
        question: str,
        dataframe: pd.DataFrame,
        *,
        use_gemini: bool,
    ) -> QueryPlan:
        if use_gemini:
            try:
                return await self._plan_with_llm(question, dataframe)
            except Exception as exc:
                logger.warning("LLM planning failed, using rules: %s", exc)

        return self._interpreter.interpret(question, dataframe)

    async def _plan_with_llm(self, question: str, dataframe: pd.DataFrame) -> QueryPlan:
        columns = [str(c) for c in dataframe.columns]
        numerical = list(dataframe.select_dtypes(include="number").columns.astype(str))
        categorical = [
            str(c)
            for c in dataframe.columns
            if c not in numerical and not pd.api.types.is_datetime64_any_dtype(dataframe[c])
        ]
        datetime_cols = [
            str(c)
            for c in dataframe.columns
            if pd.api.types.is_datetime64_any_dtype(dataframe[c])
            or IntentInterpreter._looks_like_date(dataframe[c])
        ]
        dtypes = {str(c): str(dataframe[c].dtype) for c in dataframe.columns}

        user_prompt = build_chat_user_prompt(
            question=question,
            columns=columns,
            dtypes=dtypes,
            numerical_columns=numerical,
            categorical_columns=categorical,
            datetime_columns=datetime_cols,
        )

        payload = await self._llm.generate_json(
            system_prompt=CHAT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=_GeminiQueryPlanPayload,
        )
        return self._interpreter.payload_to_plan(payload, dataframe)

    @staticmethod
    def _serialize_rows(dataframe: pd.DataFrame) -> list[dict[str, Any]]:
        if dataframe.empty:
            return []
        safe = dataframe.head(_MAX_RESULT_ROWS).copy()
        for col in safe.columns:
            if pd.api.types.is_datetime64_any_dtype(safe[col]):
                safe[col] = safe[col].astype(str)
        safe = safe.where(safe.notna(), None)
        records: list[dict[str, Any]] = safe.to_dict(orient="records")
        for row in records:
            for key, value in row.items():
                if isinstance(value, (np.integer, np.floating)):
                    row[key] = value.item()
                elif isinstance(value, np.bool_):
                    row[key] = bool(value)
        return records

    def _format_answer(
        self,
        question: str,
        plan: QueryPlan,
        result_df: pd.DataFrame,
        columns_used: list[str],
    ) -> str:
        if result_df.empty:
            return f"No results found for: {question}"

        if plan.operation == AllowedOperation.GROUPBY_MAX and len(result_df) >= 1:
            row = result_df.iloc[0]
            group_col = plan.group_column or columns_used[0]
            value_col = plan.value_column or columns_used[-1]
            agg_col = [c for c in result_df.columns if c != group_col][0]
            return (
                f"{row[group_col]} has the highest {value_col} "
                f"with {row[agg_col]:,.2g}."
            )

        if plan.operation in (
            AllowedOperation.ANOMALY_IQR,
            AllowedOperation.ANOMALY_ZSCORE,
        ):
            count = len(result_df)
            col = plan.value_column or columns_used[0]
            return f"Found {count} anomalous row(s) in '{col}' using {plan.operation.value}."

        if plan.operation in (
            AllowedOperation.TIME_SERIES_SUM,
            AllowedOperation.TIME_SERIES_MEAN,
            AllowedOperation.TIME_SERIES_COUNT,
        ):
            return (
                f"Time-series ({plan.frequency}) results with "
                f"{len(result_df)} period(s). See data for details."
            )

        if plan.operation == AllowedOperation.VALUE_COUNTS:
            top = result_df.iloc[0]
            col = plan.group_column or columns_used[0]
            return f"Top value for '{col}': {top[col]} ({top['count']} rows)."

        return f"Query returned {len(result_df)} row(s) for: {question}"
