from flask import Flask, render_template, request, redirect, url_for, flash
import mysql.connector
import os
from dotenv import load_dotenv
load_dotenv()
app = Flask(__name__)
# Flask secret key
FLASK_SECRET_KEY = os.getenv("FLASK_SECRET_KEY")
if not FLASK_SECRET_KEY:
    raise RuntimeError("FLASK_SECRET_KEY environment variable is not set")
app.secret_key = FLASK_SECRET_KEY
# MySQL configuration
DB_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD"),
    "database": os.getenv("MYSQL_DATABASE", "employee_inventory")
}
# DATABASE CONNECTION
def get_connection():
    return mysql.connector.connect(**DB_CONFIG)
# DASHBOARD
@app.route("/")
def dashboard():
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    # Total employees
    cur.execute(
        "SELECT COUNT(*) AS total FROM employees"
    )
    employees = cur.fetchone()["total"]
    # Total inventory product records
    cur.execute(
        "SELECT COUNT(*) AS total FROM inventory"
    )
    products = cur.fetchone()["total"]
    # Total stock quantity
    cur.execute(
        "SELECT COALESCE(SUM(quantity), 0) AS total FROM inventory"
    )
    stock = cur.fetchone()["total"]
    # Total inventory value
    cur.execute(
        """
        SELECT COALESCE(SUM(quantity * unit_price), 0) AS total
        FROM inventory
        """
    )
    inventory_value = cur.fetchone()["total"]
    # Low-stock count
    cur.execute(
        """
        SELECT COUNT(*) AS total
        FROM inventory
        WHERE quantity <= 5
        """
    )
    low_stock = cur.fetchone()["total"]
    # Actual low-stock products
    cur.execute(
        """
        SELECT id, product_name, category, quantity
        FROM inventory
        WHERE quantity <= 5
        ORDER BY quantity ASC
        """
    )
    low_stock_items = cur.fetchall()
    cur.close()
    conn.close()
    return render_template(
        "dashboard.html",
        employees=employees,
        products=products,
        stock=stock,
        inventory_value=inventory_value,
        low_stock=low_stock,
        low_stock_items=low_stock_items
    )
# EMPLOYEES - LIST / SEARCH
@app.route("/employees")
def employee_list():
    q = request.args.get("q", "").strip()
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    if q:
        cur.execute(
            """
            SELECT * FROM employees
            WHERE name LIKE %s
               OR department LIKE %s
               OR email LIKE %s
            ORDER BY id DESC
            """,
            (f"%{q}%", f"%{q}%", f"%{q}%")
        )
    else:
        cur.execute(
            "SELECT * FROM employees ORDER BY id DESC"
        )
    employees = cur.fetchall()
    cur.close()
    conn.close()
    return render_template(
        "employees.html",
        employees=employees,
        q=q
    )
# EDIT EMPLOYEE
@app.route("/employees/edit/<int:employee_id>", methods=["GET", "POST"])
def edit_employee(employee_id):
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        department = request.form["department"]
        role = request.form["role"]
        phone = request.form.get("phone", "")
        cur.execute(
            """
            UPDATE employees
            SET name = %s,
                email = %s,
                department = %s,
                role = %s,
                phone = %s
            WHERE id = %s
            """,
            (name, email, department, role, phone, employee_id)
        )
        conn.commit()
        cur.close()
        conn.close()
        flash("Employee updated successfully.", "success")
        return redirect(url_for("employee_list"))
    cur.execute(
        "SELECT * FROM employees WHERE id = %s",
        (employee_id,)
    )
    employee = cur.fetchone()
    cur.close()
    conn.close()
    if employee is None:
        flash("Employee not found.", "error")
        return redirect(url_for("employee_list"))
    return render_template(
        "edit_employee.html",
        employee=employee
    )
# ADD EMPLOYEE
@app.route("/employees/add", methods=["POST"])
def add_employee():
    name = request.form["name"].strip()
    email = request.form["email"].strip()
    department = request.form["department"].strip()
    role = request.form["role"].strip()
    phone = request.form.get("phone", "").strip()
    # Basic validation
    if not name or not email or not department or not role:
        flash("Please fill in all required fields.", "error")
        return redirect(url_for("employee_list"))
    conn = get_connection()
    cur = conn.cursor()
    # Check whether email already exists
    cur.execute(
        "SELECT id FROM employees WHERE email = %s",
        (email,)
    )
    existing_employee = cur.fetchone()
    if existing_employee:
        cur.close()
        conn.close()
        flash(
            "An employee with this email already exists.",
            "error"
        )
        return redirect(url_for("employee_list"))
    # Insert new employee
    data = (
        name,
        email,
        department,
        role,
        phone
    )
    cur.execute(
        """
        INSERT INTO employees
        (name, email, department, role, phone)
        VALUES (%s, %s, %s, %s, %s)
        """,
        data
    )
    conn.commit()
    cur.close()
    conn.close()
    flash(
        "Employee added successfully.",
        "success"
    )
    return redirect(url_for("employee_list"))
# DELETE EMPLOYEE
@app.route(
    "/employees/delete/<int:employee_id>",
    methods=["POST"]
)
def delete_employee(employee_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM employees WHERE id = %s",
        (employee_id,)
    )
    conn.commit()
    cur.close()
    conn.close()
    flash(
        "Employee deleted.",
        "success"
    )
    return redirect(
        url_for("employee_list")
    )
