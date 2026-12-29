import os
import requests
import streamlit as st

import settings  # noqa: F401  (loads .env, overriding stale shell values)


API_URL = os.getenv(
    "ANALYTICS_API_URL",
    "http://127.0.0.1:8000"
)

API_KEY = os.getenv("ANALYTICS_API_KEY")


st.set_page_config(
    page_title="Enterprise AI Data Analyst",
    layout="wide"
)

st.title("Enterprise AI Data Analyst")

st.caption("Natural language analytics for historical retail sales.")


with st.form("analysis_form"):

    question = st.text_area(
        "Enter your business question",
        placeholder="Which five stores have the highest historical sales?",
        max_chars=1000
    )

    submitted = st.form_submit_button(
        "Analyze",
        type="primary"
    )


if submitted:

    if not question.strip():

        st.warning("Please enter a business question.")

    elif not API_KEY:

        st.error("Application API key is not configured.")

    else:

        try:

            with st.spinner("Analyzing business data..."):

                response = requests.post(
                    f"{API_URL.rstrip('/')}/analyze",
                    headers={"X-API-Key": API_KEY},
                    json={"question": question},
                    timeout=60
                )

            if response.status_code == 200:

                st.subheader("Business Insights")

                st.markdown(response.json()["answer"])

            else:

                try:
                    detail = response.json().get("detail", "")
                except ValueError:
                    detail = ""

                st.error(
                    f"API returned HTTP {response.status_code}. {detail}"
                )

        except requests.exceptions.RequestException:

            st.error("Unable to connect to the analytics API.")