"""
AI Assistant service for answering questions about datasets.
"""

import os
import re
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()


class AIAssistantService:
    """Service for AI-powered data query and analysis."""

    def __init__(self):
        """Initialize AI assistant service."""
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.ai_model = os.getenv("AI_MODEL", "gpt-3.5-turbo")
        self.openai_api_url = "https://api.openai.com/v1/chat/completions"

    def analyze_with_pandas(self, df: pd.DataFrame, question: str) -> Dict[str, Any]:
        """Answer question using dataset-aware logic and Pandas operations."""
        question_lower = question.lower().strip()
        result = {
            "method": "dataset",
            "response": "",
            "data": None,
        }

        try:
            prediction_result = self._predict_from_dataset(df, question)
            if prediction_result is not None:
                return prediction_result

            ranked_result = self._answer_ranked_question(df, question_lower)
            if ranked_result is not None:
                return ranked_result

            team_result = self._answer_team_question(df, question_lower)
            if team_result is not None:
                return team_result

            column_match_result = self._answer_column_specific_question(df, question_lower)
            if column_match_result is not None:
                return column_match_result

            if "average" in question_lower or "mean" in question_lower:
                numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
                averages = df[numeric_cols].mean().round(4).to_dict() if numeric_cols else {}
                result["response"] = f"Average values for numeric columns: {averages}"
                result["data"] = averages

            elif "total" in question_lower or "sum" in question_lower:
                numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
                totals = df[numeric_cols].sum().round(4).to_dict() if numeric_cols else {}
                result["response"] = f"Sum of numeric columns: {totals}"
                result["data"] = totals

            elif "maximum" in question_lower or ("max" in question_lower and "maximum" not in question_lower):
                numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
                maximums = df[numeric_cols].max().to_dict() if numeric_cols else {}
                result["response"] = f"Maximum values: {maximums}"
                result["data"] = maximums

            elif "minimum" in question_lower or ("min" in question_lower and "minimum" not in question_lower):
                numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
                minimums = df[numeric_cols].min().to_dict() if numeric_cols else {}
                result["response"] = f"Minimum values: {minimums}"
                result["data"] = minimums

            elif "count" in question_lower or "how many rows" in question_lower:
                result["response"] = f"The dataset contains {len(df)} rows and {len(df.columns)} columns."
                result["data"] = {"rows": len(df), "columns": len(df.columns)}

            elif "unique" in question_lower:
                unique_info = {col: int(df[col].nunique()) for col in df.columns}
                result["response"] = f"Unique values per column: {unique_info}"
                result["data"] = unique_info

            elif "missing" in question_lower or "null" in question_lower:
                missing_info = {col: int(df[col].isnull().sum()) for col in df.columns}
                result["response"] = f"Missing values by column: {missing_info}"
                result["data"] = missing_info

            elif "correlation" in question_lower or "relationship" in question_lower:
                numeric_df = df.select_dtypes(include=["number"])
                if numeric_df.shape[1] >= 2:
                    corr = numeric_df.corr().round(4)
                    strongest_pair = None
                    strongest_value = None
                    for i, left in enumerate(corr.columns):
                        for right in corr.columns[i + 1:]:
                            value = corr.loc[left, right]
                            if pd.notna(value) and (strongest_value is None or abs(value) > abs(strongest_value)):
                                strongest_pair = (left, right)
                                strongest_value = value
                    if strongest_pair:
                        result["response"] = (
                            f"The strongest numeric relationship is between {strongest_pair[0]} and {strongest_pair[1]} "
                            f"with correlation {strongest_value:.4f}."
                        )
                        result["data"] = {
                            "column_1": strongest_pair[0],
                            "column_2": strongest_pair[1],
                            "correlation": float(strongest_value),
                        }
                    else:
                        result["response"] = "There is not enough usable numeric data to compute correlations."
                else:
                    result["response"] = "At least two numeric columns are needed for correlation analysis."

            else:
                numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
                categorical_cols = df.select_dtypes(include=["object", "category"]).columns.tolist()
                result["response"] = (
                    f"Dataset overview: {len(df)} rows and {len(df.columns)} columns. "
                    f"Numeric columns: {numeric_cols}. Categorical columns: {categorical_cols}."
                )
                result["data"] = {
                    "shape": [len(df), len(df.columns)],
                    "columns": list(df.columns),
                    "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                }

            return result

        except Exception as e:
            return {
                "method": "dataset",
                "response": f"Error analyzing data: {str(e)}",
                "data": None,
            }

    def analyze_with_ai(self, df: pd.DataFrame, question: str, summary: Optional[str] = None) -> Dict[str, Any]:
        """Answer question using OpenAI API, with dataset fallback if the API call fails."""
        local_answer = self.analyze_with_pandas(df, question)

        if not self.openai_api_key:
            return local_answer

        try:
            if summary is None:
                summary = self.get_dataset_summary_for_ai(df)

            messages = [
                {
                    "role": "system",
                    "content": (
                        "You are a data analyst assistant. Answer only from the dataset context provided. "
                        "If the user asks for a prediction, provide a cautious forecast grounded in the dataset and mention assumptions. "
                        "Prefer exact counts from the dataset over vague summaries."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Dataset summary:\n{summary}\n\n"
                        f"Question: {question}\n\n"
                        f"Verified local dataset answer: {local_answer['response']}\n\n"
                        "Answer the user's question clearly and directly."
                    ),
                },
            ]

            headers = {
                "Authorization": f"Bearer {self.openai_api_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": self.ai_model,
                "messages": messages,
                "temperature": 0.2,
                "max_tokens": 400,
            }

            response = requests.post(self.openai_api_url, json=payload, headers=headers, timeout=45)
            if response.status_code == 200:
                ai_response = response.json()
                answer = ai_response["choices"][0]["message"]["content"]
                return {
                    "method": "ai",
                    "response": answer,
                    "data": local_answer.get("data"),
                }

            return local_answer

        except Exception:
            return local_answer

    def get_dataset_summary_for_ai(self, df: pd.DataFrame) -> str:
        """Generate a concise summary of dataset for AI context."""
        summary_parts = [
            f"Dataset Shape: {df.shape[0]} rows x {df.shape[1]} columns",
            f"Columns: {', '.join(df.columns)}",
            f"Data Types: {dict(df.dtypes)}",
            f"Memory Usage: {df.memory_usage(deep=True).sum() / 1024:.2f} KB",
            f"Missing Values: {df.isnull().sum().sum()}",
        ]

        numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
        if numeric_cols:
            summary_parts.append(f"Numeric Columns: {numeric_cols}")
            for col in numeric_cols[:5]:
                summary_parts.append(
                    f"  {col}: mean={df[col].mean():.2f}, min={df[col].min():.2f}, max={df[col].max():.2f}"
                )

        summary_parts.append(f"Sample Data:\n{df.head(3).to_string()}")
        return "\n".join(summary_parts)

    def _answer_ranked_question(self, df: pd.DataFrame, question_lower: str) -> Optional[Dict[str, Any]]:
        is_top_query = any(keyword in question_lower for keyword in ["most", "highest", "top", "maximum", "max"])
        is_bottom_query = any(keyword in question_lower for keyword in ["least", "lowest", "bottom", "minimum", "min"])
        if not (is_top_query or is_bottom_query):
            return None

        direction = "top" if is_top_query and not is_bottom_query else "bottom"

        win_result = self._answer_win_question(df, direction, question_lower)
        if win_result is not None:
            return win_result

        numeric_result = self._answer_numeric_ranking(df, direction, question_lower)
        if numeric_result is not None:
            return numeric_result

        categorical_result = self._answer_categorical_ranking(df, direction, question_lower)
        if categorical_result is not None:
            return categorical_result

        return None

    def _answer_win_question(self, df: pd.DataFrame, direction: str, question_lower: str) -> Optional[Dict[str, Any]]:
        if not any(keyword in question_lower for keyword in ["win", "won", "winner", "matches", "match"]):
            return None

        winner_column = None
        for column in df.columns:
            normalized = self._normalize_text(column)
            if normalized == "winner":
                winner_column = column
                break
        if winner_column is None:
            for column in df.columns:
                normalized = self._normalize_text(column)
                if "winner" in normalized and "toss" not in normalized and not pd.api.types.is_numeric_dtype(df[column]):
                    winner_column = column
                    break
        if winner_column is None:
            return None

        counts = df[winner_column].dropna().astype(str).str.strip()
        counts = counts[counts != ""]
        if counts.empty:
            return None

        counts = counts.value_counts()
        label = counts.index[-1] if direction == "bottom" else counts.index[0]
        count = int(counts.iloc[-1] if direction == "bottom" else counts.iloc[0])
        qualifier = "fewest" if direction == "bottom" else "most"

        return {
            "method": "dataset",
            "response": f"{label} has won the {qualifier} matches in the dataset, with {count} wins.",
            "data": {
                "column": winner_column,
                "label": label,
                "count": count,
                "top_counts": counts.head(5).to_dict(),
            },
        }

    def _answer_categorical_ranking(self, df: pd.DataFrame, direction: str, question_lower: str) -> Optional[Dict[str, Any]]:
        categorical_columns = [
            col for col in df.columns
            if not pd.api.types.is_numeric_dtype(df[col]) and df[col].dropna().shape[0] > 0
        ]
        if not categorical_columns:
            return None

        preferred_column = self._find_best_question_column(question_lower, categorical_columns)
        if preferred_column is None:
            return None

        series = df[preferred_column].dropna().astype(str).str.strip()
        series = series[series != ""]
        if series.empty:
            return None

        counts = series.value_counts()
        if counts.empty:
            return None

        label = counts.index[-1] if direction == "bottom" else counts.index[0]
        count = int(counts.iloc[-1] if direction == "bottom" else counts.iloc[0])
        qualifier = "least frequent" if direction == "bottom" else "most frequent"

        return {
            "method": "dataset",
            "response": f"In column '{preferred_column}', the {qualifier} value is '{label}' with {count} records.",
            "data": {
                "column": preferred_column,
                "label": label,
                "count": count,
                "top_counts": counts.head(5).to_dict(),
            },
        }

    def _answer_numeric_ranking(self, df: pd.DataFrame, direction: str, question_lower: str) -> Optional[Dict[str, Any]]:
        numeric_columns = [col for col in df.columns if pd.api.types.is_numeric_dtype(df[col])]
        if not numeric_columns:
            return None

        target_column = self._find_best_question_column(question_lower, numeric_columns)
        if target_column is None:
            return None

        numeric_series = pd.to_numeric(df[target_column], errors="coerce").dropna()
        if numeric_series.empty:
            return None

        value = float(numeric_series.min() if direction == "bottom" else numeric_series.max())
        qualifier = "lowest" if direction == "bottom" else "highest"
        return {
            "method": "dataset",
            "response": f"The {qualifier} value in '{target_column}' is {value:.2f}.",
            "data": {"column": target_column, "value": value},
        }

    def _find_best_question_column(self, question_lower: str, columns) -> Optional[str]:
        normalized_question = self._normalize_text(question_lower)
        question_tokens = set(normalized_question.split())
        best_column = None
        best_score = 0

        for column in columns:
            normalized_column = self._normalize_text(column)
            column_tokens = set(normalized_column.split())
            score = len(question_tokens & column_tokens)
            if normalized_column in normalized_question:
                score += 3
            if score > best_score:
                best_score = score
                best_column = column

        return best_column

    def _find_column_by_keywords(self, df: pd.DataFrame, keyword_groups, prefer_categorical: bool = False) -> Optional[str]:
        for column in df.columns:
            lower_col = column.lower()
            if prefer_categorical and pd.api.types.is_numeric_dtype(df[column]):
                continue
            for keywords in keyword_groups:
                if all(keyword in lower_col for keyword in keywords):
                    return column
        return None

    def _normalize_text(self, value: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()

    def _answer_team_question(self, df: pd.DataFrame, question_lower: str) -> Optional[Dict[str, Any]]:
        if "team" not in question_lower:
            return None

        team_columns = []
        for col in df.columns:
            lower_col = col.lower()
            if "team" not in lower_col:
                continue
            if "score" in lower_col:
                continue
            if pd.api.types.is_numeric_dtype(df[col]):
                continue
            team_columns.append(col)

        if not team_columns:
            return None

        unique_teams = set()
        for column in team_columns:
            unique_teams.update(
                value.strip()
                for value in df[column].dropna().astype(str)
                if value.strip()
            )

        if not unique_teams:
            return None

        sorted_teams = sorted(unique_teams)
        if "how many" in question_lower or "number of" in question_lower or "count" in question_lower:
            return {
                "method": "dataset",
                "response": (
                    f"There are {len(sorted_teams)} unique teams in the dataset: "
                    f"{', '.join(sorted_teams)}."
                ),
                "data": {"team_count": len(sorted_teams), "teams": sorted_teams},
            }

        if "list" in question_lower or "which" in question_lower or "what are" in question_lower:
            return {
                "method": "dataset",
                "response": f"The teams in the dataset are: {', '.join(sorted_teams)}.",
                "data": {"team_count": len(sorted_teams), "teams": sorted_teams},
            }

        return None

    def _answer_column_specific_question(self, df: pd.DataFrame, question_lower: str) -> Optional[Dict[str, Any]]:
        normalized_question = re.sub(r"[^a-z0-9]+", " ", question_lower)
        for column in df.columns:
            normalized_column = re.sub(r"[^a-z0-9]+", " ", column.lower()).strip()
            if normalized_column and normalized_column in normalized_question:
                if "how many" in question_lower or "number of" in question_lower or "count" in question_lower:
                    unique_values = sorted(
                        value.strip()
                        for value in df[column].dropna().astype(str)
                        if value.strip()
                    )
                    return {
                        "method": "dataset",
                        "response": (
                            f"Column '{column}' has {len(unique_values)} unique values: "
                            f"{', '.join(unique_values[:20])}"
                            + ("." if len(unique_values) <= 20 else ", and more.")
                        ),
                        "data": {"column": column, "unique_count": len(unique_values), "values": unique_values[:20]},
                    }
        return None

    def _is_prediction_question(self, question_lower: str) -> bool:
        keywords = [
            "predict",
            "prediction",
            "forecast",
            "estimate",
            "expected",
            "next value",
            "future",
            "next season",
            "next year",
            "going to",
            "gonna",
            "will win",
            "will be",
        ]
        has_future_year = bool(re.search(r"\b20\d{2}\b", question_lower))
        return any(keyword in question_lower for keyword in keywords) or has_future_year

    def _predict_from_dataset(self, df: pd.DataFrame, question: str) -> Optional[Dict[str, Any]]:
        question_lower = question.lower()
        if not self._is_prediction_question(question_lower):
            return None

        future_category_prediction = self._predict_future_category(df, question_lower)
        if future_category_prediction is not None:
            return future_category_prediction

        numeric_df = df.select_dtypes(include=["number"]).copy()
        if numeric_df.empty:
            return {
                "method": "dataset",
                "response": "I could not make a prediction because this dataset has no numeric columns.",
                "data": None,
            }

        target_column = None
        for column in numeric_df.columns:
            if column.lower() in question_lower:
                target_column = column
                break

        if target_column is None:
            target_column = numeric_df.columns[-1]

        series = pd.to_numeric(numeric_df[target_column], errors="coerce").dropna().reset_index(drop=True)
        if len(series) < 5:
            return {
                "method": "dataset",
                "response": (
                    f"I found the numeric column '{target_column}', but there are not enough valid rows "
                    "to produce a meaningful forecast."
                ),
                "data": {"target_column": target_column},
            }

        x = np.arange(len(series), dtype=float)
        slope, intercept = np.polyfit(x, series.values.astype(float), 1)
        next_index = float(len(series))
        prediction = float(slope * next_index + intercept)
        recent_average = float(series.tail(min(5, len(series))).mean())
        trend = "upward" if slope > 0 else "downward" if slope < 0 else "stable"

        return {
            "method": "dataset",
            "response": (
                f"A simple trend-based forecast for '{target_column}' gives a next-value estimate of {prediction:.2f}. "
                f"The recent average is {recent_average:.2f}, and the overall trend looks {trend}."
            ),
            "data": {
                "target_column": target_column,
                "predicted_next_value": prediction,
                "recent_average": recent_average,
                "trend_slope": float(slope),
            },
        }


    def _predict_future_category(self, df: pd.DataFrame, question_lower: str) -> Optional[Dict[str, Any]]:
        time_column = self._find_time_column(df)
        if time_column is None:
            return None

        target_column = None
        if any(keyword in question_lower for keyword in ["win", "winner", "won", "champion", "team"]):
            for column in df.columns:
                normalized = self._normalize_text(column)
                if normalized == "winner":
                    target_column = column
                    break
        if target_column is None:
            categorical_columns = [col for col in df.columns if not pd.api.types.is_numeric_dtype(df[col])]
            target_column = self._find_best_question_column(question_lower, categorical_columns)

        if target_column is None or pd.api.types.is_numeric_dtype(df[target_column]):
            return None

        frame = df[[time_column, target_column]].copy()
        frame = frame.dropna()
        if frame.empty:
            return None

        frame[target_column] = frame[target_column].astype(str).str.strip()
        frame = frame[frame[target_column] != ""]
        if frame.empty:
            return None

        grouped = frame.groupby([time_column, target_column]).size().unstack(fill_value=0).sort_index()
        if grouped.empty or grouped.shape[0] < 2:
            return None

        recent_window = grouped.tail(min(3, len(grouped)))
        weights = np.arange(1, len(recent_window) + 1)
        weighted_scores = recent_window.mul(weights, axis=0).sum(axis=0).sort_values(ascending=False)
        if weighted_scores.empty:
            return None

        best_label = weighted_scores.index[0]
        total_score = float(weighted_scores.sum())
        top_possibilities = weighted_scores.head(3)
        possibilities = [
            {
                "label": label,
                "probability": round(float(score) / total_score, 3) if total_score else 0.0,
            }
            for label, score in top_possibilities.items()
        ]

        available_periods = grouped.index.tolist()
        target_period = self._extract_future_period(question_lower)
        if target_period is None:
            if np.issubdtype(grouped.index.dtype, np.number):
                target_period = int(max(available_periods)) + 1
            else:
                target_period = "the next period"

        possibilities_text = ", ".join(
            f"{item['label']} ({item['probability'] * 100:.1f}%)" for item in possibilities
        )

        return {
            "method": "dataset",
            "response": (
                f"Based on historical patterns in '{target_column}' across '{time_column}', the most likely outcome for {target_period} is {best_label}. "
                f"This is a trend-based possibility, not a certainty. Top possibilities: {possibilities_text}."
            ),
            "data": {
                "time_column": time_column,
                "target_column": target_column,
                "predicted_label": best_label,
                "target_period": target_period,
                "possibilities": possibilities,
                "observed_periods": available_periods,
            },
        }

    def _find_time_column(self, df: pd.DataFrame) -> Optional[str]:
        preferred_names = ["season", "year", "date", "time"]
        for preferred in preferred_names:
            for column in df.columns:
                normalized = self._normalize_text(column)
                if normalized == preferred:
                    return column
        for column in df.columns:
            normalized = self._normalize_text(column)
            if any(keyword in normalized for keyword in preferred_names):
                return column
        return None

    def _extract_future_period(self, question_lower: str):
        match = re.search(r"\b(20\d{2})\b", question_lower)
        if match:
            return int(match.group(1))
        return None


class InsightGenerator:
    """Generate insights and recommendations from data analysis."""

    @staticmethod
    def generate_insights(df: pd.DataFrame) -> list:
        """Generate key insights from dataset."""
        insights = []

        missing_total = df.isnull().sum().sum()
        if missing_total > 0:
            missing_pct = (missing_total / (len(df) * len(df.columns))) * 100
            insights.append(f"Dataset has {missing_pct:.1f}% missing values that should be handled")

        duplicates = df.duplicated().sum()
        if duplicates > 0:
            insights.append(f"Found {duplicates} duplicate rows that may need to be removed")

        numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
        if numeric_cols:
            for col in numeric_cols:
                skewness = df[col].skew()
                if abs(skewness) > 1:
                    insights.append(f"Column '{col}' is highly skewed (skewness: {skewness:.2f})")

        categorical_cols = df.select_dtypes(include=["object"]).columns.tolist()
        if categorical_cols:
            for col in categorical_cols:
                unique_count = df[col].nunique()
                unique_pct = (unique_count / len(df)) * 100
                if unique_pct > 50:
                    insights.append(f"Column '{col}' has high cardinality ({unique_count} unique values)")

        return insights if insights else ["Dataset appears clean with no major issues detected"]
