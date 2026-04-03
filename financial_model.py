"""
3-Year Financial Projection Model
==================================
Generates income statement, balance sheet, cash flow projections
with interactive visual dashboard.
"""

import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import os
import json

# =============================================================================
# ASSUMPTIONS — Edit these to customize your model
# =============================================================================
ASSUMPTIONS = {
    "company_name": "My Company",
    
    # Revenue
    "base_year_revenue": 1_000_000,        # Current annual revenue
    "revenue_growth_rates": [0.25, 0.35, 0.30],  # Year 1, 2, 3 growth rates
    
    # Cost of Goods Sold (as % of revenue)
    "cogs_pct": [0.40, 0.38, 0.36],        # Improving margins over time
    
    # Operating Expenses (as % of revenue)
    "sga_pct": [0.20, 0.18, 0.16],         # Sales, General & Administrative
    "rnd_pct": [0.10, 0.10, 0.08],         # Research & Development
    "other_opex_pct": [0.05, 0.04, 0.03],  # Other operating expenses
    
    # Other
    "tax_rate": 0.21,                       # Corporate tax rate
    "depreciation_pct": 0.03,              # Depreciation as % of revenue
    "capex_pct": [0.05, 0.06, 0.05],      # Capital expenditure as % of revenue
    "working_capital_pct": 0.10,           # Net working capital as % of revenue
    
    # Balance Sheet (starting)
    "starting_cash": 500_000,
    "starting_debt": 200_000,
    "starting_equity": 800_000,
    "interest_rate": 0.05,                 # Interest on debt
    
    # Scenarios
    "scenarios": {
        "best": {"revenue_multiplier": 1.15, "cogs_adjustment": -0.02},
        "base": {"revenue_multiplier": 1.00, "cogs_adjustment": 0.00},
        "worst": {"revenue_multiplier": 0.80, "cogs_adjustment": 0.03},
    }
}


def build_income_statement(assumptions):
    """Build 3-year projected income statement."""
    years = ["Year 0\n(Base)", "Year 1", "Year 2", "Year 3"]
    
    revenue = [assumptions["base_year_revenue"]]
    for g in assumptions["revenue_growth_rates"]:
        revenue.append(revenue[-1] * (1 + g))
    
    cogs = [0] + [revenue[i+1] * assumptions["cogs_pct"][i] for i in range(3)]
    gross_profit = [0] + [revenue[i+1] - cogs[i+1] for i in range(3)]
    gross_margin = [0] + [gross_profit[i+1] / revenue[i+1] for i in range(3)]
    
    sga = [0] + [revenue[i+1] * assumptions["sga_pct"][i] for i in range(3)]
    rnd = [0] + [revenue[i+1] * assumptions["rnd_pct"][i] for i in range(3)]
    other = [0] + [revenue[i+1] * assumptions["other_opex_pct"][i] for i in range(3)]
    depreciation = [0] + [revenue[i+1] * assumptions["depreciation_pct"] for i in range(3)]
    
    total_opex = [0] + [sga[i+1] + rnd[i+1] + other[i+1] + depreciation[i+1] for i in range(3)]
    
    ebit = [0] + [gross_profit[i+1] - total_opex[i+1] for i in range(3)]
    ebit_margin = [0] + [ebit[i+1] / revenue[i+1] for i in range(3)]
    
    interest = [0] + [assumptions["starting_debt"] * assumptions["interest_rate"]] * 3
    ebt = [0] + [ebit[i+1] - interest[i+1] for i in range(3)]
    
    taxes = [0] + [max(0, ebt[i+1] * assumptions["tax_rate"]) for i in range(3)]
    net_income = [0] + [ebt[i+1] - taxes[i+1] for i in range(3)]
    net_margin = [0] + [net_income[i+1] / revenue[i+1] for i in range(3)]
    
    return {
        "years": years,
        "revenue": revenue,
        "cogs": cogs,
        "gross_profit": gross_profit,
        "gross_margin": gross_margin,
        "sga": sga,
        "rnd": rnd,
        "other_opex": other,
        "depreciation": depreciation,
        "total_opex": total_opex,
        "ebit": ebit,
        "ebit_margin": ebit_margin,
        "interest": interest,
        "ebt": ebt,
        "taxes": taxes,
        "net_income": net_income,
        "net_margin": net_margin,
    }


