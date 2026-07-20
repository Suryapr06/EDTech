# Oracle APEX Construction Blueprint — CHCL Employee Management

This guide explains how to construct and wire the database elements and business calculations inside your Oracle APEX Workspace to build a fully functional **CHCL Employee Management HRMS Application**.

---

## Step 1: Deploy Database Objects

Run the following SQL scripts in **APEX SQL Workshop -> SQL Scripts**:

1. **Schema DDL & Seeds**: Upload and run [schema.sql](file:///d:/My_Demo_Apps/APEX_Project_1/db/schema.sql). This creates all tables, primary/foreign keys, audit journal triggers, and inserts mock data.
2. **Template HTML Loader**: Run the generated [insert_templates.sql](file:///d:/My_Demo_Apps/APEX_Project_1/db/insert_templates.sql) script. This populates the `PPY_REPORT_TEMPLATES` table with the raw HTML layout of both templates.
3. **Data View**: Run [ppy_injury_form_v.sql](file:///d:/My_Demo_Apps/APEX_Project_1/db/ppy_injury_form_v.sql) to compile the view joining employee and injury data.
4. **Calculations Packages**: Upload and compile:
   - [pkg_hrms_payroll.pkh](file:///d:/My_Demo_Apps/APEX_Project_1/db/pkg_hrms_payroll.pkh) (payroll spec) and [pkg_hrms_payroll.pkb](file:///d:/My_Demo_Apps/APEX_Project_1/db/pkg_hrms_payroll.pkb) (payroll body).
   - [ppy_pdf_report_pkg.pkh](file:///d:/My_Demo_Apps/APEX_Project_1/db/ppy_pdf_report_pkg.pkh) (PDF print spec) and [ppy_pdf_report_pkg.pkb](file:///d:/My_Demo_Apps/APEX_Project_1/db/ppy_pdf_report_pkg.pkb) (PDF print body).

---

## Step 2: Shared Components Setup

Before building pages, define these global components:

### 1. Lists of Values (LOVs)
* **LOV_SECTOR_DEPT**: Sourced dynamically from active departments.
* **LOV_RELATIONSHIP**: Static list: `Spouse`, `Son`, `Daughter`, `Parent`, `Sibling`, `Others`.
* **LOV_SPONSORSHIP**: Static list: `Sponsored`, `Own Cost`, `Bilateral Agreement`, `Procurement Contract`.
* **LOV_OFFENCE_CODES**: Sourced from `SELECT offence_code d, offence_code r FROM py_offence_codes ORDER BY 1`.
* **LOV_INJURY_SEVERITY**: Static: `Minor (No investigation)`, `Significant (Line Manager investigation)`, `Serious (Internal H&S)`.
* **LOV_CLAIM_ITEM**: Static: `Temporary Total Disablement (TTD)`, `Permanent Partial Disablement (PPD)`, `Permanent Total Disablement (PTD)`, `Medical Expenses`.
* **LOV_LEAVING_REASONS**: Static: `Resignation`, `Retirement`, `End of Contract`, `Dismissal`, `Redundancy`, `Death in Service`.

### 2. Authorization Schemes
Create the following PL/SQL Authorization Schemes (using APEX Session Roles or a user groups metadata table):
* **AUTH_HR_STAFF**: Restricts edit/delete on employee files and leave approvals.
* **AUTH_HSO_STAFF**: Allows editing injury and safety investigation records.
* **AUTH_REGISTRY_ADMIN**: Restricts static payments/allowances and claims discharge sheets.
* **AUTH_SUPERVISOR_STAFF**: Restricts initial case registration.

---

## Step 3: Core Page Blueprints

### Page 15: Maintenance of Employee (Hub Dashboard)
* **Page Type**: Interactive Report (IR) / Dashboard.
* **SQL Query**:
  ```sql
  SELECT emp_no, title || ' ' || surname || ' ' || first_name AS employee_name, 
         nid, sector, department, section, location, status,
         CASE WHEN status = 'Left Service' THEN 'Y' ELSE 'N' END AS is_leaver
  FROM py_employee_master;
  ```
* **Interactive Report Settings**:
  - Add an Action column with a Link targeting the core sub-pages (e.g. Page 40 Disciplinary, Page 50 Injury, Page 110 Qualifications).
  - Pass the item `P15_EMP_NO` to set the active employee session state.
* **Row Formatting**: Use APEX HTML Expression or Row Highlighting to display leavers with a distinct background style (e.g., class `left-service-row`).

---

### Page 100: Actingship / Responsibility
* **Page Type**: Form and computation screen.
* **Items**:
  - `P100_ACTING_TYPE` (Radio: `Replacement` or `Vacant Position`)
  - `P100_INITIAL_BASIC` (Number field)
  - `P100_ACTUAL_BASIC` (Number field, default from active employee)
  - `P100_INCREMENT_SUM` (Number field)
  - `P100_TOP_SALARY` (Number field, visible only if Vacant)
  - `P100_ALLOWANCE_PCT` (Select List: 80, 100)
  - `P100_COMPUTED_ALLOWANCE` (Display Only)
  - `P100_RULE_APPLIED` (Display Only)
* **Dynamic Action**: "Compute Allowance Button Click"
  - **Action**: Execute Server-Side Code.
  - **PL/SQL Code**:
    ```sql
    PKG_HRMS_PAYROLL.COMPUTE_ACTING_ALLOWANCE(
      p_acting_type   => :P100_ACTING_TYPE,
      p_initial_basic => TO_NUMBER(:P100_INITIAL_BASIC),
      p_actual_basic  => TO_NUMBER(:P100_ACTUAL_BASIC),
      p_increment_sum => TO_NUMBER(:P100_INCREMENT_SUM),
      p_top_salary    => TO_NUMBER(:P100_TOP_SALARY),
      p_allowance_pct => TO_NUMBER(:P100_ALLOWANCE_PCT),
      p_allowance     => :P100_COMPUTED_ALLOWANCE,
      p_rule_applied  => :P100_RULE_APPLIED
    );
    ```
  - **Items to Submit**: `P100_ACTING_TYPE, P100_INITIAL_BASIC, P100_ACTUAL_BASIC, P100_INCREMENT_SUM, P100_TOP_SALARY, P100_ALLOWANCE_PCT`
  - **Items to Return**: `P100_COMPUTED_ALLOWANCE, P100_RULE_APPLIED`

---

### Page 150: Employee Leaving Service (Lifecycle Exit)
* **Page Type**: Form with tabs.
* **SQL Query (Employee exit details)**: Sourced from `PY_EMP_LEAVING` where `EMP_NO = :P150_EMP_NO`.
* **Calculations tab**:
  - `P150_GROSS_SALARY` (Number, display only)
  - `P150_BASIC_SALARY` (Number, display only)
  - `P150_DIVISOR` (Select list: 22 or 26)
  - `P150_ACC_SICK` (Number, Max Value = 120)
  - `P150_ADV_SICK` (Number)
  - `P150_YOS` (Number)
  - `P150_SICK_REFUND`, `P150_EOYB_PCT`, `P150_RECOVERY`, `P150_PASSAGE`, `P150_TOTAL_EARNINGS` (Display only fields)
* **Dynamic Action**: "Compute Benefits Button Click"
  - **Action**: Execute Server-Side Code.
  - **PL/SQL Code**:
    ```sql
    PKG_HRMS_PAYROLL.COMPUTE_LEAVING_BENEFITS(
      p_gross_salary   => TO_NUMBER(:P150_GROSS_SALARY),
      p_basic_salary   => TO_NUMBER(:P150_BASIC_SALARY),
      p_divisor        => TO_NUMBER(:P150_DIVISOR),
      p_acc_sick_leave => TO_NUMBER(:P150_ACC_SICK),
      p_adv_sick_leave => TO_NUMBER(:P150_ADV_SICK),
      p_years_service  => TO_NUMBER(:P150_YOS),
      p_sick_refund    => :P150_SICK_REFUND,
      p_eoyb_pct       => :P150_EOYB_PCT,
      p_recovery       => :P150_RECOVERY,
      p_passage_amt    => :P150_PASSAGE,
      p_total_earnings => :P150_TOTAL_EARNINGS
    );
    ```
  - **Items to Submit**: `P150_GROSS_SALARY, P150_BASIC_SALARY, P150_DIVISOR, P150_ACC_SICK, P150_ADV_SICK, P150_YOS`
  - **Items to Return**: `P150_SICK_REFUND, P150_EOYB_PCT, P150_RECOVERY, P150_PASSAGE, P150_TOTAL_EARNINGS`

---

## Step 4: Injury PDF Printing Pages

To wire the PDF templates directly into a printable APEX view:

### 1. Create a Print Target Page (e.g. Page 200)
* **Page Name**: `Print Report View`
* **Page Template**: Select **Minimal (No Navigation / Blank Page)** or create a page template with zero corporate wrapper HTML, headers, or menus.
* **Required Page Parameters**:
  - `P200_INJURY_ID` (Number)
  - `P200_TEMPLATE_CODE` (VARCHAR2, e.g. `CHCL_INJURY` or `GN_197_79`)

### 2. Add PL/SQL Dynamic Content Region
* **Region Source PL/SQL Code**:
  ```sql
  BEGIN
    PPY_PDF_REPORT_PKG.PRINT_FORM_TO_HTP(
      p_injury_id     => TO_NUMBER(:P200_INJURY_ID),
      p_template_code => :P200_TEMPLATE_CODE
    );
  END;
  ```

### 3. Add Print Trigger Button on Primary Form (e.g. Page 50)
* **Button Code**: `Print CHCL Injury Report`
* **Behavior Target**: Redirect to Page 200.
* **Parameters passed**:
  - `P200_INJURY_ID` -> `&P50_INJURY_ID.`
  - `P200_TEMPLATE_CODE` -> `CHCL_INJURY`
* **Print Action**: When Page 200 renders, the CSS print media block automatically hides the top navigation button container, margins are fixed to A4 dimensions, and clicking "Print / Save as PDF" calls the native browser print/pdf prompt directly!
