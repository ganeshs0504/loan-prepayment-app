# """
# Streamlit app: Education Loan Prepayment Cost-Benefit Template

# How to run:
#     streamlit run streamlit_education_loan_prepayment_template.py

# Features implemented:
#  - Input loan amount, annual interest rate, either EMI or original tenure (months/years)
#  - Specify one or multiple lump-sum prepayments (amount + month number)
#  - Simulate amortization month-by-month keeping EMI constant and applying prepayments
#  - Compute reduced tenure, interest saved, months saved
#  - Plots: outstanding principal vs months, cumulative interest vs months
#  - Downloadable CSV amortization schedule

# Notes / ideas for extension included at the bottom of the app.
# """

# import streamlit as st
# import pandas as pd
# import numpy as np
# import io
# import plotly.express as px
# from typing import List, Tuple

# st.set_page_config(page_title="Education Loan Prepayment Analyzer", layout="wide")

# # ---------------------- Financial helper functions ----------------------

# def monthly_rate_from_annual(annual_rate_percent: float) -> float:
#     return annual_rate_percent / 100.0 / 12.0


# def compute_emi(principal: float, annual_rate_percent: float, months: int) -> float:
#     r = monthly_rate_from_annual(annual_rate_percent)
#     if r == 0:
#         return principal / months
#     emi = principal * r * (1 + r) ** months / ((1 + r) ** months - 1)
#     return emi


# def simulate_amortization_with_prepayments(principal: float,
#                                             annual_rate_percent: float,
#                                             emi: float,
#                                             prepayments: List[Tuple[int, float]],
#                                             max_months: int = 1000) -> pd.DataFrame:
#     """
#     Simulate amortization schedule with fixed EMI and optional prepayments.
#     prepayments: list of (month_number, amount). Month numbering starts at 1 (first EMI).
#     Stops when principal <= 0 or when max_months reached.
#     Returns DataFrame with columns: month, opening_balance, interest, principal_repayment, prepayment, closing_balance, cumulative_interest
#     """
#     r = monthly_rate_from_annual(annual_rate_percent)
#     prepay_map = {m: amt for (m, amt) in prepayments}

#     rows = []
#     month = 0
#     opening = principal
#     cumulative_interest = 0.0

#     # Sanity: check EMI covers interest at least
#     if emi <= opening * r and r > 0:
#         raise ValueError("EMI is too small to cover monthly interest. Increase EMI or lower interest rate.")

#     while opening > 1e-6 and month < max_months:
#         month += 1
#         interest = opening * r
#         principal_repayment = emi - interest
#         if principal_repayment < 0:
#             principal_repayment = 0.0
#         closing = opening - principal_repayment
#         prepayment = 0.0
#         # apply prepayment at this month after EMI principal repaid
#         if month in prepay_map and closing > 0:
#             prepayment = min(prepay_map[month], closing)
#             closing -= prepayment
#         cumulative_interest += interest
#         rows.append({
#             "month": month,
#             "opening_balance": opening,
#             "interest": interest,
#             "emi": emi,
#             "principal_repayment": principal_repayment,
#             "prepayment": prepayment,
#             "closing_balance": max(closing, 0.0),
#             "cumulative_interest": cumulative_interest,
#         })
#         opening = closing
#         # if last small remaining principal less than EMI principal then final month may be smaller
#         if opening <= 1e-6:
#             break
#     df = pd.DataFrame(rows)
#     return df


# # ---------------------- Streamlit UI ----------------------

# st.title("Prepayment cost benefit analysis")
# st.write("Assess how one or more lump-sum prepayments (without reducing EMI) affect tenure and interest cost.")

# with st.sidebar:
#     st.header("Loan inputs")
#     principal = st.number_input("Loan principal (₹ or your currency)", min_value=0.0, value=500000.0, step=1000.0, format="%.2f")
#     annual_rate = st.number_input("Annual interest rate (%)", min_value=0.0, value=9.5, step=0.1)

#     calc_mode = st.radio("Provide:", ("Original tenure (years)", "Monthly EMI"))
#     if calc_mode == "Original tenure (years)":
#         years = st.number_input("Original tenure (years)", min_value=0.0, value=10.0, step=1.0)
#         months = int(years * 12)
#         emi = compute_emi(principal, annual_rate, months) if months > 0 else 0.0
#         st.write(f"Computed EMI to amortize in {months} months: {emi:,.2f}")
#         override_emi = st.checkbox("Override computed EMI?", value=False)
#         if override_emi:
#             emi = st.number_input("Monthly EMI", min_value=0.0, value=emi, step=100.0, format="%.2f")
#     else:
#         emi = st.number_input("Monthly EMI", min_value=0.0, value=6000.0, step=100.0, format="%.2f")
#         # if user gave EMI, compute implied tenure (approx)
#         # We'll show approximate months if EMI sufficient
#         try:
#             # compute approximate months via logarithm if interest > 0
#             r = monthly_rate_from_annual(annual_rate)
#             if r == 0 and emi > 0:
#                 months = int(np.ceil(principal / emi))
#             elif emi > principal * r:
#                 months = int(np.ceil(np.log(emi / (emi - principal * r)) / np.log(1 + r)))
#             else:
#                 months = None
#         except Exception:
#             months = None
#         if months:
#             st.write(f"Approximate tenure at this EMI: {months} months ({months/12:.1f} years)")