def build_cash_flow(income, assumptions):
    """Build projected cash flow statement."""
    capex = [0] + [income["revenue"][i+1] * assumptions["capex_pct"][i] for i in range(3)]
    
    wc_change = [0]
    for i in range(3):
        current_wc = income["revenue"][i+1] * assumptions["working_capital_pct"]
        prev_wc = income["revenue"][i] * assumptions["working_capital_pct"]
        wc_change.append(current_wc - prev_wc)
    
    operating_cf = [0] + [
        income["net_income"][i+1] + income["depreciation"][i+1] - wc_change[i+1]
        for i in range(3)
    ]
    
    investing_cf = [0] + [-capex[i+1] for i in range(3)]
    
    free_cash_flow = [0] + [operating_cf[i+1] + investing_cf[i+1] for i in range(3)]
    
    # Cumulative cash
    cash_balance = [assumptions["starting_cash"]]
    for i in range(3):
        cash_balance.append(cash_balance[-1] + free_cash_flow[i+1])
    
    return {
        "operating_cf": operating_cf,
        "capex": capex,
        "investing_cf": investing_cf,
        "wc_change": wc_change,
        "free_cash_flow": free_cash_flow,
        "cash_balance": cash_balance,
    }


def build_scenarios(assumptions):
    """Run best/base/worst case scenarios."""
    results = {}
    for name, adj in assumptions["scenarios"].items():
        scenario_assumptions = assumptions.copy()
        scenario_assumptions["revenue_growth_rates"] = [
            g * adj["revenue_multiplier"] for g in assumptions["revenue_growth_rates"]
        ]
        scenario_assumptions["cogs_pct"] = [
            c + adj["cogs_adjustment"] for c in assumptions["cogs_pct"]
        ]
        income = build_income_statement(scenario_assumptions)
        results[name] = {
            "revenue": income["revenue"],
            "net_income": income["net_income"],
            "net_margin": income["net_margin"],
        }
    return results


