
import streamlit as st
import sqlite3
import pandas as pd
from datetime import date
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)

# =====================================
# APP SETTINGS
# =====================================

st.set_page_config(
    page_title="Daily Purchase Tracker",
    page_icon="🛒",
    layout="wide"
)

st.title("🛒 Daily Purchase Tracker")
st.caption("Sira | Bangalore | Daily & Monthly Expenses")

# =====================================
# DATABASE
# =====================================

conn = sqlite3.connect("daily_purchase.db")
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS purchases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    purchase_date TEXT NOT NULL,
    location TEXT NOT NULL,
    category TEXT NOT NULL,
    amount REAL NOT NULL,
    note TEXT
)
""")
conn.commit()

# =====================================
# CATEGORIES
# =====================================

CATEGORIES = {
    "Sira": [
        "Groceries",
        "Petrol",
        "Market",
        "Chicken",
        "Beef",
        "More",
        "Vishalmart",
        "Medical"
    ],
    "Bangalore": [
        "Groceries",
        "Amazon Now",
        "Zepto",
        "Instamart",
        "Chicken",
        "Outer"
    ]
}

# =====================================
# FUNCTIONS
# =====================================

def load_data():
    return pd.read_sql_query(
        """
        SELECT * FROM purchases
        ORDER BY purchase_date DESC, id DESC
        """,
        conn
    )


def total(data):
    if data.empty:
        return 0.0
    return float(data["amount"].sum())


def create_pdf(data, location, month):

    buffer = BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm
    )

    styles = getSampleStyleSheet()
    elements = []

    # PDF TITLE

    elements.append(
        Paragraph(
            "DAILY PURCHASE REPORT",
            styles["Title"]
        )
    )

    elements.append(Spacer(1, 10))

    elements.append(
        Paragraph(
            f"Location: {location}",
            styles["Heading2"]
        )
    )

    elements.append(
        Paragraph(
            f"Report Month: {month}",
            styles["Normal"]
        )
    )

    elements.append(Spacer(1, 15))

    # MONTH FILTER

    month_data = data[
        data["purchase_date"].str.startswith(month)
    ].copy()

    # DAILY TOTAL

    today_data = month_data[
        month_data["purchase_date"] == str(date.today())
    ]

    daily_total = total(today_data)
    monthly_total = total(month_data)

    # SUMMARY

    summary = [
        ["Expense Summary", "Amount"],
        ["Today's Expense", f"Rs. {daily_total:,.2f}"],
        ["Monthly Expense", f"Rs. {monthly_total:,.2f}"]
    ]

    summary_table = Table(
        summary,
        colWidths=[85 * mm, 65 * mm]
    )

    summary_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")
        ])
    )

    elements.append(summary_table)
    elements.append(Spacer(1, 20))

    # CATEGORY-WISE TOTAL

    elements.append(
        Paragraph(
            "Category-wise Expenses",
            styles["Heading2"]
        )
    )

    category_data = (
        month_data.groupby("category")["amount"]
        .sum()
        .reset_index()
    )

    category_table_data = [
        ["Category", "Total Amount"]
    ]

    for _, row in category_data.iterrows():
        category_table_data.append([
            str(row["category"]),
            f"Rs. {row['amount']:,.2f}"
        ])

    if len(category_table_data) == 1:
        category_table_data.append(["No purchases", "Rs. 0.00"])

    category_table = Table(
        category_table_data,
        colWidths=[85 * mm, 65 * mm]
    )

    category_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("PADDING", (0, 0), (-1, -1), 7)
        ])
    )

    elements.append(category_table)
    elements.append(Spacer(1, 20))

    # PURCHASE HISTORY

    elements.append(
        Paragraph(
            "Purchase History",
            styles["Heading2"]
        )
    )

    history = [
        ["Date", "Category", "Amount", "Description"]
    ]

    for _, row in month_data.iterrows():

        history.append([
            str(row["purchase_date"]),
            str(row["category"]),
            f"Rs. {row['amount']:,.2f}",
            str(row["note"] or "-")[:35]
        ])

    if len(history) == 1:
        history.append(["-", "No purchases", "-", "-"])

    history_table = Table(
        history,
        colWidths=[30 * mm, 40 * mm, 35 * mm, 55 * mm],
        repeatRows=1
    )

    history_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.darkblue),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
        ])
    )

    elements.append(history_table)

    doc.build(elements)

    buffer.seek(0)

    return buffer.getvalue()


# =====================================
# SIDEBAR
# =====================================

st.sidebar.title("🛒 Daily Purchase")

location = st.sidebar.selectbox(
    "📍 Select Location",
    ["Sira", "Bangalore"]
)

page = st.sidebar.radio(
    "Menu",
    [
        "Dashboard",
        "Add Purchase",
        "Purchase History",
        "Edit Purchase",
        "Reports"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Personal Expense Tracker")

# =====================================
# LOAD DATA
# =====================================

df = load_data()

# =====================================
# DASHBOARD
# =====================================

if page == "Dashboard":

    st.header("📊 Expense Dashboard")

    selected_date = st.date_input(
        "Select Date",
        value=date.today()
    )

    selected_month = selected_date.strftime("%Y-%m")

    daily_df = df[
        df["purchase_date"] == str(selected_date)
    ]

    monthly_df = df[
        df["purchase_date"].str.startswith(selected_month)
    ]

    # COMBINED TOTAL

    st.subheader("🌍 Combined Expenses")

    c1, c2 = st.columns(2)

    c1.metric(
        "Today's Total",
        f"₹{total(daily_df):,.2f}"
    )

    c2.metric(
        "Monthly Total",
        f"₹{total(monthly_df):,.2f}"
    )

    st.divider()

    # LOCATION TOTALS

    st.subheader("📍 Location-wise Expenses")

    for loc in ["Sira", "Bangalore"]:

        st.markdown(f"### {loc}")

        loc_daily = daily_df[
            daily_df["location"] == loc
        ]

        loc_monthly = monthly_df[
            monthly_df["location"] == loc
        ]

        c1, c2 = st.columns(2)

        c1.metric(
            "Daily Expense",
            f"₹{total(loc_daily):,.2f}"
        )

        c2.metric(
            "Monthly Expense",
            f"₹{total(loc_monthly):,.2f}"
        )

    st.divider()

    # CATEGORY BREAKDOWN

    st.subheader("📦 Category-wise Expenses")

    if not monthly_df.empty:

        summary = (
            monthly_df.groupby(
                ["location", "category"]
            )["amount"]
            .sum()
            .reset_index()
        )

        st.dataframe(
            summary,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No purchases for this month.")

# =====================================
# ADD PURCHASE
# =====================================

elif page == "Add Purchase":

    st.header("➕ Add Purchase")

    st.info(f"Selected Location: {location}")

    with st.form("add_form"):

        purchase_date = st.date_input(
            "Purchase Date",
            value=date.today()
        )

        category = st.selectbox(
            "Select Category",
            CATEGORIES[location]
        )

        amount = st.number_input(
            "Amount (₹)",
            min_value=0.0,
            step=10.0
        )

        note = st.text_input(
            "Description (Optional)"
        )

        submit = st.form_submit_button(
            "💾 Save Purchase",
            use_container_width=True
        )

        if submit:

            if amount <= 0:
                st.error("Enter an amount greater than zero.")

            else:

                cur.execute("""
                    INSERT INTO purchases
                    (purchase_date, location, category, amount, note)
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    str(purchase_date),
                    location,
                    category,
                    amount,
                    note
                ))

                conn.commit()

                st.success("Purchase saved successfully!")
                st.rerun()

