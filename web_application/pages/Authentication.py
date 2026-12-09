import os

import requests
import streamlit as st


API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/api/v1")

st.set_page_config(page_title="Authentication", layout="wide")

if "auth_mode" not in st.session_state:
    st.session_state["auth_mode"] = "login"

if st.session_state["auth_mode"] == "login":
    st.title("Log in")

    with st.form("login_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Log in")

    if st.button("Sign up"):
        st.session_state["auth_mode"] = "signup"
        st.rerun()

    if submitted:
        try:
            response = requests.post(
                f"{API_URL}/login",
                json={"email": email, "password": password},
                timeout=90,
            )
        except requests.Timeout:
            st.error("The login request timed out. Please try again.")
        except requests.ConnectionError:
            st.error("Unable to connect to the server. Please try again.")
        else:
            if response.status_code == 200:
                st.session_state["user"] = response.json()
                st.rerun()
            else:
                try:
                    error_response = response.json()
                except ValueError:
                    error_response = {}

                detail = (
                    error_response.get("detail")
                    if isinstance(error_response, dict)
                    else None
                )
                if not isinstance(detail, str):
                    detail = f"Login failed (HTTP {response.status_code})."
                st.error(detail)
else:
    st.title("Sign up")

    with st.form("signup_form"):
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        confirm_password = st.text_input("Confirm password", type="password")
        submitted = st.form_submit_button("Sign up")

    if st.button("Back to login"):
        st.session_state["auth_mode"] = "login"
        st.rerun()

    if submitted:
        if password != confirm_password:
            st.error("Passwords do not match.")
        else:
            try:
                response = requests.post(
                    f"{API_URL}/signup",
                    json={"email": email, "password": password},
                    timeout=90,
                )
            except requests.Timeout:
                st.error("The sign-up request timed out. Please try again.")
            except requests.ConnectionError:
                st.error("Unable to connect to the server. Please try again.")
            else:
                if response.status_code == 201:
                    st.success("Your account has been created.")
                else:
                    try:
                        error_response = response.json()
                    except ValueError:
                        error_response = {}

                    detail = (
                        error_response.get("detail")
                        if isinstance(error_response, dict)
                        else None
                    )
                    if not isinstance(detail, str):
                        detail = f"Sign-up failed (HTTP {response.status_code})."
                    st.error(detail)