#     st.markdown("---")
#     st.header("Prepayment(s)")
#     st.write("Add one or more lump-sum prepayments. Month numbering starts at 1 (first EMI).")

#     # dynamic prepayment inputs: allow up to 6 by default
#     num_prepays = st.number_input("Number of prepayments to add", min_value=0, max_value=10, value=1, step=1)
#     prepayments = []
#     for i in range(int(num_prepays)):
#         col1, col2 = st.columns(2)
#         with col1:
#             month_i = st.number_input(f"Prepayment {i+1} - Month #", min_value=1, value=int(12*(i+1)), step=1, key=f"m_{i}")
#         with col2:
#             amt_i = st.number_input(f"Prepayment {i+1} - Amount", min_value=0.0, value=float(50000*(i+1)), step=100.0, format="%.2f", key=f"a_{i}")
#         prepayments.append((int(month_i), float(amt_i)))

#     st.markdown("---")
#     st.header("Simulation settings")
#     max_months = st.number_input("Maximum months to simulate (safety cap)", min_value=12, max_value=3600, value=1200, step=12)
#     run_btn = st.button("Run simulation")

# # ---------------------- Simulation and results ----------------------

# if run_btn:
#     try:
#         df_baseline = simulate_amortization_with_prepayments(principal, annual_rate, emi, prepayments=[], max_months=max_months)
#     except Exception as e:
#         st.error(f"Error in baseline simulation: {e}")
#         st.stop()
#     try:
#         df_prepay = simulate_amortization_with_prepayments(principal, annual_rate, emi, prepayments=prepayments, max_months=max_months)
#     except Exception as e:
#         st.error(f"Error in prepayment simulation: {e}")
#         st.stop()

#     # Key metrics
#     baseline_months = df_baseline['month'].iloc[-1]
#     prepay_months = df_prepay['month'].iloc[-1]
#     months_saved = baseline_months - prepay_months
#     baseline_interest = df_baseline['cumulative_interest'].iloc[-1]
#     prepay_interest = df_prepay['cumulative_interest'].iloc[-1]
#     interest_saved = baseline_interest - prepay_interest

#     col1, col2, col3 = st.columns(3)
#     col1.metric("Baseline tenure (months)", f"{int(baseline_months)}")
#     col2.metric("New tenure (months)", f"{int(prepay_months)}")
#     col3.metric("Months saved", f"{int(months_saved)}")

#     col4, col5 = st.columns(2)
#     col4.metric("Total interest (baseline)", f"{baseline_interest:,.2f}")
#     col5.metric("Total interest (with prepayments)", f"{prepay_interest:,.2f}")
#     st.metric("Interest saved", f"{interest_saved:,.2f}")

#     # Plots: outstanding principal over time and cumulative interest
#     df_plot = pd.DataFrame({
#         'month': df_baseline['month'],
#         'baseline_balance': df_baseline['closing_balance'].values,
#     })
#     df_plot = df_plot.merge(df_prepay[['month', 'closing_balance']].rename(columns={'closing_balance': 'prepay_balance'}), on='month', how='outer').sort_values('month')
#     df_plot = df_plot.set_index('month').interpolate().reset_index()

#     fig1 = px.line(df_plot, x='month', y=['baseline_balance', 'prepay_balance'], labels={'value': 'Outstanding principal', 'month': 'Month'}, title='Outstanding principal over time')
#     st.plotly_chart(fig1, use_container_width=True)

#     df_interest = pd.DataFrame({
#         'month': df_baseline['month'],
#         'baseline_cum_interest': df_baseline['cumulative_interest'].values,
#     })
#     df_interest = df_interest.merge(df_prepay[['month', 'cumulative_interest']].rename(columns={'cumulative_interest': 'prepay_cum_interest'}), on='month', how='outer').sort_values('month').interpolate().reset_index(drop=True)
#     fig2 = px.line(df_interest, x='month', y=['baseline_cum_interest', 'prepay_cum_interest'], labels={'value': 'Cumulative interest paid', 'month': 'Month'}, title='Cumulative interest paid')
#     st.plotly_chart(fig2, use_container_width=True)

