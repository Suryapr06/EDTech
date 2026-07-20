-- =============================================================================
-- Test Harness: Verification of PKG_HRMS_PAYROLL Business Calculations
-- Run this script in SQL*Plus, SQL Developer, or APEX SQL Workshop
-- =============================================================================

SET SERVEROUTPUT ON;

DECLARE
  v_allowance NUMBER;
  v_rule      VARCHAR2(1000);
  v_bus_fare  NUMBER;
  
  -- exit benefit variables
  v_sick_refund    NUMBER;
  v_eoyb_pct       NUMBER;
  v_recovery       NUMBER;
  v_passage_amt    NUMBER;
  v_total_earnings NUMBER;
BEGIN
  DBMS_OUTPUT.PUT_LINE('=================================================================');
  DBMS_OUTPUT.PUT_LINE('RUNNING PKG_HRMS_PAYROLL COMPUTATION TEST HARNESS');
  DBMS_OUTPUT.PUT_LINE('=================================================================');

  -- ---------------------------------------------------------------------------
  -- 1. ACTING ALLOWANCE TESTS
  -- ---------------------------------------------------------------------------
  DBMS_OUTPUT.PUT_LINE('--- 1. ACTING ALLOWANCE TESTS ---');

  -- Scenario A: Replacement acting within bounds (maternity cover)
  -- Initial = 28,825, Actual = 26,725, Sum of Increments = 2,325.
  -- Revised basic = 26,725 + 2,325 = 29,050 which exceeds Initial (28,825).
  -- Fallback rule: allowance should equal the Difference = 28,825 - 26,725 = 2,100.
  PKG_HRMS_PAYROLL.COMPUTE_ACTING_ALLOWANCE(
    p_acting_type   => 'Replacement',
    p_initial_basic => 28825,
    p_actual_basic  => 26725,
    p_increment_sum => 2325,
    p_top_salary    => NULL,
    p_allowance_pct => 100,
    p_allowance     => v_allowance,
    p_rule_applied  => v_rule
  );
  DBMS_OUTPUT.PUT_LINE('Replacement (Exceeds Initial Basic):');
  DBMS_OUTPUT.PUT_LINE('  Computed Allowance: Rs ' || TO_CHAR(v_allowance, 'FM999,990.00'));
  DBMS_OUTPUT.PUT_LINE('  Rule Logged: ' || v_rule);
  
  -- Scenario B: Replacement acting normal (Initial = 40,000, Actual = 30,000, Increment = 3,000)
  -- Diff = 10,000, Increments = 3,000. Base allowance = GREATEST(10,000, 3,000) = 10,000.
  PKG_HRMS_PAYROLL.COMPUTE_ACTING_ALLOWANCE(
    p_acting_type   => 'Replacement',
    p_initial_basic => 40000,
    p_actual_basic  => 30000,
    p_increment_sum => 3000,
    p_top_salary    => NULL,
    p_allowance_pct => 80,
    p_allowance     => v_allowance,
    p_rule_applied  => v_rule
  );
  DBMS_OUTPUT.PUT_LINE('Replacement (Normal - 80%):');
  DBMS_OUTPUT.PUT_LINE('  Computed Allowance: Rs ' || TO_CHAR(v_allowance, 'FM999,990.00'));
  DBMS_OUTPUT.PUT_LINE('  Rule Logged: ' || v_rule);

  -- Scenario C: Vacant acting within bounds
  PKG_HRMS_PAYROLL.COMPUTE_ACTING_ALLOWANCE(
    p_acting_type   => 'Vacant Position',
    p_initial_basic => 28825,
    p_actual_basic  => 26725,
    p_increment_sum => 2325,
    p_top_salary    => 35000,
    p_allowance_pct => 100,
    p_allowance     => v_allowance,
    p_rule_applied  => v_rule
  );
  DBMS_OUTPUT.PUT_LINE('Vacant (Normal):');
  DBMS_OUTPUT.PUT_LINE('  Computed Allowance: Rs ' || TO_CHAR(v_allowance, 'FM999,990.00'));
  DBMS_OUTPUT.PUT_LINE('  Rule Logged: ' || v_rule);

  -- Scenario D: Vacant acting capped by top salary (Top = 29,000, Actual = 26,725, Increment = 2,800)
  -- Actual + Increment = 29,525, which exceeds Top (29,000). Base allowance = 29,000 - 26,725 = 2,275.
  PKG_HRMS_PAYROLL.COMPUTE_ACTING_ALLOWANCE(
    p_acting_type   => 'Vacant Position',
    p_initial_basic => 28825,
    p_actual_basic  => 26725,
    p_increment_sum => 2800,
    p_top_salary    => 29000,
    p_allowance_pct => 100,
    p_allowance     => v_allowance,
    p_rule_applied  => v_rule
  );
  DBMS_OUTPUT.PUT_LINE('Vacant (Capped by Top Salary):');
  DBMS_OUTPUT.PUT_LINE('  Computed Allowance: Rs ' || TO_CHAR(v_allowance, 'FM999,990.00'));
  DBMS_OUTPUT.PUT_LINE('  Rule Logged: ' || v_rule);

  -- ---------------------------------------------------------------------------
  -- 2. BUS FARE TESTS
  -- ---------------------------------------------------------------------------
  DBMS_OUTPUT.PUT_LINE('--- 2. TRAVEL BUS FARE TESTS ---');

  -- Scenario A: Car reg is null, daily rate = 85.00, working days = 22. Bus fare = 85.00 * 22 = 1,870.00.
  v_bus_fare := PKG_HRMS_PAYROLL.COMPUTE_BUS_FARE(
    p_car_reg_no   => NULL,
    p_daily_rate   => 85.00,
    p_working_days => 22
  );
  DBMS_OUTPUT.PUT_LINE('Bus Fare (No car reg, 22 days @ 85.00):');
  DBMS_OUTPUT.PUT_LINE('  Computed Fare: Rs ' || TO_CHAR(v_bus_fare, 'FM999,990.00'));

  -- Scenario B: Car reg is present -> should return NULL
  v_bus_fare := PKG_HRMS_PAYROLL.COMPUTE_BUS_FARE(
    p_car_reg_no   => '4482 JN 24',
    p_daily_rate   => 85.00,
    p_working_days => 22
  );
  DBMS_OUTPUT.PUT_LINE('Bus Fare (Car reg present):');
  IF v_bus_fare IS NULL THEN
    DBMS_OUTPUT.PUT_LINE('  Computed Fare: NULL (Correct — own car travelling allowance applies)');
  ELSE
    DBMS_OUTPUT.PUT_LINE('  Computed Fare: Rs ' || TO_CHAR(v_bus_fare, 'FM999,990.00') || ' (Error — should be null)');
  END IF;

  -- ---------------------------------------------------------------------------
  -- 3. LEAVING SERVICE BENEFITS TESTS
  -- ---------------------------------------------------------------------------
  DBMS_OUTPUT.PUT_LINE('--- 3. LEAVING SERVICE BENEFITS TESTS ---');

  -- Scenario: Gross = 40,000, Basic = 36,000, Divisor = 26, Acc. Sick Leave = 100 days,
  -- Advance Sick Leave = 0, YOS = 9.5. EOYB bracket = 12% (5+ to 10 years).
  -- Daily rate = 40,000 / 26 = 1,538.4615
  -- Value of sick leave = 1,538.4615 * 100 = 153,846.15
  -- Sick Leave Refund = 153,846.15 * 1.12 = 172,307.69 (rounded)
  -- Passage benefit eligibility: continuous service < 10 yrs BUT basic salary (36,000) >= 32,675.
  -- Passage Benefit = 5% of Annual Gross = 0.05 * (40,000 * 12) = 24,000.00
  PKG_HRMS_PAYROLL.COMPUTE_LEAVING_BENEFITS(
    p_gross_salary   => 40000,
    p_basic_salary   => 36000,
    p_divisor        => 26,
    p_acc_sick_leave => 100,
    p_adv_sick_leave => 0,
    p_years_service  => 9.5,
    p_sick_refund    => v_sick_refund,
    p_eoyb_pct       => v_eoyb_pct,
    p_recovery       => v_recovery,
    p_passage_amt    => v_passage_amt,
    p_total_earnings => v_total_earnings
  );
  DBMS_OUTPUT.PUT_LINE('Exit Benefits (Ex. employee 9.5 yrs YOS, Gross 40,000, Basic 36,000):');
  DBMS_OUTPUT.PUT_LINE('  EOYB Bracket: ' || TO_CHAR(v_eoyb_pct) || '%');
  DBMS_OUTPUT.PUT_LINE('  Sick Leave Refund Value: Rs ' || TO_CHAR(v_sick_refund, 'FM999,990.00'));
  DBMS_OUTPUT.PUT_LINE('  Advance SL Recovery: Rs ' || TO_CHAR(v_recovery, 'FM999,990.00'));
  DBMS_OUTPUT.PUT_LINE('  Passage Benefit Amount: Rs ' || TO_CHAR(v_passage_amt, 'FM999,990.00'));
  DBMS_OUTPUT.PUT_LINE('  Total Net Exit Pay: Rs ' || TO_CHAR(v_total_earnings, 'FM999,990.00'));

END;
/
