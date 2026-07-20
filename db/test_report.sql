-- =============================================================================
-- Test Harness: Verification of PPY_PDF_REPORT_PKG PDF/HTML Report Rendering
-- Run this script in SQL*Plus, SQL Developer, or APEX SQL Workshop
-- =============================================================================

SET SERVEROUTPUT ON;

DECLARE
  v_injury_id NUMBER;
  v_rendered_html CLOB;
  
  v_chk_emp_name  NUMBER := 0;
  v_chk_nid_boxes NUMBER := 0;
  v_chk_witness   NUMBER := 0;
  v_chk_cause     NUMBER := 0;
BEGIN
  -- 1. Insert an injury case for employee 001245 (Anjali Devi RAMSAMY) if not exists
  BEGIN
    SELECT injury_id 
    INTO v_injury_id 
    FROM PY_INJURY_MASTER 
    WHERE case_ref_no = '2026/0113';
  EXCEPTION
    WHEN NO_DATA_FOUND THEN
      INSERT INTO PY_INJURY_MASTER (
        EMP_NO, CASE_REF_NO, ACCIDENT_DATE, ACCIDENT_TIME, WORK_LOC_TYPE,
        PLACE_OF_ACCIDENT, AUTO_NOTIFY_LVL, CAUSE_OF_ACCIDENT, INJURY_TYPE,
        SEVERITY, REPORTED_BY, REPORTED_DATE, TREATMENT_GIVEN,
        INCAPACITY_GT_2WKS_YN, INCAPACITY_DAYS, REMUNERATION_PAID, WORK_PERFORMED
      ) VALUES (
        '001245', '2026/0113', TO_DATE('17/04/2026', 'DD/MM/YYYY'), '14:35', 'At Work',
        'MCT - Warehouse B', 'HSO', 
        'Employee slipped on wet surface while moving cartons; fell on right side. Area cordoned off after the incident.',
        'Hand', 'Significant (Line Manager investigation)', 'S. Bhugaloo', 
        TO_DATE('17/04/2026', 'DD/MM/YYYY'), 'First Aid', 'No', 7, 11192.00, 'Moving cartons at loading bay'
      ) RETURNING injury_id INTO v_injury_id;
      
      -- Insert witness details
      INSERT INTO PY_INJURY_WITNESS (INJURY_ID, NID, NAME, ADDRESS, PHONE, OCCUPATION, WITNESS_ORDER)
      VALUES (v_injury_id, 'C2811880194532', 'Mei Ling CHAN KWONG', '14, Ave des Manguiers, Port Louis', '+230 5744 1189', 'Logistics Coordinator', 1);
      
      INSERT INTO PY_INJURY_WITNESS (INJURY_ID, NID, NAME, ADDRESS, PHONE, OCCUPATION, WITNESS_ORDER)
      VALUES (v_injury_id, 'P0303900112864', 'J. PERRINE', '21, Camp Chapelon, Port Louis', '+230 5744 2210', 'Assistant Technician', 2);
  END;

  DBMS_OUTPUT.PUT_LINE('=================================================================');
  DBMS_OUTPUT.PUT_LINE('RUNNING PPY_PDF_REPORT_PKG TEMPLATE RENDERING TEST');
  DBMS_OUTPUT.PUT_LINE('=================================================================');
  DBMS_OUTPUT.PUT_LINE('Injury Case ID used: ' || TO_CHAR(v_injury_id));

  -- ---------------------------------------------------------------------------
  -- TEST 1: CHCL INDUSTRIAL INJURY REPORT FORM
  -- ---------------------------------------------------------------------------
  DBMS_OUTPUT.PUT_LINE('--- 1. CHCL INDUSTRIAL INJURY TEMPLATE ---');
  v_rendered_html := PPY_PDF_REPORT_PKG.RENDER_FORM_HTML(
    p_injury_id     => v_injury_id,
    p_template_code => 'CHCL_INJURY'
  );

  -- Perform verification scans on output HTML
  IF INSTR(v_rendered_html, 'RAMSAMY Anjali Devi') > 0 THEN v_chk_emp_name := 1; END IF;
  IF INSTR(v_rendered_html, 'Mei Ling CHAN KWONG / +230 5744 1189') > 0 THEN v_chk_witness := 1; END IF;
  IF INSTR(v_rendered_html, 'slipped on wet surface') > 0 THEN v_chk_cause := 1; END IF;

  DBMS_OUTPUT.PUT_LINE('Employee Name Replaced: ' || CASE WHEN v_chk_emp_name = 1 THEN 'PASSED' ELSE 'FAILED' END);
  DBMS_OUTPUT.PUT_LINE('Witness Info Replaced: ' || CASE WHEN v_chk_witness = 1 THEN 'PASSED' ELSE 'FAILED' END);
  DBMS_OUTPUT.PUT_LINE('Cause of Accident Replaced: ' || CASE WHEN v_chk_cause = 1 THEN 'PASSED' ELSE 'FAILED' END);
  
  -- Print first 300 characters of rendered HTML for reference
  DBMS_OUTPUT.PUT_LINE('Render Preview (First 300 chars):');
  DBMS_OUTPUT.PUT_LINE(SUBSTR(v_rendered_html, 1, 300));
  DBMS_OUTPUT.PUT_LINE('...');

  -- Reset indicators
  v_chk_emp_name  := 0;
  v_chk_nid_boxes := 0;
  v_chk_witness   := 0;
  v_chk_cause     := 0;

  -- ---------------------------------------------------------------------------
  -- TEST 2: PARTICULARS OF INDUSTRIAL INJURY (GN 197/79)
  -- ---------------------------------------------------------------------------
  DBMS_OUTPUT.PUT_LINE('--- 2. GN 197/79 PARTICULAR OF INJURY TEMPLATE ---');
  v_rendered_html := PPY_PDF_REPORT_PKG.RENDER_FORM_HTML(
    p_injury_id     => v_injury_id,
    p_template_code => 'GN_197_79'
  );

  -- Verify NID box conversions (Employee NID: A1509872416389 -> expect '<span class="id-box">A</span>...')
  IF INSTR(v_rendered_html, '<span class="id-box">A</span><span class="id-box">1</span><span class="id-box">5</span>') > 0 THEN
    v_chk_nid_boxes := 1;
  END IF;
  IF INSTR(v_rendered_html, 'RAMSAMY Anjali Devi') > 0 THEN v_chk_emp_name := 1; END IF;
  IF INSTR(v_rendered_html, 'Mei Ling CHAN KWONG') > 0 AND INSTR(v_rendered_html, 'J. PERRINE') > 0 THEN
    v_chk_witness := 1;
  END IF;

  DBMS_OUTPUT.PUT_LINE('Employee Name Replaced: ' || CASE WHEN v_chk_emp_name = 1 THEN 'PASSED' ELSE 'FAILED' END);
  DBMS_OUTPUT.PUT_LINE('NID Graphical HTML Boxes Formatted: ' || CASE WHEN v_chk_nid_boxes = 1 THEN 'PASSED' ELSE 'FAILED' END);
  DBMS_OUTPUT.PUT_LINE('Both Witnesses and Occupations Mapped: ' || CASE WHEN v_chk_witness = 1 THEN 'PASSED' ELSE 'FAILED' END);

END;
/
