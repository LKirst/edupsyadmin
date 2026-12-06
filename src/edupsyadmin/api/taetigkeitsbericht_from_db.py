import math
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Final

import pandas as pd

from edupsyadmin.api.managers import ClientsManager
from edupsyadmin.api.reports import TaetigkeitsberichtReport
from edupsyadmin.core.config import config
from edupsyadmin.core.logger import logger

SESSION_BRACKET_HIGH: Final[int] = 3
SESSION_BRACKET_LOW: Final[int] = 2
# working days/year for a 5-day week, before vacation
WORKING_DAYS_BASE: Final[int] = 251
_CLIENT_COLUMNS: Final[list[str]] = [
    "school",
    "keyword_taet_encr",
    "min_sessions",
    "n_sessions",
]
NO_KEY_LABEL: Final[str] = "_no_taetigkeit_key"

pd.set_option("display.precision", 1)


def _out_path(basename: Path, suffix: str) -> Path:
    """Build ``<basename>_<suffix>`` next to ``basename``."""
    return basename.with_name(f"{basename.name}_{suffix}")


def get_subcategories(category_key: str) -> list[str]:
    """
    Extract all hierarchical subcategories from a dot-separated category key.

    Example: 'a.b.c' -> ['a.b.c', 'a.b', 'a']
    """
    parts = category_key.split(".")
    return [".".join(parts[:i]) for i in range(len(parts), 0, -1)]


