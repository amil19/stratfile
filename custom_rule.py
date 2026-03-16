import pandas as pd
import altair as alt
import numpy as np

class RulePerformancePlotter:
    def __init__(
        self,
        df: pd.DataFrame,
        target: str,
        rule_str: str,
        x_col: str,
        main_title: str,
        subtitle: str,
        x_lower_bound: str = None,
        x_upper_bound: str = None,
        parse_format: str = "%b %Y",
        axis_date_format: str = "%b %Y"
    ):
        self.df = df.copy()
        self.target = target
        self.rule_str = rule_str
        self.x_col = x_col
        self.main_title = main_title
        self.subtitle = subtitle
        self.axis_date_format = axis_date_format

        self.chart_width = 800
        self.chart_height = 400
        self.primary_font = "Helvetica Neue, Helvetica, Arial, sans-serif"

        self.color_scale = {
            'Declined Population': '#D93636',
            'Full Population': '#A0A0A0',
            'Approved Population': '#4076A6',
        }

        self.annotation_font_size = 11
        self.axis_label_font_size = 11

        self.overall_avg = self.df[self.target].mean()
        self._preprocess_data()
        self._set_out_of_time_bounds(x_lower_bound, x_upper_bound, parse_format)

    def _preprocess_data(self):
        self.df[self.x_col] = pd.to_datetime(self.df[self.x_col])
        df_full = self.df.groupby(self.x_col)[self.target].mean().reset_index().assign(Population='Full Population')
        is_approved = self.df.query(self.rule_str)
        df_approved = is_approved.groupby(self.x_col)[self.target].mean().reset_index().assign(Population='Approved Population')
        is_declined = self.df[~self.df.index.isin(is_approved.index)]
        df_declined = is_declined.groupby(self.x_col)[self.target].mean().reset_index().assign(Population='Declined Population')
        self.plot_df = pd.concat([df_full, df_approved, df_declined]).reset_index(drop=True)
        self.plot_df.rename(columns={self.target: 'Target_Rate'}, inplace=True)

    def _set_out_of_time_bounds(self, lower, upper, format_str):
        self.out_of_time_lines = []
        self.out_of_time_text = None
        if lower and upper:
            lower_ts = pd.to_datetime(lower, format=format_str).timestamp()
            upper_ts = pd.to_datetime(upper, format=format_str).timestamp()
            self.out_of_time_lines = [lower_ts, upper_ts]
            self.out_of_time_text = (lower_ts + upper_ts) / 2

    def create_plot(self):
        title = alt.TitleParams(
            text=self.main_title,
            subtitle=self.subtitle,
            font=self.primary_font,
            fontSize=20,
            fontWeight='bold',
            anchor='middle',
            dy=-15
        )

        base = alt.Chart(self.plot_df, width=self.chart_width, height=self.chart_height).encode(
            x=alt.X(f'{self.x_col}:T', axis=alt.Axis(format=self.axis_date_format, grid=False, labelFontSize=self.axis_label_font_size, title='', domainColor='#E0E0E0')),
            y=alt.Y('Target_Rate:Q', axis=alt.Axis(format='%', title='', labelFontSize=self.axis_label_font_size, domain=False, ticks=False), scale=alt.Scale(domain=[0, 0.6])),
        )

        lines = base.mark_line(strokeWidth=2.5).encode(
            color=alt.Color('Population', scale=alt.Scale(domain=list(self.color_scale.keys()), range=list(self.color_scale.values())), legend=None)
        )

        points = base.mark_circle(size=25, opacity=1).encode(
            color=alt.Color('Population', scale=alt.Scale(domain=list(self.color_scale.keys()), range=list(self.color_scale.values())), legend=None)
        )

        unique_dates = sorted(self.plot_df[self.x_col].unique())
        anchor_date = unique_dates[int(len(unique_dates) * 0.65)]
        label_df = self.plot_df[self.plot_df[self.x_col] == anchor_date].copy()

        # Instead of dynamic dy which is causing issues in .encode(), we use standard text marks
        labels = alt.Chart(label_df).mark_text(
            align='center',
            fontSize=self.annotation_font_size,
            font=self.primary_font,
            fontWeight='bold',
            dy=15 # Default dy in mark_text instead of encode
        ).encode(
            x=alt.X(f'{self.x_col}:T'),
            y=alt.Y('Target_Rate:Q'),
            text='Population',
            color=alt.Color('Population', scale=alt.Scale(domain=list(self.color_scale.keys()), range=list(self.color_scale.values())))
        )

        avg_line = alt.Chart(pd.DataFrame({'Target_Rate': [self.overall_avg]})).mark_rule(strokeDash=[4, 4], color='black', strokeWidth=2).encode(y='Target_Rate:Q')

        final_chart = alt.layer(lines, points, labels, avg_line).resolve_scale(y='shared')

        return final_chart.properties(title=title, background='white').configure_view(stroke=None).configure_axis(grid=False)