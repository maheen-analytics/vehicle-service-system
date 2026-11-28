import pandas as pd   # for working with tables and dates
import streamlit as st
from invoice import make_invoice_html
from datetime import date, timedelta        # lets us work with today's date and add days to it
from database import create_tables
from auth import create_user, check_login, create_default_admin
from data import (add_customer, get_customers, delete_customer,
                  add_vehicle, get_vehicles, delete_vehicle,
                  add_service, get_services, update_service_status,
                  get_unlinked_users, link_customer, get_my_vehicles, get_my_services)

st.set_page_config(page_title="Vehicle Service & Maintenance System", page_icon="🚗")  # browser tab name and icon

create_tables()         # makes sure the database tables exist
create_default_admin()  # makes sure the admin account exists

# session_state is Streamlit's memory. It remembers who is logged in while the page reloads.
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
    st.session_state.username = ""
    st.session_state.role = ""

st.title("🚗 Vehicle Service & Maintenance System")

if not st.session_state.logged_in:   # if nobody is logged in, show the login page
    tab1, tab2 = st.tabs(["Login", "Sign Up"])

    with tab1:
        username = st.text_input("Username", key="login_user")
        password = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login"):
            role = check_login(username, password)
            if role:
                st.session_state.logged_in = True
                st.session_state.username = username
                st.session_state.role = role
                st.rerun()
            else:
                st.error("Wrong username or password")

    with tab2:
        new_user = st.text_input("Choose a username", key="signup_user")
        new_pass = st.text_input("Choose a password", type="password", key="signup_pass")
        confirm = st.text_input("Confirm password", type="password", key="signup_confirm")
        if st.button("Create Account"):
            if not new_user or not new_pass:
                st.warning("Please fill in all boxes")
            elif new_user.strip().lower() == "admin":      # lower() turns "Admin" or "ADMIN" into "admin" before comparing
                st.error("This username is reserved. Please choose another.")
            elif len(new_pass) < 6:
                st.warning("Password must be at least 6 characters")
            elif new_pass != confirm:
                st.error("Passwords do not match")
            elif create_user(new_user, new_pass, "Customer"):
                st.success("Account created! Now go to the Login tab.")
            else:
                st.error("That username is already taken")