# INVENTORY - LIST / SEARCH
@app.route("/inventory")
def inventory_list():
    q = request.args.get("q", "").strip()
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    if q:
        cur.execute(
            """
            SELECT *
            FROM inventory
            WHERE product_name LIKE %s
               OR category LIKE %s
            ORDER BY id DESC
            """,
            (f"%{q}%", f"%{q}%")
        )
    else:
        cur.execute(
            """
            SELECT *
            FROM inventory
            ORDER BY id DESC
            """
        )
    inventory = cur.fetchall()
    cur.close()
    conn.close()
    return render_template(
        "inventory.html",
        inventory=inventory,
        q=q
    )
# ADD INVENTORY ITEM
@app.route("/inventory/add", methods=["POST"])
def add_inventory():
    product_name = request.form.get("product_name", "").strip()
    category = request.form.get("category", "").strip()
    # Check required text fields
    if not product_name or not category:
        flash(
            "Product name and category are required.",
            "error"
        )
        return redirect(url_for("inventory_list"))
    # Validate quantity
    try:
        quantity = int(request.form.get("quantity", ""))
    except ValueError:
        flash(
            "Quantity must be a valid whole number.",
            "error"
        )
        return redirect(url_for("inventory_list"))
    # Validate unit price
    try:
        unit_price = float(request.form.get("unit_price", ""))
    except ValueError:
        flash(
            "Unit price must be a valid number.",
            "error"
        )
        return redirect(url_for("inventory_list"))
    # Prevent negative values
    if quantity < 0:
        flash(
            "Quantity cannot be negative.",
            "error"
        )
        return redirect(url_for("inventory_list"))
    if unit_price < 0:
        flash(
            "Unit price cannot be negative.",
            "error"
        )
        return redirect(url_for("inventory_list"))
    # Insert into database
    conn = get_connection()
    cur = conn.cursor()
    data = (
        product_name,
        category,
        quantity,
        unit_price
    )
    cur.execute(
        """
        INSERT INTO inventory
        (product_name, category, quantity, unit_price)
        VALUES (%s, %s, %s, %s)
        """,
        data
    )
    conn.commit()
    cur.close()
    conn.close()
    flash(
        "Inventory item added successfully.",
        "success"
    )
    return redirect(url_for("inventory_list"))
# EDIT INVENTORY ITEM
@app.route(
    "/inventory/edit/<int:item_id>",
    methods=["GET", "POST"]
)
def edit_inventory(item_id):
    # When Save Changes is pressed
    if request.method == "POST":
        product_name = request.form.get(
            "product_name", ""
        ).strip()
        category = request.form.get(
            "category", ""
        ).strip()
        # Validate text fields
        if not product_name or not category:
            flash(
                "Product name and category are required.",
                "error"
            )
            return redirect(
                url_for("edit_inventory", item_id=item_id)
            )
        # Validate quantity
        try:
            quantity = int(
                request.form.get("quantity", "")
            )
        except ValueError:
            flash(
                "Quantity must be a valid whole number.",
                "error"
            )
            return redirect(
                url_for("edit_inventory", item_id=item_id)
            )
        # Validate unit price
        try:
            unit_price = float(
                request.form.get("unit_price", "")
            )
        except ValueError:
            flash(
                "Unit price must be a valid number.",
                "error"
            )
            return redirect(
                url_for("edit_inventory", item_id=item_id)
            )
        # Prevent negative values
        if quantity < 0:
            flash(
                "Quantity cannot be negative.",
                "error"
            )
            return redirect(
                url_for("edit_inventory", item_id=item_id)
            )
        if unit_price < 0:
            flash(
                "Unit price cannot be negative.",
                "error"
            )
            return redirect(
                url_for("edit_inventory", item_id=item_id)
            )
        # Update database
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE inventory
            SET product_name = %s,
                category = %s,
                quantity = %s,
                unit_price = %s
            WHERE id = %s
            """,
            (
                product_name,
                category,
                quantity,
                unit_price,
                item_id
            )
        )
        # Check whether the item actually existed
        if cur.rowcount == 0:
            conn.rollback()
            cur.close()
            conn.close()
            flash(
                "Inventory item not found.",
                "error"
            )
            return redirect(
                url_for("inventory_list")
            )
        conn.commit()
        cur.close()
        conn.close()
        flash(
            "Inventory item updated successfully.",
            "success"
        )
        return redirect(
            url_for("inventory_list")
        )
    # GET request — load existing item
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        """
        SELECT *
        FROM inventory
        WHERE id = %s
        """,
        (item_id,)
    )
    item = cur.fetchone()
    cur.close()
    conn.close()
    # Item not found
    if item is None:
        flash(
            "Inventory item not found.",
            "error"
        )
        return redirect(
            url_for("inventory_list")
        )
    return render_template(
        "edit_inventory.html",
        item=item
    )
# DELETE INVENTORY ITEM
@app.route(
    "/inventory/delete/<int:item_id>",
    methods=["POST"]
)
def delete_inventory(item_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "DELETE FROM inventory WHERE id = %s",
        (item_id,)
    )
    conn.commit()
    cur.close()
    conn.close()
    flash(
        "Inventory item deleted.",
        "success"
    )
    return redirect(
        url_for("inventory_list")
    )
# ERROR HANDLERS
@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404

@app.errorhandler(500)
def internal_server_error(error):
    return render_template("500.html"), 500
# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=False)