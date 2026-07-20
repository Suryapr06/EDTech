CREATE OR REPLACE FORCE VIEW PPY_INJURY_FORM_V AS
SELECT
  i.injury_id,
  -- Employer Details (Mock corporate parameters; in practice, read from corporate parameters table)
  NULL AS company_logo,
  'CARGO HANDLING CORPORATION LIMITED' AS employer_name,
  'CHCL Building, P.O. Box 211, Port Louis, Mauritius' AS employer_address,
  'CHCL-EMP-0001' AS employer_reg_no,
  '+230 240 2555' AS employer_phone,
  'hr@chcl.mu' AS employer_email,
  
  -- Employee Details
  e.surname || ' ' || e.first_name AS emp_name,
  e.nid,
  e.address AS emp_address,
  CASE e.gender WHEN 'Male' THEN 'Male' WHEN 'Female' THEN 'Female' ELSE e.gender END AS gender,
  FLOOR(MONTHS_BETWEEN(i.accident_date, e.date_of_birth) / 12) AS age_yrs,
  e.grade_code || ' - ' || e.department AS normal_occupation,
  COALESCE(e.telephone_no, '—') AS telephone_no,
  e.emp_no AS emp_no,
  
  -- Accident Details
  TO_CHAR(i.accident_date, 'DD/MM/YYYY') AS accident_date,
  i.accident_time,
  i.place_of_accident,
  TO_CHAR(i.reported_date, 'DD/MM/YYYY') AS reported_date,
  i.reported_by,
  i.cause_of_accident,
  i.injury_particulars,
  i.work_performed,
  
  -- Combined Witness field (chcl_injury_report_template.html)
  (
    SELECT w.name || ' / ' || w.phone
    FROM PY_INJURY_WITNESS w
    WHERE w.injury_id = i.injury_id AND w.witness_order = 1
  ) AS witness_name_tel,
  
  -- Witness Details for GN 197/79
  (
    SELECT w.name
    FROM PY_INJURY_WITNESS w
    WHERE w.injury_id = i.injury_id AND w.witness_order = 1
  ) AS witness1_name,
  (
    SELECT COALESCE(w.occupation, '—')
    FROM PY_INJURY_WITNESS w
    WHERE w.injury_id = i.injury_id AND w.witness_order = 1
  ) AS witness1_occupation,
  (
    SELECT w.name
    FROM PY_INJURY_WITNESS w
    WHERE w.injury_id = i.injury_id AND w.witness_order = 2
  ) AS witness2_name,
  (
    SELECT COALESCE(w.occupation, '—')
    FROM PY_INJURY_WITNESS w
    WHERE w.injury_id = i.injury_id AND w.witness_order = 2
  ) AS witness2_occupation,
  
  -- Pay & Incapacity details for GN 197/79
  TO_CHAR(e.basic_salary, 'FM999,999,990.00') AS remuneration_rate,
  'month' AS remuneration_period,
  COALESCE(i.incapacity_gt_2wks_yn, 'No') AS incapacity_gt_2wks_yn,
  i.incapacity_days,
  TO_CHAR(i.remuneration_paid, 'FM999,999,990.00') AS remuneration_paid,
  e.working_days,
  'month' AS working_days_period,
  
  -- Form Metadata
  TO_CHAR(COALESCE(i.accident_date, SYSDATE), 'DD/MM/YYYY') AS form_date,
  TO_CHAR(SYSDATE, 'DD/MM/YYYY HH24:MI:SS') AS generated_on,
  COALESCE(SYS_CONTEXT('APEX$SESSION', 'APP_USER'), USER) AS generated_by

FROM PY_INJURY_MASTER i
JOIN PY_EMPLOYEE_MASTER e ON i.emp_no = e.emp_no;
/
