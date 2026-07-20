-- =====================================================================
-- Automatically generated SQL to insert HTML templates as CLOBs
-- Bypasses ORA-01704 by chunking the text inside PL/SQL blocks
-- =====================================================================

DECLARE
  v_html CLOB;
BEGIN
  DBMS_LOB.CREATETEMPORARY(v_html, TRUE);
  DBMS_LOB.APPEND(v_html, TO_CLOB('<!-- ==========================================================================
  CARGO HANDLING CORPORATION LIMITED - INDUSTRIAL INJURY REPORT FORM  (v2)
  Template code: CHCL_INJURY  |  Source: PPY_INJURY_FORM_V  |  PK: INJURY_ID
  v2 changes: + Telephone No (employee), Witness line is the combined
  "Witness Name/Telephone No" (view column WITNESS_NAME_TEL).
  Signature / Name lines are intentionally blank for wet signature.
=========================================================================== -->
<style>
  .chcl-form {
    font-family: "Times New Roman", Times, serif;
    font-size: 11.5pt; color: black;
    width: 170mm; margin: 0 auto; line-height: 1.7;
    border: 1px solid black; padding: 8mm 10mm;
  }
  .chcl-form * { box-sizing: border-box; }
  .chcl-head { text-align: center; margin-bottom: 5mm; }
  .chcl-head .co    { font-weight: bold; text-decoration: underline;
                      letter-spacing: .5px; font-size: 12.5pt; }
  .chcl-head .title { font-weight: bold; text-decoration: underline;
                      margin-top: 1mm; }
  .box { border: 1px solid #555; padding: 2mm 3mm; margin: 3mm 0; }
  .fv  { display: inline-block; border-bottom: 1px dotted black;
         padding: 0 4px; min-width: 40mm; }
  .fv.full { display: block; width: 100%; min-height: 1.5em; }
  .lbl { font-weight: bold; }
  .pair { display: flex; justify-content: space-between; gap: 6mm; }
  .pair > span { flex: 1; }
  .sig-row { display: flex; justify-content: space-between;
             align-items: flex-end; gap: 6mm; margin-top: 2mm; }
  .desig { font-weight: bold; }
  .chcl-footer { display: flex; justify-content: space-between;
                 font-size: 8pt; margin-top: 5mm;
                 border-top: 1px solid #555; padding-top: 1mm; }
  .no-print { text-align: center; margin: 10px 0; }
  .no-print button { font: inherit; padding: 6px 22px; cursor: pointer; }
  @page { size: A4 portrait; margin: 15mm; }
  @media print {
    .no-print { display: none; }
    .c'));
  DBMS_LOB.APPEND(v_html, TO_CLOB('hcl-form { width: auto; }
  }
</style>

<div class="no-print">
  <button type="button" onclick="window.print()">Print / Save as PDF</button>
</div>

<div class="chcl-form">

  <div class="chcl-head">
    <div class="co">CARGO HANDLING CORPORATION LIMITED</div>
    <div class="title">INDUSTRIAL INJURY REPORT FORM</div>
  </div>

  <!-- 1. Name -->
  <div class="box">
    <div><span class="lbl">Name of Injured Employee:</span></div>
    <div><span class="fv full">#EMP_NAME#</span></div>
  </div>

  <!-- 2-6. Sex / Age / Occupation / Telephone No / Employee No -->
  <div class="box">
    <div class="pair">
      <span><span class="lbl">Sex:</span> <span class="fv">#GENDER#</span></span>
      <span><span class="lbl">Age:</span>
            <span class="fv" style="min-width:20mm">#AGE_YRS#</span> Years</span>
    </div>
    <div>
      <span class="lbl">Occupation:</span>
      <span class="fv" style="min-width:120mm">#NORMAL_OCCUPATION#</span>
    </div>
    <div class="pair">
      <span><span class="lbl">Telephone No:</span>
            <span class="fv">#TELEPHONE_NO#</span></span>
      <span><span class="lbl">Employee No:</span>
            <span class="fv">#EMP_NO#</span></span>
    </div>
  </div>

  <!-- 7-11. Accident particulars -->
  <div class="box">
    <div><span class="lbl">Date of Accident :</span> <span class="fv">#ACCIDENT_DATE#</span></div>
    <div><span class="lbl">Time of Accident :</span> <span class="fv">#ACCIDENT_TIME#</span></div>
    <div><span class="lbl">Place of Accident :</span>
         <span class="fv" style="min-width:100mm">#PLACE_OF_ACCIDENT#</span></div>
    <div><span class="lbl">Date Reported :</span> <span class="fv">#REPORTED_DATE#</span></div>
    <div><span class="lbl">Reported by :</span>
         <span class="fv" style="min-width:80mm">#REPORTED_BY#</span></div>
  </div>

  <!-- 12. Description -->
  <div class="box">
    <div><span class="lbl">Description of Accident :</span></div>
    <div><span class="fv full">#CAUSE_OF_AC'));
  DBMS_LOB.APPEND(v_html, TO_CLOB('CIDENT#</span></div>
  </div>

  <!-- 13. Nature of injury -->
  <div class="box">
    <div><span class="lbl">Nature of Injury Incurred :</span></div>
    <div><span class="fv full">#INJURY_PARTICULARS#</span></div>
  </div>

  <!-- 14. Witness (combined name / telephone) -->
  <div class="box">
    <div><span class="lbl">Witness Name/Telephone No :</span>
         <span class="fv" style="min-width:105mm">#WITNESS_NAME_TEL#</span></div>
  </div>

  <!-- Signature block (blank for wet signature) -->
  <div class="box">
    <div class="sig-row">
      <span><span class="lbl">Date :</span> <span class="fv">#FORM_DATE#</span></span>
      <span><span class="lbl">Signature</span>
            <span class="fv" style="min-width:60mm">&nbsp;</span></span>
    </div>
    <div class="sig-row">
      <span><span class="lbl">Name</span>
            <span class="fv" style="min-width:80mm">&nbsp;</span>
            <span class="desig">( T.S., A.T.S, S.S.O )</span></span>
    </div>
  </div>

  <div class="chcl-footer">
    <span>Generated: #GENERATED_ON# by #GENERATED_BY#</span>
    <span>Page 1 of 1</span>
  </div>

</div>
'));
  DELETE FROM PPY_REPORT_TEMPLATES WHERE TEMPLATE_CODE = 'CHCL_INJURY';
  INSERT INTO PPY_REPORT_TEMPLATES (TEMPLATE_CODE, TEMPLATE_NAME, TEMPLATE_HTML)
  VALUES ('CHCL_INJURY', 'CHCL Industrial Injury Report Form', v_html);
  DBMS_LOB.FREETEMPORARY(v_html);
END;
/

DECLARE
  v_html CLOB;
BEGIN
  DBMS_LOB.CREATETEMPORARY(v_html, TRUE);
  DBMS_LOB.APPEND(v_html, TO_CLOB('<!-- ==========================================================================
  PARTICULARS OF INDUSTRIAL INJURY - Reg. 4 Second Schedule (GN 197/79)
  Template tokens (#TOKEN#) are replaced by PPY_PDF_REPORT_PKG.RENDER_FORM_HTML
  from view PPY_INJURY_FORM_V. Unmapped tokens are blanked automatically.
  NOTE: verify the statutory footer wording against the current official form.
=========================================================================== -->
<style>
  :root { --ink: black; --line: dotted 1px black; }
  .gn-form {
    font-family: "Times New Roman", Times, serif;
    font-size: 11.5pt; color: var(--ink);
    width: 186mm; margin: 0 auto; line-height: 1.75;
  }
  .gn-form * { box-sizing: border-box; }
  .gn-head { text-align: center; margin-bottom: 4mm; }
  .gn-head .ministry {
    font-weight: bold; text-decoration: underline;
    letter-spacing: .5px; font-size: 12pt;
  }
  .gn-head .title  { font-weight: bold; margin-top: 3mm; }
  .gn-head .reg    { font-style: italic; font-size: 10.5pt; }
  .gn-logo { float: left; height: 18mm; margin-right: 4mm; }
  .fld {
    display: inline-block; border-bottom: var(--line);
    padding: 0 4px; min-width: 30mm; font-weight: normal;
  }
  .fld.wide  { min-width: 120mm; }
  .fld.full  { display: block; width: 100%; min-height: 1.4em; }
  .row   { margin: 1mm 0; }
  .num   { display: inline-block; width: 8mm; vertical-align: top; }
  .item  { display: inline-block; width: calc(100% - 9mm); }
  .indent{ margin-left: 8mm; }
  .id-box {
    display: inline-block; width: 7mm; height: 7mm; line-height: 7mm;
    border: 1px solid black; text-align: center; margin-right: -1px;
    font-family: "Courier New", monospace; font-size: 11pt;
  }
  .sig-block { display: flex; justify-content: space-between;
               margin-top: 8mm; align-items: flex-end; }
  .official  { border-top: 1px solid black; margin-top: 6mm; padding-top: 2mm; }
  .legal     { font-size: 8.5pt; line-height: 1.35; text-align: justify;
           '));
  DBMS_LOB.APPEND(v_html, TO_CLOB('    margin-top: 5mm; }
  .footnote  { font-size: 8.5pt; margin-top: 2mm; }
  .gn-footer { display: flex; justify-content: space-between;
               font-size: 8pt; margin-top: 6mm;
               border-top: 1px solid black; padding-top: 1mm; }
  .no-print  { text-align: center; margin: 10px 0; }
  .no-print button {
    font: inherit; padding: 6px 22px; cursor: pointer;
  }
  @page { size: A4 portrait; margin: 12mm 14mm; }
  @media print {
    .no-print { display: none; }
    .gn-form  { width: auto; }
  }
</style>

<div class="no-print">
  <button type="button" onclick="window.print()">Print / Save as PDF</button>
</div>

<div class="gn-form">

  <!-- Header (logo optional: remove the img tag if no logo is configured) -->
  <div class="gn-head">
    <img class="gn-logo" src="#COMPANY_LOGO#" alt="" onerror="this.style.display=''none''">
    <div class="ministry">MINISTRY OF SOCIAL SECURITY, NATIONAL SOLIDARITY AND REFORMS INSTITUTIONS</div>
    <div class="title">PARTICULARS OF INDUSTRIAL INJURY</div>
    <div class="reg">(Reg. 4 Second Schedule &ndash; GN 197/79)</div>
  </div>

  <!-- Employer block -->
  <div class="row">Name of Employer: <span class="fld wide">#EMPLOYER_NAME#</span></div>
  <div class="row">Address: <span class="fld" style="min-width:150mm">#EMPLOYER_ADDRESS#</span></div>
  <div class="row">
    Registration No. of Employer: <span class="fld">#EMPLOYER_REG_NO#</span>
    &nbsp;Phone No: <span class="fld">#EMPLOYER_PHONE#</span>
    &nbsp;Email Address: <span class="fld">#EMPLOYER_EMAIL#</span>
  </div>

  <!-- Employee / accident particulars -->
  <div class="row"><span class="num">1.</span><span class="item">
    Name of Employee: <span class="fld wide">#EMP_NAME#</span></span></div>

  <div class="row indent">
    Identity Card Number&nbsp;&nbsp;#IDENTITY_CARD_BOXES#
  </div>

  <div class="row"><span class="num">2.</span><span class="item">
    Address: <span class="fld" style="min-width:140mm">#EMP_ADDRESS#</span></span></div>

  <div c'));
  DBMS_LOB.APPEND(v_html, TO_CLOB('lass="row"><span class="num">3.</span><span class="item">
    Male/Female: <span class="fld">#GENDER#</span>
    &nbsp;&nbsp;Age: <span class="fld" style="min-width:20mm">#AGE_YRS#</span> Yrs</span></div>

  <div class="row"><span class="num">4.</span><span class="item">
    Normal Occupation: <span class="fld wide">#NORMAL_OCCUPATION#</span></span></div>

  <div class="row"><span class="num">5.</span><span class="item">
    Date of Accident: <span class="fld">#ACCIDENT_DATE#</span>
    &nbsp;&nbsp;Time of Accident: <span class="fld">#ACCIDENT_TIME#</span></span></div>

  <div class="row"><span class="num">6.</span><span class="item">
    Date of Accident reported (where later than at 5 above):
    <span class="fld">#REPORTED_DATE#</span></span></div>

  <div class="row"><span class="num">7.</span><span class="item">
    Place of Accident: <span class="fld wide">#PLACE_OF_ACCIDENT#</span></span></div>

  <div class="row"><span class="num">8.</span><span class="item">
    Kind of Work being performed at the time of accident:
    <span class="fld" style="min-width:80mm">#WORK_PERFORMED#</span></span></div>

  <div class="row"><span class="num">9.</span><span class="item">
    Cause or Particulars of Accident:
    <span class="fld full">#CAUSE_OF_ACCIDENT#</span></span></div>

  <div class="row"><span class="num">10.</span><span class="item">
    Particulars of Injury:
    <span class="fld full">#INJURY_PARTICULARS#</span></span></div>

  <div class="row"><span class="num">11.</span><span class="item">
    Witnesses of Accident:
    <div class="indent">1. <span class="fld" style="min-width:85mm">#WITNESS1_NAME#</span>
       &nbsp;Occupation: <span class="fld">#WITNESS1_OCCUPATION#</span></div>
    <div class="indent">2. <span class="fld" style="min-width:85mm">#WITNESS2_NAME#</span>
       &nbsp;Occupation: <span class="fld">#WITNESS2_OCCUPATION#</span></div>
  </span></div>

  <div class="row"><span class="num">12.</span><span class="item">
    Rate of Remuneration *'));
  DBMS_LOB.APPEND(v_html, TO_CLOB('Rs <span class="fld">#REMUNERATION_RATE#</span>
    per <span class="fld">#REMUNERATION_PERIOD#</span></span></div>

  <div class="row"><span class="num">13.</span><span class="item">
    Whether Period in Incapacity exceeds two weeks: Yes/No
    <span class="fld" style="min-width:20mm">#INCAPACITY_GT_2WKS_YN#</span><br>
    Specify number of days if less than two weeks:
    <span class="fld">#INCAPACITY_DAYS#</span> days</span></div>

  <div class="row"><span class="num">14.</span><span class="item">
    Remuneration paid or due (not exceeding two weeks): Rs
    <span class="fld">#REMUNERATION_PAID#</span></span></div>

  <!-- Signature block -->
  <div class="sig-block">
    <div>Date: <span class="fld">#FORM_DATE#</span></div>
    <div style="text-align:center">
      <span class="fld" style="min-width:60mm">&nbsp;</span><br>
      Signature of Employer<br><br>
      Name: <span class="fld" style="min-width:55mm">&nbsp;</span>
    </div>
  </div>

  <!-- Official use -->
  <div class="official">
    Additional Information required for official use<br>
    No. of Working days of Employee:
    <span class="fld">#WORKING_DAYS#</span>
    per <span class="fld">#WORKING_DAYS_PERIOD#</span> (month/week)
  </div>

  <!-- Statutory footer text (verify wording against the current official form) -->
  <div class="legal">
    Industrial Injury also includes Occupational Disease. This notice of accident
    must be forwarded to the Permanent Secretary, Ministry of Social Security,
    National Solidarity &amp; Reforms Institutions, Industrial Injury Branch,
    4th Floor, Social Security House, Old Moka Road, Rose-Hill.
    Tel: 403200, Ext: 1137, 1727, 1286, 1149. These particulars should be
    entered in a book in respect of every industrial accident. The employee
    should also be advised to call at the Social Security Office of his locality
    to put up a claim for Industrial Injury Benefits not later than six months
    from the date of accident, in case incapacity e'));
  DBMS_LOB.APPEND(v_html, TO_CLOB('xceeds two weeks.
  </div>
  <div class="footnote">
    *Remuneration means basic pay, where applicable, or average wages where
    there is no basic pay.
  </div>

  <div class="gn-footer">
    <span>Generated: #GENERATED_ON# by #GENERATED_BY#</span>
    <span>Page 1 of 1</span>
  </div>

</div>
'));
  DELETE FROM PPY_REPORT_TEMPLATES WHERE TEMPLATE_CODE = 'GN_197_79';
  INSERT INTO PPY_REPORT_TEMPLATES (TEMPLATE_CODE, TEMPLATE_NAME, TEMPLATE_HTML)
  VALUES ('GN_197_79', 'Particulars of Industrial Injury GN 197/79', v_html);
  DBMS_LOB.FREETEMPORARY(v_html);
END;
/

COMMIT;