def create_dashboard(income, cash_flow, scenarios, assumptions):
    """Create interactive Plotly dashboard."""
    years_proj = ["Year 1", "Year 2", "Year 3"]
    years_all = ["Year 0", "Year 1", "Year 2", "Year 3"]
    
    fig = make_subplots(
        rows=3, cols=2,
        subplot_titles=(
            "Revenue & Growth", "Profitability Margins",
            "Income Breakdown", "Cash Flow",
            "Scenario Analysis — Revenue", "Scenario Analysis — Net Income"
        ),
        vertical_spacing=0.12,
        horizontal_spacing=0.10,
    )
    
    colors = {
        "revenue": "#2196F3",
        "profit": "#4CAF50", 
        "expense": "#FF5722",
        "cash": "#9C27B0",
        "best": "#4CAF50",
        "base": "#2196F3",
        "worst": "#FF5722",
    }
    
    # 1. Revenue & Growth
    fig.add_trace(go.Bar(
        x=years_proj, y=[income["revenue"][i] for i in range(1, 4)],
        name="Revenue", marker_color=colors["revenue"],
        text=[f"${v:,.0f}" for v in income["revenue"][1:]],
        textposition="outside",
    ), row=1, col=1)
    
    fig.add_trace(go.Scatter(
        x=years_proj,
        y=[g * 100 for g in assumptions["revenue_growth_rates"]],
        name="Growth Rate %", mode="lines+markers+text",
        text=[f"{g:.0%}" for g in assumptions["revenue_growth_rates"]],
        textposition="top center",
        line=dict(color=colors["profit"], width=3),
        yaxis="y2",
    ), row=1, col=1)
    
    # 2. Margins
    fig.add_trace(go.Scatter(
        x=years_proj, y=[m * 100 for m in income["gross_margin"][1:]],
        name="Gross Margin", mode="lines+markers",
        line=dict(color=colors["revenue"], width=3),
    ), row=1, col=2)
    
    fig.add_trace(go.Scatter(
        x=years_proj, y=[m * 100 for m in income["ebit_margin"][1:]],
        name="EBIT Margin", mode="lines+markers",
        line=dict(color=colors["profit"], width=3),
    ), row=1, col=2)
    
    fig.add_trace(go.Scatter(
        x=years_proj, y=[m * 100 for m in income["net_margin"][1:]],
        name="Net Margin", mode="lines+markers",
        line=dict(color=colors["cash"], width=3),
    ), row=1, col=2)
    
    # 3. Income Breakdown (Waterfall-style stacked bar)
    fig.add_trace(go.Bar(
        x=years_proj, y=[income["cogs"][i] for i in range(1, 4)],
        name="COGS", marker_color="#EF5350",
    ), row=2, col=1)
    
    fig.add_trace(go.Bar(
        x=years_proj, y=[income["sga"][i] for i in range(1, 4)],
        name="SG&A", marker_color="#FFA726",
    ), row=2, col=1)
    
    fig.add_trace(go.Bar(
        x=years_proj, y=[income["rnd"][i] for i in range(1, 4)],
        name="R&D", marker_color="#AB47BC",
    ), row=2, col=1)
    
    fig.add_trace(go.Bar(
        x=years_proj, y=[income["net_income"][i] for i in range(1, 4)],
        name="Net Income", marker_color=colors["profit"],
    ), row=2, col=1)
    
    fig.update_layout(barmode="stack")
    
    # 4. Cash Flow
    fig.add_trace(go.Bar(
        x=years_proj, y=[cash_flow["operating_cf"][i] for i in range(1, 4)],
        name="Operating CF", marker_color=colors["revenue"],
    ), row=2, col=2)
    
    fig.add_trace(go.Bar(
        x=years_proj, y=[cash_flow["free_cash_flow"][i] for i in range(1, 4)],
        name="Free Cash Flow", marker_color=colors["profit"],
    ), row=2, col=2)
    
    fig.add_trace(go.Scatter(
        x=years_all, y=cash_flow["cash_balance"],
        name="Cash Balance", mode="lines+markers",
        line=dict(color=colors["cash"], width=3),
    ), row=2, col=2)
    
    # 5. Scenario — Revenue
    for name, data in scenarios.items():
        fig.add_trace(go.Scatter(
            x=years_all, y=data["revenue"],
            name=f"{name.title()} Revenue",
            mode="lines+markers",
            line=dict(color=colors[name], width=2,
                      dash="dash" if name != "base" else "solid"),
        ), row=3, col=1)
    
    # 6. Scenario — Net Income
    for name, data in scenarios.items():
        fig.add_trace(go.Scatter(
            x=["Year 1", "Year 2", "Year 3"],
            y=data["net_income"][1:],
            name=f"{name.title()} Net Income",
            mode="lines+markers",
            line=dict(color=colors[name], width=2,
                      dash="dash" if name != "base" else "solid"),
        ), row=3, col=2)
    
    fig.update_layout(
        title=dict(
            text=f"<b>{assumptions['company_name']} — 3-Year Financial Projections</b>",
            font=dict(size=24),
        ),
        height=1200,
        width=1400,
        template="plotly_dark",
        showlegend=True,
        legend=dict(orientation="h", y=-0.05),
        font=dict(family="Inter, sans-serif", size=12),
    )
    
    return fig


def export_to_excel(income, cash_flow, scenarios, assumptions, filepath):
    """Export all projections to Excel."""
    years = ["Year 0 (Base)", "Year 1", "Year 2", "Year 3"]
    
    # Income Statement
    is_data = {
        "": years,
        "Revenue": [f"${v:,.0f}" for v in income["revenue"]],
        "COGS": ["—"] + [f"${v:,.0f}" for v in income["cogs"][1:]],
        "Gross Profit": ["—"] + [f"${v:,.0f}" for v in income["gross_profit"][1:]],
        "Gross Margin": ["—"] + [f"{v:.1%}" for v in income["gross_margin"][1:]],
        "SG&A": ["—"] + [f"${v:,.0f}" for v in income["sga"][1:]],
        "R&D": ["—"] + [f"${v:,.0f}" for v in income["rnd"][1:]],
        "Other OpEx": ["—"] + [f"${v:,.0f}" for v in income["other_opex"][1:]],
        "Depreciation": ["—"] + [f"${v:,.0f}" for v in income["depreciation"][1:]],
        "Total OpEx": ["—"] + [f"${v:,.0f}" for v in income["total_opex"][1:]],
        "EBIT": ["—"] + [f"${v:,.0f}" for v in income["ebit"][1:]],
        "EBIT Margin": ["—"] + [f"{v:.1%}" for v in income["ebit_margin"][1:]],
        "Interest": ["—"] + [f"${v:,.0f}" for v in income["interest"][1:]],
        "EBT": ["—"] + [f"${v:,.0f}" for v in income["ebt"][1:]],
        "Taxes": ["—"] + [f"${v:,.0f}" for v in income["taxes"][1:]],
        "Net Income": ["—"] + [f"${v:,.0f}" for v in income["net_income"][1:]],
        "Net Margin": ["—"] + [f"{v:.1%}" for v in income["net_margin"][1:]],
    }
    
    # Cash Flow
    cf_data = {
        "": years,
        "Operating Cash Flow": ["—"] + [f"${v:,.0f}" for v in cash_flow["operating_cf"][1:]],
        "CapEx": ["—"] + [f"${v:,.0f}" for v in cash_flow["capex"][1:]],
        "Working Capital Change": ["—"] + [f"${v:,.0f}" for v in cash_flow["wc_change"][1:]],
        "Free Cash Flow": ["—"] + [f"${v:,.0f}" for v in cash_flow["free_cash_flow"][1:]],
        "Cash Balance": [f"${v:,.0f}" for v in cash_flow["cash_balance"]],
    }
    
    with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
        pd.DataFrame(is_data).to_excel(writer, sheet_name="Income Statement", index=False)
        pd.DataFrame(cf_data).to_excel(writer, sheet_name="Cash Flow", index=False)
        
        # Assumptions
        assumptions_flat = {k: str(v) for k, v in assumptions.items()}
        pd.DataFrame(list(assumptions_flat.items()), columns=["Parameter", "Value"]).to_excel(
            writer, sheet_name="Assumptions", index=False
        )
    
    print(f"  Excel exported: {filepath}")