#     st.markdown("---")
#     st.header("Amortization schedule (with prepayments)")
#     st.dataframe(df_prepay.style.format({
#         'opening_balance': '{:,.2f}',
#         'interest': '{:,.2f}',
#         'emi': '{:,.2f}',
#         'principal_repayment': '{:,.2f}',
#         'prepayment': '{:,.2f}',
#         'closing_balance': '{:,.2f}',
#         'cumulative_interest': '{:,.2f}'
#     }))

#     # Download CSV
#     csv = df_prepay.to_csv(index=False).encode('utf-8')
#     st.download_button("Download amortization CSV", data=csv, file_name='amortization_with_prepayments.csv', mime='text/csv')
# else:
#     st.write("Fill the inputs at left and press 'Run simulation' to generate results. See sidebar for options to add multiple prepayments and tweak settings.")

# # ---------------------- End of app ----------------------

"""
Streamlit app: Education Loan Prepayment Cost-Benefit Template (Month-based prepayment, Date-based EMI schedule)

How to run:
    streamlit run streamlit_education_loan_prepayment_template.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from typing import List, Tuple
from datetime import date
from dateutil.relativedelta import relativedelta
def format_in_indian_style(num):
    """
    Formats numbers in Indian currency style:
    12345678.9 -> 1,23,45,678.90
    """
    num = float(num)
    s, *d = f"{num:.2f}".split(".")
    # Reverse the string
    r = s[::-1]
    # First group of 3
    groups = [r[:3]]
    r = r[3:]
    # Then groups of 2
    while r:
        groups.append(r[:2])
        r = r[2:]
    # Re-reverse everything
    indian = ",".join(groups)[::-1]
    return indian + ("." + d[0] if d else "")

st.set_page_config(page_title="Education Loan Prepayment Analysis", layout="wide")

# ---------------------- Financial helper functions ----------------------

def monthly_rate_from_annual(annual_rate_percent: float) -> float:
    return annual_rate_percent / 100.0 / 12.0


def compute_emi(principal: float, annual_rate_percent: float, months: int) -> float:
    r = monthly_rate_from_annual(annual_rate_percent)
    if r == 0:
        return principal / months
    emi = principal * r * (1 + r) ** months / ((1 + r) ** months - 1)
    return emi


def simulate_amortization_with_prepayments_dates(
    principal: float,
    annual_rate_percent: float,
    emi: float,
    prepayments: List[Tuple[int, float]],  # (month_number, amount)
    start_date: date,
    max_months: int = 1000,
) -> pd.DataFrame:

    r = monthly_rate_from_annual(annual_rate_percent)
    prepay_map = {m: amt for (m, amt) in prepayments}

    rows = []
    month = 0
    opening = principal
    cumulative_interest = 0.0
    pay_date = start_date

    if emi <= opening * r and r > 0:
        raise ValueError("EMI too small to cover monthly interest.")

    while opening > 1e-6 and month < max_months:
        month += 1
        interest = opening * r
        principal_repayment = max(emi - interest, 0.0)
        closing = opening - principal_repayment

        # Prepayment using month number
        prepayment = 0.0
        if month in prepay_map and closing > 0:
            prepayment = min(prepay_map[month], closing)
            closing -= prepayment

        cumulative_interest += interest

        rows.append({
            "month": month,
            "date": pay_date,
            "opening_balance": opening,
            "interest": interest,
            "emi": emi,
            "principal_repayment": principal_repayment,
            "prepayment": prepayment,
            "closing_balance": max(closing, 0.0),
            "cumulative_interest": cumulative_interest,
        })

        # Move to next EMI date
        opening = closing
        pay_date = pay_date + relativedelta(months=1)

    return pd.DataFrame(rows)


# ---------------------- Streamlit UI ----------------------

st.title("Prepayment cost benefit analysis")

with st.sidebar:
    st.header("Loan inputs")
    principal = st.number_input("Loan principal", min_value=0.0, value=3277906.0, step=1000.0)
    annual_rate = st.number_input("Annual interest rate (%)", min_value=0.0, value=10.85, step=0.1)

    st.subheader("EMI start date")
    start_date = st.date_input("First EMI date", date.today())

    calc_mode = st.radio("Provide:", ("Original tenure (years)", "Monthly EMI"))
    if calc_mode == "Original tenure (years)":
        years = st.number_input("Original tenure (years)", min_value=0.0, value=12.0, step=1.0)
        months = int(years * 12)
        emi = compute_emi(principal, annual_rate, months)
        st.write(f"Computed EMI: {emi:,.2f}")
    else:
        emi = st.number_input("Monthly EMI", min_value=0.0, value=6000.0, step=100.0)

    st.markdown("---")
    st.header("Prepayment(s)")
    st.write("Prepayment month numbering starts at 1 (first EMI).")

    num_prepays = st.number_input("Number of prepayments", min_value=0, max_value=10, value=1)
    prepayments = []
    for i in range(int(num_prepays)):
        col1, col2 = st.columns(2)
        with col1:
            month_i = st.number_input(f"Prepayment {i+1} - Month #", min_value=1, value=6*(i+1), step=1, key=f"pm_{i}")
        with col2:
            amt_i = st.number_input(f"Prepayment {i+1} - Amount", min_value=0.0, value=100000.0, step=100000.0, key=f"pa_{i}")
        prepayments.append((int(month_i), float(amt_i)))

    max_months = st.number_input("Max months to simulate", min_value=12, max_value=3600, value=1200)
    run_btn = st.button("Run simulation")

# ---------------------- Simulation ----------------------

if run_btn:
    df_baseline = simulate_amortization_with_prepayments_dates(
        principal, annual_rate, emi, [], start_date, max_months
    )
    df_prepay = simulate_amortization_with_prepayments_dates(
        principal, annual_rate, emi, prepayments, start_date, max_months
    )

    baseline_months = df_baseline["month"].iloc[-1]
    prepay_months = df_prepay["month"].iloc[-1]
    months_saved = baseline_months - prepay_months

    baseline_end = df_baseline["date"].iloc[-1]
    prepay_end = df_prepay["date"].iloc[-1]

    baseline_int = df_baseline["cumulative_interest"].iloc[-1]
    prepay_int = df_prepay["cumulative_interest"].iloc[-1]
    interest_saved = baseline_int - prepay_int

    col1, col2, col3 = st.columns(3)
    col1.metric("Baseline end date", str(baseline_end))
    col2.metric("New end date", str(prepay_end))
    col3.metric("Months saved", f"{months_saved}")

    col4, col5 = st.columns(2)
    # col4.metric("Total interest (baseline)", f"{baseline_int:,.2f}")
    # col5.metric("Total interest (with prepayments)", f"{prepay_int:,.2f}")
    col4.metric("Total interest (baseline)", f"₹ {format_in_indian_style(baseline_int)}")
    col5.metric("Total interest (with prepayments)", f"₹ {format_in_indian_style(prepay_int)}")

    st.metric("Interest saved", f"₹ {format_in_indian_style(interest_saved)}")

    # ---------------------- Plots (baseline + prepayment) ----------------------
    # Merge baseline and prepay balances on dates for plotting; fill missing with interpolation
    df_plot_bal = pd.merge(
        df_baseline[['date', 'closing_balance']].rename(columns={'closing_balance': 'baseline_balance'}),
        df_prepay[['date', 'closing_balance']].rename(columns={'closing_balance': 'prepay_balance'}),
        on='date',
        how='outer'
    ).sort_values('date').reset_index(drop=True)

    # Interpolate missing values (linear in time) so both series have values for every date row
    df_plot_bal['baseline_balance'] = df_plot_bal['baseline_balance'].interpolate()
    df_plot_bal['prepay_balance'] = df_plot_bal['prepay_balance'].interpolate()

    fig1 = px.line(
        df_plot_bal,
        x="date",
        y=['baseline_balance', 'prepay_balance'],
        labels={'value': 'Outstanding principal', 'date': 'Date'},
        title='Outstanding principal: baseline vs prepayment'
    )
    st.plotly_chart(fig1, use_container_width=True)

    # Cumulative interest comparison
    df_plot_int = pd.merge(
        df_baseline[['date', 'cumulative_interest']].rename(columns={'cumulative_interest': 'baseline_cum_interest'}),
        df_prepay[['date', 'cumulative_interest']].rename(columns={'cumulative_interest': 'prepay_cum_interest'}),
        on='date',
        how='outer'
    ).sort_values('date').reset_index(drop=True)

    df_plot_int['baseline_cum_interest'] = df_plot_int['baseline_cum_interest'].interpolate()
    df_plot_int['prepay_cum_interest'] = df_plot_int['prepay_cum_interest'].interpolate()

    fig2 = px.line(
        df_plot_int,
        x="date",
        y=['baseline_cum_interest', 'prepay_cum_interest'],
        labels={'value': 'Cumulative interest paid', 'date': 'Date'},
        title='Cumulative interest paid: baseline vs prepayment'
    )
    st.plotly_chart(fig2, use_container_width=True)

    # ---------------------- Table & CSV ----------------------
    st.subheader("Amortization schedule (Prepayment scenario)")
    st.dataframe(df_prepay)

    csv = df_prepay.to_csv(index=False).encode("utf-8")
    st.download_button("Download CSV", csv, "amortization.csv")

else:
    st.write("Set inputs and click Run Simulation.")
