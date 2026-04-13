"""
Visualization service for generating charts and visualizations.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import plotly.express as px
import plotly.graph_objects as go
from pandas.api.types import is_numeric_dtype
from pathlib import Path
from datetime import datetime
from typing import Optional, List


class VisualizationService:
    """Service for generating data visualizations."""

    @staticmethod
    def _ensure_column_exists(df: pd.DataFrame, column: str, role: str) -> None:
        if column not in df.columns:
            raise ValueError(f"{role} column '{column}' was not found in the dataset")

    @staticmethod
    def _ensure_numeric_column(df: pd.DataFrame, column: str, role: str) -> None:
        if not is_numeric_dtype(df[column]):
            raise ValueError(f"{role} column '{column}' must contain numeric values for this chart")

    @staticmethod
    def _ensure_categorical_column(df: pd.DataFrame, column: str, role: str) -> None:
        if is_numeric_dtype(df[column]):
            raise ValueError(f"{role} column '{column}' must be a text or category column for this chart")
    
    def __init__(self, output_dir: str = "./visualizations"):
        """
        Initialize visualization service.
        
        Args:
            output_dir: Directory to save visualization files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def _generate_filename(self, chart_type: str, title: str) -> str:
        """
        Generate unique filename for chart.
        
        Args:
            chart_type: Type of chart
            title: Chart title
            
        Returns:
            Filename with timestamp
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        clean_title = "".join(c for c in title if c.isalnum() or c in (' ', '_')).strip().replace(' ', '_')
        return f"{timestamp}_{chart_type}_{clean_title[:30]}.html"
    
    def create_bar_chart(
        self,
        df: pd.DataFrame,
        x_column: str,
        y_column: str,
        title: str = "Bar Chart",
        color: Optional[str] = None
    ) -> str:
        """
        Create interactive bar chart using Plotly.
        
        Args:
            df: Pandas DataFrame
            x_column: Column for X-axis
            y_column: Column for Y-axis
            title: Chart title
            color: Optional column for colors
            
        Returns:
            Path to saved HTML chart (relative URL path)
        """
        try:
            self._ensure_column_exists(df, x_column, 'X')
            self._ensure_column_exists(df, y_column, 'Y')
            self._ensure_numeric_column(df, y_column, 'Y')

            plot_df = df[[x_column, y_column]].copy()
            plot_df[y_column] = pd.to_numeric(plot_df[y_column], errors='coerce')
            plot_df = plot_df.dropna(subset=[x_column, y_column])
            if plot_df.empty:
                raise ValueError('Bar chart could not be generated because the selected columns do not contain any usable rows')

            fig = px.bar(
                plot_df,
                x=x_column,
                y=y_column,
                color=color,
                title=title,
                labels={x_column: "Category", y_column: "Value"}
            )
            
            filename = self._generate_filename("bar", title)
            filepath = self.output_dir / filename
            
            fig.write_html(str(filepath))
            
            # Return a relative URL path that can be used to access the file via the /charts mount
            return f"/charts/{filename}"
        
        except Exception as e:
            raise ValueError(f"Error creating bar chart: {str(e)}")
    
    def create_line_chart(
        self,
        df: pd.DataFrame,
        x_column: str,
        y_columns: List[str],
        title: str = "Line Chart"
    ) -> str:
        """
        Create interactive line chart using Plotly.
        
        Args:
            df: Pandas DataFrame
            x_column: Column for X-axis
            y_columns: List of columns for Y-axis (multiple lines)
            title: Chart title
            
        Returns:
            Path to saved HTML chart
        """
        try:
            self._ensure_column_exists(df, x_column, 'X')
            if not y_columns:
                raise ValueError('Line chart requires at least one Y series column')
            for y_col in y_columns:
                self._ensure_column_exists(df, y_col, 'Y')
                self._ensure_numeric_column(df, y_col, 'Y')

            line_df = df[[x_column] + y_columns].copy()
            for y_col in y_columns:
                line_df[y_col] = pd.to_numeric(line_df[y_col], errors='coerce')
            line_df = line_df.dropna(subset=y_columns, how='all')
            if line_df.empty:
                raise ValueError('Line chart could not be generated because the selected columns do not contain any usable numeric rows')

            fig = go.Figure()
            
            # Sort by x_column if possible
            try:
                df_sorted = line_df.sort_values(by=x_column)
            except Exception:
                df_sorted = line_df
            
            for y_col in y_columns:
                series_df = df_sorted[[x_column, y_col]].dropna()
                if series_df.empty:
                    continue
                fig.add_trace(go.Scatter(
                    x=series_df[x_column],
                    y=series_df[y_col],
                    mode='lines+markers',
                    name=y_col,
                    line=dict(width=2)
                ))

            if not fig.data:
                raise ValueError('Line chart could not be generated because none of the selected Y series contain plottable numeric values')
            
            fig.update_layout(
                title=title,
                xaxis_title=x_column,
                yaxis_title="Value",
                hovermode='x unified'
            )
            
            filename = self._generate_filename("line", title)
            filepath = self.output_dir / filename
            
            fig.write_html(str(filepath))
            
            # Return a relative URL path that can be used to access the file via the /charts mount
            return f"/charts/{filename}"
        
        except Exception as e:
            raise ValueError(f"Error creating line chart: {str(e)}")
    
    def create_pie_chart(
        self,
        df: pd.DataFrame,
        values_column: str,
        names_column: str,
        title: str = "Pie Chart"
    ) -> str:
        """
        Create interactive pie chart using Plotly.
        
        Args:
            df: Pandas DataFrame
            values_column: Column with numeric values
            names_column: Column with category names
            title: Chart title
            
        Returns:
            Path to saved HTML chart
        """
        try:
            self._ensure_column_exists(df, names_column, 'Category')
            self._ensure_column_exists(df, values_column, 'Value')
            self._ensure_categorical_column(df, names_column, 'Category')

            values_series = pd.to_numeric(df[values_column], errors='coerce')
            if values_series.isna().all():
                raise ValueError(f"Value column '{values_column}' must contain numeric values for a pie chart")

            chart_df = pd.DataFrame({
                'category': df[names_column].astype(str).str.strip(),
                'value': values_series
            }).dropna()
            chart_df = chart_df[chart_df['category'] != '']

            if chart_df.empty:
                raise ValueError("No valid category/value pairs available for the pie chart")

            aggregated = chart_df.groupby('category', as_index=False)['value'].sum()
            aggregated = aggregated.sort_values('value', ascending=False)

            if len(aggregated) > 10:
                top_categories = aggregated.head(9)
                others_value = aggregated.iloc[9:]['value'].sum()
                aggregated = pd.concat(
                    [
                        top_categories,
                        pd.DataFrame([{'category': 'Others', 'value': others_value}])
                    ],
                    ignore_index=True
                )

            fig = px.pie(
                aggregated,
                values='value',
                names='category',
                title=title,
                hole=0.15
            )
            fig.update_traces(textposition='inside', textinfo='percent+label')
            fig.update_layout(margin=dict(t=60, l=20, r=20, b=20))
            
            filename = self._generate_filename("pie", title)
            filepath = self.output_dir / filename
            
            fig.write_html(str(filepath))
            
            return f"/charts/{filename}"
        
        except Exception as e:
            raise ValueError(f"Error creating pie chart: {str(e)}")
    
    def create_histogram(
        self,
        df: pd.DataFrame,
        column: str,
        title: str = "Histogram",
        nbins: int = 30
    ) -> str:
        """
        Create interactive histogram using Plotly.
        
        Args:
            df: Pandas DataFrame
            column: Column to visualize
            title: Chart title
            nbins: Number of bins
            
        Returns:
            Path to saved HTML chart
        """
        try:
            fig = px.histogram(
                df,
                x=column,
                nbins=nbins,
                title=title,
                labels={column: "Value"}
            )
            
            filename = self._generate_filename("histogram", title)
            filepath = self.output_dir / filename
            
            fig.write_html(str(filepath))
            
            # Return a relative URL path that can be used to access the file via the /charts mount
            return f"/charts/{filename}"
        
        except Exception as e:
            raise ValueError(f"Error creating histogram: {str(e)}")
    
    def create_scatter_chart(
        self,
        df: pd.DataFrame,
        x_column: str,
        y_column: str,
        title: str = "Scatter Plot",
        color: Optional[str] = None,
        size: Optional[str] = None
    ) -> str:
        """
        Create interactive scatter plot using Plotly.
        
        Args:
            df: Pandas DataFrame
            x_column: Column for X-axis
            y_column: Column for Y-axis
            title: Chart title
            color: Optional column for colors
            size: Optional column for marker size
            
        Returns:
            Path to saved HTML chart
        """
        try:
            fig = px.scatter(
                df,
                x=x_column,
                y=y_column,
                color=color,
                size=size,
                title=title,
                labels={x_column: x_column, y_column: y_column}
            )
            
            filename = self._generate_filename("scatter", title)
            filepath = self.output_dir / filename
            
            fig.write_html(str(filepath))
            
            # Return a relative URL path that can be used to access the file via the /charts mount
            return f"/charts/{filename}"
        
        except Exception as e:
            raise ValueError(f"Error creating scatter chart: {str(e)}")
    
    def create_box_plot(
        self,
        df: pd.DataFrame,
        y_column: str,
        x_column: Optional[str] = None,
        title: str = "Box Plot"
    ) -> str:
        """
        Create interactive box plot using Plotly.
        
        Args:
            df: Pandas DataFrame
            y_column: Column for Y-axis
            x_column: Optional column for grouping
            title: Chart title
            
        Returns:
            Path to saved HTML chart
        """
        try:
            fig = px.box(
                df,
                y=y_column,
                x=x_column,
                title=title
            )
            
            filename = self._generate_filename("boxplot", title)
            filepath = self.output_dir / filename
            
            fig.write_html(str(filepath))
            
            # Return a relative URL path that can be used to access the file via the /charts mount
            return f"/charts/{filename}"
        
        except Exception as e:
            raise ValueError(f"Error creating box plot: {str(e)}")
    
    def create_heatmap(
        self,
        df: pd.DataFrame,
        title: str = "Correlation Heatmap"
    ) -> str:
        """
        Create correlation heatmap using Plotly.
        
        Args:
            df: Pandas DataFrame (should contain only numeric columns)
            title: Chart title
            
        Returns:
            Path to saved HTML chart
        """
        try:
            # Select numeric columns
            numeric_df = df.select_dtypes(include=[np.number])
            
            if numeric_df.shape[1] < 2:
                raise ValueError("Need at least 2 numeric columns")
            
            corr_matrix = numeric_df.corr()
            
            fig = px.imshow(
                corr_matrix,
                labels=dict(color="Correlation"),
                x=corr_matrix.columns,
                y=corr_matrix.columns,
                color_continuous_scale='RdBu',
                zmin=-1,
                zmax=1,
                title=title
            )
            
            filename = self._generate_filename("heatmap", title)
            filepath = self.output_dir / filename
            
            fig.write_html(str(filepath))
            
            # Return a relative URL path that can be used to access the file via the /charts mount
            return f"/charts/{filename}"
        
        except Exception as e:
            raise ValueError(f"Error creating heatmap: {str(e)}")
    
    def create_distribution_plot(
        self,
        df: pd.DataFrame,
        column: str,
        title: str = "Distribution"
    ) -> str:
        """
        Create distribution plot using Plotly.
        
        Args:
            df: Pandas DataFrame
            column: Column to analyze
            title: Chart title
            
        Returns:
            Path to saved HTML chart
        """
        try:
            fig = px.histogram(
                df,
                x=column,
                nbins=50,
                title=title,
                marginal="box"
            )
            
            filename = self._generate_filename("distribution", title)
            filepath = self.output_dir / filename
            
            fig.write_html(str(filepath))
            
            return str(filepath)
        
        except Exception as e:
            raise ValueError(f"Error creating distribution plot: {str(e)}")
