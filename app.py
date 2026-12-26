"""SmartStep: simulated footstep energy monitoring and analytics."""

import sqlite3
import uuid
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

import database
from energy_calculator import (
    calculate_energy,
)
from simulator import PRESSURE_VOLTAGE_RANGES, simulate_footsteps


BATTERY_CAPACITY_JOULES = 1000.0


def format_energy(energy_joules):
    """Format small generated energy values without hiding them."""
    if energy_joules < 0.001:
        return "{:.3f} mJ".format(energy_joules * 1000)
    return "{:.4f} J".format(energy_joules)


def make_records(count, pressure_level, session_id):
    """Create database-ready simulated readings."""
    readings = simulate_footsteps(count, pressure_level)
    records = []
    for voltage in readings:
        power, energy = calculate_energy(voltage)
        records.append({
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "session_id": session_id,
            "pressure_level": pressure_level,
            "voltage_v": voltage,
            "power_w": power,
            "energy_j": energy,
        })
    return records


def render_dashboard(records):
    st.title("SmartStep Dashboard")
    st.caption("A software-only footstep energy simulation — every reading is simulated.")
    total_energy = sum(row["energy_j"] for row in records)
    latest_voltage = records[0]["voltage_v"] if records else 0
    session_count = len({row["session_id"] for row in records})
    battery_percent = min(100.0, total_energy / BATTERY_CAPACITY_JOULES * 100)

    columns = st.columns(5)
    columns[0].metric("Simulated footsteps", "{:,}".format(len(records)))
    columns[1].metric("Latest simulated voltage", "{:.3f} V".format(latest_voltage))
    columns[2].metric("Estimated energy", format_energy(total_energy))
    columns[3].metric("Simulated battery", "{:.2f}%".format(battery_percent))
    columns[4].metric("Simulation sessions", "{:,}".format(session_count))

    battery_status = (
        "Full" if battery_percent >= 100 else
        "Charging simulation" if records else "Ready — generate a footstep"
    )
    st.info(
        "Battery estimate: {:.2f}% of a simulated 1,000 J capacity. "
        "Status: {}. This is a calculation, not a battery measurement.".format(
            battery_percent, battery_status
        )
    )
    st.subheader("Latest simulated readings")
    if records:
        st.dataframe(pd.DataFrame(records).head(10), width="stretch", hide_index=True)
    else:
        st.write("No simulated footsteps yet. Use the Footstep Simulator to create readings.")


def render_simulator(session_id):
    st.title("Footstep Simulator")
    st.caption("Generate software-only sensor samples. No Arduino or physical kit is used.")
    pressure = st.selectbox("Simulated pressure level", list(PRESSURE_VOLTAGE_RANGES))
    count = st.number_input("Number of footsteps", min_value=1, max_value=1000, value=1, step=1)
    st.caption(
        "Sample voltage ranges — Low: 0.25–1.20 V · Medium: 1.21–2.80 V · "
        "High: 2.81–5.00 V (all simulated)"
    )
    if st.button("Generate simulated footsteps", type="primary"):
        try:
            new_records = make_records(int(count), pressure, session_id)
            database.add_footsteps(new_records)
            st.success("Generated and saved {} simulated footstep(s).".format(len(new_records)))
            st.metric("Latest simulated voltage", "{:.3f} V".format(new_records[-1]["voltage_v"]))
        except (ValueError, sqlite3.Error) as error:
            st.error("Could not generate readings: {}".format(error))


def render_analytics(records):
    st.title("Analytics & Reports")
    if not records:
        st.info("Generate simulated footsteps to see charts and reports.")
        return

    frame = pd.DataFrame(records)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], utc=True)
    frame = frame.sort_values("timestamp")
    st.subheader("Simulated voltage generation")
    voltage_series = frame.set_index("timestamp")[["voltage_v"]].rename(
        columns={"voltage_v": "Voltage (V)"}
    )
    st.line_chart(voltage_series)

    st.subheader("Pressure-wise analysis")
    pressure_summary = frame.groupby("pressure_level", sort=False).agg(
        footsteps=("id", "count"),
        average_voltage_v=("voltage_v", "mean"),
        estimated_energy_j=("energy_j", "sum"),
    ).reindex(["Low", "Medium", "High"]).fillna(0)
    st.bar_chart(pressure_summary[["footsteps"]].rename(columns={"footsteps": "Footsteps"}))
    st.dataframe(pressure_summary.round(5), width="stretch")
    st.metric("Total simulated footsteps", "{:,}".format(len(frame)))
    st.metric("Total estimated energy", format_energy(frame["energy_j"].sum()))

    current_time = pd.Timestamp.now(tz="UTC")
    reports = st.columns(2)
    for column, title, days in (
        (reports[0], "Daily report (last 24 hours)", 1),
        (reports[1], "Weekly report (last 7 days)", 7),
    ):
        recent = frame[frame["timestamp"] >= current_time - pd.Timedelta(days=days)]
        column.subheader(title)
        column.write("Footsteps: {:,}".format(len(recent)))
        column.write("Estimated energy: {}".format(format_energy(recent["energy_j"].sum())))


def render_records(records):
    st.title("Simulated Records")
    st.caption("Records below are generated by this software and are not hardware measurements.")
    if not records:
        st.info("There are no saved simulated records.")
        return

    frame = pd.DataFrame(records)
    csv_bytes = frame.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download CSV",
        data=csv_bytes,
        file_name="smartstep_simulated_footsteps.csv",
        mime="text/csv",
    )
    st.dataframe(frame, width="stretch", hide_index=True)
    ids = [row["id"] for row in records]
    selected_ids = st.multiselect("Select record IDs to delete", ids)
    if st.button("Delete selected records", disabled=not selected_ids):
        removed = database.delete_footsteps(selected_ids)
        st.success("Deleted {} simulated record(s).".format(removed))
        st.rerun()


def main():
    st.set_page_config(page_title="SmartStep", page_icon="🌱", layout="wide")
    st.markdown(
        """
        <style>
        .stApp { background: #f4f8f3; }
        [data-testid="stMetric"] {
            background: white; border: 1px solid #dce8dc; padding: 16px;
            border-radius: 12px;
        }
        h1, h2, h3 { color: #155e3b; }
        </style>
        """,
        unsafe_allow_html=True,
    )
    database.initialize_database()
    if "session_id" not in st.session_state:
        st.session_state["session_id"] = str(uuid.uuid4())
    records = database.get_footsteps()

    st.sidebar.title("🌱 SmartStep")
    st.sidebar.caption("Simulated energy monitoring")
    page = st.sidebar.radio("Navigate", ["Dashboard", "Footstep Simulator", "Analytics", "Records & Export"])
    if page == "Dashboard":
        render_dashboard(records)
    elif page == "Footstep Simulator":
        render_simulator(st.session_state["session_id"])
    elif page == "Analytics":
        render_analytics(records)
    else:
        render_records(records)

    st.divider()
    st.subheader("Understanding the estimates")
    st.write(
        "**Voltage (V)** is the simulated electrical potential. "
        "**Power (W)** is the estimated rate of energy transfer, calculated as V²/R. "
        "**Energy (J)** is estimated power multiplied by the measurement duration."
    )
    st.caption(
        "Assumptions: a constant 1,000 ohm load and a 0.5 second measurement per step. "
        "Battery estimate assumes a 1,000 J capacity and accumulates estimated generated energy. "
        "All voltage, power, energy, and battery values are simulated estimates."
    )


if __name__ == "__main__":
    main()
