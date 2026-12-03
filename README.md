# GreenLeaf Grocers
## Inventory and Sales Management System with Analytics Dashboard

### 1. Project Overview
GreenLeaf Grocers is a web-based Inventory and Sales Management System developed using Python and Flask. It helps grocery stores manage products, suppliers, stock levels, billing and sales reports.

The system provides an analytics dashboard to monitor inventory and understand sales performance.

### 2. Problem Statement
Traditional grocery stores may face problems such as:
- Stock shortages of fast-moving products.
- Overstocking and product expiry losses.
- Difficulty tracking daily and monthly sales.
- Manual billing errors.
- Lack of proper sales and inventory reports.

GreenLeaf Grocers aims to solve these problems through a centralized web application.

### 3. Project Objectives
- Manage grocery products and suppliers.
- Maintain inventory records.
- Generate customer bills.
- Automatically update stock after every sale.
- Display low-stock and expiry alerts.
- Generate sales reports and analytics.
- Provide separate Admin and Cashier access.

### 4. Technologies Used
- **Programming Language:** Python
- **Web Framework:** Flask
- **Database:** SQLite
- **Frontend:** HTML, CSS, JavaScript
- **Data Visualization:** Chart.js
- **Development Tool:** Visual Studio Code

### 5. Main Features

**Admin Module**
- Admin login
- Product management
- Supplier management
- Inventory management
- Sales history
- Sales analytics
- Supplier reports
- Inventory reports

**Cashier Module**
- Cashier login
- Product selection
- Customer billing
- Automatic stock reduction

**Inventory and Analytics**
- Total products
- Available stock
- Low-stock alerts
- Expiry alerts
- Stock status charts
- Category-wise stock analysis
- Daily and monthly sales charts
- Top-selling products

### 6. Project Structure

```text
GreenLeaf_Grocers/
│
├── app.py
├── database.py
├── seed_data.py
├── verify_sales.py
├── greenleaf.db
├── requirements.txt
├── README.md
│
├── templates/
│   ├── dashboard.html
│   ├── inventory_dashboard.html
│   ├── sales_analytics.html
│   ├── billing.html
│   ├── products.html
│   ├── sales_history.html
│   └── login.html
│
└── tests/
```

### 7. Installation and Setup

**Step 1:** Install Python on your computer.

**Step 2:** Download or clone this repository.

**Step 3:** Open the project folder in Visual Studio Code.

**Step 4:** Open the VS Code terminal.

**Step 5:** Create a virtual environment:

```bash
python -m venv venv
```

**Step 6:** Activate the virtual environment in Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

**Step 7:** Install the required packages:

```bash
pip install -r requirements.txt
```

**Step 8:** Run the application:

```bash
python app.py
```

**Step 9:** Open the application in your browser:

```text
http://127.0.0.1:5000
```

### 8. Database
The application uses SQLite to store product, supplier, user and sales information.

### 9. Testing
The application has been manually tested for:
- Admin and Cashier login.
- Product addition and editing.
- Billing and automatic stock updates.
- Low-stock and expiry alerts.
- Sales history and analytics.
- CSV report downloads.
- Role-based access restrictions.

### 10. Challenges and Learnings
During development, challenges included database integration, inventory updates, billing calculations, dashboard charts and role-based access control.

This project provided practical experience in Python, Flask, SQLite, HTML, CSS, JavaScript and web application development.

### 11. Future Enhancements
- Online deployment.
- Barcode scanning.
- Advanced sales forecasting.
- Automated email alerts.
- Improved user interface.

### 12. Conclusion
GreenLeaf Grocers provides a centralized solution for managing grocery inventory and sales. It reduces manual work, improves stock monitoring and provides useful business insights through analytics.
## Streamlit Analytics Dashboard

The project includes a separate Streamlit dashboard
connected to the GreenLeaf SQLite database.

Features:
- Sales KPIs
- Daily and monthly sales analysis
- Top-selling products
- Inventory status
- Category-wise stock analysis
- Low-stock alerts
- Expiry alerts

Run the dashboard using:

python -m streamlit run streamlit_app.py
---

**Project Name:** GreenLeaf Grocers  
**Project Type:** Python Full Stack Web Application  
**Framework:** Flask  
**Database:** SQLite