def print_summary(income, cash_flow):
    """Print a clean console summary."""
    print("\n" + "=" * 60)
    print("  3-YEAR FINANCIAL PROJECTION SUMMARY")
    print("=" * 60)
    
    print(f"\n{'':20} {'Year 1':>14} {'Year 2':>14} {'Year 3':>14}")
    print("-" * 62)
    
    rows = [
        ("Revenue", income["revenue"][1:]),
        ("Gross Profit", income["gross_profit"][1:]),
        ("EBIT", income["ebit"][1:]),
        ("Net Income", income["net_income"][1:]),
        ("Free Cash Flow", cash_flow["free_cash_flow"][1:]),
        ("Cash Balance", cash_flow["cash_balance"][1:]),
    ]
    
    for label, values in rows:
        print(f"  {label:18} {values[0]:>14,.0f} {values[1]:>14,.0f} {values[2]:>14,.0f}")
    
    print("-" * 62)
    print(f"  {'Gross Margin':18} {income['gross_margin'][1]:>13.1%} {income['gross_margin'][2]:>13.1%} {income['gross_margin'][3]:>13.1%}")
    print(f"  {'Net Margin':18} {income['net_margin'][1]:>13.1%} {income['net_margin'][2]:>13.1%} {income['net_margin'][3]:>13.1%}")
    print("=" * 60)


def main():
    # Create output directory
    os.makedirs("output", exist_ok=True)
    
    print(f"\nBuilding 3-year projections for: {ASSUMPTIONS['company_name']}")
    print("-" * 50)
    
    # Build projections
    income = build_income_statement(ASSUMPTIONS)
    cash_flow = build_cash_flow(income, ASSUMPTIONS)
    scenarios = build_scenarios(ASSUMPTIONS)
    
    # Print summary
    print_summary(income, cash_flow)
    
    # Create dashboard
    print("\nGenerating visual dashboard...")
    fig = create_dashboard(income, cash_flow, scenarios, ASSUMPTIONS)
    dashboard_path = os.path.join("output", "financial_dashboard.html")
    fig.write_html(dashboard_path, include_plotlyjs=True)
    print(f"  Dashboard saved: {dashboard_path}")
    
    # Export to Excel
    print("\nExporting to Excel...")
    excel_path = os.path.join("output", "financial_projections.xlsx")
    export_to_excel(income, cash_flow, scenarios, ASSUMPTIONS, excel_path)
    
    # Save assumptions as JSON for easy editing
    json_path = os.path.join("output", "assumptions.json")
    with open(json_path, "w") as f:
        json.dump(ASSUMPTIONS, f, indent=2)
    print(f"  Assumptions saved: {json_path}")
    
    # Open dashboard in browser
    print(f"\nOpening dashboard...")
    os.system(f"open {dashboard_path}")
    
    print("\nDone! Edit ASSUMPTIONS in financial_model.py to customize.\n")


if __name__ == "__main__":
    main()
