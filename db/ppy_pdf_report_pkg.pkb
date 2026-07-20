CREATE OR REPLACE PACKAGE BODY PPY_PDF_REPORT_PKG AS

  -- Private helper to format National ID into individual HTML boxes
  FUNCTION FORMAT_NID_BOXES(p_nid IN VARCHAR2) RETURN VARCHAR2 IS
    v_boxes VARCHAR2(4000) := '';
  BEGIN
    IF p_nid IS NOT NULL THEN
      FOR i IN 1..LENGTH(p_nid) LOOP
        v_boxes := v_boxes || '<span class="id-box">' || SUBSTR(p_nid, i, 1) || '</span>';
      END LOOP;
    END IF;
    RETURN v_boxes;
  END FORMAT_NID_BOXES;

  -- Private helper to handle CLOB replacement safely
  FUNCTION CLOB_REPLACE(
    p_clob      IN CLOB,
    p_search    IN VARCHAR2,
    p_replace   IN VARCHAR2
  ) RETURN CLOB IS
  BEGIN
    -- Oracle SQL REPLACE supports CLOB. Using COALESCE to handle NULL replacements as empty strings.
    RETURN REPLACE(p_clob, p_search, COALESCE(p_replace, ''));
  END CLOB_REPLACE;

  FUNCTION RENDER_FORM_HTML (
    p_injury_id     IN NUMBER,
    p_template_code IN VARCHAR2,
    p_user_id       IN VARCHAR2 DEFAULT NULL
  ) RETURN CLOB IS
    v_html CLOB;
    v_rec  PPY_INJURY_FORM_V%ROWTYPE;
  BEGIN
    -- 1. Load HTML Template from table
    BEGIN
      SELECT TEMPLATE_HTML
      INTO v_html
      FROM PPY_REPORT_TEMPLATES
      WHERE TEMPLATE_CODE = p_template_code;
    EXCEPTION
      WHEN NO_DATA_FOUND THEN
        RETURN '<h3>Error: Report Template code "' || p_template_code || '" not found.</h3>';
    END;

    -- 2. Fetch Injury details from view
    BEGIN
      SELECT *
      INTO v_rec
      FROM PPY_INJURY_FORM_V
      WHERE INJURY_ID = p_injury_id;
    EXCEPTION
      WHEN NO_DATA_FOUND THEN
        RETURN '<h3>Error: Injury case record ID ' || TO_CHAR(p_injury_id) || ' not found.</h3>';
    END;

    -- 3. Replace token placeholders
    v_html := CLOB_REPLACE(v_html, '#COMPANY_LOGO#', v_rec.company_logo);
    v_html := CLOB_REPLACE(v_html, '#EMPLOYER_NAME#', v_rec.employer_name);
    v_html := CLOB_REPLACE(v_html, '#EMPLOYER_ADDRESS#', v_rec.employer_address);
    v_html := CLOB_REPLACE(v_html, '#EMPLOYER_REG_NO#', v_rec.employer_reg_no);
    v_html := CLOB_REPLACE(v_html, '#EMPLOYER_PHONE#', v_rec.employer_phone);
    v_html := CLOB_REPLACE(v_html, '#EMPLOYER_EMAIL#', v_rec.employer_email);
    
    v_html := CLOB_REPLACE(v_html, '#EMP_NAME#', v_rec.emp_name);
    v_html := CLOB_REPLACE(v_html, '#EMP_ADDRESS#', v_rec.emp_address);
    v_html := CLOB_REPLACE(v_html, '#GENDER#', v_rec.gender);
    v_html := CLOB_REPLACE(v_html, '#AGE_YRS#', TO_CHAR(v_rec.age_yrs));
    v_html := CLOB_REPLACE(v_html, '#NORMAL_OCCUPATION#', v_rec.normal_occupation);
    v_html := CLOB_REPLACE(v_html, '#TELEPHONE_NO#', v_rec.telephone_no);
    v_html := CLOB_REPLACE(v_html, '#EMP_NO#', v_rec.emp_no);
    
    v_html := CLOB_REPLACE(v_html, '#ACCIDENT_DATE#', v_rec.accident_date);
    v_html := CLOB_REPLACE(v_html, '#ACCIDENT_TIME#', v_rec.accident_time);
    v_html := CLOB_REPLACE(v_html, '#PLACE_OF_ACCIDENT#', v_rec.place_of_accident);
    v_html := CLOB_REPLACE(v_html, '#REPORTED_DATE#', v_rec.reported_date);
    v_html := CLOB_REPLACE(v_html, '#REPORTED_BY#', v_rec.reported_by);
    v_html := CLOB_REPLACE(v_html, '#CAUSE_OF_ACCIDENT#', v_rec.cause_of_accident);
    v_html := CLOB_REPLACE(v_html, '#INJURY_PARTICULARS#', v_rec.injury_particulars);
    v_html := CLOB_REPLACE(v_html, '#WORK_PERFORMED#', v_rec.work_performed);
    
    -- Witnesses
    v_html := CLOB_REPLACE(v_html, '#WITNESS_NAME_TEL#', v_rec.witness_name_tel);
    v_html := CLOB_REPLACE(v_html, '#WITNESS1_NAME#', v_rec.witness1_name);
    v_html := CLOB_REPLACE(v_html, '#WITNESS1_OCCUPATION#', v_rec.witness1_occupation);
    v_html := CLOB_REPLACE(v_html, '#WITNESS2_NAME#', v_rec.witness2_name);
    v_html := CLOB_REPLACE(v_html, '#WITNESS2_OCCUPATION#', v_rec.witness2_occupation);
    
    -- Pay & Incapacity
    v_html := CLOB_REPLACE(v_html, '#REMUNERATION_RATE#', v_rec.remuneration_rate);
    v_html := CLOB_REPLACE(v_html, '#REMUNERATION_PERIOD#', v_rec.remuneration_period);
    v_html := CLOB_REPLACE(v_html, '#INCAPACITY_GT_2WKS_YN#', v_rec.incapacity_gt_2wks_yn);
    v_html := CLOB_REPLACE(v_html, '#INCAPACITY_DAYS#', TO_CHAR(v_rec.incapacity_days));
    v_html := CLOB_REPLACE(v_html, '#REMUNERATION_PAID#', v_rec.remuneration_paid);
    v_html := CLOB_REPLACE(v_html, '#WORKING_DAYS#', TO_CHAR(v_rec.working_days));
    v_html := CLOB_REPLACE(v_html, '#WORKING_DAYS_PERIOD#', v_rec.working_days_period);
    
    -- Form Metadata
    v_html := CLOB_REPLACE(v_html, '#FORM_DATE#', v_rec.form_date);
    v_html := CLOB_REPLACE(v_html, '#GENERATED_ON#', v_rec.generated_on);
    v_html := CLOB_REPLACE(v_html, '#GENERATED_BY#', COALESCE(p_user_id, v_rec.generated_by));

    -- NID boxes formatting
    v_html := CLOB_REPLACE(v_html, '#IDENTITY_CARD_BOXES#', FORMAT_NID_BOXES(v_rec.nid));

    RETURN v_html;
  END RENDER_FORM_HTML;

  PROCEDURE PRINT_FORM_TO_HTP (
    p_injury_id     IN NUMBER,
    p_template_code IN VARCHAR2
  ) IS
    v_html   CLOB;
    v_offset NUMBER := 1;
    v_chunk  VARCHAR2(32767);
    v_len    NUMBER;
  BEGIN
    -- 1. Render report HTML
    v_html := RENDER_FORM_HTML(p_injury_id, p_template_code);
    v_len  := DBMS_LOB.GETLENGTH(v_html);

    -- 2. Output to HTP buffer in 32K chunks (Oracle HTP limits max line size)
    WHILE v_offset <= v_len LOOP
      v_chunk := DBMS_LOB.SUBSTR(v_html, 32000, v_offset);
      HTP.PRN(v_chunk);
      v_offset := v_offset + 32000;
    END LOOP;
  END PRINT_FORM_TO_HTP;

END PPY_PDF_REPORT_PKG;
/