# =====================================
# PURCHASE HISTORY
# =====================================

elif page == "Purchase History":

    st.header("📜 Purchase History")

    filtered = df[
        df["location"] == location
    ].copy()

    if not filtered.empty:

        start_date = st.date_input(
            "From Date",
            value=date.today().replace(day=1),
            key="history_start"
        )

        end_date = st.date_input(
            "To Date",
            value=date.today(),
            key="history_end"
        )

        if start_date > end_date:
            st.error("From Date cannot be after To Date.")

        else:

            filtered = filtered[
                (filtered["purchase_date"] >= str(start_date)) &
                (filtered["purchase_date"] <= str(end_date))
            ]

            st.metric(
                "Total Expenses",
                f"₹{total(filtered):,.2f}"
            )

            st.dataframe(
                filtered[
                    ["id", "purchase_date", "category",
                     "amount", "note"]
                ],
                use_container_width=True,
                hide_index=True
            )

    else:
        st.info("No purchases found for this location.")

# =====================================
# EDIT / DELETE PURCHASE
# =====================================

elif page == "Edit Purchase":

    st.header("✏️ Edit / Delete Purchase")

    filtered = df[
        df["location"] == location
    ].copy()

    if not filtered.empty:

        ids = filtered["id"].tolist()

        selected_id = st.selectbox(
            "Select Purchase",
            ids,
            format_func=lambda x: (
                f"ID {x} | "
                f"{filtered.loc[filtered['id'] == x, 'category'].iloc[0]} | "
                f"₹{filtered.loc[filtered['id'] == x, 'amount'].iloc[0]}"
            )
        )

        record = filtered[
            filtered["id"] == selected_id
        ].iloc[0]

        with st.form("edit_form"):

            edit_date = st.date_input(
                "Purchase Date",
                value=pd.to_datetime(
                    record["purchase_date"]
                ).date()
            )

            edit_category = st.selectbox(
                "Category",
                CATEGORIES[location],
                index=CATEGORIES[location].index(
                    record["category"]
                )
            )

            edit_amount = st.number_input(
                "Amount (₹)",
                min_value=0.0,
                value=float(record["amount"]),
                step=10.0
            )

            edit_note = st.text_input(
                "Description",
                value=str(record["note"] or "")
            )

            update = st.form_submit_button(
                "Update Purchase",
                use_container_width=True
            )

            if update:

                if edit_amount <= 0:
                    st.error("Enter a valid amount.")

                else:

                    cur.execute("""
                        UPDATE purchases
                        SET purchase_date=?,
                            category=?,
                            amount=?,
                            note=?
                        WHERE id=?
                    """, (
                        str(edit_date),
                        edit_category,
                        edit_amount,
                        edit_note,
                        selected_id
                    ))

                    conn.commit()

                    st.success("Purchase updated!")
                    st.rerun()

        if st.button(
            "🗑️ Delete Selected Purchase",
            use_container_width=True
        ):

            cur.execute(
                "DELETE FROM purchases WHERE id=?",
                (selected_id,)
            )

            conn.commit()

            st.success("Purchase deleted!")
            st.rerun()

    else:
        st.info("No purchases available.")

