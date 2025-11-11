# app/streamlit_ui.py
import streamlit as st
import requests
import io

API_BASE = "http://localhost:8000"

st.title("Ecommerce Forecast Agent")

st.sidebar.header("Ingest")
excel_file = st.sidebar.file_uploader("Upload Revenue Excel", type=["xlsx","xls"])
sheet_name = st.sidebar.text_input("Sheet name", "Revenue Build up")
if excel_file is not None:
    files = {"file": ("upload.xlsx", excel_file.getvalue(), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")}
    r = requests.post(f"{API_BASE}/ingest/excel/?sheet_name={sheet_name}", files=files)
    st.sidebar.write(r.json())

st.header("Run forecast")
start_month = st.text_input("Start month (YYYY-MM-DD)", "2025-11-01")
user_inputs_raw = st.text_area("Optional: JSON of user overrides (e.g. {\"starting_cac\":200})", "{}")
try:
    user_inputs = eval(user_inputs_raw) if user_inputs_raw.strip() else {}
except Exception:
    user_inputs = {}
if st.button("Run"):
    payload = {"start_month": start_month, "user_inputs": user_inputs}
    r = requests.post(f"{API_BASE}/forecast/", json=payload)
    data = r.json()
    if data.get("status") == "needs_inputs":
        st.warning("Missing inputs: " + ", ".join(data["missing"]))
        for k in data["missing"]:
            val = st.text_input(f"Provide {k}", key=k)
            if val:
                user_inputs[k] = float(val)
        if st.button("Run with provided values"):
            payload["user_inputs"] = user_inputs
            r2 = requests.post(f"{API_BASE}/forecast/", json=payload)
            res2 = r2.json()
            if res2["status"]=="ok":
                st.success("Forecast ready")
                st.download_button("Download CSV", res2["forecast_csv"], file_name="forecast.csv")
    elif data.get("status") == "ok":
        st.success("Forecast ready")
        st.download_button("Download CSV", data["forecast_csv"], file_name="forecast.csv")
    else:
        st.error("Error: " + str(data))
