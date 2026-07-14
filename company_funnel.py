"""
Company Funnel — Search & Discovery (Task 3)
----------------------------------------------
Computes a per-company hiring funnel (Job Viewed -> Applied -> Shortlisted ->
Interviewed -> Hired) with stage counts and stage-to-stage conversion rates,
and renders a funnel chart per company.

Swap `load_data()` for a real DB query / API call when ready — everything
downstream (funnel logic, chart) stays the same.
"""

import pandas as pd
import matplotlib.pyplot as plt

# ---- Config: define your funnel stages in order ----------------------------
FUNNEL_STAGES = ["Job Viewed", "Applied", "Shortlisted", "Interviewed", "Hired"]


def load_data(path: str = "company_funnel_dataset.csv") -> pd.DataFrame:
    """Load event-level data. One row = one candidate reaching one stage
    for one job. Replace this with a SQL/API pull in production."""
    df = pd.read_csv(path, parse_dates=["event_date"])
    return df


def build_funnel(df: pd.DataFrame) -> pd.DataFrame:
    """Collapse event-level data into per-company stage counts.

    A candidate 'reaches' a stage if they have a row at that stage or beyond.
    We count DISTINCT (job_id, candidate_id) pairs per stage per company.
    """
    stage_rank = {s: i for i, s in enumerate(FUNNEL_STAGES)}

    # For each candidate-job pair, find the furthest stage reached
    df["stage_rank"] = df["stage"].map(stage_rank)
    furthest = (
        df.dropna(subset=["stage_rank"])
        .sort_values("stage_rank")
        .groupby(["company_id", "company_name", "job_id", "candidate_id"])
        .agg(max_rank=("stage_rank", "max"))
        .reset_index()
    )

    rows = []
    for company_id, grp in furthest.groupby("company_id"):
        company_name = grp["company_name"].iloc[0]
        for stage, rank in stage_rank.items():
            # count candidates who reached AT LEAST this stage
            count = (grp["max_rank"] >= rank).sum()
            rows.append({"company_id": company_id, "company_name": company_name,
                          "stage": stage, "count": count})

    funnel = pd.DataFrame(rows)
    funnel["stage"] = pd.Categorical(funnel["stage"], categories=FUNNEL_STAGES, ordered=True)
    funnel = funnel.sort_values(["company_id", "stage"])

    # Conversion rate vs previous stage, and vs top of funnel
    funnel["conv_vs_prev_%"] = (
        funnel.groupby("company_id")["count"].pct_change().fillna(0) * 100 + 100
    ).round(1)
    funnel.loc[funnel["stage"] == FUNNEL_STAGES[0], "conv_vs_prev_%"] = 100.0

    funnel["conv_vs_top_%"] = funnel.groupby("company_id")["count"].transform(
        lambda s: (s / s.iloc[0] * 100).round(1)
    )

    return funnel.reset_index(drop=True)


def plot_funnel(funnel: pd.DataFrame, out_path: str = "company_funnel.png"):
    companies = funnel["company_name"].unique()
    fig, axes = plt.subplots(1, len(companies), figsize=(6 * len(companies), 5), squeeze=False)

    for ax, company in zip(axes[0], companies):
        sub = funnel[funnel["company_name"] == company]
        ax.barh(sub["stage"].astype(str), sub["count"], color="#4C72B0")
        ax.invert_yaxis()
        ax.set_title(f"{company} — Funnel")
        ax.set_xlabel("Candidates")
        for i, (count, pct) in enumerate(zip(sub["count"], sub["conv_vs_top_%"])):
            ax.text(count, i, f"  {count} ({pct}%)", va="center")

    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    print(f"Saved chart to {out_path}")


if __name__ == "__main__":
    data = load_data("company_funnel_dataset.csv")
    funnel = build_funnel(data)
    print(funnel.to_string(index=False))
    funnel.to_csv("company_funnel_output.csv", index=False)
    plot_funnel(funnel)