else:   # someone is logged in
    st.sidebar.write(f"👤 Logged in as: **{st.session_state.username}**")
    st.sidebar.write(f"Role: {st.session_state.role}")
    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.role = ""
        st.rerun()

    # The menu: Admin sees 3 pages, Customer sees only Home (for now)
    if st.session_state.role == "Admin":
        page = st.sidebar.radio("Menu", ["Home", "Customers", "Vehicles", "Services", "Invoices", "Link Accounts"])
    else:
        page = st.sidebar.radio("Menu", ["Home", "My Vehicles", "My Services", "Invoices"])

    # ---------- HOME PAGE ----------
    if page == "Home":
        st.success(f"Welcome, {st.session_state.username}!")

        if st.session_state.role == "Admin":   # the dashboard is only for the admin
            st.header("📊 Dashboard")
            customers = get_customers()   # read the three tables
            vehicles = get_vehicles()
            services = get_services()

            # Four number boxes in one row
            col1, col2, col3, col4 = st.columns(4)   # splits the row into 4 equal columns
            col1.metric("Customers", len(customers))  # len() counts the rows
            col2.metric("Vehicles", len(vehicles))
            col3.metric("Services", len(services))
            if services.empty:
                income = 0
            else:
                income = services[services["status"] == "Completed"]["cost"].sum()   # add up the cost of completed services only
            col4.metric("Income (Rs)", f"{income:,.0f}")   # :, puts commas in big numbers

            if services.empty:
                st.info("No services recorded yet. Add some on the Services page to see charts here.")
            else:
                services["month"] = pd.to_datetime(services["service_date"]).dt.strftime("%Y-%m")   # turns 2026-10-31 into 2026-10

                st.subheader("Services per month")
                st.bar_chart(services.groupby("month").size())   # counts the services in each month

                st.subheader("Income per month (completed services)")
                done = services[services["status"] == "Completed"]
                if done.empty:
                    st.info("No completed services yet.")
                else:
                    st.line_chart(done.groupby("month")["cost"].sum())   # adds up the cost for each month

                st.subheader("Most common service types")
                st.bar_chart(services["service_type"].value_counts())   # counts how many times each type appears

                st.subheader("⏰ Vehicles due for service within 30 days")
                services["next_service_date"] = pd.to_datetime(services["next_service_date"])   # turn the text into real dates
                latest = services.sort_values("service_date").groupby("plate_number").tail(1)   # keep only the latest service of each vehicle
                limit = pd.Timestamp(date.today() + timedelta(days=30))   # the date 30 days from today
                due = latest[latest["next_service_date"] <= limit]        # vehicles whose next service is within 30 days (or already late)
                if due.empty:
                    st.success("No vehicles are due for service soon. 👍")
                else:
                    due_table = due[["owner", "plate_number", "make", "model", "next_service_date"]].copy()
                    due_table["next_service_date"] = due_table["next_service_date"].dt.strftime("%Y-%m-%d")   # show the date neatly
                    st.dataframe(due_table, width="stretch", hide_index=True)

    # ---------- CUSTOMERS PAGE ----------
    elif page == "Customers":
        st.header("👥 Customers")

        with st.form("add_customer_form", clear_on_submit=True):   # a form groups boxes under one button; clear_on_submit empties them after saving
            st.subheader("Add a new customer")
            name = st.text_input("Full name")
            phone = st.text_input("Phone number")
            email = st.text_input("Email")
            free_users = ["(none)"] + get_unlinked_users()   # list of customer logins that are still free
            account = st.selectbox("Login account (optional)", free_users)
            submitted = st.form_submit_button("Add Customer")
            if submitted:
                if not name:
                    st.warning("Name is required")
                else:
                    add_customer(name, phone, email, None if account == "(none)" else account)
                    st.success(f"{name} was added!")

        st.subheader("All customers")
        customers = get_customers()                                # read the customers table
        search = st.text_input("🔍 Search by name, phone or email", key="search_customers")   # box to type what to look for
        shown = customers                       # start with all customers
        if search:                              # only filter if something was typed
            shown = customers[
                customers["name"].str.contains(search, case=False, na=False, regex=False)
                | customers["phone"].str.contains(search, case=False, na=False, regex=False)
                | customers["email"].str.contains(search, case=False, na=False, regex=False)
            ]                                   # keep rows where the name OR phone OR email contains the text
        st.dataframe(shown, width="stretch", hide_index=True)
        st.caption(f"Showing {len(shown)} of {len(customers)} customers")   # small note under the table
        if not customers.empty:                                    # only show the delete option if there are customers
            st.subheader("Delete a customer")
            options = {f"{row['id']} - {row['name']}": row["id"] for _, row in customers.iterrows()}  # dropdown labels linked to their ids
            choice = st.selectbox("Choose a customer", list(options.keys()))
            if st.button("Delete Customer"):
                if delete_customer(options[choice]):
                    st.success("Customer deleted")
                    st.rerun()
                else:
                    st.error("Can't delete: this customer still owns vehicles. Delete their vehicles first.")

    # ---------- VEHICLES PAGE ----------
    elif page == "Vehicles":
        st.header("🚙 Vehicles")
        customers = get_customers()

        if customers.empty:
            st.info("Please add a customer first, because every vehicle needs an owner.")
        else:
            owner_options = {f"{row['id']} - {row['name']}": row["id"] for _, row in customers.iterrows()}

            with st.form("add_vehicle_form", clear_on_submit=True):
                st.subheader("Add a new vehicle")
                owner = st.selectbox("Owner", list(owner_options.keys()))        # pick the owner from a dropdown
                make = st.text_input("Make (e.g. Toyota)")
                model = st.text_input("Model (e.g. Corolla)")
                year = st.number_input("Year", min_value=1980, max_value=2030, value=2020, step=1)  # number box with limits
                plate = st.text_input("Plate number")
                submitted = st.form_submit_button("Add Vehicle")
                if submitted:
                    if not make or not model or not plate:
                        st.warning("Make, model and plate number are required")
                    elif add_vehicle(owner_options[owner], make, model, int(year), plate.upper()):  # plate saved in capitals
                        st.success("Vehicle added!")
                    else:
                        st.error("A vehicle with this plate number already exists")

        st.subheader("All vehicles")
        vehicles = get_vehicles()
        search = st.text_input("🔍 Search by owner, make, model or plate number", key="search_vehicles")
        shown = vehicles
        if search:
            shown = vehicles[
                vehicles["owner"].str.contains(search, case=False, na=False, regex=False)
                | vehicles["make"].str.contains(search, case=False, na=False, regex=False)
                | vehicles["model"].str.contains(search, case=False, na=False, regex=False)
                | vehicles["plate_number"].str.contains(search, case=False, na=False, regex=False)
            ]
        st.dataframe(shown, width="stretch", hide_index=True)
        st.caption(f"Showing {len(shown)} of {len(vehicles)} vehicles")
        if not vehicles.empty:
            st.subheader("Delete a vehicle")
            v_options = {f"{row['id']} - {row['make']} {row['model']} ({row['plate_number']})": row["id"]
                         for _, row in vehicles.iterrows()}
            v_choice = st.selectbox("Choose a vehicle", list(v_options.keys()))
            if st.button("Delete Vehicle"):
                if delete_vehicle(v_options[v_choice]):
                    st.success("Vehicle deleted")
                    st.rerun()
                else:
                    st.error("Can't delete: this vehicle has service records.")

        # ---------- SERVICES PAGE ----------
    elif page == "Services":
        st.header("🔧 Services")
        vehicles = get_vehicles()

        if vehicles.empty:
            st.info("Please add a vehicle first, because every service is for a vehicle.")
        else:
            v_options = {f"{row['id']} - {row['make']} {row['model']} ({row['plate_number']})": row["id"]
                         for _, row in vehicles.iterrows()}   # dropdown labels linked to vehicle ids

            with st.form("add_service_form", clear_on_submit=True):
                st.subheader("Record a new service")
                vehicle = st.selectbox("Vehicle", list(v_options.keys()))
                service_type = st.selectbox("Service type", [
                    "Oil Change", "Tyre Change", "Brake Repair", "Battery Replacement",
                    "General Inspection", "Engine Repair", "Other"])   # fixed list of choices
                service_date = st.date_input("Service date", value=date.today())   # calendar box, starts at today
                cost = st.number_input("Cost (Rs)", min_value=0.0, step=100.0)     # number box that can't go below 0
                status = st.selectbox("Status", ["Pending", "In Progress", "Completed"])
                next_date = st.date_input("Next service due", value=date.today() + timedelta(days=180))  # suggests 6 months later
                submitted = st.form_submit_button("Save Service")
                if submitted:
                    if cost <= 0:
                        st.warning("Please enter the cost")
                    else:
                        add_service(v_options[vehicle], service_type, service_date, cost, status, next_date)
                        st.success("Service saved!")

        st.subheader("Service history")
        services = get_services()
        col1, col2, col3 = st.columns(3)   # three filter boxes side by side
        search = col1.text_input("🔍 Search owner or plate", key="search_services")
        status_filter = col2.selectbox("Status", ["All", "Pending", "In Progress", "Completed"], key="filter_status")
        type_filter = col3.selectbox("Service type", ["All"] + sorted(services["service_type"].unique().tolist()), key="filter_type")   # the list is built from the services that exist

        shown = services
        if search:
            shown = shown[
                shown["owner"].str.contains(search, case=False, na=False, regex=False)
                | shown["plate_number"].str.contains(search, case=False, na=False, regex=False)
            ]
        if status_filter != "All":                                # filter by status if one was chosen
            shown = shown[shown["status"] == status_filter]
        if type_filter != "All":                                  # filter by service type if one was chosen
            shown = shown[shown["service_type"] == type_filter]

        st.dataframe(shown, width="stretch", hide_index=True)
        st.caption(f"Showing {len(shown)} of {len(services)} services")

        if not services.empty:
            st.subheader("Update service status")
            s_options = {f"{row['id']} - {row['service_type']} ({row['plate_number']})": row["id"]
                         for _, row in services.iterrows()}
            s_choice = st.selectbox("Choose a service", list(s_options.keys()))
            new_status = st.selectbox("New status", ["Pending", "In Progress", "Completed"], key="new_status")
            if st.button("Update Status"):
                update_service_status(s_options[s_choice], new_status)
                st.rerun()   # reload the page so the table shows the change

    # ---------- LINK ACCOUNTS PAGE (admin only) ----------
    elif page == "Link Accounts":
        st.header("🔗 Link customers to login accounts")
        st.write("A customer can only see their own data after their record is linked to their login account.")
        customers = get_customers()
        st.dataframe(customers, width="stretch", hide_index=True)   # the "username" column shows who is linked
        free_users = get_unlinked_users()
        if customers.empty:
            st.info("No customers yet.")
        elif not free_users:
            st.info("No unlinked customer accounts. Ask the customer to sign up first.")
        else:
            c_options = {f"{row['id']} - {row['name']}": row["id"] for _, row in customers.iterrows()}
            c_choice = st.selectbox("Customer record", list(c_options.keys()))
            u_choice = st.selectbox("Login account", free_users)
            if st.button("Link"):
                link_customer(c_options[c_choice], u_choice)
                st.rerun()   # reload so the table shows the new link

    # ---------- MY VEHICLES PAGE (customer) ----------
    elif page == "My Vehicles":
        st.header("🚙 My Vehicles")
        mine = get_my_vehicles(st.session_state.username)   # only the logged-in person's vehicles
        if mine.empty:
            st.info("No vehicles found. Please ask the workshop to link your account.")
        else:
            st.dataframe(mine, width="stretch", hide_index=True)

    # ---------- MY SERVICES PAGE (customer) ----------
    elif page == "My Services":
        st.header("🔧 My Services")
        my_services = get_my_services(st.session_state.username)   # only the logged-in person's services
        if my_services.empty:
            st.info("No services found yet.")
        else:
            spent = my_services[my_services["status"] == "Completed"]["cost"].sum()   # total of completed services
            st.metric("Total spent (Rs)", f"{spent:,.0f}")
            st.dataframe(my_services, width="stretch", hide_index=True)

    # ---------- INVOICES PAGE (admin and customer) ----------
    elif page == "Invoices":
        st.header("🧾 Invoices")
        if st.session_state.role == "Admin":
            services = get_services()                               # admin sees every service
        else:
            services = get_my_services(st.session_state.username)   # customer sees only their own
        services = services[services["status"] == "Completed"]      # only completed services get an invoice

        if services.empty:
            st.info("No completed services yet. An invoice is created once a service is marked Completed.")
        else:
            options = {f"INV-{int(row['id']):04d} - {row['service_type']} ({row['plate_number']}) - {row['service_date']}": int(row["id"])
                       for    _, row in services.iterrows()}           # dropdown labels linked to service ids
            choice = st.selectbox("Choose an invoice", list(options.keys()))
            row = services[services["id"] == options[choice]].iloc[0]   # pick the chosen service's row
            html = make_invoice_html(row)                           # build the invoice from invoice.py
            st.markdown(html, unsafe_allow_html=True)               # show it on the page
            st.download_button(
                "⬇️ Download invoice",
                data=f"<html><body>{html}</body></html>",           # wrap it as a full web page file
                file_name=f"{choice.split(' - ')[0]}.html",         # the file is named like INV-0007.html
                mime="text/html"
            )