def add_categories_to_df(
    df: pd.DataFrame,
    category_colnm: str,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Process hierarchical categories and generate summary statistics.

    Clients without a (non-blank) category key are collected in an extra
    column named ``NO_KEY_LABEL`` so they appear in the summary as well.

    :param df: Frame with ``h_sessions``, ``n_sessions`` and the category column.
    :param category_colnm: Name of the column holding dot-separated keys.
    :return: The input frame joined with per-category hours, and the summary.
    """
    # Identify all unique categories and their superordinate parents
    keys = df[category_colnm].astype("string").str.strip().replace("", pd.NA)
    all_categories = {
        sub for key in keys.dropna().unique() for sub in get_subcategories(key)
    }
    sorted_categories = sorted(all_categories)
    # A row matches a category if its specific key starts with that category
    # (and is followed by a dot or is the exact key)
    membership = pd.DataFrame(
        {
            cat: (keys == cat).fillna(False) | keys.str.startswith(f"{cat}.", na=False)
            for cat in sorted_categories
        },
        index=df.index,
    ).astype(bool)

    # Rows without a key get their own column
    membership[NO_KEY_LABEL] = keys.isna().to_numpy()
    columns = [*sorted_categories, NO_KEY_LABEL]

    # For each category, create a column containing h_sessions if the row matches
    h_sessions = df["h_sessions"]
    categories_df = pd.DataFrame(
        {col: h_sessions.where(membership[col]) for col in columns},
    )

    # Create summary DataFrame
    summary = categories_df.describe()
    summary.loc["sum"] = categories_df.sum()

    # Add counts for session brackets
    n_sessions = pd.to_numeric(df["n_sessions"], errors="coerce")
    brackets = {
        "count_mt3_sessions": n_sessions > SESSION_BRACKET_HIGH,
        "count_2to3_sessions": n_sessions.between(
            SESSION_BRACKET_LOW, SESSION_BRACKET_HIGH
        ),
        "count_1_session": n_sessions == 1,
    }
    for label, flag in brackets.items():
        # Count members regardless of whether minutes are recorded.
        summary.loc[label] = membership.loc[flag].sum()

    return df.join(categories_df), summary


def summary_statistics_h_sessions(df: pd.DataFrame) -> pd.DataFrame:
    """Sum up Zeitstunden (h_sessions) per school and in total"""
    h_sessions = df.groupby("school")["h_sessions"].describe()
    h_sessions.loc[:, "sum"] = df.groupby("school")["h_sessions"].agg("sum")
    total = df["h_sessions"].describe()
    total["sum"] = df["h_sessions"].agg("sum")
    h_sessions.loc["all", :] = total
    return h_sessions


@dataclass(frozen=True)
class ActivitySummary:
    """Encapsulates all calculations for activity report statistics.

    :param wstd_spsy: Anrechnungsstunden Schulpsychologie (Wochenstunden,
        fractional values allowed).
    :param wstd_total: Total Wochenstunden of a full position.
    :param days_per_week: Working days per week.
    :param vacation_days: Vacation days per year.
    :param hours_per_week_std: Standard working hours per week.
    :param school_students: Number of students per school name.
    :param zstd_spsy_year_actual: Recorded hours per year, if known.
    :raises ValueError: If a parameter is outside its valid range.
    """

    wstd_spsy: float
    wstd_total: float = 23.0
    days_per_week: int = 5
    vacation_days: int = 30
    hours_per_week_std: float = 40.0
    school_students: dict[str, int] = field(default_factory=dict)
    zstd_spsy_year_actual: float | None = None

    def __post_init__(self) -> None:
        """Validate inputs so that derived properties never divide by zero."""
        if self.days_per_week <= 0:
            raise ValueError("days_per_week must be positive")
        if not math.isfinite(self.wstd_total) or self.wstd_total <= 0:
            raise ValueError("wstd_total must be a positive, finite number")
        if not math.isfinite(self.wstd_spsy) or self.wstd_spsy < 0:
            raise ValueError("wstd_spsy must be a non-negative, finite number")
        if not 0 <= self.vacation_days < WORKING_DAYS_BASE:
            raise ValueError(
                f"vacation_days must be in [0, {WORKING_DAYS_BASE}), "
                f"got {self.vacation_days}"
            )

    @property
    def work_days_per_year(self) -> int:
        """Total work days in a year after deducting vacation."""
        return WORKING_DAYS_BASE - self.vacation_days

    @property
    def work_weeks_per_year(self) -> float:
        """Total work weeks in a year."""
        return self.work_days_per_year / self.days_per_week

    @property
    def hours_per_day(self) -> float:
        """Standard working hours per day."""
        return self.hours_per_week_std / self.days_per_week

    @property
    def hours_per_year_total(self) -> float:
        """Total working hours in a year for a full position."""
        return self.hours_per_day * self.work_days_per_year

    @property
    def hours_per_wstd(self) -> float:
        """Hours per year corresponding to one 'Wochenstunde'."""
        return self.hours_per_year_total / self.wstd_total

    @property
    def target_hours_year(self) -> float:
        """Target working hours per year based on school psychology hours."""
        return self.hours_per_wstd * self.wstd_spsy

    @property
    def target_hours_week(self) -> float:
        """Target working hours per week."""
        return self.target_hours_year / self.work_weeks_per_year

    @property
    def n_students_all(self) -> int:
        """Total number of students across all schools."""
        return sum(self.school_students.values())

    @property
    def ratio_nstudents_wstd_spsy(self) -> float:
        """Ratio of students per Wochenstunde; ``nan`` if ``wstd_spsy`` is 0."""
        if self.wstd_spsy == 0:
            return float("nan")
        return self.n_students_all / self.wstd_spsy

    @property
    def zstd_spsy_week_actual(self) -> float | None:
        """Actual working hours per week based on recorded sessions."""
        if self.zstd_spsy_year_actual is None:
            return None
        return self.zstd_spsy_year_actual / self.work_weeks_per_year

    @property
    def perc_spsy_year_actual(self) -> float | None:
        """Percentage of target hours actually worked."""
        if self.zstd_spsy_year_actual is None or self.target_hours_year <= 0:
            return None
        return (self.zstd_spsy_year_actual / self.target_hours_year) * 100

    def to_dataframe(self) -> pd.DataFrame:
        """Convert the summary to a DataFrame for report generation.

        :return: Frame indexed by key with columns ``value`` and ``description``.
        """
        stats_data: dict[str, list[Any]] = {
            "wd_week": [self.days_per_week, "Arbeitstage/Woche"],
            "wd_year": [
                self.work_days_per_year,
                f"Arbeitstage/Jahr (abzgl. {self.vacation_days} Tage Urlaub)",
            ],
            "ww_year": [self.work_weeks_per_year, "Arbeitswochen/Jahr"],
            "zstd_week": [self.hours_per_week_std, "h/Woche"],
            "zstd_day": [self.hours_per_day, "h/Arbeitstag"],
            "zstd_year": [self.hours_per_year_total, "h/Jahr"],
            "wstd_total_target": [
                self.wstd_total,
                "Wstdn gesamt (Anrechn. + Unterr.)",
            ],
            "wstd_spsy": [self.wstd_spsy, "Wstdn Schulps. (Anrechn.)"],
            "zstd_spsy_1wstd_target": [
                self.hours_per_wstd,
                "h Arbeit/Jahr pro Wstd (Soll)",
            ],
            "zstd_spsy_year_target": [
                self.target_hours_year,
                "h Arbeit/Jahr für alle Wstd Schulps. (Soll)",
            ],
            "zstd_spsy_week_target": [
                self.target_hours_week,
                "h Arbeit/Woche für Wstd Schulps. (Soll)",
            ],
            "nstudents_all": [self.n_students_all, ""],
            "ratio_nstudents_wstd_spsy": [self.ratio_nstudents_wstd_spsy, ""],
        }

        # Sort school students by name for deterministic report layout
        for school_name in sorted(self.school_students):
            stats_data[f"nstudents_{school_name}"] = [
                self.school_students[school_name],
                "",
            ]

        if self.zstd_spsy_year_actual is not None:
            stats_data["zstd_spsy_year_actual"] = [self.zstd_spsy_year_actual, ""]
            stats_data["zstd_spsy_week_actual"] = [self.zstd_spsy_week_actual, ""]
            stats_data["perc_spsy_year_actual"] = [self.perc_spsy_year_actual, ""]

        return pd.DataFrame.from_dict(
            stats_data,
            orient="index",
            columns=["value", "description"],
        )


def wstd_in_zstd(wstd_spsy: float, wstd_total: float = 23.0) -> pd.DataFrame:
    """
    Create a dataframe of Wochenstunden and Zeitstunden for school psychology.
    """
    return ActivitySummary(wstd_spsy=wstd_spsy, wstd_total=wstd_total).to_dataframe()


def summary_statistics_wstd(
    wstd_spsy: float,
    wstd_total: float,
    zstd_spsy_year_actual: float,
    school_students: dict[str, int],
) -> pd.DataFrame:
    """Calculate Wochenstunden summary statistics."""
    return ActivitySummary(
        wstd_spsy=wstd_spsy,
        wstd_total=wstd_total,
        zstd_spsy_year_actual=zstd_spsy_year_actual,
        school_students=school_students,
    ).to_dataframe()


def create_taetigkeitsbericht_report(
    basename_out: Path,
    name: str,
    summary_wstd: pd.DataFrame,
    summary_categories: pd.DataFrame | None = None,
    summary_h_sessions: pd.DataFrame | None = None,
    report_date: date | None = None,
) -> None:
    report = TaetigkeitsberichtReport(name, report_date=report_date)
    report.build(
        basename_out.with_name(f"{basename_out.name}_report.pdf"),
        summary_wstd=summary_wstd,
        summary_h_sessions=summary_h_sessions,
        summary_categories=summary_categories,
    )


def taetigkeitsbericht(
    database_url: str,
    wstd_psy: float,
    out_basename: Path = Path("Taetigkeitsbericht_Out"),
    wstd_total: float = 23.0,
    name: str = "Schulpsychologie",
    report_date: date | None = None,
    academic_year: str | None = None,
) -> None:
    """
    Create a PDF for the Taetigkeitsbericht. This function assumes your db
    has the columns 'school', 'keyword_taet_encr', 'min_sessions' and 'n_sessions'
    and reads nstudents from the config.

    param wstd_psy [float]: Anrechnungsstunden in Wochenstunden
    param out_basename [Path]: base name for the output files.
        Defaults to "Taetigkeitsbericht_Out".
    param wstd_total [float]: total Wochstunden (depends on your school).
        Defaults to 23.
    param name [str]: name for the header of the pdf report.
        Defaults to "Schulpsychologie".
    param report_date [date]: date for the header of the pdf report.
        Defaults to date.today().
    param academic_year [str]: academic year to filter for.
        Defaults to None (all years or managed upstream).
    """

    # Only fetch required columns
    data = ClientsManager(database_url=database_url).get_clients_overview(
        columns=_CLIENT_COLUMNS,
        academic_years=[academic_year] if academic_year else None,
    )
    df = pd.DataFrame(data, columns=_CLIENT_COLUMNS)
    if df.empty:
        raise ValueError(f"No clients found (academic_year={academic_year!r}).")

    df["min_sessions"] = pd.to_numeric(df["min_sessions"], errors="coerce")
    df["h_sessions"] = df["min_sessions"] / 60.0

    df, summary_categories = add_categories_to_df(df, "keyword_taet_encr")
    n_uncategorized = int(
        df["keyword_taet_encr"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .isna()
        .sum()
    )
    if n_uncategorized:
        logger.info(
            "%d of %d clients have no keyword_taet_encr (counted in totals only).",
            n_uncategorized,
            len(df),
        )

    summary_categories.to_csv(_out_path(out_basename, "categories.csv"))
    logger.info("Category summary:\n%s", summary_categories)

    # Summary statistics for h_sessions
    summarystats_h_sessions = summary_statistics_h_sessions(df)
    summarystats_h_sessions.to_csv(_out_path(out_basename, "h_sessions.csv"))
    logger.info("Hours summary:\n%s", summarystats_h_sessions)

    zstd_spsy_year_actual = pd.to_numeric(summarystats_h_sessions.loc["all", "sum"])

    # Get student data from the config
    school_students_dict = {
        school.school_name: school.nstudents for school in config.school.values()
    }

    # Summary statistics for Wochenstunden
    summarystats_wstd = summary_statistics_wstd(
        wstd_psy,
        wstd_total,
        zstd_spsy_year_actual,
        school_students_dict,
    )
    summarystats_wstd.to_csv(_out_path(out_basename, "wstd.csv"))
    logger.info("WSTD summary:\n%s", summarystats_wstd)

    create_taetigkeitsbericht_report(
        out_basename,
        name,
        summarystats_wstd,
        summary_categories,
        summarystats_h_sessions,
        report_date=report_date,
    )