# =====================================
# SEPARATE PDF REPORTS
# =====================================

elif page == "Reports":

    st.header("📥 Download PDF Reports")

    selected_month = st.text_input(
        "Select Month (YYYY-MM)",
        value=date.today().strftime("%Y-%m")
    )

    valid_month = (
        len(selected_month) == 7
        and selected_month[4] == "-"
        and selected_month[:4].isdigit()
        and selected_month[5:].isdigit()
        and 1 <= int(selected_month[5:]) <= 12
    )

    if not valid_month:

        st.error("Enter month in YYYY-MM format.")

    else:

        month_data = df[
            df["purchase_date"].str.startswith(selected_month)
        ]

        # SIRA PDF

        st.subheader("📍 Sira Report")

        sira_data = month_data[
            month_data["location"] == "Sira"
        ].copy()

        st.metric(
            "Sira Monthly Total",
            f"₹{total(sira_data):,.2f}"
        )

        if not sira_data.empty:

            sira_pdf = create_pdf(
                sira_data,
                "Sira",
                selected_month
            )

            st.download_button(
                "⬇️ Download Sira PDF",
                data=sira_pdf,
                file_name=f"Sira_Report_{selected_month}.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        else:
            st.info("No Sira purchases this month.")

        st.divider()

        # BANGALORE PDF

        st.subheader("📍 Bangalore Report")

        blr_data = month_data[
            month_data["location"] == "Bangalore"
        ].copy()

        st.metric(
            "Bangalore Monthly Total",
            f"₹{total(blr_data):,.2f}"
        )

        if not blr_data.empty:

            blr_pdf = create_pdf(
                blr_data,
                "Bangalore",
                selected_month
            )

            st.download_button(
                "⬇️ Download Bangalore PDF",
                data=blr_pdf,
                file_name=f"Bangalore_Report_{selected_month}.pdf",
                mime="application/pdf",
                use_container_width=True
            )

        else:
            st.info("No Bangalore purchases this month.")

# =====================================
# CLOSE DATABASE
# =====================================

conn.close()
