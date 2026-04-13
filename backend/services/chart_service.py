"""
Chart service for automatic chart generation and management.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict, List, Optional
import os


class ChartService:
    """Service for automatically generating charts from datasets."""

    def __init__(self, output_dir: str = "./static/charts"):
        """
        Initialize chart service.

        Args:
            output_dir: Directory to save chart images
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Set matplotlib style
        plt.style.use('default')
        sns.set_palette("husl")

    def _get_top_categorical_column(self, df: pd.DataFrame) -> Optional[str]:
        """Get the categorical column with most unique values for bar chart."""
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        if len(categorical_cols) == 0:
            return None

        # Find column with most unique values (but not too many)
        best_col = None
        max_unique = 0
        for col in categorical_cols:
            unique_count = df[col].nunique()
            if 2 <= unique_count <= 20 and unique_count > max_unique:
                max_unique = unique_count
                best_col = col

        return best_col

    def _get_numeric_columns_for_trend(self, df: pd.DataFrame) -> List[str]:
        """Get numeric columns suitable for line chart."""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        return list(numeric_cols[:3])  # Take first 3 numeric columns

    def _get_pie_chart_data(self, df: pd.DataFrame) -> Optional[tuple]:
        """Get data for pie chart (values and names)."""
        categorical_cols = df.select_dtypes(include=['object', 'category']).columns
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        if len(categorical_cols) == 0 or len(numeric_cols) == 0:
            return None

        # Use first categorical and first numeric column
        names_col = categorical_cols[0]
        values_col = numeric_cols[0]

        # Group by categorical column and sum numeric values
        grouped = df.groupby(names_col)[values_col].sum().reset_index()
        grouped = grouped.nlargest(10, values_col)  # Top 10 categories

        return values_col, names_col, grouped

    def generate_automatic_charts(self, df: pd.DataFrame, dataset_id: int) -> List[str]:
        """
        Automatically generate charts for a dataset.

        Args:
            df: Pandas DataFrame
            dataset_id: Dataset ID for filename uniqueness

        Returns:
            List of chart file paths
        """
        chart_paths = []

        try:
            # 1. Bar Chart - Top categorical column
            cat_col = self._get_top_categorical_column(df)
            if cat_col:
                path = self._create_bar_chart(df, cat_col, dataset_id)
                if path:
                    chart_paths.append(path)

            # 2. Line Chart - Numeric trends
            numeric_cols = self._get_numeric_columns_for_trend(df)
            if len(numeric_cols) >= 2:
                path = self._create_line_chart(df, numeric_cols, dataset_id)
                if path:
                    chart_paths.append(path)

            # 3. Pie Chart - Distribution
            pie_data = self._get_pie_chart_data(df)
            if pie_data:
                path = self._create_pie_chart(df, *pie_data, dataset_id)
                if path:
                    chart_paths.append(path)

        except Exception as e:
            print(f"Error generating automatic charts: {e}")

        return chart_paths

    def _create_bar_chart(self, df: pd.DataFrame, column: str, dataset_id: int) -> Optional[str]:
        """Create bar chart for categorical column."""
        try:
            plt.figure(figsize=(10, 6))

            # Get top 10 categories
            top_categories = df[column].value_counts().head(10)

            bars = plt.bar(range(len(top_categories)), top_categories.values)
            plt.xticks(range(len(top_categories)), top_categories.index, rotation=45, ha='right')
            plt.title(f'Distribution of {column}')
            plt.xlabel(column)
            plt.ylabel('Count')

            # Add value labels on bars
            for bar, value in zip(bars, top_categories.values):
                plt.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                        f'{value}', ha='center', va='bottom')

            plt.tight_layout()

            filename = f"dataset_{dataset_id}_bar_{column}.png"
            filepath = self.output_dir / filename
            plt.savefig(filepath, dpi=100, bbox_inches='tight')
            plt.close()

            return f"/static/charts/{filename}"

        except Exception as e:
            print(f"Error creating bar chart: {e}")
            return None

    def _create_line_chart(self, df: pd.DataFrame, columns: List[str], dataset_id: int) -> Optional[str]:
        """Create line chart for numeric columns."""
        try:
            plt.figure(figsize=(12, 6))

            for col in columns:
                plt.plot(df.index[:min(100, len(df))], df[col][:min(100, len(df))],
                        label=col, marker='o', markersize=3)

            plt.title('Trends in Numeric Columns')
            plt.xlabel('Index')
            plt.ylabel('Value')
            plt.legend()
            plt.grid(True, alpha=0.3)

            plt.tight_layout()

            filename = f"dataset_{dataset_id}_line_trends.png"
            filepath = self.output_dir / filename
            plt.savefig(filepath, dpi=100, bbox_inches='tight')
            plt.close()

            return f"/static/charts/{filename}"

        except Exception as e:
            print(f"Error creating line chart: {e}")
            return None

    def _create_pie_chart(self, df: pd.DataFrame, values_col: str, names_col: str,
                         grouped_df: pd.DataFrame, dataset_id: int) -> Optional[str]:
        """Create pie chart for distribution."""
        try:
            plt.figure(figsize=(8, 8))

            plt.pie(grouped_df[values_col], labels=grouped_df[names_col],
                   autopct='%1.1f%%', startangle=90)
            plt.title(f'Distribution by {names_col}')
            plt.axis('equal')

            plt.tight_layout()

            filename = f"dataset_{dataset_id}_pie_{names_col}.png"
            filepath = self.output_dir / filename
            plt.savefig(filepath, dpi=100, bbox_inches='tight')
            plt.close()

            return f"/static/charts/{filename}"

        except Exception as e:
            print(f"Error creating pie chart: {e}")
            return None

    def generate_insights(self, df: pd.DataFrame) -> List[str]:
        """
        Generate simple AI insights from the dataset.

        Args:
            df: Pandas DataFrame

        Returns:
            List of insight strings
        """
        insights = []

        try:
            # Basic insights
            insights.append(f"📊 Dataset contains {len(df):,} rows and {len(df.columns)} columns")

            # Numeric insights
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                for col in numeric_cols[:3]:  # Top 3 numeric columns
                    try:
                        max_val = df[col].max()
                        min_val = df[col].min()
                        mean_val = df[col].mean()

                        insights.append(f"📈 {col}: Highest = {max_val:.2f}, Lowest = {min_val:.2f}, Average = {mean_val:.2f}")
                    except:
                        continue

            # Categorical insights
            cat_cols = df.select_dtypes(include=['object']).columns
            if len(cat_cols) > 0:
                for col in cat_cols[:2]:  # Top 2 categorical columns
                    try:
                        top_value = df[col].mode().iloc[0] if len(df[col].mode()) > 0 else "N/A"
                        unique_count = df[col].nunique()

                        insights.append(f"🏷️ {col}: Most common = '{top_value}', {unique_count} unique values")
                    except:
                        continue

            # Missing values insight
            total_missing = df.isnull().sum().sum()
            if total_missing > 0:
                missing_pct = (total_missing / (len(df) * len(df.columns))) * 100
                insights.append(f"⚠️ {total_missing:,} missing values ({missing_pct:.1f}% of total data)")

            # Duplicate rows insight
            duplicates = df.duplicated().sum()
            if duplicates > 0:
                insights.append(f"🔄 {duplicates:,} duplicate rows found")

            # Data quality insights
            if len(insights) < 3:
                insights.append("✅ Dataset appears to be clean with good data quality")

        except Exception as e:
            insights.append(f"Error generating insights: {str(e)}")

        return insights